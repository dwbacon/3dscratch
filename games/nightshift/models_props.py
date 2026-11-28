"""Prop models, kinds 4-20 in DESIGN.md section 5 order (3D models agent).

Part: (cx, cy, hl, hw, z0, z1, side, top, anim, shape, yaw, flags) -- MODELS.md.
  local x = forward (the face the player sees when spawned with its yaw),
  +y = the object's right, meters, z relative to obj_z. shape 1 = 8-sided prism.
  flags: 1 LOD detail, 2 glow, 4 texture on all sides. anim 2 = only when
  obj_pose == 1, anim 3 = only when obj_pose != 1.
Parts must not need per-pixel depth: avoid one part sunk inside another
(a recess = the outer part's top color, e.g. bucket water).

Uses of obj_pose (tasks.py sets them):
  K_CUP       pose 1 = a stack of cups (dispenser sleeve) instead of one cup
  K_REGISTER  pose 1 = cash drawer open
  K_TRASHCAN  pose 1 = full (black bag rim showing)
  K_SIGN      pose 1 = CLOSED side
  K_BREAKER   pose 1 = door open (switch rows visible)
  K_DUMPSTER  pose 1 = lid propped up, bags spilling (something has been in it)
  K_BUCKET    obj_c1 = water color slot (0 = blue water, 4 = dark/empty)
  K_CAR       obj_c1 = paint color slot (0-4, 6-11 look right)
"""

from models_tex import *

_PM_STEEL = (150, 154, 158)
_PM_STEEL_D = (96, 100, 106)
_PM_BLACK = (26, 26, 30)
_PM_RUBBER = (18, 18, 20)
_PM_WOOD = (150, 108, 64)
_PM_YELLOW = (224, 188, 40)
_PM_YELLOW_D = (180, 148, 26)
_PM_WHITE = (222, 218, 204)
_PM_CARD = (172, 130, 80)
_PM_CARD_D = (150, 112, 66)
_PM_TAPE = (196, 172, 118)
_PM_GLASS = (58, 78, 90)
_PM_RED = (170, 42, 36)
_PM_GREEN_D = (36, 72, 46)
_PM_CREAM = (210, 202, 182)
_PM_COFFEE = (50, 30, 20)

# 4 K_MOP: standing upright, cotton strands at the bottom (5)
PM_MOP = [
    (0.0, 0.0, 0.014, 0.014, 0.10, 1.42, _PM_WOOD, _PM_WOOD, 0, 1, 0, 0),          # handle
    (0.0, 0.0, 0.02, 0.02, 1.34, 1.44, _PM_RED, _PM_RED, 0, 1, 0, 0),              # grip
    (0.0, 0.0, 0.035, 0.10, 0.08, 0.13, _PM_STEEL_D, _PM_STEEL, 0, 0, 0, 0),       # head clamp
    (0.0, 0.0, 0.08, 0.15, 0.0, 0.10, (206, 202, 186), (192, 188, 172), 0, 1, 0, 0),   # strands
    (0.0, 0.0, 0.10, 0.12, 0.0, 0.07, (180, 176, 160), (180, 176, 160), 0, 1, 35, 1),  # splayed strands
]

# 5 K_BUCKET: yellow wheeled bucket with a wringer (7); water = tub top color (slot 1)
PM_BUCKET = [
    (0.02, 0.0, 0.22, 0.19, 0.06, 0.40, _PM_YELLOW, -1, 0, 1, 0, 0),               # tub, top = water
    (0.14, 0.0, 0.03, 0.18, 0.0, 0.06, _PM_RUBBER, _PM_RUBBER, 0, 0, 0, 0),        # caster pairs
    (-0.14, 0.0, 0.03, 0.18, 0.0, 0.06, _PM_RUBBER, _PM_RUBBER, 0, 0, 0, 0),
    (-0.15, 0.0, 0.08, 0.17, 0.40, 0.60, _PM_STEEL_D, _PM_STEEL, 0, 0, 0, 0),      # wringer press
    (-0.17, 0.0, 0.025, 0.025, 0.60, 0.95, _PM_STEEL_D, _PM_STEEL_D, 0, 1, 0, 0),  # wringer lever
    (-0.17, 0.0, 0.035, 0.10, 0.92, 0.97, _PM_BLACK, _PM_BLACK, 0, 0, 0, 0),       # lever grip
    (0.25, 0.0, 0.02, 0.10, 0.34, 0.41, _PM_YELLOW_D, _PM_YELLOW_D, 0, 0, 0, 1),   # pour spout
]

