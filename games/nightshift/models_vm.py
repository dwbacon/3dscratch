"""First-person viewmodels (hands + held items), kinds 60+ (3D models agent).

Authored in CAMERA SPACE: origin at the eye, x forward, y LEFT, z up, meters
(so the right hand has negative y). VM_MODELS converts them to the common part
format (+y = right) by negating y and the part yaw; the renderer draws a VM kind
as an object at (cam_x, cam_y), obj_z = cam_z, yaw = cam_yaw, after the world,
without the z-buffer and with the horizon at screen y 0 (they do not tilt with
pitch). Any extra offset (bob, reach-in, punch) = move the object's x/y/z.

Projection reminder (75 deg FOV, 480x360): screen y = 312 * z / x, screen x =
-312 * y / x; the bottom edge is z/x = -0.577, the side edges |y/x| = 0.77.
Rest poses sit at z/x ~ -0.3 .. -0.55 so they occupy the lower part of the view.
"""

from models_tex import *

_MV_SLEEVE = (36, 44, 72)          # navy work jacket
_MV_SLEEVE_T = (44, 52, 82)
_MV_CUFF = (26, 30, 48)
_MV_SKIN = (214, 170, 132)
_MV_SKIN_D = (180, 136, 104)
_MV_WOOD = (150, 108, 64)

# 60 K_VM_REACH: right hand, fingers slightly open, reaching forward (9)
_MV_REACH = [
    (0.22, -0.21, 0.10, 0.05, -0.36, -0.26, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 10, 0),   # forearm (rear)
    (0.36, -0.185, 0.07, 0.048, -0.30, -0.215, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 10, 0),
    (0.44, -0.17, 0.02, 0.052, -0.28, -0.205, _MV_CUFF, _MV_CUFF, 0, 0, 10, 0),       # cuff
    (0.50, -0.158, 0.045, 0.045, -0.255, -0.205, _MV_SKIN, _MV_SKIN, 0, 0, 8, 0),      # palm
    (0.57, -0.185, 0.03, 0.008, -0.245, -0.222, _MV_SKIN_D, _MV_SKIN, 0, 0, -8, 0),     # fingers, spread
    (0.575, -0.165, 0.032, 0.008, -0.243, -0.22, _MV_SKIN_D, _MV_SKIN, 0, 0, 0, 0),
    (0.575, -0.145, 0.031, 0.008, -0.243, -0.22, _MV_SKIN_D, _MV_SKIN, 0, 0, 6, 0),
    (0.565, -0.126, 0.026, 0.008, -0.245, -0.223, _MV_SKIN_D, _MV_SKIN, 0, 0, 14, 0),
    (0.525, -0.112, 0.028, 0.012, -0.255, -0.228, _MV_SKIN, _MV_SKIN, 0, 0, 40, 0),    # thumb
]

# 61 K_VM_MOP: both hands on the handle, handle diagonal from center-left down to the
# mop head at the bottom right (8 stair-stepped segments read as a diagonal) (13)
_MV_MOP = [
    (0.55 + 0.013 * k, 0.10 - 0.05 * k, 0.015, 0.028, -0.065 - 0.044 * k, -0.008 - 0.044 * k,
     _MV_WOOD, (170, 128, 84), 0, 0, 0, 0) for k in range(8)
] + [
    (0.67, -0.31, 0.08, 0.13, -0.42, -0.36, (206, 202, 186), (192, 188, 172), 0, 1, 15, 0),   # strands
    (0.54, 0.05, 0.035, 0.04, -0.105, -0.05, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),         # left hand (upper)
    (0.45, 0.095, 0.09, 0.04, -0.11, -0.05, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, -24, 0), # left forearm
    (0.60, -0.15, 0.035, 0.04, -0.265, -0.205, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),       # right hand (lower)
    (0.50, -0.20, 0.10, 0.044, -0.27, -0.20, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 25, 0),  # right forearm
]

# 62 K_VM_CUP: paper cup with lid in the right hand (8)
_MV_CUP = [
    (0.26, -0.21, 0.10, 0.05, -0.32, -0.22, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 15, 0),   # forearm
    (0.35, -0.19, 0.02, 0.052, -0.27, -0.19, _MV_CUFF, _MV_CUFF, 0, 0, 15, 0),        # cuff
    (0.40, -0.175, 0.045, 0.03, -0.235, -0.15, _MV_SKIN_D, _MV_SKIN, 0, 0, 0, 0),     # palm on the right of the cup
    (0.40, -0.14, 0.037, 0.037, -0.25, -0.12, TX_CUP, (60, 36, 24), 0, 1, 0, 4),      # cup
    (0.40, -0.14, 0.041, 0.041, -0.12, -0.105, (120, 80, 50), (120, 80, 50), 0, 1, 0, 0),   # lid
    (0.43, -0.14, 0.012, 0.012, -0.105, -0.097, (100, 66, 40), (100, 66, 40), 0, 0, 0, 0),  # sip tab
    (0.441, -0.15, 0.008, 0.03, -0.215, -0.17, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),       # fingers around the front
    (0.415, -0.103, 0.02, 0.01, -0.20, -0.16, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),        # thumb (left side)
]

