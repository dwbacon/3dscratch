"""Where the environment decor stands (3D models agent). See MODELS.md section 5.

ENV_PLACEMENTS = (kind, x, y, z, yaw) in meters from world.py cells / SPOT_*,
flattened into ENVP_K/X/Y/Z/YAW (N_ENVP). Spawn once in engine_init:
    for e in range(N_ENVP):
        i = spawn_obj(ENVP_K[e], ENVP_X[e], ENVP_Y[e], ENVP_YAW[e])
        obj_z[i] = ENVP_Z[e]
"""

from world import *
from models_env import *
from models_round3 import *
from kinds3 import *

# --- placements (kind, x, y, z, yaw) ----------------------------------------------------
# Store ceiling 3.3, back room/office 2.9, restroom 2.7, canopy 4.8. Yaw = direction the
# model's front faces. Shelf rows: aisles at cell rows 18-19, 22-23, 26-27 (x 8..27).
_PL_BASE = (
    [(K_CEIL_LIGHT, cx * CELL, cy * CELL, 3.22, 0) for cy in (16.5, 21, 25, 29) for cx in (10, 18, 26, 34, 41)]
    + [(K_CEIL_LIGHT, 10 * CELL, 36 * CELL, 2.82, 90), (K_CEIL_LIGHT, 22 * CELL, 33.5 * CELL, 2.82, 0),
       (K_CEIL_LIGHT, 30 * CELL, 39 * CELL, 2.82, 90), (K_CEIL_LIGHT, 39 * CELL, 37 * CELL, 2.82, 0),
       (K_CEIL_LIGHT, 25.5 * CELL, 38.5 * CELL, 2.62, 0)]
    + [(K_CEIL_LIGHT, cx * CELL, cy * CELL, 4.72, 0) for cy in (5, 8.5) for cx in (12.5, 24, 34.5)]
    # end caps: east ends face +x (yaw 0), west ends face -x (yaw 180)
    + [(K_ENDCAP_CANS, 28 * CELL + 0.22, 19 * CELL, 0, 0), (K_ENDCAP_OIL, 28 * CELL + 0.22, 23 * CELL, 0, 0),
       (K_ENDCAP_CANS, 28 * CELL + 0.22, 27 * CELL, 0, 0),
       (K_ENDCAP_OIL, 8 * CELL - 0.22, 19 * CELL, 0, 180), (K_ENDCAP_CANS, 8 * CELL - 0.22, 23 * CELL, 0, 180),
       (K_ENDCAP_OIL, 8 * CELL - 0.22, 27 * CELL, 0, 180)]
    # checkout counter (row 19), items face the customers (south, yaw 90)
    + [(K_LOTTERY, 35.6 * CELL, 19.5 * CELL, 1.0, 90), (K_GUM_RACK, 34.3 * CELL, 19.6 * CELL, 1.0, 90),
       (K_TIP_JAR, 39.7 * CELL, 19.4 * CELL, 1.0, 90)]
    # sales floor
    + [(K_CHIP_RACK, 31.2 * CELL, 23 * CELL, 0, 180), (K_NEWS_RACK, 18.5 * CELL, 14 * CELL + 0.2, 0, 90),
       (K_ATM, 45 * CELL - 0.32, 24 * CELL, 0, 180), (K_TRASH_OUT, 17 * CELL, 7 * CELL, 0, 0),
       (K_TRASH_OUT, 31 * CELL, 7 * CELL, 0, 0)]
    # outside: ice chest + bench against the front wall, air pump at the east corner, canopy pillars
    + [(K_ICE_CHEST, 31.5 * CELL, 13 * CELL - 0.42, 0, 270), (K_BENCH, 14 * CELL, 13 * CELL - 0.3, 0, 270),
       (K_AIR_PUMP, 44.5 * CELL, 12.5 * CELL, 0, 270)]
    + [(K_PILLAR, px * CELL, 7 * CELL, 0, 0) for px in (10.4, 15.6, 32.4, 37.6)]
    # back room: mop sink at the north wall, ladder, crates; exit signs over the doors
    + [(K_MOP_SINK, SPOT_SINK_X, 32 * CELL + 0.3, 0, 90), (K_LADDER, 27.5 * CELL, 32 * CELL + 0.05, 0, 90),
       (K_CRATES, 30.5 * CELL, 33.2 * CELL, 0, 180), (K_CRATES, 19.5 * CELL, 40.6 * CELL, 0, 270),
       (K_EXIT_SIGN, SPOT_EXIT_X, 42 * CELL - 0.04, 2.25, 270),
       (K_EXIT_SIGN, SPOT_BACK_DOOR_X, 31 * CELL - 0.04, 2.25, 270)]
    # office: chair at the desk, filing cabinet on the west wall, schedule board; clipping in the back room
    + [(K_OFFICE_CHAIR, 40 * CELL, 34.8 * CELL, 0, 270),
       (K_NOTE_BOARD, 26.2 * CELL, 32 * CELL + 0.02, 1.3, 90)]
    # restroom: sink on the north wall, toilet against the south wall
    + [(K_SINK_MIRROR, 25.5 * CELL, 36 * CELL + 0.25, 0, 90), (K_TOILET, 27 * CELL, 42 * CELL - 0.38, 0, 270)]
)

