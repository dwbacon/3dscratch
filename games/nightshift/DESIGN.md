# LAST STOP — design & module contracts

A first-person horror game about a night shift at a gas station, compiled from
Python to Scratch with scratchpy. This document is the contract between the
modules: names, units, ownership. **Change it only through the integrator.**

## 1. Story

**Sam** (the player) starts the night shift at *Last Stop*, a 24/7 gas station
on Route 9 at the edge of the pines. The owner, **Marla**, hired Sam this week
and calls the store phone to check in. Rain all night.

**Ray Kessler** (60s) worked here for twenty years. Ten years ago his son
**Danny**, the night clerk, was killed in a robbery during this shift; it was
never solved. Ray lost the house, lost his mind a little, and has been living
in the storm shed behind the station. He is not supernatural. He is grieving,
paranoid, off his medication, and on the anniversary he becomes convinced the
new night clerk is the man who killed Danny.

### Act 1 — the shift (9:00 PM → 1:00 AM), ordinary with hints
Normal work. Customers come and go. The horror is in the corners:
* a figure standing at pump 4 in the rain, gone when you look again
* a shape on the CCTV monitor behind the store; the restroom door is locked from inside
* Ray comes in, pays for coffee in coins, stares, says "You're not Danny."
* a customer (Gil, unrelated) has a panic episode at the coffee machine; you
  can calm him or throw him out — sets the tone that people here are fragile
* notes in the back: an old schedule with "D. — CLOSE", a newspaper clipping
* Marla on the phone: "If Ray comes around, don't give him anything. Just call me."

### Act 2 — closing (1:00 AM)
Lock the front door, flip the sign, count the drawer, take the trash out back
(the only time you step into the dark alley). Something has been in the dumpster.

### Act 3 — after hours (1:00 → 6:00 AM)
Power fails at ~2:00 (Ray pulled the breaker). Emergency lights only.
Ray is inside. Mechanics:
* **Flashlight** (battery drains), **breaker panel** in the office restores
  power for a while, **CCTV** in the office shows 4 cameras (pumps, sales
  floor, back room, alley) — track where Ray is.
* Ray patrols, listens (running is loud), investigates noises, and hunts on
  sight. Doors can be closed; he can force them slowly.
* **Danny's photo** is somewhere in the back room. If Ray reaches you while you
  hold it and you don't run, he stops.
* Survive until 6:00 AM.

### Endings
1. **Dawn** — survive; police find Ray asleep in the shed.
2. **Danny** — show Ray the photo; he breaks down and leaves the keys on the counter.
3. **Caught** — Ray gets you. (Retry from 1:00 AM.)
4. **Arrested** — hurt or kill customers during the shift; police are waiting at dawn.

Leaving early: walking out the front door during the shift → Sam: "My shift
isn't over yet." (and the door won't let you leave).

## 2. Controls
* **No mouse look** (player decision). W/S forward/back, A/D strafe,
  ←/→ turn, ↑/↓ look up/down, Shift run (loud after hours), C crouch,
  **Space jump** (player request).
* Head bob must stay subtle (player found it annoying): ~1 cm, no yaw sway.
* E interact, Q drop/put away, **left click or R: use held item / attack**,
  F flashlight (act 3), Esc / P pause. Menus: arrows + Enter (mouse clicks also work).

## 3. Units & map (owned by world.py)
* **Meters.** Grid cell = 0.6 m (`CELL`; was 0.5 — the player found the store
  too small). Never hard-code meter positions derived from cells: SPOT_* are
  defined from cell coordinates, so read them by name. Map `MAP_W` × `MAP_H` cells, row-major:
  `cell = cy * MAP_W + cx`, `cx = floor(x / CELL)`, `cy = floor(y / CELL)`.
* x grows right (east), y grows down (south; the road is north at y≈0).
  Yaw 0 = +x, 90 = +y (degrees, Scratch-native trig: `sind/cosd`).
* Eye height 1.62 m (crouch 1.05), player radius 0.25 m, walk 1.4 m/s, run 3.2 m/s.
* Heights: ceiling 3.3 (store), 2.9 (back room), canopy 4.8, shelf 1.8,
  counter 1.0, cooler 2.1, door header 2.1, window sill 0.9, window header 2.3.
