"""People models, kinds 0-3 (3D models agent). Format: MODELS.md.

Part: (cx, cy, hl, hw, z0, z1, side, top, anim, shape, yaw, flags)
  local x = forward (the face), +y = the person's RIGHT, meters, z from the floor.
  shape 1 = 8-sided prism; flags 1 = LOD detail, 2 = glow, 4 = texture on all sides.
  anim: swing factor (x offset = obj_anim * anim * 0.09 m).
Colors: obj_c1 = jacket/top, obj_c2 = pants, obj_c3 = hair / cap; skin (-4) is
VARIANT_RGB[obj_c3 + VARIANT_SKIN], paired with the hair choice.
Left side = -y: left leg swings +1, right leg -1, arms opposite.
"""

from models_tex import *

# Slot values (obj_c1/c2/c3) index this list. Entries 0..5 keep their old meaning
# (tasks: bucket water 0 = blue, 4 = dark). 16..31 are the skin tones paired with
# c3 = 0..15 (slot -4 = obj_c3 + VARIANT_SKIN).
VARIANT_RGB = [
    (60, 90, 160),      # 0 blue (jacket, car paint, water)
    (160, 60, 60),      # 1 red
    (60, 140, 80),      # 2 green
    (200, 180, 140),    # 3 tan / khaki
    (40, 40, 46),       # 4 near black
    (226, 182, 142),    # 5 light skin (legacy)
    (52, 66, 96),       # 6 denim
    (110, 110, 112),    # 7 gray (hoodie)
    (96, 64, 40),       # 8 brown leather
    (84, 90, 56),       # 9 olive (work jacket)
    (180, 140, 50),     # 10 mustard
    (100, 36, 44),      # 11 maroon
    (58, 40, 28),       # 12 hair: dark brown
    (196, 164, 96),     # 13 hair: blond
    (150, 148, 144),    # 14 hair: gray
    (24, 22, 22),       # 15 hair: black
    # skin tone paired with c3 = 0..15
    (198, 150, 110), (128, 86, 58), (226, 182, 142), (170, 120, 84),
    (92, 62, 44), (226, 182, 142), (232, 196, 170), (170, 120, 84),
    (198, 150, 110), (226, 182, 142), (128, 86, 58), (92, 62, 44),
    (226, 182, 142), (232, 196, 170), (198, 150, 110), (128, 86, 58),
    # 32..36: car paints (round 3; obj_c1 of the car kinds)
    (206, 204, 198), (150, 154, 160), (180, 164, 130), (36, 64, 50), (34, 40, 66),
]
CAR_PAINTS = [32, 33, 34, 35, 36]
VARIANT_SKIN = 16
# good c3 picks: hair 12..15, caps 0, 1, 2, 4, 7, 11 (for K_CUST_CAP the cap is c3)

_MN_SHOE = (34, 30, 28)
_MN_SHOE_T = (46, 42, 38)

# --- K_CUSTOMER: average build, 1.75 m, zip jacket (14 parts) ----------------------
_MN_PERSON = [
    (0.04, -0.10, 0.13, 0.055, 0.0, 0.08, _MN_SHOE, _MN_SHOE_T, 1.2, 0, 0, 1),          # shoes
    (0.04, 0.10, 0.13, 0.055, 0.0, 0.08, _MN_SHOE, _MN_SHOE_T, -1.2, 0, 0, 1),
    (0.0, -0.10, 0.065, 0.065, 0.06, 0.50, -2, -2, 1, 1, 0, 0),                   # lower legs
    (0.0, 0.10, 0.065, 0.065, 0.06, 0.50, -2, -2, -1, 1, 0, 0),
    (0.0, -0.095, 0.08, 0.085, 0.46, 0.92, (TX_JEANS, -2), -2, 0.45, 0, 0, 0),    # upper legs
    (0.0, 0.095, 0.08, 0.085, 0.46, 0.92, (TX_JEANS, -2), -2, -0.45, 0, 0, 0),
    (0.0, 0.0, 0.12, 0.18, 0.88, 1.47, (TX_JACKET, -1), -1, 0, 0, 0, 0),          # torso / jacket
    (0.0, -0.235, 0.055, 0.055, 0.98, 1.46, -1, -1, -1, 1, 0, 0),                   # arms (sleeves)
    (0.0, 0.235, 0.055, 0.055, 0.98, 1.46, -1, -1, 1, 1, 0, 0),
    (0.01, -0.235, 0.045, 0.04, 0.83, 0.98, -4, -4, -1.3, 0, 0, 1),               # hands
    (0.01, 0.235, 0.045, 0.04, 0.83, 0.98, -4, -4, 1.3, 0, 0, 1),
    (0.0, 0.0, 0.105, 0.09, 1.51, 1.73, (TX_FACE_A, -4), -4, 0, 1, 0, 0),         # head (face texture)
    (-0.02, 0.0, 0.105, 0.10, 1.66, 1.77, -3, -3, 0, 1, 0, 0),                    # hair
    (0.0, 0.0, 0.05, 0.05, 1.45, 1.53, -4, -4, 0, 1, 0, 1),                       # neck (LOD)
]

