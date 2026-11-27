# scratchpy language guide

scratchpy compiles normal Python syntax with Python semantics to Scratch 3.
Anything that has no Scratch equivalent is a compile error with a file, line
and column, never a silently different program.

## Targets

```python
with stage(backdrops=["assets/sky.svg"], sounds=["assets/wind.wav"]):
    score = 0                       # stage variables are global

with sprite("Player", costumes=[("idle", "assets/p.png"), ("run", "assets/r.png", 16, 30)],
            x=0, y=-100, size=80, visible=True):
    @when_flag_clicked
    def main():
        ...
```

* Costumes: `"path"`, `(name, path)` or `(name, path, center_x, center_y)`.
  Centers default to the image center (SVG size or PNG size). Paths resolve
  relative to the source file, then the project root.
* Top-level statements of a `with` block form a green-flag script.
* Code outside any `with` block goes to `Sprite1`; its top-level variables
  become globals when other sprites use them.
* Stage variables/lists are global no matter where in the file the stage is.

## Events

`@when_flag_clicked`, `@when_key_pressed("space")`, `@when_sprite_clicked`,
`@when_stage_clicked`, `@when_receive("msg")`, `@when_backdrop_switches_to("b")`,
`@when_timer_greater_than(5)`, `@when_loudness_greater_than(10)`,
`@when_start_as_clone`. Inside an event script, `return` stops the script.

## Functions are custom blocks

Every plain `def` becomes a Scratch custom block (it is **not** inlined):

```python
def clamp(v, lo=0, hi=100):
    if v < lo:
        return lo
    return min(v, hi)

x = clamp(150)          # call block, then read clamp.return
```

* Parameters are the block's inputs (argument reporters). A parameter you
  reassign is copied into a local first, exactly like Python.
* `return value` works anywhere, including inside loops (it becomes
  *stop this script* after storing `name.return`). Calls inside expressions,
  `while` conditions and arguments are hoisted correctly.
* **Locals**: loop variables and names used only inside one function are
  renamed `function.name`, so a caller's `i` never clobbers a callee's `i`.
  Use `global x` to write a sprite/global variable.
* **Recursion** works: a recursive function pushes its locals onto
  `function._stack` around recursive calls.
* **Warp**: functions run without screen refresh unless they (transitively)
  `wait`, glide, ask, broadcast-and-wait or loop forever. Override with
  `@warp` / `@no_warp`.
* `@custom_block("draw %s at %s %s", warp=True)` sets an explicit proccode.
  Parameters annotated `: bool` become boolean (`%b`) inputs; `: str` marks
  string parameters for `+`.

## Control flow

`if/elif/else`, `while`, `for i in range(a, b, step)`, `for x in items`,
`for ch in text`, `for i, x in enumerate(items)`, `break`, `continue`,
`a if c else b`, chained comparisons, `and/or/not`, `pass`, tuple assignment
(`a, b = b, a`), `del items[i]`. Not supported: `try`, classes, generators,
`with` inside functions, `while/else`, `for/else`, nested functions, lambdas.

Note: Scratch's `and`/`or` evaluate both sides; a function call on the right
of `and` runs even when the left side is false.

## Values

* Numbers and strings. `True`/`False` are 1/0. `None` is an error.
* `+` joins when either side is a string (literals, f-strings, `str()`,
  variables that only ever hold strings, lists of strings).
* f-strings support `{x}`, `{x:.2f}` (rounds; no zero padding) and `{x:d}`.
* `int()` truncates toward zero; `math.floor` is the cheaper one-block floor.
* `math.sin/cos/tan/asin/acos/atan/atan2` use radians like Python;
  `sind/cosd/tand/asind/acosd/atand/atan2d` use degrees and cost one block.
* `**`: small integer powers become multiplications, `** 0.5` is `sqrt`,
  `10 ** x` and `math.e ** x` are native; other powers use `e^(y·ln x)`
  (positive bases only).
* `round(x, n)`, `abs`, `min`, `max`, `len`, `float`, `str`,
  `random.randint/uniform/random/choice/randrange`, `math.floor/ceil/sqrt/log/
  log10/exp/hypot/degrees/radians/pi/e`.

Scratch differences you can't compile away: `==` on strings ignores case,
numbers are doubles (no big ints), `round(2.5)` is 3, and `2.0` prints as `2`.

## Lists

`items = [1, 2, 3]`, `items.append/insert/pop/remove/clear/extend`,
`items.index(x)`, `x in items`, `len(items)`, `items[i]`, `items[-1]`,
`items[i] = v`, `v = items.pop()`, `[0] * n`, comprehensions. Indexes are
Python's 0-based indexes; the compiler converts to Scratch's 1-based slots.
Lists are flat (numbers and strings only).

