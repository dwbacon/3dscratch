#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
GUI_DIR="$PROJECT_ROOT/vendor/turbowarp-scratch-gui"

cd "$GUI_DIR"

if [[ ! -d node_modules ]]; then
  echo "[1/2] Installing TurboWarp GUI dependencies"
  npm ci
else
  echo "[1/2] TurboWarp GUI dependencies already installed"
fi

echo "[2/2] Building local TurboWarp editor"
NODE_OPTIONS="${NODE_OPTIONS:-} --openssl-legacy-provider" npm run build

echo "[OK] Built $GUI_DIR/build/editor.html"
