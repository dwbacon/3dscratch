# scratchpy — Python to Scratch 3

Write games and programs in Python; get a real Scratch 3 project (`.sb3`) that
runs in Scratch and TurboWarp and opens cleanly in the Scratch editor.

```bash
npm install                                   # one time: headless Scratch VM for run/test
bin/scratchpy build game.py                   # -> game.sb3 (validated)
bin/scratchpy preview game.py                 # play it in the browser with TurboWarp
bin/scratchpy run game.py --png frame.png     # run headlessly, print say() output, render pen
bin/scratchpy test                            # full test suite
```

`pip install -e .` puts `scratchpy` on your PATH. Python 3.9+, Node 18+.

## What it compiles

Real Python semantics, mapped to Scratch-native blocks:

* **functions → custom blocks** (with inputs), return values, local variables,
  default arguments, **recursion** (locals are saved on a stack)
* `if/elif/else`, `while`, `for` over `range`/lists/strings/`enumerate`,
  `break`/`continue`, ternaries, `min`/`max`, tuple swaps
* strings: `+` becomes *join*, f-strings (`{x:.2f}`), `str()`, `in`, indexing
* numbers: `//`, `%`, `**`, `int()` truncation, radians `math.*`; degree
  versions `sind/cosd/tand/atand/atan2d` map 1:1 to Scratch blocks
* lists: append/insert/pop/remove/index/`in`/`del`, list comprehensions
* `import` your own modules; `UPPER_CASE` module constants are compile-time
* compile-time data: `texture("brick.png")`, `sprite_sheet(...)`, comprehensions
  become **list contents stored in the project — zero blocks**
* sprites, stage, costumes, sounds, events, clones, pen, broadcasts, `declare()`
  for stored variable values

Pure functions run "without screen refresh" automatically; functions that wait
or loop forever don't. Errors point at `file:line:col` with a caret.

See **[docs/COMPILER_GUIDE.md](docs/COMPILER_GUIDE.md)** for the language and
**[docs/TOOLS.md](docs/TOOLS.md)** for every tool.

```python
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)

with sprite("Cat"):
    @when_flag_clicked
    def main():
        for i in range(10):
            say(f"fib({i}) = {fib(i)}")
            wait(0.3)
```

## How it is tested

* **Differential tests**: hard programs (recursion, backtracking, DP, BFS,
  sorting, string processing, numeric edge cases) run in CPython *and* in the
  Scratch VM; the printed output must match line for line.
* The same programs must survive **compile → decompile → recompile** unchanged.
* Every sample is checked by an **editor-compatibility validator** (block graph
  integrity, boolean slots, custom-block prototypes, variable/list references).
* `runtime/harness.js` runs projects headlessly on a deterministic clock with a
  seeded `pick random`, scripted keys/mouse, and a software pen rasterizer that
  writes PNGs, so graphics can be checked without a browser.

## Demo: OPEN CITY (`games/city3d/`)

A third-person open-world city drawn entirely with pen: a heightfield raycaster
with textured, sun-lit buildings, hills, long-distance mountains, 3D box-model
cars and people, AI traffic that follows lanes and turns at intersections,
pedestrians that fight back, drivable cars, cash and delivery jobs. All texture
and map data (≈250k values) is compile-time list data. It holds 30 fps in
TurboWarp using ~5 ms of a 33 ms frame.

```bash
bin/scratchpy preview games/city3d/city.py
```

Controls: W/S move, A/D sidestep, ←/→ turn, Shift run, Space punch, E enter/exit
a car; in a car W/S throttle and brake, A/D steer.

## Layout

* `compiler/` — frontend, lowering, backend, decompiler, assets, consteval
* `scratchpy/` — CLI, runner, validator, differential tester, browser preview
* `runtime/harness.js` — headless TurboWarp VM harness
* `tests/` — unit, behavioral and differential tests (`tests/programs/`)
* `games/`, top-level `*.py` — samples
* `gui/`, `mcp/` — browser IDE and MCP server
