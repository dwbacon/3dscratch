# Goal for the 4-hour autonomous block

**By the time the player is back: one complete, playable night.**

Title menu → act 1 shift (every job, customers, Ray in the corners, Gil's
episode, Marla's calls) → act 2 closing (lock up, trash in the alley) →
act 3 after hours (blackout, breaker, CCTV, flashlight, Ray stalking and
hunting, the photo) → all four endings reachable. Textured, lit and dressed
rooms; 3D people, props and hands; voiced narration with subtitles; 30 fps.

## Definition of done (checked by the integrator)
- [x] Full game builds and validates; `.sb3` on the Desktop; committed + pushed
- [x] Automated playthrough bot (`dev/playtest.py`) drives a whole night through
      the real game code and reaches each ending (dawn, Danny, caught, arrested)
- [x] Browser check at 30 fps in TurboWarp; screenshots of every area and act
- [x] Every room dressed: sales floor, counter, coffee bar, coolers, stock room,
      office, restroom, alley, forecourt (art + 3D decor), no empty rooms
- [x] Art and models keep up with the story: every story beat has the
      textures/props it references (photo, notes, dumpster, shed, CCTV, phone,
      radio, breaker, emergency lights, Ray's handprints in act 3...)
- [x] No speech bubbles; all text pen-drawn and crisp; consistent prompts "[E] ..."
- [x] Rendering: no cap beading, no floating objects, no black holes
- [x] Compiler: function locals follow Python rules (assigned → local unless `global`)

## Log
- Round 1 (8 agents) done: renderer, art (128 wall tiles, floors, decals), 3D models
  (people, props, decor, 3D hands), audio (313 files, 226 voiced lines), UI (pen font,
  menus, HUD), NPCs, tasks (all jobs), story (226 lines, 4 endings).
- Integrator: game flow + labels backend (core.py), map fixes (back door, counter gap),
  title menu layout, prompt/label checks in TurboWarp.
- Compiler: Python function scoping (+ warning that already caught a real NPC bug),
  ARGB literals, consteval generators/string methods, undefined-name warning,
  size: 6.2 MB -> 3.4 MB lossless (dead constants pruned, uniform-list fills,
  compact block JSON, short ids).
- Round 2 done: renderer+level (alley, Ray's shed, woods, fixtures, act-3 wall swaps,
  glass overlays, textured floors/decals), content (40 story/room models, CONTENT.md),
  gameplay QA (dev/playtest.py reaches DANNY, DAWN, CAUGHT->retry, ARRESTED; softlock fixes,
  pacing, fairer Ray). Integrator: brighter alley, Gil keys via task edges, knockout at 0 HP.
- Result: 4.46 ms/frame TurboWarp (30 fps), project.json 3.88 MB (< 5 MB),
  `~/Desktop/Last Stop.sb3` built and validated.
- Known rough edges: pole-sign lettering mushy at distance, front-door text unmirrored from
  inside, Ray's bedroll unplaced (shed not enterable), ~14 fps in vanilla Scratch (TurboWarp: 30).
