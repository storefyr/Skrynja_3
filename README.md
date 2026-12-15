# Skrynja_3

Platformspecifikt programmel på Jolla Phone 2026, hvor dataudveksling med
Mistral AI's kodningsagent Vibe Code sker gennem Agent Client Protocol
(ACP) via kommandoen `vibe-acp`.

Projektet er dekomponeret i selvstændige delprojekter under `delprojekter/`:

| Delprojekt | Sti | Formål |
|---|---|---|
| **acp-klient** | `delprojekter/acp-klient/` | Reusable ACP-klient i ren Python 3 + CLI-wrapper `vibe-jolla`. Starter `vibe-acp` som subprocess, JSON-RPC 2.0 over stdio (`initialize` → `session/new` → `session/prompt`), håndterer `session/update` og `session/request_permission`. |
| **sailfish-gui** | `delprojekter/sailfish-gui/` | Sailfish OS GUI-app "Skrynja 3" (QML/Silica + PyOtherSide-bro `qml/acpbridge.py`): chat med streaming, tool-call-log, tilladelsesdialog. |

Rodens `install.sh` orchestrerer installationen af begge delprojekter plus
`vibe-acp` selv på telefonen.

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

GUI-appen "Skrynja 3" ligger i app-menuen efter install.

`install.sh` henter den præbyggede standalone `vibe-acp-linux-aarch64` fra
Mistral's GitHub-releases (via `releases/latest`-redirect og direkte
download-URL — samme teknik som Skrynja_2; ingen pip og ingen API-kald på
enheden, så telefonens ældre Python er ligegyldig). Ved første kørsel viser
`vibe-acp` et login-link (OIDC device flow) — åbn det i telefonens browser;
login gemmes i `~/.vibe` og gælder både GUI-app og CLI.
`MISTRAL_API_KEY` i miljøet virker stadig som alternativ.

## Licens

GPLv3 — se [LICENSE](LICENSE).
