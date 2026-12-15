#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
set -e

REPO_URL="https://github.com/storefyr/Skrynja_3.git"
DEST="$HOME/Documents/Skrynja_3"
BIN="$HOME/bin"

echo "==> Sikrer python3 og git"
if ! command -v python3 >/dev/null 2>&1 || ! command -v git >/dev/null 2>&1; then
    devel-su pkcon refresh
    devel-su pkcon install -y python3 git
fi

echo "==> Henter/opdaterer Skrynja_3 i $DEST"
if [ -d "$DEST/.git" ]; then
    git -C "$DEST" pull --ff-only
else
    mkdir -p "$HOME/Documents"
    git clone "$REPO_URL" "$DEST"
fi

echo "==> Installerer Mistral Vibe (vibe + vibe-acp)"
python3 -m ensurepip --user 2>/dev/null || true
python3 -m pip install --user --upgrade pip
python3 -m pip install --user mistral-vibe

echo "==> Installerer vibe-jolla"
mkdir -p "$BIN"
cp "$DEST/bin/vibe-jolla" "$BIN/vibe-jolla"
chmod +x "$BIN/vibe-jolla"

echo "==> Installerer GUI-appen Skrynja 3 (Sailfish OS)"
devel-su pkcon install -y python3-pyotherside >/dev/null 2>&1 || true
devel-su pkcon install -y sailfish-qml >/dev/null 2>&1 || true
devel-su mkdir -p /usr/share/skrynja3/qml
devel-su cp "$DEST/sailfish-app/qml/"*.qml "$DEST/sailfish-app/qml/acpbridge.py" /usr/share/skrynja3/qml/
devel-su cp -r "$DEST/sailfish-app/qml/pages" "$DEST/sailfish-app/qml/cover" /usr/share/skrynja3/qml/
devel-su cp "$DEST/sailfish-app/icon.png" /usr/share/skrynja3/
devel-su cp "$DEST/sailfish-app/skrynja3.desktop" /usr/share/applications/
devel-su update-desktop-database /usr/share/applications >/dev/null 2>&1 || true

cat <<EOF

Færdig. På Jolla Phone 2026:
  export PATH="$HOME/.local/bin:$BIN:\$PATH"
  vibe                       # én gang: log ind i browseren (gemmes i ~/.vibe)
  vibe-jolla "ret fejlen i main.py" --cwd ~/Documents/mitprojekt
  # eller åbn GUI-appen "Skrynja 3" fra app-menuen
EOF