# 63 K_VM_BOX: stock box carried with both hands (8)
_MV_BOX = [
    (0.52, 0.0, 0.18, 0.20, -0.36, -0.08, TX_BOX, (150, 112, 66), 0, 0, 180, 4),      # box (label toward you)
    (0.52, 0.0, 0.18, 0.03, -0.08, -0.075, (196, 172, 118), (196, 172, 118), 0, 0, 0, 0),  # tape
    (0.47, 0.215, 0.05, 0.018, -0.26, -0.17, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),         # hands on the sides
    (0.47, -0.215, 0.05, 0.018, -0.26, -0.17, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),
    (0.32, 0.235, 0.11, 0.05, -0.34, -0.24, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 0, 0),    # forearms
    (0.32, -0.235, 0.11, 0.05, -0.34, -0.24, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 0, 0),
    (0.47, 0.19, 0.03, 0.02, -0.085, -0.07, _MV_SKIN_D, _MV_SKIN, 0, 0, 0, 1),        # fingertips over the top edge
    (0.47, -0.19, 0.03, 0.02, -0.085, -0.07, _MV_SKIN_D, _MV_SKIN, 0, 0, 0, 1),
]

# 64 K_VM_BAG: trash bag lifted in the right hand (7)
_MV_BAG = [
    (0.30, -0.25, 0.11, 0.05, -0.24, -0.13, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 12, 0),   # forearm
    (0.40, -0.225, 0.02, 0.052, -0.19, -0.115, _MV_CUFF, _MV_CUFF, 0, 0, 12, 0),
    (0.45, -0.21, 0.045, 0.042, -0.15, -0.085, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),       # fist around the knot
    (0.455, -0.21, 0.03, 0.04, -0.20, -0.15, (40, 40, 44), (40, 40, 44), 0, 0, 0, 0),  # knot
    (0.50, -0.23, 0.07, 0.07, -0.28, -0.20, (30, 30, 34), (36, 36, 40), 0, 1, 0, 0),   # gathered neck
    (0.58, -0.25, 0.15, 0.15, -0.60, -0.26, TX_BAG, (34, 34, 38), 0, 1, 0, 4),        # bag body
    (0.60, -0.22, 0.14, 0.15, -0.55, -0.30, (28, 28, 32), (34, 34, 38), 0, 1, 22, 0),  # lumpy hull
]

# 65 K_VM_FLASHLIGHT: right hand, lens forward (7)
_MV_FLASHLIGHT = [
    (0.25, -0.18, 0.10, 0.05, -0.28, -0.18, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 12, 0),
    (0.34, -0.16, 0.02, 0.052, -0.23, -0.155, _MV_CUFF, _MV_CUFF, 0, 0, 12, 0),
    (0.45, -0.13, 0.12, 0.022, -0.19, -0.15, (30, 30, 34), (44, 44, 50), 0, 0, 0, 0),   # barrel
    (0.40, -0.13, 0.05, 0.04, -0.205, -0.137, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),         # grip hand
    (0.58, -0.13, 0.03, 0.035, -0.205, -0.135, (40, 40, 46), (56, 56, 62), 0, 1, 0, 0),  # head
    (0.611, -0.13, 0.003, 0.03, -0.2, -0.14, (250, 244, 210), (250, 244, 210), 0, 1, 0, 2),  # lens (glow)
    (0.43, -0.10, 0.025, 0.01, -0.185, -0.155, _MV_SKIN, _MV_SKIN, 0, 0, 0, 1),         # thumb on the switch
]

