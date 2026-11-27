"""LAST STOP world data: the gas station map and per-cell geometry.

Everything here is compile-time data (UPPER_CASE): no blocks.
Units are meters; one map cell is CELL = 0.6 m. See DESIGN.md section 3.

Each cell type has
  lo    top of the solid part standing on the floor (0 = open floor)
  hi    bottom of the solid part hanging from above (ceiling / header)
  roof  top of the hanging part, so headers seen from outside have a thickness
  sky   1 = open to the night sky above (no ceiling drawn)
A full wall has lo >= hi.
"""

import math
from art import *

CELL = 0.6
MAP = [
    "================================================",
    "================================================",
    "________________________________________________",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    ",,,,,,;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;,,,,,,",
    ",,,,,,;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;,,,,,,",
    ",,,,,,;;;;IIIIII;;;;;;;;;;;;;;;;IIIIII;;;;,,,,,,",
    ",,,,,,;;;;IIIIII;;;;;;;;;;;;;;;;IIIIII;;;;,,,,,,",
    ",,,,,,;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;,,,,,,",
    ",,,,,,;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;,,,,,,",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    "________________________________________________",
    ",,WGGGGGGGGGGGGGGGGGGDDDDGGGGGGGGGGGWWWWWWWWWW,,",
    ",,W.................................RRRRRRRRRW,,",
    ",,WMM........................................W,,",
    ",,WMM............................K...........W,,",
    ",,WMM............................K...........W,,",
    ",,WMM...SSSSSSSSSSSSSSSSSSSS.....K...........W,,",
    ",,WMM...SSSSSSSSSSSSSSSSSSSS.....KKKKKKKKKKKKW,,",
    ",,W..........................................W,,",
    ",,W..........................................W,,",
    ",,W.....SSSSSSSSSSSSSSSSSSSS.................W,,",
    ",,W.....SSSSSSSSSSSSSSSSSSSS.................W,,",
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
    ",,W::::::::::::XXX::::wrrrrrrw:::woooooooooooW,,",
    ",,W:::::::::::::::::::wrrrrrrw:::woooooooooooW,,",
    ",,W:::::::::::::::::::wrrrrrrw:::woooooooooooW,,",
    ",,WWWWWWWEEWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW,,",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    ",,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,",
    "################################################",
]
MAP_W = len(MAP[0])
MAP_H = len(MAP)
NC = MAP_W * MAP_H

