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
    (0.06, 0.0, 0.012, 0.15, 0.0, 0.62, TX_WET, (214, 180, 44), -0.667, 0, 0, 0),   # obj_anim 1 = folded
    (-0.06, 0.0, 0.012, 0.15, 0.0, 0.62, TX_WET, (214, 180, 44), 0.667, 0, 180, 0),
    (0.0, 0.0, 0.06, 0.15, 0.62, 0.66, (150, 124, 30), (214, 180, 44), 0, 0, 0, 0),
]
_ME_ICE_CHEST = [
    (0.0, 0.0, 0.40, 0.75, 0.0, 1.10, TX_ICE, (196, 210, 220), 0, 0, 0, 0),
    (0.0, 0.0, 0.42, 0.77, 1.10, 1.18, (50, 70, 120), (196, 210, 220), 0, 0, 0, 0),
    (0.0, 0.0, 0.38, 0.73, 0.0, 0.06, _ME_DARK, _ME_DARK, 0, 0, 0, 1),
    (0.405, 0.0, 0.004, 0.16, 0.55, 0.85, TX_OUT_SIGN, (226, 222, 210), 2, 0, 0, 0),     # OUT card (pose 1 = empty)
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
    (0.0, 0.0, 0.28, 0.32, 0.0, 0.62, (176, 176, 168), (90, 96, 100), 3, 0, 0, 0),    # floor sink (dark basin)
    (0.0, 0.0, 0.28, 0.32, 0.0, 0.62, (176, 176, 168), (104, 86, 56), 2, 0, 0, 0),    # dirty mop water (pose 1)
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
_ME_TOILET = [   # pose 0 clean, 1 dirty, 2 clogged (water to the rim + overflow), 3 pissed on (seat + puddle)
    (-0.05, 0.0, 0.26, 0.19, 0.0, 0.40, _ME_PORC, (120, 130, 134), 3, 1, 0, 0),           # bowl (dark water top)
    (-0.05, 0.0, 0.26, 0.19, 0.0, 0.40, (196, 190, 160), (110, 90, 50), 2, 1, 0, 0),      # stained bowl (pose 1)
    (0.0, 0.0, 0.28, 0.20, 0.40, 0.43, (200, 200, 190), (214, 214, 206), 0, 1, 0, 0),  # seat ring
    (-0.27, 0.0, 0.10, 0.22, 0.40, 0.80, _ME_PORC, _ME_PORC, 0, 0, 0, 0),                    # tank
    (-0.20, -0.16, 0.03, 0.03, 0.70, 0.73, _ME_STEEL, _ME_STEEL, 0, 0, 0, 1),                # handle
    (0.0, 0.0, 0.25, 0.17, 0.43, 0.436, (120, 100, 60), (104, 86, 50), 12, 1, 0, 0),       # brown water at the rim
    (0.45, 0.0, 0.35, 0.32, 0.0, 0.005, (110, 120, 128), (110, 120, 128), 12, 1, 0, 0),    # overflow puddle
    (0.0, 0.0, 0.27, 0.19, 0.43, 0.433, (214, 196, 90), (214, 196, 90), 13, 1, 0, 0),      # pee on the seat
    (0.40, 0.08, 0.32, 0.26, 0.0, 0.005, (200, 186, 90), (200, 186, 90), 13, 1, 20, 0),    # yellow puddle
]
_ME_EXIT_SIGN = [
    (0.0, 0.0, 0.03, 0.17, 0.0, 0.16, TX_EXIT, (60, 16, 16), 0, 0, 0, 2),
]
_ME_TRASH_OUT = [   # outdoor steel drum bin by the pumps
    (0.0, 0.0, 0.26, 0.26, 0.0, 0.95, (60, 64, 58), (24, 24, 26), 0, 1, 0, 0),
    (0.0, 0.0, 0.28, 0.28, 0.88, 0.96, (46, 50, 46), (24, 24, 26), 0, 1, 0, 0),
]

# =========================================================================================
# Content pass 2: story props + room fill. Kinds 49-59 here, 69+ in ENV2_MODELS (after the
# viewmodels). FLOOR-ANCHORED: unless a comment says otherwise, these models are authored at
# their absolute height above the floor (a radio on the 1.0 m counter has z 1.0..1.15) and
# are placed with obj_z = 0. tasks.py scores pickable objects at obj_z, so decor anchored at
# the floor never wins the crosshair over the note / radio / phone spot it sits next to.
# =========================================================================================
_ME_RED = (170, 42, 36)
_ME_PAPER = (214, 210, 196)
_ME_CARD = (172, 130, 80)
_ME_TAPE = (200, 196, 160)
_ME_CHROME = (168, 172, 176)
_ME_BLUE_INK = (40, 52, 110)
_ME_CNT = 1.0          # checkout counter / office desk top
_ME_CFE = 0.95         # coffee counter top

# 49 K_RADIO: little AM/FM radio on the checkout counter, faces the clerk (4)
_ME_RADIO = [
    (0.0, 0.0, 0.07, 0.16, _ME_CNT, _ME_CNT + 0.15, TX_RADIO, (58, 50, 42), 0, 0, 0, 0),
    (-0.02, 0.0, 0.015, 0.11, _ME_CNT + 0.15, _ME_CNT + 0.175, (30, 28, 26), (30, 28, 26), 0, 0, 0, 0),  # handle
    (-0.04, 0.13, 0.006, 0.006, _ME_CNT + 0.15, _ME_CNT + 0.46, _ME_CHROME, _ME_CHROME, 0, 1, 0, 1),     # antenna
    (0.0, -0.17, 0.02, 0.012, _ME_CNT, _ME_CNT + 0.012, (20, 20, 22), (20, 20, 22), 0, 0, 0, 1),        # cord
]
# 50 K_WALL_CAM: CCTV camera on a wall arm. NOT floor-anchored: origin = mount point,
# place with obj_z = camera height (world.py CCTV_Z) and yaw = CCTV_YAW (4 + LED)
_ME_WALL_CAM = [
    (-0.27, 0.0, 0.015, 0.05, -0.08, 0.06, (150, 150, 146), (150, 150, 146), 0, 0, 0, 0),   # wall plate
    (-0.15, 0.0, 0.12, 0.014, -0.02, 0.01, (120, 120, 116), (120, 120, 116), 0, 0, 0, 0),   # arm
    (0.0, 0.0, 0.13, 0.055, -0.11, -0.01, (200, 200, 194), (200, 200, 194), 0, 0, 0, 0),    # housing
    (0.03, 0.0, 0.15, 0.066, -0.01, 0.01, (186, 186, 180), (196, 196, 190), 0, 0, 0, 0),    # sun hood
    (0.133, 0.0, 0.004, 0.03, -0.085, -0.035, (16, 16, 18), (16, 16, 18), 0, 0, 0, 1),      # lens
    (0.133, 0.042, 0.003, 0.006, -0.03, -0.02, (255, 60, 40), (255, 60, 40), 0, 0, 0, 3),  # REC LED (glow)
]
# 51 K_EMERG_LIGHT: twin-head emergency light over an exit. NOT floor-anchored: origin at
# the wall, obj_z = mounting height (~2.4 m) (5)
_ME_EMERG_LIGHT = [
    (0.05, 0.0, 0.05, 0.16, -0.10, 0.06, TX_EMERG, (218, 216, 206), 0, 0, 0, 0),
    (0.11, -0.12, 0.05, 0.05, 0.035, 0.10, (226, 224, 214), (226, 224, 214), 0, 1, 25, 0),   # lamp heads
    (0.11, 0.12, 0.05, 0.05, 0.035, 0.10, (226, 224, 214), (226, 224, 214), 0, 1, -25, 0),
    (0.162, -0.12, 0.004, 0.03, 0.045, 0.09, (232, 220, 176), (232, 220, 176), 0, 0, 0, 1),  # lenses (unlit)
    (0.162, 0.12, 0.004, 0.03, 0.045, 0.09, (232, 220, 176), (232, 220, 176), 0, 0, 0, 1),
]
# 52 K_STICKY_NOTE: Marla's closing note on the counter + the pad + a pen (story note_marla) (4)
_ME_STICKY_NOTE = [
    (0.0, 0.0, 0.04, 0.04, _ME_CNT, _ME_CNT + 0.003, (226, 204, 92), (226, 204, 92), 0, 0, 12, 0),
    (0.0, 0.0, 0.004, 0.035, _ME_CNT + 0.003, _ME_CNT + 0.03, (TX_STICKY, (226, 204, 92)), (226, 204, 92), 0, 0, 12, 0),  # curled top edge (stands up a little)
    (-0.06, 0.07, 0.038, 0.038, _ME_CNT, _ME_CNT + 0.012, (200, 178, 70), (226, 204, 92), 0, 0, -6, 1),  # pad
    (0.02, 0.10, 0.07, 0.005, _ME_CNT, _ME_CNT + 0.01, _ME_BLUE_INK, (60, 74, 140), 0, 1, 35, 1),       # pen
]
# 53 K_QUIT_NOTE: Kev's note on the office desk + the drawer it was taped in, pulled open.
# Place at the note spot facing the chair (south, yaw 90): the drawer sits at the desk front,
# 0.6 m in front of the spot (5)
_ME_QUIT_NOTE = [
    (0.0, 0.0, 0.10, 0.075, _ME_CNT, _ME_CNT + 0.004, _ME_PAPER, (220, 218, 208), 0, 0, 8, 0),       # the note
    (0.0, -0.06, 0.012, 0.03, _ME_CNT + 0.004, _ME_CNT + 0.006, _ME_TAPE, _ME_TAPE, 0, 0, 8, 1),     # tape
    (0.69, 0.0, 0.16, 0.20, 0.64, 0.80, (110, 76, 46), (52, 38, 28), 0, 0, 0, 0),                  # drawer box (dark inside)
    (0.86, 0.0, 0.012, 0.22, 0.62, 0.82, (128, 90, 54), (128, 90, 54), 0, 0, 0, 0),                # drawer front
    (0.875, 0.0, 0.006, 0.05, 0.70, 0.72, _ME_CHROME, _ME_CHROME, 0, 0, 0, 1),                     # pull
]
# 54 K_CLIPPING: the newspaper clipping pinned to the back-room corkboard (story note_clipping).
# Back against the wall at x = 0 (3)
_ME_CLIPPING = [
    (0.004, 0.0, 0.004, 0.10, 1.29, 1.61, TX_CLIPPING, (196, 186, 156), 0, 0, 0, 0),
    (0.009, -0.085, 0.002, 0.02, 1.585, 1.615, _ME_TAPE, _ME_TAPE, 0, 0, 0, 1),
    (0.009, 0.08, 0.004, 0.008, 1.58, 1.596, _ME_RED, _ME_RED, 0, 1, 0, 1),                       # push pin
]
# 55 K_PILL_BOTTLE: Ray's empty pill bottle + the torn pharmacy bag, in the alley mud (4)
_ME_PILL_BOTTLE = [
    (0.0, 0.0, 0.022, 0.022, 0.0, 0.075, TX_PILL, (204, 112, 36), 0, 1, 0, 4),
    (0.0, 0.0, 0.024, 0.024, 0.075, 0.092, (222, 218, 204), (222, 218, 204), 0, 1, 0, 0),         # child cap
    (0.13, 0.08, 0.09, 0.07, 0.0, 0.12, TX_RX_BAG, (200, 196, 182), 0, 1, 20, 4),                  # crumpled bag
    (0.15, 0.07, 0.07, 0.05, 0.12, 0.155, (190, 186, 170), (204, 200, 186), 0, 1, 50, 1),
]
# 56 K_COINS: Ray's coins counted out on the counter (spawn with obj_z = 0: floor-anchored) (4)
_ME_COINS = [
    (0.0, 0.0, 0.013, 0.013, _ME_CNT, _ME_CNT + 0.012, (170, 172, 168), (190, 192, 186), 0, 1, 0, 0),
    (0.04, 0.025, 0.012, 0.012, _ME_CNT, _ME_CNT + 0.006, (160, 100, 60), (176, 112, 70), 0, 1, 0, 0),
    (-0.03, 0.04, 0.011, 0.011, _ME_CNT, _ME_CNT + 0.004, (170, 172, 168), (190, 192, 186), 0, 1, 0, 0),
    (0.02, -0.045, 0.014, 0.014, _ME_CNT, _ME_CNT + 0.008, (170, 172, 168), (196, 198, 192), 0, 1, 0, 1),
]
# 57 K_KEYS: the store keys left on the counter (ending 2) (spawn with obj_z = 0) (5)
_ME_KEYS = [
    (0.0, 0.0, 0.026, 0.026, _ME_CNT, _ME_CNT + 0.005, (150, 154, 158), (120, 124, 128), 0, 1, 0, 0),  # ring
    (0.05, 0.01, 0.03, 0.007, _ME_CNT, _ME_CNT + 0.004, (192, 160, 80), (196, 166, 88), 0, 0, 15, 0),  # keys
    (0.04, -0.03, 0.028, 0.007, _ME_CNT, _ME_CNT + 0.004, _ME_CHROME, (190, 194, 198), 0, 0, -40, 0),
    (-0.01, 0.05, 0.027, 0.006, _ME_CNT, _ME_CNT + 0.004, (192, 160, 80), (196, 166, 88), 0, 0, 80, 1),
    (-0.05, -0.02, 0.025, 0.014, _ME_CNT, _ME_CNT + 0.008, (100, 30, 28), (130, 40, 36), 0, 0, 20, 0),  # leather fob
]
# 58 K_SODA_CUP: the fountain cup that spilled in aisle one, on its side, lid off (5)
_ME_SODA_CUP = [
    (0.0, 0.0, 0.09, 0.045, 0.0, 0.088, TX_SODA_CUP, (222, 218, 204), 0, 0, 0, 4),
    (0.095, 0.0, 0.006, 0.04, 0.008, 0.08, (60, 30, 20), (60, 30, 20), 0, 0, 0, 0),                # open mouth (dark)
    (0.30, 0.12, 0.05, 0.05, 0.0, 0.012, (226, 224, 216), (226, 224, 216), 0, 1, 0, 0),            # lid
    (0.18, -0.10, 0.11, 0.004, 0.0, 0.008, _ME_RED, (226, 140, 130), 0, 0, 25, 1),                 # straw
    (0.22, 0.02, 0.014, 0.014, 0.0, 0.02, (200, 220, 226), (226, 236, 240), 0, 0, 20, 1),          # ice cube
]
# 59 K_TORN_BAGS: bags ripped open by the dumpster, garbage strewn (7)
_ME_TORN_BAGS = [
    (0.0, 0.0, 0.24, 0.22, 0.0, 0.30, TX_BAG, (34, 34, 38), 0, 1, 15, 4),
    (0.42, 0.25, 0.20, 0.18, 0.0, 0.22, TX_BAG, (30, 30, 34), 0, 1, -30, 4),
    (0.15, 0.20, 0.10, 0.08, 0.30, 0.34, (40, 40, 44), (40, 40, 44), 0, 1, 0, 0),                   # torn flap
    (0.38, -0.20, 0.04, 0.04, 0.0, 0.10, TX_CUP, (222, 218, 204), 0, 1, 0, 4),                     # crushed coffee cup
    (0.60, -0.05, 0.08, 0.06, 0.0, 0.05, (196, 190, 170), (210, 204, 186), 0, 0, 30, 0),           # takeout box
    (-0.30, 0.25, 0.05, 0.07, 0.0, 0.01, _ME_PAPER, _ME_PAPER, 0, 0, 50, 1),                       # napkins / wrappers
    (0.25, 0.50, 0.06, 0.04, 0.0, 0.01, (170, 42, 36), (190, 60, 50), 0, 0, -20, 1),
]

ENV_MODELS = [
    _ME_CUST_TALL, _ME_CUST_HOODIE, _ME_CUST_CAP, _ME_CUST_HEAVY,                    # 21-24
    _ME_CEIL_LIGHT, _ME_ENDCAP_CANS, _ME_ENDCAP_OIL, _ME_LOTTERY, _ME_GUM_RACK,         # 25-29
    _ME_TIP_JAR, _ME_CHIP_RACK, _ME_NEWS_RACK, _ME_ATM, _ME_WET_SIGN,                   # 30-34
    _ME_ICE_CHEST, _ME_AIR_PUMP, _ME_PILLAR, _ME_BENCH, _ME_MOP_SINK,                   # 35-39
    _ME_LADDER, _ME_CRATES, _ME_OFFICE_CHAIR, _ME_FILE_CAB, _ME_NOTE_BOARD,             # 40-44
    _ME_SINK, _ME_TOILET, _ME_EXIT_SIGN, _ME_TRASH_OUT,                              # 45-48
    _ME_RADIO, _ME_WALL_CAM, _ME_EMERG_LIGHT, _ME_STICKY_NOTE, _ME_QUIT_NOTE,           # 49-53
    _ME_CLIPPING, _ME_PILL_BOTTLE, _ME_COINS, _ME_KEYS, _ME_SODA_CUP, _ME_TORN_BAGS,    # 54-59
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

K_RADIO = 49
K_WALL_CAM = 50
K_EMERG_LIGHT = 51
K_STICKY_NOTE = 52
K_QUIT_NOTE = 53
K_CLIPPING = 54
K_PILL_BOTTLE = 55
K_COINS = 56
K_KEYS = 57
K_SODA_CUP = 58
K_TORN_BAGS = 59

# --- kinds 69+ (after the viewmodels 60-68) -----------------------------------------------
_ME_GRAY_C = (150, 150, 144)       # concrete
_ME_WOOD_P = (150, 122, 84)        # pallet pine

# 69 K_PALLET_BOXES: shrink-wrapped cases on a pallet, a loose layer on top (4)
_ME_PALLET_BOXES = [
    (0.0, 0.0, 0.60, 0.50, 0.0, 0.13, _ME_WOOD_P, (160, 132, 92), 0, 0, 0, 0),                    # pallet
    (0.0, 0.0, 0.56, 0.47, 0.13, 0.95, TX_SHRINK, (150, 112, 66), 0, 0, 0, 4),
    (-0.12, 0.08, 0.36, 0.30, 0.95, 1.25, TX_BOX, (160, 120, 72), 0, 0, 5, 4),
    (0.0, 0.0, 0.62, 0.06, 0.03, 0.10, (70, 56, 40), (70, 56, 40), 0, 0, 0, 1),                    # fork gap shadow
]
# 70 K_HAND_TRUCK: two-wheel dolly standing against the wall (front = nose plate side) (7)
_ME_HAND_TRUCK = [
    (-0.02, -0.17, 0.02, 0.018, 0.04, 1.25, (170, 40, 34), (170, 40, 34), 0, 1, 0, 0),             # rails
    (-0.02, 0.17, 0.02, 0.018, 0.04, 1.25, (170, 40, 34), (170, 40, 34), 0, 1, 0, 0),
    (-0.02, 0.0, 0.015, 0.17, 0.55, 0.58, (150, 36, 30), (150, 36, 30), 0, 0, 0, 0),              # cross bar
    (-0.02, 0.0, 0.02, 0.20, 1.22, 1.27, _ME_DARK, _ME_DARK, 0, 0, 0, 0),                          # handle
    (0.12, 0.0, 0.13, 0.18, 0.0, 0.02, _ME_STEEL, _ME_STEEL, 0, 0, 0, 0),                          # nose plate
    (-0.10, -0.22, 0.12, 0.035, 0.0, 0.24, (24, 24, 26), (40, 40, 44), 0, 0, 0, 0),                # wheels
    (-0.10, 0.22, 0.12, 0.035, 0.0, 0.24, (24, 24, 26), (40, 40, 44), 0, 0, 0, 0),
]
# 71 K_BOX_STACK: odd stock boxes stacked by the wall (4)
_ME_BOX_STACK = [
    (0.0, 0.0, 0.30, 0.25, 0.0, 0.40, TX_BOX, (160, 120, 72), 0, 0, 0, 4),
    (0.02, 0.03, 0.24, 0.20, 0.40, 0.70, TX_BOX, (172, 130, 80), 0, 0, 9, 4),
    (0.0, 0.0, 0.17, 0.15, 0.70, 0.92, (TX_BOX, (186, 146, 96)), (186, 146, 96), 0, 0, -12, 4),
    (0.05, 0.48, 0.22, 0.20, 0.0, 0.30, TX_BOX, (150, 112, 66), 0, 0, 20, 4),
]
# 72 K_SQUEEGEE: windshield station on the pump island (place obj_z = 0.15) (6)
_ME_SQUEEGEE = [
    (0.0, 0.0, 0.10, 0.10, 0.0, 0.02, _ME_STEEL_D, _ME_STEEL_D, 0, 0, 0, 0),                        # base plate
    (-0.06, 0.0, 0.02, 0.02, 0.02, 1.25, (40, 90, 60), (40, 90, 60), 0, 1, 0, 0),                    # post
    (0.06, 0.0, 0.12, 0.12, 0.62, 0.90, (40, 70, 130), (40, 56, 70), 0, 1, 0, 0),                   # bucket (dirty water)
    (0.08, 0.04, 0.012, 0.012, 0.75, 1.30, (128, 90, 54), (128, 90, 54), 0, 1, 0, 0),                # squeegee handle
    (0.08, 0.04, 0.02, 0.10, 1.28, 1.33, (24, 24, 26), (24, 24, 26), 0, 0, 30, 1),                  # rubber head
    (-0.02, 0.0, 0.06, 0.13, 0.95, 1.25, TX_TOWEL, (128, 132, 136), 0, 0, 0, 0),                    # towel box
]
# 73 K_LIGHT_POLE: lot light: footing, pole, arm, sodium head (lens glows) (5)
_ME_LIGHT_POLE = [
    (0.0, 0.0, 0.25, 0.25, 0.0, 0.60, _ME_GRAY_C, (160, 160, 154), 0, 1, 0, 0),
    (0.0, 0.0, 0.08, 0.08, 0.60, 7.00, (70, 74, 78), (70, 74, 78), 0, 1, 0, 0),
    (0.55, 0.0, 0.55, 0.04, 6.86, 6.94, (70, 74, 78), (70, 74, 78), 0, 0, 0, 0),
    (1.15, 0.0, 0.32, 0.18, 6.78, 6.92, (50, 52, 56), (50, 52, 56), 0, 0, 0, 0),
    (1.15, 0.0, 0.28, 0.14, 6.76, 6.78, (255, 196, 120), (255, 196, 120), 0, 0, 0, 2),
]
# 74 K_PARKED_CAR: Sam's car, an old faded maroon sedan in the side lot (9)
_ME_SAM_PAINT = (92, 36, 38)
_ME_PARKED_CAR = [
    (0.0, 0.0, 2.20, 0.88, 0.30, 0.82, (TX_CAR_FRONT, _ME_SAM_PAINT), _ME_SAM_PAINT, 0, 0, 0, 0),
    (-2.205, 0.0, 0.01, 0.86, 0.32, 0.80, (TX_CAR_REAR, _ME_SAM_PAINT), _ME_SAM_PAINT, 0, 0, 180, 0),
    (-0.25, 0.0, 1.20, 0.80, 0.82, 1.30, TX_CAR_GLASS, (58, 78, 90), 0, 0, 0, 4),
    (-0.30, 0.0, 1.05, 0.76, 1.30, 1.40, _ME_SAM_PAINT, (100, 44, 44), 0, 0, 0, 0),
    (1.40, 0.0, 0.32, 0.83, 0.0, 0.62, (18, 18, 20), (18, 18, 20), 0, 0, 0, 0),
    (-1.40, 0.0, 0.32, 0.83, 0.0, 0.62, (18, 18, 20), (18, 18, 20), 0, 0, 0, 0),
    (2.23, 0.0, 0.04, 0.86, 0.26, 0.42, (26, 26, 30), (26, 26, 30), 0, 0, 0, 0),
    (-2.23, 0.0, 0.04, 0.86, 0.26, 0.42, (26, 26, 30), (26, 26, 30), 0, 0, 0, 0),
    (0.80, 0.0, 0.06, 0.96, 0.92, 1.00, _ME_SAM_PAINT, _ME_SAM_PAINT, 0, 0, 0, 1),
]
# 75 K_FLOOR_MAT: walk-off mat inside the front door (2)
_ME_FLOOR_MAT = [
    (0.0, 0.0, 0.46, 0.76, 0.0, 0.010, (22, 22, 24), (24, 24, 26), 0, 0, 0, 0),
    (0.0, 0.0, 0.40, 0.70, 0.010, 0.014, (40, 40, 42), (44, 44, 46), 0, 0, 0, 0),
]
# 76 K_CANDY_RACK: floor impulse rack against the counter front, customer side (3)
_ME_CANDY_RACK = [
    (0.0, 0.0, 0.13, 0.26, 0.0, 0.10, (40, 40, 46), (40, 40, 46), 0, 0, 0, 0),
    (0.0, 0.0, 0.12, 0.25, 0.10, 0.88, TX_CANDY, (60, 60, 70), 0, 0, 0, 0),
    (0.02, 0.0, 0.12, 0.26, 0.88, 0.96, (TX_SALE, _ME_RED), _ME_RED, 0, 0, 0, 0),
]
# 77 K_DESK_CLUTTER: office desk end: mug, papers, binder, pen cup, ashtray, planner (9)
_ME_DESK_CLUTTER = [
    (0.05, -0.20, 0.045, 0.045, _ME_CNT, _ME_CNT + 0.10, (206, 200, 186), (50, 30, 20), 0, 1, 0, 0),  # mug (cold coffee)
    (0.05, -0.15, 0.015, 0.008, _ME_CNT + 0.02, _ME_CNT + 0.08, (206, 200, 186), (206, 200, 186), 0, 0, 0, 1),
    (0.0, 0.05, 0.15, 0.11, _ME_CNT, _ME_CNT + 0.035, _ME_PAPER, (222, 220, 210), 0, 0, 6, 0),     # papers
    (0.02, 0.06, 0.13, 0.10, _ME_CNT + 0.035, _ME_CNT + 0.04, (196, 184, 140), (206, 196, 156), 0, 0, -9, 1),
    (-0.12, 0.25, 0.14, 0.03, _ME_CNT, _ME_CNT + 0.30, (40, 70, 130), (40, 70, 130), 0, 0, 0, 0),  # binder
    (-0.10, -0.05, 0.035, 0.035, _ME_CNT, _ME_CNT + 0.10, (40, 40, 44), (20, 20, 22), 0, 1, 0, 0), # pen cup
    (-0.10, -0.05, 0.01, 0.025, _ME_CNT + 0.10, _ME_CNT + 0.16, _ME_BLUE_INK, _ME_RED, 0, 0, 20, 1),
    (0.12, 0.25, 0.06, 0.06, _ME_CNT, _ME_CNT + 0.02, (98, 122, 132), (60, 60, 60), 0, 1, 0, 1),   # ashtray
    (0.10, -0.38, 0.01, 0.07, _ME_CNT, _ME_CNT + 0.11, TX_CALENDAR_SM, (222, 218, 204), 0, 0, -10, 0),  # planner
]
# 78 K_DESK_LAMP: green banker's lamp (the office desk light) (4)
_ME_DESK_LAMP = [
    (0.0, 0.0, 0.07, 0.07, _ME_CNT, _ME_CNT + 0.03, (36, 60, 42), (40, 70, 48), 0, 1, 0, 0),
    (0.0, 0.0, 0.01, 0.01, _ME_CNT + 0.03, _ME_CNT + 0.36, (176, 146, 72), (176, 146, 72), 0, 1, 0, 0),
    (0.06, 0.0, 0.10, 0.07, _ME_CNT + 0.34, _ME_CNT + 0.43, (36, 80, 50), (30, 66, 42), 0, 0, 0, 0),
    (0.06, 0.0, 0.08, 0.05, _ME_CNT + 0.335, _ME_CNT + 0.34, (255, 222, 150), (255, 222, 150), 0, 0, 0, 2),
]
# 79 K_TOWEL_DISP: paper towel dispenser, back against the wall (2)
_ME_TOWEL_DISP = [
    (0.06, 0.0, 0.06, 0.15, 1.00, 1.40, TX_TOWEL, (128, 132, 136), 0, 0, 0, 0),
    (0.125, 0.0, 0.003, 0.06, 0.88, 1.00, (222, 218, 204), (222, 218, 204), 0, 0, 0, 1),
]
# 80 K_SMALL_BIN: small round waste bin with crumpled paper (3)
_ME_SMALL_BIN = [
    (0.0, 0.0, 0.14, 0.14, 0.0, 0.32, (96, 100, 106), (30, 30, 32), 0, 1, 0, 0),
    (0.02, 0.03, 0.045, 0.045, 0.32, 0.36, (214, 210, 196), (222, 220, 210), 0, 1, 0, 0),
    (-0.04, -0.03, 0.035, 0.035, 0.32, 0.35, (196, 190, 170), (206, 200, 186), 0, 1, 30, 1),
]
# 81 K_BEDROLL: Ray's bed in the shed: foam pad, plaid sleeping bag, rolled coat pillow (4)
_ME_BEDROLL = [
    (0.0, 0.0, 1.00, 0.42, 0.0, 0.03, (60, 90, 70), (60, 90, 70), 0, 0, 0, 0),
    (-0.05, 0.0, 0.92, 0.37, 0.03, 0.17, TX_BEDROLL, (120, 40, 36), 0, 0, 0, 4),
    (-0.25, 0.14, 0.45, 0.28, 0.17, 0.23, (66, 28, 26), (90, 36, 32), 0, 0, 14, 0),               # blanket fold
    (0.82, 0.0, 0.14, 0.30, 0.03, 0.20, (52, 48, 42), (60, 56, 48), 0, 0, 0, 0),                  # rolled coat
]
# 82 K_SHED_CLUTTER: milk-crate table with a lit camp lantern, cups, thermos, cans (8)
_ME_SHED_CLUTTER = [
    (0.0, 0.0, 0.17, 0.17, 0.0, 0.30, TX_CRATE, (28, 64, 100), 0, 0, 0, 4),
    (0.0, -0.06, 0.05, 0.05, 0.30, 0.48, (255, 206, 130), (255, 206, 130), 0, 1, 0, 2),          # lantern (glow)
    (0.0, -0.06, 0.055, 0.055, 0.48, 0.52, (40, 60, 44), (40, 60, 44), 0, 1, 0, 0),
    (0.04, 0.08, 0.045, 0.045, 0.30, 0.48, TX_CUP, (222, 218, 204), 0, 1, 0, 4),                  # stacked empty cups
    (0.30, 0.10, 0.04, 0.04, 0.0, 0.30, (40, 90, 60), (160, 164, 168), 0, 1, 0, 0),               # thermos
    (0.26, -0.18, 0.04, 0.04, 0.0, 0.11, TX_CANS, (150, 140, 120), 0, 1, 0, 4),                   # cans
    (0.34, -0.10, 0.04, 0.04, 0.0, 0.11, TX_CANS, (150, 140, 120), 0, 1, 0, 1 + 4),
    (-0.30, 0.15, 0.15, 0.20, 0.0, 0.06, (196, 186, 156), (206, 198, 170), 0, 0, 12, 0),          # newspapers
]
# 83 K_NEWS_BOX: coin-op newspaper box on the sidewalk (place obj_z = curb 0.12) (3)
_ME_NEWS_BOX = [
    (0.0, 0.0, 0.18, 0.20, 0.0, 0.35, (28, 50, 96), (28, 50, 96), 0, 0, 0, 0),
    (0.0, 0.0, 0.22, 0.25, 0.35, 1.00, TX_NEWS_BOX, (40, 70, 130), 0, 0, 0, 0),
    (-0.01, 0.0, 0.23, 0.26, 1.00, 1.04, (32, 58, 110), (36, 64, 120), 0, 0, 0, 0),
]
# 84 K_FRAMES: office wall: faded staff photo, a 20-year service plaque, a license (3)
_ME_FRAMES = [
    (0.012, -0.22, 0.012, 0.16, 1.40, 1.66, TX_STAFF_PHOTO, (92, 62, 36), 0, 0, 0, 0),
    (0.012, 0.12, 0.012, 0.11, 1.42, 1.62, TX_CERT, (92, 62, 36), 0, 0, 0, 0),
    (0.008, 0.36, 0.008, 0.08, 1.20, 1.32, (222, 218, 204), (200, 196, 182), 0, 0, 0, 1),
]
# 85 K_KEY_HOOK: key board by the office door. Store keys hang on it; pose 1 = keys gone (4)
_ME_KEY_HOOK = [
    (0.008, 0.0, 0.008, 0.12, 1.45, 1.63, TX_KEY_BOARD, (128, 90, 54), 0, 0, 0, 0),
    (0.03, -0.075, 0.012, 0.022, 1.46, 1.52, (150, 154, 158), (150, 154, 158), 3, 0, 0, 0),      # store keys
    (0.03, -0.075, 0.006, 0.014, 1.41, 1.46, (100, 30, 28), (100, 30, 28), 3, 0, 0, 0),          # leather fob
    (0.03, 0.06, 0.01, 0.016, 1.47, 1.52, (192, 160, 80), (192, 160, 80), 0, 0, 0, 1),           # spare key
]
# 86 K_FIRE_EXT: fire extinguisher on a wall bracket + sign above (5)
_ME_FIRE_EXT = [
    (0.02, 0.0, 0.02, 0.05, 1.00, 1.05, _ME_DARK, _ME_DARK, 0, 0, 0, 0),
    (0.09, 0.0, 0.075, 0.075, 0.55, 1.05, TX_FIRE_EXT, (170, 42, 36), 0, 1, 0, 4),
    (0.09, 0.0, 0.03, 0.03, 1.05, 1.13, (30, 30, 32), (30, 30, 32), 0, 1, 0, 0),
    (0.16, 0.05, 0.01, 0.01, 0.62, 1.08, (20, 20, 22), (20, 20, 22), 0, 1, 0, 1),
    (0.004, 0.0, 0.004, 0.10, 1.30, 1.52, _ME_RED, _ME_RED, 0, 0, 0, 1),
]
# 87 K_UMBRELLA_BIN: cheap umbrellas for sale by the door ("You guys sell umbrellas?") (6)
_ME_UMBRELLA_BIN = [
    (0.0, 0.0, 0.16, 0.16, 0.0, 0.46, (30, 44, 36), (16, 18, 18), 0, 1, 0, 0),
    (0.05, 0.05, 0.03, 0.03, 0.40, 0.96, (24, 24, 30), (24, 24, 30), 0, 1, 0, 0),
    (-0.05, 0.04, 0.03, 0.03, 0.40, 0.92, (28, 38, 70), (28, 38, 70), 0, 1, 0, 0),
    (0.0, -0.06, 0.03, 0.03, 0.40, 0.98, (130, 32, 30), (130, 32, 30), 0, 1, 0, 0),
    (-0.06, -0.04, 0.025, 0.025, 0.40, 0.88, (60, 60, 64), (60, 60, 64), 0, 1, 0, 1),
    (0.165, 0.0, 0.003, 0.07, 0.30, 0.42, (222, 218, 204), (222, 218, 204), 0, 0, 0, 1),       # price card
]
# 88 K_COP_CAR: state trooper sedan: dark body, star doors, light bar (10). Spawn like K_CAR.
_ME_COP_PAINT = (30, 34, 48)
_ME_COP_CAR = [
    (0.0, 0.0, 2.20, 0.88, 0.30, 0.82, (TX_CAR_FRONT, _ME_COP_PAINT), _ME_COP_PAINT, 0, 0, 0, 0),
    (-2.205, 0.0, 0.01, 0.86, 0.32, 0.80, (TX_CAR_REAR, _ME_COP_PAINT), _ME_COP_PAINT, 0, 0, 180, 0),
    (-0.25, 0.0, 1.20, 0.80, 0.82, 1.30, TX_CAR_GLASS, (58, 78, 90), 0, 0, 0, 4),
    (-0.30, 0.0, 1.05, 0.76, 1.30, 1.40, _ME_COP_PAINT, (222, 218, 204), 0, 0, 0, 0),
    (1.40, 0.0, 0.32, 0.83, 0.0, 0.62, (18, 18, 20), (18, 18, 20), 0, 0, 0, 0),
    (-1.40, 0.0, 0.32, 0.83, 0.0, 0.62, (18, 18, 20), (18, 18, 20), 0, 0, 0, 0),
    (0.10, 0.884, 0.004, 0.62, 0.36, 0.80, TX_COP_DOOR, (222, 218, 204), 0, 0, 90, 0),           # doors
    (0.10, -0.884, 0.004, 0.62, 0.36, 0.80, TX_COP_DOOR, (222, 218, 204), 0, 0, -90, 0),
    (-0.30, -0.30, 0.10, 0.30, 1.40, 1.50, (220, 40, 36), (230, 60, 50), 0, 0, 0, 2),            # light bar
    (-0.30, 0.30, 0.10, 0.30, 1.40, 1.50, (50, 90, 230), (80, 120, 240), 0, 0, 0, 2),
]
# 89 K_POLE_SIGN: tall LAST STOP 24/7 road sign with the price panel (place on the curb) (6)
_ME_POLE_SIGN = [
    (0.0, 0.0, 0.30, 0.85, 0.0, 0.45, _ME_GRAY_C, (160, 160, 154), 0, 0, 0, 0),
    (0.0, -0.62, 0.09, 0.09, 0.45, 5.0, (150, 154, 158), (150, 154, 158), 0, 1, 0, 0),
    (0.0, 0.62, 0.09, 0.09, 0.45, 5.0, (150, 154, 158), (150, 154, 158), 0, 1, 0, 0),
    (0.0, 0.0, 0.16, 0.92, 4.2, 5.0, TX_POLE_PRICE, (22, 20, 22), 0, 0, 0, 6),
    (0.0, 0.0, 0.20, 1.05, 5.0, 6.6, TX_POLE_SIGN, (170, 42, 36), 0, 0, 0, 6),
    (0.0, 0.0, 0.22, 1.08, 6.6, 6.7, (60, 20, 18), (60, 20, 18), 0, 0, 0, 0),
]
# 90 K_UTILITY_POLE: creosote pole with cross arm + transformer (alley edge; carries a camera) (5)
_ME_UTILITY_POLE = [
    (0.0, 0.0, 0.12, 0.12, 0.0, 7.6, (70, 56, 44), (70, 56, 44), 0, 1, 0, 0),
    (0.0, 0.0, 0.06, 0.85, 6.9, 7.02, (80, 64, 48), (80, 64, 48), 0, 0, 0, 0),
    (0.24, 0.0, 0.17, 0.17, 5.6, 6.3, (120, 124, 120), (130, 134, 130), 0, 1, 0, 0),
    (0.0, -0.75, 0.03, 0.03, 7.02, 7.12, (200, 200, 190), (200, 200, 190), 0, 1, 0, 1),
    (0.0, 0.75, 0.03, 0.03, 7.02, 7.12, (200, 200, 190), (200, 200, 190), 0, 1, 0, 1),
]
# 91 K_CONDIMENTS: coffee station: sugar caddy, creamers, stirrers, lids, napkins (7)
_ME_CONDIMENTS = [
    (0.0, 0.0, 0.08, 0.16, _ME_CFE, _ME_CFE + 0.07, (60, 62, 66), (40, 40, 44), 0, 0, 0, 0),
    (0.0, -0.10, 0.03, 0.03, _ME_CFE + 0.07, _ME_CFE + 0.17, (180, 196, 200), (200, 200, 196), 0, 1, 0, 0),  # sugar
    (0.02, 0.02, 0.05, 0.05, _ME_CFE + 0.07, _ME_CFE + 0.10, (222, 214, 190), (230, 224, 204), 0, 0, 0, 0),   # creamers
    (-0.02, 0.11, 0.03, 0.03, _ME_CFE + 0.07, _ME_CFE + 0.16, (214, 210, 196), (128, 90, 54), 0, 1, 0, 0),    # stirrers
    (0.0, 0.30, 0.045, 0.045, _ME_CFE, _ME_CFE + 0.16, (120, 80, 50), (130, 88, 56), 0, 1, 0, 0),             # lid stack
    (0.0, -0.32, 0.06, 0.08, _ME_CFE, _ME_CFE + 0.15, _ME_STEEL, (222, 218, 204), 0, 0, 0, 0),                # napkins
    (0.08, -0.32, 0.002, 0.05, _ME_CFE + 0.02, _ME_CFE + 0.13, (222, 218, 204), (222, 218, 204), 0, 0, 0, 1),
]
# 92-95 K_PUMP_N1..4: pump number plates above the pump header (place at PUMP_X/Y, obj_z 0.15) (2)
_ME_PUMP_NUMS = [[
    (0.0, 0.0, 0.015, 0.015, 1.95, 2.06, (40, 40, 44), (40, 40, 44), 0, 0, 0, 0),
    (0.0, 0.0, 0.02, 0.15, 2.06, 2.36, TX_PUMP_N1 + n, (222, 218, 204), 0, 0, 0, 4),
] for n in range(4)]
# 96 K_ROUTE_SIGN: ROUTE 9 shield on a post at the road edge (2)
_ME_ROUTE_SIGN = [
    (0.0, 0.0, 0.03, 0.03, 0.0, 2.30, (130, 134, 138), (130, 134, 138), 0, 0, 0, 0),
    (0.035, 0.0, 0.008, 0.30, 1.70, 2.30, TX_ROUTE9, (24, 70, 40), 0, 0, 0, 0),
]
# 97 K_JERKY_STAND: meat-stick display on the counter (3)
_ME_JERKY_STAND = [
    (0.03, 0.0, 0.10, 0.13, _ME_CNT, _ME_CNT + 0.03, _ME_STEEL, _ME_STEEL, 0, 0, 0, 0),
    (0.0, 0.0, 0.08, 0.12, _ME_CNT + 0.03, _ME_CNT + 0.32, TX_JERKY, (150, 30, 28), 0, 0, 0, 0),
    (-0.02, 0.0, 0.06, 0.12, _ME_CNT + 0.32, _ME_CNT + 0.38, _ME_RED, _ME_RED, 0, 0, 0, 1),
]
# 98 K_OLD_SCHEDULE: the yellowed October schedule pinned in the office (story note_schedule),
# back against the wall at x = 0 (3)
_ME_OLD_SCHEDULE = [
    (0.004, 0.0, 0.004, 0.11, 1.28, 1.62, TX_OLD_SCHED, (196, 184, 140), 0, 0, 0, 0),
    (0.009, 0.0, 0.004, 0.008, 1.59, 1.605, (40, 70, 130), (40, 70, 130), 0, 1, 0, 1),
    (0.006, 0.07, 0.002, 0.04, 1.27, 1.30, (210, 202, 182), (210, 202, 182), 0, 0, 0, 1),        # curled corner
]

ENV2_FIRST_KIND = 69
ENV2_MODELS = [
    _ME_PALLET_BOXES, _ME_HAND_TRUCK, _ME_BOX_STACK, _ME_SQUEEGEE, _ME_LIGHT_POLE,        # 69-73
    _ME_PARKED_CAR, _ME_FLOOR_MAT, _ME_CANDY_RACK, _ME_DESK_CLUTTER, _ME_DESK_LAMP,       # 74-78
    _ME_TOWEL_DISP, _ME_SMALL_BIN, _ME_BEDROLL, _ME_SHED_CLUTTER, _ME_NEWS_BOX,           # 79-83
    _ME_FRAMES, _ME_KEY_HOOK, _ME_FIRE_EXT, _ME_UMBRELLA_BIN, _ME_COP_CAR,                # 84-88
    _ME_POLE_SIGN, _ME_UTILITY_POLE, _ME_CONDIMENTS,                                      # 89-91
] + _ME_PUMP_NUMS + [                                                                     # 92-95
    _ME_ROUTE_SIGN, _ME_JERKY_STAND, _ME_OLD_SCHEDULE,                                     # 96-98
]
K_PALLET_BOXES = 69
K_HAND_TRUCK = 70
K_BOX_STACK = 71
K_SQUEEGEE = 72
K_LIGHT_POLE = 73
K_PARKED_CAR = 74
K_FLOOR_MAT = 75
K_CANDY_RACK = 76
K_DESK_CLUTTER = 77
K_DESK_LAMP = 78
K_TOWEL_DISP = 79
K_SMALL_BIN = 80
K_BEDROLL = 81
K_SHED_CLUTTER = 82
K_NEWS_BOX = 83
K_FRAMES = 84
K_KEY_HOOK = 85
K_FIRE_EXT = 86
K_UMBRELLA_BIN = 87
K_COP_CAR = 88
K_POLE_SIGN = 89
K_UTILITY_POLE = 90
K_CONDIMENTS = 91
K_PUMP_N1 = 92          # pump n (1..4) = K_PUMP_N1 + n - 1
K_ROUTE_SIGN = 96
K_JERKY_STAND = 97
K_OLD_SCHEDULE = 98

# collision radius (walkable) and draw distance for the kinds above; models.py reads these.
# Draw distances keep decor "drawn only nearby" (walls don't cull objects in the engine).
ENV_SOLID_K = [55, 59, 69, 70, 71, 72, 73, 74, 76, 80, 81, 82, 83, 87, 88, 89, 90, 96]
ENV_SOLID_R = [0.0, 0.3, 0.6, 0.2, 0.3, 0.12, 0.25, 1.0, 0.2, 0.12, 0.0, 0.2, 0.25, 0.15, 1.0, 0.5, 0.15, 0.05]
ENV_DRAW_K = ([49, 52, 53, 54, 55, 56, 57, 58, 91, 97, 98, 84, 85, 79, 80, 78, 77]
              + [50, 51, 59, 69, 70, 71, 75, 76, 81, 82, 86, 87]
              + [72, 83, 92, 93, 94, 95, 96]
              + [73, 74, 88, 89, 90])
ENV_DRAW_D = ([6.0] * 17 + [9.0] * 12 + [22.0] * 7 + [40.0] * 5)