# 66 K_VM_PHOTO: Danny's small frame held up with both hands (8)
_MV_PHOTO = [
    (0.40, 0.0, 0.008, 0.085, -0.17, 0.01, (92, 62, 36), (92, 62, 36), 0, 0, 0, 0),    # frame
    (0.391, 0.0, 0.002, 0.07, -0.155, -0.005, TX_PHOTO, (92, 62, 36), 0, 0, 180, 0),  # photo, facing you
    (0.41, 0.095, 0.03, 0.02, -0.14, -0.06, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),          # hands
    (0.41, -0.095, 0.03, 0.02, -0.14, -0.06, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),
    (0.29, 0.15, 0.11, 0.05, -0.28, -0.15, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, -25, 0),   # forearms
    (0.29, -0.15, 0.11, 0.05, -0.28, -0.15, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 25, 0),
    (0.385, 0.077, 0.006, 0.012, -0.12, -0.09, _MV_SKIN_D, _MV_SKIN, 0, 0, 0, 1),     # thumbs on the glass
    (0.385, -0.077, 0.006, 0.012, -0.12, -0.09, _MV_SKIN_D, _MV_SKIN, 0, 0, 0, 1),
]

# 67 K_VM_BUCKET: wheeled bucket pulled by the wringer grip, low right (7)
_MV_BUCKET = [
    (0.31, -0.30, 0.11, 0.05, -0.28, -0.18, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 0, 0),
    (0.41, -0.30, 0.02, 0.052, -0.23, -0.15, _MV_CUFF, _MV_CUFF, 0, 0, 0, 0),
    (0.47, -0.30, 0.045, 0.045, -0.20, -0.125, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),       # hand on the grip
    (0.48, -0.30, 0.03, 0.10, -0.18, -0.145, (26, 26, 30), (26, 26, 30), 0, 0, 0, 0), # grip bar
    (0.53, -0.30, 0.06, 0.15, -0.25, -0.17, (96, 100, 106), (150, 154, 158), 0, 0, 0, 0),  # wringer
    (0.70, -0.30, 0.18, 0.16, -0.50, -0.25, (224, 188, 40), (60, 90, 160), 0, 1, 0, 0),   # bucket, water top
    (0.88, -0.30, 0.02, 0.09, -0.29, -0.25, (180, 148, 26), (180, 148, 26), 0, 0, 0, 1),  # spout
]

# 68 K_VM_FIST: right fist forward for a punch (6)
_MV_FIST = [
    (0.18, -0.12, 0.10, 0.05, -0.30, -0.20, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 8, 0),
    (0.32, -0.10, 0.07, 0.048, -0.245, -0.16, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 8, 0),
    (0.40, -0.09, 0.02, 0.052, -0.23, -0.15, _MV_CUFF, _MV_CUFF, 0, 0, 8, 0),
    (0.46, -0.085, 0.045, 0.05, -0.215, -0.135, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),      # fist
    (0.506, -0.085, 0.006, 0.048, -0.20, -0.15, _MV_SKIN_D, _MV_SKIN_D, 0, 0, 0, 0),  # knuckles
    (0.49, -0.055, 0.02, 0.03, -0.21, -0.19, _MV_SKIN, _MV_SKIN, 0, 0, 0, 1),         # thumb across
]

_MV_ALL = [_MV_REACH, _MV_MOP, _MV_CUP, _MV_BOX, _MV_BAG, _MV_FLASHLIGHT, _MV_PHOTO, _MV_BUCKET, _MV_FIST]
VM_MODELS = [[(p[0], -p[1], p[2], p[3], p[4], p[5], p[6], p[7], p[8], p[9], -p[10], p[11]) for p in m]
             for m in _MV_ALL]
VM_FIRST_KIND = 60
K_VM_REACH = 60
K_VM_MOP = 61
K_VM_CUP = 62
K_VM_BOX = 63
K_VM_BAG = 64
K_VM_FLASHLIGHT = 65
K_VM_PHOTO = 66
K_VM_BUCKET = 67
K_VM_FIST = 68
# held item name (DESIGN `held`) -> viewmodel kind; "" -> K_VM_REACH only while reaching
VM_HELD_NAMES = ["mop", "cup", "box", "bag", "flashlight", "photo", "bucket"]
VM_HELD_KINDS = [61, 62, 63, 64, 65, 66, 67]

