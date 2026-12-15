# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import queue
import shutil
import subprocess
import threading

import pyotherside

PROTOCOL_VERSION = 1


class _Agent:
    def __init__(self, argv, cwd):
        self.proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, cwd=cwd)
        self._id = 0
        self._id_lock = threading.Lock()
        self._pending = {}
        self._pending_lock = threading.Lock()
        self._perm = None
        self._perm_lock = threading.Lock()
        self.session_id = None
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _write(self, msg):
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def request(self, method, params, timeout=1800):
        with self._id_lock:
            self._id += 1
            rid = self._id
        q = queue.Queue()
        with self._pending_lock:
            self._pending[rid] = q
        self._write({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        resp = q.get(timeout=timeout)
        if "error" in resp:
            raise RuntimeError(str(resp["error"]))
        return resp.get("result")

    def notify(self, method, params):
        self._write({"jsonrpc": "2.0", "method": method, "params": params})

    def _read_loop(self):
        try:
            for line in self.proc.stdout:
                line = line.strip()
                if not line:
                    continue
                msg = json.loads(line)
                if "method" in msg and "id" in msg:
                    self._server_request(msg)
                elif "method" in msg:
                    self._notification(msg)
                elif "id" in msg:
                    with self._pending_lock:
                        q = self._pending.pop(msg["id"], None)
                    if q is not None:
                        q.put(msg)
        except Exception:
            pass
        finally:
            with self._pending_lock:
                for q in self._pending.values():
                    q.put({"error": {"message": "agent process closed stdout"}})
                self._pending.clear()

    def _server_request(self, msg):
        if msg["method"] == "session/request_permission":
            params = msg.get("params", {})
            with self._perm_lock:
                self._perm = (msg["id"], params)
            pyotherside.send("permissionRequest", {
                "tool": json.dumps(params.get("toolCall", {}))[:300],
                "options": params.get("options", []),
            })
        else:
            self._write({"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": "unsupported method"}})

    def answer_permission(self, option_id):
        with self._perm_lock:
            item = self._perm
            self._perm = None
        if item is None:
            return
        rid = item[0]
        if option_id:
            result = {"outcome": {"outcome": "selected", "optionId": option_id}}
        else:
            result = {"outcome": {"outcome": "cancelled"}}
        self._write({"jsonrpc": "2.0", "id": rid, "result": result})

    def _notification(self, msg):
        if msg["method"] != "session/update":
            return
        u = msg.get("params", {}).get("update", {})
        kind = u.get("sessionUpdate")
        if kind == "agent_message_chunk":
            c = u.get("content", {})
            if c.get("type") == "text":
                pyotherside.send("chunk", {"text": c.get("text", "")})
        elif kind == "agent_thought_chunk":
            c = u.get("content", {})
            if c.get("type") == "text":
                pyotherside.send("chunk", {"text": c.get("text", "")})
        elif kind == "tool_call":
            pyotherside.send("tool", {"title": u.get("title", ""), "kind": u.get("kind", ""), "status": u.get("status", "")})
        elif kind == "tool_call_update":
            pyotherside.send("tool", {"title": u.get("title") or "", "kind": "", "status": u.get("status", "")})

    def close(self):
        try:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass


_agent = None
_lock = threading.Lock()


def start(agent_bin, cwd):
    global _agent
    with _lock:
        if _agent is not None:
            return {"ok": True, "already": True}
        if not agent_bin:
            agent_bin = shutil.which("vibe-acp")
        if not agent_bin:
            pyotherside.send("status", {"state": "error", "detail": "vibe-acp ikke fundet — kør først install.sh"})
            return {"ok": False, "error": "vibe-acp not found"}
        cwd = os.path.abspath(os.path.expanduser(cwd or "~/Documents"))
        os.makedirs(cwd, exist_ok=True)
        agent = _Agent([agent_bin], cwd)
        _agent = agent
    try:
        agent.request("initialize", {
            "protocolVersion": PROTOCOL_VERSION,
            "clientCapabilities": {"fs": {"readTextFile": True, "writeTextFile": True}, "terminal": True},
            "clientInfo": {"name": "skrynja3-sailfish", "title": "Skrynja 3", "version": "1.0.0"},
        })
        session = agent.request("session/new", {"cwd": cwd, "mcpServers": []})
        agent.session_id = session["sessionId"]
        pyotherside.send("status", {"state": "ready", "detail": "session " + agent.session_id + " i " + cwd})
        return {"ok": True, "sessionId": agent.session_id}
    except Exception as e:
        pyotherside.send("status", {"state": "error", "detail": str(e)})
        return {"ok": False, "error": str(e)}


def send_prompt(text):
    with _lock:
        agent = _agent
    if agent is None or not agent.session_id:
        return {"ok": False, "error": "ikke tilsluttet"}
    try:
        result = agent.request("session/prompt", {
            "sessionId": agent.session_id,
            "prompt": [{"type": "text", "text": text}],
        })
        pyotherside.send("promptDone", {"stopReason": result.get("stopReason", "")})
        return {"ok": True, "stopReason": result.get("stopReason")}
    except Exception as e:
        pyotherside.send("promptDone", {"stopReason": "error", "error": str(e)})
        return {"ok": False, "error": str(e)}


def answer_permission(option_id):
    with _lock:
        agent = _agent
    if agent is not None:
        agent.answer_permission(option_id)


def cancel():
    with _lock:
        agent = _agent
    if agent is not None and agent.session_id:
        agent.notify("session/cancel", {"sessionId": agent.session_id})


def quit():
    global _agent
    with _lock:
        agent = _agent
        _agent = None
    if agent is not None:
        agent.close()
