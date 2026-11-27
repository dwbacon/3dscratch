# Goal for the 4-hour autonomous block

**By the time the player is back: one complete, playable night.**

Title menu → act 1 shift (every job, customers, Ray in the corners, Gil's
episode, Marla's calls) → act 2 closing (lock up, trash in the alley) →
act 3 after hours (blackout, breaker, CCTV, flashlight, Ray stalking and
hunting, the photo) → all four endings reachable. Textured, lit and dressed
rooms; 3D people, props and hands; voiced narration with subtitles; 30 fps.

## Definition of done (checked by the integrator)
- [ ] Full game builds and validates; `.sb3` on the Desktop; committed + pushed
- [ ] Automated playthrough bot (`dev/playtest.py`) drives a whole night through
      the real game code and reaches each ending (dawn, Danny, caught, arrested)
- [ ] Browser check at 30 fps in TurboWarp; screenshots of every area and act
- [ ] Every room dressed: sales floor, counter, coffee bar, coolers, stock room,
      office, restroom, alley, forecourt (art + 3D decor), no empty rooms
- [ ] Art and models keep up with the story: every story beat has the
      textures/props it references (photo, notes, dumpster, shed, CCTV, phone,
      radio, breaker, emergency lights, Ray's handprints in act 3...)
- [ ] No speech bubbles; all text pen-drawn and crisp; consistent prompts "[E] ..."
- [ ] Rendering: no cap beading, no floating objects, no black holes
- [ ] Compiler: function locals follow Python rules (assigned → local unless `global`)

## Log
(updated by the integrator as work lands)
