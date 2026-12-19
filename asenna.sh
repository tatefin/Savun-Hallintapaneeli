#!/usr/bin/env bash
# Asentaa sovelluksen: luo virtuaaliympäristön, asentaa riippuvuudet ja lisää
# käynnistimen sovellusvalikkoon. Aja projektin juuressa: ./asenna.sh [--dev]
#   --dev  asentaa myös testien riippuvuudet (pytest, pytest-qt)
set -euo pipefail
cd "$(dirname "$0")"
JUURI="$(pwd)"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
if [ "${1:-}" = "--dev" ]; then
  .venv/bin/pip install -q -r requirements-dev.txt
else
  .venv/bin/pip install -q -r requirements.txt
fi

KANSIO="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$KANSIO"
cat > "$KANSIO/savu-hallintapaneeli.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Savu Dashboard
Name[fi]=Savun hallintapaneeli
Name[sv]=Savus kontrollpanel
Comment=Dashboard for the Savu Discord bot
Comment[fi]=Savu-botin kojelauta
Comment[sv]=Kontrollpanel för Discord-boten Savu
Path=$JUURI
Exec=$JUURI/.venv/bin/python -m savupaneeli
Icon=$JUURI/savupaneeli/resurssit/sovellus.svg
Terminal=false
Categories=Utility;
StartupWMClass=savu-hallintapaneeli
DESKTOP
echo "Valmis. Käynnistin: $KANSIO/savu-hallintapaneeli.desktop"
echo "Käynnistys myös komennolla: .venv/bin/python -m savupaneeli"
