# Skrynja_3

Platformspecifikt programmel på Jolla Phone 2026, hvor dataudveksling med
Mistral AI's kodningsagent Vibe Code sker gennem Agent Client Protocol
(ACP) via kommandoen `vibe-acp`.

## Indhold

- `vibe-acp-jolla/vibe_acp_client.py` — ACP-klient i ren Python 3 (kun
  standardbiblioteket). Starter `vibe-acp` som subprocess og kommunikerer
  JSON-RPC 2.0 (én besked pr. linje) over stdio: `initialize` →
  `session/new` → `session/prompt`, med håndtering af `session/update`
  og `session/request_permission`.
- `install.sh` — one-command setup, der kører på selve telefonen.
- `bin/vibe-jolla` — wrapper installeret i `~/bin`.

## Hurtig start på Jolla Phone 2026 (én kommando)

```sh
curl -fsSL https://raw.githubusercontent.com/storefyr/Skrynja_3/main/install.sh | sh
```

Alternativt manuelt:

```sh
git clone https://github.com/storefyr/Skrynja_3.git ~/Documents/Skrynja_3
sh ~/Documents/Skrynja_3/install.sh
```

## Brug

```sh
export PATH="$HOME/.local/bin:$HOME/bin:$PATH"
export MISTRAL_API_KEY=...        # eller kør 'vibe' én gang for at logge ind
vibe-jolla "ret fejlen i main.py" --cwd ~/Documents/mitprojekt
vibe-jolla --no-auto-approve      # interaktiv session, godkend hver tilladelse
```

Se `vibe-acp-jolla/README.md` for detaljer.

## Licens

GPLv3 — se [LICENSE](LICENSE).