# --- content pass 2 ---------------------------------------------------------------------
# Most of these models are FLOOR-ANCHORED (authored at absolute height, placed at z = 0;
# models_env.py): tasks.py picks objects at obj_z, so decor never steals the crosshair from
# the note / radio / phone spots it sits on. Wall faces: back room / office north wall
# y = 32 * CELL, back room south wall y = 42 * CELL, office west wall x = 34 * CELL,
# restroom east wall x = 29 * CELL, store front wall y = 14 * CELL, store south wall y = 31 * CELL.
_PL_RADIO_X = (SPOT_REGISTER_X + SPOT_PHONE_X) / 2      # = story.py RADIO_X (the "[E] Radio" spot)
_PL_CP2 = _PL_BASE + (
    # story: the counter (Marla's sticky note, the radio), the office (Kev's note + drawer, the old
    # schedule), the back room (the clipping), the alley (torn bags, Ray's pill bottle), the shed
    [(K_STICKY_NOTE, SPOT_REGISTER_X - 0.6, SPOT_REGISTER_Y, 0, 270),
     (K_RADIO, _PL_RADIO_X, SPOT_REGISTER_Y - 0.05, 0, 270),
     (K_QUIT_NOTE, SPOT_CCTV_X - 0.7, SPOT_CCTV_Y, 0, 90),
     (K_OLD_SCHEDULE, SPOT_NOTE_SCHEDULE_X, 32 * CELL, 0, 90),
     (K_CLIPPING, SPOT_NOTE_CLIPPING_X, 32 * CELL, 0, 90),
     (K_TORN_BAGS, 4.6 * CELL, 44.0 * CELL, 0, 30),
     (K_PILL_BOTTLE, 9.4 * CELL, 44.6 * CELL, 0, 200),
     (K_SHED_CLUTTER, 13.9 * CELL, 46.3 * CELL, 0, 0)]
    # security: wall cameras at the four CCTV viewpoints (backed onto the nearest wall / pole),
    # emergency light boxes over the exits (world.py emergency light group)
    + [(K_WALL_CAM, CCTV_X[0], CCTV_Y[0], CCTV_Z[0], CCTV_YAW[0]),
       (K_WALL_CAM, CCTV_X[1] + 0.36, CCTV_Y[1], CCTV_Z[1], CCTV_YAW[1]),
       (K_WALL_CAM, CCTV_X[2] - 0.3, CCTV_Y[2] - 0.3, CCTV_Z[2], CCTV_YAW[2]),
       (K_WALL_CAM, CCTV_X[3], CCTV_Y[3], CCTV_Z[3], CCTV_YAW[3]),
       (K_EMERG_LIGHT, 25.2 * CELL, 14 * CELL, 2.45, 90),
       (K_EMERG_LIGHT, 29.6 * CELL, 31 * CELL, 2.45, 270),
       (K_EMERG_LIGHT, 8.0 * CELL, 42 * CELL, 2.45, 270),
       (K_EMERG_LIGHT, 34 * CELL, 35.8 * CELL, 2.4, 0)]
    # sales floor: entrance mat, umbrellas by the door, impulse buys at the counter, coffee
    # station condiments, extinguisher on the east wall
    + [(K_FLOOR_MAT, 23 * CELL, 14 * CELL + 0.48, 0, 90),
       (K_UMBRELLA_BIN, 20.0 * CELL, 14 * CELL + 0.25, 0, 90),
       (K_JERKY_STAND, 36.6 * CELL, 19.55 * CELL, 0, 90),
       (K_CANDY_RACK, 35.0 * CELL, 20 * CELL + 0.13, 0, 90),
       (K_CONDIMENTS, 4.4 * CELL, 18.95 * CELL, 0, 0),
       (K_FIRE_EXT, 45 * CELL, 26.6 * CELL, 0, 180)]
    # office: desk lamp + clutter, frames over the desk, key hook by the punch clock, bin
    + [(K_DESK_LAMP, 41.4 * CELL, 32.35 * CELL, 0, 90),
       (K_DESK_CLUTTER, 43.9 * CELL, 32.9 * CELL, 0, 90),
       (K_FRAMES, 38.9 * CELL, 32 * CELL, 0, 90),
       (K_KEY_HOOK, 34 * CELL, 35.3 * CELL, 0, 0),
       (K_SMALL_BIN, 44.3 * CELL, 34.5 * CELL, 0, 0)]
    # back room: pallet, hand truck, box stack, extinguisher by the exit
    + [(K_PALLET_BOXES, 6.6 * CELL, 40.7 * CELL, 0, 0),
       (K_HAND_TRUCK, 15 * CELL - 0.14, 39.6 * CELL, 0, 180),
       (K_BOX_STACK, 28 * CELL, 35.5 * CELL, 0, 270),
       (K_FIRE_EXT, 11.8 * CELL, 42 * CELL, 0, 270)]
    # restroom: towel dispenser + bin
    + [(K_TOWEL_DISP, 29 * CELL, 36.6 * CELL, 0, 180), (K_SMALL_BIN, 28.4 * CELL, 36.5 * CELL, 0, 0)]
    # outside: pole sign, lot lights, Sam's car, pump numbers, squeegee stations, news box,
    # route sign, the alley utility pole (carries the alley camera)
    + [(K_POLE_SIGN, 43.3 * CELL, 2.5 * CELL, 0.12, 90),
       (K_LIGHT_POLE, 3.55 * CELL, 2.62 * CELL, 0.12, 45),
       (K_LIGHT_POLE, 46.6 * CELL, 11.6 * CELL, 0, 180),
       (K_LIGHT_POLE, 1.0 * CELL, 11.4 * CELL, 0, 0),
       (K_PARKED_CAR, 45.2 * CELL, 7.2 * CELL, 0, 90),
       (K_SQUEEGEE, 12.75 * CELL, 7 * CELL, 0.15, 90), (K_SQUEEGEE, 34.75 * CELL, 7 * CELL, 0.15, 90),
       (K_NEWS_BOX, 18.0 * CELL, 12.5 * CELL, 0.12, 270),
       (K_ROUTE_SIGN, 46.5 * CELL, 2.5 * CELL, 0.12, 90),
       (K_UTILITY_POLE, 1.75 * CELL, 46.69 * CELL, 0, 0)]
    + [(K_PUMP_N1 + n, PUMP_X[n], PUMP_Y[n], 0.15, 90) for n in range(4)]
)

