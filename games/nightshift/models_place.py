"""Where the environment decor stands (3D models agent). See MODELS.md section 5.

ENV_PLACEMENTS = (kind, x, y, z, yaw) in meters from world.py cells / SPOT_*,
flattened into ENVP_K/X/Y/Z/YAW (N_ENVP). Spawn once in engine_init:
    for e in range(N_ENVP):
        i = spawn_obj(ENVP_K[e], ENVP_X[e], ENVP_Y[e], ENVP_YAW[e])
        obj_z[i] = ENVP_Z[e]
"""

from world import *
from models_env import *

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
    + [(K_OFFICE_CHAIR, 40 * CELL, 34.8 * CELL, 0, 270), (K_FILE_CAB, 34 * CELL + 0.25, 40 * CELL, 0, 0),
       (K_NOTE_BOARD, 26.2 * CELL, 32 * CELL + 0.02, 1.3, 90)]
    # restroom: sink on the north wall, toilet against the south wall
    + [(K_SINK, 25.5 * CELL, 36 * CELL + 0.25, 0, 90), (K_TOILET, 27 * CELL, 42 * CELL - 0.38, 0, 270)]
)

# --- content pass 2 ---------------------------------------------------------------------
# Most of these models are FLOOR-ANCHORED (authored at absolute height, placed at z = 0;
# models_env.py): tasks.py picks objects at obj_z, so decor never steals the crosshair from
# the note / radio / phone spots it sits on. Wall faces: back room / office north wall
# y = 32 * CELL, back room south wall y = 42 * CELL, office west wall x = 34 * CELL,
# restroom east wall x = 29 * CELL, store front wall y = 14 * CELL, store south wall y = 31 * CELL.
_PL_RADIO_X = (SPOT_REGISTER_X + SPOT_PHONE_X) / 2      # = story.py RADIO_X (the "[E] Radio" spot)
ENV_PLACEMENTS = _PL_BASE + (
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
       (K_CONDIMENTS, 4.4 * CELL, 18.75 * CELL, 0, 0),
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
       (K_BOX_STACK, 22.9 * CELL, 35 * CELL - 0.3, 0, 270),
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
N_ENVP = len(ENV_PLACEMENTS)
ENVP_K = [e[0] for e in ENV_PLACEMENTS]
ENVP_X = [e[1] for e in ENV_PLACEMENTS]
ENVP_Y = [e[2] for e in ENV_PLACEMENTS]
ENVP_Z = [e[3] for e in ENV_PLACEMENTS]
ENVP_YAW = [e[4] for e in ENV_PLACEMENTS]
