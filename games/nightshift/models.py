"""All 3D models flattened for the renderer (3D models agent). Zero blocks.

Independent of world.py (import it anywhere, e.g. at the top of world.py).
Decor placements (need CELL / SPOT_*) are in models_place.py.
Format and meaning of every list: MODELS.md.
"""

from models_tex import *
from models_npc import *
from models_props import *
from models_env import *
from models_vm import *
from models_round3 import *

LOD_DIST = 4.0
TEX_DIST = 6.0

# kinds: 0-3 people, 4-20 props, 21-59 env, padding (empty), 60-68 viewmodels, 69-98 more env (ENV2),
# 99-199 round 3 (models_round3.py; 190-197 are viewmodels)
_MA_RAW = (NPC_MODELS + PROP_MODELS + ENV_MODELS + [[]] * (VM_FIRST_KIND - 21 - len(ENV_MODELS)) + VM_MODELS
           + [[]] * (ENV2_FIRST_KIND - VM_FIRST_KIND - len(VM_MODELS)) + ENV2_MODELS
           + [[]] * (ROUND3_FIRST_KIND - ENV2_FIRST_KIND - len(ENV2_MODELS))
           + ROUND3_MODELS[:RIG_FIRST_KIND - ROUND3_FIRST_KIND] + RIG_MODELS
           + ROUND3_MODELS[RIG_FIRST_KIND - ROUND3_FIRST_KIND + len(RIG_MODELS):])
N_KINDS = len(_MA_RAW)
# 9-tuples -> 12-tuples; LOD parts (flag 1) last within each model
_MA_N = [[p + (0, 0, 0) if len(p) == 9 else p for p in m] for m in _MA_RAW]
_MA_M = [[p for p in m if p[11] % 2 == 0] + [p for p in m if p[11] % 2 == 1] for m in _MA_N]
_MA_P = [p for m in _MA_M for p in m]
N_MPARTS = len(_MA_P)

MODEL_COUNT = [len(m) for m in _MA_M]
MODEL_FIRST = [sum(MODEL_COUNT[:k]) for k in range(N_KINDS)]
MODEL_COUNT_FAR = [len([p for p in m if p[11] % 2 == 0]) for m in _MA_M]
_MA_RAD0 = [round(max([0.05] + [math.sqrt((abs(p[0]) + max(p[2], p[3]) + abs(p[8]) * 0.09 * (abs(p[8]) < 2)) ** 2
                                         + (abs(p[1]) + max(p[2], p[3])) ** 2) if p[10] != 0 else
                              math.sqrt((abs(p[0]) + p[2] + abs(p[8]) * 0.09 * (abs(p[8]) < 2)) ** 2
                                        + (abs(p[1]) + p[3]) ** 2) for p in m]), 3) for m in _MA_M]
MODEL_TOP = [round(max([0.0] + [p[5] for p in m]), 3) for m in _MA_M]
# crosshair pick height above obj_z: middle of the model's always-drawn parts (floor-anchored decor -> its real height)
MODEL_PICK_Z = [round((min([9.0] + [p[4] for p in m if p[8] in (0, 3) or abs(p[8]) < 2]) +
                       max([0.0] + [p[5] for p in m if p[8] in (0, 3) or abs(p[8]) < 2])) / 2, 3) if len(m) > 0 else 0.5
                for m in _MA_M]

# collision radius per kind (0 = walk through); people use their own logic if they like
_MA_SOLID = [0.25, 0.25, 0.0, 0.25,                                              # 0-3
             0.0, 0.25, 0.0, 0.0, 0.0, 0.2, 0.25, 0.45, 0.0, 0.0, 1.0, 0.0,      # 4-15
             0.9, 0.0, 0.0, 0.0, 0.0,                                            # 16-20
             0.25, 0.25, 0.25, 0.28,                                             # 21-24 customers
             0.0, 0.3, 0.3, 0.0, 0.0, 0.0, 0.3, 0.25, 0.3, 0.2,                  # 25-34
             0.45, 0.2, 0.3, 0.3, 0.3, 0.0, 0.3, 0.0, 0.3, 0.0, 0.0, 0.25, 0.0, 0.3]   # 35-48
MODEL_SOLID = [_MA_SOLID[k] if k < len(_MA_SOLID) else ENV_SOLID_R[ENV_SOLID_K.index(k)] if k in ENV_SOLID_K else
               R3_SOLID_R[R3_SOLID_K.index(k)] if k in R3_SOLID_K else 0.0 for k in range(N_KINDS)]
_MA_NEAR = [7, 13, 17, 18, 19, 28, 29, 30, 44]                                  # small things: 10 m
# indoor decor is only drawn nearby (the engine does not cull objects behind walls)
_MA_ROOM = [26, 27, 31, 32, 33, 34, 39, 40, 41, 42, 43, 45, 46, 47]            # 12 m
MODEL_DRAW_DIST = [10.0 if k in _MA_NEAR else 25.0 if k == 25 else 12.0 if k in _MA_ROOM else
                   ENV_DRAW_D[ENV_DRAW_K.index(k)] if k in ENV_DRAW_K else
                   R3_DRAW_D[R3_DRAW_K.index(k)] if k in R3_DRAW_K else 40.0 for k in range(N_KINDS)]

