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
- `install.sh` — one-command setup på telefonen: installerer python3/git
  via pkcon, henter præbygget `vibe-acp` (linux aarch64) fra Mistral's
  GitHub-releases, kloner repoet, installerer `vibe-jolla` og GUI-appen.
- `bin/vibe-jolla` — wrapper installeret i `~/bin`.
- `sailfish-app/` — GUI-applikation til Sailfish OS (QML/Silica + Python
  via PyOtherSide). Appen "Skrynja 3" vises i app-menuen efter install.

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
vibe-jolla "ret fejlen i main.py" --cwd ~/Documents/mitprojekt
vibe-jolla --no-auto-approve      # interaktiv session, godkend hver tilladelse
```

`install.sh` henter den præbyggede standalone `vibe-acp-linux-aarch64` fra
Mistral's GitHub-releases (via `releases/latest`-redirect og direkte
download-URL — samme teknik som Skrynja_2; ingen pip, ingen API-kald på
enheden, så telefonens ældre Python er ligegyldig). Ved første kørsel viser
`vibe-acp` et login-link (OIDC device flow) — åbn det i telefonens browser;
login gemmes i `~/.vibe` og gælder både GUI-app og CLI.
`MISTRAL_API_KEY` i miljøet virker stadig som alternativ.

## GUI-app (Sailfish OS)

Efter `install.sh` ligger appen i app-menuen som **Skrynja 3**:
chat-lignende grænseflade med streaming af svar, tool-calls og en
dialog til `session/request_permission`. Arbejdsmappe vælges øverst;
"Tilslut" genstarter ACP-sessionen (initialize → session/new).

- `sailfish-app/qml/` — QML/Silica (startsiden, side, cover)
- `sailfish-app/qml/acpbridge.py` — PyOtherSide-bro, der kører `vibe-acp`
  og streamer `session/update`-hændelser til QML
- `sailfish-app/skrynja3.desktop`, `sailfish-app/icon.png`

Se `vibe-acp-jolla/README.md` for protokol-detaljer.

## Licens

GPLv3 — se [LICENSE](LICENSE).
