#!/usr/bin/env bash
# Compatibility shim: forwards to the scratchpy CLI (see docs/TOOLS.md).
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/bin/scratchpy" decompile "$1" -o "$2"