# 6 K_COFFEE_MACHINE: twin-warmer brewer, carafes, buttons (9)
PM_COFFEE_MACHINE = [
    (-0.07, 0.0, 0.12, 0.22, 0.0, 0.62, TX_COFFEE, (40, 40, 44), 0, 0, 0, 0),       # tower (front: label/buttons)
    (0.08, 0.0, 0.10, 0.22, 0.46, 0.62, _PM_BLACK, (40, 40, 44), 0, 0, 0, 0),      # brew head overhang
    (0.10, 0.0, 0.11, 0.21, 0.0, 0.03, _PM_STEEL_D, _PM_STEEL, 0, 0, 0, 0),        # warmer plate
    (0.10, -0.09, 0.065, 0.065, 0.03, 0.21, _PM_GLASS, _PM_COFFEE, 0, 1, 0, 0),    # carafe (regular)
    (0.10, -0.09, 0.07, 0.07, 0.21, 0.26, _PM_BLACK, _PM_BLACK, 0, 1, 0, 0),       # black lid
    (0.10, 0.10, 0.065, 0.065, 0.03, 0.21, _PM_GLASS, _PM_COFFEE, 0, 1, 0, 0),     # carafe (decaf)
    (0.10, 0.10, 0.07, 0.07, 0.21, 0.26, (196, 108, 40), (196, 108, 40), 0, 1, 0, 0),  # orange decaf lid
    (0.17, -0.09, 0.02, 0.012, 0.08, 0.18, _PM_BLACK, _PM_BLACK, 0, 0, 0, 1),      # carafe handles
    (-0.07, 0.0, 0.10, 0.20, 0.62, 0.66, _PM_STEEL_D, _PM_STEEL, 0, 0, 0, 1),      # warmer on top
]

# 7 K_CUP: paper cup + lid; pose 1 = stack of cups (4)
PM_CUP = [
    (0.0, 0.0, 0.037, 0.037, 0.0, 0.11, TX_CUP, _PM_COFFEE, 3, 1, 0, 4),           # cup (band all round)
    (0.0, 0.0, 0.041, 0.041, 0.11, 0.125, (120, 80, 50), (120, 80, 50), 3, 1, 0, 0),   # lid
    (0.03, 0.0, 0.012, 0.012, 0.125, 0.135, (100, 66, 40), (100, 66, 40), 3, 0, 0, 1),  # sip tab
    (0.0, 0.0, 0.046, 0.046, 0.0, 0.40, (TX_CUP, _PM_CREAM), _PM_WHITE, 2, 1, 0, 0),    # stack (pose 1)
]

# 8 K_REGISTER: front (+x) = clerk side. Drawer, keypad, screens, receipt printer (9)
PM_REGISTER = [
    (0.0, 0.0, 0.21, 0.21, 0.0, 0.10, _PM_STEEL_D, _PM_STEEL_D, 0, 0, 0, 0),        # cash drawer housing
    (-0.03, 0.0, 0.17, 0.19, 0.10, 0.16, (60, 62, 66), (60, 62, 66), 0, 0, 0, 0),   # body
    (0.08, 0.04, 0.09, 0.12, 0.16, 0.19, (40, 40, 44), (96, 98, 102), 0, 0, 0, 0),  # keypad (light keys on top)
    (-0.10, 0.0, 0.02, 0.02, 0.16, 0.30, _PM_BLACK, _PM_BLACK, 0, 0, 0, 0),         # screen post
    (-0.08, 0.0, 0.025, 0.14, 0.27, 0.45, TX_REG_SCREEN, _PM_BLACK, 0, 0, 0, 2),    # clerk screen (glow)
    (-0.13, 0.0, 0.02, 0.12, 0.29, 0.43, TX_REG_SCREEN, _PM_BLACK, 0, 0, 180, 2),   # customer display (faces -x)
    (-0.06, -0.16, 0.08, 0.06, 0.16, 0.25, (40, 40, 44), (50, 50, 54), 0, 0, 0, 0), # receipt printer
    (-0.06, -0.16, 0.003, 0.035, 0.25, 0.31, _PM_WHITE, _PM_WHITE, 0, 0, 0, 1),     # receipt paper
    (0.093, 0.0, 0.10, 0.19, 0.01, 0.09, _PM_STEEL, (70, 110, 70), 1.9, 0, 0, 0),  # drawer, bills: slides out with obj_anim (REALISM)
]

