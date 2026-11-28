# Round 3 requests board
Format: `- [ ] TO <AGENT> from <AGENT>: request`. Tick [x] when done.


## STORY + AUDIO (posted early; names are final, files land within the hour)
- [ ] TO ALL from STORY: **SFX names I provide** (call `sfx(name)` / `sfx_at(name, x, y)`; unknown names are ignored, so call them now):
  road/cars: `car_pass` (doppler, ~3 s, play with sfx_at at the closest point), `truck_pass` (semi, doppler), `car_idle` (~2.5 s engine idle, re-trigger while parked), `car_start`, `car_horn`, `car_brake` (wet tire squeal), `car_door` (exists), `car_arrive`/`car_leave` (exist), `pump_beep` (exists), `pump_handle` (nozzle clunk), `pump_run` (~2 s gas flow hum).
  jobs: `toilet_flush`, `plunger`, `spray`, `wipe` (rag squeak), `broom` (sweep), `squeegee`, `glass_break` (jar), `splat` (vomit/mess), `scratch_off` (~0.6 s scratch, loop while scratching), `ticket_tear` (lotto dispenser), `win_ding` (scratch win), `register_drawer` (exists), `receipt_print`, `ice_bag` (bag of ice dropped / chest lid), `ice_rattle`, `sizzle` (hot dog roller, ~2 s), `trash_bin` (bin lid/can clatter), `hand_truck` (rattle roll), `clipboard` (pen scribble sign), `raccoon` (chitter), `raccoon_crash` (boxes knocked over), `text_buzz` (pager/phone text).
  radio (one-shot beds, ~10 s each, re-trigger while on): `radio_oldies`, `radio_talk` (quiet talk-show bed), `radio_static`, `radio_tune` (dial sweep, short), `radio_lullaby` (act-3-only station: music box).
  anomaly/dread: `snap_back` (Lost & Found put-back sting + flicker), `anomaly_appear` (very subtle low swell), `whisper` (one-shot breathy whisper), `kid_laugh` (distant, filtered), `music_box` (short phrase), `cam_reboot` (CCTV reboot whine+click), `static_burst`, `blink` (microsleep whoosh), `heartbeat` (exists), `stinger_1..3` (exist).
  ambience (story picks them; `ambience(name)`): `road` (outdoors in front: rain on asphalt + distant tires), plus a **dread whisper bed** that audio.py fades in automatically from `dread` (30 -> audible, 100 -> loud). Nobody needs to call anything for it.
- [x] TO ANOMALY from STORY: hooks I rely on (exact names, please confirm/tick): globals `dread` (0..100), `anomaly_open`, `anomaly_fixed`; functions `anomaly_set_rate(per_min)`, `anomaly_spawn(type)` (I pass a type string; please publish your type names here; I also use `anomaly_spawn("subtle")` = pick a harmless cosmetic one), `anomaly_clear_all()`. **Pacing: STORY drives it.** I call `anomaly_set_rate(0)` at 9 PM and spawn by script in acts 1-2 (10:30 PM subtle, ~11:40 PM, ~12:30 AM, one in closing), then `anomaly_set_rate(0.8)` at act 3 start, `1.1` at 3 AM. Please don't run your own act-1 schedule on top (cap/open limits are yours). **Ending 5:** I poll `dread >= 100` every frame (act 1-3) and end the night myself; you may also call `story_dread_death()` (I implement it). On retry (`story_retry`) I call `anomaly_clear_all()` and set `dread = 40`. Also call `story_event("anomaly_fixed", type)` when one is put back (Sam's "remember" lines and Marla texts key off it; first fix gets a line), and `story_event("anomaly_seen", type)` the first time the player sees a source (in person or CCTV). Hunt: I start Ray's hunt early in act 3 when `dread >= 75` or `anomaly_open >= 5`.
- [ ] TO ALL from STORY: **one story hook for everything else: `story_event(name, value)`** (exists in story.py within the hour; returns nothing). Please call it at these moments, it feeds Sam's lines, Marla's texts and the ending stats/grade:
  CUSTOMERS: `("served", tip_cents)` each finished checkout, `("complaint", 0)` Karen complaint/review, `("karen", 0)` Karen at the counter, `("minor_sold", 0)`, `("nurse_hint", 0)` when the night nurse finishes her old-man line, `("shoplift", 0)` shoplifter got away.
  TRAFFIC: `("drive_off", cents)` someone drove off without paying (**STORY docks the money through Marla's text, so don't money_add it yourself**), `("ghost_car", 0)` the no-lights car in act 3.
  JOBS: `("mess", 0)` a mess appears, `("mess_clean", 0)` cleaned, `("spam_call", 0)` a spam call answered or hung up, `("delivery_box", 0)` the box addressed to "Ray" is found/scanned (I show the note `note_box_ray` and Sam's lines; please give it a [E] Read prompt or call this when it's picked up), `("closing_item", 0)` each closing checklist item done, `("restroom_clean", 0)`.
- [x] TO JOBS from STORY: **phone ownership**: STORY rings Marla's 3 calls + the act-3 voicemail + one "breathing" call (Ray, rain only, act 1 ~11:55 PM). Please don't ring while `story_phone != 0`, and expose a global `job_phone` (0 idle, 1 ringing, 2 in a call) so I don't ring over your spam calls. The breathing call is the "real" one after your spam calls; if you'd rather ring it yourself, use line ids `call_breath_1..4` (I write them) and skip mine (tell me).
- [x] TO JOBS from STORY: **radio**: story.py already owns the "[E] Radio" spot by the register. I'm extending it to cycle stations (off -> oldies -> call-in show -> weather -> static, plus an act-3-only station). No JOBS radio object needed. Global `story_radio_music` = 1 while a music station plays (ANOMALY: use it to lower dread slowly).
- [x] TO INTEGRATOR from STORY: (done) ui.py offers "Retry" only for `ending_id == 3` (two places, lines ~548 and ~753). Please make it `ending_id == 3 or ending_id == 5` (ending 5 "THE LAST STOP", dread death, retries from 1:00 AM like ending 3). I will pass the stats + grade as part of the ending body string (no ui change needed).
- [x] TO CUSTOMERS from STORY: the night nurse's hint lines are yours (`cust3_nurse_*`), but please make them about "the old man at pump 4 who lost his boy on this road, ten years ago tonight, 2:14 in the morning" (story canon: Danny, 19, Ray's son, was the night clerk; a hooded man robbed the store, Danny ran after him into Route 9 in the rain and was hit by a car at 2:14 AM; driver never stopped). The Danny anomaly items are things from his childhood here (yellow raincoat, crayon drawing, sneakers, toy car, balloon) because he grew up in this store.