# ---- animation rig parts (kinds 149-153, slotted into models_round3's free 149-159) ----------
# Hands are drawn at the grip point (origin = where the pole passes through the fist), in
# the same camera-style frame (x forward, y LEFT, z up); sleeves are pen capsules (engine).
_RG_KN = (196, 152, 116)
_RIG_FIST_R = [
    (-0.004, -0.014, 0.026, 0.024, -0.036, 0.032, _MV_SKIN_D, _MV_SKIN, 0, 1, 0, 0),      # back of the hand
    (0.02, 0.002, 0.012, 0.033, -0.034, 0.027, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),         # fingers round the front
    (0.033, 0.003, 0.003, 0.031, -0.024, 0.018, _RG_KN, _RG_KN, 0, 0, 0, 0),            # knuckle creases
    (0.008, 0.024, 0.018, 0.011, 0.018, 0.04, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),          # thumb over the top
]
_RIG_FIST_L = [(p[0], -p[1]) + p[2:] for p in _RIG_FIST_R]
# mop head lying on the floor (object frame: x forward, y left before conversion; z from the floor)
_RIG_MOPHEAD = [
    (0.0, 0.0, 0.13, 0.21, 0.0, 0.045, (196, 192, 174), (210, 206, 188), 0, 0, 0, 0),   # strands mass
    (0.115, -0.13, 0.04, 0.05, 0.0, 0.035, (182, 178, 160), (204, 200, 182), 0, 1, 0, 0),   # shaggy edge clumps
    (0.125, 0.0, 0.04, 0.06, 0.0, 0.03, (182, 178, 160), (204, 200, 182), 0, 1, 0, 0),
    (0.115, 0.13, 0.04, 0.05, 0.0, 0.035, (182, 178, 160), (204, 200, 182), 0, 1, 0, 0),
    (0.0, 0.0, 0.035, 0.13, 0.045, 0.075, (96, 100, 106), (150, 154, 158), 0, 0, 0, 0),   # clamp
    (0.0, 0.0, 0.022, 0.022, 0.075, 0.13, (60, 64, 70), (96, 100, 106), 0, 1, 0, 0),     # socket
]
_RIG_BROOMHEAD = [
    (0.0, 0.0, 0.045, 0.18, 0.0, 0.075, (196, 170, 110), (196, 170, 110), 0, 0, 0, 0),   # bristles
    (0.0, 0.0, 0.05, 0.185, 0.0, 0.016, (150, 124, 74), (150, 124, 74), 0, 0, 0, 0),     # worn tips
    (0.0, 0.0, 0.035, 0.17, 0.075, 0.12, (180, 40, 36), (200, 56, 50), 0, 0, 0, 0),      # block
    (0.0, 0.0, 0.016, 0.016, 0.12, 0.16, (60, 64, 70), (96, 100, 106), 0, 1, 0, 0),      # socket
]
# window squeegee in the right hand, blade up (camera space like 60-68)
_RIG_SQUEEGEE = [
    (0.26, -0.21, 0.10, 0.05, -0.32, -0.22, _MV_SLEEVE, _MV_SLEEVE_T, 0, 1, 15, 0),     # forearm
    (0.35, -0.19, 0.02, 0.052, -0.27, -0.19, _MV_CUFF, _MV_CUFF, 0, 0, 15, 0),
    (0.40, -0.17, 0.04, 0.036, -0.235, -0.165, _MV_SKIN, _MV_SKIN, 0, 0, 0, 0),         # fist
    (0.41, -0.16, 0.013, 0.013, -0.17, -0.06, (30, 30, 34), (44, 44, 50), 0, 1, 0, 0),   # handle up
    (0.415, -0.16, 0.014, 0.15, -0.065, -0.035, (150, 154, 158), (176, 178, 180), 0, 0, 0, 0),   # blade holder
    (0.432, -0.16, 0.004, 0.155, -0.07, -0.03, (26, 26, 30), (26, 26, 30), 0, 0, 0, 0),  # rubber edge
    (0.43, -0.135, 0.022, 0.01, -0.21, -0.18, _MV_SKIN_D, _MV_SKIN, 0, 0, 0, 1),        # thumb
]
K_RIG_FIST_R = 149
K_RIG_FIST_L = 150
K_RIG_MOPHEAD = 151
K_RIG_BROOMHEAD = 152
K_VM_SQUEEGEE = 153
RIG_FIRST_KIND = 149
_RIG_VM = [[(p[0], -p[1], p[2], p[3], p[4], p[5], p[6], p[7], p[8], p[9], -p[10], p[11]) for p in m]
           for m in [_RIG_FIST_R, _RIG_FIST_L, _RIG_MOPHEAD, _RIG_BROOMHEAD, _RIG_SQUEEGEE]]
RIG_MODELS = _RIG_VM
# pen colors for capsules / mist (palette indices: models.py RIG_PAL): sleeve, sleeve lit,
# mop wood, wood lit, broom stick, broom lit, mist, plunger stick
RIG_PAL_RGB = [_MV_SLEEVE, _MV_SLEEVE_T, _MV_WOOD, (170, 128, 84), (180, 40, 36), (200, 56, 50), (232, 230, 222),
               (176, 178, 180)]
