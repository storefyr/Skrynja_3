# Delprojekt: acp-klient

Vibe ACP-klient til Jolla Phone 2026 (Sailfish OS 5) — delprojekt under Skrynja_3.

Udveksler data med Mistral AI's kodningsagent Vibe Code gennem Agent Client
Protocol (vibe-acp). Ren Python 3, målrettet Sailfish OS på Jolla Phone 2026
(aarch64 Linux, bruger `defaultuser`).

## Protokol

- Transport: JSON-RPC 2.0, én besked pr. linje over stdio til `vibe-acp`.
- Flow: `initialize` (protocolVersion 1) → `session/new` (cwd) → `session/prompt`.
- Agent→klient: `session/update`-notifikationer (tekst, tool calls, plan) og
  `session/request_permission` (besvares med `allow_once`, eller interaktivt
  med `--no-auto-approve`).
- Ctrl-C sender `session/cancel`.

## Kørsel (efter install.sh)

```sh
vibe                              # én gang: log ind i browseren (gemmes i ~/.vibe)
vibe-jolla "ret fejlen i main.py" --cwd ~/Documents/mitprojekt
vibe-jolla                       # interaktiv tilstand
vibe-jolla --no-auto-approve     # godkend hver tilladelse manuelt
```

`vibe-acp` henter login fra `~/.vibe`; `MISTRAL_API_KEY` i miljøet bruges kun
som alternativ.

Direkte uden wrapper:

```sh
python3 ~/Documents/Skrynja_3/delprojekter/acp-klient/vibe_acp_client.py "prompt" --cwd ~/Documents
```

Miljøvariablen `VIBE_ACP_BIN` kan pege på en alternativ sti til `vibe-acp`.
