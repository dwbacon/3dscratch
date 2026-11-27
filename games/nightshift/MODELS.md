# LAST STOP — 3D model format (3D models agent ↔ renderer)

Owner: 3D models agent (`models_npc.py`, `models_props.py`, `models_env.py`,
`models_tex.py`, `models.py`, `assets/model_tex.png`, `make_model_tex.py`).
The renderer (engine.py / world.py) only reads the **flat lists exported by
`models.py`** — never the nested model tuples (those are compile-time only).

```python
from models import *        # world.py, replacing its own "3D models" block (same names)
from models_place import *  # engine.py (decor placements; needs world's CELL / SPOT_*)
```

`models.py` has zero blocks and does **not** import world.py, so it can go at
the top of world.py. It exports every name world.py's interim block defines
(`N_KINDS, MODEL_*, MP_*, N_MPAL, VARIANT_SKIN`) plus the extensions, and
`MPAL_RGB` (nested `[r, g, b]` per palette entry, compile-time only) so world.py
can keep building its own lit table: `MPAL_C = [rgb(...MPAL_RGB[p]...) for L ... for p ...]`.
**Switch-over for the renderer:** delete world.py's `_MODELS ... MP_GLOW` lines
(keep `MPAL_C`/`E_GLOW`, computed from `MPAL_RGB`), add `from models import *`.
That also brings kinds 21–48 (decor, customer builds) and 60–68 (viewmodels),
and real texture base colors instead of gray.
A working reference implementation of everything here (column drawing,
prisms, yaw offsets, textures, LOD, glow, bottom faces) lives in
`dev/model_view.py` (used by `dev/test_models.py`). Copy freely.

## 1. Authoring format (in the model files; renderer does not need this)

A model is a list of parts. A part is a 9-tuple (legacy, still valid) or a
12-tuple:

```
(cx, cy, hl, hw, z0, z1, side, top, anim, shape, yaw, flags)
```

* meters; local **x = forward** (the face the player sees when the object is
  spawned facing him), **+y = the object's right** (world y grows south, yaw
  90 = +y, so +y is clockwise of +x); z relative to `obj_z`.
* `hl, hw`: half extents along local x / y. `z0..z1`: bottom/top.
* `shape`: 0 box, 1 eight-sided prism (vertical axis) inscribed in the box.
* `yaw`: degrees, rotates the part about its own center (cx, cy).
* `flags`: bit 1 = LOD detail (only drawn within `LOD_DIST`), bit 2 = glow
  (emissive: screens, lamps, neon), bit 4 = texture wraps all four sides.
* `anim`: 0 static; any value with |a| < 2 = swing factor (offset along local
  x = `obj_anim * a * 0.09` m; legs ±1, hands ±1.3, upper legs ±0.5);
  2 = drawn only when `obj_pose == 1`; 3 = drawn only when `obj_pose != 1`.