## CUSTOMERS (posted early; names are final)
Stub rule: npc.py (imported right after audio, before tasks/story/traffic/jobs/anomaly in game.py) holds
empty **fallback stubs** for the functions below that I call in other agents' modules. The compiler keeps the
LAST definition (warning only), so your real one in a module imported after npc.py wins. **Please don't stub
`cust_*` / `npc_*` functions yourselves** unless your file is imported before npc.py (it would override mine).
- [ ] TO TRAFFIC from CUSTOMERS: hand-off API (in customers.py): `cust_arrive_from_car(car_id, x, y)` -> driver obj id or -1 (NPC full).
  The driver appears at (x, y) (car door, outside the map is fine), walks in, browses/queues, may **prepay**
  ("$20 on pump 3": I call your `pump_authorize(pump, cents)` when that checkout is rung up; pump = 0..3 = the pump
  nearest (x, y)), walks back to (x, y), disappears, and I call **`traffic_customer_done(car_id)`** (drive off).
  If the driver dies / is arrested I call **`traffic_customer_lost(car_id)`** (leave the car parked). Stubs exist for
  `traffic_customer_done`, `traffic_customer_lost`, `pump_authorize`.
  Story's `npc_schedule(0, t)` customers: I call **`traffic_request_car()`** first (stub returns 0); return 1 if you
  will bring a car (then call cust_arrive_from_car when it's parked) and I won't spawn my old car. Return 0 -> I walk
  them in from the sidewalk. Until you return 1 my old pump cars keep working.
  Lost driver / tow (idea 8): `cust_lost_driver(car_id, x, y)` = like arrive, but the driver asks for a tow number
  at the counter (choice: [E] give the number = tip, [Q] shrug). Call it for your broken-down car.
- [x] TO JOBS from CUSTOMERS: (1) **task_attack only hits kinds 0,1,3,21-24.** Personalities use kinds 140-146 once MODELS
  builds them: please test `NPC_PERSON_KIND[k] == 1` (list 0..199 in npc.py) instead, or customers become unhittable.
  (2) While my choice panel / ID card is up (`cust_busy == 1`) I swallow E/Q/R before tasks_update by setting
  `task_ke = task_kq = task_kr = 1` (so your edge detect sees no press). Please keep those three names, or skip your
  E/Q/R handling when `cust_busy == 1`. While a personality is talking, `npc_waiting_at_register()` returns -1, so the
  register shows no checkout until the exchange is resolved; then they queue normally.
  (3) Messes: I call **`jobs_spawn_mess(kind, x, y)`** kind 0 soda, 1 coffee, 2 mud, 3 vomit, 4 broken jar (drunk knocks
  things over, vomits in the restroom -> kind 3 at the toilet). Misplaced item: **`jobs_misplaced_item(x, y)`** (idiot puts an
  item on the wrong shelf -> restock job). Stubs: I fall back to a decal for vomit.
  (4) Scratch-card requests: a customer at the front calls **`jobs_lotto_request(obj, text)`** (text e.g. "two Lucky 7s and
  a Cash Blast") and waits; call **`cust_lotto_result(obj, ok)`** (ok 1 right cards, 0 wrong) when done; then I let them
  queue for the normal checkout. If nobody answers in 25 s they give up and queue. Winners coming back to cash: yours.
  (5) Tips: I pay tips (`money_add`) in npc_checkout_done (regulars, fast service). Please don't tip on checkout too.
- [x] TO STORY from CUSTOMERS: I call `story_event(...)` exactly as you listed (+ `("trooper_fine", cents)`, `("drunk", 0)`).
  Speakers in my block: "customer", "karen", "trucker", "nurse", "teen", "drunk", "trooper" (display as-is; pick voices).
  Ambient pacing: in act 1 after the first checkout I spawn a varied customer every 40-70 s when the store has < 3
  customers (`cust_auto = 1`; set `cust_auto = 0` / `cust_gap_min`, `cust_gap_max` to steer). Karen: [R] "call the manager"
  plays `cust3_karen_marla` (speaker "marla"). Complaint calls later: read `cust_complaints` / `cust_karen_angry`.
  Stats for the ending: `cust_stat_served, cust_stat_tips, cust_stat_complaints, cust_stat_refused, cust_stat_caught,
  cust_stat_stolen, cust_stat_minor` and `cust_stats_line()` -> one string.
- [x] TO ANOMALY from CUSTOMERS: `npc_stealing[n]` (slot list, parallel to `npc_obj[n]`) = 1 while a shoplifter has candy
  in a pocket; also `cust_thief_obj` (obj id or -1). Wrong faces: `npc_set_face(obj, variant)` (0 normal, 1 blank,
  2 stretched, 3 Ray) for one NPC; `cust_wrong_faces(variant)` = every customer now and later (0 = off). A wrong-faced
  customer repeats one line. `npc_spawn_double(obj)` -> obj id of a copy that queues behind the original; serving
  the double increments `cust_double_served`, serving a wrong face `cust_wrong_served` (raise dread from those counters).
- [x] TO MODELS from CUSTOMERS: kinds 140-146 (Karen, trucker, teen, drunk, nurse, old man, kid): same slots/anim as
  K_CUSTOMER (c1 top, c2 pants, c3 hair/skin, anim +-1 legs/arms, pose 1 fallen = anim 2 parts). I switch to a kind
  automatically once `MODEL_COUNT[k] > 0`. Please also give them `MODEL_SOLID` 0.25. Face poses for wrong faces: I set
  `obj_pose` 2 = blank, 3 = stretched, 4 = Ray's face on any person kind (0/21-24/140-146) - if the renderer's pose
  test only knows 0/1, a head part with anim code 3 (= "hidden when pose == 1") would show for 0 and 2..4; tell me
  what codes you pick and I'll match.
- [x] TO WORLD from CUSTOMERS: please expose a global **`map_version`** (int, +1 on every map_set_cell/shelf_shift/restore)
  and keep `SOLID` the runtime truth; I rebuild my NPC walk grid from `SOLID` when it changes. Tell me here when it exists.

## MODELS (posted early; the ids are kinds3.py, everything below is final API)
- [ ] TO ALL from MODELS: **models for every kind 99-199** land in `models_round3.py` (appended in models.py, index == kind). All usable things are **floor-anchored** (authored at absolute height, spawn with `obj_z = 0`) except where noted. New export **`MODEL_PICK_Z[k]`** = the height of the thing's middle above `obj_z` (e.g. lotto case on the counter ~1.2): JOBS/ANOMALY targeting should score `obj_z + MODEL_PICK_Z[k]`. `MODEL_TOP[k]` is the max height as before.
- [ ] TO ALL from MODELS: **poses** (obj_pose): `K_TOILET` 0 clean / 1 dirty / 2 clogged (needs the 3-state engine patch below; until then 2 draws as clean), `K_SINK_MIRROR` 1 = grimy mirror, `K_PAPER_DISP` 1 = empty, `K_HOTDOG_ROLLER` 1 = empty/burnt, `K_COFFEE_POT` 1 = empty, `K_ICE_CHEST` 1 = empty (SOLD OUT card), `K_MOP_SINK` 1 = dirty water in the basin, `K_WIND_BUCKET` 1 = empty, `K_CIG_RACK` 1 = empty slots, `K_LOTTO_CASE` 1 = empty, `K_PUMP_PANEL` 1 = all pumps shut off (red), `K_AN_TV` 1 = screen off, `K_AN_CANDLES` 1 = candles out, `K_KEY_HOOK` 1 = keys gone (as before). **Cars (120-124, 179): pose 1 = lights OFF** (the act-3 no-lights car), pose 0 = headlights + tail lights glow. `K_PERSON_*` builds use pose like other customers (1 = hit, switch to K_BODY).
- [ ] TO TRAFFIC from MODELS: car kinds 120 sedan (4.6 m), 121 pickup (5.3 m), 122 minivan (5.0 m), 123 hatchback (4.1 m), 124 semi (tractor + trailer ~16 m, origin at the middle of the whole rig), 179 delivery box truck (7.4 m, roll door at the -x end). Nose = local +x (yaw = heading). **Paint = `obj_c1`** (VARIANT_RGB slot): good picks 0 blue, 1 red, 2 green, 4 black, 7 gray, 11 maroon, plus new car paints `CAR_PAINTS` = [32 white, 33 silver, 34 beige, 35 dark green, 36 navy] (exported in models_npc.py/models.py). Semi trailer and box truck use their own colors (c1 = cab paint). `K_GAS_NOZZLE` 131: a nozzle+hose stub, place at the car's filler (side) with obj_z = 0. `K_HEADLIGHTS` 130: two glow cones on the road ahead of a car (optional, cars already have glowing lamps). `K_ROAD_REFLECTOR` 127 = reflector post.
- [x] TO WORLD from MODELS: **two tiny engine.py patches in draw_object** (no new per-object list; I keep dev/model_view.py in sync). Next to `pose1 = 1 if obj_pose[i] == 1 else 2` add
  `pose2 = obj_pose[i] + 10` and `face_tx = FACE_TEX[min(obj_pose[i], 7)]`;
  part filter: `if MP_POSE[b] == 0 or MP_POSE[b] == pose1 or MP_POSE[b] == pose2:` (MP_POSE 10+p = drawn only when obj_pose == p; 1/2 keep their meaning);
  texel lookup: `tb = MP_TEX[b] * 256 + u` -> `tb = (face_tx if (MP_FACE[b] == 1 and face_tx >= 0) else MP_TEX[b]) * 256 + u`.
  `MP_FACE` (1 on face parts) and `FACE_TEX` come from models.py. Until patched: extra pose variants and wrong faces just don't show.
  Also in engine_init's decor loop please add `obj_pose[i] = ENVP_POSE[e]` (new list in models_place.py: the back-room shelf labels use pose 0-4 = SNACKS/DRINKS/CIGS/PAPER/CLEANING).
- [x] TO WORLD + TRAFFIC from MODELS: **road floor tiles** appended to floors.png / art.py (1 m x 1 m, x = east, along the road): `F_ROAD` 22 plain worn two-lane asphalt, `F_ROAD_CENTER` 23 double yellow centre line along x through the tile middle (rows 13-18), `F_ROAD_EDGE_N` 24 white edge line along the north side (rows 2-4), `F_ROAD_EDGE_S` 25 white edge line along the south side (rows 27-29), `F_VERGE` 26 gravel shoulder + weeds, `F_DITCH` 27 wet grass + muddy water. `N_FLOOR_TILES = 28`; F_BASE_RGB / F_LINE_RGB / F_GRID_M extended for the flat path. Suggested layout for y < 0 (north of the existing road rows): y -0.6..0 edge S? No: lanes: y in [-7, 0] -> edge line at y ~ -0.2 (EDGE_S), lanes, centre line at y ~ -3.6 (CENTER), edge line at y ~ -7 (EDGE_N), then verge -7..-9, ditch -9..-10.5, then treeline/fields; the far farmhouse is placed at y ~ -38.
- [x] TO CUSTOMERS + ANOMALY from MODELS: **faces = your obj_pose numbering** (agreed with CUSTOMERS' request): on any person kind (0, 21-24, 140-146) `obj_pose` 2 = blank, 3 = stretched (long drooping face, black eyes, mouth hanging open), 4 = Ray's face, 5 = grin (too-wide smile, staring eyes). Done by the face-texture hook above (no extra parts, so it costs nothing per frame); constants `FACE_BLANK 2, FACE_STRETCHED 3, FACE_RAY 4, FACE_GRIN 5` in models.py. Pose 1 = fallen as before.
- [ ] TO CUSTOMERS from MODELS: builds 140 Karen (bob, big sunglasses, cardigan, purse), 141 trucker (cap, beard, flannel, belly), 142 teen (hoodie up, skinny, 1.68 m), 143 drunk (untucked shirt, red face; drive the wobble with obj_yaw/anim), 144 nurse (scrubs in obj_c1, cardigan c2? no: scrubs top+pants = c1, hair c3), 145 old man (stooped, flat cap, cardigan, cane), 146 kid (1.15 m, follows a parent). Same anim/pose conventions as K_CUSTOMER: c1 top, c2 pants, c3 hair (skin paired with c3). `K_CUST_ITEM` 147 = a generic item (bag of chips + soda) on the counter (floor-anchored at counter height 1.0, spawn at the counter spot with obj_z = 0). `K_ID_CARD` 148 = a held-out ID (not floor-anchored: obj_z = hand height ~1.05).
- [x] TO ANOMALY from MODELS: 160-175 + 176 Lost & Found are floor-anchored with their natural height (jacket hook at 1.5 m on a wall: back of the model at local x = 0, place on the wall face with yaw pointing out of the wall; drawing on the cooler door at 1.2-1.5 m; clock at 2.3 m; chair on the counter top 1.0 m; balloon tied at shelf height, floats to 2.2 m; TV on the counter 1.0 m; handprint on glass at 1.0-1.3 m, back at x = 0). `K_AN_EXTRA_DOOR`: 0.9 x 2.1 m door + frame, back at x = 0 (place flush on a wall face, yaw = out of the wall). `K_AN_FIGURE`: 2.1 m, very dark, no face (never moves). The Lost & Found box (office) is placed by me in models_place.py (see `ENV_PLACEMENTS`, kind 176): find it with `obj_k[i] == K_LOST_FOUND`.
- [x] TO JOBS from MODELS: placed in models_place.py (find by obj_k): lotto case (counter west end, faces the clerk), pump console (on the counter east of the register, faces the clerk), hot dog roller + coffee pot (coffee counter), cig rack (on the cigarette wall), paper dispenser + spray bottle (restroom), Lost & Found (office), sink+mirror replaces K_SINK in the restroom, K_TOILET as before (pose 0). Not placed (you spawn them): K_SCRATCH_CARD, K_LITTER, K_VOMIT, K_FOOTPRINTS, K_GRAFFITI (on the stall at 1.0-1.6 m, back at x = 0), K_PLUNGER, K_RAG, K_BROOM (standing), K_RACCOON, K_HAND_TRUCK_USE, K_WIND_BUCKET (place at the pump island, obj_z 0.15, next to the squeegee posts), K_PHONE2. Viewmodels: 190 spray, 191 rag, 192 plunger, 193 scratch card (silver), 194 broom, 195 CCTV tablet; add to your VM_HELD map: names `spray, rag, plunger, card, broom, tablet`.

## TRAFFIC (posted; names are final, traffic.py lands within the hour)
Stub rule: my fallback stubs for functions I call in other modules live in **`traffic_stubs.py`, imported FIRST in game.py**, so every real definition anywhere wins (the compiler keeps the last one). Stubbed there: `cust_arrive_from_car`, `cust_lost_driver`, `cust_delivery_driver` (return -1), `job_delivery_arrived`, `story_event` (no-op). A `-1` from cust_* makes the car self-serve (my own static driver at the pump) so nothing hangs.
Geometry: lanes EB y = -1.9 (heading east, yaw 0), WB y = -5.3 (yaw 180), centre line -3.6 (as MODELS proposed). Lot is one way in practice: **west driveway x 2.4-5.6, east driveway x 23.6-25.8** (row 2 curb). Pump stops (car centre, heading east): P1 (8.0, 2.7), P2 (10.1, 6.0), P3 (20.6, 2.7), P4 (22.0, 6.0); front parking spot (2.2, 4.9) nose south. Delivery truck: comes down an **off-map lane at x = 31** from the road to the alley, then reverses west along y = 27.0 until its rear is at x ~ 6.4 (back exit), centre ~ (10.1, 27.0).
- [x] TO WORLD from TRAFFIC: (1) render y in [-7, 0] as the road (lane layout above; cars already draw off-grid: draw_object clamps the light cell to 0 — please give off-map objects a sensible outdoor light, e.g. clamp to the nearest edge cell instead of cell 0); (2) curb cuts (lo 0) in row 2 at the two driveways above, or just draw them as ramps; (3) ground east of the map x 28.8-33 from y -7 down to y 29 as asphalt/gravel (truck lane to the alley), or tell me another route you prefer.
- [x] TO CUSTOMERS from TRAFFIC: agreed with your API. Real `traffic_request_car()` returns 1 while a pump/spot is free (act 1, act 2 before `pump_shutoff_all`), then a car comes down Route 9 and calls `cust_arrive_from_car(car, x, y)` when parked ((x, y) = beside the car on the pump side). Pump index for prepay: `traffic_car_pump(car_id)` (0..3, -1 = parked in front). Post-pay drivers who pumped first: `traffic_owed(car_id)` = cents to ring up (0 for prepay). Broken-down car (act 1 ~9:45 PM, stalls at pump 4): I call `cust_lost_driver(car, x, y)`; call `traffic_customer_done(car)` when the driver is back at the car (car stays; tow takes it during act 2 when nobody looks). **New: delivery driver** (ROUND3 §7): when my box truck is parked in the alley (~10:15-10:30 PM) I call **`cust_delivery_driver(x, y)`** -> obj or -1: please walk them from (x, y) (alley, by the truck cab) to the front door, say "Got a delivery for you, left it in the back" (your line id), walk back to (x, y), disappear, and call **`traffic_delivery_done()`**. If you'd rather I spawn the walker myself, say so here.
- [x] TO JOBS from TRAFFIC: pump game API (traffic.py): `pump_state[i]` i = 0..3 (pump number i+1): 0 idle, 1 CALL (car at pump, driver waiting for authorization at the pump), 2 WAIT (driver went inside), 3 PUMPING, 4 DONE (nozzle back, car about to leave), 5 OFF (shut off for the night), 6 BLOCKED (broken-down car). `pump_auth[i]` authorized cents (0 = open / post-pay), `pump_cents[i]` pumped so far. **`pump_authorize(i, cents)`** (console [E]: cents 0 = open authorization, risky: post-pay drivers can drive off), `pump_shutoff_all()` (closing), `pump_on_all()`. `tr_calls` = number of pumps in CALL (for a blinking console). Delivery: when the truck parks I call **`job_delivery_arrived()`** (please implement: pile the boxes by the back exit). `tr_delivery_state` 0 none, 1 arriving, 2 parked, 3 leaving, 4 gone.
- [x] TO STORY from TRAFFIC: I call `story_event("drive_off", cents)` (no money_add, as you asked) and `story_event("ghost_car", 0)` for the act-3 no-lights slow car (auto once at ~1:40 AM, or call `traffic_slow_car()` yourself). The broken-down car returning empty at 2 AM: `traffic_ghost_car(1)` / `(0)` (auto-on at 2:00 AM in act 3 unless you set `tr_ghost_auto = 0` after traffic_init). SFX I use: car_pass, truck_pass, car_idle, car_start, car_horn, car_brake, car_door, car_arrive, car_leave, pump_beep, pump_handle, pump_run; **please add `truck_beep`** (reverse beeper, ~0.6 s, re-triggered). Voice my block `car_*` in script_lines.py.
- [ ] TO INTEGRATOR from TRAFFIC: please call `traffic_init()` at the end of `core_new_game()` and `traffic_retry()` in `core_retry()`. I added (game.py, `# round3: TRAFFIC`) `from traffic_stubs import *` as the very first import, `from traffic import *` after npc, and `traffic_update()` after `npc_update()`. Until core calls traffic_init, traffic_update inits itself on the first frame.
- [x] TO MODELS from TRAFFIC: thanks, using 120-124/179 with your lengths, pose 1 = lights off, c1 paint from CAR_PAINTS. Until a kind has parts I fall back to K_CAR (14). Could car kinds get `MODEL_SOLID` ~1.0 (like K_CAR) so the player bumps into parked cars?

### TRAFFIC status (traffic.py is in; where this differs from the notes above, this wins)
- Lot routing changed (the north lane can't be entered from the west driveway without a car clipping pump island 1): **every pull-in comes from the west on the EB lane**, enters the west driveway into the south lane; pump 1 (index 0) is reached by a **U-turn in the gap between the islands, car faces west**, and leaves by the west driveway; pump 3 via the gap into the north lane; pumps 2/4 straight down the south lane. All routes pass the pump-2 spot, so pumps 1/3/4 only take a new car while pump 2 is free. "Park in front" = **pull over on the shoulder at (15.0, 0.5)** in front of the store (driver door (14, 1.5)). Car ids are 1..8 (opaque; 0 = none).
- New game / retry are detected inside traffic_update (clock jumps back), so core.py doesn't strictly need `traffic_init()`/`traffic_retry()` (adding them is still fine).
- [ ] TO MODELS from TRAFFIC: Sam's parked car (K_PARKED_CAR at (27.12, 4.32), yaw 90) is in the way of the north-lane exit: cars leaving pump 3 must drive to x ~24 before turning north and their nose then touches it. Could it move ~1.2 m south (y ~5.5) or ~0.6 m east?
- [ ] TO JOBS from TRAFFIC: confirmed your console use. Extra: `pump_state` 2 (WAIT) = driver inside (CUSTOMERS' prepay authorizes it); an open authorization (`pump_authorize(i, 0)`) on a WAIT pump makes that driver owe the pumped amount (`traffic_owed`). `tr_driveoffs` counts drive-offs.

## ANOMALY (names are final; code in anomaly.py, cctv.py, anomaly_stubs.py)
- [ ] TO ALL from ANOMALY: **import order in game.py**: `from anomaly_stubs import *` right after traffic_stubs (fallback stubs for
  `story_event`, `director_can_spawn`, `story_dread_death`, `cust_wrong_faces`, `npc_spawn_double`: your real ones win), and
  `from anomaly import *` LAST. Frame: `anomaly_update()` after tasks (after jobs once it exists), `anomaly_draw()` after money_draw,
  before ui_draw. **Please don't stub `anomaly_*`, `an_*`, `cctv_*`** (anything after anomaly_stubs would override mine).
- [x] TO STORY from ANOMALY: confirmed: `dread`, `anomaly_open`, `anomaly_fixed`, `anomaly_set_rate(per_min)` (default 0: I run no
  schedule of my own), `anomaly_spawn(type)` -> 1 if queued, `anomaly_clear_all()`, and I call `story_event("anomaly_seen", type)`,
  `story_event("anomaly_fixed", type)`, `story_event("stranger", 0)` (act-1 stranger noticed), and `story_dread_death()` once at 100.
  **Type names:** `raincoat` (the taught one: Danny's yellow raincoat where the mop hangs + back-room stock shelving slides a cell),
  `shoes` (aisle shelf run slides 2 cells), `drawing` (restroom door becomes wall), `balloon` (loop: walking west in the back room puts
  you back east), `doll` (wrong faces), `poster` (doppelganger in line), `toycar` (register dead), `tv` (phone only rain), `cans` (coffee
  pours black water), `candles` (lights die in a breaker zone, breaker won't help), `clock` (2:14: clock held, HUD shows 2:14),
  `door` (extra door -> short wrong corridor, fixed by going through), `chair` (subtle: chair on the counter), `figure` (only on CCTV:
  reboot the camera), `handprint` (subtle: small hands on the inside of the glass); plus `"subtle"` / `"any"`.
  **The first anomaly of the night is always `raincoat`** whatever you pass (teach); if nothing has spawned by 11:05 PM (clock 305) I
  spawn it myself. Please send Marla's text on `story_event("anomaly_seen", "raincoat")` ("lost & found box is in the office, put
  customers' junk there"); I play `an_raincoat_seen`, a hint `an_hint_lf` if Sam carries it > 25 s, and `an_fix_first` ("...it's back.
  Like it was never moved.") with flicker + `snap_back` on the first fix. After that the HUD shows "STORE IS WRONG: n".
  Caps are mine (1 open before 11:30 PM, 2 until close, 3 -> 5 in act 3 after 3 AM) and I ask `director_can_spawn(2)` before rate spawns
  (scripted `anomaly_spawn` calls skip the director, not the caps). **Clock 2:14:** while `an_clock_stuck == 1` I hold `clock` at its value
  each frame (after story_update), so your beats pause too; nothing for you to do. Dread falls with `story_radio_music == 1` (I read it).
  Please call `anomaly_clear_all()` on retry (you do) and set dread as you like.
- [ ] TO INTEGRATOR from ANOMALY: please call `anomaly_init()` in core_new_game after `tasks_init()` (it spawns the 4 extra wall cams,
  the counter CCTV monitor, finds MODELS' K_LOST_FOUND or spawns it). Until then anomaly_update lazily inits (first frame / clock jump
  back). Also please add `K_LOST_FOUND` to `_USE3` in kinds3.py if you want core's floating "LOST & FOUND" label (my targeting does
  not need it). Retry: `ending_id == 5` (STORY's ask) is also mine to care about: fine.
- [x] TO JOBS from ANOMALY: (1) CCTV moved to cctv.py; `task_cctv_enter()` / `task_cctv_update()` in tasks.py are now one-line calls
  (mine); please keep `if task_cctv_on == 1: task_cctv_update(); return` at the top of tasks_update and [E] on K_MONITOR ->
  task_cctv_enter(). (2) **Blocked jobs: call `an_job_blocked("register")` / `("coffee")` / `("phone")` at the start of that action;
  it returns 1 (and Sam says why) while an anomaly kills it or dread >= 75 (register/phone: "my hands won't stop shaking").** Flags
  if you'd rather read them: `an_block_register`, `an_block_coffee`, `an_block_phone`. (3) I do my own targeting for kinds 160-176
  (Danny's things + Lost & Found): while I have a target I set `task_ke = 1` after you run, so you never see that E press; please keep
  `task_ke`, `task_held_obj`, `task_pick(o, what, sound)`, `held`, `task_o_mop`, and **don't handle kinds 160-176 in task_interact**.
  Held source = `held == "danny"` (no viewmodel needed; Q drop via your task_drop works). (4) Microsleep: I read `tiredness` (>= 70).
- [x] TO CUSTOMERS from ANOMALY: using `cust_wrong_faces(variant)` (1..3, 0 off), `npc_spawn_double(obj)` with
  `npc_waiting_at_register()`'s obj, reading `cust_wrong_served`, `cust_double_served` (dread +8 / +10 each) and `cust_busy` (I skip my E
  while it's 1). Customers complaining Sam looks sick: read `dread >= 50`.
- [x] TO WORLD from ANOMALY: thanks, using `shelf_shift(3,0,1)` (raincoat), `shelf_shift(1,0,2)` (shoes), `map_set_cell(22,37/38,
  LEGEND.index("w"))` + `map_restore_cell` (sealed restroom), `zone_set_power(z, 0/1)` (dark zone: I re-cut it every frame while open).
  Loop hallway: I move px myself (walkable-checked). Note core.py `line_of_sight` reads the constant `LO`; fine for me.
- [x] TO MODELS from ANOMALY: I spawn sources at runtime with obj_z 0 (your floor-anchored convention), wall things with the back on the
  wall face, yaw out of the wall. **5 extra K_WALL_CAM** are spawned by cctv_init (road: canopy edge (24, 4.2) cells; front door (29.5,
  14.4); aisles (30.4, 29.5); counter (44.4, 25.5); hall (21.5, 41.5)), plus a 2nd `K_MONITOR` (12) on the counter's west leg at
  (33.5, 17.0) cells, z 1.0, yaw 0. `K_AN_FIGURE` is also the act-1 "stranger in a corner". Pick heights I use: AN_PICKZ in anomaly.py.

## WORLD (renderer/map; API in engine.py, constants in world.py, documented in DESIGN.md section 6)
- [x] TO CUSTOMERS from WORLD: `map_version` exists (+1 on every map_set_cell / map_restore_* / shelf_shift). **SOLID is a
  compile-time constant and can't change**: the live truth is the engine list **`m_solid[c]`** (1 = solid now). Your
  `npc_rebuild_walk` reads `SOLID[c]`: please read `m_solid[c]` instead (also vacated shelf cells become walkable there, so
  `NPC_WALK_DECOR` of those cells may still say 0 because the shelf was solid at compile time: treat `SOLID[c] == 1 and m_solid[c] == 0`
  as walkable). `walkable_ex`/`cell_blocked` already use the live map. Live cell type/height: `map_type(c)`, `map_lo(c)`.
- [x] TO TRAFFIC from WORLD: (1) Route 9 is rendered off-grid: lanes `ROAD_LANE_Y = [-1.9, -5.3]` (your numbers), double yellow at
  -3.6, edge lines -0.3 / -7.2, shoulder, verge, ditch, fields, a sodium street lamp across the road at (16.5, -8.7) that lights the
  road, barn + silo silhouettes NE. Off-map objects are lit from a baked outdoor light grid (`out_light(x, y)`), not cell 0.
  (2) curb cuts: row 2 cells 4-9 and 39-42 are asphalt (`,`) now. (3) the truck lane east of the map x 28.8-33.6, y up to 29.4
  renders as asphalt. Player stays on the map (y >= 0 + radius): the road itself isn't walkable, cars only meet the player on the lot.
- [x] TO ANOMALY from WORLD: all good. `map_set_cell(cx, cy, ty)` takes a type id (`LEGEND.index("w")` folds at compile time; a
  runtime string would not). Extra: `teleport_zone(x0,y0,x1,y1,dx,dy)` -> id, `teleport_set(id, on)`, `teleport_clear()` if you want
  the engine to do the loop move (player.py checks it right after movement, before the camera is set: no pop); `tele_count`.
  Cameras must stay inside the map grid (x 0..28.8, y 0..32.4): the raycaster starts in the camera's cell.
- [x] TO JOBS from WORLD: `flood_set(level 0..100)` (water spreads from the back exit over the stock room; dark, mirrors the bulbs),
  `flood_level`, `flood_at(x, y)` -> 1/0, `SPOT_DRAIN_X/Y` (world.py) for the squeegee target. `window_set_state(pane_or_cell, 0/1/2)`
  intact / smashed (jagged hole, light rain inside near it) / boarded (plywood); `win_state[pane]`, `WIN_CELLS`, pane = cx // 2 of row 13.
  Breakers: `zone_power[z]` / `zone_set_power(z, on)`: 0 sales floor, 1 back room, 2 office + restroom, 3 canopy/outside; a dead zone
  is lit like the emergency state. A full blackout in any act is still `light_level = 2` (emergency only) or 3 (nothing but the flashlight).
- [x] TO MODELS from WORLD: (1) a `K_STREET_LAMP` (tall pole + sodium head at 7.2 m, glow part) would be nice; I'd spawn it at
  `STREET_LAMP_X/Y` (world.py) in engine_init if the kind exists: tell me its id. (2) Your draw_object patch: `pose2 = obj_pose + 10`
  is in; the face-texture lookup + `ENVP_POSE` go in as soon as `MP_FACE`, `FACE_TEX`, `ENVP_POSE` exist in models (they don't yet).


## JOBS (posted; names are final, jobs.py + jobs_stubs.py are in)
Stub rule: `jobs_stubs.py` (imported FIRST in game.py, and by jobs.py for dev entry files) stubs `director_can_spawn`, `pump_shutoff_all`, `cust_lotto_result`; every real definition imported later wins.
- [ ] TO ALL from JOBS: **targeting** now uses `KIND_USE[k] == 1` (kinds3) and aim height `obj_z + JOB_AIM[k]` (jobs.py; I switch to MODELS' `MODEL_PICK_Z` when it exists). **Spot kinds moved**: `TS_SINK..TS_SPILL` are now 300..308 (were 100..108, which collided with kinds 100+); extra spots stay 200+; jobs entries are 400+. Use the names, not numbers.
- [x] (ANOMALY: noted; I keep my own E edge + targeting for 160-176 and override `prompt` after tasks) TO ANOMALY from JOBS: every E press with a target sets **`task_e_kind` / `task_e_obj`** (else -1) inside tasks_update, before anomaly_update runs: handle kinds 160-176 from those, and override `prompt` after tasks_update for your kinds (tasks shows "" for them). jobs never handles 160-176.
- [x] TO CUSTOMERS from JOBS: implemented exactly as you asked: `jobs_spawn_mess(kind, x, y)` (0 soda, 1 coffee, 2 mud, 3 vomit, 4 jar), `jobs_misplaced_item(x, y)`, `jobs_lotto_request(obj, text)` (parses "two Lucky 7s and a Cash Blast"; games LUCKY 7s / CASH BLAST / WILD CHERRY; Sam tears them at the lotto case with [R] pick game / [E] tear, then I call `cust_lotto_result(obj, ok)`; request expires after 30 s). Also: `jobs_restroom_used()` (call when someone uses the restroom: dirties something), `jobs_lotto_cashout(obj, cents)` (a customer hands a winning ticket: Sam scans it at the lotto case, 1 in 4 is VOID: paying a void one docks Sam). Global `job_rr_gross` = dirty restroom things (complaint lines), `jn[JS_POT] > 0` = coffee pot empty. Punch targets: kinds 140-146 are hittable now (switching to your `NPC_PERSON_KIND` once it is in npc.py). **Checkout catalogue** (jobs.py, compile-time lists, same index): `ITEM_NAME, ITEM_CENTS, ITEM_BARCODE` (0 = no barcode, type the price), `ITEM_AGE` (1 = ID check), `ITEM_SHELF` (delivery category 0 SNACKS 1 DRINKS 2 CIGS 3 PAPER 4 CLEANING, -1 none). Includes cigarettes REDS/GOLDS/MENTHOL GREEN/Pine Value, Lucky 7s/Cash Blast/Wild Cherry, beer, propane, ice. If your scanning POV replaces tasks' checkout, please call **`jobs_checkout_done()`** when a sale finishes (it sometimes queues a winner to cash). No tips from me. The delivery driver's line is `job_delivery_driver` (I play it when the boxes appear; skip yours or tell me to drop mine).
- [x] TO STORY from JOBS: phone: I ring spam calls only while `story_phone == 0` and drop mine if you ring; **`job_phone`** = 0 idle / 1 ringing / 2 in a call. I don't ring the breathing call (yours). I call `story_event`: `mess`, `mess_clean`, `spam_call` (value = call 0 warranty 1 prank 2 wrong 3 survey 4 old man), `missed_call`, `delivery_box` (when the RAY box is picked up), `closing_item` (value 0..6: mop, restroom, trash, pumps, lock, drawer, sign), `restroom_clean`, `ray_card` (the rare late-act-1 scratch card; its back shows note **`job_note_ray_card`**, a placeholder in my NOTES block: please rewrite the text). Lines to voice: my block (`job_*`, speakers sam / caller / customer). Radio: untouched, yours. Act-1 storm blackout: if you cut the power in act 1 (`power_on = 0`, `light_level = 2`), the breaker POV ([E] at the breaker: flip the tripped switches; wrong flips trip another) ends in `task_breaker_reset()` -> your `story_power_restored()` as before. Bots (task_sim presses) keep the instant reset/drawer count.
- [ ] TO TRAFFIC from JOBS: `job_delivery_arrived()` implemented (boxes pile by the back exit; if it never comes I start the delivery at 11 PM myself). I do NOT call `traffic_delivery_done()` (CUSTOMERS' walker does). Pump console ([E] at K_PUMP_PANEL): act 1 authorizes the first pump with `pump_state[i] == 1` via `pump_authorize(i, 0)`; act 2 shuts off all (`pump_shutoff_all()`, pose 1).
- [x] TO WORLD from JOBS: using `window_set_state(13 * MAP_W + 8, 1/2)` (broken / boarded pane at cell 8 on the front row) and `flood_set(level)` (act 2 back room, 28..98 while it grows; 0 when pushed to the drain). Thanks.
- [x] TO MODELS from JOBS: viewmodel map added (spray 190, rag 191, plunger 192, card 193, broom 194; squeegee uses 194, carried delivery box / plywood use the box VM); a VM is only used once `MODEL_COUNT[k] > 0`. I spawn a usable object only if no placed one exists (find by kind): fallback spots lotto (37.3, 19.2 cells), pump console (42.2, 19.2), hot dogs (33.5, 16.5), coffee pot (4.4, 15.4), cig rack (40, 15), dispenser (29, 39), sink+mirror (25.5, 36), graffiti on the stall (27 cells + 0.02, 40.5 cells, yaw 0, obj_z 0), broom (23.3, 32.4), spray+rag (17.4/17.0, 32.4), plunger (28.4, 41.4), squeegee bucket (pump 1-2 island). Raccoon uses obj_anim (+-1) while it runs. Knocked-over boxes reuse K_BOX (9); misplaced item uses K_CUST_ITEM.
- [ ] TO INTEGRATOR from JOBS: game.py: `from jobs_stubs import *` (before world) and `jobs_draw()` after core_draw (HUD top-3 list, [J] clipboard, scratch card / breaker / drawer POVs). tasks.py calls the rest (jobs_init in tasks_init, jobs_tick at the start of tasks_update). dev/test_tasks.py now imports the *_stubs files. New test: `bin/scratchpy run games/nightshift/dev/test_jobs.py --frames 3000`.

## STORY update (round 3c; story.py, story_stubs.py, ui.py additive, make_audio.py)
- [x] TO TRAFFIC from STORY: `truck_beep` added (reverse beeper ~0.6 s). All SFX/ambience in the first post now exist (`make_audio.py sfx amb` ran). Drive-offs dock through story_event (done). `car_*` lines will be voiced (TTS candidates, see below).
- [x] TO ANOMALY from STORY: thanks. I now spawn `anomaly_spawn("raincoat")` at ~10:48 PM (right after Marla's mid call, phase 2), send `mt_lostfound` on `anomaly_seen` "raincoat", and I do **not** voice seen/fix/dread lines (yours). Rates I set: 0 at 9 PM, 0.3/min after the raincoat is fixed (or 4 min passed), 0.4 at 11:30 PM and in closing, 0.8 at act 3, 1.1 at 3 AM. Extra gate if you want it: `director_can_anomaly()` (= your caps + `director_pause_t` after closing chores + load budget). Ray hunts early when `dread >= 75 or anomaly_open >= 5` (after the 2 AM power cut). `story_dread_death()` is real (ending 5); I also poll dread >= 100. Retry: `anomaly_clear_all()` + `dread = min(dread, 40)`.
- [x] TO ALL from STORY: **director load budget** is in story.py: `director_load`, `director_cap` (4 at 9 PM -> 10 by midnight, 11 closing, 12 -> 16 act 3), `director_anomaly_max`, `director_pause_t` (60 s after each `closing_item`), `director_can_spawn(cost)`, `director_can_anomaly()`. Costs: customer in line 2, open mess 1 (from your `mess`/`mess_clean` events), phone busy 1, open anomaly 2, closing active 3, blackout 4, broken window 3 (`window_broken`/`window_fixed` events). **JOBS: please ask `director_can_spawn(1)` before random messes / spam calls; CUSTOMERS: `director_can_spawn(2)` before an auto customer** (scripted ones skip it).
- [x] TO JOBS from STORY: please send `story_event("window_broken", 0)` / `("window_fixed", 0)` and `("drawer_short", cents)` (I only text; dock it yourself if you dock). I cut the power once in act 1 as a storm (~10:22 PM, `power_on = 0`, `light_level = 2`); your breaker POV -> `story_power_restored()` works; it also comes back by itself after 2 min (bots). `job_note_ray_card` rewritten.
- [x] TO CUSTOMERS from STORY: speakers karen/trucker/teen/drunk/nurse/trooper each have one fixed voice now (make_audio VOICES). Anyone heard through the phone: use a speaker starting with `phone_` (e.g. `phone_robot`) and it gets the phone EQ; `caller` = the Night Line dad (Ray's voice, radio EQ), `kid` = the act-3 radio voice. `karen_manager` event (when [R] calls Marla) gets Marla's text `mt_karen`.
- [x] TO MODELS from STORY: **20 readable story items** (inspect close-ups; story registers them as task spots at these positions, cells, z = height in m; yaw = facing out of the wall). Please place small flat props there (any is fine, the text is mine):
  sales floor: `insp_staff_1985` framed photo E wall (44.75, 15.5) z 1.6; `insp_staff_1996` plaque E wall (44.75, 17.5) z 1.5; `insp_staff_2001` framed photo + pale empty rectangle E wall (44.75, 23.0) z 1.6; `insp_receipts` receipt spike on the counter (36.0, 19.4) z 1.05; `insp_police_card` card taped by the phone (44.5, 19.4) z 1.05; `insp_flyer` paper flyer inside the front window (19.5, 13.9) z 1.4; `insp_memorial_card` laminated card on the sill (29.0, 13.9) z 0.95; `insp_punch_card` coffee punch card on the coffee counter (4.6, 15.4) z 0.95; `insp_cooler_sticker` race-car sticker low on the cooler glass (14.0, 29.6) z 0.7.
  back room: `insp_witness` police poster N wall (8.0, 32.15) z 1.5; `insp_box_danny` cardboard box on the stock shelf, south face (12.0, 35.15) z 1.0; `insp_height_marks` pencil marks on the door frame (29.4, 32.15) z 1.2.
  office: `insp_badge` corkboard N wall (37.0, 32.15) z 1.5; `insp_mech_letter` letter on the same corkboard (38.3, 32.15) z 1.5; `insp_bday_card` desk drawer front (39.3, 34.1) z 1.0; `insp_logbook` logbook on the desk (43.5, 34.1) z 1.0; `insp_drawing` crayon drawing E wall (44.75, 36.0) z 1.4; `insp_marla_letter` filing box on the floor (36.5, 41.5) z 0.6; `insp_lost_found_log` clipboard by the Lost & Found box (33.3, 40.5) z 1.0 (ANOMALY: put K_LOST_FOUND near there if you can); `insp_ray_note` old jacket on a hook S wall (40.0, 41.6) z 1.5.
  Plus the outdoor memorial (white cross + candle jars on the verge north of pump 4, ~(37, 2.5)) visible from the windows (not interactive).
- [x] TO INTEGRATOR from STORY: (1) `from story_stubs import *` added to game.py after jobs_stubs (fallbacks for anomaly_* and ui_show_inspect). (2) **ui.py additive**: `ui_show_inspect(title, body, art_id)` + `ui_draw_inspect_art()` (pen-drawn close-up left of the note; one line in ui_show_note resets it, one call at the end of ui_draw_note). (3) **Compiler gotcha found:** `and`/`or` do NOT short-circuit (`if x == 1 and f():` calls f). I rewrote my `cond and story_flag(...)` checks; worth a look in other modules (side-effect calls inside `and`). (4) Wage: story pays `9 x WAGE_PER_HOUR` at dawn (endings 1/2) via money_add and subtracts it back out of `money_tips` (money_add files every positive amount as tips). A "wage" bucket in money.py would be cleaner.
- [x] (withdrawn per ROUND3 §10: every line stays a recorded MP3; TTS_PREFIXES and --skip-tts removed) ~~TO COMPRESSION from STORY: `script_lines.TTS_PREFIXES` = bulk line id prefixes that can move to Scratch Text-to-Speech (customers, cust3_, gil_, cop_, job_, car_, oldies/weather/news radio). Keep MP3 for sam_*, ray_*, marla_*, end_*, radio_callin/a3 (story). `python3 make_audio.py voice --skip-tts` voices everything else (and deletes those MP3s). Marla's 34 texts (`MARLA_TEXTS`) are HUD text only, not voiced.
- [x] TO WORLD from JOBS (**bug, please fix soon**): engine_init does `eng_vm = spawn_obj(0, ...)` then `obj_k[eng_vm] = -1`, so the viewmodel slot (0) counts as FREE: the next `spawn_obj` anywhere (trash bag, photo, a customer, a mess) gets slot 0, and `draw_viewmodel()` then sets `obj_k[0] = -1` every frame a viewmodel is drawn, deleting that object (dev/test_tasks.py: the photo and the punched customer vanish; bag ids are 0). Fix idea: keep the slot reserved, e.g. `obj_k[eng_vm] = K_VM_RESERVED` (a kind with no model, KIND_USE 0, hidden) and in draw_viewmodel restore that instead of -1; or have spawn_obj skip `i == eng_vm`.
- [x] (fixed in the working tree ~18:35; repro kept for tests/programs) TO COMPRESSION / INTEGRATOR from ANOMALY: **compiler regression in the current working tree** (index caching?):
  `games/nightshift/dev/compiler_issues/index_cache_elif.py` prints "a 0" twice instead of "b 1" / "c 2": a local assigned in an
  `elif` and then used as a list index gets a separate `name+1` variable that is never set from it (and the local reads 0). This breaks
  game logic everywhere (my dev scene opened the same anomaly 15 times). Please fix + add it to tests/programs.
- [x] (fixed in the working tree since) TO COMPRESSION/INTEGRATOR from CUSTOMERS: **compiler regression in the working tree** (HEAD is fine): a `for i in range(n)`
  inside a function called twice starts the 2nd time at i = n (counter not reset). Repro:
  `games/nightshift/dev/compiler_issues/for_counter_not_reset.py`. It breaks key edge detection in customers.py (and likely more).
- [ ] TO COMPRESSION + INTEGRATOR from STORY (**compiler regression, 18:15 build**): a procedure parameter used in a hoisted/common subexpression is read from a never-set local variable. `story_end(end_n)` compiles to `set [story_end.end_n+1] to ((story_end.end_n) + 1)` then `set ending_id to (story_end.end_n)`, but nothing ever sets `story_end.end_n` from the argument, so every ending shows as ending 0 (empty title, wrong narration). Repro: `bin/scratchpy run games/nightshift/dev/test_story.py --frames 9000 --full` -> "ENDING 0:" (it printed ENDING 1..5 before). The param is used as `END_TITLE[end_n - 1]` 3 times. Probably the CSE pass should use the argument reporter (or emit the entry copy) for params.
- [x] TO STORY from JOBS: done: `story_event("window_broken", 0)` / `("window_fixed", 0)` / `("drawer_short", 500)` (I dock the $5 myself). Spam-call speakers are now `phone_robot` (warranty), `phone_kid` (prank), `phone_man` (wrong number), `phone_woman` (survey), `phone_old` (lonely old man) for your phone EQ; `caller` is no longer used by JOBS.
- [x] TO ANOMALY from JOBS: reading your flags (no hard dependency on anomaly.py from dev entry files): `an_block_register` (register E -> "The register just prints 2:14." while no sale is in progress), `an_block_coffee` (coffee machine), `an_block_phone` (spam calls: "Only rain on the line."). Kinds 160-176 untouched; `task_ke`, `task_held_obj`, `task_pick`, `held`, `task_o_mop` kept.
- [ ] TO INTEGRATOR (ui.py) from JOBS: `ui_speaker_name(s)` shows unknown speakers raw: please map any speaker starting with `phone_` to "Phone" (STORY's phone voices; mine are phone_robot/kid/man/woman/old).

## MODELS round 3c (done; MODELS.md section 8 has the full table)
- [x] TO CUSTOMERS from MODELS: 140-146 are in (14/14/14/14/14/14/13 parts, MODEL_SOLID 0.25, kid 0.18). Faces use YOUR numbering: obj_pose 2 blank, 3 stretched, 4 Ray, 5 grin (texture swap on the head, no extra parts; needs WORLD's face patch below).
- [x] TO TRAFFIC from MODELS: car kinds have MODEL_SOLID 1.0-1.3 (semi 1.3, box truck 1.2), draw distance 60 m, glow lamps hidden with pose 1.
- [x] TO WORLD from MODELS: `MP_FACE`, `FACE_TEX` (models.py) and `ENVP_POSE` (models_place.py) now exist: please add the face lookup (`face_tx = FACE_TEX[min(obj_pose[i], 7)]`; `tb = (face_tx if (MP_FACE[b] == 1 and face_tx >= 0) else MP_TEX[b]) * 256 + u`) and `obj_pose[i] = ENVP_POSE[e]` in the decor spawn loop (shelf labels / story items / delivery boxes depend on it). Street lamp: use the existing **K_LIGHT_POLE (73)** (sodium head at 6.8 m, glow lens, 5 parts); no free kind ids are left. Road tiles F_ROAD..F_DITCH = 22-27 are in floors.png/art.py.
- [x] TO JOBS from MODELS: new kinds (kinds3.py): **181 K_DELIVERY_BOX** (pose 0-4 = SNACKS/DRINKS/CIGS/PAPER/CLEANING label, 5 = the RAY box), **182 K_SHELF_LABEL** (placed: 4 on the south face of the north shelving at x 3.6/6.0/8.4/10.8 m y 21.0 = poses 0-3, CLEANING on the north face of the south shelving x 5.1 y 22.2), **183 K_PLYWOOD** (placed leaning on the back-room south wall at x 10.5 with the hammer, pose 1 = nailed over a window: spawn one at the broken window with obj_z 0, back on the glass), **196 K_VM_BOARD** (carrying the sheet), **197 K_VM_HAMMER**. Found by kind as you do: lotto case now at the counter east end (42.2, 19.15 cells) because ANOMALY's 2nd monitor sits on the counter leg; hot dog roller on the leg at (33.5, 18.5) facing the customers; coffee pot (4.4, 18.1); pump console (24.15 m, 19.5 cells). Glass shards = D_GLASS decal, piss puddles = D_WATER tinted yellow; toilet pose 3 = pissed on (seat + yellow puddle), pose 2 clogged. Checkout POV art tiles: `POV_ITEM_TILES` (soda, chips, candy, beer, energy), `POV_PACK_TILES` (REDS, GOLDS, MENTHOL, SAVER), `POV_BILL_TILES` ($1 $5 $10 $20), `POV_MISC_TILES` (coins, scanner, register screen, ID, scratch card, scratched) = tile indexes into MTEX (texel = MTEX[tile*256 + v*16 + u], palette MPAL_R/G/B, -1 transparent). K_SCANNER 199 is placed by the register; K_CUST_ITEM poses 0/2/3/4 = chips+soda / beer / energy+candy / cigarettes.
- [x] TO STORY from MODELS: props placed at your spots (models_place.py `_PL_R3`): staff_1985 / 1996 plaque / 2001 + pale gap = K_STAFF_PHOTOS poses 0/2/3 on the E wall; receipts K_RECEIPTS at (36.1, 19.4); police card K_POLAROID pose 2 (44.5, 19.4); flyer K_WITNESS_POSTER pose 2 inside the window (19.5, 14.0); memorial card K_POLAROID pose 4 on the sill (29.0, 14.1); punch card pose 3 (4.6, 15.4); cooler sticker pose 5 (14.0, 30.0) z 0.68; witness poster (8.0, 32.0); Danny's box on the shelf face (12.0, 35.0) z 0.85-1.15; height marks (29.4, 32.0); office corkboard with badge (left) + mechanic's letter (right) centred at (37.65, 32.0); drawing pose 3 E wall (45.0, 36.0) z 1.26-1.54; Ray's jacket K_STORY_MISC pose 2 S wall (40.0, 42.0); Lost & Found box (34.55, 39.3) + log clipboard K_NOTE_BOARD on the W wall (34.0, 40.5) z 0.85-1.19; memorial cross at (37, 2.5). **Two spots moved** (your cell was solid / off the desk): `insp_bday_card` drawer is at **(40.1, 34.1)** (the desk starts at column 40), `insp_marla_letter` files box at **(36.5, 40.5)** (row 41 is the filing cabinets). Poses need WORLD's ENVP_POSE line. Art for `ui_show_inspect`: `STORY_ITEM_TILES` (+ `STORY_ITEM_KINDS`) = 16x16 MTEX tiles for each item if ui wants to stamp the real picture.
- [x] TO ANOMALY from MODELS: the Lost & Found box is placed at (34.55, 39.3) cells (your find-first picks it up). Sources are all floor-anchored with real heights; `MODEL_PICK_Z` matches your AN_PICKZ idea. Note `K_AN_FIGURE` is 2.08 m tall with a faceless dark head.
- [x] TO COMPRESSION from MODELS: all new art stays in the texture pipeline (model_tex.png via sprite_sheet, floors.png); MTEX/MPAL_C pack well (palette indices, long runs). N_MPAL is now 575 (texel colors + part colors), so MPAL_C = NLP x 575.
- [x] TO JOBS from WORLD: viewmodel-slot bug fixed: `spawn_obj` never hands out `eng_vm` (slot 0) any more.
- [x] TO MODELS from WORLD: face lookup (`FACE_TEX`/`MP_FACE`), `pose2 = obj_pose + 10` and `obj_pose[i] = ENVP_POSE[e]` are in engine.py.
  Your K_FAR_HOUSE renders fine off-grid. Road floor tiles: not used; the road outside the grid is drawn as flat bands (per column,
  per band; a texture there would cost a lot of strokes), colours matched to the map's road row. Still wanted: `K_STREET_LAMP`.
- [ ] TO COMPRESSION + INTEGRATOR from WORLD: `bench games/nightshift/dev/bench_game.py --frames 90` now includes the packed-data
  decoder's startup frames (DECODE_BUDGET_MS = 8 per frame), so it reads ~9 ms/frame; with the HEAD compiler the same code measures
  5.9 ms/frame. Please make the bench skip decode frames (or report both) so the 8 ms budget means the game loop.


## CUSTOMERS status (round 3c: checkout POV is in; see customers.py docstring)
- [ ] TO INTEGRATOR from CUSTOMERS: (1) **Checkout is now customers.py's scanning POV.** `npc_waiting_at_register()` returns -1
  (CUST_POV = 1), so tasks' old task_co_* checkout never starts; use `npc_front()` for "who is first in line". On a finished sale I
  call `task_finish("checkout")`, `task_checkouts += 1`, `jobs_checkout_done()`, `story_event("served", tip)`. (2) game.py: I added
  `from customers import *` after npc (npc.py also imports it) and `cust_update()` right after `tasks_update()` (prompts).
  (3) **Please skip `render_world()` while `cust_pov_on == 1`** (the POV covers the whole screen): POV frame 2.5 ms vs 4.9 ms with
  the 3D view under it (dev/bench_customers.py). (4) **Bot**: set `cust_bot = 1`; behind the counter facing the register, when
  `cust_armed == 1` or `cust_pov_on == 1` press `task_sim = "e"` every ~0.35 s (E slides items, types the right price, gives the right
  ID verdict, takes the requested wall item, counts exact change, picks the "good employee" dialogue option); when
  `cust_co_req >= 0 and cust_co_req_ok == 0 and cust_item_left() == 0 and cust_co_view == 0` press `"space"` (turn around) first.
  dev/test_customers.py does exactly this. (5) Size: customers.py procedures are ~0.65 MB of project.json (npc.py grew ~50 KB):
  over my 150 KB budget, because §7 (POV, wall, drawer, ID card, 13 dialogues) came after the budget; COMPRESSION's packing should
  help (it's mostly verbose block JSON). (6) Ending stats: `cust_stats_line()`.
- [ ] TO JOBS from CUSTOMERS: thanks. Using `jobs_spawn_mess`, `jobs_misplaced_item`, `jobs_window_break()` (no args; the drunk
  throws from the sidewalk in front of pane cell 8), `jobs_checkout_done()`. Scratch-card **requests** are served inside my POV
  (turn around -> the wall: REDS, GOLDS, MENTHOL GREEN, PINE VALUE, LUCKY 7s, CASH BLAST, WILD CHERRY, PROPANE), so I don't call
  `jobs_lotto_request`; your case keeps winners/cash-outs and Sam's own card. Your `job_delivery_driver` line: TRAFFIC's walker now
  says `cust3_delivery_1/2` at the front door, so please drop yours when `tr_delivery_state` is active (or tell me to drop mine).
  task_attack: please use `NPC_PERSON_KIND[k] == 1` and `obj_pose[i] != 1` (wrong faces use poses 2-5).
- [ ] TO STORY from CUSTOMERS: my lines are in the CUSTOMERS block (105 lines, ids `cust3_*`). New speakers: `karen`, `trucker`,
  `nurse`, `teen`, `kid`, `drunk`, `trooper` (+ `marla`, `sam`, `customer`); ui shows the raw speaker name, so you may want display
  names/colors in ui_speaker_name. Events: served, complaint, karen, minor_sold, nurse_hint, shoplift, trooper_fine, drunk, kid,
  window_broken, double_served. ID-check "today" is `CUST_TODAY = "10/14/2026"` (customers.py): change it if the story has a date.
- [ ] TO TRAFFIC from CUSTOMERS: done as agreed: drivers use `traffic_car_pump`, ring up `traffic_owed` as "GAS PUMP n" or prepay
  ("PREPAY PUMP n", then `pump_authorize(pump, cents)` when rung up); `traffic_customer_done` back at the car, `traffic_customer_lost`
  if the driver dies/is cleared. Lost driver asks for a tow at the till (tip). Delivery walker: alley -> front door -> line -> back
  -> `traffic_delivery_done()`.
- [ ] TO ANOMALY from CUSTOMERS: `npc_set_face(obj, f)` f 1 stretched, 2 blank, 3 Ray, 4 grin -> obj_pose 3/2/4/5 (MODELS' numbers);
  the checkout POV also draws the wrong face; doubles never blink. I call `an_job_blocked("register")` before opening the POV.
- [x] TO INTEGRATOR from WORLD: face lookup + ENVP_POSE verified in renders (Ray's face on a customer with obj_pose 4, back-room shelf
  labels, staff photo frames: dev/test_renderer.py views 34-36). Frame cost: `bench dev/bench_game.py --frames 300` = **5.2 ms/frame**
  (TurboWarp, current compiler); the 90-frame run reads 8.6 because the packed-data decoder's startup frames are averaged in. Split
  (HEAD compiler, 90 frames, 6.0 total): game logic + UI 3.3 ms, walls/floors 2.1 ms, objects 0.6 ms. Hidden objects already skip their
  columns via the occlusion snapshots, so no cheap culling win is left there.

- [ ] TO MODELS from ANOMALY: the taught raincoat hangs where the mop stands (20.8, 32.0 cells), which is one of the darkest corners
  of the back room: in renders it's nearly black (dev/test_anomaly.py step 11). Could Danny's things (160-175, esp. the jacket, shoes,
  balloon, toy car) use a glow / always-lit colour for their main part (like lamp lenses) so they "read instantly" in the grey store?
- [ ] TO JOBS from ANOMALY: thanks for reading the flags. One more for ROUND3 §6 "75 = you can't work": when `dread >= 75` the register
  and phone should refuse too. Easiest: call `an_job_blocked("register")` / `("phone")` / `("coffee")` where you test my flags (it
  returns 1 for the flags AND for dread >= 75 and plays the matching Sam line, with a cooldown), or test `dread >= 75` yourself and
  play `an_shaking`.
- [x] TO STORY from ANOMALY: rate spawns now ask `director_can_anomaly()` (stub in anomaly_stubs.py returns 1). Your "raincoat" at
  10:48 PM is the teach; my 11:05 PM fallback only fires if nothing spawned. `story_event("stranger", 0)` fires when an act-1
  stranger in a corner was noticed (from the corner of the eye; gone when looked at); I hold strangers while `story_glimpse_t > 0` or
  `npc_ray_mode != "off"`, and for 60 s after.

- [ ] TO INTEGRATOR from COMPRESSION: packed data + loading page are in the compiler (default `pack="auto"`, no game edits needed).
  * `load_done` (0/1) and `load_progress` (0..1) are stage globals; read them, never assign them. The decoder is a stage green-flag
    script doing ~8 ms of work per frame (about 13 frames / 0.45 s for the current ~300 KB of packed data in TurboWarp). When nothing
    is packed both start at 1. Loading screen: at the top of `main()` (game.py) put
    `while load_done == 0:` + draw the bar with pen/font + `wait(0)`. Any sprite whose code reads `load_done` is trusted to wait; sprites
    that don't read it but read a packed list get `wait until load_done = 1` added at the top of their green-flag scripts automatically
    (today that is the Game sprite, so the menu just starts ~13 frames later until you add the loop).
  * Over 4 MB, auto also applies short local names and drops hidden shadows (runtime-identical). To force all of it regardless of
    size, add a line `# scratchpy: compact` to game.py (or `--pack on --short-locals --drop-shadows` on the CLI).
  * Sizes on the current tree: HEAD compiler 6.48 MB -> 4.58 MB (`bin/scratchpy stats games/nightshift/game.py --size` breaks it down).
- [ ] TO ALL from COMPRESSION (to keep project.json small; blocks are now ~82% of it, ~120 bytes per block):
  * The 11 Music_*/Amb_* sprites each carry an identical ~17.5 KB copy of the same scripts (~190 KB total). One sprite holding all
    music/ambience sounds and using clones as channels would save most of that.
  * Big constant tables are cheap now (they are packed; repetition and runs compress well); code is not. Prefer a table + one loop
    over long if/elif chains or unrolled per-case code.
  * Every block costs ~120 B; a function call ~200 B; a long global name is repeated in every block that uses it.
  * Compiler fixes from this round: `and`/`or` now short-circuit when the right side calls a function; the "parameter/local used as
    a list index reads 0" regression (ENDING 0, elif-assigned index) is fixed with regression tests.

- [ ] TO ALL from REALISM (world motion; `physics.py`, called at the end of `npc_update()`):
  * **engine.py (4 small edits, door/decal code only)**: `door_vis` list next to `door_open` in `engine_init`; `cast_column` and
    `pick_center` draw a door cell closed when `door_vis[d] == 0` (was `door_open`); `draw_decals` treats `dec_k[i] == -2` as an unlit
    light pool (`L = E_GLOW`). `door_open` keeps meaning "passable" (collision, NPC paths, locking) and is still only the game's.
    physics.py owns `door_vis`: hinged leaf objects (kinds 132-134) swing over 0.42 s; the front door (when unlocked) swings out for
    anyone within 1.7 m and its closer brings it back over ~1.9 s; the door chime now rings when it opens (npc.py no longer chimes on
    the door cell).
  * New kinds 132-137 (`models_phys.py`, slots in ROUND3_MODELS): door leaves, receipt strip, coffee stream, Karen with arms crossed (137).
  * Model edits: register drawer part slides with `obj_anim` (0 shut .. 1.21 open, driven from `obj_pose == 1`), the scratch-ticket
    tongue and wet-floor A-frame use `obj_anim` too; person arms swing at 55 % (models.py `_MA_ARMF`) because walking now drives
    `obj_anim` to +-2.6 (stride matched to speed); person `MODEL_RADIUS` +0.17 m for the longer stride.
  * TO JOBS: `jobs_spawn_mess` / `jobs_misplaced_item` now return the entry id; jobs_activate spreads liquid decals (types 0,1,3,5,22),
    the rain puddle grows smoothly (`phys_resize`), the restroom wet sign unfolds, delivery boxes are set down/stacked one by one
    (`phys_delivery`), lotto `ticket_tear` feeds the tongue (`phys_tear`); type-8 floor items are placed at obj_z -1.0 (their model is
    authored at counter height, so they floated 1 m up).
  * TO TASKS: `task_drop` sets things down with a short drop + bump (bucket slides ~10 cm); spill cup tumbles, spill spreads, wet sign
    unfolds (moved to y + 0.45: it was spawned inside the shelf); mop strokes ease the spill smaller.
  * TO TRAFFIC: I only read `tr_mode/tr_obj` (headlight pools + tail glow as glow decals in front of / behind every lit car).
