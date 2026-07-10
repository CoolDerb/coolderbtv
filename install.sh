#!/usr/bin/env bash
set -euo pipefail
SOURCE_DIR="$(cd "$(dirname "$0")" && pwd)"
TARGET="$HOME/channels-data/CoolDerbTV"
mkdir -p "$TARGET/output"
if [ -f "$TARGET/config.yaml" ]; then cp "$TARGET/config.yaml" /tmp/coolderbtv-config.yaml; fi
rsync -a --delete --exclude '.venv' --exclude 'output/' "$SOURCE_DIR/" "$TARGET/"
if [ -f /tmp/coolderbtv-config.yaml ]; then mv /tmp/coolderbtv-config.yaml "$TARGET/config.yaml"; fi
python3 -m venv "$TARGET/.venv"
"$TARGET/.venv/bin/pip" install --upgrade pip
"$TARGET/.venv/bin/pip" install -e "$TARGET"
mkdir -p "$HOME/.local/bin"
ln -sf "$TARGET/.venv/bin/coolderbtv" "$HOME/.local/bin/coolderbtv"
echo "Installed CoolDerbTV at $TARGET"
echo "Run: coolderbtv build"
