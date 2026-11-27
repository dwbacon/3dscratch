# ROUND 3: a longer, more fun night (contract for all round-3 agents)

Player's ask: make the shift longer and more fun. More jobs (spills, mopping, cleaning
the restroom, spam calls), a real road with cars pulling in and out, idiotic customers
and Karens at checkout, scratch cards, real game logic, **look around through CCTV
cameras**, and an **anomaly system** (like *I'm on Observation Duty* / *Exit 8*) where
you spot something wrong and **go fix it yourself**. Keep the Ray story.

Read first: `DESIGN.md` (contract, globals, kind ids, text rule, rules for every module),
`CONTENT.md`, `PLAYTEST.md`, `MODELS.md`, `kinds3.py` (reserved ids for this round).

## 1. Targets
* **Length:** a full night (bot) ~35-45 min real time, was ~23. Act 1 (9 PM-1 AM) ~22 min,
  act 2 closing ~5 min (more closing chores), act 3 ~12-15 min. No idle stretch > 45 s
  in acts 1-2: there should always be a job, a customer, a call or a car.
* **Fun:** choices with consequences, short funny exchanges, a little pressure (several
  things wanting attention at once), and small rewards (tips, a scratch-card win, a
  regular who remembers you). Horror stays mostly after hours, with hints before.
* **Budget:** project.json now 3.88 MB, hard cap 5.0 MB. Per agent: WORLD 120 KB, TRAFFIC 100 KB,
  JOBS 150 KB, CUSTOMERS 150 KB, ANOMALY 200 KB, STORY 100 KB, MODELS 250 KB.
  Frame cost (dev/bench_game.py, TurboWarp) must stay <= 8 ms (now 4.5).
  Measure: `bin/scratchpy build games/nightshift/game.py -o /tmp/x.sb3; unzip -l /tmp/x.sb3`.

## 2. Ownership (edit only your files; others' files only as stated)
| agent | owns | may also |
|---|---|---|
| WORLD | world.py, engine.py, player.py | |
| TRAFFIC | new traffic.py | requests to WORLD for road rendering |
| JOBS | tasks.py (except `task_cctv_*`), new jobs.py | KIND_LABEL use in core.py (see §5) |
| CUSTOMERS | npc.py, new customers.py | additive functions in ui.py |
| ANOMALY | new anomaly.py, new cctv.py, `task_cctv_*` in tasks.py | additive functions in ui.py |
| STORY | story.py, script_lines.py, make_audio.py, audio.py, audio_index.py, assets/audio | |
| MODELS | models*.py, models_place.py, make_model_tex.py, make_textures.py, art.py, assets/*.png | |
| integrator | game.py, core.py, kinds3.py, money.py, DESIGN.md | |

Shared-file etiquette: never rewrite a file you don't own; use small exact `Edit`s with
unique anchors and re-read right before editing (others are editing concurrently).
* **game.py:** you may add your `from x import *` line and one update/draw call in the
  frame loop (comment `# round3: <agent>`). Frame order stays: core_flow, ui_update,
  player, story, npc, traffic, tasks, jobs, anomaly, core_update, render, core_draw, ui_draw.
* **script_lines.py:** non-STORY agents append lines only inside their own delimited
  block at the end of LINES/NOTES: `# ==== round3 JOBS ====` ... `# ==== end JOBS ====`.
  Ids are prefixed by agent: `job_`, `car_`, `cust3_`, `an_`. STORY voices everything at the
  end (`python3 games/nightshift/make_audio.py voice`); until then a missing audio file
  just plays the subtitle.
* **Requests** to another agent: append to `games/nightshift/REQUESTS.md`
  (`- [ ] TO MODELS from JOBS: ...`), check it every ~20 min, tick what you did.

## 3. Kinds and targeting
* Ids 99-199 are reserved in `kinds3.py` (import it). Existing decor `K_TOILET`, `K_ICE_CHEST`,
  `K_MOP_SINK` (models_env) are reused as usable kinds (MODELS adds poses); 99/107/112 are spare. MODELS builds a model for each;
  until then the kind draws nothing but still works for logic.
* **Targeting:** `KIND_USE[k] == 1` replaces the old `4 <= k <= 20` test (JOBS changes
  `task_find_target`; integrator changes core labels). Labels for 99+ come from
  `KIND3_LABEL[k - 99]`.
* Need a new id? Take the next free one inside your block, add it to kinds3.py with a
  one-line Edit, and note it in REQUESTS.md for MODELS.

## 4. Features
### WORLD + TRAFFIC: Route 9 and the forecourt (WORLD renders the road, TRAFFIC drives it)
* A two-lane road runs along the north edge (rows 0-1 today are a 1.2 m strip). Make it a
  real road **north of the map without changing any existing coordinate** (all SPOTs and
  placements are absolute meters): e.g. render y < 0 as asphalt with lane lines out to a
  far verge, ditch, and woods/farmhouse silhouettes; or prepend rows only if every
  constant still means the same place (it won't: don't). Cars live at y in [-7, 0].
* Traffic: cars and semis pass both ways with headlights (night) and engine sound by
  distance; some slow, signal, turn into the lot, pull up at a pump (pumps 1-4), the
  driver gets out (hand-off to CUSTOMERS: `cust_arrive_from_car(car_id, x, y)`), pumps
  gas, comes inside to pay or prepay, returns, drives off. Some just park and come in.
* Pump game logic: **prepay** (customer asks "$20 on pump 3", ring it up), **pump console**
  on the counter (authorize a pump: [E] at K_PUMP_PANEL), **drive-offs** (someone pumps and
  leaves without paying: Sam's narration, owner Marla later docks it), squeegee bucket
  refill, litter on the lot to pick up.
* Act 3: traffic thins to almost nothing; one car passes very slowly with no lights (story).
* Cars collide with the player (they stop and honk), never with each other.

### JOBS: more things to do (tasks.py, jobs.py)
* **Spills and messes**, random through acts 1-2: soda, coffee, muddy footprints after rain
  arrivals, vomit (drunk customer), broken jar; each needs the right tool (mop+bucket,
  broom, rag+spray). Mop water gets dirty: dump and refill at the utility sink.
* **Restroom:** customers make it worse over time; scrub the toilet, unclog (plunger),
  wipe the mirror, refill paper, take the trash, wipe graffiti. A restroom checklist on
  the door. Customer complaint lines if it's gross.
* **Phone and spam calls:** the phone rings through the shift: extended car warranty
  robocall, prank kids ("is your fridge running"), wrong number, survey, a lonely old man,
  Marla's story calls, and in act 1 one call with only rain and breathing (Ray). [E]
  answer, then [E] keep listening / [Q] hang up. Letting it ring has small consequences.
* **Scratch cards:** a dispenser behind the counter; customers ask for them at checkout
  (pick the right game: "two Lucky 7s and a Cash Blast"), some come back to cash a
  winner (pay it out from the drawer). Sam can buy one on break and scratch it on screen
  (pen-drawn scratch-off; hold E and move to scratch; small cash prize or nothing; one
  rare card has Ray's handwriting on the back late in act 1).
* **Counter jobs:** refill the coffee pot, restock hot dogs on the roller (they burn if
  left), restock the cigarette wall, bagged ice, count the drawer at close.
* **Closing (act 2) list:** mop the floor, clean the restroom, empty all trash, pump
  shutoff at the console, lock doors, count the drawer, flip the sign. Several in any order.
* Every job: pen-drawn prompt "[E] ...", a short Sam line the first time, a checklist in
  the HUD objective area (keep it to 3 lines, ui already has one).

### CUSTOMERS: idiots, Karens and regulars (npc.py, customers.py)
* Personalities, each with a model/build (kinds 140-146) and short voiced lines:
  * **Karen:** expired coupon, wants the "advertised price", demands a refund on a losing
    scratch card, wants the manager (that's Marla, on the phone). Checkout choice:
    [E] apologize and comply (costs money), [Q] stand firm (she rants, may leave a
    review/complaint call later), [R] call the manager (Marla line).
  * **Idiots:** pays a $1.50 gum with a $100 bill, asks for pump 7 (there are 4), tries
    to pay at the locked door after close, "do you sell gas in a can", asks for the
    bathroom key three times, puts the item back on the wrong shelf (restock job).
  * **ID checks:** beer/cigarettes: [E] check ID (a card appears: read the date, pen-drawn),
    accept/refuse; selling to a minor has consequences (the trooper later).
  * **Regulars:** a trucker who tips, a night nurse who buys coffee and tells you about the
    old man down the road (story hint), Gil (existing episode), Ray (existing).
  * **Drunk:** wobbly walk, knocks things over (creates a mess job), vomits in the restroom.
* **Checkout dialogue choices**: a small pen-drawn choice panel (ui additive function:
  `ui_show_choice(title, opt_e, opt_q, opt_r)` / `ui_hide_choice()`), results go into a
  per-night stats table (money, complaints, tips) shown on the ending screen.
* Hand-off API for TRAFFIC: `cust_arrive_from_car(car_id, x, y)` spawns a driver who
  walks in, maybe prepays, then `traffic_customer_done(car_id)` when they're back at the car.
* Hurting/killing customers keeps working exactly as now.

### ANOMALY + CCTV (anomaly.py, cctv.py, `task_cctv_*`)
* **CCTV you can look around with:** 8 cameras (road, lot/pumps, front door, aisles,
  counter, back room, alley/shed, restroom hallway). Office monitor any time from clock-in
  (not only act 3); [A]/[D] or Left/Right switch camera, Up/Down + hold arrows **pan**
  (yaw +-60 deg) and tilt, [F] zoom 2x, [Q] leave. Camera overlay: name, timestamp, REC dot,
  scanlines-lite. A small counter monitor shows a fixed lot camera thumbnail? Only if
  cheap; otherwise a "[E] Check cameras" spot at the counter too.
* **Anomalies** (the genre: spot what changed, report/fix before too many pile up). Here
  you **walk there and fix it**:
  * Types (≈16): object moved/rotated, object added (kinds 160-175), object missing, light
    flicker/off in one zone, cooler door open with fog, the wall clock reads 2:14, a shelf
    of cans all facing backwards, extra door, radio turns on by itself (static + a kid
    laughing), customer who never moves in an aisle (no one is there when you walk up),
    wet footprints leading into the stock room, a figure on camera only.
  * Fixing: [E] at the thing: put it back / turn it off / close it / take it down. Some
    are **camera-only** (visible on CCTV, not in person): fixed by **re-booting that camera**
    from the monitor ([R] hold 2 s) which can make it vanish or move.
  * Pacing: act 1 = 3-4 subtle ones (small changes, mostly cosmetic, hint they are
    Danny-related), act 2 = 1-2, act 3 = steady stream (one per ~60-90 s), more after 3 AM.
  * Pressure: `anomaly_open` (count unfixed). >= 3 open in act 3: lights flicker, Ray's
    hunt gets more aggressive; >= 5 open: Ray starts hunting immediately (story hook).
    Fixed count feeds a new stat and an optional ending variant (STORY decides).
  * Meaning (STORY owns the words): the anomalies are pieces of Danny, Ray's son who
    died on Route 9 at 2:14 AM outside this store (raincoat, drawing, shoes, toy car,
    balloon, memorial candles). Fixing them is "putting things back"; some make Sam
    remember. Keep it sad and grounded, not gore.
* API for STORY: `anomaly_set_rate(per_min)`, `anomaly_open`, `anomaly_fixed`,
  `anomaly_spawn(type)` for scripted beats, `anomaly_clear_all()` (retry/new game).

### STORY + AUDIO (story.py, script_lines.py, audio)
* Re-pace acts to §1 targets (clock rates, beat times) and keep every existing beat and
  all four endings. Weave the new systems into the plot: spam calls -> one real call;
  regular nurse -> hint about the old man; anomalies -> Danny; drive-off -> Marla's call;
  act 2 closing checklist; act 3 anomaly pressure feeding the hunt.
* Optional 5th ending only if it falls out naturally (e.g. all anomalies fixed + photo =
  a gentler dawn). Don't break the bot's endings.
* Audio: new SFX (car pass/doppler, door chime variant, car door, engine idle, horn,
  toilet flush, spray, scratch, register drawer, ice, sizzle, camera switch already there),
  ambience for the road, new lines for every agent's block (voice at the end).
* Ending screen: night stats (customers served, tips, drive-offs, complaints, messes
  cleaned, anomalies fixed) via ui (additive) or story_x_show_ending body.

### MODELS + ART (all ids in kinds3.py)
* Build every reserved kind 99-199 (<= 12 parts each), with tex tiles where text or detail
  matters (scratch cards, lotto case, road sign, ID card, Karen's sunglasses, the
  drawing). Place the static ones (toilet already exists? then add pose variants; lotto
  case, hot dog roller, coffee pot, cig rack, ice chest, mop sink, pump console,
  dispenser, spray bottle, road signs, mailbox, guardrail, far house) in models_place.py.
* Road art: asphalt + lane-line + verge + ditch floor tiles for TRAFFIC; car paint variants.
* Anomaly items must read instantly as "wrong" but grounded (child-sized, bright yellow
  raincoat against the grey store).

## 5. Integrator does
core.py labels/targeting via KIND_USE/KIND3_LABEL; game.py order; merges; QA bot
extension last (playtest must still reach all endings); size and fps; Desktop build.

## 6. Round 3b: the player's second message (overrides anything above that conflicts)
"Make money. Too many anomalies will kill you or prevent you from working. Maybe not
catch the anomalies, I need a way to fix it. Move shelves around, make people look weird,
make areas unavailable, change the map around. Have fun, 10 more ideas."

### The game, decided
**LAST STOP is a night-shift job where the store slowly stops being a store.** Sam needs
**$180 rent by morning** (wage at dawn ~$104 + $23 wallet: tips, wins and not getting
docked make the difference). The work is the game in acts 1-2. From late act 1 the
store starts to **shift**: things that belong to Danny (Ray's son, killed on Route 9 at
2:14 AM outside this store) show up, and the building rearranges itself around them.
Ray is not causing it on purpose; it's grief soaked into the place, and he is drawn to it.

### Money (`money.py`, integrator; everyone calls it)
`money_add(cents, reason)`, `cash`, `RENT_DUE`, `money_fmt(c)`, `money_line()` (ending).
Earn: tips (fast/friendly checkout, regulars, helping a lost driver), scratch wins,
Marla's bonus for a clean store at close. Lose: drive-offs, Karen refunds (if you comply
from your own pocket? no: from the drawer, then Marla docks you), broken goods, selling to
a minor (fine), short drawer. Spend: energy drink/coffee from your own pocket,
batteries, scratch cards. Ending screen shows the breakdown; rent made or not changes
Sam's last narration line (STORY).

### Anomalies: the fix mechanic (ANOMALY owns; replaces "report" with "put it back")
* Each anomaly has a **source**: one of Danny's things (kinds 160-175) placed somewhere in
  the store, plus an **effect** on the world. **Pick up the source and drop it in the
  Lost & Found box in the office** (new usable object, ANOMALY asks MODELS for
  `K_LOST_FOUND` id 176) -> the effect snaps back with a sound and a flicker.
  Some sources can only be **seen on CCTV** at first (a camera shows the jacket on the
  back-room hook; in person the hook is empty until you've seen it on camera).
* **Effects (make it change the map and block work):**
  1. **Shelf shift:** a shelf run slides one or two cells, blocking an aisle or the
     stock-room door (WORLD map-mutation API). 
  2. **Sealed room:** a doorway becomes wall (restroom, office, back exit).
  3. **Loop hallway (Exit 8 style):** going through the back hallway puts you back at
     its start until you fix the source; spot the one detail that differs to find it.
  4. **Wrong faces:** customers' faces are stretched/blank/all Ray's (models pose), and
     they repeat the same line; serving one costs dread, refusing costs money.
  5. **Doppelganger:** the same customer is in line twice; serve the wrong one -> dread.
  6. **Dead equipment:** register prints 2:14 on every receipt and won't open, the coffee
     machine pours black water, the phone only plays rain: that job is blocked until fixed.
  7. **Dark zone:** lights in one area die (breaker won't help) until fixed.
  8. **Upside-down / backwards:** a shelf of goods turned around, a chair on the counter.
  9. **Extra door:** a door on a wall that leads to a short wrong corridor and back.
  10. **Clock 2:14:** every clock (HUD included) shows 2:14 and time stops advancing.
* **Dread** (0..100, `dread` global, ANOMALY owns): rises with each open anomaly per
  second, with looking at a figure, with serving wrong-faced customers; falls when you
  fix one and slowly in light. Effects by level: 30 = screen vignette + whispers;
  50 = controls drift, HUD glitches, customers complain you look sick; 75 = you can't
  work (register/phone refuse you: "my hands won't stop shaking"), Ray's hunt starts;
  **100 = you die** (new ending 5 "THE LAST STOP": STORY writes it; caught-style retry).
* Pacing: first anomaly ~10:30 PM (subtle, harmless), 2-3 more in act 1, 1-2 in act 2,
  steady in act 3. At most 3 open at once early, 5 late. Never more than 1 map-mutation
  effect at a time early.

### WORLD: map mutation API (needed by ANOMALY)
`map_set_cell(cx, cy, ch)` at runtime (changes SOLID/LO/HI/tile for that cell, keeps
lighting acceptable), `map_restore_cell(cx, cy)`, `map_snapshot()` at new game,
`shelf_shift(run_id, dx, dy)` convenience, `teleport_zone(x0,y0,x1,y1, dx,dy)` for the loop
hallway (crossing the trigger line moves the player by (dx,dy) seamlessly), and a
per-object `obj_face` variant hook for wrong faces (MODELS adds face poses). Must stay
under the frame budget (the lighting bake is per cell: re-bake only the touched cells
or fall back to flat ambient for mutated cells).

### 10 more ideas (assigned)
1. **Rent goal and money HUD** (integrator; done in money.py).
2. **Delivery truck at 11 PM** (TRAFFIC + JOBS): a box truck backs up to the alley; sign
   the clipboard, wheel pallets in with the hand truck, check the count (one box is
   addressed to "Ray" with a child's handwriting: STORY).
3. **Shoplifters** (CUSTOMERS + ANOMALY's CCTV): a teen pockets candy; spot on camera or
   in the round mirror; confront [E] (they drop it or run) or let it go (docked).
4. **Radio at the counter** (JOBS object, STORY content): [E] cycle stations: oldies,
   late-night call-in show (the host takes a call from "a dad who lost his boy"), weather
   alerts, static. Music lowers dread slowly; one station appears only in act 3.
5. **Raccoon in the stock room** (JOBS + MODELS): knocks boxes over at random (mess);
   shoo it out the back door with the broom. Pure comic relief, sometimes in the dumpster.
6. **Microsleep** (ANOMALY + tiredness): when tiredness is high, the screen blinks shut
   for a second; anomalies tend to appear during blinks. Coffee/energy drinks help.
7. **Flooding back room** (WORLD + JOBS): the storm floods the stock room floor in act 2;
   squeegee it to the drain or it spreads (water decal growth) and kills a breaker.
8. **Lost driver / tow call** (TRAFFIC + CUSTOMERS): a car breaks down at the pumps; call
   the tow (phone), give directions, earn a tip; at 2 AM the same car is there, empty.
9. **Marla's texts** (STORY + ui): the store phone screen / a pager shows texts from the
   owner: praise, docking, "why is camera 4 showing a kid?".
10. **Night stats + rating** (STORY + ui): ending screen grades the shift (S/A/B/C) from
    money, cleanliness, customers served, anomalies fixed; replay value.

## 7. Round 3c: the player's third message (overrides anything above that conflicts)
**Target: a ~2-hour game.** One long night of ~75-90 min real time (bot ~60 min) plus retries,
grades and endings. Structure:
* **Act 1, ~30-35 min: almost a normal job.** Lots of ordinary customers, real work, funny
  shenanigans. Horror is only *strangers in corners* (Ray glimpses, a figure at the edge of
  the lot, a face in the cooler glass) and readable story items.
* **Act 2, ~25-30 min: the store starts to change** (anomalies begin ~10:45-11 PM, ramp
  through closing). Act 3 ~20 min after hours as before.

### Revert = Lost & Found, and the game must TEACH it
The first anomaly is scripted and taught: Sam finds Danny's yellow raincoat where the mop
should be, the aisle beside it has shifted; Marla's text "lost & found box is in the office,
put customers' junk there"; dropping it in snaps the aisle back with a clear effect
(flicker + `snap_back` sound + Sam line "...it's back. Like it was never moved."). After that
the HUD shows a small "STORE IS WRONG: n" counter when anomalies are open, and looking at a
source shows the label "SOMETHING OF DANNY'S" + "[E] Take it". ANOMALY + STORY own this.

### Fair workload (game logic)
A **director load budget** (STORY owns, ANOMALY respects): every active demand has a cost
(customer in line 2, mess 1, phone 1, open anomaly 2, closing checklist active 3, blackout 4,
broken window 3). New anomalies/messes/calls only spawn when the total is under a cap that
grows slowly with time (`director_load`, `director_cap`; expose `director_can_spawn(cost)`).
Never more anomalies than the player can physically fix: at most 1 open in act 2 before
11:30, 2 during closing, 3-5 in act 3. Closing chores pause new anomalies for 60 s after
each finished item.

### New jobs and events (JOBS unless noted)
* **Delivery:** the driver walks in, "Got a delivery for you, left it in the back", leaves
  (TRAFFIC's truck at the alley). The boxes are piled by the back exit: **sort them onto
  the right back-room shelves** (labels: SNACKS, DRINKS, CIGS, PAPER, CLEANING; carry one box
  at a time, [E] to place on the matching shelf), then **fill the store shelves** from them.
  One box addressed to "Ray" in a child's handwriting (STORY note).
* **Restroom: someone pissed everywhere.** Floor puddles + the seat: mop the floor (with a
  wet-floor sign), spray+rag the toilet, and the smell line. Plus the earlier restroom jobs.
* **Blackout:** all lights die (storm or anomaly) -> go to the breaker panel in the back room
  with the flashlight and flip the right breakers (small breaker POV: labeled switches,
  some trip again if you flip the wrong one). Exists for act 3; generalize (can happen once
  in act 1 as a storm event).
* **Broken window:** a drunk throws a stone through a front window (glass shards decal +
  wind/rain sound inside): sweep the glass (broom), then board it up (plywood + hammer from
  the back room; carry the board, [E] hold to nail). Until boarded, rain makes a puddle grow.
* **Wash the windows** (squeegee + bucket, outside and inside), **balance the drawer**
  (counting POV: count bills by denomination, enter total; wrong = Marla docks you),
  restock, mop, trash, coffee, hot dogs, ice, cigarettes.
* **Task list** on a clipboard (Tab or [J] opens a pen-drawn list POV) + HUD top 3.

### Checkout = a scanning POV (CUSTOMERS owns, with ui additions; JOBS supplies items)
At the register, [E] enters a **close-up checkout view**: the counter, the scanner, the
customer's face/torso across from you, their items on the counter. **Slide each item over
the scanner** (arrow keys/mouse drag the item; a beep and the line appears on the register
screen; mis-scans, items with no barcode -> type price, age-restricted items -> ID check).
Customers ask for things behind you: "pack of reds" -> **turn around** to the cigarette wall
POV and pick the right pack (Marlboro-like but original brands: REDS, GOLDS, MENTHOL GREEN, a
cheap brand), scratch cards from the case, propane, lottery. **Dialogue options** at the
key moments ([1]/[2]/[3] or E/Q/R): rude customers, **scams** (quick-change scam with a $20,
fake bill, "I already paid", return without receipt, coupon fraud, "the price tag said 99c"),
Karens, a kid short on change (let it slide = small loss, warm moment). Lots of normal
customers too (polite, tired, in a hurry). Payment: cash (make change: tap bills/coins, the
amount is shown), card (tap). Correct change matters (short = docked; over = lost).

### Story items around the store (STORY + MODELS + ui)
Pictures, old things and notes everywhere, each opening an **inspect POV** (full-screen
pen-drawn close-up with text): staff photos through the years (Danny as a kid in a yellow
raincoat, then as the teen clerk), the 1998 newspaper clipping, the hit-and-run flyer,
Ray's old employee badge (Ray owned/ran the store once?), the old schedule with Danny's
initials, a birthday card in the office drawer, the memorial at the lot edge, a police
"witness wanted" poster, a box of Danny's things in the back, receipts with 2:14 printed.
At least 20 readable items, placed so the story assembles if you explore. STORY writes the
text (NOTES), MODELS places/models them, ui gets `ui_show_inspect(title, body, art_id)`.

### Marla, the manager (STORY)
**Texts** throughout the night on the store phone/pager (HUD pop-up "MARLA: ..."): she hates
her life and takes it out on you: "Camera says you've been in the bathroom 6 minutes.",
"If the drawer is short again you're done.", "Why is the OPEN sign off", praise once, rare.
React to stats (drive-offs, complaints, slow checkout, messes). 25+ texts.

### Space: compress hard, losslessly (new COMPRESSION agent; integrator reviews)
* **Textures/models in project.json:** store pixel lists as palette-indexed, run-length
  encoded strings (lossless) and decode into the runtime lists once at startup (a fast
  decoder loop), e.g. `texture(..., packed=True)`. Same for big constant tables.
* **Game logic:** dead code, duplicate procedures, shorter generated names already; look
  for more (common subexpression helpers, smaller literal encodings).
* **Voices:** Scratch has a **Text to Speech** extension (online; voices alto/tenor/squeak/
  giant/kitten, languages). Add compiler support (`speak(text)`, `set_voice`, `set_language`)
  and use it for the *bulk* lines (customers, spam calls, Marla texts read aloud?) while the
  key story lines (Sam narration, Ray, Marla calls) keep recorded MP3s. Rain, music and SFX
  stay as audio files (compress: mono 22 kHz, MP3 where WAV isn't needed for loops).
* Hard limits: project.json < 5 MB; each asset < 10 MB.

## 8. Target runtime: TurboWarp (player decision)
Players will run LAST STOP in **TurboWarp**, not the vanilla Scratch player. So:
* Frame budget is measured in TurboWarp only (dev/bench_game.py "TurboWarp" row); vanilla speed is not a goal.
* Startup decode of packed data may take a moment (TurboWarp is fast); HQ pen is on.
* The project.json < 5 MB rule still stands (it's needed to upload/share via scratch.mit.edu,
  which TurboWarp can load by project id), and stay within standard Scratch blocks +
  pen/music/text2speech (no TurboWarp-only unsandboxed extensions), so it still opens anywhere.

## 9. Loading page (integrator + COMPRESSION)
Packed data is decoded at startup in chunks across frames; the decoder sets `load_progress`
(0..1) and `load_done`. Until `load_done == 1` the game draws a **loading page** (integrator,
core.py): the LAST STOP title art, rain, a progress bar and a rotating line of flavour text
("Counting the drawer...", "Mopping aisle two...", "Ray is waiting by pump 4."), then the menu.

## 10. Voices: recorded only (player decision, overrides §7 "Voices")
Every voiced line stays a recorded MP3 (make_audio.py voice pipeline). **Do not use Scratch
Text to Speech in the game.** Audio assets don't count toward project.json's 5 MB, and each
file is far below the 10 MB per-asset limit. COMPRESSION may still add TTS support to the
compiler as a general feature, but the game doesn't call it.
