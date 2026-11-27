"""LAST STOP world data: the gas station map and per-cell geometry.

Everything here is compile-time data (UPPER_CASE): no blocks.
Units are meters; one map cell is CELL = 0.5 m. See DESIGN.md section 3.

Each cell type has
  lo    top of the solid part standing on the floor (0 = open floor)
  hi    bottom of the solid part hanging from above (ceiling / header)
  roof  top of the hanging part, so headers seen from outside have a thickness
  sky   1 = open to the night sky above (no ceiling drawn)
A full wall has lo >= hi.
"""

import math

CELL = 0.5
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
    ",,W..............................K..RRRRRRRRRW,,",
    ",,WMM............................K...........W,,",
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
    ",,WwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwddwwwW,,",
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

# cell types, in legend order
LEGEND = "=_,;IWwGDdE.:orSCMKRBX#"
#            lo     hi    roof  sky  floor rgb          wall rgb            ceiling rgb
_TYPES = [
    (0.0,  99.0, 99.0, 1, (34, 36, 40),   (0, 0, 0),       (0, 0, 0)),        # = road
    (0.12, 99.0, 99.0, 1, (92, 92, 90),   (110, 110, 106), (0, 0, 0)),        # _ curb / sidewalk
    (0.0,  99.0, 99.0, 1, (48, 50, 54),   (0, 0, 0),       (0, 0, 0)),        # , asphalt
    (0.0,  4.5,  5.0,  0, (52, 54, 58),   (200, 200, 196), (210, 212, 214)),  # ; under canopy
    (0.15, 4.5,  5.0,  0, (120, 120, 116), (140, 140, 136), (210, 212, 214)), # I pump island
    (3.4,  0.0,  3.4,  1, (0, 0, 0),      (176, 170, 160), (0, 0, 0)),        # W exterior wall
    (3.0,  0.0,  3.0,  0, (0, 0, 0),      (196, 200, 190), (0, 0, 0)),        # w interior wall
    (0.9,  2.3,  3.4,  0, (0, 0, 0),      (150, 146, 138), (200, 204, 206)),  # G window (sill + header)
    (0.0,  2.1,  3.4,  0, (150, 150, 146), (120, 130, 136), (200, 204, 206)), # D front door frame
    (0.0,  2.1,  3.0,  0, (150, 150, 146), (150, 120, 90),  (200, 204, 206)), # d interior door frame
    (0.0,  2.1,  3.4,  0, (110, 108, 104), (110, 100, 92),  (180, 182, 184)), # E back exit frame
    (0.0,  3.0,  3.4,  0, (206, 206, 200), (0, 0, 0),       (226, 228, 230)), # . store floor
    (0.0,  2.8,  3.4,  0, (128, 126, 122), (0, 0, 0),       (170, 170, 168)), # : back room
    (0.0,  2.8,  3.4,  0, (82, 86, 104),  (0, 0, 0),       (190, 190, 186)),  # o office carpet
    (0.0,  2.6,  3.4,  0, (170, 186, 190), (0, 0, 0),       (210, 214, 216)), # r restroom tile
    (1.6,  3.0,  3.4,  0, (206, 206, 200), (176, 60, 56),   (226, 228, 230)), # S aisle shelf
    (2.1,  3.0,  3.4,  0, (206, 206, 200), (90, 110, 130),  (226, 228, 230)), # C cooler
    (0.95, 3.0,  3.4,  0, (206, 206, 200), (120, 84, 58),   (226, 228, 230)), # M coffee counter
    (1.0,  3.0,  3.4,  0, (206, 206, 200), (150, 110, 70),  (226, 228, 230)), # K counter / desk
    (1.9,  3.0,  3.4,  0, (206, 206, 200), (60, 60, 70),    (226, 228, 230)), # R cigarette rack
    (2.0,  2.8,  3.4,  0, (128, 126, 122), (90, 96, 104),   (170, 170, 168)), # B stock shelving
    (1.1,  2.8,  3.4,  0, (128, 126, 122), (170, 130, 80),  (170, 170, 168)), # X box pallet
    (9.0,  0.0,  9.0,  1, (0, 0, 0),      (6, 7, 9),       (0, 0, 0)),        # # void (dark)
]
N_TYPES = len(_TYPES)

