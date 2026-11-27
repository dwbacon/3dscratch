# scratchpy — agent notes

## Purpose
Python → Scratch 3 compiler with Python semantics, a headless Scratch VM test
harness, and a CLI. Demo game: `games/city3d/` (OPEN CITY).

## Layout
- `compiler/`: `sb3_compiler.py` (frontend + backend), `lowering.py` (Python →
  Scratch-shaped AST: procedures, locals, returns, break/continue, recursion),
  `consteval.py` (compile-time constants, textures), `assets.py`,
  `sb3_decompiler.py`, `errors.py`.
- `scratchpy/`: `cli.py`, `runner.py`, `validate.py`, `difftest.py`, `preview.py`.
- `runtime/harness.js`: headless TurboWarp VM with deterministic clock and pen raster.
- `tests/programs/`: programs whose Scratch output must equal CPython's.
- `scratch-vm/`, `scratch-parser/`, `vendor/` are git-ignored clones; the VM
  used by the tools is `node_modules/scratch-vm` (`npm install`).

## Commands
- Tests: `bin/scratchpy test` (or `python3 -m unittest discover -s tests`)
- Build: `bin/scratchpy build file.py`; run: `bin/scratchpy run file.py --png out.png`
- One program vs CPython: `bin/scratchpy difftest tests/programs/x.py`
- Play: `bin/scratchpy preview games/city3d/city.py`

## Rules of thumb
- The path contains a space: quote it.
- Any compiler change: run the full test suite; add a program to
  `tests/programs/` for new language features (it is checked against CPython,
  and through decompile → recompile).
- Every compiled project must pass `scratchpy validate` (editor compatibility).
- DSL list indexes are Python's 0-based indexes; the compiler shifts them.