* `side` / `top` color: `(r, g, b)`; a variant slot `-1/-2/-3` (→ `obj_c1/2/3`)
  or `-4` (skin: palette `obj_c3 + VARIANT_SKIN`); a texture tile id
  `TX_* (>= 100)`; or `(TX_*, base)` = texture with an explicit base color
  (rgb or slot). Textures apply to the **front (+x) side face only** unless
  flag 4; other faces and transparent texels use the base color (default base
  = the tile's own average, `TEX_BASE`). A texture on `top` is drawn as its base.

## 2. What the renderer reads (flat lists, `models.py`)

Per kind `k` (0 .. `N_KINDS-1`; 0–3 `NPC_MODELS`, 4–20 `PROP_MODELS`, 21+ `ENV_MODELS`):

| list | meaning |
|---|---|
| `MODEL_FIRST[k]`, `MODEL_COUNT[k]` | part range |
| `MODEL_COUNT_FAR[k]` | parts drawn beyond `LOD_DIST` (LOD parts are sorted **last**, so far = `first .. first+count_far`) — zero per-part cost |
| `MODEL_RADIUS[k]` | xy bounding radius around the object origin (culling, column range) |
| `MODEL_TOP[k]` | max z1 (picking / culling) |
| `MODEL_SOLID[k]` | collision radius for `walkable` (0 = walk through) |
| `MODEL_DRAW_DIST[k]` | don't draw beyond this distance (small decor 7–10 m, cars 40 m) |

Per part `b` (`MODEL_FIRST[k] <= b < MODEL_FIRST[k] + MODEL_COUNT[k]`):

| list | meaning |
|---|---|
| `MP_CX, MP_CY, MP_HL, MP_HW, MP_Z0, MP_Z1` | geometry (m) |
| `MP_SWING` | meters of x offset per unit `obj_anim` (0 = static): `bx = MP_CX[b] + obj_anim[i] * MP_SWING[b]` |
| `MP_POSE` | 0 always, 1 only when `obj_pose == 1`, 2 only when `obj_pose != 1` |
| `MP_SHAPE` | 0 box, 1 octagonal prism |
| `MP_DIAG` | prism: half extent along the two diagonals (`sqrt((hl²+hw²)/2)`) |
| `MP_ROT`, `MP_COS`, `MP_SIN` | part yaw: `MP_ROT` 0/1, cos/sin of the yaw offset |
| `MP_SIDE`, `MP_TOP` | color = palette index `>= 0`, or slot `-1/-2/-3` (= `obj_c1/2/3`, already a palette index), `-4` = `obj_c3 + VARIANT_SKIN` |
| `MP_TEX` | texture tile id for the side face(s), −1 = none |
| `MP_TEXALL` | 1 = texture on all four sides, 0 = front (+x) only |
| `MP_GLOW` | 1 = emissive (no face shading, half fog, stays lit in blackout if you want) |

**Palette** (`N_MPAL` entries, `MPAL_R/G/B`): entries `0 .. len(VARIANT_RGB)-1`
are exactly `VARIANT_RGB`, so a slot value *is* a palette index. Precompute
shading once, like city3d's `PART`:
`MPAL_C[(light * FOG_LEVELS + fog) * N_MPAL + p]` with your 4 face lights
(+x, −x, +y, −y) plus a top row (and a glow row if you like).

**Textures** (`model_tex.png`, 16×16 tiles in an 8-wide grid):
`MTEX[tile * 256 + v * 16 + u]` = palette index, or −1 (transparent → the
part's base color). Row `v = 0` is the **top** (`z1`), `v = 15` the bottom
(`z0`). `u = 0` is at the **viewer's left** when facing the face. For the
front (+x) face: `u = floor(16 * (cy + hw - y_hit) / (2 hw))` (local y of the
hit point). Back (−x): `(y_hit - (cy - hw))`; +y side: `(x_hit - (cx - hl)) / 2hl`;
−y side: `(cx + hl - x_hit) / 2hl`. Prisms: treat the octagon like its box
(front = hit normal mostly +x). `TEX_BASE_IDX[tile]` = palette index of the
tile's base color.

Cheap texturing: texture a face when it is more than ~12 px tall on screen
(and closer than `2.5 * TEX_DIST`); otherwise draw the base color. A distance-only
cutoff (6 m) leaves big faces (car glass, pump, end caps) untextured too early.
Per column: walk the 16 rows top→bottom, merge equal runs into one stroke;
when the face is < ~24 px tall, step 2 rows at a time.

**Constants**: `LOD_DIST = 4.0`, `TEX_DIST = 6.0`, `VARIANT_SKIN = 16`.

## 3. Drawing per screen column (summary of dev/model_view.py)

As city3d `draw_object`: transform the ray into the object frame once per
column, then per part:
1. `bx = MP_CX + obj_anim * MP_SWING`; skip on `MP_POSE` mismatch.
2. If `MP_ROT`: rotate ray origin (relative to (bx, cy)) and direction by
   −yaw (4 multiplies).
3. Box slabs x/y → (tn, tf, normal). Prism: additionally the two diagonal
   slabs `(x ± y)/√2` with half extent `MP_DIAG` (2 more slab tests).
4. Side face stroke `z0..z1` at `tn`; top face if `z1 < cam_z` (to `tf`);
   **bottom face** if `z0 > cam_z` (signs, cap brims, ceiling lights):
   color = top color, darker light row.
5. Sort hits far→near per column (painter), **except a part standing on
   top of another (`e.z0 >= b.z1`) when the eye is above `b.z1`: draw it after
   `b`**, otherwise b's top face (which spans its whole footprint) paints over
   it — the car cabin vanishes into the body, lids into bins, the register
   screen into its base. The insertion loop in dev/model_view.py:
   ```
   while j > 0:
       e = hit_b[j - 1]
       if MP_Z0[e] >= MP_Z1[b] - 0.002 and eye > MP_Z1[b]: j -= 1     # e on b: e later
       elif MP_Z0[b] >= MP_Z1[e] - 0.002 and eye > MP_Z1[e]: break    # b on e: b later
       elif hits[j - 1] < tn: j -= 1
       else: break
   ```
   (`eye = cam_z - obj_z`.) Depth-test against the world z-buffer.
6. Strokes: keep the round pen cap inside the span (`y0 + cap .. y1 - cap`,
   a dot for spans shorter than the pen) so 1–2 px texel rows and stacked
   parts don't bleed 2–3 px into each other (`mv_stroke`).

Fallbacks if something isn't implemented: prism → draw as box (looks
chunky, fine); `MP_ROT` → ignore (axis-aligned); texture → base color
(`MP_SIDE` is always a valid color); glow → normal shading; LOD → draw all.

## 3b. Viewmodels (kinds 60–68, `models_vm.py`)

Authored in camera space (x forward, y LEFT, z up from the eye); `VM_MODELS`
already converts them to the common format, so they draw like any object
placed at the camera: `obj_x/y = cam_x/y`, `obj_z = cam_z` (+ bob/slide
offsets), `obj_yaw = cam_yaw`, horizon = 0 (screen-fixed, no pitch), no
z-buffer, drawn last. Kinds: 60 `K_VM_REACH` (right hand reaching, fingers
open), 61 mop (both hands, diagonal handle, head bottom right), 62 cup,
63 box, 64 bag, 65 flashlight (lens glows), 66 photo, 67 bucket, 68 `K_VM_FIST`.
`VM_HELD_NAMES`/`VM_HELD_KINDS` map `held` to a kind. Parts sit 0.2–0.9 m from
the eye: use `NEAR` ≤ 0.05 and skip `MODEL_DRAW_DIST`/LOD for them.

## 4. People and poses

* Every person faces +x; legs, arms, hands, shoes swing with `obj_anim`
  (−1..1, the NPC agent drives it with a sine of walk phase).
* Colors: `obj_c1` top/jacket, `obj_c2` pants, `obj_c3` hair/cap (skin tone
  is paired with c3 through `VARIANT_SKIN`; see `VARIANT_RGB` comments).
* Fallen: `obj_pose = 1` is **not** a rotation; the NPC agent switches the
  object's kind to `K_BODY` (2), keeping the colors (`K_BODY` uses the same
  slots). `K_BODY` lies along local x, head at +x.
