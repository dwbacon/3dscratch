# Scratch-Python Compiler

A Python-to-Scratch (SB3) compiler built around a Scratch-focused Python DSL.
It supports multiple sprites, custom costumes, pen blocks, and a large portion
of Scratch’s core block set.

## Quick Start

```bash
# Compile a Python file to SB3
python3 compiler/sb3_compiler.py your_game.py -o dist/output.sb3

# Decompile an SB3 back to Python (uses embedded source if present)
python3 compiler/sb3_decompiler.py dist/output.sb3 decompiled.py
```

## DSL Example

```python
with sprite("Player", costumes=["assets/player.svg"], x=0, y=0):
    @when_flag_clicked
    def main():
        pen_down()
        for i in range(100):
            move(5)
            turn_right(5)

with sprite("Enemy", costumes=["assets/enemy.svg"], x=100, y=0):
    @when_flag_clicked
    def patrol():
        while True:
            move(3)
            if touching("edge"):
                turn_right(180)
```

## Docs

- Compiler guide: `docs/COMPILER_GUIDE.md`
- Block reference: `docs/BLOCK_REFERENCE.md`
- Tools + MCP: `docs/TOOLS.md`

## Tools

CLI wrappers live in `tools/` and cover compile, decompile, run, and round‑trip.
MCP tooling lives in `mcp/` and exposes the same operations to compatible clients.
The GUI server in `gui/` provides a browser UI and a local HTTP JSON API.

## GUI + API

```bash
python3 gui/server.py
```

Open `http://localhost:8080` for the UI. The server also exposes JSON endpoints
like `/api/compile` and `/api/decompile`; see `docs/TOOLS.md`.

## Project Layout (High‑Level)

- `compiler/` — Python → SB3 compiler & SB3 → Python decompiler
- `gui/` — Browser GUI with built‑in TurboWarp rendering
- `docs/` — Documentation
- `tools/` — CLI wrappers
- `mcp/` — MCP server for compile/decompile/round‑trip
- `dist/` — Build outputs and test artifacts

## Limitations (Explicit)

- This is **not** full Python. It is a **Scratch‑mappable subset**.
- No file/network I/O, no imports other than `math`/`random` patterns used by the compiler.
- No classes/objects, exceptions, generators, decorators (other than event decorators), or eval/exec.
- Custom blocks do not return values.
- Dynamic broadcast names, costume menus, and clone menus are limited by Scratch.
- Stage variables/lists are treated as global; avoid reusing their names as locals in sprites.

See `docs/COMPILER_GUIDE.md` for the full supported surface.

GUI rendering uses TurboWarp Scaffolding loaded from a CDN; it requires network access.