# --- per part ----------------------------------------------------------------------------
MP_CX = [round(p[0], 4) for p in _MA_P]
MP_CY = [round(p[1], 4) for p in _MA_P]
MP_HL = [round(p[2], 4) for p in _MA_P]
MP_HW = [round(p[3], 4) for p in _MA_P]
MP_Z0 = [round(p[4], 4) for p in _MA_P]
MP_Z1 = [round(p[5], 4) for p in _MA_P]
# people walk with obj_anim up to ~2.6 (npc.py: stride matched to speed, no foot sliding); their arms
# (parts above ~36 % of the height) swing at 55 % of that so hands don't fly (REALISM)
_MA_PERSON = [0, 1, 3, 21, 22, 23, 24, 137, 140, 141, 142, 143, 144, 145, 146]
_MA_PK = [k for k in range(N_KINDS) for p in _MA_M[k]]
_MA_ARMF = [0.55 if (_MA_PK[i] in _MA_PERSON and _MA_P[i][4] >= 0.36 * MODEL_TOP[_MA_PK[i]]) else 1
            for i in range(N_MPARTS)]
MODEL_RADIUS = [round(_MA_RAD0[k] + 0.17, 3) if k in _MA_PERSON else _MA_RAD0[k] for k in range(N_KINDS)]
MP_SWING = [round(_MA_P[i][8] * 0.09 * _MA_ARMF[i], 4) if abs(_MA_P[i][8]) < 2 else 0 for i in range(N_MPARTS)]
# pose: 1 only obj_pose == 1, 2 only obj_pose != 1, 10 + p only obj_pose == p (engine: pose2 = obj_pose + 10)
MP_POSE = [1 if p[8] == 2 else 2 if p[8] == 3 else p[8] if p[8] >= 10 else 0 for p in _MA_P]
MP_SHAPE = [p[9] for p in _MA_P]
MP_DIAG = [round(math.sqrt((p[2] * p[2] + p[3] * p[3]) / 2), 4) for p in _MA_P]
MP_YAW = [p[10] for p in _MA_P]
MP_ROT = [1 if p[10] != 0 else 0 for p in _MA_P]
MP_COS = [round(math.cos(math.radians(p[10])), 4) for p in _MA_P]
MP_SIN = [round(math.sin(math.radians(p[10])), 4) for p in _MA_P]
MP_GLOW = [(p[11] >> 1) & 1 for p in _MA_P]
MP_TEXALL = [(p[11] >> 2) & 1 for p in _MA_P]

# colors: tuple -> rgb, int < 0 -> slot, int >= 100 -> texture, (tex, base) -> texture + base
_MA_SR = [p[6] for p in _MA_P]
# face parts: their texture is swapped for FACE_TEX[obj_pose] when that is >= 0 (wrong faces)
MP_FACE = [((1 if (len(c) == 2 and c[0] in FACE_TILES) else 0) if str(c)[0] in "([" else (1 if c in FACE_TILES else 0))
           for c in _MA_SR]
_MA_TR = [p[7] for p in _MA_P]
MP_TEX = [(c[0] - 100 if len(c) == 2 else -1) if str(c)[0] in "([" else (c - 100 if c >= 100 else -1) for c in _MA_SR]
_MA_SB = [(c[1] if len(c) == 2 else c) if str(c)[0] in "([" else (TEX_BASE_RGB[c - 100] if c >= 100 else c)
          for c in _MA_SR]
_MA_TB = [(c[1] if len(c) == 2 else c) if str(c)[0] in "([" else (TEX_BASE_RGB[c - 100] if c >= 100 else c)
          for c in _MA_TR]
_MA_VAR = [c[0] * 65536 + c[1] * 256 + c[2] for c in VARIANT_RGB]
_MA_ALL = ([b[0] * 65536 + b[1] * 256 + b[2] for b in _MA_SB + _MA_TB if str(b)[0] in "(["]
           + [t[0] * 65536 + t[1] * 256 + t[2] for t in TEX_BASE_RGB] + TEX_PAL)
MPAL_INT = _MA_VAR + [c for i, c in enumerate(_MA_ALL) if _MA_ALL.index(c) == i and c not in _MA_VAR]
N_MPAL = len(MPAL_INT)
MPAL_R = [c >> 16 for c in MPAL_INT]
MPAL_G = [(c >> 8) & 255 for c in MPAL_INT]
MPAL_B = [c & 255 for c in MPAL_INT]
MPAL_RGB = [[c >> 16, (c >> 8) & 255, c & 255] for c in MPAL_INT]     # compile-time only (nested)
MP_SIDE = [MPAL_INT.index(b[0] * 65536 + b[1] * 256 + b[2]) if str(b)[0] in "([" else b for b in _MA_SB]
RIG_PAL = [MPAL_INT.index(c[0] * 65536 + c[1] * 256 + c[2]) for c in RIG_PAL_RGB]
MP_TOP = [MPAL_INT.index(b[0] * 65536 + b[1] * 256 + b[2]) if str(b)[0] in "([" else b for b in _MA_TB]

# textures: MTEX[tile * 256 + v * 16 + u] = palette index, -1 = transparent (part base color)
_MA_TEXRAW = sprite_sheet("assets/model_tex.png", 16, 16)
MTEX = [MPAL_INT.index(c) if c >= 0 else -1 for c in _MA_TEXRAW]
TEX_BASE_IDX = [MPAL_INT.index(t[0] * 65536 + t[1] * 256 + t[2]) for t in TEX_BASE_RGB]