* Map legend (world.py `MAP`): `=` road, `_` curb/sidewalk, `,` asphalt (sky),
  `;` asphalt under canopy, `I` pump island (0.15 m), `W` exterior wall,
  `w` interior wall, `G` window (sill + header, glass between), `D` front glass
  door (dynamic), `d` interior door (dynamic), `E` back exit door (dynamic),
  `.` store tile floor, `:` back room concrete, `o` office carpet, `r` restroom
  tile, `S` aisle shelf, `C` cooler, `M` coffee counter, `K` counter/desk,
  `R` cigarette rack, `B` stock shelving, `X` box pallet, `#` void.
* Named spots are constants in world.py (`SPOT_*_X/Y`, meters): register,
  coffee machine, sink, mop closet, punch clock, CCTV desk, breaker panel,
  dumpster, each shelf restock slot, front door, back door, etc.

## 4. Shared runtime state (globals; everyone may read, owners write)

| name | owner | meaning |
|---|---|---|
| `game_state` | ui | `"menu"`, `"settings"`, `"playing"`, `"paused"`, `"ending"` |
| `px, py, pz` | player | player position (m); `pz` = eye height |
| `yaw, pitch` | player | view angles (deg); pitch −45..45 |
| `cam_x, cam_y, cam_z, cam_yaw, horizon` | player | camera used by the renderer (`horizon` = screen y of the horizon, from pitch) |
| `moving, running, crouching` | player | 0/1 |
| `dt` | game | seconds since last frame (≤ 0.1) |
| `clock` | story | game time in minutes after 6 PM (9 PM = 180) |
| `act` | story | 1 shift, 2 closing, 3 after hours, 4 ending |
| `light_level` | story/engine | 0..3: 0 normal, 1 flicker, 2 emergency lights, 3 blackout |
| `flashlight_on` | tasks | 0/1 |
| `held` | tasks | held item: `""`, `"mop"`, `"cup"`, `"box"`, `"bag"`, `"flashlight"`, `"photo"` |
| `prompt` | tasks | interaction prompt text ("" = none), drawn by ui |
| `tiredness` | tasks | 0..100 (coffee lowers it) |
| `health` | npc/tasks | player health 0..100 |
| `noise` | player/tasks | loudness this frame 0..100 (npc hearing) |
| `pick_obj, pick_dist, pick_cell, pick_x, pick_y` | engine | what the crosshair ray hits (see engine API) |
| `subtitle, subtitle_t` | audio | current subtitle text and seconds left |
| `objective` | story | current objective line for the HUD |
| `ending_id` | story | which ending is showing |
| `set_sens, set_volume, set_music, set_subs, set_quality` | ui | settings (0..100, 0/1, 0..2) |
| `customers_hurt, customers_killed` | npc | violence counters (ending 4) |

Module-private globals start with the module prefix: `eng_`, `pl_`, `ui_`,
`aud_`, `npc_`, `task_`, `story_`.

## 5. Objects (owned by engine.py; lists live on the Game sprite)
Parallel lists, index = object id: `obj_k` (kind, −1 = free slot), `obj_x`,
`obj_y`, `obj_z` (base height m), `obj_yaw`, `obj_c1/c2/c3` (variant color
slots → `VARIANT_RGB` index), `obj_anim` (walk swing −1..1), `obj_pose`
(model-specific: 0 normal; people: 1 fallen), `obj_hide` (1 = not drawn).
`spawn_obj(kind, x, y, yaw)` returns an id; `free_obj(i)`.

**Kinds are fixed ids** (models are boxes, see §7):

