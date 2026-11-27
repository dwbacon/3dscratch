"""Renderer test scene (agent A).

  bin/scratchpy run games/nightshift/dev/test_renderer.py --frames 40 --full --png out.png --png-every 2

Scripted camera: view v = frame // 2 (one PNG per view with --png-every 2).
Objects and decals are placed around the store; views cover the light states
and the flashlight. Arrow keys / WASD move freely after the script ends.
"""

import math
from ..world import *
from ..engine import *
from ..player import *

# camera views: x, y (cells), yaw, pitch, light_level, flashlight
VIEW_X = [23.0, 23.0, 6.0, 15.0, 38.5, 23.0, 30.0, 10.0, 25.5, 40.0, 15.0, 15.0, 15.0, 23.0, 9.5, 24.5]
VIEW_Y = [16.0, 20.5, 21.0, 25.0, 17.0, 16.0, 29.0, 36.5, 39.5, 38.0, 25.0, 25.0, 25.0, 9.0, 44.5, 16.0]
VIEW_YAW = [270, 180, 0, 0, 90, 90, 200, 0, 270, 300, 0, 0, 0, 90, 270, 300]
VIEW_PITCH = [0, 0, -5, -10, -15, 0, 0, 0, -10, -10, -10, -10, -10, 0, 0, 0]
VIEW_LIGHT = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 3, 3, 0, 0, 0]
VIEW_FLASH = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0]


RK_CUSTOMER, RK_RAY, RK_BODY, RK_COP = 0, 1, 2, 3
RK_MOP, RK_BUCKET, RK_COFFEE_MACHINE, RK_CUP, RK_REGISTER, RK_BOX, RK_TRASHCAN = 4, 5, 6, 7, 8, 9, 10
RK_PUMP, RK_MONITOR, RK_PHONE, RK_CAR, RK_BAG, RK_DUMPSTER, RK_PHOTO = 11, 12, 13, 14, 15, 16, 17


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


def sfx(name):
    pass


def place_scene():
    i = spawn_obj(RK_CUSTOMER, 30 * CELL, 25 * CELL, 180)
    obj_c1[i] = 1
    obj_c2[i] = 6
    obj_c3[i] = 12
    i = spawn_obj(RK_CUSTOMER, 12 * CELL, 21 * CELL, 0)
    obj_c1[i] = 9
    obj_c2[i] = 4
    obj_c3[i] = 13
    obj_anim[i] = 0.8
    i = spawn_obj(RK_RAY, 37.2 * CELL, 8.8 * CELL, 90)
    i = spawn_obj(RK_REGISTER, SPOT_REGISTER_X, SPOT_REGISTER_Y, 270)
    obj_z[i] = SPOT_REGISTER_Z
    i = spawn_obj(RK_COFFEE_MACHINE, SPOT_COFFEE_X, SPOT_COFFEE_Y, 0)
    obj_z[i] = SPOT_COFFEE_Z
    i = spawn_obj(RK_BUCKET, 17 * CELL, 26 * CELL, 30)
    i = spawn_obj(RK_MOP, 17.6 * CELL, 26.3 * CELL, 0)
    i = spawn_obj(RK_TRASHCAN, SPOT_TRASH_FRONT_X, SPOT_TRASH_FRONT_Y, 0)
    i = spawn_obj(RK_BOX, 21 * CELL, 25 * CELL, 20)
    i = spawn_obj(RK_CAR, 21 * CELL, 5 * CELL, 0)
    obj_c1[i] = 0
    for p in range(4):
        i = spawn_obj(RK_PUMP, PUMP_X[p], PUMP_Y[p], 90)
        obj_z[i] = 0.15
    i = spawn_obj(RK_DUMPSTER, SPOT_DUMPSTER_X, SPOT_DUMPSTER_Y, 90)
    add_decal(SPOT_SPILL_X, SPOT_SPILL_Y, 0.45, 0x8A5A20, 70)
    add_decal(16 * CELL, 20.5 * CELL, 0.35, 0x7090B0, 50)
    add_decal(14 * CELL, 25 * CELL, 0.3, 0x700000, 80)


with sprite("Game", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global dt, light_level, flashlight_on, px, py, yaw, pitch, vm_kind
        engine_init()
        player_init()
        light_level = 0
        flashlight_on = 0
        dt = 1 / 30
        place_scene()
        f = 0
        while True:
            v = f // 2
            if v < len(VIEW_X):
                px = VIEW_X[v] * CELL
                py = VIEW_Y[v] * CELL
                yaw = VIEW_YAW[v]
                pitch = VIEW_PITCH[v]
                light_level = VIEW_LIGHT[v]
                flashlight_on = VIEW_FLASH[v]
            if v == 13:
                set_door(0, 0)
                set_door(1, 0)
            vm_kind = 61 if v == 3 else (65 if v == 12 else -1)
            player_update()
            render_world()
            pick_center(2.5)
            if v == 4 and f % 2 == 1:
                print("pick", pick_obj, pick_cell, round(pick_dist, 2))
            f += 1
