# Gas Station Horror Engine Target

## Goal
- Build an original Scratch first-person horror engine inspired by Mast's compact, stage-readable tension and fast maker iteration, without copying its story, map, assets, names, or scares.
- Target the existing Python DSL -> SB3 compiler path; keep all runtime logic Scratch-compatible and list-driven.
- Prioritize a playable, inspectable engine over a one-off scripted scene.

## Core Features
- First-person exploration inside a small midnight gas station: forecourt, shop, office, freezer, restroom hall, and service alley.
- Fixed-height camera with yaw, light pitch, head bob, stamina, interact prompts, doors, drawers, key items, ambient threat state, and scripted scare triggers.
- Runtime feature flags for debug grid, collision outlines, sector labels, trigger visibility, and maker cursor.
- All world content must be data-driven enough to edit without rewriting renderer code.

## Data Pipeline
- Author source maps as Python lists/dicts in `games/gas_station_horror/*.py`, then compile with `python3 compiler/sb3_compiler.py`.
- Convert map data into Scratch lists during setup:
  - `sector_*`: room bounds, light level, floor/ceiling color, ambient sound id.
  - `wall_*`: endpoints, height, material, blocking flag, sector id.
  - `prop_*`: type, position, size, sprite/costume id, interact id.
  - `door_*`: hinge, angle, target angle, lock id, open sound id, blocking hull.
  - `trigger_*`: bounds, one-shot flag, condition id, effect id.
- Keep generated list indexes hidden behind custom blocks; DSL arrays stay 0-based, compiler handles Scratch list indexing.

## Renderer Stages
- Stage 1: update input, camera basis, player movement, interaction, threat timers.
- Stage 2: collect visible sectors and walls by rough distance/frustum checks.
- Stage 3: transform world points to camera space, near/far clip, project to screen.
- Stage 4: draw floor/ceiling bands, then sorted walls, then doors, props, UI overlays, and scare flashes.
- Stage 5: optional maker/debug pass draws editable handles, selected object bounds, collision hulls, and trigger boxes.
- Use pen/stamp primitives only where the compiler can emit stable Scratch blocks; avoid renderer behavior that depends on browser-only extensions.

## Collision
- Player uses a circle/capsule radius against axis-aligned room bounds plus wall/door segment blockers.
- Resolve X and Z separately so sliding along walls works.
- Doors contribute collision while closed or partially open; unlocked open doors animate their blocking segment out of the way.
- Interaction uses a short forward ray with nearest-hit selection for doors, props, pickups, and triggers.
- Triggers are boxes checked after movement resolution, with condition ids for inventory, threat level, and story state.

## Maker Mode
- Press `M` to toggle maker mode at runtime; gameplay pauses except camera look and edit controls.
- Maker mode shows a crosshair pick ray, object labels, grid, collision, and trigger boxes.
- Select nearest object with `E`; cycle object type with `Tab`; duplicate with `C`; delete with `Backspace`; nudge with arrow keys; raise/lower height with `R`/`F`; rotate doors/props with `Q`/`E` when selected.
- Press `P` to print/export the current map lists as compiler-readable text to Scratch variables/lists where possible, or to a debug overlay if direct export is unavailable.
- Maker edits are for rapid layout tuning; source files remain the durable map authority.

## Controls
- `WASD`: move/strafe.
- Mouse-equivalent Scratch keys: left/right arrows turn; up/down arrows adjust pitch slightly.
- `Shift`: sprint while stamina remains.
- `E`: interact or select in maker mode.
- `M`: toggle maker mode.
- `Tab`: cycle maker selection type.
- `C` / `Backspace`: duplicate/delete selected maker object.
- `R` / `F`: raise/lower selected maker object.
- `1`-`4`: toggle debug layers.

## Verification Criteria
- Compiles to SB3 from the project root without manual asset edits.
- Green flag starts at title/menu, enters playable first-person mode, and maintains stable frame pacing on TurboWarp.
- Player can walk all main areas, slide on walls, open/close at least three doors, pick up one key item, and trigger one conditional scare.
- Renderer clips near/far geometry without stretched lines or divide-by-zero artifacts.
- Maker mode opens with `M`, visibly selects/moves at least walls, props, doors, and triggers, then exits back to gameplay without corrupting runtime lists.
- Debug flags can prove collision hulls, trigger boxes, sector ids, and camera frustum are aligned with rendered geometry.
