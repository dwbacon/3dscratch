"""Content pass check (content + assets lead): the real engine, decor placements and the
story props, one view per 2 frames.

    bin/scratchpy run games/nightshift/dev/test_content.py --frames 30 --full --png out.png --png-every 2
"""

import math
from ..world import *
from ..engine import *
from ..player import *

# camera views: x, y (cells), yaw, pitch, light_level
_CV = [
    (38.5, 18.0, 90, -32, 0),     # 0 counter, clerk side: sticky note, radio, register, phone
    (7.5, 18.2, 180, -18, 0),     # 1 coffee station: condiments
    (23.0, 17.0, 270, -22, 0),    # 2 front door from inside: mat, umbrellas, emergency light
    (42.0, 35.4, 270, -24, 0),    # 3 office desk: quit note + drawer, lamp, clutter, frames
    (38.5, 35.5, 180, 0, 0),      # 4 office west wall: key hook, punch clock, emergency light
    (24.0, 34.2, 270, 2, 0),      # 5 back room: clipping on the corkboard, box stack
    (12.5, 39.8, 180, -12, 0),    # 6 back room SW: pallet, hand truck, extinguisher, exit
    (24.5, 39.5, 320, 0, 0),      # 7 restroom: towel dispenser, bin, sink
    (11.2, 43.8, 180, -25, 0),    # 8 alley: dumpster, torn bags, pill bottle
    (11.0, 44.6, 50, -8, 0),      # 9 shed: lantern, crate, cups; utility pole
    (24.0, 11.5, 235, 2, 0),      # 10 the lot: pumps 1-4 with numbers, squeegees, pole sign
    (33.0, 10.8, 330, 4, 0),      # 11 east lot: Sam's car, light pole, route sign
    (30.0, 27.0, 270, 4, 2),      # 12 emergency lights over the back door
    (40.0, 22.0, 250, -8, 0),     # 13 counter, customer side: candy rack, jerky, lottery
    (8.0, 9.0, 225, 14, 0),       # 14 west lot: light pole + camera
    (10.0, 45.5, 270, 0, 0),      # 15 alley -> closed exit door (objects behind it must not show)
    (39.0, 35.0, 230, 0, 0),      # 16 office: frames over the desk, clutter
    # round 3 placements (MODELS)
    (36.5, 17.5, 180, -20, 0),    # 17 clerk side, west: lotto case on the counter leg
    (40.0, 18.0, 270, 4, 0),      # 18 cigarette display behind the clerk
    (40.0, 17.6, 90, -40, 0),     # 19 counter: scanner, pump console, receipts, polaroid, log
    (7.5, 16.8, 180, -15, 0),     # 20 coffee counter: roller grill, spare pot
    (27.5, 38.0, 90, -15, 0),     # 21 restroom: toilet, paper dispenser, spray bottle
    (38.0, 38.0, 160, -18, 0),    # 22 office: Lost & Found box
    (30.0, 35.5, 270, 0, 0),      # 23 back room north wall: staff photos, height marks
    (8.0, 36.5, 290, -5, 0),      # 24 back room: shelf labels, plywood
    (5.5, 39.5, 220, -10, 0),     # 25 back room SW: Danny's box, witness poster
    (31.0, 6.0, 270, 2, 0),       # 26 lot edge: memorial, road, far house
    (8.0, 21.0, 180, 0, 0),       # 27 west wall: community board
]
CV_X = [c[0] for c in _CV]
CV_Y = [c[1] for c in _CV]
CV_YAW = [c[2] for c in _CV]
CV_P = [c[3] for c in _CV]
CV_L = [c[4] for c in _CV]
N_CV = len(_CV)

K_REGISTER_, K_PHONE_, K_COFFEE_, K_CUP_, K_PUMP_, K_MONITOR_, K_PUNCH_, K_DUMP_, K_TRASH_ = 8, 13, 6, 7, 11, 12, 18, 16, 10


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


def sfx(name):
    pass


def place_props():
    i = spawn_obj(K_REGISTER_, SPOT_REGISTER_X, SPOT_REGISTER_Y, 270)
    obj_z[i] = SPOT_REGISTER_Z
    i = spawn_obj(K_PHONE_, SPOT_PHONE_X, SPOT_PHONE_Y, 270)
    obj_z[i] = SPOT_PHONE_Z
    i = spawn_obj(K_COFFEE_, SPOT_COFFEE_X, SPOT_COFFEE_Y, 0)
    obj_z[i] = SPOT_COFFEE_Z
    i = spawn_obj(K_CUP_, SPOT_CUPS_X, SPOT_CUPS_Y, 0)
    obj_z[i] = SPOT_COFFEE_Z
    obj_pose[i] = 1
    for p in range(4):
        i = spawn_obj(K_PUMP_, PUMP_X[p], PUMP_Y[p], 90)
        obj_z[i] = 0.15
    i = spawn_obj(K_MONITOR_, SPOT_CCTV_X, SPOT_CCTV_Y, 90)
    obj_z[i] = SPOT_CCTV_Z
    i = spawn_obj(K_PUNCH_, SPOT_PUNCH_X, SPOT_PUNCH_Y, 0)
    obj_z[i] = SPOT_PUNCH_Z - 0.15
    i = spawn_obj(K_DUMP_, SPOT_DUMPSTER_X, SPOT_DUMPSTER_Y, 270)
    obj_pose[i] = 1
    i = spawn_obj(K_TRASH_, SPOT_TRASH_FRONT_X, SPOT_TRASH_FRONT_Y, 90)
    i = spawn_obj(56, SPOT_REGISTER_X - 0.25, SPOT_REGISTER_Y + 0.1, 270)      # coins (wiring preview)
    i = spawn_obj(58, SPOT_SPILL_X - 0.35, SPOT_SPILL_Y + 0.2, 30)             # soda cup (wiring preview)
    add_decal(SPOT_SPILL_X, SPOT_SPILL_Y, 0.6, 0x8A5A20, 80)


with sprite("Game", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global dt, light_level, flashlight_on, px, py, yaw, pitch, vm_kind
        engine_init()
        player_init()
        light_level = 0
        flashlight_on = 0
        dt = 1 / 30
        place_props()
        f = 0
        while True:
            v = f // 2
            if v < N_CV:
                px = CV_X[v] * CELL
                py = CV_Y[v] * CELL
                yaw = CV_YAW[v]
                pitch = CV_P[v]
                light_level = CV_L[v]
            vm_kind = -1
            player_update()
            render_world()
            f += 1