| id | name | file | id | name | file |
|---|---|---|---|---|---|
| 0 | `K_CUSTOMER` | models_npc | 8 | `K_REGISTER` | models_props |
| 1 | `K_RAY` | models_npc | 9 | `K_BOX` (stock box) | models_props |
| 2 | `K_BODY` (person lying) | models_npc | 10 | `K_TRASHCAN` | models_props |
| 3 | `K_COP` | models_npc | 11 | `K_PUMP` | models_props |
| 4 | `K_MOP` | models_props | 12 | `K_MONITOR` (CCTV) | models_props |
| 5 | `K_BUCKET` | models_props | 13 | `K_PHONE` | models_props |
| 6 | `K_COFFEE_MACHINE` | models_props | 14 | `K_CAR` | models_props |
| 7 | `K_CUP` | models_props | 15 | `K_BAG` (trash bag) | models_props |
| | | | 16 | `K_DUMPSTER` | models_props |
| | | | 17 | `K_PHOTO` | models_props |
| | | | 18 | `K_PUNCH_CLOCK` | models_props |
| | | | 19 | `K_BREAKER` | models_props |
| | | | 20 | `K_SIGN` (open/closed) | models_props |
| | | | 21+ | environment decor (`ENV_MODELS`) | models_env |
| | | | 60+ | 3D viewmodels (`VM_MODELS`): arms + held item | models_vm |

**Decals** (floor marks: spills, water, blood, footprints): lists `dec_x`,
`dec_y`, `dec_r` (radius m), `dec_rgb`, `dec_a` (opacity 0..100, 0 = gone).
`add_decal(x, y, r, rgb, a)` returns an id. Mopping lowers `dec_a`.

## 6. Module APIs

### engine.py + world.py + player.py — Renderer (agent A)
* `engine_init()`; `render_world()` draws the 3D view for the camera globals
  (clears the pen layer first). Target ≤ 12 ms/frame in TurboWarp.
* `pick_center(reach)`: casts the crosshair ray; sets `pick_obj` (nearest object
  id within reach, else −1), `pick_dist`, `pick_cell` (map cell hit or −1),
  `pick_x, pick_y` (hit point on floor/wall, m).
* `walkable(x, y, radius)` → 1/0 against map + closed doors + solid objects.
* `set_door(door_id, open)`, `door_open` list, `DOOR_CELLS` constant.
* `screen_point(x, y, z)` → sets `sp_x, sp_y, sp_d` (screen coords, depth; `sp_d <= 0` = behind).
* `walkable_ex(x, y, radius, ignore)`: walkable() ignoring object id `ignore`
  (an NPC testing its own spot); `cell_blocked(cell)` → 1 for solid cells and closed doors.
* Doors (world.py): ids 0 front, 1 back, 2 office, 3 restroom, 4 exit;
  `DOOR_KIND` (0 glass, 1 wood, 2 steel), `DOOR_X/DOOR_Y` centers (m),
  `DOOR_OPEN_DEFAULT`, `DOOR_ID[cell]` (−1 = not a door).
* `spawn_obj(kind, x, y, yaw)` → id, `free_obj(i)`, `add_decal(x, y, r, color, alpha)`.
* `set_quality` 0/1/2 → `QUALITY_COLS` = 96 / 120 / 160 ray columns.
* `player_init()`, `player_update()`: WASD move, arrow keys look (no mouse),
  Space jump (`airborne`, `pl_vz`, `pl_jz`), subtle head bob (`pl_bob`),
  footstep `noise`, collision; sets the camera globals.
* Viewmodel (3D hands, kinds 60–68): `draw_viewmodel()`; empty hands stay at
  your sides, off screen; held items (mop, flashlight, box, cup) are shown.
