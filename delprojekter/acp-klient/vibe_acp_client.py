#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
import argparse
import json
import os
import queue
import shutil
import subprocess
import sys
import threading

PROTOCOL_VERSION = 1
CLIENT_NAME = "jolla-phone-vibe-acp-client"
CLIENT_VERSION = "1.0.0"


class AcpError(Exception):
    pass


class AcpClient:
    def __init__(self, argv, cwd):
        self.proc = subprocess.Popen(
            argv,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            bufsize=1,
            cwd=cwd,
        )
        self._id = 0
        self._id_lock = threading.Lock()
        self._pending = {}
        self._pending_lock = threading.Lock()
        self.on_update = None
        self.auto_approve = True
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _write(self, msg):
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def request(self, method, params, timeout=600):
        with self._id_lock:
            self._id += 1
            rid = self._id
        q = queue.Queue()
        with self._pending_lock:
            self._pending[rid] = q
        self._write({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        try:
            resp = q.get(timeout=timeout)
        except queue.Empty:
            raise AcpError(f"timeout waiting for response to {method}")
        if "error" in resp:
            raise AcpError(f"{method} failed: {resp['error']}")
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
                    q.put({"error": {"code": -32000, "message": "agent process closed stdout"}})
                self._pending.clear()

    def _server_request(self, msg):
        method = msg["method"]
        params = msg.get("params", {})
        if method == "session/request_permission":
            options = params.get("options", [])
            option_id = None
            if self.auto_approve:
                for opt in options:
                    if opt.get("optionId") == "allow_once":
                        option_id = "allow_once"
                        break
                if option_id is None and options:
                    option_id = options[0].get("optionId")
            else:
                tool = json.dumps(params.get("toolCall", {}))[:200]
                print(f"\nPermission requested: {tool}")
                for i, opt in enumerate(options):
                    print(f"  [{i}] {opt.get('name')} ({opt.get('optionId')})")
                choice = input("Allow? index, optionId or 'deny': ").strip()
                if choice == "deny":
                    self._write({"jsonrpc": "2.0", "id": msg["id"], "result": {"outcome": {"outcome": "cancelled"}}})
                    return
                valid = {o.get("optionId") for o in options}
                if choice in valid:
                    option_id = choice
                else:
                    try:
                        option_id = options[int(choice)]["optionId"]
                    except (ValueError, IndexError):
                        option_id = "reject_once"
            if option_id:
                result = {"outcome": {"outcome": "selected", "optionId": option_id}}
            else:
                result = {"outcome": {"outcome": "cancelled"}}
            self._write({"jsonrpc": "2.0", "id": msg["id"], "result": result})
        else:
            self._write({"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": f"unsupported method {method}"}})

    def _notification(self, msg):
        if msg["method"] == "session/update" and self.on_update:
            self.on_update(msg.get("params", {}))

    def close(self):
        try:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass


def make_update_handler():
    tool_status = {}

    def handle(params):
        update = params.get("update", {})
        kind = update.get("sessionUpdate")
        if kind == "agent_message_chunk":
            content = update.get("content", {})
            if content.get("type") == "text":
                sys.stdout.write(content.get("text", ""))
                sys.stdout.flush()
        elif kind == "agent_thought_chunk":
            content = update.get("content", {})
            if content.get("type") == "text":
                sys.stdout.write(f"\033[2m{content.get('text', '')}\033[0m")
                sys.stdout.flush()
        elif kind == "tool_call":
            tid = update.get("toolCallId")
            tool_status[tid] = update.get("status")
            print(f"\n\033[1m[{update.get('kind')}] {update.get('title')} ({update.get('status')})\033[0m")
        elif kind == "tool_call_update":
            tid = update.get("toolCallId")
            status = update.get("status")
            if status != tool_status.get(tid):
                tool_status[tid] = status
                print(f"    -> {update.get('title')}: {status}")
        elif kind == "plan":
            for entry in update.get("entries", []):
                print(f"    plan [{entry.get('status')}] {entry.get('content')}")
        elif kind == "user_message_chunk":
            pass
        else:
            print(f"\n(update: {kind})")

    return handle


def main():
    parser = argparse.ArgumentParser(
        description="ACP client for Jolla Phone (Sailfish OS) talking to Mistral Vibe via vibe-acp"
    )
    parser.add_argument("prompt", nargs="*", help="prompt text; omit for interactive mode")
    parser.add_argument("--cwd", default=os.path.expanduser("~/Documents"), help="working directory for the session")
    parser.add_argument("--agent-bin", default=os.environ.get("VIBE_ACP_BIN") or shutil.which("vibe-acp"))
    parser.add_argument("--no-auto-approve", action="store_true", help="ask before granting each tool permission")
    args = parser.parse_args()

    if not args.agent_bin:
        sys.exit("vibe-acp not found. Install Mistral Vibe (pip3 install mistral-vibe) or set VIBE_ACP_BIN.")

    cwd = os.path.abspath(os.path.expanduser(args.cwd))
    os.makedirs(cwd, exist_ok=True)

    client = AcpClient([args.agent_bin], cwd)
    client.auto_approve = not args.no_auto_approve
    client.on_update = make_update_handler()
    try:
        init = client.request("initialize", {
            "protocolVersion": PROTOCOL_VERSION,
            "clientCapabilities": {
                "fs": {"readTextFile": True, "writeTextFile": True},
                "terminal": True,
            },
            "clientInfo": {
                "name": CLIENT_NAME,
                "title": "Jolla Phone Vibe Client",
                "version": CLIENT_VERSION,
            },
        })
        if init.get("protocolVersion") != PROTOCOL_VERSION:
            sys.exit(f"protocol version mismatch: agent reported {init.get('protocolVersion')}")

        session = client.request("session/new", {"cwd": cwd, "mcpServers": []})
        sid = session["sessionId"]
        print(f"session {sid} in {cwd}", file=sys.stderr)

        if args.prompt:
            texts = [" ".join(args.prompt)]
        else:
            texts = None
        while True:
            if texts is not None:
                if not texts:
                    break
                text = texts.pop(0)
            else:
                try:
                    text = input("\nvibe> ")
                except (EOFError, KeyboardInterrupt):
                    print()
                    break
            if not text.strip():
                continue
            try:
                result = client.request("session/prompt", {
                    "sessionId": sid,
                    "prompt": [{"type": "text", "text": text}],
                })
            except KeyboardInterrupt:
                client.notify("session/cancel", {"sessionId": sid})
                print("cancelled", file=sys.stderr)
                break
            print(f"\n(stopReason: {result.get('stopReason')})", file=sys.stderr)
    finally:
        client.close()


if __name__ == "__main__":
    main()
