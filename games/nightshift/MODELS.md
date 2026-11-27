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

Cheap texturing: only within `TEX_DIST` (6 m); beyond, draw the base color.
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
5. Sort hits near→far per column (or far→near paint); depth-test against
   the world z-buffer.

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

`models_env.py` exports flat lists `ENVP_K, ENVP_X, ENVP_Y, ENVP_Z, ENVP_YAW`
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

## 6. Part counts

See the table at the end of `models.py` output: `bin/scratchpy run
games/nightshift/dev/test_models.py` prints it; summary kept in §7 below.

## 7. Model list (kind: name — parts / far parts)

(filled in by the 3D agent as models land)
