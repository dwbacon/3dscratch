"""Environment decor + customer build variants, kinds 21+ (3D models agent).

Part format: MODELS.md. ENV_MODELS[j] is kind 21 + j.
Placements live in models_place.py (it needs world.py's CELL / SPOT_*).
"""

from models_tex import *
from models_npc import _MN_PERSON

# --- customer builds (same slots/anim as K_CUSTOMER) --------------------------------
# indices in _MN_PERSON: 0-1 shoes, 2-3 lower legs, 4-5 upper legs, 6 torso, 7-8 arms,
# 9-10 hands, 11 head, 12 hair, 13 neck
_ME_S_TALL = 1.075
_ME_CUST_TALL = [
    (0.0, 0.0, 0.135, 0.19, 0.64, 1.585, (TX_RAY_COAT, -1), -1, 0, 0, 0, 0) if k == 6 else
    (p[0], p[1], p[2], p[3], p[4] * _ME_S_TALL, p[5] * _ME_S_TALL, p[6], p[7], p[8], p[9], p[10], p[11])
    for k, p in enumerate(_MN_PERSON)
]
_ME_S_HOOD = 0.97
_ME_CUST_HOODIE = [
    (0.0, 0.0, 0.125, 0.19, 0.86, 1.43, (TX_HOODIE, -1), -1, 0, 0, 0, 0) if k == 6 else
    (-0.03, 0.0, 0.115, 0.105, 1.50, 1.73, -1, -1, 0, 1, 0, 0) if k == 12 else
    (p[0], p[1], p[2], p[3], p[4] * _ME_S_HOOD, p[5] * _ME_S_HOOD, p[6], p[7], p[8], p[9], p[10], p[11])
    for k, p in enumerate(_MN_PERSON)
]
_ME_S_CAP = 0.943
_ME_CUST_CAP = [
    (-0.01, 0.0, 0.105, 0.095, 1.59, 1.68, -3, -3, 0, 1, 0, 0) if k == 12 else
    (0.13, 0.0, 0.06, 0.08, 1.585, 1.605, -3, -3, 0, 0, 0, 0) if k == 13 else
    (p[0], p[1], p[2], p[3], p[4] * _ME_S_CAP, p[5] * _ME_S_CAP, p[6], p[7], p[8], p[9], p[10], p[11])
    for k, p in enumerate(_MN_PERSON)
]
_ME_S_HEAVY = 1.017
_ME_CUST_HEAVY = [
    (p[0], p[1] * 1.17, p[2] * 1.25, p[3] * 1.18, p[4] * _ME_S_HEAVY, p[5] * _ME_S_HEAVY, p[6], p[7], p[8], p[9],
     p[10], p[11])
    for p in _MN_PERSON
]

# --- decor ----------------------------------------------------------------------------
_ME_STEEL = (150, 154, 158)
_ME_STEEL_D = (96, 100, 106)
_ME_DARK = (40, 40, 44)
_ME_WHITE = (214, 212, 204)
_ME_PORC = (208, 210, 206)
_ME_WOOD = (128, 90, 54)