* Customer builds are separate kinds (all use the same slots and anim):
  `K_CUSTOMER` (0, average 1.75 m, jacket), and in `models_env.py`
  `K_CUST_TALL` (1.88 m, long coat), `K_CUST_HOODIE` (1.70, hood), `K_CUST_CAP`
  (1.65, ball cap, short), `K_CUST_HEAVY` (1.78, heavy build). Use
  `CUSTOMER_KINDS` (flat list) to pick one.

## 5. Environment decor (`ENV_PLACEMENTS`)

`models_place.py` exports flat lists `ENVP_K, ENVP_X, ENVP_Y, ENVP_Z, ENVP_YAW`
(`N_ENVP` entries) built from `ENV_PLACEMENTS` = (kind, x, y, z, yaw) using
world.py `SPOT_*` / cell coordinates. Spawn them once in `engine_init`:

```python
for e in range(N_ENVP):
    i = spawn_obj(ENVP_K[e], ENVP_X[e], ENVP_Y[e], ENVP_YAW[e])
    obj_z[i] = ENVP_Z[e]
```

`K_WET_SIGN` (caution wet floor) is not placed; tasks spawns it at a spill.
Ceiling fixtures (`K_CEIL_LIGHT`) are placed too; if the renderer draws its
own lights, drop the kind from the loop (`if ENVP_K[e] != K_CEIL_LIGHT`).

