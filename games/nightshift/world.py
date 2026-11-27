"""LAST STOP world data: the gas station map and per-cell geometry.

Everything here is compile-time data (UPPER_CASE): no blocks.
Units are meters; one map cell is CELL = 0.6 m. See DESIGN.md section 3.

Each cell type has
  lo    top of the solid part standing on the floor (0 = open floor)
  hi    bottom of the solid part hanging from above (ceiling / header)
  roof  top of the hanging part, so headers seen from outside have a thickness
  sky   1 = open to the night sky above (no ceiling drawn)
A full wall has lo >= hi.

Map legend (LEGEND order; never reorder: story.py treats types 0..4 as outdoors):
  = road   _ curb/sidewalk   , asphalt (alley/gravel south of row 46)   ; canopy pad   I pump island
  W exterior wall   w interior wall   G window   D front glass doors   d interior door   E back exit
  . store floor   : back room   o office   r restroom   S aisle shelf   C cooler   M coffee counter
  K counter / office desk   R cigarette rack   B stock shelving   X box pallet   # void (unused)
  appended in round 2 (all solid; heights in _TYPES):
  H Ray's storm shed wall   h shed door (padlocked, solid)   F chain-link fence   T woods / treeline
  P propane cage   A air/water machine   Y ATM   Z magazine rack   p restroom stall partition
  L employee lockers   Q water heater   V chemical cage   O filing cabinets

Round-2 constants (renderer + level):
  SPOT_SHED_X/Y            standing spot at Ray's shed door (door face at y = 47 * CELL)
  TY_SHED .. TY_FILING     type ids of the appended cell types
  BANDS / A3_TILE          TILE_BANDS / ACT3_TILE extended with renderer-only tile ids >= N_WALL_TILES
  FACE_G, FACE_R, RUN_*    per-face wall mapping, face = cell * 4 + side (0 east, 1 west, 2 south,
                           3 north face): FACE_G = row of TV4 (4 per-meter variants, -1 = flat),
                           FACE_R = -1 world-aligned 1 m tiles, else a run: RUN_US > 0 tiles per
                           meter from RUN_U0 (decor runs, doors, shed door), < 0 the same but the
                           tile id advances per repeat (the LAST STOP logo)
  TV4                      tile rows; the second half is the act-3 copy (ACT3_TILE applied)
  GLASS_CT                 per cell: glass texture slot for windows / glass doors (GL_TILES)
  FQ / FMC / FMT           floor materials per cell quadrant / per cell / per type (floors.png)
  CM / CMF                 ceiling materials per cell / far (floors.png ceilings, troffer grid)
  DEC_TEX / DEC_AVG_*      8x8 decal textures from decals.png and their average colors
"""

import math
from art import *

CELL = 0.6
MAP = [
    "================================================",
    "================================================",
    "____,,,,,,_____________________________,,,,_____",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    ",,,,,,;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;,,,,,,",
    ",,,,,,;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;,,,,,,",
    ",,,,,,;;;;IIIIII;;;;;;;;;;;;;;;;IIIIII;;;;,,,,,,",
    ",,,,,,;;;;IIIIII;;;;;;;;;;;;;;;;IIIIII;;;;,,,,,,",
    ",,,,,,;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;,,,,,,",
    ",,,,,,;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;,,,,,,",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    "________________________________________PP______",
    ",,WGGGGGGGGGGGGGGGGGGDDDDGGGGGGGGGGGWWWWWWWWWW,,",
    ",,W.................................RRRRRRRRRW,,",
    ",,WMM........................................W,,",
    ",,WMM............................K...........W,,",
    ",,WMM............................K...........W,,",
    ",,WMM...SSSSSSSSSSSSSSSSSSSS.....K...........W,,",
    ",,WMM...SSSSSSSSSSSSSSSSSSSS.....KKKKKKKKKKKKW,,",
    ",,W..........................................W,,",
    ",,W..........................................W,,",
    ",,WZ....SSSSSSSSSSSSSSSSSSSS.................W,,",
    ",,WZ....SSSSSSSSSSSSSSSSSSSS.................W,,",
    ",,W..........................................W,,",
    ",,W..........................................W,,",
    ",,W.....SSSSSSSSSSSSSSSSSSSS.................W,,",
    ",,W.....SSSSSSSSSSSSSSSSSSSS.................W,,",
    ",,W..........................................W,,",
    ",,W..........................................W,,",
    ",,WCCCCCCCCCCCCCCCCCCCCCCCCCCCC..............W,,",
    ",,WwwwwwwwwwwwwwwwwwwwwwwwwwwwwddwwwwwwwwwwwwW,,",
    ",,W::::::::::::::::::::::::::::::wooooooKKKKKW,,",
    ",,W:BBBBBBBBBBBBBBBBB::::::::::::wooooooKKKKKW,,",
    ",,W:BBBBBBBBBBBBBBBBB::::::::::::woooooooooooW,,",
    ",,W:::::::::::::::::::wwwwwwww:::woooooooooooW,,",
    ",,W:::::::::::::::::::wrrrrrrw:::doooooooooooW,,",
    ",,W:BBBBBBBBB::XXX::::drrrrrrw:::doooooooooooW,,",
    ",,W:BBBBBBBBB::XXX::::drrrrrrw:::woooooooooooW,,",
    ",,WL:::::::::::XXX::::wrrrprrw:::woooooooooooW,,",
    ",,WL::::::::::::::::::wrrrprrw:::woooooooooooW,,",
    ",,WL:::::::::VV::::::Qwrrrprrw:::woOOooooooooW,,",
    ",,WWWWWWWEEWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW,,",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    "T,,,,,,,,,,,,,HhhH,,,,,,,,,,,,,,,,,,,,,,,,,,,,,T",
    "T,,,,,,,,,,,,,HHHH,,,,,,,,,,,,,,,,,,,,,,,,,,,,,T",
    "TFFFFFFFFFFFFFHHHHFFFFFFFFFFFFFFFFFFFFFFFFFFFFFT",
    "T,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,T",
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
]
MAP_W = len(MAP[0])
MAP_H = len(MAP)
NC = MAP_W * MAP_H