TYPE = [LEGEND.index(MAP[y][x]) for y in range(MAP_H) for x in range(MAP_W)]
LO = [_TYPES[t][0] for t in TYPE]
HI = [_TYPES[t][1] for t in TYPE]
ROOF = [_TYPES[t][2] for t in TYPE]
SKY = [_TYPES[t][3] for t in TYPE]
SOLID = [1 if _TYPES[t][0] > 0.4 else 0 for t in TYPE]

# --- lighting ------------------------------------------------------------------------
# Distance darkening toward a night color, and 4 face directions (+x, -x, +y, -y).
FOG_LEVELS = 12
FOG_STEP = 1.6                  # meters per level
NIGHT_R, NIGHT_G, NIGHT_B = 10, 12, 18
FACE_LIGHT = [100, 72, 88, 80]

FLOOR_RGB = [t[4] for t in _TYPES]
WALL_RGB = [t[5] for t in _TYPES]
CEIL_RGB = [t[6] for t in _TYPES]

# FLOOR_C[fog * N_TYPES + type], CEIL_C[...], WALL_C[(face * FOG_LEVELS + fog) * N_TYPES + type]
FLOOR_C = [rgb(round(FLOOR_RGB[t][0] + (NIGHT_R - FLOOR_RGB[t][0]) * f / FOG_LEVELS),
               round(FLOOR_RGB[t][1] + (NIGHT_G - FLOOR_RGB[t][1]) * f / FOG_LEVELS),
               round(FLOOR_RGB[t][2] + (NIGHT_B - FLOOR_RGB[t][2]) * f / FOG_LEVELS))
           for f in range(FOG_LEVELS) for t in range(N_TYPES)]
CEIL_C = [rgb(round(CEIL_RGB[t][0] * 0.92 + (NIGHT_R - CEIL_RGB[t][0] * 0.92) * f / FOG_LEVELS),
              round(CEIL_RGB[t][1] * 0.92 + (NIGHT_G - CEIL_RGB[t][1] * 0.92) * f / FOG_LEVELS),
              round(CEIL_RGB[t][2] * 0.92 + (NIGHT_B - CEIL_RGB[t][2] * 0.92) * f / FOG_LEVELS))
          for f in range(FOG_LEVELS) for t in range(N_TYPES)]
WALL_C = [rgb(round(WALL_RGB[t][0] * FACE_LIGHT[s] / 100 + (NIGHT_R - WALL_RGB[t][0] * FACE_LIGHT[s] / 100) * f / FOG_LEVELS),
              round(WALL_RGB[t][1] * FACE_LIGHT[s] / 100 + (NIGHT_G - WALL_RGB[t][1] * FACE_LIGHT[s] / 100) * f / FOG_LEVELS),
              round(WALL_RGB[t][2] * FACE_LIGHT[s] / 100 + (NIGHT_B - WALL_RGB[t][2] * FACE_LIGHT[s] / 100) * f / FOG_LEVELS))
          for s in range(4) for f in range(FOG_LEVELS) for t in range(N_TYPES)]
NIGHT_SKY = rgb(8, 10, 16)

# --- camera ----------------------------------------------------------------------------
COLS = 120
COL_W = 480 / COLS
FOV_PLANE = 0.77                # tan(75 deg / 2)
PROJ = 240 / FOV_PLANE          # pixels per meter at 1 m distance
MAX_STEPS = 72
NEAR = 0.05

# --- player ------------------------------------------------------------------------------
EYE = 1.62
CROUCH_EYE = 1.05
RADIUS = 0.25
WALK = 1.4                      # m/s
RUN = 3.2

