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

echo "==> Henter standalone vibe-acp (linux aarch64) fra Mistral's GitHub-releases"
VIBE_REPO="mistralai/mistral-vibe"
VIBE_TAG="$(curl -sIL -o /dev/null -w '%{url_effective}' "https://github.com/${VIBE_REPO}/releases/latest" | sed -E 's#.*/releases/tag/##')"
case "$VIBE_TAG" in
    v[0-9]*.[0-9]*.[0-9]*) ;;
    *) echo "FEJL: kunne ikke løse seneste vibe-tag via redirect, fik: $VIBE_TAG"; exit 1 ;;
esac
VIBE_VER="${VIBE_TAG#v}"
ASSET="vibe-acp-linux-aarch64-${VIBE_VER}.tar.gz"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
curl -fsSL "https://github.com/${VIBE_REPO}/releases/download/${VIBE_TAG}/${ASSET}" -o "$TMP/$ASSET"
mkdir -p "$TMP/x" "$HOME/.local/bin"
tar -xzf "$TMP/$ASSET" -C "$TMP/x"
VIBE_BIN="$(find "$TMP/x" -type f -name vibe-acp | head -1)"
[ -n "$VIBE_BIN" ] || { echo "FEJL: fandt ikke vibe-acp i $ASSET"; exit 1; }
install -m 755 "$VIBE_BIN" "$HOME/.local/bin/vibe-acp"
rm -rf "$TMP"
echo "vibe-acp $VIBE_TAG installeret i $HOME/.local/bin/vibe-acp"

echo "==> Installerer vibe-jolla (delprojekt acp-klient)"
mkdir -p "$BIN"
cp "$DEST/delprojekter/acp-klient/vibe-jolla" "$BIN/vibe-jolla"
chmod +x "$BIN/vibe-jolla"

echo "==> Installerer GUI-appen Skrynja 3 (delprojekt sailfish-gui)"
devel-su pkcon install -y python3-pyotherside >/dev/null 2>&1 || true
devel-su pkcon install -y sailfish-qml >/dev/null 2>&1 || true
devel-su mkdir -p /usr/share/skrynja3/qml
devel-su cp "$DEST/delprojekter/sailfish-gui/qml/"*.qml "$DEST/delprojekter/sailfish-gui/qml/acpbridge.py" /usr/share/skrynja3/qml/
devel-su cp -r "$DEST/delprojekter/sailfish-gui/qml/pages" "$DEST/delprojekter/sailfish-gui/qml/cover" /usr/share/skrynja3/qml/
devel-su cp "$DEST/delprojekter/sailfish-gui/icon.png" /usr/share/skrynja3/
devel-su cp "$DEST/delprojekter/sailfish-gui/skrynja3.desktop" /usr/share/applications/
devel-su update-desktop-database /usr/share/applications >/dev/null 2>&1 || true

cat <<EOF

Færdig. På Jolla Phone 2026:
  export PATH="$HOME/.local/bin:$BIN:\$PATH"
  # Første kørsel: vibe-acp viser et login-link (OIDC device flow) — åbn det
  # i telefonens browser; login gemmes i ~/.vibe og bruges af både app og CLI.
  vibe-jolla "ret fejlen i main.py" --cwd ~/Documents/mitprojekt
  # eller åbn GUI-appen "Skrynja 3" fra app-menuen
EOF
