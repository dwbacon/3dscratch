# LAST STOP — story ↔ asset audit

Owner: content + assets lead. Every object, place or visual that the story (DESIGN.md §1,
`story.py`, `script_lines.py` LINES / NOTES / ENDINGS) mentions or implies, and what draws it.

Status: **ok** = in the game (model / tile / map cell, placed or spawned); **new** = added in the
content pass (round 2); **wire** = the model exists but gameplay must spawn / pose it (requests
at the end); **map** = map cells by the renderer + level agent; **audio** = sound only, no visual
needed.

Model kinds: `models_env.py` (21–59 and 69–98), `models_props.py` (4–20), `models_npc.py` (0–3).
Tiles: `TX_*` in `model_tex.png` (`make_model_tex.py`), `T_*` in `walls.png` (`art.py`).
Placements: `models_place.py` `ENV_PLACEMENTS`.

## Floor-anchored decor (important for gameplay agents)

tasks.py picks the nearest object at `obj_z + TASK_KIND_H[kind - 4]`, and that list only covers
kinds 4–20, so any decor near an interaction spot could steal the crosshair. All content-pass
decor that sits on a counter / desk / wall is therefore **authored at its absolute height and
placed with obj_z = 0** ("floor-anchored"): its pick point is on the floor below it, so the
sticky note model never wins over the "[E] Read sticky note" spot. Spawn `K_COINS` and
`K_KEYS` with `obj_z = 0` too. (Wiring request 1 makes this robust.)

## Act 1 — the shift (9:00 PM → 1:00 AM)