# 9 K_BOX: cardboard stock box (3)
PM_BOX = [
    (0.0, 0.0, 0.25, 0.18, 0.0, 0.30, TX_BOX, _PM_CARD_D, 0, 0, 0, 4),
    (0.0, 0.0, 0.25, 0.03, 0.30, 0.305, _PM_TAPE, _PM_TAPE, 0, 0, 0, 0),           # tape
    (0.0, 0.0, 0.252, 0.182, 0.295, 0.30, _PM_CARD, (160, 120, 72), 0, 0, 0, 1),   # flap seam
]

# 10 K_TRASHCAN: square swing-flap bin (4)
PM_TRASHCAN = [
    (0.0, 0.0, 0.22, 0.22, 0.0, 0.80, TX_TRASHCAN, (60, 64, 60), 0, 0, 0, 0),
    (0.0, 0.0, 0.20, 0.20, 0.80, 0.88, (60, 64, 60), (66, 70, 66), 0, 0, 0, 0),    # domed lid
    (0.0, 0.0, 0.235, 0.235, 0.74, 0.82, _PM_RUBBER, _PM_RUBBER, 2, 0, 0, 0),      # bag rim (pose 1)
    (0.0, 0.0, 0.23, 0.23, 0.0, 0.04, (40, 42, 40), (40, 42, 40), 0, 0, 0, 1),     # base
]

# 11 K_PUMP: front (+x) = the pump face, back face mirrored (9)
PM_PUMP = [
    (0.0, 0.0, 0.30, 0.45, 0.0, 0.20, _PM_STEEL_D, _PM_STEEL_D, 0, 0, 0, 0),       # plinth
    (0.0, 0.0, 0.23, 0.40, 0.20, 1.55, TX_PUMP_FACE, _PM_CREAM, 0, 0, 0, 0),       # cabinet (front face)
    (-0.235, 0.0, 0.01, 0.40, 0.20, 1.55, TX_PUMP_FACE, _PM_CREAM, 0, 0, 180, 0),  # back face
    (0.0, 0.0, 0.25, 0.42, 1.55, 1.95, (TX_PUMP_HEAD, _PM_RED), _PM_RED, 0, 0, 0, 6),   # lit brand header
    (0.25, 0.30, 0.04, 0.05, 0.80, 1.00, _PM_BLACK, _PM_BLACK, 0, 0, 0, 0),        # nozzle holster
    (0.30, 0.30, 0.03, 0.025, 0.86, 1.06, (40, 120, 50), (40, 120, 50), 0, 0, 0, 0),   # nozzle
    (0.31, 0.30, 0.012, 0.012, 1.06, 1.14, _PM_STEEL, _PM_STEEL, 0, 1, 0, 1),      # spout
    (0.27, 0.43, 0.02, 0.02, 0.30, 1.30, _PM_RUBBER, _PM_RUBBER, 0, 1, 0, 0),      # hose
    (0.27, 0.43, 0.07, 0.02, 0.26, 0.32, _PM_RUBBER, _PM_RUBBER, 0, 0, 0, 1),      # hose loop
]

# 12 K_MONITOR: CCTV CRT on a desk stand with DVR (7)
PM_MONITOR = [
    (-0.02, 0.0, 0.12, 0.14, 0.0, 0.03, (52, 52, 50), (60, 60, 58), 0, 0, 0, 0),   # stand foot
    (-0.04, 0.0, 0.03, 0.04, 0.03, 0.10, (52, 52, 50), (60, 60, 58), 0, 0, 0, 0),  # neck
    (-0.06, 0.0, 0.17, 0.20, 0.10, 0.44, (64, 64, 60), (64, 64, 60), 0, 0, 0, 0),  # CRT body
    (0.115, 0.0, 0.006, 0.17, 0.13, 0.41, TX_CCTV, (30, 36, 34), 0, 0, 0, 2),     # screen (4 cameras, glow)
    (0.20, 0.0, 0.07, 0.20, 0.0, 0.025, (52, 52, 50), (78, 78, 74), 0, 0, 0, 0),   # keyboard
    (-0.04, 0.30, 0.12, 0.08, 0.0, 0.08, (40, 40, 40), (52, 52, 52), 0, 0, 0, 0),  # DVR box
    (0.082, 0.33, 0.004, 0.012, 0.03, 0.05, _PM_RED, _PM_RED, 0, 0, 0, 3),         # REC light
]

