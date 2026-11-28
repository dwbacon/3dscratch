"""REALISM models, kinds 132-137 (slots in ROUND3_MODELS). Format: MODELS.md.

Door leaves run along local +y from the hinge (y = 0) to 1.2 m, local x = the door's face
normal; physics.py swings them by obj_yaw. 135 receipt strip, 136 coffee stream.
"""

from models_tex import *

_PH_ALU = (150, 154, 158)
_PH_ALU_D = (96, 100, 104)
_PH_LEAF_GLASS = [
    (0.0, 0.045, 0.03, 0.045, 0.0, 2.1, _PH_ALU_D, _PH_ALU, 0, 0, 0, 0),     # hinge stile
    (0.0, 1.155, 0.03, 0.045, 0.0, 2.1, _PH_ALU_D, _PH_ALU, 0, 0, 0, 0),     # latch stile
    (0.0, 0.6, 0.03, 0.56, 1.98, 2.1, _PH_ALU_D, _PH_ALU, 0, 0, 0, 0),       # top rail
    (0.0, 0.6, 0.03, 0.56, 0.0, 0.24, _PH_ALU_D, _PH_ALU, 0, 0, 0, 0),       # kick rail
    (0.0, 0.6, 0.006, 0.56, 0.24, 1.98, (58, 76, 84), (58, 76, 84), 0, 0, 0, 1),  # tinted glass edge (LOD)
    (0.065, 0.6, 0.014, 0.42, 1.0, 1.05, _PH_ALU, _PH_ALU, 0, 0, 0, 0),      # push bars
    (-0.065, 0.6, 0.014, 0.42, 1.0, 1.05, _PH_ALU, _PH_ALU, 0, 0, 0, 0),
]
_PH_LEAF_WOOD = [
    (0.0, 0.6, 0.022, 0.6, 0.0, 2.05, (TX_DOOR_OAK, (120, 84, 50)), (100, 70, 42), 0, 0, 0, 4),
    (0.05, 1.07, 0.028, 0.07, 0.98, 1.02, _PH_ALU, _PH_ALU, 0, 0, 0, 0),     # lever handles
    (-0.05, 1.07, 0.028, 0.07, 0.98, 1.02, _PH_ALU, _PH_ALU, 0, 0, 0, 0),
]
_PH_LEAF_STEEL = [
    (0.0, 0.6, 0.025, 0.6, 0.0, 2.05, (104, 108, 104), (120, 124, 120), 0, 0, 0, 0),
    (0.06, 0.6, 0.03, 0.46, 0.94, 1.02, (170, 30, 26), (190, 40, 30), 0, 0, 0, 0),   # crash bar (inside)
]
_PH_RECEIPT = [
    (0.0, 0.0, 0.002, 0.03, 0.0, 0.13, (236, 234, 226), (236, 234, 226), 0, 0, 0, 0),
    (0.012, 0.0, 0.012, 0.03, 0.125, 0.132, (226, 224, 216), (236, 234, 226), 0.3, 0, 0, 0),  # curling end
]
_PH_STREAM = [
    (0.0, 0.0, 0.004, 0.004, 0.0, 0.32, (92, 54, 30), (92, 54, 30), 0.04, 0, 0, 0),
    (0.0, 0.0, 0.01, 0.01, -0.012, 0.004, (120, 76, 44), (120, 76, 44), -0.08, 0, 0, 0),   # ripple where it lands
]
PH_MODELS = [_PH_LEAF_GLASS, _PH_LEAF_WOOD, _PH_LEAF_STEEL, _PH_RECEIPT, _PH_STREAM]   # 132-136