# cell types, in legend order
LEGEND = "=_,;IWwGDdE.:orSCMKRBX#HhFTPAYZpLQVO"
#            lo     hi    roof  sky  floor rgb          wall rgb            ceiling rgb
_TYPES = [
    (0.0,  99.0, 99.0, 1, (30, 31, 34),   (0, 0, 0),       (0, 0, 0)),        # = road
    (0.12, 99.0, 99.0, 1, (110, 108, 104), (120, 118, 112), (0, 0, 0)),       # _ curb / sidewalk
    (0.0,  99.0, 99.0, 1, (52, 53, 56),   (0, 0, 0),       (0, 0, 0)),        # , asphalt
    (0.0,  4.8,  5.3,  0, (112, 112, 108), (200, 200, 196), (196, 198, 200)), # ; concrete pad under the canopy
    (0.15, 4.8,  5.3,  0, (150, 148, 140), (160, 156, 146), (196, 198, 200)), # I pump island
    (3.8,  0.0,  3.8,  1, (0, 0, 0),      (176, 170, 160), (0, 0, 0)),        # W exterior wall
    (3.3,  0.0,  3.3,  0, (0, 0, 0),      (196, 200, 190), (0, 0, 0)),        # w interior wall
    (0.9,  2.3,  3.8,  0, (0, 0, 0),      (150, 146, 138), (200, 204, 206)),  # G window (sill + header)
    (0.0,  2.1,  3.8,  0, (150, 150, 146), (120, 130, 136), (200, 204, 206)), # D front door frame
    (0.0,  2.1,  3.3,  0, (150, 150, 146), (150, 120, 90),  (200, 204, 206)), # d interior door frame
    (0.0,  2.1,  3.8,  0, (110, 108, 104), (110, 100, 92),  (180, 182, 184)), # E back exit frame
    (0.0,  3.3,  3.8,  0, (206, 204, 196), (0, 0, 0),       (222, 224, 224)), # . store floor
    (0.0,  2.9,  3.8,  0, (128, 126, 122), (0, 0, 0),       (170, 170, 168)), # : back room
    (0.0,  2.9,  3.8,  0, (82, 86, 104),  (0, 0, 0),       (190, 190, 186)),  # o office carpet
    (0.0,  2.7,  3.8,  0, (176, 190, 194), (0, 0, 0),       (210, 214, 216)), # r restroom tile
    (1.8,  3.3,  3.8,  0, (206, 206, 200), (176, 60, 56),   (222, 224, 224)), # S aisle shelf
    (2.1,  3.3,  3.8,  0, (206, 206, 200), (90, 110, 130),  (222, 224, 224)), # C cooler
    (0.95, 3.3,  3.8,  0, (96, 84, 72),   (120, 84, 58),   (222, 224, 224)), # M coffee counter
    (1.0,  3.3,  3.8,  0, (168, 150, 124), (150, 110, 70),  (222, 224, 224)), # K counter / desk
    (1.9,  3.3,  3.8,  0, (206, 206, 200), (60, 60, 70),    (222, 224, 224)), # R cigarette rack
    (2.0,  2.9,  3.8,  0, (128, 126, 122), (90, 96, 104),   (170, 170, 168)), # B stock shelving
    (1.1,  2.9,  3.8,  0, (128, 126, 122), (170, 130, 80),  (170, 170, 168)), # X box pallet
    (9.0,  0.0,  9.0,  1, (0, 0, 0),      (6, 7, 9),       (0, 0, 0)),        # # void (dark)
    (2.4,  0.0,  2.4,  1, (40, 38, 36),   (92, 80, 64),    (0, 0, 0)),        # H shed wall (tar-paper roof)
    (2.4,  0.0,  2.4,  1, (40, 38, 36),   (84, 72, 58),    (0, 0, 0)),        # h shed door (padlocked)
    (1.8,  0.0,  1.8,  1, (70, 74, 72),   (44, 50, 46),    (0, 0, 0)),        # F chain-link fence
    (9.0,  0.0,  9.0,  1, (8, 11, 9),     (12, 16, 13),    (0, 0, 0)),        # T woods / treeline
    (1.4,  99.0, 99.0, 1, (120, 124, 130), (130, 130, 128), (0, 0, 0)),       # P propane cage
    (1.4,  99.0, 99.0, 1, (150, 40, 36),  (160, 44, 40),   (0, 0, 0)),        # A air/water machine
    (1.7,  3.3,  3.8,  0, (60, 64, 70),   (80, 90, 110),   (222, 224, 224)),  # Y ATM
    (1.2,  3.3,  3.8,  0, (96, 84, 70),   (130, 110, 90),  (222, 224, 224)),  # Z magazine rack
    (1.8,  2.7,  3.8,  0, (150, 146, 128), (170, 164, 140), (210, 214, 216)), # p stall partition
    (1.9,  2.9,  3.8,  0, (100, 110, 120), (90, 104, 120), (170, 170, 168)),  # L lockers
    (1.7,  2.9,  3.8,  0, (160, 160, 156), (176, 174, 168), (170, 170, 168)), # Q water heater
    (2.0,  2.9,  3.8,  0, (90, 90, 80),   (110, 110, 96),  (170, 170, 168)),  # V chemical cage
    (1.3,  2.9,  3.8,  0, (120, 124, 128), (130, 128, 120), (190, 190, 186)), # O filing cabinets
]
N_TYPES = len(_TYPES)
TY_ROAD = 0
TY_CURB = 1
TY_ASPHALT = 2
TY_CANOPY = 3
TY_EXT_WALL = 5
TY_INT_WALL = 6
TY_WINDOW = 7
TY_DOOR_FRONT = 8
TY_DOOR_IN = 9
TY_DOOR_EXIT = 10
TY_STORE = 11
TY_BACK = 12
TY_OFFICE = 13
TY_RESTROOM = 14
TY_SHELF = 15
TY_COUNTER = 18
TY_VOID = 22
TY_SHED = 23
TY_SHED_DOOR = 24
TY_FENCE = 25
TY_WOODS = 26
TY_PROPANE = 27
TY_AIR = 28
TY_ATM = 29
TY_MAGAZINES = 30
TY_STALL = 31
TY_LOCKERS = 32
TY_WATER_HEATER = 33
TY_CHEM_CAGE = 34
TY_FILING = 35
_NT0 = 23                       # types covered by art.py's per-type tables; later ones use SUGGEST_*

TYPE = [LEGEND.index(MAP[y][x]) for y in range(MAP_H) for x in range(MAP_W)]
LO = [_TYPES[t][0] for t in TYPE]
HI = [_TYPES[t][1] for t in TYPE]
ROOF = [_TYPES[t][2] for t in TYPE]
SKY = [_TYPES[t][3] for t in TYPE]
SOLID = [1 if _TYPES[t][0] > 0.4 else 0 for t in TYPE]

# --- doors ------------------------------------------------------------------------------
# door ids: 0 front glass doors, 1 sales floor -> back room, 2 office, 3 restroom, 4 back exit
N_DOORS = 5
DOOR_KIND = [0, 1, 1, 1, 2]                 # 0 glass, 1 wood, 2 steel
DOOR_ID = [0 if MAP[y][x] == "D" else 4 if MAP[y][x] == "E" else
           (1 if y == 31 else 2 if x == 33 else 3) if MAP[y][x] == "d" else -1
           for y in range(MAP_H) for x in range(MAP_W)]
DOOR_CELLS = [c for c in range(NC) if DOOR_ID[c] >= 0]
DOOR_X = [sum((c % MAP_W + 0.5) * CELL for c in DOOR_CELLS if DOOR_ID[c] == d) /
          len([c for c in DOOR_CELLS if DOOR_ID[c] == d]) for d in range(N_DOORS)]
