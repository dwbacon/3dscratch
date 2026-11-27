"""World data for OPEN CITY. Everything here is computed by the compiler.

UPPER_CASE constants become literals (numbers) or data lists stored in the
project (lists): no blocks. Wall textures come from a PNG sprite sheet and are
pre-lit (4 wall directions) and pre-fogged, so the renderer never does
per-pixel color math at runtime.

Layout: a 96x96 cell world. The city fills the middle 48x48 on rolling hills;
outside it the land climbs through meadows and rock to snowy mountains that
the renderer draws out to ~110 units away. Units: 1 cell = 1 story high.
"""

import math

# --- map ---------------------------------------------------------------------
W = 96                          # world is W x W cells
CITY0 = 24                      # city occupies [CITY0, CITY1)
CITY1 = 72
BLOCK = 8                       # 2 road + 1 sidewalk + 4 building + 1 sidewalk
MID = 48

ROAD = 0                        # ground kinds
WALK = 1
GRASS = 2
ROCK = 3
SNOW = 4
ROOF = 5
N_KINDS = 6

# Terrain elevation in stories: gentle hills in town, mountains outside.
ELEV = [
    round(0.9 * (1 + math.sin(x * 0.17 + 1.3)) * (1 + math.cos(y * 0.13 + 0.4)) / 2
          + (0 if (CITY0 <= x < CITY1 and CITY0 <= y < CITY1) else
             min(16, (max(CITY0 - x, x - CITY1 + 1, CITY0 - y, y - CITY1 + 1) / 3.2) ** 1.55
                 * (0.65 + 0.35 * math.sin(x * 0.31) * math.cos(y * 0.27)))
             + 0.5 * (1 + math.sin(x * 0.55 + y * 0.21))), 2)
    for y in range(W) for x in range(W)
]