## 6. Renderer status (engine.py, checked by the 3D agent)

| feature | engine.py |
|---|---|
| flat lists from models.py, decor spawn, viewmodels (`draw_vm`) | yes |
| boxes, swing, pose, glow, top + bottom faces | yes |
| prisms (`MP_SHAPE`), part yaw (`MP_ROT`) | yes |
| textures (`MTEX`, front / all sides) | yes (distance cutoff `TEX_DIST`; see §2 note) |
| LOD (`MODEL_COUNT_FAR`) | yes |
| stacked-part draw order (§3 step 5) | **not yet** — car cabin / lids get overdrawn |
| cap-inside strokes (§3 step 6) | n/a (engine has its own clipped strokes) |

## 6b. Content pass 2 (kinds 49-59 and 69-98)

* Kinds 49-59 are appended to `ENV_MODELS`; 69-98 live in `ENV2_MODELS` (`ENV2_FIRST_KIND = 69`),
  after the viewmodels, so models.py pads 60..68 and appends them. Next free kind: 99.
* **Floor-anchored decor**: most new decor is authored at its absolute height (a radio on the
  1.0 m counter has z 1.0..1.15) and placed with obj_z = 0, so tasks.py's crosshair picking
  (which scores objects at obj_z) never prefers it over the note / radio / phone spot it sits
  on. Exceptions (placed at their height): `K_WALL_CAM` (CCTV_Z), `K_EMERG_LIGHT` (~2.4 m), and
  outdoor things on the island / curb (obj_z 0.15 / 0.12). Spawn `K_COINS`, `K_KEYS`,
  `K_SODA_CUP` with obj_z = 0.
* `ENV_SOLID_K/R` and `ENV_DRAW_K/D` (models_env.py) set collision radius and draw distance:
  6 m small counter/desk/wall items, 9 m room fill, 22 m outdoor medium, 40 m poles/cars.
  Existing indoor decor (end caps, racks, ladder, sinks, ...) now draws to 12 m.
* `K_KEY_HOOK` pose 1 = store keys gone. Story wiring requests: CONTENT.md.

## 7. Model list and part counts

Budgets: people/viewmodels ≤ 14 parts, props/decor ≤ 10. "far" = parts drawn
beyond `LOD_DIST` (people drop shoes, hands, neck). Regenerate with
`python3 games/nightshift/dev/model_stats.py`.

Per-frame cost estimate: a person at 3 m covers ~15 columns × 14 parts ≈ 210
part tests; at > 4 m ~10 columns × 9 parts. 25 visible objects (5 people, 20
props/decor of 2–9 parts, most far and narrow) ≈ 1500–2500 part tests per
frame. Small decor has `MODEL_DRAW_DIST` 10 m, ceiling lights 25 m.

