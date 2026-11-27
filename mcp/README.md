# MCP Server

This directory contains the MCP server used to expose compile/decompile/run
operations to MCP-compatible clients.

Start the server:

```bash
python3 mcp/server.py
```

The MCP server is stdio JSON‑RPC (no HTTP URL). For a browser/HTTP endpoint,
use `gui/server.py`.

`start_server` includes `gui_url` and `gui_running` in its payload.
The server auto‑reloads compiler/decompiler modules if the files change.

See `docs/TOOLS.md` for the list of tools and schemas.
