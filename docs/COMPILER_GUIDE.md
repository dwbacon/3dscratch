# Scratch‑Python Compiler Guide

This compiler targets a **Scratch-mappable Python subset**. You write valid Python
syntax that maps cleanly to Scratch 3.0 blocks. The compiler emits a full SB3
project (project.json + assets) and embeds the original Python source in
`meta.pythonSource` for exact round‑trip decompiles.

## Core Concepts

### 1) Targets (Stage + Sprites)
Use `with sprite(...)` and `with stage(...)` to scope scripts and variables.
Anything outside a `with sprite(...)` block goes to the default `Sprite1`.

Costume paths are resolved relative to the project root (or can be absolute).
Do not add `import` statements in compiled files; the compiler does not support
imports. For editor hints, open `scratchpy.py` in your editor or use editor
config (e.g., extraPaths) instead of in‑file imports.

```python
with stage(costumes=["assets/backdrop.svg"]):
    @when_flag_clicked
    def intro():
        print("Welcome")

with sprite("Player", costumes=["assets/player.svg"], x=0, y=0):
    @when_flag_clicked
    def main():
        move(10)
```

### 2) Events (Decorators)
Event decorators compile into hat blocks. Supported:

- `@when_flag_clicked`
- `@when_key_pressed("space")`
- `@when_sprite_clicked`
- `@when_backdrop_switches_to("backdrop1")`
- `@when_loudness_greater_than(10)`
- `@when_timer_greater_than(5)`
- `@when_receive("message")`
- `@when_start_as_clone`

### 3) Custom Blocks (My Blocks)
Use `@custom_block` to define a Scratch custom block. Parameters are inferred
from the function signature and the `%` placeholders in the proccode string.

```python
@custom_block("draw line %n %n", warp=False)
def draw_line(dx, dy):
    move(dx)
    turn_right(dy)
```

Supported placeholder types:
- `%n` number
- `%s` string
- `%b` boolean

Custom blocks do not return values.

**Run without screen refresh (warp):**
Set `warp=True` to enable Scratch’s “Run without screen refresh” option.

```python
@custom_block("fast draw %n", warp=True)
def fast_draw(steps):
    for _ in range(steps):
        move(1)
```

### 4) Control Flow
Use Python control flow; it maps to Scratch control blocks:

- `if / else` → `control_if`, `control_if_else`
- `for i in range(n)` → `control_repeat`
- `for i in range(start, stop, step)` → `control_repeat_until` + increment
- `while True:` → `control_forever`
- `while condition:` → `control_repeat_until (not condition)`

### 5) Variables & Lists
Assignments create Scratch variables. List literals create Scratch lists:

```python
score = 0
items = ["a", "b", "c"]
items.append("d")
items[1] = "z"
```

List support:
- `append`, `insert`, `pop`, `clear`
- `len(list)`
- `list[index]` for reading

**Global vs local scope**
- Variables/lists created on the **Stage** are treated as **global** and can be
  used from any sprite.
- Variables/lists created inside a **sprite** are **local** to that sprite and
  its clones.
- Global names **do not shadow** local ones; avoid reusing a global name for a
  local variable/list.

**List typing is inferred** when a list literal or list operation is seen. If
you read/write `list[index]` inside a custom block, initialize the list in the
sprite block before the custom block definition (e.g., `items = []`), or avoid
subscripts in custom blocks.

### 6) Math & Operators
- `+ - * / %` map to Scratch operators
- `//` maps to `floor(a / b)`
- `abs(x)`, `round(x)`, `int(x)` map to Scratch math ops
- `math.sin/cos/tan/asin/acos/atan/sqrt/log/log10/exp` map to `operator_mathop`
- `random.randint(a, b)` maps to `operator_random`

**No imports:** call `random.randint(...)` or `math.sin(...)` directly without
`import random` or `import math`. The compiler recognizes these names by AST.

### 7) Pen
Pen blocks are fully supported and auto‑enable the `pen` extension:

- `pen_down()`, `pen_up()`, `pen_clear()`, `pen_stamp()`
- `pen_set_color("#ff0000")`
- `pen_change_color("color", 10)`
- `pen_set_color_param("brightness", 50)`
- `pen_change_size(1)`, `pen_set_size(4)`

For `pen_change_color` / `pen_set_color_param`, the first argument is a dropdown
value. Accepted values (case‑insensitive): `color`, `saturation`, `brightness`,
`transparency`.

### 8) Motion / Looks / Sound / Sensing / Data
The compiler exposes block‑style functions (see `scratchpy.py` stubs). Examples:

```python
move(10)
turn_right(15)
point_in_direction(90)

say("hi")
change_size(10)

play_sound("meow")

if touching("edge"):
    bounce_on_edge()

broadcast("start")
```

### 9) Dropdown (Menu) Inputs
Scratch dropdowns are encoded as **menu shadow blocks**. For any function that
maps to a dropdown, pass a **constant string**. The compiler will convert
common shorthands to Scratch’s internal menu values.

Examples:

```python
create_clone_of("myself")     # -> _myself_
go_to("mouse")                # -> _mouse_
go_to("random")               # -> _random_
point_towards("mouse pointer")
touching("edge")              # -> _edge_
distance_to("mouse")
key_pressed("left")           # -> "left arrow"
key_pressed("right")
key_pressed("up")
key_pressed("down")
key_pressed("space")
key_pressed("any")
```

If a menu input is not a constant string, the compiler now errors instead of
emitting a broken block.

## Round‑Trip Behavior

The compiler embeds the original source in `project.meta.pythonSource`.
The decompiler returns that source verbatim when present, enabling exact
round‑trip matching for tests.

For the full list of available block-style functions, see `scratchpy.py`.
To extend block support, update `STATEMENT_CALLS` and `REPORTER_CALLS` in `compiler/sb3_compiler.py`.

### Comments
Comments are preserved in two ways:
- Embedded source (`meta.pythonSource`) for exact round‑trip.
- Scratch comment blocks attached to the nearest following block (or floating if no block).

If you want semantic decompilation, remove `pythonSource` from the SB3 or use
custom tooling to ignore it.

## Troubleshooting (Common Errors)

- `ImportFrom not supported`: remove all `import` statements.
- `Subscript only supported for lists`: make sure the list is initialized (e.g., `items = []`)
  before using `items[index]`. Use list helper functions if needed.
- Cross‑sprite variables not updating: define shared variables/lists on the Stage,
  then read/write them from sprites (global scope).
- Custom blocks compile before other scripts: if a custom block needs list subscripts,
  initialize that list in the sprite block *before* the `@custom_block` definition.
- Menu input requires a constant: dropdowns (clone, key, go to, etc.) must be
  passed as constant strings; use the shorthands in the menu section.
- `random`/`math` usage: call `random.randint(...)` or `math.sin(...)` directly without imports.

## Explicit Limitations

These are **not supported** by design (Scratch can’t represent them):

- File/network I/O, OS calls, subprocesses
- Imports (even `from scratchpy import *` in compiled files)
- Exceptions (`try/except`), generators, async, threads
- Classes, inheritance, metaclasses
- Recursion and return values from user‑defined functions
- Dynamic broadcast names / dynamic costume menus
- Arbitrary external Python libraries

If your code stays within the Scratch‑mappable subset above, it should compile
and run inside Scratch/TurboWarp.