# fluorescent troffer, hung from the ceiling (spawn with obj_z = ceiling - 0.08) (2)
_ME_CEIL_LIGHT = [
    (0.0, 0.0, 0.62, 0.32, 0.0, 0.08, (180, 182, 184), (180, 182, 184), 0, 0, 0, 0),   # housing
    (0.0, 0.0, 0.56, 0.26, -0.01, 0.0, (246, 248, 236), (246, 248, 236), 0, 0, 0, 2),  # lit diffuser (bottom)
]
# shelf end cap: product display facing +x, 1.2 m wide (aisle depth). The face is
# split 2 x 3 so one tile covers 0.6 x 0.5 m (products at real size) (9 / 8)
_ME_ENDCAP_CANS = [
    (0.0, cy, 0.22, 0.29, z, z + 0.5, TX_ENDCAP_CANS, (200, 200, 196), 0, 0, 0, 0)
    for z in (0.05, 0.55, 1.05) for cy in (-0.29, 0.29)
] + [
    (0.0, 0.0, 0.22, 0.58, 0.0, 0.05, (30, 28, 28), (30, 28, 28), 0, 0, 0, 0),             # kick plate
    (0.04, 0.0, 0.20, 0.60, 1.55, 1.85, (TX_SALE, (150, 30, 28)), (150, 30, 28), 0, 0, 0, 0),  # header
    (0.36, -0.25, 0.14, 0.24, 0.0, 0.36, TX_BOX, (150, 112, 66), 0, 0, 0, 1),           # floor case stack
]
_ME_ENDCAP_OIL = [
    (0.0, cy, 0.22, 0.29, z, z + 0.5, TX_ENDCAP_OIL, (200, 200, 196), 0, 0, 0, 0)
    for z in (0.05, 0.55, 1.05) for cy in (-0.29, 0.29)
] + [
    (0.0, 0.0, 0.22, 0.58, 0.0, 0.05, (30, 28, 28), (30, 28, 28), 0, 0, 0, 0),
    (0.04, 0.0, 0.20, 0.60, 1.55, 1.85, (40, 70, 130), (40, 70, 130), 0, 0, 0, 0),
]
# counter items (spawn with obj_z = 1.0)
_ME_LOTTERY = [
    (0.0, 0.0, 0.10, 0.22, 0.0, 0.36, TX_LOTTERY, (32, 38, 62), 0, 0, 0, 0),
    (0.02, 0.0, 0.10, 0.24, 0.36, 0.44, (170, 42, 36), (170, 42, 36), 0, 0, 0, 0),
]
_ME_GUM_RACK = [
    (0.0, 0.0, 0.08, 0.20, 0.0, 0.30, TX_GUM, (60, 60, 70), 0, 0, 0, 0),
    (0.0, 0.0, 0.10, 0.22, 0.0, 0.02, _ME_STEEL, _ME_STEEL, 0, 0, 0, 1),
]
_ME_TIP_JAR = [
    (0.0, 0.0, 0.06, 0.06, 0.0, 0.16, TX_TIPS, (98, 122, 132), 0, 1, 0, 4),
    (0.0, 0.0, 0.05, 0.05, 0.16, 0.18, (98, 122, 132), (60, 80, 86), 0, 1, 0, 1),
]
# floor rack of chips (5)
_ME_CHIP_RACK = [
    (0.0, 0.0, 0.18, 0.32, 0.20, 1.50, TX_CHIPS, (128, 132, 136), 0, 0, 0, 0),
    (0.0, -0.31, 0.20, 0.015, 0.0, 1.62, _ME_STEEL_D, _ME_STEEL_D, 0, 0, 0, 0),      # side rails
    (0.0, 0.31, 0.20, 0.015, 0.0, 1.62, _ME_STEEL_D, _ME_STEEL_D, 0, 0, 0, 0),
    (0.0, 0.0, 0.20, 0.33, 1.50, 1.68, (TX_PRICE_SIGN, (170, 42, 36)), (170, 42, 36), 0, 0, 0, 1),
    (0.0, 0.0, 0.20, 0.33, 0.0, 0.20, _ME_STEEL_D, _ME_STEEL_D, 0, 0, 0, 0),
]
_ME_NEWS_RACK = [
    (0.0, 0.0, 0.18, 0.30, 0.0, 0.85, TX_NEWS, (160, 156, 148), 0, 0, 0, 0),
    (0.08, 0.0, 0.12, 0.30, 0.0, 0.45, (170, 42, 36), (200, 196, 182), 0, 0, 0, 0),   # lower bin
]
_ME_ATM = [
    (0.0, 0.0, 0.30, 0.32, 0.0, 1.55, TX_ATM, (70, 74, 82), 0, 0, 0, 0),
    (0.05, 0.0, 0.27, 0.33, 1.55, 1.75, (40, 70, 130), (40, 70, 130), 0, 0, 0, 2),    # lit topper
    (0.33, 0.0, 0.05, 0.22, 0.92, 0.98, _ME_DARK, _ME_STEEL, 0, 0, 0, 1),                   # keypad shelf
]
# A-frame CAUTION WET FLOOR sign (tasks spawns it at a spill) (3)
_ME_WET_SIGN = [
    (0.06, 0.0, 0.012, 0.15, 0.0, 0.62, TX_WET, (214, 180, 44), 0, 0, 0, 0),
    (-0.06, 0.0, 0.012, 0.15, 0.0, 0.62, TX_WET, (214, 180, 44), 0, 0, 180, 0),
    (0.0, 0.0, 0.06, 0.15, 0.62, 0.66, (150, 124, 30), (214, 180, 44), 0, 0, 0, 0),
]
_ME_ICE_CHEST = [
    (0.0, 0.0, 0.40, 0.75, 0.0, 1.10, TX_ICE, (196, 210, 220), 0, 0, 0, 0),
    (0.0, 0.0, 0.42, 0.77, 1.10, 1.18, (50, 70, 120), (196, 210, 220), 0, 0, 0, 0),
    (0.0, 0.0, 0.38, 0.73, 0.0, 0.06, _ME_DARK, _ME_DARK, 0, 0, 0, 1),
]
_ME_AIR_PUMP = [
    (0.0, 0.0, 0.14, 0.18, 0.30, 1.15, TX_AIR, (170, 42, 36), 0, 0, 0, 0),
    (0.0, 0.0, 0.08, 0.08, 0.0, 0.30, _ME_STEEL_D, _ME_STEEL_D, 0, 1, 0, 0),
    (0.16, 0.10, 0.02, 0.02, 0.35, 0.95, (24, 24, 26), (24, 24, 26), 0, 1, 0, 1),     # hose
]
# canopy pillar with gas price board (3)
_ME_PILLAR = [
    (0.0, 0.0, 0.22, 0.22, 0.0, 4.80, (200, 200, 196), (200, 200, 196), 0, 0, 0, 0),
    (0.0, 0.0, 0.26, 0.26, 0.0, 0.70, (170, 42, 36), (170, 42, 36), 0, 0, 0, 0),      # bollard sleeve
    (0.0, 0.0, 0.24, 0.24, 2.0, 2.6, TX_PRICE_SIGN, (22, 20, 22), 0, 0, 0, 6),         # lit price board (all sides)
]
_ME_BENCH = [
    (0.0, 0.0, 0.20, 0.75, 0.42, 0.47, _ME_WOOD, (140, 100, 62), 0, 0, 0, 0),           # seat
    (-0.18, 0.0, 0.02, 0.75, 0.50, 0.85, _ME_WOOD, (140, 100, 62), 0, 0, 0, 0),         # back
    (0.0, -0.65, 0.18, 0.03, 0.0, 0.42, _ME_DARK, _ME_DARK, 0, 0, 0, 0),                    # legs
    (0.0, 0.65, 0.18, 0.03, 0.0, 0.42, _ME_DARK, _ME_DARK, 0, 0, 0, 0),
]
# back room
_ME_MOP_SINK = [
    (0.0, 0.0, 0.28, 0.32, 0.0, 0.62, (176, 176, 168), (90, 96, 100), 0, 0, 0, 0),    # floor sink (dark basin)
    (-0.24, 0.0, 0.03, 0.08, 0.62, 0.95, _ME_STEEL, _ME_STEEL, 0, 0, 0, 0),                 # tap riser
    (-0.14, 0.0, 0.10, 0.02, 0.88, 0.92, _ME_STEEL, _ME_STEEL, 0, 0, 0, 0),                 # spout
    (-0.24, -0.09, 0.03, 0.03, 0.90, 0.96, (170, 42, 36), (170, 42, 36), 0, 0, 0, 1), # hot/cold handles
    (-0.24, 0.09, 0.03, 0.03, 0.90, 0.96, (40, 70, 130), (40, 70, 130), 0, 0, 0, 1),
]
_ME_LADDER = [   # folded step ladder leaning on the wall (rails + rungs)
    (0.0, -0.22, 0.04, 0.025, 0.0, 1.85, (196, 168, 60), (196, 168, 60), 0, 0, 0, 0),
    (0.0, 0.22, 0.04, 0.025, 0.0, 1.85, (196, 168, 60), (196, 168, 60), 0, 0, 0, 0),
    (0.0, 0.0, 0.03, 0.20, 0.45, 0.50, _ME_STEEL, _ME_STEEL, 0, 0, 0, 0),
    (0.0, 0.0, 0.03, 0.20, 0.95, 1.00, _ME_STEEL, _ME_STEEL, 0, 0, 0, 0),
    (0.0, 0.0, 0.03, 0.20, 1.45, 1.50, _ME_STEEL, _ME_STEEL, 0, 0, 0, 0),
    (-0.04, 0.0, 0.06, 0.24, 1.80, 1.88, (60, 60, 64), (60, 60, 64), 0, 0, 0, 1),     # top cap
]
_ME_CRATES = [
    (0.0, 0.0, 0.17, 0.17, 0.0, 0.28, TX_CRATE, (28, 64, 100), 0, 0, 0, 4),
    (0.02, 0.0, 0.17, 0.17, 0.28, 0.56, TX_CRATE, (28, 64, 100), 0, 0, 8, 4),
    (0.0, 0.40, 0.17, 0.17, 0.0, 0.28, (TX_CRATE, (140, 40, 36)), (100, 30, 28), 0, 0, -6, 4),
    (-0.40, 0.18, 0.25, 0.18, 0.0, 0.30, TX_BOX, (150, 112, 66), 0, 0, 12, 4),
]
# office
_ME_OFFICE_CHAIR = [
    (0.0, 0.0, 0.28, 0.28, 0.0, 0.06, (24, 24, 26), (24, 24, 26), 0, 1, 22, 0),       # star base
    (0.0, 0.0, 0.03, 0.03, 0.06, 0.45, _ME_STEEL_D, _ME_STEEL_D, 0, 1, 0, 0),               # gas lift
    (0.0, 0.0, 0.23, 0.23, 0.45, 0.53, (40, 40, 48), (52, 52, 60), 0, 1, 0, 0),       # seat
    (-0.22, 0.0, 0.04, 0.21, 0.55, 1.05, (40, 40, 48), (52, 52, 60), 0, 0, 0, 0),     # back
    (0.0, -0.25, 0.14, 0.03, 0.53, 0.70, (30, 30, 34), (30, 30, 34), 0, 0, 0, 1),     # arm rests
    (0.0, 0.25, 0.14, 0.03, 0.53, 0.70, (30, 30, 34), (30, 30, 34), 0, 0, 0, 1),
]
_ME_FILE_CAB = [
    (0.0, 0.0, 0.32, 0.23, 0.0, 1.32, TX_FILE_CAB, (110, 112, 104), 0, 0, 0, 0),
    (0.0, -0.05, 0.12, 0.10, 1.32, 1.40, (196, 192, 176), (212, 208, 190), 0, 0, 14, 1),  # papers on top
]
_ME_NOTE_BOARD = [   # wall clipboard / clipping (spawn with obj_z ~ 1.3, back to the wall)
    (0.0, 0.0, 0.01, 0.13, 0.0, 0.34, TX_BOARD, (210, 202, 182), 0, 0, 0, 0),
]
# restroom
_ME_SINK = [
    (0.0, 0.0, 0.22, 0.27, 0.70, 0.86, _ME_PORC, (150, 160, 164), 0, 0, 0, 0),           # basin (top = bowl)
    (-0.10, 0.0, 0.06, 0.06, 0.0, 0.70, _ME_PORC, _ME_PORC, 0, 1, 0, 0),                    # pedestal
    (-0.17, 0.0, 0.03, 0.03, 0.86, 1.00, _ME_STEEL, _ME_STEEL, 0, 1, 0, 0),                 # tap
    (-0.10, 0.0, 0.07, 0.015, 0.97, 1.00, _ME_STEEL, _ME_STEEL, 0, 0, 0, 1),
]
_ME_TOILET = [
    (-0.05, 0.0, 0.26, 0.19, 0.0, 0.40, _ME_PORC, (120, 130, 134), 0, 1, 0, 0),           # bowl (dark water top)
    (0.0, 0.0, 0.28, 0.20, 0.40, 0.43, (200, 200, 190), (214, 214, 206), 0, 1, 0, 0),  # seat ring
    (-0.27, 0.0, 0.10, 0.22, 0.40, 0.80, _ME_PORC, _ME_PORC, 0, 0, 0, 0),                    # tank
    (-0.20, -0.16, 0.03, 0.03, 0.70, 0.73, _ME_STEEL, _ME_STEEL, 0, 0, 0, 1),                # handle
]
_ME_EXIT_SIGN = [
    (0.0, 0.0, 0.03, 0.17, 0.0, 0.16, TX_EXIT, (60, 16, 16), 0, 0, 0, 2),
]
_ME_TRASH_OUT = [   # outdoor steel drum bin by the pumps
    (0.0, 0.0, 0.26, 0.26, 0.0, 0.95, (60, 64, 58), (24, 24, 26), 0, 1, 0, 0),
    (0.0, 0.0, 0.28, 0.28, 0.88, 0.96, (46, 50, 46), (24, 24, 26), 0, 1, 0, 0),
]

