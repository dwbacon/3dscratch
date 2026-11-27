#!/bin/bash
set -euo pipefail
PROJECT_DIR="/Users/derekwood/Library/Mobile Documents/com~apple~CloudDocs/Projects/Scrath compiler"
LOG="/tmp/scratchpy_mcp.err"
STARTLOG="/tmp/scratchpy_mcp.start"
{
  echo "---- $(date) ----"
  echo "pwd: $(pwd)"
  echo "user: $(whoami)"
  echo "path: $PATH"
  echo "python3: $(command -v python3 || true)"
  python3 --version 2>/dev/null || true
} >> "$STARTLOG"
cd "$PROJECT_DIR"
exec /usr/bin/python3 "$PROJECT_DIR/mcp/server.py" 2>>"$LOG"