| beat / line | asset | what draws it | status |
|---|---|---|---|
| sam_intro, rain all night | rain, wet lot, night sky | engine rain lines, `F_WET`, treeline | ok |
| "Third night on the job" — Sam's car | old maroon sedan in the east side lot | `K_PARKED_CAR` (74) | new |
| the store from the road | LAST STOP 24/7 pole sign + price panel (as on the title image) | `K_POLE_SIGN` (89), `TX_POLE_SIGN`, `TX_POLE_PRICE` | new |
| "Route nine" (radio, cop, customers) | ROUTE 9 shield at the road edge | `K_ROUTE_SIGN` (96), `TX_ROUTE9` | new |
| the lot at night | lot light poles (sodium heads) | `K_LIGHT_POLE` (73) ×3 | new |
| pumps 1–4, "pump four" | four pumps + number plates 1–4 | `K_PUMP` (tasks), `K_PUMP_N1..4` (92–95) | ok / new |
| pump island | squeegee + towel stations, outdoor bins, canopy pillars with price boards | `K_SQUEEGEE` (72) ×2, `K_TRASH_OUT`, `K_PILLAR` | new / ok |
| storefront | logo header, windows with decals, NO LOITERING, propane cage, ICE chest, air pump, bench | `T_LOGO_*`, `T_GLASS_DECAL`, `T_NO_LOITER`, map `P`, `K_ICE_CHEST`, `K_AIR_PUMP`, `K_BENCH` | ok |
| sidewalk | coin-op newspaper box (the *Pine County Record* that ran the clipping) | `K_NEWS_BOX` (83), `TX_NEWS_BOX` | new |
| clock in — punch clock (office) | time clock + card rack | `K_PUNCH_CLOCK`, `T_TIME_CLOCK` | ok |
| tut_phone, marla_* calls | store phone by the register | `K_PHONE` | ok |
| note_marla "STICKY NOTE (register)" | yellow sticky note + pad + pen on the counter at the note spot | `K_STICKY_NOTE` (52), `TX_STICKY` | new |
| note_marla "Keys stay on the hook in the office!" | key board with the store keys, by the punch clock | `K_KEY_HOOK` (85), `TX_KEY_BOARD`; pose 1 = keys gone | new / wire |
| coffee — "Coffee machine's by the front window" | brewer + cups; sugar, creamers, stirrers, lids, napkins | `K_COFFEE_MACHINE`, `K_CUP` (pose 1 stack), `K_CONDIMENTS` (91) | ok / new |
| checkout | register, drawer, gum, lottery, tip jar | `K_REGISTER`, `K_GUM_RACK`, `K_LOTTERY`, `K_TIP_JAR` | ok |
| impulse buys at the counter | meat-stick stand on the counter, floor candy rack at the counter front | `K_JERKY_STAND` (97), `K_CANDY_RACK` (76) | new |
| counter radio (story `RADIO_X`, radio_* lines) | small AM/FM radio between register and phone | `K_RADIO` (49), `TX_RADIO` | new |
| cust_greet_5 "You guys sell umbrellas?" | cheap umbrellas in a bin by the door | `K_UMBRELLA_BIN` (87) | new |
| entrance | walk-off mat inside the doors | `K_FLOOR_MAT` (75) | new |
| restock aisle two — boxes in the back room | stock boxes on the pallet, empty shelf slot | `K_BOX` (tasks), map `X`, `T_SHELF_*` | ok |
| spill — "Soda all over aisle one" | soda puddle decal, wet-floor sign, **the fountain cup on its side** | `D_SODA` decal, `K_WET_SIGN` (tasks), `K_SODA_CUP` (58) | ok / **wire** |
| mop — mop, bucket, sink | mop, yellow bucket, floor mop sink | `K_MOP`, `K_BUCKET`, `K_MOP_SINK`, `T_MOP_SINK` | ok |
| sam_glimpse_pump — figure at pump 4 in the rain | Ray (coat, beanie, beard) | `K_RAY` at `RAY_GLIMPSE_X/Y[0]` | ok |
| sam_glimpse_cctv — "somebody behind the building" | CCTV monitor (4 quadrants), DVR rack, **wall cameras** at the 4 viewpoints | `K_MONITOR`, `T_CCTV_RACK`, `K_WALL_CAM` (50) ×4 (pole-mounted at the pumps / alley) | ok / new |
| alley camera mount | creosote utility pole with transformer | `K_UTILITY_POLE` (90) | new |
| sam_restroom_1..3 — restroom locked from inside | restroom door (dynamic), stall, OUT OF ORDER sign (act 3) | map `d`, `T_STALL`, `T_OUT_OF_ORDER`; sound `door_rattle` | ok (audio carries "locked") |
| restroom interior | sink, toilet, mirror, towel dispenser, waste bin | `K_SINK`, `K_TOILET`, `T_MIRROR_SINK`, `K_TOWEL_DISP` (79), `K_SMALL_BIN` (80) | ok / new |
| sam_knock — "Was that the back door?" | steel exit door, ALARM plate | map `E`, `T_EXIT_IN`; sound `knock` | ok / audio |
| Ray comes in, "Just the coffee. I got coins." | **coins counted out on the counter** | `K_COINS` (56) | **wire** |
| "You're not Danny" / sam_after_ray_2 | — | dialogue | audio |
| note_schedule "OLD SCHEDULE (yellowed)… Friday circled" | yellowed October schedule sheet, Friday circled in red | `K_OLD_SCHEDULE` (98), `TX_OLD_SCHED` (replaces the generic clipboard at the spot); corkboard `T_SCHEDULE` | new |
| note_clipping "NEWSPAPER CLIPPING" (back room) | yellowed clipping with headline + photo, taped and pinned on the corkboard | `K_CLIPPING` (54), `TX_CLIPPING` | new |
| note_quit "NOTE (taped inside the desk drawer)" | lined note with tape on the desk + the desk drawer pulled open below it | `K_QUIT_NOTE` (53), `TX_NOTE_LINED` | new |
| marla_mid_4 "He worked here twenty years" | office wall: faded staff photo (three people in red in front of the station), 20 YRS plaque | `K_FRAMES` (84), `TX_STAFF_PHOTO`, `TX_CERT` | new |
| the missing frame | unfaded rectangle + nail where a photo hung (office west wall) | `T_PHOTO_OUTLINE` | ok |
| marla_late "It's ten years tonight" | wall calendar (OCT, a day circled), desk planner | `T_CALENDAR`, `TX_CALENDAR_SM` in `K_DESK_CLUTTER` | ok / new |
| Gil at the coffee machine | Gil (customer build), machine | customer kinds, `K_COFFEE_MACHINE` | ok |
| cop_coffee_1..3 (trooper in act 1) | **trooper car** (dark body, star doors, light bar) | `K_COP_CAR` (88) | new / **wire** |
| cust_* customers drive in | sedans in 12 paints | `K_CAR` | ok |
| office | desk, chair, filing cabinets, safe, CCTV rack, evacuation map, desk lamp, mug, papers, binder, pen cup, ashtray, bin | map `K`/`O`, `K_OFFICE_CHAIR`, `K_FILE_CAB`, `T_*`, `K_DESK_LAMP` (78), `K_DESK_CLUTTER` (77), `K_SMALL_BIN` | ok / new |
| back room | stock shelving, pallets, lockers, water heater, chemical cage, ladder, crates, **pallet of shrink-wrapped cases, hand truck, box stack, extinguisher** | map `B`/`X`/`L`/`Q`/`V`, `K_LADDER`, `K_CRATES`, `K_PALLET_BOXES` (69), `K_HAND_TRUCK` (70), `K_BOX_STACK` (71), `K_FIRE_EXT` (86) | ok / new |
| sales floor | aisles, end caps, coolers, chip rack, magazines, ATM, posters, community board, extinguisher | map `S`/`C`/`Z`, `K_ENDCAP_*`, `K_CHIP_RACK`, `K_ATM`, `T_POSTER_*`, `K_FIRE_EXT` | ok / new |
| sam_flicker — lights flicker | troffers | renderer light states | ok |