ENV_MODELS = [
    _ME_CUST_TALL, _ME_CUST_HOODIE, _ME_CUST_CAP, _ME_CUST_HEAVY,                    # 21-24
    _ME_CEIL_LIGHT, _ME_ENDCAP_CANS, _ME_ENDCAP_OIL, _ME_LOTTERY, _ME_GUM_RACK,         # 25-29
    _ME_TIP_JAR, _ME_CHIP_RACK, _ME_NEWS_RACK, _ME_ATM, _ME_WET_SIGN,                   # 30-34
    _ME_ICE_CHEST, _ME_AIR_PUMP, _ME_PILLAR, _ME_BENCH, _ME_MOP_SINK,                   # 35-39
    _ME_LADDER, _ME_CRATES, _ME_OFFICE_CHAIR, _ME_FILE_CAB, _ME_NOTE_BOARD,             # 40-44
    _ME_SINK, _ME_TOILET, _ME_EXIT_SIGN, _ME_TRASH_OUT,                              # 45-48
]
K_CUST_TALL = 21
K_CUST_HOODIE = 22
K_CUST_CAP = 23
K_CUST_HEAVY = 24
K_CEIL_LIGHT = 25
K_ENDCAP_CANS = 26
K_ENDCAP_OIL = 27
K_LOTTERY = 28
K_GUM_RACK = 29
K_TIP_JAR = 30
K_CHIP_RACK = 31
K_NEWS_RACK = 32
K_ATM = 33
K_WET_SIGN = 34
K_ICE_CHEST = 35
K_AIR_PUMP = 36
K_PILLAR = 37
K_BENCH = 38
K_MOP_SINK = 39
K_LADDER = 40
K_CRATES = 41
K_OFFICE_CHAIR = 42
K_FILE_CAB = 43
K_NOTE_BOARD = 44
K_SINK = 45
K_TOILET = 46
K_EXIT_SIGN = 47
K_TRASH_OUT = 48
CUSTOMER_KINDS = [0, 21, 22, 23, 24]