| kind | name | parts | far | size x*y*z (m) | features |
|---|---|---|---|---|---|
| 0 | K_CUSTOMER | 14 | 9 | 0.30*0.58*1.77 | prism tex swing |
| 1 | K_RAY | 14 | 10 | 0.43*0.73*1.84 | prism tex swing |
| 2 | K_BODY | 11 | 7 | 1.73*0.95*0.22 | prism yaw |
| 3 | K_COP | 14 | 10 | 0.32*0.63*1.86 | prism tex swing |
| 4 | K_MOP | 5 | 4 | 0.20*0.30*1.44 | prism yaw |
| 5 | K_BUCKET | 7 | 6 | 0.50*0.38*0.97 | prism |
| 6 | K_COFFEE_MACHINE | 9 | 7 | 0.40*0.44*0.66 | prism tex |
| 7 | K_CUP | 4 | 3 | 0.09*0.09*0.40 | prism tex pose |
| 8 | K_REGISTER | 9 | 8 | 0.61*0.43*0.45 | yaw tex glow pose |
| 9 | K_BOX | 3 | 2 | 0.50*0.36*0.30 | tex |
| 10 | K_TRASHCAN | 4 | 3 | 0.47*0.47*0.88 | tex pose |
| 11 | K_PUMP | 9 | 7 | 0.64*0.90*1.95 | prism yaw tex glow |
| 12 | K_MONITOR | 7 | 6 | 0.50*0.58*0.44 | tex glow |
| 13 | K_PHONE | 5 | 3 | 0.23*0.25*0.10 | prism tex |
| 14 | K_CAR | 9 | 8 | 4.54*1.92*1.40 | yaw tex |
| 15 | K_BAG | 4 | 3 | 0.44*0.42*0.57 | prism yaw tex |
| 16 | K_DUMPSTER | 9 | 7 | 1.33*2.12*1.85 | prism tex pose |
| 17 | K_PHOTO | 3 | 2 | 0.10*0.18*0.23 | tex |
| 18 | K_PUNCH_CLOCK | 5 | 2 | 0.16*0.53*0.46 | tex |
| 19 | K_BREAKER | 5 | 4 | 0.57*0.48*1.30 | tex pose |
| 20 | K_SIGN | 5 | 3 | 0.04*0.80*0.60 | tex glow pose |
| 21 | K_CUST_TALL | 14 | 9 | 0.31*0.58*1.90 | prism tex swing |
| 22 | K_CUST_HOODIE | 14 | 9 | 0.32*0.58*1.73 | prism tex swing |
| 23 | K_CUST_CAP | 14 | 10 | 0.31*0.58*1.68 | prism tex swing |
| 24 | K_CUST_HEAVY | 14 | 9 | 0.35*0.68*1.80 | prism tex swing |
| 25 | K_CEIL_LIGHT | 2 | 2 | 1.24*0.64*0.09 | glow |
| 26 | K_ENDCAP_CANS | 9 | 8 | 0.72*1.20*1.85 | tex |
| 27 | K_ENDCAP_OIL | 8 | 8 | 0.46*1.20*1.85 | tex |
| 28 | K_LOTTERY | 2 | 2 | 0.22*0.48*0.44 | tex |
| 29 | K_GUM_RACK | 2 | 1 | 0.20*0.44*0.30 | tex |
| 30 | K_TIP_JAR | 2 | 1 | 0.12*0.12*0.18 | prism tex |
| 31 | K_CHIP_RACK | 5 | 4 | 0.40*0.66*1.68 | tex |
| 32 | K_NEWS_RACK | 2 | 2 | 0.38*0.60*0.85 | tex |
| 33 | K_ATM | 3 | 2 | 0.68*0.66*1.75 | tex glow |
| 34 | K_WET_SIGN | 3 | 3 | 0.14*0.30*0.66 | yaw tex |
| 35 | K_ICE_CHEST | 3 | 2 | 0.84*1.54*1.18 | tex |
| 36 | K_AIR_PUMP | 3 | 2 | 0.32*0.36*1.15 | prism tex |
| 37 | K_PILLAR | 3 | 3 | 0.52*0.52*4.80 | tex glow |
| 38 | K_BENCH | 4 | 4 | 0.40*1.50*0.85 |  |
| 39 | K_MOP_SINK | 5 | 3 | 0.56*0.64*0.96 |  |
| 40 | K_LADDER | 6 | 5 | 0.14*0.49*1.88 |  |
| 41 | K_CRATES | 4 | 4 | 0.84*0.74*0.56 | yaw tex |
| 42 | K_OFFICE_CHAIR | 6 | 4 | 0.56*0.56*1.05 | prism yaw |
| 43 | K_FILE_CAB | 2 | 1 | 0.64*0.46*1.40 | yaw tex |
| 44 | K_NOTE_BOARD | 1 | 1 | 0.02*0.26*0.34 | tex |
| 45 | K_SINK | 4 | 3 | 0.44*0.54*1.00 | prism |
| 46 | K_TOILET | 4 | 3 | 0.65*0.44*0.80 | prism |
| 47 | K_EXIT_SIGN | 1 | 1 | 0.06*0.34*0.16 | tex glow |
| 48 | K_TRASH_OUT | 2 | 2 | 0.56*0.56*0.96 | prism |
| 49 | K_RADIO | 4 | 2 | 0.14*0.34*0.46 | prism tex |
| 50 | K_WALL_CAM | 6 | 4 | 0.47*0.13*0.17 | glow |
| 51 | K_EMERG_LIGHT | 5 | 3 | 0.17*0.34*0.20 | prism yaw tex |
| 52 | K_STICKY_NOTE | 4 | 2 | 0.19*0.15*0.03 | prism yaw tex |
| 53 | K_QUIT_NOTE | 5 | 3 | 0.98*0.44*0.39 | yaw |
| 54 | K_CLIPPING | 3 | 1 | 0.01*0.21*0.32 | prism tex |
| 55 | K_PILL_BOTTLE | 4 | 3 | 0.24*0.17*0.15 | prism yaw tex |
| 56 | K_COINS | 4 | 3 | 0.09*0.11*0.01 | prism |
| 57 | K_KEYS | 5 | 4 | 0.16*0.09*0.01 | prism yaw |
| 58 | K_SODA_CUP | 5 | 3 | 0.44*0.27*0.09 | prism yaw tex |
| 59 | K_TORN_BAGS | 7 | 5 | 1.03*0.78*0.34 | prism yaw tex |
| 60 | K_VM_REACH | 9 | 9 | 0.49*0.16*0.15 | prism yaw |
| 61 | K_VM_MOP | 13 | 13 | 0.39*0.57*0.41 | prism yaw |
| 62 | K_VM_CUP | 8 | 8 | 0.29*0.17*0.22 | prism yaw tex |
| 63 | K_VM_BOX | 8 | 6 | 0.49*0.57*0.29 | prism yaw tex |
| 64 | K_VM_BAG | 7 | 7 | 0.55*0.33*0.52 | prism yaw tex |
| 65 | K_VM_FLASHLIGHT | 7 | 6 | 0.46*0.14*0.15 | prism yaw glow |
| 66 | K_VM_PHOTO | 8 | 6 | 0.26*0.40*0.29 | prism yaw tex |
| 67 | K_VM_BUCKET | 7 | 6 | 0.70*0.32*0.38 | prism |
| 68 | K_VM_FIST | 6 | 5 | 0.43*0.14*0.16 | prism yaw |
| 69 | K_PALLET_BOXES | 4 | 3 | 1.24*1.00*1.25 | yaw tex |
| 70 | K_HAND_TRUCK | 7 | 7 | 0.47*0.51*1.27 | prism |
| 71 | K_BOX_STACK | 4 | 4 | 0.60*0.93*0.92 | yaw tex |
| 72 | K_SQUEEGEE | 6 | 5 | 0.28*0.27*1.33 | prism yaw tex |
| 73 | K_LIGHT_POLE | 5 | 5 | 1.72*0.50*7.00 | prism glow |
| 74 | K_PARKED_CAR | 9 | 8 | 4.54*1.92*1.40 | yaw tex |
| 75 | K_FLOOR_MAT | 2 | 2 | 0.92*1.52*0.01 |  |
| 76 | K_CANDY_RACK | 3 | 3 | 0.27*0.52*0.96 | tex |
| 77 | K_DESK_CLUTTER | 9 | 5 | 0.44*0.76*0.30 | prism yaw tex |
| 78 | K_DESK_LAMP | 4 | 4 | 0.23*0.14*0.43 | prism glow |
| 79 | K_TOWEL_DISP | 2 | 1 | 0.13*0.30*0.52 | tex |
| 80 | K_SMALL_BIN | 3 | 2 | 0.28*0.28*0.36 | prism yaw |
| 81 | K_BEDROLL | 4 | 4 | 2.00*0.84*0.23 | yaw tex |
| 82 | K_SHED_CLUTTER | 8 | 7 | 0.83*0.57*0.52 | prism yaw tex glow |
| 83 | K_NEWS_BOX | 3 | 3 | 0.46*0.52*1.04 | tex |
| 84 | K_FRAMES | 3 | 2 | 0.02*0.82*0.46 | tex |
| 85 | K_KEY_HOOK | 4 | 3 | 0.04*0.24*0.22 | tex pose |
| 86 | K_FIRE_EXT | 5 | 3 | 0.17*0.20*0.97 | prism tex |
| 87 | K_UMBRELLA_BIN | 6 | 4 | 0.33*0.32*0.98 | prism |
| 88 | K_COP_CAR | 10 | 10 | 4.42*3.01*1.50 | yaw tex glow |
| 89 | K_POLE_SIGN | 6 | 6 | 0.60*2.16*6.70 | prism tex glow |
| 90 | K_UTILITY_POLE | 5 | 3 | 0.53*1.70*7.60 | prism |
| 91 | K_CONDIMENTS | 7 | 6 | 0.16*0.74*0.17 | prism |
| 92 | K_PUMP_N1 | 2 | 2 | 0.04*0.30*0.41 | tex |
| 93 | K_PUMP_N2 | 2 | 2 | 0.04*0.30*0.41 | tex |
| 94 | K_PUMP_N3 | 2 | 2 | 0.04*0.30*0.41 | tex |
| 95 | K_PUMP_N4 | 2 | 2 | 0.04*0.30*0.41 | tex |
| 96 | K_ROUTE_SIGN | 2 | 2 | 0.07*0.60*2.30 | tex |
| 97 | K_JERKY_STAND | 3 | 2 | 0.21*0.26*0.38 | tex |
| 98 | K_OLD_SCHEDULE | 3 | 1 | 0.01*0.22*0.35 | prism tex |

Showroom: `bin/scratchpy run games/nightshift/dev/test_models.py --frames 24 --png out.png --png-every 1`
(one page per frame: people front/3/4/back, close-ups, props, pose variants,
pump/car/dumpster, decor, pages 12-17 the content-pass models, then the 9 viewmodels).
In-engine check of the placements: `bin/scratchpy run games/nightshift/dev/test_content.py --frames 30 --full --png out.png --png-every 2`.

### Renderer notes (round 2)
* Per-face wall tables `FACE_*` are baked at compile time; glass overlays (`GLASS_CT`) draw
  signs/handprints on windows after objects; floors use `FQ`/`FMC`/`FMT` (near quadrant,
  mid cell, far type colors); textured decals use `DEC_*`.
* `render_world` reads `act`: act >= 3 swaps to the act-3 tile rows (handprints, DANNY door, mirror).
* Measure frame cost with `dev/bench_game.py` (skips the menu, turns at five spots);
  `bench game.py` alone only measures the menu.