# cell types, in legend order
LEGEND = "=_,;IWwGDdE.:orSCMKRBX#"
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
_TROFFER_X = [5, 11, 17, 23, 29, 35, 41]
_TROFFER_Y = [16, 20, 24, 28]
_CANOPY_X = [9, 15, 21, 27, 33, 39]
_CANOPY_Y = [5, 8]
_LIGHTS = ([(x + 1.0, y + 0.5, 3.25, 1.25, 1.3, 1.34, 4.0, 8.0, 0, 1.0) for y in _TROFFER_Y for x in _TROFFER_X] +
           [(x + 0.5, y + 0.5, 4.72, 2.6, 2.6, 2.6, 3.0, 8.5, 1, 3.0) for y in _CANOPY_Y for x in _CANOPY_X] +
           [(8.5, 35.5, 2.75, 2.6, 2.0, 1.3, 3.0, 7.0, 2, 1.0), (19.5, 33.5, 2.75, 2.6, 2.0, 1.3, 3.0, 7.0, 2, 1.0),
            (26.5, 39.5, 2.75, 2.0, 1.5, 1.0, 2.6, 6.0, 2, 1.0), (12.5, 40.0, 2.75, 1.6, 1.2, 0.8, 2.4, 5.0, 2, 1.0)] +
           [(38.5, 37.5, 2.85, 1.7, 1.8, 1.85, 3.2, 7.0, 3, 1.0), (25.5, 38.5, 2.65, 1.5, 1.6, 1.6, 2.6, 5.0, 3, 1.0)] +
           [(x + 0.5, 29.4, 1.2, 0.3, 0.45, 0.56, 1.2, 3.0, 4, 1.0) for x in range(4, 30, 3)] +
           [(9.5, 43.05, 3.0, 1.8, 1.1, 0.44, 2.6, 8.0, 5, 1.0)] +
           [(41.5, 33.6, 1.45, 1.6, 1.25, 0.7, 1.3, 4.5, 6, 1.0)] +
           [(23.0, 14.2, 2.55, 2.4, 0.56, 0.28, 2.4, 7.0, 7, 1.0), (10.0, 41.6, 2.4, 2.4, 0.56, 0.28, 2.4, 7.0, 7, 1.0),
            (32.0, 30.4, 2.6, 2.0, 0.48, 0.24, 2.2, 6.0, 7, 1.0), (34.6, 36.5, 2.4, 1.8, 0.44, 0.22, 2.0, 6.0, 7, 1.0)] +
           [(x + 0.5, 12.4, 2.2, 0.07, 0.085, 0.13, 3.0, 7.0, 8, 0.5) for x in range(4, 45, 5)] +
           [(x + 0.5, 12.7, 3.4, 1.3, 1.25, 1.12, 2.0, 5.0, 1, 2.0) for x in range(5, 44, 6)])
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
         (min((1 if (LO[q] <= z and z <= HI[q]) else 0)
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
# floors: 3 variants per type (0 = far average, 1/2 = near checker or mottling)
_FLOOR_VAR = [0.13 if LEGEND[t] in ".r" else 0.05 if LEGEND[t] in ":,;=o" else 0.0 for t in range(N_TYPES)]
N_FM = N_TYPES * 3
FM = [TYPE[c] * 3 + 1 + ((c % MAP_W + c // MAP_W) % 2 if LEGEND[TYPE[c]] in ".r" else
                         (((c % MAP_W) * 7 + (c // MAP_W) * 13 + (c % MAP_W) * (c // MAP_W)) % 5 > 2))
      for c in range(NC)]
_FMAT_RGB = [list([_FLOOR_RGB[m // 3][ch] * (1 + (0 if m % 3 == 0 else _FLOOR_VAR[m // 3] if m % 3 == 1
                                                 else -_FLOOR_VAR[m // 3])) for ch in range(3)])
             for m in range(N_FM)]
# ceilings: 2 panel variants per type + fixture lenses
N_CM = N_TYPES * 2 + 2
CM_LENS = N_TYPES * 2
CM_BULB = N_TYPES * 2 + 1
CM = [CM_LENS if (FIXTURE[c] >= 0 and _FIXTURES[FIXTURE[c]][4] != E_WARM) else CM_BULB if FIXTURE[c] >= 0 else
      TYPE[c] * 2 + ((c % MAP_W + c // MAP_W) % 2) for c in range(NC)]
CMF = [CM[c] if FIXTURE[c] >= 0 else TYPE[c] * 2 for c in range(NC)]
_CMAT_RGB = ([list([_CEIL_RGB[m // 2][ch] * (0.97 if m % 2 == 1 else 1.0) for ch in range(3)]) for m in range(N_TYPES * 2)] +
             [(150, 154, 160), (120, 110, 90)])
# walls (flat): one per type, then door panels and glass frame
WM_DOOR_WOOD = N_TYPES
WM_DOOR_STEEL = N_TYPES + 1
WM_FRAME = N_TYPES + 2
WM_KICK = N_TYPES + 3
N_WM = N_TYPES + 4
_WMAT_RGB = _WALL_RGB + [(128, 92, 60), (96, 100, 104), (70, 74, 78), (120, 124, 128)]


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
# tiles: TILE4[key * 4 + variant]; key = TILE_KEY[cell] (its type, or N_TYPES for the
# office desk). -2 = W/w wall, textured by the room it faces: WFACE_TILE. The variant
# is hashed per meter of wall at runtime, so 1 m tiles are never cut at cell edges.
TILE_KEY = [N_TYPES if (MAP[c // MAP_W][c % MAP_W] == "K" and c // MAP_W >= 31) else TYPE[c] for c in range(NC)]
TILE4 = [(-2 if t in (TY_EXT_WALL, TY_INT_WALL) else TYPE_WALL_TILE_ALT[t][h]) for t in range(N_TYPES) for h in range(4)] + [T_DESK] * 4
# WFACE_TILE[((t == w) * N_TYPES + facing floor type) * 4 + variant]
WFACE_TILE = [FACE_WALL_TILE_ALT[f][h] if FACE_WALL_TILE_ALT[f][h] >= 0 else
              (FACE_WALL_TILE[f] if FACE_WALL_TILE[f] >= 0 else TYPE_WALL_TILE[TY_INT_WALL if w == 1 else TY_EXT_WALL])
              for w in range(2) for f in range(N_TYPES) for h in range(4)]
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
PUMP_X = [11 * CELL, 14.5 * CELL, 33 * CELL, 36.5 * CELL]                                  # pump 1..4 (island row y = 3.5)
PUMP_Y = [7 * CELL, 7 * CELL, 7 * CELL, 7 * CELL]
RAY_GLIMPSE_X = [37.2 * CELL, 9.6 * CELL, 12.5 * CELL, 18.5 * CELL, 24.8 * CELL]                       # pump 4, left window, alley, back room, restroom
RAY_GLIMPSE_Y = [8.8 * CELL, 11.2 * CELL, 44.5 * CELL, 40.5 * CELL, 39.8 * CELL]
CCTV_X = [4 * CELL, 44 * CELL, 4 * CELL, 2.4 * CELL]                                     # cameras: pumps, floor, back room, alley
CCTV_Y = [3 * CELL, 14.6 * CELL, 32.8 * CELL, 46.8 * CELL]
CCTV_Z = [4.0, 2.8, 2.6, 3.0]
CCTV_YAW = [40, 150, 30, 10]