# 13 K_PHONE: desk phone (5)
PM_PHONE = [
    (0.0, 0.0, 0.10, 0.09, 0.0, 0.05, (200, 196, 180), (190, 186, 170), 0, 0, 0, 0),
    (0.06, 0.02, 0.04, 0.06, 0.05, 0.07, TX_PHONE_KEYS, (60, 60, 60), 0, 0, 0, 0),     # keypad
    (-0.05, 0.0, 0.035, 0.11, 0.05, 0.09, (200, 196, 180), (210, 206, 190), 0, 0, 0, 0),  # handset
    (-0.05, -0.11, 0.03, 0.03, 0.05, 0.10, (200, 196, 180), (210, 206, 190), 0, 1, 0, 1),  # earpiece
    (-0.12, 0.08, 0.008, 0.008, 0.0, 0.04, _PM_BLACK, _PM_BLACK, 0, 1, 0, 1),           # cord
]

# 14 K_CAR: 4.4 m sedan, nose at +x (9); paint = slot 1
PM_CAR = [
    (0.0, 0.0, 2.20, 0.88, 0.30, 0.82, (TX_CAR_FRONT, -1), -1, 0, 0, 0, 0),        # body, grille + headlights
    (-2.205, 0.0, 0.01, 0.86, 0.32, 0.80, (TX_CAR_REAR, -1), -1, 0, 0, 180, 0),    # rear panel, tail lights
    (-0.25, 0.0, 1.20, 0.80, 0.82, 1.30, TX_CAR_GLASS, _PM_GLASS, 0, 0, 0, 4),   # cabin glass + pillars
    (-0.30, 0.0, 1.05, 0.76, 1.30, 1.40, -1, -1, 0, 0, 0, 0),                      # roof
    (1.40, 0.0, 0.32, 0.83, 0.0, 0.62, _PM_RUBBER, _PM_RUBBER, 0, 0, 0, 0),        # front wheels (axle box)
    (-1.40, 0.0, 0.32, 0.83, 0.0, 0.62, _PM_RUBBER, _PM_RUBBER, 0, 0, 0, 0),       # rear wheels
    (2.23, 0.0, 0.04, 0.86, 0.26, 0.42, _PM_BLACK, _PM_BLACK, 0, 0, 0, 0),         # bumpers
    (-2.23, 0.0, 0.04, 0.86, 0.26, 0.42, _PM_BLACK, _PM_BLACK, 0, 0, 0, 0),
    (0.80, 0.0, 0.06, 0.96, 0.92, 1.00, -1, -1, 0, 0, 0, 1),                       # side mirrors
]

# 15 K_BAG: tied black trash bag (4)
PM_BAG = [
    (0.0, 0.0, 0.22, 0.21, 0.0, 0.34, TX_BAG, (34, 34, 38), 0, 1, 0, 4),
    (0.02, 0.01, 0.20, 0.20, 0.06, 0.30, (28, 28, 32), (34, 34, 38), 0, 1, 22, 0),  # lumpy second hull
    (0.0, 0.0, 0.13, 0.13, 0.34, 0.47, (30, 30, 34), (36, 36, 40), 0, 1, 0, 0),     # gathered neck
    (0.0, 0.0, 0.04, 0.05, 0.47, 0.57, (40, 40, 44), (40, 40, 44), 0, 0, 20, 1),    # knot
]

# 16 K_DUMPSTER: front (+x); pose 1 = lid propped open, bags spilling (9)
PM_DUMPSTER = [
    (0.0, 0.0, 0.62, 1.00, 0.12, 1.20, TX_DUMPSTER, (24, 24, 26), 0, 0, 0, 0),      # bin (dark inside)
    (0.0, 0.0, 0.66, 1.03, 1.20, 1.28, (34, 70, 44), (30, 60, 38), 3, 0, 0, 0),     # closed lids
    (-0.55, 0.0, 0.10, 1.03, 1.20, 1.85, (34, 70, 44), (30, 60, 38), 2, 0, 0, 0),   # lid propped up (pose 1)
    (0.28, 0.35, 0.25, 0.25, 1.15, 1.42, (28, 28, 32), (36, 36, 40), 2, 1, 0, 0),   # bag spilling (pose 1)
    (0.64, 0.0, 0.025, 0.95, 0.48, 0.58, (30, 60, 38), (30, 60, 38), 0, 0, 0, 0),   # front rib
    (0.0, 1.02, 0.30, 0.04, 0.70, 0.80, _PM_STEEL_D, _PM_STEEL_D, 0, 0, 0, 1),      # fork pockets
    (0.0, -1.02, 0.30, 0.04, 0.70, 0.80, _PM_STEEL_D, _PM_STEEL_D, 0, 0, 0, 1),
    (0.50, 0.0, 0.06, 0.88, 0.0, 0.12, _PM_RUBBER, _PM_RUBBER, 0, 0, 0, 0),         # caster pairs
    (-0.50, 0.0, 0.06, 0.88, 0.0, 0.12, _PM_RUBBER, _PM_RUBBER, 0, 0, 0, 0),
]

