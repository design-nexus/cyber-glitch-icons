#!/bin/bash
set -euo pipefail
BIN="${HOME}/.local/bin/cyber-glitch-icons"
if [[ -x "$BIN" ]]; then
    "$BIN" remove
fi
rm -f "$BIN"
rm -rf "${HOME}/.local/share/cyber-glitch-icons"