# --- round 3 (MODELS.md section 8). Floor-anchored unless a z is given. (kind, x, y, z, yaw[, pose])
# Counter row 19 (y 11.4..12.0, top 1.0), clerk side north; coffee counter x 1.8..3.0 (top 0.95);
# cigarette wall face y = 15 * CELL; office x 20.4..27.0, y 19.2..25.2; restroom x 13.8..17.4, y 21.6..25.2.
_PL_R3 = (
    # checkout counter: scanner + pump console by the register, lotto case at the east end (faces the clerk),
    # STORY's receipt spike and the deputy's card by the phone; cigarette display behind the clerk
    [(K_SCANNER, 23.62, 19.5 * CELL, 0, 90),
     (K_PUMP_PANEL, 24.15, 19.5 * CELL - 0.06, 0, 270),
     (K_LOTTO_CASE, 42.2 * CELL, 19.15 * CELL, 0, 270),
     (K_RECEIPTS, 21.65, 19.4 * CELL, 0, 270),
     (K_POLAROID, 44.5 * CELL, 19.4 * CELL, 0, 270, 2),
     (K_CIG_RACK, 40 * CELL, 15 * CELL, 0, 90)]
    # hot dog roller on the counter's west leg (faces the customers); coffee counter: spare pot on a
    # warmer, STORY's coffee punch card (card authored on a 1.0 m top -> obj_z -0.05)
    + [(K_HOTDOG_ROLLER, 33.5 * CELL, 18.5 * CELL, 0, 180), (K_COFFEE_POT, 4.4 * CELL, 18.1 * CELL, 0, 0),
       (K_POLAROID, 4.6 * CELL, 15.4 * CELL, -0.05, 0, 3)]
    # sales floor story items: staff photos on the east wall (1985, 1996 plaque, 2001 + pale gap), the
    # hit-and-run flyer inside the front window, the memorial card on the sill, the race-car sticker low on
    # the cooler glass; community board on the west wall (decor)
    + [(K_STAFF_PHOTOS, 45 * CELL, 15.5 * CELL, 0, 180, 0), (K_STAFF_PHOTOS, 45 * CELL, 17.5 * CELL, 0, 180, 2),
       (K_STAFF_PHOTOS, 45 * CELL, 23.0 * CELL, 0, 180, 3),
       (K_WITNESS_POSTER, 19.5 * CELL, 14 * CELL, 0, 90, 2),
       (K_POLAROID, 29.0 * CELL, 14 * CELL + 0.05, -0.1, 90, 4),
       (K_POLAROID, 14.0 * CELL, 30 * CELL, 0, 270, 5),
       (K_COMMUNITY_BOARD, 3 * CELL, 12.6, 0, 0, 0)]
    # restroom: paper dispenser on the east wall by the toilet, cleaner on the toilet tank
    + [(K_PAPER_DISP, 29 * CELL, 24.55, 0, 180), (K_SPRAY_BOTTLE, 16.3, 25.1, 0, 0)]
    # back room: witness poster (N wall), Danny's box on the shelf (south face; NOT floor-anchored, sits at
    # 0.85 m), height marks by the door, plywood + hammer on the south wall, shelf labels (pose = category)
    + [(K_WITNESS_POSTER, 8.0 * CELL, 32 * CELL, 0, 90, 0),
       (K_DANNY_BOX, 12.0 * CELL, 35 * CELL, 0.85, 90, 0),
       (K_HEIGHT_MARKS, 29.4 * CELL, 32 * CELL, 0, 90),
       (K_PLYWOOD, 10.5, 42 * CELL, 0, 270)]
    + [(K_SHELF_LABEL, x, 35 * CELL, 0, 90, n) for n, x in enumerate((3.6, 6.0, 8.4, 10.8))]
    + [(K_SHELF_LABEL, 5.1, 37 * CELL, 0, 270, 4)]
    # office: corkboard with Ray's badge + the mechanic's letter (N wall), birthday card in the pulled-out
    # drawer, logbook on the desk, crayon drawing (E wall), Marla's files box, the Lost & Found box with
    # its log clipboard on the west wall, Ray's old jacket on a hook (S wall)
    + [(K_COMMUNITY_BOARD, 37.65 * CELL, 32 * CELL, 0, 90, 2),
       (K_DRAWER_ITEMS, 40.1 * CELL, 34 * CELL, 0, 90),
       (K_LOGBOOK, 43.5 * CELL, 20.2, 0, 90),
       (K_WITNESS_POSTER, 45 * CELL, 36.0 * CELL, 0, 180, 3),
       (K_DANNY_BOX, 36.5 * CELL, 40.5 * CELL, 0, 270, 2),
       (K_LOST_FOUND, 34 * CELL + 0.33, 39.3 * CELL, 0, 0),
       (K_NOTE_BOARD, 34 * CELL, 40.5 * CELL, 0.85, 0),
       (K_STORY_MISC, 40.0 * CELL, 42 * CELL, 0, 270, 2)]
    # outside: the old memorial cross on the verge north of pump 4, road signs, reflector posts and a
    # guardrail on the far verge, mailbox and the farmhouse across Route 9 (y < 0: WORLD's road render)
    + [(K_MEMORIAL, 37 * CELL, 2.5 * CELL, 0.12, 270),
       (K_ROAD_SIGN, 2.0, 0.6, 0, 180), (K_ROAD_SIGN, 26.0, -7.6, 0, 0),
       (K_MAILBOX, 20.0, -7.8, 0, 90),
       (K_GUARDRAIL, 31.0, -8.2, 0, 90), (K_GUARDRAIL, 37.0, -8.2, 0, 90),
       (K_FAR_HOUSE, 18.0, -38.0, 0, 90)]
    + [(K_ROAD_REFLECTOR, x, -7.5, 0, 90) for x in (4.0, 12.0, 44.0)]
)
ENV_PLACEMENTS = _PL_CP2 + _PL_R3
N_ENVP = len(ENV_PLACEMENTS)
ENVP_K = [e[0] for e in ENV_PLACEMENTS]
ENVP_X = [e[1] for e in ENV_PLACEMENTS]
ENVP_Y = [e[2] for e in ENV_PLACEMENTS]
ENVP_Z = [e[3] for e in ENV_PLACEMENTS]
ENVP_YAW = [e[4] for e in ENV_PLACEMENTS]
ENVP_POSE = [e[5] if len(e) > 5 else 0 for e in ENV_PLACEMENTS]      # engine_init: obj_pose[i] = ENVP_POSE[e]