# --- named spots (meters) ---------------------------------------------------------
# Shared by every module (DESIGN.md section 3). Cell (cx, cy) center = ((cx + .5) * CELL, (cy + .5) * CELL).
SPOT_START_X, SPOT_START_Y, SPOT_START_YAW = 11.5, 7.6, 90        # inside the front doors
SPOT_FRONT_DOOR_X, SPOT_FRONT_DOOR_Y = 11.5, 6.75                  # double glass doors (row 13)
SPOT_REGISTER_X, SPOT_REGISTER_Y, SPOT_REGISTER_Z = 19.25, 9.75, 1.0   # on the counter
SPOT_CLERK_X, SPOT_CLERK_Y = 19.25, 9.1                            # where you stand to ring up
SPOT_QUEUE_X, SPOT_QUEUE_Y = 19.25, 10.4                           # first customer in line (next ones +0.7 y)
SPOT_PHONE_X, SPOT_PHONE_Y, SPOT_PHONE_Z = 21.75, 9.75, 1.0
SPOT_COFFEE_X, SPOT_COFFEE_Y, SPOT_COFFEE_Z = 2.2, 8.75, 0.95      # machine on the coffee counter, faces east
SPOT_CUPS_X, SPOT_CUPS_Y = 2.2, 8.1
SPOT_BACK_DOOR_X, SPOT_BACK_DOOR_Y = 20.5, 15.75                   # sales floor -> back room
SPOT_OFFICE_DOOR_X, SPOT_OFFICE_DOOR_Y = 16.75, 18.5
SPOT_RESTROOM_DOOR_X, SPOT_RESTROOM_DOOR_Y = 11.25, 19.0
SPOT_EXIT_X, SPOT_EXIT_Y = 5.0, 21.25                              # back exit to the alley
SPOT_PUNCH_X, SPOT_PUNCH_Y, SPOT_PUNCH_Z = 17.1, 17.0, 1.3         # punch clock, office west wall
SPOT_CCTV_X, SPOT_CCTV_Y, SPOT_CCTV_Z = 21.0, 16.5, 1.0            # monitor on the office desk
SPOT_CCTV_SEAT_X, SPOT_CCTV_SEAT_Y = 21.0, 17.6                     # stand here, look north (yaw 270)
SPOT_BREAKER_X, SPOT_BREAKER_Y, SPOT_BREAKER_Z = 22.2, 19.5, 1.4   # office east wall
SPOT_SINK_X, SPOT_SINK_Y = 9.5, 16.25                              # utility sink, back room north wall
SPOT_MOP_X, SPOT_MOP_Y = 10.4, 16.35                               # mop + bucket stand here
SPOT_PALLET_X, SPOT_PALLET_Y = 8.25, 19.0                          # stock boxes
SPOT_RESTOCK_X, SPOT_RESTOCK_Y, SPOT_RESTOCK_Z = 10.25, 11.75, 1.0 # empty shelf slot (aisle 2, south face)
SPOT_SPILL_X, SPOT_SPILL_Y = 8.0, 12.25                            # where the soda gets spilled
SPOT_TRASH_FRONT_X, SPOT_TRASH_FRONT_Y = 12.9, 7.2
SPOT_TRASH_COUNTER_X, SPOT_TRASH_COUNTER_Y = 17.6, 7.3
SPOT_DUMPSTER_X, SPOT_DUMPSTER_Y = 3.6, 22.6                       # alley behind the store
SPOT_SIGN_X, SPOT_SIGN_Y = 13.2, 6.6                               # open/closed sign in the window
SPOT_PHOTO_X, SPOT_PHOTO_Y, SPOT_PHOTO_Z = 2.25, 16.75, 1.2        # Danny's photo, back room shelf end
SPOT_NOTE_SCHEDULE_X, SPOT_NOTE_SCHEDULE_Y = 17.5, 16.1            # old schedule, office
SPOT_NOTE_CLIPPING_X, SPOT_NOTE_CLIPPING_Y = 12.0, 16.2            # newspaper clipping, back room
PUMP_X = [5.5, 7.25, 16.5, 18.25]                                  # pump 1..4 (island row y = 3.5)
PUMP_Y = [3.5, 3.5, 3.5, 3.5]
RAY_GLIMPSE_X = [18.6, 4.8, 3.0, 14.2, 12.4]                       # pump 4, left window, alley, back room, restroom
RAY_GLIMPSE_Y = [4.4, 5.6, 23.2, 20.6, 19.9]
CCTV_X = [2.0, 22.0, 2.0, 1.2]                                     # cameras: pumps, floor, back room, alley
CCTV_Y = [1.5, 7.3, 16.4, 23.4]
CCTV_Z = [4.0, 2.8, 2.6, 3.0]
CCTV_YAW = [40, 150, 30, 10]
