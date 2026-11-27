# Tools

Everything goes through one command: `bin/scratchpy` (or `scratchpy` after
`pip install -e .`). Running projects needs Node 18+ and `npm install` once.

| command | what it does |
|---|---|
| `build game.py [-o out.sb3] [--no-source]` | compile, then validate the output |
| `check game.py ...` | compile without writing; errors and warnings |
| `run game.py\|game.sb3` | run headlessly; prints say/think output and final state |
| `preview game.py [--port 8765]` | play in the browser with TurboWarp; rebuilds on refresh; live FPS |
| `bench game.py [--frames N]` | ms/frame in TurboWarp (compiled) and Scratch (interpreted) |
| `stats game.py` | blocks per target and per function, blocks/line, project size |
| `validate a.sb3 ...` | editor-compatibility checks |
| `difftest prog.py ...` | run in CPython and in Scratch, compare printed output |
| `test` | full test suite |
| `decompile game.sb3 [-o out.py]` | SB3 → Python DSL |
| `texture brick.png [--size 32x32] [--preview]` | inspect a texture for `texture()` |

## run

```bash
scratchpy run game.py --frames 300 --full --png shot.png --png-every 30 \
    --keys "10:right:down,40:right:up,50:space:tap" --vars
```

* Deterministic: a virtual clock (`wait`, `timer`, glides) and a seeded
  `pick random` (`--seed N`, `--seed 0` for real randomness).
* `--keys frame:key:down|up|tap`, `--mouse frame:x:y:down|up`, `--answer` for ask.
* `--png` rasterizes the pen layer (round caps, alpha) over a white stage.
* `--interpreter` disables TurboWarp's JIT to see vanilla Scratch speed.
* `--json` prints the full result: says, variables, lists (long lists are
  summarized; `--full-lists` for everything), sprite positions, pen stats.

Under the hood: `node runtime/harness.js project.sb3 [options]`, which prints
one JSON object.

## preview

Serves a page that loads TurboWarp's player (`@turbowarp/scaffolding`) and the
freshly compiled project. Refresh after editing; compiler changes are picked up
too. The page shows FPS and script time per frame, exposes
`window.__scratchpy` (numbers) and `window.__vm` (the VM) for debugging.

## decompile

Produces DSL the compiler accepts again: custom blocks become
`@custom_block(...)` functions with their arguments and warp flag, variable and
list state becomes `declare(...)`. If the project carries its scratchpy source,
that is returned; `python3 compiler/sb3_decompiler.py in.sb3 out.py --blocks`
forces decompiling the blocks, and `--assets dir/` extracts costumes and sounds.

## validate

Catches what the Scratch editor would choke on: broken parent/next links,
inputs pointing at missing blocks, round reporters in boolean slots, custom
block calls without definitions or with mismatched argument ids, prototypes
missing argument reporters, unknown variables/lists/broadcasts, local
variables shadowing globals, missing assets, project.json over 5 MB.

## GUI and HTTP API

`python3 gui/server.py` → `http://localhost:8080`: editor, compile, run with
TurboWarp. JSON endpoints: `POST /api/compile`, `/api/decompile`,
`/api/roundtrip`, `/api/run`, `GET /api/status`.

## MCP server

`python3 mcp/server.py` exposes `compile_file`, `compile_code`,
`decompile_file`, `decompile_sb3_base64`, `roundtrip_file`, `roundtrip_code`,
`run_sb3` and GUI server control to MCP clients (see `mcp/README.md`).

## Legacy wrappers

`tools/python_to_sb3.sh`, `tools/sb3_to_python.sh` and `tools/run_sb3.sh`
forward to the CLI. `tools/roundtrip_test.sh` runs the text round-trip check.