# 17 K_PHOTO: Danny's framed photo on a stand (3)
PM_PHOTO = [
    (0.0, 0.0, 0.012, 0.09, 0.0, 0.23, (92, 62, 36), (92, 62, 36), 0, 0, 0, 0),     # frame back
    (0.014, 0.0, 0.003, 0.085, 0.005, 0.225, TX_PHOTO, (92, 62, 36), 0, 0, 0, 0),  # the photo
    (-0.04, 0.0, 0.04, 0.01, 0.0, 0.11, (92, 62, 36), (92, 62, 36), 0, 0, 0, 1),    # stand leg
]

# 18 K_PUNCH_CLOCK: wall-mounted time clock + card rack (5)
PM_PUNCH_CLOCK = [
    (0.0, 0.0, 0.08, 0.14, 0.0, 0.30, TX_PUNCH, (176, 170, 150), 0, 0, 0, 0),
    (0.0, 0.0, 0.07, 0.12, 0.30, 0.33, (160, 154, 136), (170, 164, 146), 0, 0, 0, 1),   # top cap
    (0.02, 0.29, 0.04, 0.10, -0.10, 0.30, (110, 110, 104), (110, 110, 104), 0, 0, 0, 0),  # card rack
    (0.065, 0.25, 0.005, 0.025, 0.10, 0.36, _PM_CREAM, _PM_CREAM, 0, 0, 0, 1),     # time cards
    (0.065, 0.32, 0.005, 0.025, 0.12, 0.34, _PM_CREAM, _PM_CREAM, 0, 0, 0, 1),
]

# 19 K_BREAKER: gray panel; pose 1 = door swung open, switches visible (5)
PM_BREAKER = [
    (0.0, 0.0, 0.06, 0.24, 0.0, 0.62, (120, 124, 126), (120, 124, 126), 0, 0, 0, 0),   # box
    (0.065, 0.0, 0.006, 0.22, 0.03, 0.59, TX_BREAKER, (140, 144, 146), 3, 0, 0, 0),   # closed door
    (0.063, 0.0, 0.004, 0.22, 0.03, 0.59, TX_FUSE_OPEN, (40, 42, 42), 2, 0, 0, 0),    # switch rows (pose 1)
    (0.29, -0.23, 0.22, 0.006, 0.03, 0.59, (140, 144, 146), (140, 144, 146), 2, 0, 0, 0),  # door open (pose 1)
    (0.0, 0.0, 0.02, 0.04, 0.62, 1.30, _PM_STEEL_D, _PM_STEEL_D, 0, 0, 0, 1),         # conduit
]

# 20 K_SIGN: hanging OPEN neon; pose 1 = CLOSED (5)
PM_SIGN = [
    (0.0, 0.0, 0.015, 0.40, 0.0, 0.30, (30, 20, 24), (30, 20, 24), 0, 0, 0, 0),       # backing board
    (0.018, 0.0, 0.004, 0.38, 0.01, 0.29, TX_OPEN, (30, 20, 24), 3, 0, 0, 2),         # OPEN (glow)
    (0.018, 0.0, 0.004, 0.38, 0.01, 0.29, TX_CLOSED, (40, 70, 130), 2, 0, 0, 0),      # CLOSED (pose 1)
    (0.0, -0.30, 0.004, 0.004, 0.30, 0.60, (80, 80, 80), (80, 80, 80), 0, 0, 0, 1),   # chains
    (0.0, 0.30, 0.004, 0.004, 0.30, 0.60, (80, 80, 80), (80, 80, 80), 0, 0, 0, 1),
]

# kinds 4..20 in DESIGN.md section 5 order
PROP_MODELS = [PM_MOP, PM_BUCKET, PM_COFFEE_MACHINE, PM_CUP, PM_REGISTER, PM_BOX, PM_TRASHCAN, PM_PUMP, PM_MONITOR,
               PM_PHONE, PM_CAR, PM_BAG, PM_DUMPSTER, PM_PHOTO, PM_PUNCH_CLOCK, PM_BREAKER, PM_SIGN]