* **Round 3 (WORLD).** The map tables (`TYPE`, `LO`, `SOLID`, ...) stay compile-time
  constants (the original map). Live state is in engine lists:
  * Map mutation: `map_set_cell(cx, cy, ty)` (ty = a LEGEND index such as `TY_INT_WALL` or
    `LEGEND.index("w")`, folded at compile time; the cell borrows faces/floor from the nearest
    cell of that type, a door type shares that door's state), `map_restore_cell(cx, cy)`,
    `map_restore_all()`, `map_snapshot()` (new game: also windows, water, teleports, breakers),
    `shelf_shift(run, dx, dy)` (runs `SHELF_X0..` in world.py: 0-2 aisles, 3-4 stock shelving,
    5 pallet; `(run, 0, 0)` puts it back; decor on the run moves along). Live truth:
    `m_solid[c]`, `map_type(c)`, `map_lo(c)`; `map_version` +1 on every change (NPC grids).
  * Loop hallway: `teleport_zone(x0, y0, x1, y1, dx, dy)` → id (player inside the rectangle is
    moved by (dx, dy) m in player_update, before the camera: no pop), `teleport_set(id, on)`,
    `teleport_clear()`, `tele_count`, `tele_last`.
  * Breakers: `zone_power[z]` / `zone_set_power(z, on)`: 0 sales floor, 1 back room,
    2 office + restroom, 3 canopy/outside; an unpowered zone is lit like light state 2.
    Full blackout in any act: `light_level` 2 (emergency only) or 3 (flashlight only).
  * Front windows: `window_set_state(pane_or_cell, 0 intact / 1 smashed / 2 boarded)`,
    `win_state[pane]`, pane = cx // 2 on row `WIN_ROW`, `WIN_CELLS`.
  * Flooding: `flood_set(0..100)` (stock room, spreads from the back exit), `flood_level`,
    `flood_at(x, y)`, `SPOT_DRAIN_X/Y`.
  * Outside the grid: Route 9 and the land north are drawn as bands along x (`OUT_*`):
    lanes `ROAD_LANE_Y = [-1.9, -5.3]` (eastbound, westbound), centre `ROAD_CENTER_Y`, a street
    lamp at `STREET_LAMP_X/Y`, barn + silo silhouettes, the truck lane x 28.8-33.6. Objects off
    the grid are drawn and lit by `out_light(x, y)`. Cameras must stay inside the grid.
  * Model hooks: `obj_pose` 10+p parts show only for pose p; face textures `FACE_TEX[obj_pose]`.

### Text rule (decided by the player): no speech bubbles, ever
All text — prompts, interaction hints, subtitles, menus, notes, HUD, endings —
is drawn with the pen from a **pixel font sprite sheet** (`assets/font.png`,
made by art; glyphs baked into a list at compile time by `font.py`). The old
HUD bubble sprite is a stand-in until the UI lands.

### ui.py + font.py — UI (agent D)
* `draw_text(text, x, y, size, rgb)`, `text_width(text, size)`, `draw_text_center(text, cx, y, size, rgb)`.
* `ui_init()`, `ui_update()` (menus/settings/pause input; sets `game_state`),
  `ui_draw()` (menu screens or HUD: crosshair, `prompt`, `objective`, clock,
  `subtitle`, tiredness vignette, health, damage flash, ending screens).
* `ui_notify(text)` — a short toast.

### audio.py — Audio (agent C)
* Sounds live on dedicated sprites defined in audio.py. One-shots from any
  code: `sfx(name)` (sets `aud_req` + broadcasts; must never block).
* `play_line(line_id)` — narration/dialogue from `script_lines.py`; sets
  `subtitle`/`subtitle_t`; queue if busy.
* `set_music(track)` — `"none"`, `"menu"`, `"shift"`, `"tension"`, `"night"`, `"chase"`, `"ending"`.
* `ambience(name)` — looping bed: `"store"` (fluorescent hum + fridge), `"rain"`, `"blackout"`.
* Assets generated by `make_audio.py` into `assets/audio/` (WAV 22.05 kHz mono
  for voice/SFX, MP3 for music) — committed.

### npc.py + models_npc.py — NPCs (agent E)
* `npc_init()`, `npc_update()`; customer lifecycle (car arrives → enter → browse
  → queue at register → wait for checkout → pay → leave), reactions to being
  hit (`npc_hit(i, damage)`), Ray behaviour (act 1 glimpses, act 3 hunter).
* `npc_waiting_at_register()` → id of the customer waiting to pay or −1;
  `npc_checkout_done(i)`.
* Grid BFS pathfinding on the map.

### tasks.py + models_props.py — Interaction & jobs (agent F)
* `tasks_init()`, `tasks_update()`: crosshair interaction (`prompt`, E), held
  items, left-click use/attack (calls `npc_hit`), jobs: clock in, coffee,
  checkout at the register, restock, mop spill (mop + bucket + water at sink),
  trash, lock up; act 3 tools (flashlight, breaker, CCTV view, doors, photo).
* Viewmodel: **3D hands** (player request — no flat hand sprites). Tasks sets
  `vm_kind` (viewmodel model kind, −1 = none) and camera-space offsets
  `vm_fwd, vm_left, vm_up` (m), `vm_yaw, vm_pitch` (deg) each frame for sway,
  swings, drinking, etc.; the renderer draws that model last, on top, lit by
  the player's cell (+ flashlight). Models in `models_vm.py` (3D agent).
  **Empty hands are at your sides — not on screen** (player note). Hands only
  appear when carrying something, when reaching to interact (a quick reach-in
  and back for E presses: pick up, press a button, open a door), and when
  punching (fist comes up, then drops out of view).
* `task_done(name)` → 1 if finished (`"clock_in"`, `"coffee"`, `"restock"`,
  `"mop"`, `"checkout"`, `"trash"`, `"lock_up"`, `"breaker"`).

### story.py + script_lines.py — Director (agent G)
* `story_init()`, `story_update()`: clock, acts, objectives, scheduled events
  (customer arrivals via `npc_schedule(...)`, scares, phone calls, power
  failure), endings, the "shift isn't over" door rule.
* `script_lines.py`: every spoken/subtitled line `LINES` with ids.

### art — Art (agent B)
* `make_textures.py` → `assets/walls.png` (32×32 tiles, see `WALL_TILES` in
  `art.py`), `assets/hands_*.png` viewmodel costumes, UI images.
* `art.py`: tile ids (`T_BRICK`, `T_SHELF`, …) and costume names.
* **Human scale**: a 32 px tile covers 1 m × 1 m of wall. Products on a shelf
  face are ~20 cm. Doors 0.9 m wide, 2.1 m tall.

### game.py — integration (integrator)
Sprite layout, main loop, `dt`, ordering:
`ui_update → (playing) player_update → story_update → npc_update → tasks_update → render_world → npc/tasks overlays → ui_draw`.

## 7. 3D models (owned by the 3D MODELS agent: models_npc.py, models_props.py, models_env.py)
Gameplay agents (NPC, tasks) place and animate models but do not design them.
The renderer supports, beyond plain boxes (format negotiated between the 3D
and renderer agents and documented here by them):
* **textured faces**: a face color can instead be a tile id in
  `assets/model_tex.png` (16x16 tiles, made by the 3D agent following the art
  agent's palette/style in ART.md),
* **8-sided prisms** for round things (cups, buckets, poles, limbs),
* **LOD**: parts flagged as detail are skipped beyond a distance.
Budget: people ≤ 14 parts, props ≤ 10, environment decor drawn only nearby.

### Original box format
A model is a list of boxes `(cx, cy, hl, hw, z0, z1, side, top, anim)` in
meters, local x = forward. `side`/`top` are `(r, g, b)` tuples or a negative
slot (−1/−2/−3 → `obj_c1/c2/c3` → `VARIANT_RGB[...]`). `anim`: 0 static,
1/−1 swings with `obj_anim` (legs/arms), 2 hidden unless `obj_pose == 1`.
`models_npc.py` defines `NPC_MODELS` (kinds 0–3) and `VARIANT_RGB`;
`models_props.py` defines `PROP_MODELS` (kinds 4–20). world.py concatenates
them and precomputes lighting/fog per box (no runtime color math).

## 8. Rules for every module
* Keep your module compiling at all times; build with
  `bin/scratchpy build games/nightshift/game.py -o /tmp/<you>.sb3`.
* Test your part with your own entry file `games/nightshift/dev/test_<you>.py`
  and `bin/scratchpy run ... --png`; don't start long-running servers.
* Do not edit `compiler/`, `scratchpy/`, `runtime/` or other agents' files.
  If the compiler blocks you, write a minimal repro to
  `games/nightshift/dev/compiler_issues/<topic>.py` and work around it.
* Never commit; the integrator commits.
* Performance budget per frame (TurboWarp): render 12 ms, everything else 4 ms.