## Compile-time constants and data

Module-level `UPPER_CASE` names assigned once are evaluated by the compiler:

```python
SIZE = 32
SINES = [math.sin(i / 64 * math.tau) for i in range(64)]
BRICK = texture("assets/brick.png", size=(32, 32))     # flat 0xRRGGBB list, -1 = transparent
TILES = sprite_sheet("assets/tiles.png", 16, 16)       # every tile, each contiguous
W = texture_width("assets/brick.png")
COLOR = rgb(255, 128, 0)
```

Scalars are inlined as literals. Lists are stored as list contents in the
project (no blocks), shared on the stage. Nested data (lists of tuples) can be
used by other constants at compile time but not at runtime.

A list assigned once at the top of a sprite and never modified is also stored
as data.

### Packed constant lists and the loading screen

Big constant lists (textures, model tables, light bakes) can dominate
project.json (Scratch's limit is 5 MB). The compiler can store them losslessly
as compact strings (palette or offset codes in base 66, with run lengths) and
emit a stage script that decodes them into the real lists at startup, about
8 ms per frame, so the project keeps drawing while it loads. The decoded lists
are identical to the unpacked ones (values and types).

* `pack="auto"` (default): pack only when the whole project saves at least
  64 KB, and only lists that save 2 KB each. Small programs are unchanged.
  If the project is still over 4 MB, auto also turns on `short-locals` and
  `drop-shadows` (below).
* `pack="on"` / `pack="off"`: always / never. Choose with
  `scratchpy build --pack on|off|auto`, or a pragma in the main file:
  `# scratchpy: pack=on short-locals`.
* Identical constant lists are stored once (merged), packing or not.
* Stage variables `load_done` (0 while decoding, 1 when done) and
  `load_progress` (0..1) report progress. Read them, never assign them:

  ```python
  @when_flag_clicked
  def main():
      while load_done == 0:
          draw_loading_bar(load_progress)   # your pen code
          wait(0)
      ...
  ```

  When nothing is packed both start at 1. Sprites that never read `load_done`
  get `wait until load_done = 1` at the top of their green-flag scripts if they
  read a packed list. Decoding runs once per session (later green flags skip it).
* `--short-locals` (or the pragma) names function locals `var` instead of
  `func.var` (`var2`... on clashes): a smaller project.json, same behaviour.
* `--drop-shadows` (or the pragma) omits the text boxes Scratch keeps under
  reporters (`[3, block, [10, ""]]` becomes `[2, block]`). Runtime-identical;
  in the editor, dragging such a reporter out leaves an empty slot.
* `# scratchpy: compact` = `pack=on short-locals drop-shadows`.
* `scratchpy stats game.py --size` shows where the bytes go (per list, opcode,
  procedure); `dev/size_report.py` does the same for a .py/.sb3/project.json. `declare(score=0, names=["a"])` sets the stored value of variables
and lists without generating blocks.

## Modules

`import engine`, `from engine import *` and `from .lib import thing` load
other `.py` files (relative to the importing file, then the project root and
`lib/`). Imported modules may contain functions, `UPPER_CASE` constants and
`with sprite` blocks. Functions are compiled into each sprite that uses them.
`math`, `random`, `typing` and `scratch` imports are ignored.

## Blocks

See [BLOCK_REFERENCE.md](BLOCK_REFERENCE.md). `print(a, b)` is *say* with
the arguments joined by spaces. Menus (`go_to("mouse")`, `touching("edge")`,
`key_pressed("space")`) take string literals; costume/backdrop/sound menus
also accept expressions. `pen_set_color` takes `"#rrggbb"` or a number
(`0xRRGGBB`, or `0xAARRGGBB` for transparency).

Text to Speech (Scratch extension; it needs an internet connection when the
project runs, and speaks only the first 128 characters of each call):

```python
set_voice("tenor")          # ALTO, TENOR, SQUEAK, GIANT, KITTEN (per sprite)
set_language("en")          # en, ja, es, fr, de, ... or "english"; project-wide
speak_and_wait("Pump four, twenty on four.")   # waits until the line is spoken
speak(f"{n} dollars")       # same block (`speak [WORDS]` waits too)
```

The headless harness doesn't call the speech service: `scratchpy run` lists
each spoken line and waits a fixed virtual time per character.

## Writing fast code

* Keep per-frame work in functions so it runs without screen refresh.
* Put lookup tables and textures in `UPPER_CASE` constants (zero blocks).
* `math.floor` over `int()`, `sind` over `math.sin`, `x += 1` (one block).
* Measure with `scratchpy bench` and `scratchpy stats`.