## Act 2 — closing (1:00 AM)

| beat / line | asset | what draws it | status |
|---|---|---|---|
| tut_lock — lock the front door, flip the sign | glass doors, OPEN/CLOSED sign (pose 1 = CLOSED) | map `D`, `K_SIGN` | ok |
| count the drawer — "Drawer's short again" | register drawer open (pose 1, bills) | `K_REGISTER` pose 1 | ok |
| take the trash out back | trash cans (pose 1 full), trash bag (held + world), viewmodel bag | `K_TRASHCAN`, `K_BAG`, `K_VM_BAG` | ok |
| sam_trash_out — "It's so dark back here" | alley: sooty brick, caged wall lights, pipes, AC unit, sodium lamp | `T_ALLEY_*`, `T_AC_UNIT`, world light group 5 | ok |
| sam_dumpster_1 — "The lid's open. Bags are torn up." | dumpster pose 1 (lid propped, bag spilling) + **torn bags strewn next to it** | `K_DUMPSTER` pose 1 (story / tasks), `K_TORN_BAGS` (59) | ok / new |
| sam_dumpster_2 — "Someone's been eating out of here" | crushed Last Stop coffee cup, takeout box, wrappers among the bags | inside `K_TORN_BAGS` | new |
| sam_dumpster_3 / note_meds — the pill bottle, pharmacy label | amber pill bottle (rain-stained label) + crumpled pharmacy bag (RX) on the ground by the dumpster | `K_PILL_BOTTLE` (55), `TX_PILL`, `TX_RX_BAG` | new (readable only as a note if story adds a spot: wiring request 6) |
| the storm shed behind the station | shed (planks, padlocked door), chain-link fence, woods | map `H`/`h`/`F`/`T`, `T_SHED_*`, `T_FENCE`, `T_WOODS*` | map |
| someone lives in the shed | lit camp lantern on a milk crate by the shed door, stacked empty Last Stop cups, thermos, cans, old newspapers | `K_SHED_CLUTTER` (82), `TX_CANS` | new |
| Ray's bed (only if the shed becomes enterable) | foam pad, plaid sleeping bag, rolled coat | `K_BEDROLL` (81), `TX_BEDROLL` | new, **not placed** (the shed is solid cells) |

## Act 3 — after hours (1:00 → 6:00 AM)