DOOR_Y = [sum((c // MAP_W + 0.5) * CELL for c in DOOR_CELLS if DOOR_ID[c] == d) /
          len([c for c in DOOR_CELLS if DOOR_ID[c] == d]) for d in range(N_DOORS)]
DOOR_OPEN_DEFAULT = [1, 1, 1, 1, 0]

# --- light palette ----------------------------------------------------------------------
# Every lit surface color is MATERIAL x PALETTE[L]. L comes from baked per-cell light
# maps, so the renderer only does table lookups. The dark end of the neutral ramp
# drifts to moonlight blue. Entries >= N_LIT are emissive (light fixtures).
_NEUTRAL = [0.012, 0.025, 0.045, 0.07, 0.1, 0.14, 0.19, 0.25, 0.32, 0.41, 0.52, 0.65, 0.8, 0.95, 1.1]
_TINTS = [((1.0, 0.78, 0.5), [0.08, 0.16, 0.3, 0.5, 0.75]),       # warm bulb / lamp
          ((0.7, 0.92, 1.12), [0.12, 0.25, 0.42, 0.65, 0.9]),     # cooler glow
          ((1.0, 0.24, 0.13), [0.04, 0.08, 0.15, 0.25, 0.4]),     # emergency red
          ((1.0, 0.6, 0.26), [0.05, 0.1, 0.2, 0.34, 0.52])]       # sodium alley lamp
_LIT = ([(v * (0.55 + 0.45 * min(1, v / 0.3)), v * (0.68 + 0.32 * min(1, v / 0.3)), v) for v in _NEUTRAL] +
        [(t[0][0] * v, t[0][1] * v, t[0][2] * v) for t in _TINTS for v in t[1]])
N_LIT = len(_LIT)
LIT_R = [p[0] for p in _LIT]
LIT_G = [p[1] for p in _LIT]
LIT_B = [p[2] for p in _LIT]
_EMISSIVE = [(248, 252, 255), (255, 226, 160), (255, 64, 40), (236, 244, 255), (255, 170, 80)]
E_WHITE = N_LIT
E_WARM = N_LIT + 1
E_RED = N_LIT + 2
E_CANOPY = N_LIT + 3
E_SODIUM = N_LIT + 4
NLP = N_LIT + len(_EMISSIVE)
_SQ = [(math.sqrt(p[0]), math.sqrt(p[1]), math.sqrt(p[2])) for p in _LIT]
_FLASH_RGB = (1.0, 0.94, 0.82)
NF = 10                         # flashlight boost levels (0 = none)
DIM = [min((((_SQ[j][0] - math.sqrt(_LIT[i][0] * 0.8)) ** 2 + (_SQ[j][1] - math.sqrt(_LIT[i][1] * 0.8)) ** 2 +
             (_SQ[j][2] - math.sqrt(_LIT[i][2] * 0.8)) ** 2), j) for j in range(N_LIT))[1]
       if i < N_LIT else i for i in range(NLP)]
BOOST = [min((((_SQ[j][0] - math.sqrt(_LIT[i][0] + _FLASH_RGB[0] * f * f / ((NF - 1) * (NF - 1)) * 0.95)) ** 2 +
               (_SQ[j][1] - math.sqrt(_LIT[i][1] + _FLASH_RGB[1] * f * f / ((NF - 1) * (NF - 1)) * 0.95)) ** 2 +
               (_SQ[j][2] - math.sqrt(_LIT[i][2] + _FLASH_RGB[2] * f * f / ((NF - 1) * (NF - 1)) * 0.95)) ** 2), j)
              for j in range(N_LIT))[1] if i < N_LIT else i
         for i in range(NLP) for f in range(NF)]
# seen through glass: GLASSL[NLP + L] = a darker, colder L (GLASSL[L] = L)
GLASSL = list(range(NLP)) + [min((((_SQ[j][0] - math.sqrt(_LIT[i][0] * 0.7)) ** 2 + (_SQ[j][1] - math.sqrt(_LIT[i][1] * 0.75)) ** 2 +
                                   (_SQ[j][2] - math.sqrt(_LIT[i][2] * 0.82)) ** 2), j) for j in range(N_LIT))[1]
                              if i < N_LIT else i for i in range(NLP)]
LUM = [min(1.2, (_LIT[i][0] + _LIT[i][1] + _LIT[i][2]) / 3) if i < N_LIT else 1 for i in range(NLP)]
LUM_R = [min(1.3, _LIT[i][0]) if i < N_LIT else 1 for i in range(NLP)]
LUM_G = [min(1.3, _LIT[i][1]) if i < N_LIT else 1 for i in range(NLP)]
LUM_B = [min(1.3, _LIT[i][2]) if i < N_LIT else 1 for i in range(NLP)]

# --- light sources (cell coordinates; z in meters) --------------------------------------
# (x, y, z, r, g, b, radius m, range m, group, cone exponent: floor light ~ cos^p)
#   groups: 0 store troffers, 1 canopy, 2 back room bulbs, 3 office + restroom ceiling,
#           4 cooler glow, 5 alley sodium lamp, 6 office desk lamp, 7 emergency lights,
#           8 night-sky glow through the front windows (always)
# round 3: one county sodium street lamp on the far verge of Route 9 (group 8: never goes out)
STREET_LAMP_X = 16.5
STREET_LAMP_Y = -8.7
# store troffers on the art grid (cx % 4 == 1, cy % 4 == 1), each 2 cells (1.2 m) along x
_TROFFER_X = list(range(5, 42, 4))
_TROFFER_Y = [17, 21, 25, 29]
_CANOPY_X = [9, 15, 21, 27, 33, 39]
_CANOPY_Y = [5, 8]
_LIGHTS = ([(x + 1.0, y + 0.5, 3.25, 0.95, 0.99, 1.02, 4.0, 8.0, 0, 1.0) for y in _TROFFER_Y for x in _TROFFER_X] +
           [(x + 0.5, y + 0.5, 4.72, 2.6, 2.6, 2.6, 3.0, 8.5, 1, 3.0) for y in _CANOPY_Y for x in _CANOPY_X] +
           [(8.5, 35.5, 2.75, 3.38, 2.6, 1.69, 3, 8.05, 2, 1), (19.5, 33.5, 2.75, 3.38, 2.6, 1.69, 3, 8.05, 2, 1),
            (26.5, 39.5, 2.75, 2.6, 1.95, 1.3, 2.6, 6.9, 2, 1), (12.5, 40, 2.75, 2.08, 1.56, 1.04, 2.4, 5.75, 2, 1)] +
           [(38.5, 37.5, 2.85, 1.7, 1.8, 1.85, 3.2, 7.0, 3, 1.0), (25.5, 38.5, 2.65, 1.5, 1.6, 1.6, 2.6, 5.0, 3, 1.0)] +
           [(x + 0.5, 29.4, 1.2, 0.3, 0.45, 0.56, 1.2, 3.0, 4, 1.0) for x in range(4, 30, 3)] +
           [(9.5, 43.05, 3, 2.88, 1.76, 0.7, 2.6, 10.4, 5, 1), (16, 46.4, 2.35, 2.72, 1.84, 0.88, 2, 7.15, 5, 1),
            (28.5, 43.1, 2.6, 2.24, 1.36, 0.56, 2.2, 9.1, 5, 1), (40.5, 43.1, 2.6, 2.24, 1.36, 0.56, 2.2, 9.1, 5, 1)] +
           [(41.5, 33.6, 1.45, 1.6, 1.25, 0.7, 1.3, 4.5, 6, 1.0)] +
           [(23.0, 14.2, 2.55, 2.4, 0.56, 0.28, 2.4, 7.0, 7, 1.0), (10.0, 41.6, 2.4, 2.4, 0.56, 0.28, 2.4, 7.0, 7, 1.0),
            (32.0, 30.4, 2.6, 2.0, 0.48, 0.24, 2.2, 6.0, 7, 1.0), (34.6, 36.5, 2.4, 1.8, 0.44, 0.22, 2.0, 6.0, 7, 1.0)] +
           [(x + 0.5, 12.4, 2.2, 0.07, 0.085, 0.13, 3.0, 7.0, 8, 0.5) for x in range(4, 45, 5)] +
           [(x + 0.5, 12.7, 3.4, 1.3, 1.25, 1.12, 2.0, 5.0, 1, 2.0) for x in range(5, 44, 6)] +
           [(STREET_LAMP_X / CELL, STREET_LAMP_Y / CELL, 7.2, 5.4, 3.3, 1.35, 6.0, 18.0, 8, 1.4)])
N_LIGHTS = len(_LIGHTS)
# light states: 0 normal, 1 store lights off (flicker), 2 emergency only, 3 blackout
_STATE_GROUPS = [[0, 1, 2, 3, 4, 5, 6, 8], [1, 2, 3, 4, 5, 6, 8], [7, 8], [8]]
N_STATES = 4

# Visibility x falloff for every light and cell, at floor height (0.05) and wall height
# (1.2). Occlusion: a grid line of sight from the light to the cell center at that
# height, blocked where it passes below a cell's solid top or above its ceiling.
_HEIGHTS = [0.05, 1.2]
_VIS = [[0.0 if (abs(c % MAP_W + 0.5 - L[0]) * CELL > L[7] or abs(c // MAP_W + 0.5 - L[1]) * CELL > L[7]
                 or LO[c] >= HI[c]) else
         (min((1 if (q < 0 or (LO[q] <= z and z <= HI[q])) else 0)
              for k in range(1, n)
              for q in [math.floor(L[1] + (c // MAP_W + 0.5 - L[1]) * k / n) * MAP_W +
                        math.floor(L[0] + (c % MAP_W + 0.5 - L[0]) * k / n)]
              for z in [L[2] + (h - L[2]) * k / n])
          if n > 1 else 1) *
         ((max(0, L[2] - h) / d3) ** L[9] if h < 0.5 else 0.35 + 0.65 * dh / d3) / (1 + (d3 / L[6]) ** 2) ** 2 *
         max(0, 1 - (dh / L[7]) ** 2)
         for c in range(NC)
         for dh in [math.hypot(c % MAP_W + 0.5 - L[0], c // MAP_W + 0.5 - L[1]) * CELL]
         for d3 in [max(0.2, math.hypot(dh, L[2] - h))]
         for n in [max(1, math.ceil(dh / CELL * 2.5))]]
        for L in _LIGHTS for h in _HEIGHTS]
# per group and height: summed rgb  _GRP[(g * 2 + hi) * 3 + channel][cell]
_GRP = [[sum(_VIS[l * 2 + hh][c] * _LIGHTS[l][3 + ch] for l in range(N_LIGHTS) if _LIGHTS[l][8] == g)
         for c in range(NC)]
        for g in range(9) for hh in range(2) for ch in range(3)]
# direct light per state: _DIR[(s * 2 + hh) * 3 + ch][cell]
_DIR = [[sum(_GRP[(g * 2 + hh) * 3 + ch][c] for g in _STATE_GROUPS[s]) for c in range(NC)]
        for s in range(N_STATES) for hh in range(2) for ch in range(3)]
_OPEN = [1 if LO[c] < HI[c] else 0 for c in range(NC)]
# one-bounce approximation: blur of the floor light over open cells (walls add nothing,
# so corners and the space under shelves come out darker)
_BOUNCE = [[(sum(_DIR[(s * 2) * 3 + ch][(y + j) * MAP_W + x + i] * _OPEN[(y + j) * MAP_W + x + i]
                 for j in range(-2, 3) for i in range(-2, 3)
                 if 0 <= y + j < MAP_H and 0 <= x + i < MAP_W) / 25)
            for y in range(MAP_H) for x in range(MAP_W)]
           for s in range(N_STATES) for ch in range(3)]
_AMB = [(0.022, 0.028, 0.045) if SKY[c] == 1 else (0.006, 0.007, 0.01) for c in range(NC)]
_SHELF_AO = [0.82 if sum(1 for j in range(-1, 2) for i in range(-1, 2)
                         if LO[min(NC - 1, max(0, c + j * MAP_W + i))] > 1.5) > 0 and LO[c] < 0.5 else 1.0
             for c in range(NC)]
# final light (rgb) per state and surface: floor, wall, ceiling
_LF = [[(_DIR[(s * 2) * 3 + ch][c] * 0.8 + _BOUNCE[s * 3 + ch][c] * 0.55) * _SHELF_AO[c] + _AMB[c][ch]
        for c in range(NC)] for s in range(N_STATES) for ch in range(3)]
_LWL = [[_DIR[(s * 2 + 1) * 3 + ch][c] * 0.75 + _BOUNCE[s * 3 + ch][c] * 0.6 + _AMB[c][ch]
         for c in range(NC)] for s in range(N_STATES) for ch in range(3)]
_LCL = [[_BOUNCE[s * 3 + ch][c] * 1.1 + _DIR[(s * 2 + 1) * 3 + ch][c] * 0.3 + _AMB[c][ch] * 0.6
         for c in range(NC)] for s in range(N_STATES) for ch in range(3)]

# ceiling fixtures: (cell x, cell y, length in cells along x, group, emissive palette entry)
_FIXTURES = ([(x, y, 2, 0, E_WHITE) for y in _TROFFER_Y for x in _TROFFER_X] +
             [(x, y, 1, 1, E_CANOPY) for y in _CANOPY_Y for x in _CANOPY_X] +
             [(8, 35, 1, 2, E_WARM), (19, 33, 1, 2, E_WARM), (26, 39, 1, 2, E_WARM), (12, 39, 1, 2, E_WARM),
              (38, 37, 1, 3, E_WHITE), (25, 38, 1, 3, E_WHITE),
              (22, 13, 2, 7, E_RED), (9, 41, 2, 7, E_RED), (31, 30, 2, 7, E_RED), (34, 36, 1, 7, E_RED)])
FIXTURE = [max([k for k in range(len(_FIXTURES))
                if _FIXTURES[k][1] == c // MAP_W and _FIXTURES[k][0] <= c % MAP_W < _FIXTURES[k][0] + _FIXTURES[k][2]],
               default=-1) for c in range(NC)]

LW = [min((((_SQ[j][0] - math.sqrt(_LWL[s * 3][c])) ** 2 + (_SQ[j][1] - math.sqrt(_LWL[s * 3 + 1][c])) ** 2 +
            (_SQ[j][2] - math.sqrt(_LWL[s * 3 + 2][c])) ** 2), j) for j in range(N_LIT))[1]
      for s in range(N_STATES) for c in range(NC)]
# raised tops (counters, shelves) are lit like the walls at their height
LF = [min((((_SQ[j][0] - math.sqrt(_LF[s * 3][c])) ** 2 + (_SQ[j][1] - math.sqrt(_LF[s * 3 + 1][c])) ** 2 +
            (_SQ[j][2] - math.sqrt(_LF[s * 3 + 2][c])) ** 2), j) for j in range(N_LIT))[1] if LO[c] < 0.5 else
      LW[s * NC + c]
      for s in range(N_STATES) for c in range(NC)]
# ceilings use every other level of the neutral ramp: fewer, calmer bands
_CEIL_SET = [j for j in range(N_LIT) if j >= len(_NEUTRAL) or j % 2 == 0]
LC = [(_FIXTURES[FIXTURE[c]][4] if (FIXTURE[c] >= 0 and _FIXTURES[FIXTURE[c]][3] in _STATE_GROUPS[s]) else
       min((((_SQ[j][0] - math.sqrt(_LCL[s * 3][c])) ** 2 + (_SQ[j][1] - math.sqrt(_LCL[s * 3 + 1][c])) ** 2 +
             (_SQ[j][2] - math.sqrt(_LCL[s * 3 + 2][c])) ** 2), j) for j in _CEIL_SET)[1])
      for s in range(N_STATES) for c in range(NC)]

# --- materials ----------------------------------------------------------------------------
_FLOOR_RGB = [t[4] for t in _TYPES]
_WALL_RGB = [t[5] for t in _TYPES]
_CEIL_RGB = [t[6] for t in _TYPES]
_NEW_ROOM = ",,,,,,..r:::o"             # room each appended type stands in (SUGGEST_CHARS order)
_ROOMT = [t if t < _NT0 else LEGEND.index(_NEW_ROOM[t - _NT0]) for t in range(N_TYPES)]
_INDOOR = [1 if 11 <= _ROOMT[t] <= 21 else 0 for t in range(N_TYPES)]

# floors (assets/floors.png, 1 m tiles; art.py TYPE_FLOOR_TILE_ALT, hashed per meter). A cell
# is 0.6 m: each cell keeps the average color of its four 0.3 m quadrants (9 samples each).
# Near floors draw the quadrants, mid-range floors the cell average, far floors one color per
# type so runs merge. Colors are quantized to 5 bits per channel into one palette (FLOOR_C).
_FLOORS = sprite_sheet("assets/floors.png", TEX, TEX)
_TFLOOR4 = [TYPE_FLOOR_TILE_ALT[t] if t < _NT0 else [SUGGEST_FLOOR_TILE[t - _NT0]] * 4 for t in range(N_TYPES)]
_CELL_F4 = [[F_GRAVEL] * 4 if (TYPE[c] == TY_ASPHALT and c // MAP_W >= 46) else
            [F_ASPHALT, F_ASPHALT_OIL, F_ASPHALT, F_ASPHALT] if (TYPE[c] == TY_ASPHALT and c // MAP_W >= 43) else
            _TFLOOR4[TYPE[c]] for c in range(NC)]
_FQRAW = [[(_FLOOR_RGB[TYPE[c]][ch] if (LO[c] >= 0.5 or _CELL_F4[c][0] < 0) else
            sum([(_FLOORS[f * TEX * TEX + math.floor((wy % 1) * TEX) * TEX + math.floor((wx % 1) * TEX)] >> (16 - 8 * ch)) & 255
                 for s9 in range(9)
                 for wx in [(c % MAP_W + (q % 2) * 0.5 + (s9 % 3 + 0.5) / 6) * CELL]
                 for wy in [(c // MAP_W + (q // 2) * 0.5 + (s9 // 3 + 0.5) / 6) * CELL]
                 for f in [_CELL_F4[c][(math.floor(wx) * 7 + math.floor(wy) * 13) % 4]]]) / 9)
           for ch in range(3)] for c in range(NC) for q in range(4)]
_FQAMP = 1.8                    # floor detail contrast (quadrant colors vs the tile's base color)
_FQRGB = [([max(0, min(255, v[ch] + (v[ch] - F_BASE_RGB[_CELL_F4[i // 4][0]][ch]) * (_FQAMP - 1))) for ch in range(3)]
           if (LO[i // 4] < 0.5 and _CELL_F4[i // 4][0] >= 0) else v) for i, v in enumerate(_FQRAW)]
_FQK = [min(31, int(v[0]) // 8) * 1024 + min(31, int(v[1]) // 8) * 32 + min(31, int(v[2]) // 8) for v in _FQRGB]
_FCK = [min(31, int(sum([_FQRGB[c * 4 + q][0] for q in range(4)]) / 32)) * 1024 +
        min(31, int(sum([_FQRGB[c * 4 + q][1] for q in range(4)]) / 32)) * 32 +
        min(31, int(sum([_FQRGB[c * 4 + q][2] for q in range(4)]) / 32)) for c in range(NC)]
_FTRGB = [(_FLOOR_RGB[t] if (_TYPES[t][0] >= 0.5 or _TFLOOR4[t][0] < 0) else F_BASE_RGB[_TFLOOR4[t][0]])
          for t in range(N_TYPES)]
_FTK = [min(31, v[0] // 8) * 1024 + min(31, v[1] // 8) * 32 + min(31, v[2] // 8) for v in _FTRGB]
_FKS = "".join([chr(k + 256) for k in _FQK + _FCK + _FTK])
_FUSED = [k for k in range(32768) if _FKS.find(chr(k + 256)) >= 0]
_FUSTR = "".join([chr(k + 256) for k in _FUSED])
N_FM = len(_FUSED)
FQ = [_FUSTR.find(chr(k + 256)) for k in _FQK]           # FQ[cell * 4 + quadrant], quadrant = qx + 2 qy
FMC = [_FUSTR.find(chr(k + 256)) for k in _FCK]          # per cell
FMT = [_FUSTR.find(chr(k + 256)) for k in _FTK]          # per type (far)
_FMAT_RGB = [((k >> 10) * 8 + 4, ((k >> 5) & 31) * 8 + 4, (k & 31) * 8 + 4) for k in _FUSED]

# ceilings: the cell average of the room's ceiling tile (drop panels, vents, stains, deck,
# canopy pans), a faint checker for the 60 cm panels, and fixture lenses (troffer grid)
_TCEIL4 = [TYPE_CEIL_TILE_ALT[_ROOMT[t]] for t in range(N_TYPES)]
_CTILE = [_TCEIL4[TYPE[c]][(math.floor((c % MAP_W + 0.5) * CELL) * 7 + math.floor((c // MAP_W + 0.5) * CELL) * 13) % 4]
          for c in range(NC)]
_CRGB = [[(_CEIL_RGB[TYPE[c]][ch] if _CTILE[c] < 0 else
           sum([(_FLOORS[_CTILE[c] * TEX * TEX + math.floor((wy % 1) * TEX) * TEX + math.floor((wx % 1) * TEX)] >> (16 - 8 * ch)) & 255
                for s9 in range(9)
                for wx in [(c % MAP_W + (s9 % 3 + 0.5) / 3) * CELL]
                for wy in [(c // MAP_W + (s9 // 3 + 0.5) / 3) * CELL]]) / 9) * (0.96 if (c % MAP_W + c // MAP_W) % 2 == 1 else 1.0)
          for ch in range(3)] for c in range(NC)]
_CK = [min(31, int(v[0]) // 8) * 1024 + min(31, int(v[1]) // 8) * 32 + min(31, int(v[2]) // 8) for v in _CRGB]
_CTK = [(min(31, F_BASE_RGB[_TCEIL4[t][0]][0] // 8) * 1024 + min(31, F_BASE_RGB[_TCEIL4[t][0]][1] // 8) * 32 +
         min(31, F_BASE_RGB[_TCEIL4[t][0]][2] // 8)) if _TCEIL4[t][0] >= 0 else
        (min(31, _CEIL_RGB[t][0] // 8) * 1024 + min(31, _CEIL_RGB[t][1] // 8) * 32 + min(31, _CEIL_RGB[t][2] // 8))
        for t in range(N_TYPES)]
_CKS = "".join([chr(k + 256) for k in _CK + _CTK])
_CUSED = [k for k in range(32768) if _CKS.find(chr(k + 256)) >= 0]
_CUSTR = "".join([chr(k + 256) for k in _CUSED])
CM_LENS = len(_CUSED)           # troffer lens (C_TROFFER_OFF grey when its group is off)
CM_BULB = len(_CUSED) + 1       # bare warm bulb
N_CM = len(_CUSED) + 2
CM = [CM_LENS if (FIXTURE[c] >= 0 and _FIXTURES[FIXTURE[c]][4] != E_WARM) else CM_BULB if FIXTURE[c] >= 0 else
      _CUSTR.find(chr(_CK[c] + 256)) for c in range(NC)]
CMF = [CM[c] if FIXTURE[c] >= 0 else _CUSTR.find(chr(_CTK[TYPE[c]] + 256)) for c in range(NC)]
_CMAT_RGB = ([((k >> 10) * 8 + 4, ((k >> 5) & 31) * 8 + 4, (k & 31) * 8 + 4) for k in _CUSED] +
             [(112, 116, 122), (120, 110, 90)])
# walls (flat): one per type, then door panels and glass frame
WM_DOOR_WOOD = N_TYPES
WM_DOOR_STEEL = N_TYPES + 1
WM_FRAME = N_TYPES + 2
WM_KICK = N_TYPES + 3
N_WM = N_TYPES + 4
_WMAT_RGB = _WALL_RGB + [(128, 92, 60), (96, 100, 104), (70, 74, 78), (120, 124, 128)]

# decals (assets/decals.png): 8x8 texels per decal (4x4 px blocks, -1 = transparent)
_DECALS = sprite_sheet("assets/decals.png", TEX, TEX)
DEC_N = 8
DEC_TEX = [(rgb(sum([(p >> 16) & 255 for p in blk]) // len(blk), sum([(p >> 8) & 255 for p in blk]) // len(blk),
                sum([p & 255 for p in blk]) // len(blk)) if len(blk) >= 5 else -1)
           for k in range(N_DECALS) for by in range(DEC_N) for bx in range(DEC_N)
           for blk in [[_DECALS[k * TEX * TEX + (by * 4 + j) * TEX + bx * 4 + i] for j in range(4) for i in range(4)
                        if _DECALS[k * TEX * TEX + (by * 4 + j) * TEX + bx * 4 + i] >= 0]]]
_DEC_OPAQUE = [[p for p in _DECALS[k * TEX * TEX:(k + 1) * TEX * TEX] if p >= 0] for k in range(N_DECALS)]
DEC_AVG_R = [sum([(p >> 16) & 255 for p in _DEC_OPAQUE[k]]) / max(1, len(_DEC_OPAQUE[k])) for k in range(N_DECALS)]
DEC_AVG_G = [sum([(p >> 8) & 255 for p in _DEC_OPAQUE[k]]) / max(1, len(_DEC_OPAQUE[k])) for k in range(N_DECALS)]
DEC_AVG_B = [sum([p & 255 for p in _DEC_OPAQUE[k]]) / max(1, len(_DEC_OPAQUE[k])) for k in range(N_DECALS)]
DEC_HAS = [1 if len([p for p in DEC_TEX[k * DEC_N * DEC_N:(k + 1) * DEC_N * DEC_N] if p >= 0]) >= 8 else 0
           for k in range(N_DECALS)]
DEC_MATCH = 7000                # max squared rgb distance from a decal's average color

# color tables: X_C[L * N_X + material]
FLOOR_C = [rgb(min(255, round(_FMAT_RGB[m][0] * _LIT[L][0])), min(255, round(_FMAT_RGB[m][1] * _LIT[L][1])),
               min(255, round(_FMAT_RGB[m][2] * _LIT[L][2]))) if L < N_LIT else
           rgb(_EMISSIVE[L - N_LIT][0], _EMISSIVE[L - N_LIT][1], _EMISSIVE[L - N_LIT][2])
           for L in range(NLP) for m in range(N_FM)]
CEIL_C = [rgb(min(255, round(_CMAT_RGB[m][0] * _LIT[L][0])), min(255, round(_CMAT_RGB[m][1] * _LIT[L][1])),
              min(255, round(_CMAT_RGB[m][2] * _LIT[L][2]))) if L < N_LIT else
          rgb(_EMISSIVE[L - N_LIT][0], _EMISSIVE[L - N_LIT][1], _EMISSIVE[L - N_LIT][2])
          for L in range(NLP) for m in range(N_CM)]
WALL_C = [rgb(min(255, round(_WMAT_RGB[m][0] * _LIT[L][0])), min(255, round(_WMAT_RGB[m][1] * _LIT[L][1])),
              min(255, round(_WMAT_RGB[m][2] * _LIT[L][2]))) if L < N_LIT else
          rgb(_EMISSIVE[L - N_LIT][0], _EMISSIVE[L - N_LIT][1], _EMISSIVE[L - N_LIT][2])
          for L in range(NLP) for m in range(N_WM)]
CHECK_D = 7.0
FOG_LEVELS = 1                  # (compat for the gray-box engine)
FOG_STEP = 99
NIGHT_SKY = 0

# --- wall textures (art.py / assets/walls.png) ----------------------------------------
# Texels are quantized to a shared 4-bit-per-channel palette of the colors actually
# used; TEX_C holds that palette pre-lit for every light level, so a texel costs two
# lookups: TEX_C[L * N_TPAL + TEXQ[tile * TEXELS + row * TEX + u]].
TEXELS = TEX * TEX
_WALLS = sprite_sheet("assets/walls.png", TEX, TEX)
_TQ = [((p >> 20) & 15) * 256 + ((p >> 12) & 15) * 16 + ((p >> 4) & 15) for p in _WALLS]
_TQS = "".join([chr(q + 256) for q in _TQ])
_TUSED = [q for q in range(4096) if _TQS.find(chr(q + 256)) >= 0]
_TUSTR = "".join([chr(q + 256) for q in _TUSED])
TEXQ = [_TUSTR.find(chr(q + 256)) for q in _TQ]
N_TPAL = len(_TUSED)
TEX_C = [rgb(min(255, round(((q >> 8) & 15) * 17 * _LIT[L][0])), min(255, round(((q >> 4) & 15) * 17 * _LIT[L][1])),
             min(255, round((q & 15) * 17 * _LIT[L][2]))) if L < N_LIT else
         rgb(((q >> 8) & 15) * 17, ((q >> 4) & 15) * 17, (q & 15) * 17)
         for L in range(NLP) for q in _TUSED]
# --- wall faces ---------------------------------------------------------------------------
# Renderer-only tile ids (>= N_WALL_TILES) only change the height bands: the window and the
# glass doors seen from inside show store wall above 3 m instead of the red outside fascia.
T_SILL_IN = N_WALL_TILES
T_GDOOR_IN = N_WALL_TILES + 1
BANDS = TILE_BANDS + [T_SILL, T_HEADER, T_HEADER, T_STORE_WALL,
                      T_GLASS_DOOR_LOW, T_GLASS_DOOR, T_GLASS_DOOR_TOP, T_STORE_WALL]
A3_TILE = ACT3_TILE + [T_SILL_IN, T_GDOOR_IN]
# wall decor (art.py DECOR_*), adjusted to the round-2 map: no second ATM (the 3D ATM model
# stands on the east wall), the water heater and lockers are real cells now, no stall door
# behind the toilet; plus a few additions
_DECOR_DROP = [(45, 22, 1), (16, 31, 2), (10, 31, 2), (11, 31, 2), (12, 31, 2), (27, 42, 3), (26, 42, 3)]
_DECOR_ADD = [(16, 31, 2, T_SUPPLY_SHELF), (10, 31, 2, T_CINDER_D), (45, 22, 1, T_POSTER_ENERGY),
              (2, 39, 0, T_TIME_CLOCK), (32, 42, 2, T_AC_UNIT), (44, 42, 2, T_ALLEY_PIPES)]
_DEC = ([(DECOR_CX[i], DECOR_CY[i], DECOR_SIDE[i], DECOR_TILE[i]) for i in range(N_DECOR)
         if (DECOR_CX[i], DECOR_CY[i], DECOR_SIDE[i]) not in _DECOR_DROP] + _DECOR_ADD)
_FDEC = [max([d[3] for d in _DEC if d[0] == (f // 4) % MAP_W and d[1] == f // 4 // MAP_W and d[2] == f % 4], default=-1)
         for f in range(NC * 4)]
# the cell in front of each face (the one a ray comes from)
_FFRONT = [(c + 1 if s == 0 and c % MAP_W < MAP_W - 1 else c - 1 if s == 1 and c % MAP_W > 0 else
            c + MAP_W if s == 2 and c + MAP_W < NC else c - MAP_W if s == 3 and c >= MAP_W else c)
           for c in range(NC) for s in range(4)]
_LOGO_C0 = 13                   # LAST STOP sign: G cells 13..20 of row 13, north face (5 tiles over 4.8 m)
_LOGO_C1 = 20
# per face: (4 tiles, mapping) mapping 0 = world 1 m, 1 = stretched over its run, 2 = logo sequence
_FROW = [([_FDEC[f]] * 4, 1) if _FDEC[f] >= 0 else
         ([(T_GDOOR_IN if _INDOOR[TYPE[_FFRONT[f]]] == 1 else T_GLASS_DOOR)] * 4, 1) if t == TY_DOOR_FRONT else
         ([T_WOOD_DOOR] * 4, 1) if t == TY_DOOR_IN else
         ([(EXIT_DOOR_INSIDE if s == 3 else EXIT_DOOR_OUTSIDE)] * 4, 1) if t == TY_DOOR_EXIT else
         ([T_SHED_DOOR] * 4, 1) if t == TY_SHED_DOOR else
         ([T_LOGO_0] * 4, 2) if (t == TY_WINDOW and s == 3 and cy == 13 and _LOGO_C0 <= cx <= _LOGO_C1) else
         ([(T_SILL_IN if _INDOOR[TYPE[_FFRONT[f]]] == 1 else T_SILL)] * 4, 0) if t == TY_WINDOW else
         (list(ALLEY_TILE_ALT), 0) if (t == TY_EXT_WALL and s == 2 and cy == 42) else
         (list([(FACE_WALL_TILE_ALT[fr][h] if FACE_WALL_TILE_ALT[fr][h] >= 0 else
                  FACE_WALL_TILE[fr] if FACE_WALL_TILE[fr] >= 0 else TYPE_WALL_TILE[t]) for h in range(4)]), 0)
         if t in (TY_EXT_WALL, TY_INT_WALL) else
         ([ENDCAP_TILE_ALT[0]] * 4, 1) if (t == TY_SHELF and s < 2) else
         ([T_DESK] * 4, 0) if (t == TY_COUNTER and cy >= 31) else
         ([T_CURB_FACE] * 4, 0) if t == TY_CURB else
         ([T_CURB_ISLAND] * 4, 0) if t == 4 else
         ([T_CANOPY_FASCIA] * 4, 0) if t == TY_CANOPY else
         (list(TYPE_WALL_TILE_ALT[t]), 0) if t < _NT0 else
         ([SUGGEST_WALL_TILE[t - _NT0]] * 4, 0)
         for f in range(NC * 4)
         for t in [TYPE[f // 4]] for s in [f % 4] for cx in [(f // 4) % MAP_W] for cy in [f // 4 // MAP_W]
         for fr in [_ROOMT[TYPE[_FFRONT[f]]]]]
# dedupe the tile rows: TV4[row * 4 + variant]; the second half is the act-3 version
_FKEY = ["|" + "".join([chr(r[0][h] + 400) for h in range(4)]) for r in _FROW]
_FKSTR = "".join(_FKEY)
_FFIRST = [_FKSTR.find(k) // 5 for k in _FKEY]
_FUNIQ = [i for i in range(NC * 4) if _FFIRST[i] == i]
N_TV = len(_FUNIQ)
TV4 = ([_FROW[i][0][h] for i in _FUNIQ for h in range(4)] +
       [(A3_TILE[_FROW[i][0][h]] if _FROW[i][0][h] >= 0 else -1) for i in _FUNIQ for h in range(4)])
FACE_G = [(-1 if _FROW[f][0][0] < 0 else _FUNIQ.index(_FFIRST[f])) for f in range(NC * 4)]
# runs of stretched faces along their wall (same tiles and mapping): start and length in cells
_FRK = [_FKEY[f] + str(_FROW[f][1]) for f in range(NC * 4)]
_FSTEP = [1 if f % 4 >= 2 else MAP_W for f in range(NC * 4)]
_FPOS = [((f // 4) % MAP_W if f % 4 >= 2 else f // 4 // MAP_W) for f in range(NC * 4)]
_FLEFT = [(min([j for j in range(1, 16) if _FPOS[f] - j < 0 or _FRK[f - j * _FSTEP[f] * 4] != _FRK[f]]) - 1)
          if _FROW[f][1] > 0 else 0 for f in range(NC * 4)]
_FRIGHT = [(min([j for j in range(1, 16) if _FPOS[f] + j >= (MAP_W if f % 4 >= 2 else MAP_H) or
                 _FRK[f + j * _FSTEP[f] * 4] != _FRK[f]]) - 1)
           if _FROW[f][1] > 0 else 0 for f in range(NC * 4)]
_FREP = [(5 if _FROW[f][1] == 2 else max(1, round((_FLEFT[f] + _FRIGHT[f] + 1) * CELL))) for f in range(NC * 4)]
# stretched: u = frac((along - FACE_U0) * FACE_US); logo: a = (FACE_U0 - along) * -FACE_US
# (the logo is seen from the north, so it runs right to left in world x)
_FU0 = [((_FPOS[f] - _FLEFT[f]) * CELL if _FROW[f][1] == 1 else (_FPOS[f] + _FRIGHT[f] + 1) * CELL)
        if _FROW[f][1] > 0 else 0 for f in range(NC * 4)]
_FUS = [(_FREP[f] / ((_FLEFT[f] + _FRIGHT[f] + 1) * CELL) * (-1 if _FROW[f][1] == 2 else 1))
        if _FROW[f][1] > 0 else 0 for f in range(NC * 4)]
# stretched faces share a small run table: FACE_R[face] = run id (-1 = world-aligned)
_FRUNS = [f for f in range(NC * 4) if _FROW[f][1] > 0]
FACE_R = [(_FRUNS.index(f) if _FROW[f][1] > 0 else -1) for f in range(NC * 4)]
RUN_U0 = [_FU0[f] for f in _FRUNS]
RUN_US = [_FUS[f] for f in _FRUNS]
# glass (windows, front doors): texture slot per face; texels equal to plain night glass are
# skipped, so only signs, handprints and frames are drawn over what is seen through the glass
GL_TILES = [T_GLASS, T_GLASS_DECAL, T_GLASS_HANDS, T_GLASS_DOOR, T_GLASS_DOOR_HANDS]
GL_A3 = [2, 1, 2, 4, 4]
_GL_DECAL_CX = [16, 17, 26, 27]
GLASS_CT = [(3 if TYPE[c] == TY_DOOR_FRONT else 1 if c % MAP_W in _GL_DECAL_CX else 0)
            if TYPE[c] in (TY_WINDOW, TY_DOOR_FRONT) else -1 for c in range(NC)]
_GL0 = _WALLS[T_GLASS * TEXELS:(T_GLASS + 1) * TEXELS]
GTQ = [(TEXQ[t * TEXELS + i] if (abs(((_WALLS[t * TEXELS + i] >> 16) & 255) - ((_GL0[i] >> 16) & 255)) +
                                 abs(((_WALLS[t * TEXELS + i] >> 8) & 255) - ((_GL0[i] >> 8) & 255)) +
                                 abs((_WALLS[t * TEXELS + i] & 255) - (_GL0[i] & 255)) > 54) else -1)
       for t in GL_TILES for i in range(TEXELS)]
DOOR_TILE = [T_GLASS_DOOR, T_WOOD_DOOR, T_EXIT_DOOR]
# door leaves are 2 cells (1.2 m) wide: DOOR_U0[cell] = the leaf's first cell along the wall
DOOR_U0 = [((c % MAP_W) - ((c % MAP_W) - (21 if DOOR_ID[c] == 0 else 31 if DOOR_ID[c] == 1 else 9)) % 2)
           if DOOR_ID[c] in (0, 1, 4) else
           ((c // MAP_W) - ((c // MAP_W) - (36 if DOOR_ID[c] == 2 else 37)) % 2) if DOOR_ID[c] in (2, 3) else 0
           for c in range(NC)]

# --- outside -------------------------------------------------------------------------------
SKY_TOP = rgb(10, 12, 18)
SKY_LOW = rgb(20, 24, 33)
GROUND_FAR = rgb(9, 10, 12)
TREE_C = rgb(6, 8, 9)
# pine treeline height (m, seen ~45 m away) per half degree of world angle
TREELINE = [max(3.0, 9.5 + 2.2 * math.sin(a * 0.031) + 1.4 * math.sin(a * 0.11 + 1.0)
                - 5.5 * abs(((a * 0.37 + 3 * math.sin(a * 0.05)) % 6) - 3) / 3) for a in range(720)]
TREE_DIST = 45.0
GLASS_TINT = 0x1C9CB8C8         # ARGB: faint cold reflection on windows
GLASS_DOOR_TINT = 0x2A9CB8C8
RAIN_STREAK = 0x30C8D8E8
RAIN_C = 0x3CA8B8C8             # ARGB rain lines when outdoors

# --- round 3: Route 9 and the land beyond the map (no map row was added) -------------------
# Everything outside the grid is a flat ground plane made of bands that run along x (east-west)
# forever, so the road continues past both ends of the lot. Rows 0-1 (y 0..1.2) stay the map's
# road strip (shoulder); the two lanes are y in [-7.1, -0.25]. TRAFFIC: drive at ROAD_LANE_Y.
# OUT_Y0/OUT_Y1 band extents (ascending y), OUT_M material (OUT_C[L * N_OM + m]).
ROAD_LANE_Y = [-1.9, -5.3]       # lane centres: [0] eastbound (+x, south lane), [1] westbound (-x)
ROAD_Y_S = -0.25                # south edge line
ROAD_Y_N = -7.1                 # north edge line
ROAD_CENTER_Y = -3.6           # double yellow
_ROW0_RGB = [sum([_FMAT_RGB[FMC[c]][ch] for c in range(MAP_W)]) / MAP_W for ch in range(3)]
#            asphalt                                        white            yellow          gravel          grass         ditch water    field          far field     sidewalk        dark lot edge
_OMAT_RGB = [(round(_ROW0_RGB[0]), round(_ROW0_RGB[1]), round(_ROW0_RGB[2])), (178, 180, 176), (196, 160, 60), (92, 86, 78), (40, 52, 34), (30, 38, 40), (36, 44, 30), (24, 30, 22), (112, 110, 106), (34, 40, 30)]
N_OM = len(_OMAT_RGB)
_OBANDS = [(-1e6, -40.0, 7), (-40.0, -13.0, 6), (-13.0, -10.7, 4), (-10.7, -9.3, 5), (-9.3, -7.95, 4),
           (-7.95, -7.25, 3), (-7.25, -7.1, 1), (-7.1, -3.71, 0), (-3.71, -3.64, 2), (-3.64, -3.56, 0),
           (-3.56, -3.49, 2), (-3.49, -0.40, 0), (-0.40, -0.25, 1), (-0.25, 1.2, 0), (1.2, 1.8, 8), (1.8, 1e6, 9)]
N_OB = len(_OBANDS)
OUT_Y0 = [b[0] for b in _OBANDS]
OUT_Y1 = [b[1] for b in _OBANDS]
OUT_M = [b[2] for b in _OBANDS]
# light outside the map: coarse grid (2.4 m) per light state, unoccluded, floor height
OUT_GX0 = -36.0
OUT_GY0 = -43.2
OUT_GS = 2.4
OUT_GW = 42
OUT_GH = 31
_OAMB = (0.022, 0.028, 0.045)
_OUTRGB = [[sum(L[3 + ch] * ((max(0, L[2] - 0.05) / d3) ** L[9]) / (1 + (d3 / L[6]) ** 2) ** 2 * max(0, 1 - (dh / L[7]) ** 2)
                for L in _LIGHTS if L[8] in _STATE_GROUPS[s] and L[8] in (1, 5, 8)
                for dh in [math.hypot(wx - L[0] * CELL, wy - L[1] * CELL)]
                for d3 in [max(0.2, math.hypot(dh, L[2] - 0.05))]) * 0.95 + _OAMB[ch]
             for ch in range(3)]
            for s in range(N_STATES) for gy in range(OUT_GH) for gx in range(OUT_GW)
            for wx in [OUT_GX0 + (gx + 0.5) * OUT_GS] for wy in [OUT_GY0 + (gy + 0.5) * OUT_GS]]
OUTL = [min((((_SQ[j][0] - math.sqrt(v[0])) ** 2 + (_SQ[j][1] - math.sqrt(v[1])) ** 2 + (_SQ[j][2] - math.sqrt(v[2])) ** 2), j)
            for j in range(N_LIT))[1] for v in _OUTRGB]
OUT_C = [rgb(min(255, round(_OMAT_RGB[m][0] * _LIT[L][0])), min(255, round(_OMAT_RGB[m][1] * _LIT[L][1])),
             min(255, round(_OMAT_RGB[m][2] * _LIT[L][2]))) if L < N_LIT else
         rgb(_EMISSIVE[L - N_LIT][0], _EMISSIVE[L - N_LIT][1], _EMISSIVE[L - N_LIT][2])
         for L in range(NLP) for m in range(N_OM)]
OUT_TMAX = 400.0
# the delivery truck lane east of the lot (TRAFFIC): asphalt x LANE_X0..LANE_X1 from the road to the alley
LANE_X0 = MAP_W * CELL
LANE_X1 = 33.6
LANE_Y1 = 29.4
# far silhouettes across the road (plane y = SIL_Y): a barn with a gambrel roof and a silo
SIL_Y = -37.0
SIL_X0 = 52.0
SIL_STEP = 0.5
SIL_H = [(4.6 + (2.6 if 2.0 <= x <= 12.0 else 0) * (1 - abs(x - 7.0) / 5.0) + (1.2 if 3.5 <= x <= 10.5 else 0) * (1 - abs(x - 7.0) / 3.5)
          if 0 <= x <= 14.0 else (10.5 + math.sqrt(max(0, 2.25 - (x - 17.0) ** 2)) * 0.8 if 15.5 <= x <= 18.5 else
                                  (3.2 if 19.0 <= x <= 25.0 else 0)))
         for k in range(56) for x in [k * SIL_STEP]]
N_SIL = len(SIL_H)
SIL_C = rgb(15, 16, 21)
SIL_WK0 = 10                    # one lit window in the barn (sample range, height m)
SIL_WK1 = 11
SIL_WZ0 = 2.3
SIL_WZ1 = 3.1
SIL_WIN_C = rgb(150, 112, 52)
# gap of 1 m between barn and silo / shed reads as separate shapes; the far treeline is TREELINE

# --- round 3: lighting zones (breakers) ----------------------------------------------------
# zone_power[z] (engine list, 1 = on): 0 sales floor, 1 back room, 2 office + restroom,
# 3 canopy + outside. A zone without power is lit like light state 2 (emergency lights).
N_ZONES = 4
ZONE_T = [3 if ch in "=_,;IPAHhFT#" else 1 if ch in ":BXLQVEd" else 2 if ch in "orpO" else 0 for ch in LEGEND]

# --- round 3: front windows (window_set_state) ---------------------------------------------
# panes are 2 cells (1.2 m) wide, pane id = cx // 2 along row WIN_ROW; state 0 intact,
# 1 smashed (jagged hole), 2 boarded (plywood)
WIN_ROW = 13
N_WIN = MAP_W // 2
WIN_CELLS = [c for c in range(NC) if TYPE[c] == TY_WINDOW]
# hole outline per 1/16 of a pane: bottom / top height (m) of the hole, 0 0 = no hole
# hole outline at 16 points across a pane (linearly interpolated): bottom / top height (m); a
# rough ellipse around 1.6 m with a zigzag of glass teeth; outside the hole the pane is clear glass
_SH_E = [math.sqrt(max(0, 1 - ((k - 7.5) / 7.9) ** 2)) for k in range(16)]
SH_LO = [round(1.6 - 0.55 * _SH_E[k] * (1 - (0.22 if k % 2 == 1 else 0) - (0.3 if k in (5, 10) else 0)), 3) for k in range(16)]
SH_HI = [round(1.62 + 0.6 * _SH_E[k] * (1 - (0.2 if k % 2 == 0 else 0) - (0.35 if k in (3, 12) else 0)), 3) for k in range(16)]
SHARD_C = rgb(168, 188, 196)
PLY_SH = [(1 if ((k * 7) % 5 < 2) else 0) for k in range(32)]
WM_PLY = N_WM                   # two plywood shades appended to the wall materials (WALL_C)
_PLY_RGB = [(150, 118, 78), (138, 106, 68)]
PLY_C = [rgb(min(255, round(_PLY_RGB[m][0] * _LIT[L][0])), min(255, round(_PLY_RGB[m][1] * _LIT[L][1])),
             min(255, round(_PLY_RGB[m][2] * _LIT[L][2]))) if L < N_LIT else rgb(200, 160, 110)
         for L in range(NLP) for m in range(2)]
PLY_SEAM = rgb(40, 32, 22)

# --- round 3: flooding (flood_set) ---------------------------------------------------------
# water comes in under the back exit and spreads over the back-room floor; FLOOD_CELLS sorted
# by FLOOD_DIST (cells from the door); flood level 0..100 wets the first part of that order
_FL_OK = [1 if (TYPE[c] in (TY_BACK, TY_DOOR_EXIT) or MAP[c // MAP_W][c % MAP_W] == "d") and LO[c] < 0.5 else 0
          for c in range(NC)]
_FL_SRC = [41 * MAP_W + 9, 41 * MAP_W + 10]
_FL_D = [round(math.hypot(c % MAP_W - 9.5, c // MAP_W - 41) * 1.0 + ((c * 37) % 7) * 0.1, 2)
         if _FL_OK[c] == 1 and c // MAP_W >= 32 and MAP[c // MAP_W][c % MAP_W] != "d" else 999 for c in range(NC)]
_FL_C = [c for c in range(NC) if _FL_D[c] < 999]
FLOOD_CELLS = [c for k in range(240) for c in _FL_C if math.floor(_FL_D[c] * 4) == k]
N_FLOOD = len(FLOOD_CELLS)
_WATER_RGB = (30, 38, 46)
# WATER_C[L * 2 + far]: near water is dark, far water (grazing angle) mirrors more of the room
WATER_C = [rgb(min(255, round(_WATER_RGB[0] * (0.5 + 0.3 * f) + 60 * _LIT[L][0] * (0.5 + 0.35 * f))),
               min(255, round(_WATER_RGB[1] * (0.5 + 0.3 * f) + 66 * _LIT[L][1] * (0.5 + 0.35 * f))),
               min(255, round(_WATER_RGB[2] * (0.5 + 0.3 * f) + 76 * _LIT[L][2] * (0.5 + 0.35 * f)))) if L < N_LIT else
           rgb(round(_EMISSIVE[L - N_LIT][0] * 0.62), round(_EMISSIVE[L - N_LIT][1] * 0.6), round(_EMISSIVE[L - N_LIT][2] * 0.58))
           for L in range(NLP) for f in range(2)]
WATER_FAR = 2.6
SPOT_DRAIN_X, SPOT_DRAIN_Y = 19.5 * CELL, 39.5 * CELL                         # floor drain, back room

# --- round 3: shelf runs for shelf_shift (cell rectangles, inclusive) -------------------------
# 0-2 aisle shelves (north to south), 3-4 stock shelving, 5 box pallet
SHELF_X0 = [8, 8, 8, 4, 4, 15]
SHELF_Y0 = [18, 22, 26, 33, 37, 37]
SHELF_X1 = [27, 27, 27, 20, 12, 17]
SHELF_Y1 = [19, 23, 27, 34, 38, 39]
N_SHELF_RUNS = len(SHELF_X0)
TYPE_FIRST = [min([c for c in range(NC) if TYPE[c] == t], default=0) for t in range(N_TYPES)]

# --- camera ----------------------------------------------------------------------------
COLS = 120
COL_W = 480 / COLS
QUALITY_COLS = [96, 120, 160]
MAX_COLS = 160
FOV_PLANE = 0.77                # tan(75 deg / 2)
PROJ = 240 / FOV_PLANE          # pixels per meter at 1 m distance
MAX_STEPS = 80
NEAR = 0.05
MAX_OCC = 16                    # occlusion snapshots per column (object depth test)
FAR = 9999

# --- player ------------------------------------------------------------------------------
EYE = 1.62
CROUCH_EYE = 1.05
RADIUS = 0.25
WALK = 1.4                      # m/s
RUN = 3.2

# --- named spots (meters) ---------------------------------------------------------
# Shared by every module (DESIGN.md section 3). Defined from cell coordinates so they
# follow CELL: cell (cx, cy) center = ((cx + .5) * CELL, (cy + .5) * CELL). Heights (_Z) are meters.
SPOT_START_X, SPOT_START_Y, SPOT_START_YAW = 23 * CELL, 15.2 * CELL, 90        # inside the front doors
SPOT_FRONT_DOOR_X, SPOT_FRONT_DOOR_Y = 23 * CELL, 13.5 * CELL                  # double glass doors (row 13)
SPOT_REGISTER_X, SPOT_REGISTER_Y, SPOT_REGISTER_Z = 38.5 * CELL, 19.5 * CELL, 1.0   # on the counter
SPOT_CLERK_X, SPOT_CLERK_Y = 38.5 * CELL, 18.2 * CELL                            # where you stand to ring up
SPOT_QUEUE_X, SPOT_QUEUE_Y = 38.5 * CELL, 20.8 * CELL                           # first customer in line (next ones +0.7 y)
SPOT_PHONE_X, SPOT_PHONE_Y, SPOT_PHONE_Z = 43.5 * CELL, 19.5 * CELL, 1.0
SPOT_COFFEE_X, SPOT_COFFEE_Y, SPOT_COFFEE_Z = 4.4 * CELL, 17.5 * CELL, 0.95      # machine on the coffee counter, faces east
SPOT_CUPS_X, SPOT_CUPS_Y = 4.4 * CELL, 16.2 * CELL
SPOT_BACK_DOOR_X, SPOT_BACK_DOOR_Y = 32 * CELL, 31.5 * CELL # sales floor -> back room
SPOT_OFFICE_DOOR_X, SPOT_OFFICE_DOOR_Y = 33.5 * CELL, 37 * CELL
SPOT_RESTROOM_DOOR_X, SPOT_RESTROOM_DOOR_Y = 22.5 * CELL, 38 * CELL
SPOT_EXIT_X, SPOT_EXIT_Y = 10 * CELL, 42.5 * CELL                              # back exit to the alley
SPOT_PUNCH_X, SPOT_PUNCH_Y, SPOT_PUNCH_Z = 34.2 * CELL, 34 * CELL, 1.3         # punch clock, office west wall
SPOT_CCTV_X, SPOT_CCTV_Y, SPOT_CCTV_Z = 42 * CELL, 33 * CELL, 1.0            # monitor on the office desk
SPOT_CCTV_SEAT_X, SPOT_CCTV_SEAT_Y = 42 * CELL, 35.2 * CELL                     # stand here, look north (yaw 270)
SPOT_BREAKER_X, SPOT_BREAKER_Y, SPOT_BREAKER_Z = 44.4 * CELL, 39 * CELL, 1.4   # office east wall
SPOT_SINK_X, SPOT_SINK_Y = 19 * CELL, 32.5 * CELL                              # utility sink, back room north wall
SPOT_MOP_X, SPOT_MOP_Y = 20.8 * CELL, 32.7 * CELL                               # mop + bucket stand here
SPOT_PALLET_X, SPOT_PALLET_Y = 16.5 * CELL, 38 * CELL                          # stock boxes
SPOT_RESTOCK_X, SPOT_RESTOCK_Y, SPOT_RESTOCK_Z = 20.5 * CELL, 23.5 * CELL, 1.0 # empty shelf slot (aisle 2, south face)
SPOT_SPILL_X, SPOT_SPILL_Y = 16 * CELL, 24.5 * CELL                            # where the soda gets spilled
SPOT_TRASH_FRONT_X, SPOT_TRASH_FRONT_Y = 25.8 * CELL, 14.4 * CELL
SPOT_TRASH_COUNTER_X, SPOT_TRASH_COUNTER_Y = 35.2 * CELL, 14.6 * CELL
SPOT_DUMPSTER_X, SPOT_DUMPSTER_Y = 7.2 * CELL, 45.2 * CELL                       # alley behind the store
SPOT_SIGN_X, SPOT_SIGN_Y = 26.4 * CELL, 13.2 * CELL                               # open/closed sign in the window
SPOT_PHOTO_X, SPOT_PHOTO_Y, SPOT_PHOTO_Z = 4.5 * CELL, 33.5 * CELL, 1.2        # Danny's photo, back room shelf end
SPOT_NOTE_SCHEDULE_X, SPOT_NOTE_SCHEDULE_Y = 35 * CELL, 32.2 * CELL            # old schedule, office
SPOT_NOTE_CLIPPING_X, SPOT_NOTE_CLIPPING_Y = 24 * CELL, 32.4 * CELL            # newspaper clipping, back room
SPOT_SHED_X, SPOT_SHED_Y = 16 * CELL, 46.4 * CELL                                # Ray's storm shed door (padlocked), alley
PUMP_X = [11 * CELL, 14.5 * CELL, 33 * CELL, 36.5 * CELL]                                  # pump 1..4 (island row y = 3.5)
PUMP_Y = [7 * CELL, 7 * CELL, 7 * CELL, 7 * CELL]
RAY_GLIMPSE_X = [37.2 * CELL, 9.6 * CELL, 17.6 * CELL, 18.5 * CELL, 24.8 * CELL]                       # pump 4, left window, by his shed, back room, restroom
RAY_GLIMPSE_Y = [8.8 * CELL, 11.2 * CELL, 46.4 * CELL, 40.5 * CELL, 39.8 * CELL]
CCTV_X = [4 * CELL, 44 * CELL, 4 * CELL, 24 * CELL]                                     # cameras: pumps, floor, back room, alley (+ shed)
CCTV_Y = [3 * CELL, 14.6 * CELL, 32.8 * CELL, 43.4 * CELL]
CCTV_Z = [4.0, 2.8, 2.6, 3.0]
CCTV_YAW = [40, 150, 30, 165]
