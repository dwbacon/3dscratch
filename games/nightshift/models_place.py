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
ENV_PLACEMENTS = (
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
    + [(K_LOTTERY, 35.6 * CELL, 19.5 * CELL, 1.0, 90), (K_GUM_RACK, 41.2 * CELL, 19.6 * CELL, 1.0, 90),
       (K_TIP_JAR, 37.2 * CELL, 19.4 * CELL, 1.0, 90)]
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
       (K_NOTE_BOARD, SPOT_NOTE_SCHEDULE_X, 32 * CELL + 0.02, 1.25, 90),
       (K_NOTE_BOARD, SPOT_NOTE_CLIPPING_X, 32 * CELL + 0.02, 1.3, 90)]
    # restroom: sink on the north wall, toilet against the south wall
    + [(K_SINK, 25.5 * CELL, 36 * CELL + 0.25, 0, 90), (K_TOILET, 27 * CELL, 42 * CELL - 0.38, 0, 270)]
)
N_ENVP = len(ENV_PLACEMENTS)
ENVP_K = [e[0] for e in ENV_PLACEMENTS]
ENVP_X = [e[1] for e in ENV_PLACEMENTS]
ENVP_Y = [e[2] for e in ENV_PLACEMENTS]
ENVP_Z = [e[3] for e in ENV_PLACEMENTS]
ENVP_YAW = [e[4] for e in ENV_PLACEMENTS]
