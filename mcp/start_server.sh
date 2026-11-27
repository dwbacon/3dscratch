#!/bin/bash
set -euo pipefail

PROJECT_DIR="/Users/derekwood/Library/Mobile Documents/com~apple~CloudDocs/Projects/Scrath compiler"
cd "$PROJECT_DIR"
exec /usr/bin/python3 "$PROJECT_DIR/mcp/server.py"
