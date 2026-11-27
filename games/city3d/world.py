"""World data for the 3D city. Everything here is computed by the compiler.

No blocks are generated for this module: UPPER_CASE constants become literals
(scalars) or data lists stored in the project (lists). Textures are read from
PNG sprite sheets at compile time and pre-lit (4 sun-facing directions) and
pre-fogged (8 distance levels), so the renderer never does color math.
"""

import math

# --- map -------------------------------------------------------------------
MAP_W = 48                      # square map, MAP_W x MAP_W cells
BLOCK = 8                       # every 8 cells: 2 road + 1 sidewalk + 4 building + 1 sidewalk
CENTER = 24

# Hash of a 2x2 building lot -> pseudo-random int (Knuth multiplicative hash).
# 0 = road / sidewalk / plaza, else building height in stories (taller downtown).
HEIGHT = [
    0 if (x % BLOCK in (0, 1, 2, 7) or y % BLOCK in (0, 1, 2, 7) or x >= MAP_W - 2 or y >= MAP_W - 2) else
    (0 if (((x // BLOCK) * 7 + (y // BLOCK) * 13) % 13 == 4 and abs(x - CENTER) + abs(y - CENTER) > 14) else
     2 + ((((x // 2) * 7919 + (y // 2) * 104729) * 2654435761) >> 7) % (3 + max(0, 15 - (abs(x - CENTER) + abs(y - CENTER)) // 2)))
    for y in range(MAP_W) for x in range(MAP_W)
]

# Facade style per lot: glass + dark towers downtown, mixed further out, shops on low buildings.
STYLE = [
    (3 if ((((x // 2) * 31 + (y // 2) * 17) * 2654435761 >> 9) % 3 == 0) else 1) if abs(x - CENTER) + abs(y - CENTER) < 14 else
    (5 if ((((x // 2) * 13 + (y // 2) * 7) * 2654435761 >> 9) % 5 == 0) else (0, 2, 4, 0, 4, 2)[((((x // 2) * 3 + (y // 2) * 11) * 2654435761) >> 11) % 6])
    for y in range(MAP_W) for x in range(MAP_W)
]

# Style used above the ground floor (shops get apartments on top).
UPPER_STYLE = [0, 1, 2, 3, 4, 4]

# --- textures ---------------------------------------------------------------
TEX = 32                        # texture size (TEX x TEX)
TEXELS = TEX * TEX
N_WALLS = 6
N_SPRITES = 6
SHADES = 8                      # fog levels
FOG_R, FOG_G, FOG_B = 176, 194, 214
LIGHT = [100, 64, 86, 74]       # % brightness of east, west, south, north faces (sun in the east)

WALLS = sprite_sheet("assets/walls.png", TEX, TEX)
SPRITES = sprite_sheet("assets/sprites.png", TEX, TEX)

# WALL_SHADED[((face * SHADES + fog) * N_WALLS + style) * TEXELS + row * TEX + col]
WALL_SHADED = [
    ((((c >> 16) & 255) * LIGHT[f] // 100 * (SHADES - s) + FOG_R * s) // SHADES << 16)
    | ((((c >> 8) & 255) * LIGHT[f] // 100 * (SHADES - s) + FOG_G * s) // SHADES << 8)
    | (((c & 255) * LIGHT[f] // 100 * (SHADES - s) + FOG_B * s) // SHADES)
    for f in range(4) for s in range(SHADES) for c in WALLS
]

# Billboards get fog only; -1 stays -1 (transparent).
SPRITE_SHADED = [
    -1 if c < 0 else
    ((((c >> 16) & 255) * (SHADES - s) + FOG_R * s) // SHADES << 16)
    | ((((c >> 8) & 255) * (SHADES - s) + FOG_G * s) // SHADES << 8)
    | (((c & 255) * (SHADES - s) + FOG_B * s) // SHADES)
    for s in range(SHADES) for c in SPRITES
]

# Sky gradient (zenith to horizon haze) and ground (asphalt, darker toward the viewer).
SKY_BANDS = 18
SKY = [rgb(58 + i * 7, 112 + i * 9 // 2, 196 + i) for i in range(SKY_BANDS)]
GROUND_BANDS = 12
GROUND = [rgb(134 - i * 6, 134 - i * 6, 140 - i * 6) for i in range(GROUND_BANDS)]
SUN_AZIMUTH = 20                # degrees; the sun hangs over the east end of town
SHADOW = 0x58101418             # ARGB: translucent dark (alpha 0x58)
LANE = 0xE8DFA8
CURB = 0xC9CCD2

# --- camera -----------------------------------------------------------------
COLS = 160                      # rendered columns
COL_W = 3                       # pixels per column (COLS * COL_W = 480)
FOV_PLANE = 0.66                # camera plane length (~66 degree FOV)
PROJ = 240 / FOV_PLANE          # pixels per world unit at distance 1
HORIZON = 0
CAM_Z = 0.45                    # eye height in stories
MAX_STEPS = 40                  # DDA steps per ray
FOG_DIST = 3.6                  # world units per fog level
NEAR = 0.15
MARK_RANGE = 14                 # draw road markings this far away
FAR = 99999

# --- billboards -------------------------------------------------------------
# world height of each sprite type: tree, lamp, car x3, person
SPRITE_HEIGHT = [1.25, 1.4, 0.48, 0.48, 0.48, 0.62]
