# LAST STOP — playtest report (gameplay QA, round 2)

## How to run the bot

```
bin/scratchpy run games/nightshift/dev/playtest.py --frames 60000 --full --answer danny
python3 games/nightshift/dev/run_playtest.py dawn 130000          # long wall-clock limit
python3 games/nightshift/dev/run_playtest.py dawn 130000 --snap /tmp/snap --seed 2
```

* `--answer`: `danny` (default), `dawn`, `caught`, `arrested`.
* Frames needed: danny ends ~frame 54k, caught ~52k (+ retry to dawn ~92k), dawn ~85k,
  arrested ~91k. **60000 frames is only enough for danny/caught**; use 130000 for the others.
  `scratchpy run` has no `--max-wall-ms`, but a whole night takes 2–7 s of real time headless,
  so the default limit is fine. `run_playtest.py` calls the runner with a 15 min limit anyway.
* `--snap DIR` compiles against a frozen copy of the other agents' files (with the gameplay files
  overlaid fresh), so the bot keeps working while another agent's file is mid-edit.
  Don't run several `--snap` runs on the same DIR at the same time: they copy files into it and
  can read each other's half-written copies.

The bot is a build of the real game: same modules as game.py, New Game is requested through
`ui_new_game_requested`, then `core_flow / ui_update / player / bot / story / npc / tasks / core`
run every frame. Nothing is skipped. No `story_auto`, no direct `task_finish`. The bot walks
at walking speed on a player-radius grid it builds from `walkable()`, aims (yaw/pitch),
crouches and runs, and presses E/Q/R/F/A/D through `task_sim`. Gil's `[E] Talk him down` is
only read from the real keyboard by core.py, so the bot mirrors core.py: when it presses E
while core.py shows that prompt, it calls `npc_calm(npc_gil)`. The bot knows where Ray is,
the way a player watching the CCTV would. `render_world()` is skipped (`BOT_RENDER = 1` turns
it on). On ending 3 the bot picks "Retry from 1:00 AM" once and carries on with the dawn
strategy, so the retry path gets tested too.

What it does: clock in, answer Marla, make and drink coffee (and more coffee when tired), ring
up every customer (scan + payment), restock (box → 6 items), the full mop job (bucket → sink →
put the bucket down by the spill → mop → dip → strokes → dip … until clean → mop back), talk
Gil down, ring up Ray's coins, close (sign, front door, drawer), both trash bags to the
dumpster through the back exit, CCTV (switch cameras, leave), act 3 by variant:
* **danny**: photo first (flashlight on in the blackout), hides if Ray is near before it has the
  photo, breaker, then walks up to Ray holding the photo.
* **dawn**: first breaker run only while Ray is far off (stalk mode), light off, then hides in
  the restroom with the door shut, crouched and still. If Ray comes its way it moves on, and if
  he chases it runs along his distance field away from him.
* **caught**: walks up to Ray empty-handed.
* **arrested**: punches the first three customers in line (one punch each), rings up the rest,
  then plays dawn.

## Results (final runs, seed 1; seeds 2–3 the same unless noted)

| variant | ending | clock | real time | notes |
|---|---|---|---|---|
| danny | 2 DANNY | 2:21 AM | 15 min | photo 2:07, breaker 2:14, Ray chases → calmed at 2 m |
| dawn | 1 DAWN | 6:00 AM | 23.4 min | restroom from 1:43; Ray tried the handle 2–5 times per run |
| caught | 3 CAUGHT → retry → 1 DAWN | 2:12 → 6:00 | 14.4 / 25.5 min | retry restarts at 1:00 AM correctly |
| arrested | 4 ARRESTED | 6:00 AM | 26 min | hurt 3, killed 0 |

Seed 2 of dawn was caught once at 2:20 on the way back from the breaker (heard while walking),
then reached dawn after the retry. Act 1 is 11.5–12.5 min of real time, act 2 about 1.5 min,
act 3 about 10 min to dawn. The longest stretch with nothing to do in act 1 is 59 s, not
counting the arrested run, where scared-off customers leave gaps.

Timeline excerpt (danny):
```
[9:03 PM] step 1: Answer the phone by the register     [9:07 PM] call: intro
[9:14 PM] task_done 11000000  step 3: Ring up customers [9:23 PM] Ray glimpse at spot 0 (pump 4)
[9:26 PM] task_done 11001000  step 4: Restock           [9:32 PM] restroom locked from inside
[9:42 PM] task_done 11101000  [9:48 PM] soda spilled   [10:18 PM] task_done 11111000, Ray comes in
[11:18 PM] call: mid  [11:25 PM] Gil arrives  [11:37 PM] BOT talks Gil down
[12:35 AM] call: late [1:00 AM] ACT 2   [1:05 AM] lock_up  [1:13 AM] dumpster, pill bottle
[1:20 AM] trash done → ACT 3  [1:30 AM] CCTV  [2:00 AM] POWER FAILS, ray stalk (at his shed)
[2:07 AM] photo found  [2:14 AM] power restored (11111111)
[2:20 AM] RAY stalk/chase 7.1 m  [2:21 AM] RAY calmed at 2 m → ENDING 2: DANNY
```

## Bugs found and fixed (in my files)

**Softlocks / blockers**
1. **S_CHECKOUT could softlock**: the clock is held at 10:00 PM until one checkout is done. If
   every customer walked out, nobody else came. Now an extra customer pulls in whenever the line
   has been empty for 35 s (story.py).
2. **Ray's act-1 coffee visit blocked the register line forever** if you never rang him up (his
   patience never ran out). Now he leaves the coins after 75 s (npc.py).
3. **NPCs froze in place**: when a step was blocked on one axis, the slide test counted a
   zero-length move as "moved". A browse spot was also inside an end cap. Fixed the slide test,
   added an "arrived if blocked within 0.7 m" rule and moved the spot (npc.py).