# --- K_RAY: 1.92 m but stooped, long dark coat, beanie, gray beard, gloves (14) -----
_MN_COAT = (34, 32, 30)
_MN_COAT_T = (44, 42, 38)
_MN_GLOVE = (20, 20, 22)
_MN_RAY_SKIN = (186, 160, 140)
_MN_PERSON_RAY = [
    (0.05, -0.11, 0.14, 0.06, 0.0, 0.09, (28, 24, 22), (40, 34, 30), 1.0, 0, 0, 1),   # boots
    (0.05, 0.11, 0.14, 0.06, 0.0, 0.09, (28, 24, 22), (40, 34, 30), -1.0, 0, 0, 0),
    (0.0, -0.11, 0.07, 0.07, 0.07, 0.56, (44, 44, 40), (44, 44, 40), 0.8, 1, 0, 0),   # legs (below the coat)
    (0.0, 0.11, 0.07, 0.07, 0.07, 0.56, (44, 44, 40), (44, 44, 40), -0.8, 1, 0, 0),
    (-0.01, 0.0, 0.16, 0.24, 0.50, 1.04, _MN_COAT, _MN_COAT_T, 0, 1, 0, 0),                # coat skirt to the knees
    (0.02, 0.0, 0.14, 0.22, 1.02, 1.44, (TX_RAY_COAT, _MN_COAT), _MN_COAT_T, 0, 0, 0, 0), # coat chest
    (0.07, 0.0, 0.13, 0.23, 1.42, 1.56, _MN_COAT, _MN_COAT_T, 0, 0, 0, 0),                # hunched shoulders (forward)
    (0.05, -0.30, 0.065, 0.065, 0.92, 1.54, _MN_COAT, _MN_COAT_T, -0.6, 1, 0, 0),         # long arms
    (0.05, 0.30, 0.065, 0.065, 0.92, 1.54, _MN_COAT, _MN_COAT_T, 0.6, 1, 0, 0),
    (0.07, -0.30, 0.05, 0.045, 0.72, 0.93, _MN_GLOVE, _MN_GLOVE, -0.9, 0, 0, 1),           # gloved hands, low
    (0.07, 0.30, 0.05, 0.045, 0.72, 0.93, _MN_GLOVE, _MN_GLOVE, 0.9, 0, 0, 1),
    (0.16, 0.0, 0.10, 0.09, 1.54, 1.77, (TX_FACE_RAY, _MN_RAY_SKIN), _MN_RAY_SKIN, 0, 1, 0, 0),   # head pushed forward
    (0.14, 0.0, 0.11, 0.10, 1.72, 1.84, (30, 30, 34), (36, 36, 40), 0, 1, 0, 0),     # beanie
    (0.13, 0.0, 0.07, 0.10, 1.48, 1.56, (TX_FACE_RAY, (146, 142, 136)), (146, 142, 136), 0, 1, 0, 1),  # beard / collar
]

