#!/bin/bash
set -euo pipefail

DEST="${HOME}/.local/share/cyber-glitch-icons"
BIN="${HOME}/.local/bin/cyber-glitch-icons"
SRC="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p "${HOME}/.local/bin" "$(dirname "$DEST")"
if [[ "$SRC" != "$DEST" ]]; then
    rm -rf "$DEST"
    cp -r "$SRC" "$DEST"
fi
chmod 755 "$DEST/bin/cyber-glitch-icons"
ln -sf "$DEST/bin/cyber-glitch-icons" "$BIN"

LOOK="${1:-terminal}"
"$BIN" install --look "$LOOK"