4. **Dropping the bucket facing a shelf could put it inside the shelf** (unreachable bucket, so
   no mop job). It now lands at your feet (tasks.py).
5. **The back room was nearly cut in two**: the mop bucket's spawn (west of the mop) plus the
   new box stack left a gap smaller than the player. The bucket now spawns east of the mop
   (tasks.py). See the request to the content agent below.

**Wrong behaviour**
6. Tasks targeted every object kind ≥ 4, including env decor and customer builds 21+, with no
   prompt. A ceiling light or a customer could steal the crosshair from the register or shelf.
   Targets are now limited to kinds 4–20 (tasks.py).
7. `TASK_DOOR_X/Y` now use world.py `DOOR_X/DOOR_Y`. `npc_door_of` now uses world.py `DOOR_ID`
   instead of its own scan-order guess.
8. NPC movement now uses `walkable_ex(x, y, 0.2, own_id)`: people collide with props and each
   other but not with themselves. After 0.8 s blocked they walk through for ~0.4 s, so a queue
   or an aisle can't deadlock. The NPC path grid also marks cells under solid floor decor
   (ice chest, end caps, crates…) as blocked, so paths go around props.
9. `npc_checkout_done` used an undefined `n` (the integrator fixed the line; verified).
   `task_register_interact` had a local `n` that the scoping check flagged; renamed it.
10. A customer leaving after you locked the front door pushed it open and it stayed open (while
    still "locked"). It now swings shut behind them. At 1:00 AM pending arrivals are cancelled
    and browsing customers go to the register (`npc_closing`).
11. Mop: with a dry mop, the spill's halved score stole the crosshair from the bucket next to it.
    The halving now only applies with a wet mop. E on the spill with a dry mop and the bucket
    in reach now dips ("[E] Dip the mop in the bucket").
12. The photo appeared at 1:20 AM (tasks spawned it at act 3) instead of at the power cut as
    the story intends. It now appears when the power fails.

**Integration items**
* Customer builds: customers spawn as kind 0/21/22/23/24 at random with random shirt, pants
  and hair. Cap wearers get a cap color for c3. Gil stays kind 0 (maroon flannel).
* Ray and the shed: the act-1 alley glimpse slips back into his shed. In act 3 Ray appears at
  his shed door at 2:00 and stands there 18 s (visible on the alley camera), then comes in
  **through the back exit**, banging it open if it's shut. If you're in the alley or within 12 m
  of the exit he starts inside instead.
* Prompts are "[E] …" (plus "[R] Scan/Drink/Mop", "[Q] put down").

## Fun and fairness pass

**Act 1 pacing** (was: up to 100 s waiting for the first customer, 60–90 s gaps late in the shift)
* The first customer is scheduled while the coffee brews. The first two customers of the night
  browse one item only. Checkout now starts ~10 game-minutes earlier.
* After Ray's visit the next call comes at 70 s instead of 95 s (when nobody is in line).
* S_RAY, S_LATE and S_WIND run the clock 2× when nobody is waiting, nothing is being said and
  the phone is quiet (`story_quiet_rate`). The last 20 minutes before closing no longer feel
  like dead time.
* Longest idle stretch in act 1: **59 s** (was 92–100 s). There's always a glimpse, a call, a
  customer or a line in between.

**Tiredness** reached 100 by act 3. At that level the UI's heavy eyelid blink covers the screen
during the chase. That is unfair. Now: 0.06/s (was 0.12/s, ~22 min from 20 to 100), and
**adrenaline** in act 3 once Ray is inside (−0.35/s). The bot drinks a second coffee at 70.

**Act 3 difficulty.** The first-round Ray caught a careful bot within 15–30 s of the power cut
almost every run:
* Stalk mode (2–3 AM) chase speed is now **1.9 m/s**: faster than walking (1.4), slower than
  running (3.2). Hunt stays 2.4.
* When he first spots you he **stops and stares for 0.9 s** (turn and run).
* Awareness builds slower (stalk 1.2/s, hunt 2.2/s; was 1.5 / 3.0).
* He waits 18 s at the shed before coming in, so the breaker or the photo is reachable.
* Hiding works and is honest: closed doors block sight, crouching shrinks his sight range,
  standing still is silent.
* So the restroom isn't a free win: in hunt mode 35% of his patrol legs head for the stop
  nearest you, and a new stop outside the restroom door makes him **try the handle and listen
  for 5 s**. Move and he forces the door. Keep still and he leaves. The bot heard the handle
  2–5 times per dawn run and survived by keeping still.

**Clear objectives.** Every step has an objective line (checked in every timeline). The empty
objective during the photo scene and the ending is intended.

**Doors / blocking.** No customer stand spot is in a doorway (queue runs south from the
register, browse spots are in the aisles). The player never got stuck on a customer in any run.

## Not fixed / for other files (see the final report for exact requests)

* core.py reads E/Q for Gil from `key_pressed` only. Use `task_pe` / `task_pq` (tasks'
  edge-detected keys, which include `task_sim`) so the bot doesn't need to mirror core.py.
* models_place.py (content agent): `K_BOX_STACK` at (22.9, 34.5) cells narrows the only
  passage between the two halves of the back room to ~0.8 m (next to the shelving and the mop
  corner). Move it to an open corner (e.g. 28, 35.5).
* scratchpy `run` has no `--max-wall-ms` (only `bench` does). It isn't needed (a night runs
  in seconds), but the documented command fails with an argparse error.
* Health: punches from customers or the cop lower `health`, but nothing happens at 0.
* The harness runs the game loop twice per 30 fps frame (every other frame `dt` = 0). Harmless
  for the game; the bot ignores zero-dt frames.
