# Tools

## CLI

- Compile: `tools/python_to_sb3.sh <input.py> <output.sb3>`
- Decompile: `tools/sb3_to_python.sh <input.sb3> <output.py>`
- Run (headless VM): `tools/run_sb3.sh <input.sb3> [timeout_seconds]`
- Round‑trip test: `tools/roundtrip_test.sh <input.py>`

Outputs and artifacts are written under `dist/`.
The round‑trip test is the “loop tool” (compile → decompile → compare).
The compiler tools return `output_path` so you can report the SB3 location directly.

## GUI + HTTP API

Start the GUI server (serves the web UI and JSON API):

```bash
python3 gui/server.py
```

Or:

```bash
./gui/start_gui.sh
```

URL: `http://localhost:8080`

Endpoints (JSON):

- `GET /api/status` → `{status, compiler_available}`
- `POST /api/compile` → `{code}` → `{sb3_base64, block_count, variables, project_json}`
- `POST /api/decompile` → `{sb3_base64}` → `{python_code, project_json}`
- `POST /api/roundtrip` → `{code}` → `{match, original_code, decompiled_code}`
- `POST /api/run` → `{sb3_base64}` → `{output, stderr}`

All endpoints accept/return JSON and include permissive CORS headers.

## MCP Server

Run the MCP server:

```bash
python3 mcp/server.py
```

Or use the helper script:

```bash
./mcp/start_server.sh
```

Manifest: `mcp/manifest.json` (for MCP client configs).

Available tools:

- `start_server` — Return MCP server status/uptime
- `stop_server` — Stop the MCP server (client must relaunch)
- `restart_server` — Restart the MCP server (client must relaunch)
- `compile_file` — Compile Python to SB3
- `compile_code` — Compile source string to SB3 (optional base64)
- `decompile_file` — Decompile SB3 to Python
- `decompile_sb3_base64` — Decompile base64 SB3 to Python
- `roundtrip_file` — Compile then decompile, returning exact match status
- `roundtrip_code` — Compile source string then decompile, returning exact match status
- `run_sb3` — Run SB3 in headless VM (requires Node + scratch-vm)

The MCP server uses stdio JSON‑RPC and returns text output for each call.
The “loop tool” refers to `roundtrip_file`/`roundtrip_code`.
The MCP server auto‑reloads the compiler/decompiler when those files change.