# Building height (stories above the ground) for city lots, 0 elsewhere.
BUILD = [
    0 if not (CITY0 <= x < CITY1 and CITY0 <= y < CITY1) else
    0 if ((x - CITY0) % BLOCK in (0, 1, 2, 7) or (y - CITY0) % BLOCK in (0, 1, 2, 7)) else
    0 if (((x // BLOCK) * 7 + (y // BLOCK) * 13) % 11 == 4 and abs(x - MID) + abs(y - MID) > 12) else
    2 + ((((x // 2) * 7919 + (y // 2) * 104729) * 2654435761) >> 7) % (3 + max(0, 15 - (abs(x - MID) + abs(y - MID)) // 2))
    for y in range(W) for x in range(W)
]

TOP = [ELEV[i] + BUILD[i] for i in range(W * W)]

KIND = [
    (ROOF if BUILD[y * W + x] > 0 else
     ROAD if ((x - CITY0) % BLOCK in (0, 1) or (y - CITY0) % BLOCK in (0, 1)) else
     WALK if ((x - CITY0) % BLOCK in (2, 7) or (y - CITY0) % BLOCK in (2, 7)) else GRASS)
    if (CITY0 <= x < CITY1 and CITY0 <= y < CITY1) else
    (GRASS if ELEV[y * W + x] < 5 else ROCK if ELEV[y * W + x] < 10.5 else SNOW)
    for y in range(W) for x in range(W)
]

# Facade style per lot: glass + dark towers downtown, mixed further out.
STYLE = [
    (3 if ((((x // 2) * 31 + (y // 2) * 17) * 2654435761 >> 9) % 3 == 0) else 1) if abs(x - MID) + abs(y - MID) < 14 else
    (5 if ((((x // 2) * 13 + (y // 2) * 7) * 2654435761 >> 9) % 5 == 0) else
     (0, 2, 4, 0, 4, 2)[((((x // 2) * 3 + (y // 2) * 11) * 2654435761) >> 11) % 6])
    for y in range(W) for x in range(W)
]
UPPER_STYLE = [0, 1, 2, 3, 4, 4]      # shops get apartments above them

# Coarse 4x4 grid for long-distance rendering: max height + a color class.
C = 4
CW = W // C
COARSE_TOP = [max(TOP[(cy * C + j) * W + cx * C + i] for j in range(C) for i in range(C))
              for cy in range(CW) for cx in range(CW)]
COARSE_CLASS = [   # 0..5 facade style, 6 + kind for bare ground
    (STYLE[(cy * C + 3) * W + cx * C + 3]
     if max(BUILD[(cy * C + j) * W + cx * C + i] for j in range(C) for i in range(C)) > 0
     else 6 + KIND[(cy * C + 2) * W + cx * C + 2])
    for cy in range(CW) for cx in range(CW)
]
N_CLASSES = 6 + N_KINDS

# --- colors & fog --------------------------------------------------------------------
FOG_R, FOG_G, FOG_B = 176, 194, 214
FOG_LEVELS = 16
FOG_STEP = 6.5                  # world units per fog level (~100 units to full haze)
SHADES = 8                      # fog levels for textured walls (near field)
FOG_DIST = 4.4                  # units per wall fog level
LIGHT = [100, 62, 86, 72]       # % brightness of +x, -x, +y, -y facing surfaces (sun in the east)

KIND_RGB = [(86, 88, 94), (178, 174, 166), (92, 150, 70), (128, 120, 112), (236, 240, 246), (118, 114, 110)]
STYLE_RGB = [(150, 74, 58), (70, 120, 170), (170, 164, 154), (30, 34, 48), (214, 186, 120), (90, 96, 110)]
CLASS_RGB = STYLE_RGB + KIND_RGB

# SURFACE[fog * N_KINDS + kind]: tops of cells (road, sidewalk, grass, rock, snow, roofs)
SURFACE = [
    rgb(round(KIND_RGB[k][0] + (FOG_R - KIND_RGB[k][0]) * min(0.92, f / (FOG_LEVELS - 1))),
        round(KIND_RGB[k][1] + (FOG_G - KIND_RGB[k][1]) * min(0.92, f / (FOG_LEVELS - 1))),
        round(KIND_RGB[k][2] + (FOG_B - KIND_RGB[k][2]) * min(0.92, f / (FOG_LEVELS - 1))))
    for f in range(FOG_LEVELS) for k in range(N_KINDS)
]
# FACE[(light * FOG_LEVELS + fog) * N_CLASSES + cls]: flat sides (terrain steps, distant blocks)
FACE = [
    rgb(round(CLASS_RGB[c][0] * LIGHT[s] / 100 + (FOG_R - CLASS_RGB[c][0] * LIGHT[s] / 100) * min(0.92, f / (FOG_LEVELS - 1))),
        round(CLASS_RGB[c][1] * LIGHT[s] / 100 + (FOG_G - CLASS_RGB[c][1] * LIGHT[s] / 100) * min(0.92, f / (FOG_LEVELS - 1))),
        round(CLASS_RGB[c][2] * LIGHT[s] / 100 + (FOG_B - CLASS_RGB[c][2] * LIGHT[s] / 100) * min(0.92, f / (FOG_LEVELS - 1))))
    for s in range(4) for f in range(FOG_LEVELS) for c in range(N_CLASSES)
]
# FAR_TOP[fog * N_CLASSES + cls]: roofs / ground of distant 4x4 blocks
FAR_TOP = [
    rgb(round(CLASS_RGB[c][0] * 0.85 + (FOG_R - CLASS_RGB[c][0] * 0.85) * min(0.92, f / (FOG_LEVELS - 1))),
        round(CLASS_RGB[c][1] * 0.85 + (FOG_G - CLASS_RGB[c][1] * 0.85) * min(0.92, f / (FOG_LEVELS - 1))),
        round(CLASS_RGB[c][2] * 0.85 + (FOG_B - CLASS_RGB[c][2] * 0.85) * min(0.92, f / (FOG_LEVELS - 1))))
    for f in range(FOG_LEVELS) for c in range(N_CLASSES)
]

# --- wall textures -----------------------------------------------------------------
TEX = 32
TEXELS = TEX * TEX
N_WALLS = 6
WALLS = sprite_sheet("assets/walls.png", TEX, TEX)
# WALL_SHADED[((light * SHADES + fog) * N_WALLS + style) * TEXELS + row * TEX + col]
WALL_SHADED = [
    rgb(round(((c >> 16) & 255) * LIGHT[f] / 100 + (FOG_R - ((c >> 16) & 255) * LIGHT[f] / 100) * min(0.92, s * FOG_DIST / (FOG_STEP * (FOG_LEVELS - 1)))),
        round(((c >> 8) & 255) * LIGHT[f] / 100 + (FOG_G - ((c >> 8) & 255) * LIGHT[f] / 100) * min(0.92, s * FOG_DIST / (FOG_STEP * (FOG_LEVELS - 1)))),
        round((c & 255) * LIGHT[f] / 100 + (FOG_B - (c & 255) * LIGHT[f] / 100) * min(0.92, s * FOG_DIST / (FOG_STEP * (FOG_LEVELS - 1)))))
    for f in range(4) for s in range(SHADES) for c in WALLS
]

# --- 3D models: every entity is a few oriented boxes ---------------------------------
# Palette for model parts; shaded into PART[(light * FOG_LEVELS + fog) * N_PAL + p].
PAL_RGB = [
    (205, 44, 44), (44, 92, 205), (232, 200, 44),      # 0-2 car bodies
    (24, 26, 30), (120, 160, 190), (255, 240, 170),    # 3 tires, 4 glass, 5 headlight
    (220, 40, 40), (60, 64, 72),                       # 6 tail light, 7 dark pants
    (44, 120, 196), (40, 160, 90), (200, 60, 60),      # 8-10 shirts (hero, ped A, ped B)
    (226, 182, 142), (60, 40, 30), (200, 170, 90),     # 11 skin, 12 dark hair, 13 blond hair
    (92, 62, 36), (46, 120, 52), (70, 74, 80),         # 14 trunk, 15 leaves, 16 lamp metal
    (255, 244, 180), (46, 160, 70), (42, 48, 86),      # 17 lamp light, 18 cash, 19 jeans
    (90, 255, 140),                                    # 20 job beacon
]
N_PAL = len(PAL_RGB)
PART = [
    rgb(round(PAL_RGB[p][0] * LIGHT[s] / 100 + (FOG_R - PAL_RGB[p][0] * LIGHT[s] / 100) * min(0.92, f / (FOG_LEVELS - 1))),
        round(PAL_RGB[p][1] * LIGHT[s] / 100 + (FOG_G - PAL_RGB[p][1] * LIGHT[s] / 100) * min(0.92, f / (FOG_LEVELS - 1))),
        round(PAL_RGB[p][2] * LIGHT[s] / 100 + (FOG_B - PAL_RGB[p][2] * LIGHT[s] / 100) * min(0.92, f / (FOG_LEVELS - 1))))
    for s in range(4) for f in range(FOG_LEVELS) for p in range(N_PAL)
]
# Top faces are lit a bit brighter than the sunniest side.
TOP_LIGHT = 0                   # use the +x light row for tops

# Boxes, one row per box: model, cx, cy, half_len (local x), half_wid (local y), z0, z1, side color, top color, anim
#   anim: 0 static, 1 swings forward with the walk cycle, -1 swings backward
#   local x points forward (the entity's heading); cy positive = left
_CAR = [
    (0.0, 0.0, 0.86, 0.42, 0.12, 0.42, -1, -1, 0),     # body (color -1 = the car's paint)
    (-0.12, 0.0, 0.46, 0.37, 0.42, 0.70, 4, -1, 0),    # cabin: glass sides, painted roof
    (0.55, 0.41, 0.15, 0.05, 0.0, 0.22, 3, 3, 0),      # wheels
    (0.55, -0.41, 0.15, 0.05, 0.0, 0.22, 3, 3, 0),
    (-0.55, 0.41, 0.15, 0.05, 0.0, 0.22, 3, 3, 0),
    (-0.55, -0.41, 0.15, 0.05, 0.0, 0.22, 3, 3, 0),
    (0.87, 0.27, 0.02, 0.08, 0.27, 0.36, 5, 5, 0),     # headlights
    (0.87, -0.27, 0.02, 0.08, 0.27, 0.36, 5, 5, 0),
    (-0.87, 0.27, 0.02, 0.08, 0.27, 0.36, 6, 6, 0),    # tail lights
    (-0.87, -0.27, 0.02, 0.08, 0.27, 0.36, 6, 6, 0),
]
_PERSON = [
    (0.0, 0.06, 0.05, 0.05, 0.0, 0.27, -2, -2, 1),     # legs (color -2 = the person's pants)
    (0.0, -0.06, 0.05, 0.05, 0.0, 0.27, -2, -2, -1),
    (0.0, 0.0, 0.07, 0.13, 0.27, 0.50, -1, -1, 0),     # torso (color -1 = the person's shirt)
    (0.0, 0.17, 0.04, 0.04, 0.30, 0.49, -1, -1, -1),   # arms
    (0.0, -0.17, 0.04, 0.04, 0.30, 0.49, -1, -1, 1),
    (0.0, 0.0, 0.06, 0.06, 0.50, 0.63, 11, -3, 0),     # head (top = hair)
]
_TREE = [
    (0.0, 0.0, 0.06, 0.06, 0.0, 0.55, 14, 14, 0),
    (0.0, 0.0, 0.34, 0.34, 0.45, 1.25, 15, 15, 0),
]
_LAMP = [
    (0.0, 0.0, 0.03, 0.03, 0.0, 1.35, 16, 16, 0),
    (0.12, 0.0, 0.16, 0.05, 1.30, 1.36, 16, 16, 0),
    (0.22, 0.0, 0.07, 0.05, 1.25, 1.30, 17, 17, 0),
]
_CASH = [
    (0.0, 0.0, 0.14, 0.09, 0.02, 0.10, 18, 18, 0),
]
_BEACON = [
    (0.0, 0.0, 0.10, 0.10, 0.0, 3.5, 20, 20, 0),
    (0.0, 0.0, 0.35, 0.35, 0.0, 0.04, 20, 20, 0),
]
MODELS = [_TREE, _LAMP, _CASH, _PERSON, _PERSON, _CAR, _BEACON]   # indexed by entity kind
K_TREE = 0
K_LAMP = 1
K_CASH = 2
K_HERO = 3
K_PED = 4
K_CAR = 5
K_BEACON = 6
MODEL_FIRST = [sum(len(MODELS[j]) for j in range(k)) for k in range(len(MODELS))]
MODEL_COUNT = [len(m) for m in MODELS]
MODEL_RADIUS = [0.4, 0.4, 0.2, 0.25, 0.25, 0.95, 0.4]          # bounding radius (for culling)
BOX_CX = [b[0] for m in MODELS for b in m]
BOX_CY = [b[1] for m in MODELS for b in m]
BOX_HL = [b[2] for m in MODELS for b in m]
BOX_HW = [b[3] for m in MODELS for b in m]
BOX_Z0 = [b[4] for m in MODELS for b in m]
BOX_Z1 = [b[5] for m in MODELS for b in m]
BOX_SIDE = [b[6] for m in MODELS for b in m]
BOX_TOP = [b[7] for m in MODELS for b in m]
BOX_ANIM = [b[8] for m in MODELS for b in m]

# --- sky -------------------------------------------------------------------------------
SKY_BANDS = 18
SKY = [rgb(58 + i * 7, 112 + i * 9 // 2, 196 + i) for i in range(SKY_BANDS)]
SUN_AZIMUTH = 20
SHADOW = 0x60101418             # ARGB translucent dark
LANE = 0xE8DFA8

# --- camera -----------------------------------------------------------------------------
COLS = 144                      # rendered columns
COL_W = 480 / COLS
FOV_PLANE = 0.72
PROJ = 240 / FOV_PLANE
NEAR_STEPS = 30                 # fine DDA steps (textured)
FAR_STEPS = 26                  # coarse DDA steps (4x4 blocks, flat shaded)
NEAR = 0.12
FAR = 99999
MIN_FACE = 1.6                  # faces shorter than this (px) merge into the surface run
OCCLUDER = 0.35                 # height steps above this count as occluders for objects
