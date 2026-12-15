# Delprojekt: sailfish-gui

Sailfish OS GUI-applikationen **Skrynja 3** — delprojekt under Skrynja_3.
Udveksler data med Mistral AI's kodningsagent Vibe Code gennem ACP
(`vibe-acp`) via PyOtherSide-broen `qml/acpbridge.py`.

## Indhold

- `qml/skrynja3.qml` — app-vindue (startside + cover)
- `qml/pages/MainPage.qml` — chat-grænseflade: streaming af svar, tool-call-log,
  arbejdsmappe-vælger, tilladelsesdialog (`session/request_permission`)
- `qml/cover/CoverPage.qml` — cover
- `qml/acpbridge.py` — Python-bro: starter `vibe-acp`, ACP håndtryk
  (initialize → session/new → session/prompt), streamer `session/update`
- `skrynja3.desktop`, `icon.png` — app-menu-registrering

## Installation

Håndteres af rodens `install.sh`, som kopierer filerne til
`/usr/share/skrynja3/` og registrerer desktop-filen. Appen kræver
`python3-pyotherside` og `sailfish-qml` (pkcon). Se rodens README.