| beat / line | asset | what draws it | status |
|---|---|---|---|
| power fails (Ray pulled the breaker) | breaker panel (pose 1 open, tripped main lit red), disconnect on the wall | `K_BREAKER`, `TX_FUSE_OPEN`, `T_BREAKER_WALL` | ok |
| emergency lights only | **emergency light boxes over the exits** (front door, back-room door, office door, back exit) + red light group 7 | `K_EMERG_LIGHT` (51) ×4, `TX_EMERG` | new |
| flashlight ("under the counter") | flashlight viewmodel | `K_VM_FLASHLIGHT` | ok |
| CCTV — 4 cameras | monitor + wall cameras | `K_MONITOR`, `K_WALL_CAM` | ok / new |
| sam_door_locked_1 "The keys. They're gone from the hook." | empty key hook | `K_KEY_HOOK` pose 1 | **wire** |
| Danny's photo "wedged behind the shelf" | framed photo (sepia, young man, cap) + photo viewmodel | `K_PHOTO`, `TX_PHOTO`, `K_VM_PHOTO` | ok |
| Ray stalks / hunts | Ray model, doors he forces | `K_RAY`, map doors | ok |
| act-3 wall swaps | handprints on the glass, DANNY gouged in the back door, stripped shelf, clippings wall, smeared mirror | `ACT3_TILE` (`T_GLASS_HANDS`, `T_EXIT_DANNY`, …) | ok |
| ray_stalk_3 "I brought you coffee, son" | — (Ray holding a cup would need an NPC prop slot) | — | not needed |

## Endings

| ending | asset | status |
|---|---|---|
| 1 Dawn — police find Ray asleep in the shed | ending screen (`ending_bg.png`), cop + trooper car if shown in 3D | ok / `K_COP_CAR` available |
| 2 Danny — "put the keys on the counter" | **keys on the counter** | `K_KEYS` (57) **wire** |
| 3 Caught / 4 Arrested | ending screens; cop | ok |

## Texture tiles added (model_tex.png, ids 151–180, appended)

`TX_RADIO, TX_STICKY, TX_NOTE_LINED, TX_CLIPPING, TX_PILL, TX_RX_BAG, TX_SODA_CUP, TX_MAT, TX_CANDY,
TX_JERKY, TX_TOWEL, TX_BEDROLL, TX_NEWS_BOX, TX_STAFF_PHOTO, TX_CERT, TX_KEY_BOARD, TX_FIRE_EXT, TX_EMERG,
TX_COP_DOOR, TX_POLE_SIGN, TX_POLE_PRICE, TX_PUMP_N1..N4, TX_ROUTE9, TX_SHRINK, TX_CANS, TX_CALENDAR_SM,
TX_OLD_SCHED`. Subtle cues only: the clipping is a clipping (no "HAVE YOU SEEN" flyer), the schedule
shows initials, the staff photo is three small figures, the plaque says 20 YRS.

## Wiring requests (for the integrator; files I don't own)

1. **tasks.py `task_find_target`**: only score kinds 4–20 (`if k >= 4 and k <= 20 and ...`). Kinds
   ≥ 21 (customers, decor) index past `TASK_KIND_H` and can steal the crosshair with an empty prompt.
2. **npc.py, Ray pays**: when Ray pays in coins (`npc_say("ray_coins", ...)`, sfx "coins") spawn
   `K_COINS` (56) at `(SPOT_REGISTER_X - 0.25, SPOT_REGISTER_Y + 0.1)`, `obj_z = 0` (floor-anchored),
   yaw 270; free it when the checkout completes (or leave it until the drawer count).
3. **story.py ending 2**: on `npc_ray_calmed` spawn `K_KEYS` (57) on the counter at
   `(SPOT_REGISTER_X + 0.5, SPOT_REGISTER_Y)`, `obj_z = 0`.
4. **story.py act 3 / sam_door_locked_***: find the placed `K_KEY_HOOK` (85) object and set
   `obj_pose = 1` when Ray takes the keys (keys vanish from the hook); 0 on retry.
5. **tasks.py `task_spawn_spill(x, y)`**: also spawn `K_SODA_CUP` (58) at `(x - 0.35, y + 0.2)`,
   yaw 30, obj_z 0; free it with the decal when mopped (or keep it; picking it up is optional).
6. **story.py (optional)**: a note spot for the pill bottle in the alley at
   `(9.4 * CELL, 44.6 * CELL, z 0.1)` showing `note_meds` (today it is only spoken).
7. **npc.py (optional)**: the act-1 trooper (`npc_schedule(3, ...)`) arrives in `K_COP_CAR` (88)
   instead of `K_CAR`; same footprint and nose direction as `K_CAR`.
8. **renderer (optional)**: `K_EMERG_LIGHT` lenses could swap to a glow color when
   `light_level == 2`; today they are unlit pale yellow (the red group-7 lights do the work).