# --- K_BODY: a person lying on the floor along local x, head at +x (11) -----------
_MN_PERSON_BODY = [
    (-0.48, -0.10, 0.38, 0.08, 0.0, 0.16, -2, -2, 0, 0, 4, 0),                    # legs
    (-0.48, 0.11, 0.38, 0.08, 0.0, 0.16, -2, -2, 0, 0, -3, 0),
    (-0.90, -0.13, 0.05, 0.055, 0.0, 0.20, _MN_SHOE, _MN_SHOE_T, 0, 0, 4, 1),            # shoes, toes up
    (-0.90, 0.14, 0.05, 0.055, 0.0, 0.20, _MN_SHOE, _MN_SHOE_T, 0, 0, 0, 0),
    (0.22, 0.0, 0.30, 0.20, 0.0, 0.22, -1, -1, 0, 0, 0, 0),                       # torso
    (0.18, -0.27, 0.25, 0.06, 0.0, 0.11, -1, -1, 0, 1, 6, 0),                     # arm along the body
    (0.52, 0.36, 0.25, 0.06, 0.0, 0.11, -1, -1, 0, 1, -48, 0),                    # arm flung out
    (-0.11, -0.30, 0.05, 0.045, 0.0, 0.07, -4, -4, 0, 0, 0, 1),                   # hands
    (0.72, 0.56, 0.05, 0.045, 0.0, 0.07, -4, -4, 0, 0, -48, 1),
    (0.65, -0.03, 0.10, 0.09, 0.0, 0.18, -4, -3, 0, 1, 15, 0),                    # head turned, hair on top
    (0.73, -0.03, 0.05, 0.095, 0.02, 0.17, -3, -3, 0, 1, 15, 1),                  # hair
]

# --- K_COP: 1.82 m, navy uniform, badge, duty belt, peaked cap (14) ---------------
_MN_NAVY = (40, 46, 70)
_MN_NAVY_D = (30, 34, 52)
_MN_COP_SKIN = (200, 156, 120)
_MN_PERSON_COP = [
    (0.04, -0.10, 0.13, 0.055, 0.0, 0.08, (18, 18, 20), (30, 30, 32), 1.2, 0, 0, 1),   # polished shoes
    (0.04, 0.10, 0.13, 0.055, 0.0, 0.08, (18, 18, 20), (30, 30, 32), -1.2, 0, 0, 1),
    (0.0, -0.10, 0.07, 0.07, 0.06, 0.52, _MN_NAVY_D, _MN_NAVY_D, 1, 1, 0, 0),
    (0.0, 0.10, 0.07, 0.07, 0.06, 0.52, _MN_NAVY_D, _MN_NAVY_D, -1, 1, 0, 0),
    (0.0, -0.10, 0.085, 0.09, 0.48, 0.95, _MN_NAVY_D, _MN_NAVY_D, 0.45, 0, 0, 0),
    (0.0, 0.10, 0.085, 0.09, 0.48, 0.95, _MN_NAVY_D, _MN_NAVY_D, -0.45, 0, 0, 0),
    (0.0, 0.0, 0.13, 0.19, 0.98, 1.52, (TX_COP_SHIRT, _MN_NAVY), _MN_NAVY, 0, 0, 0, 0),
    (0.0, 0.0, 0.15, 0.205, 0.90, 1.02, (24, 24, 26), (30, 30, 32), 0, 0, 0, 0),         # duty belt
    (0.0, -0.25, 0.065, 0.065, 1.02, 1.51, _MN_NAVY, _MN_NAVY, -1, 1, 0, 0),
    (0.0, 0.25, 0.065, 0.065, 1.02, 1.51, _MN_NAVY, _MN_NAVY, 1, 1, 0, 0),
    (0.01, -0.25, 0.045, 0.04, 0.87, 1.02, _MN_COP_SKIN, _MN_COP_SKIN, -1.3, 0, 0, 1),
    (0.01, 0.25, 0.045, 0.04, 0.87, 1.02, _MN_COP_SKIN, _MN_COP_SKIN, 1.3, 0, 0, 1),
    (0.0, 0.0, 0.10, 0.09, 1.55, 1.78, (TX_FACE_COP, _MN_COP_SKIN), _MN_COP_SKIN, 0, 1, 0, 0),
    (0.025, 0.0, 0.13, 0.11, 1.74, 1.86, (24, 28, 44), (30, 34, 54), 0, 0, 0, 0),       # peaked cap
]

NPC_MODELS = [_MN_PERSON, _MN_PERSON_RAY, _MN_PERSON_BODY, _MN_PERSON_COP]
