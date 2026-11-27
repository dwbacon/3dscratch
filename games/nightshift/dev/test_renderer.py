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

# camera views (contact sheet order): x, y (cells), yaw, pitch, light_level, flashlight, act, z (0 = eye)
VIEW_X = [6.0, 23.0, 38.5, 9.0, 30.0, 17.0, 12.0, 39.0, 40.0, 23.6, 10.0, 24.0, 18.0, 23.0, 15.0, 15.0, 12.0, 10.0, 26.0, 26.5, 13.0, 5.5, 36.0, 36.0, 42.0, 44.0, 6.0, 26.0, 13.5, 18.5, 19.0, 34.0, 31.0, 15.0, 14.5, 11.2, 42.0]
VIEW_Y = [21.0, 16.0, 23.5, 17.0, 28.6, 40.2, 36.0, 38.5, 36.0, 37.6, 43.6, 43.4, 8.5, 9.0, 25.0, 25.0, 15.5, 39.5, 37.6, 15.5, 24.7, 25.5, 10.2, 0.6, 9.0, 0.8, 21.0, 37.6, 16.5, 10.5, 40.5, 30.0, 11.5, 10.5, 36.5, 20.6, 20.6]
VIEW_YAW = [0, 270, 270, 180, 195, 185, 0, 290, 110, 40, 62, 165, 90, 270, 0, 0, 270, 90, 0, 270, 20, 235, 55, 255, 312, 235, 0, 180, 270, 90, 185, 200, 280, 90, 228, 0, 40]
VIEW_PITCH = [-5, 0, -12, -8, -4, -6, -6, -8, -8, -8, -4, -18, 4, 0, -10, -10, 0, 0, -4, 0, -35, -5, -3, 0, 2, -2, -5, -4, 6, 4, -14, -4, 0, 4, 6, 4, 6]
VIEW_LIGHT = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
VIEW_FLASH = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
VIEW_ACT = [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3, 3, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
VIEW_Z = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3.0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
# 34 shelf labels (ENVP_POSE) | 35 customer with Ray's face (obj_pose 4) | 36 staff photos
# 23 road from the shoulder | 24 forecourt NE (barn, silo) | 25 road west | 26 aisle 2 shifted | 27 restroom door sealed | 28 smashed window (inside) | 29 boarded window | 30 flooded back room | 31 sales floor breaker off | 32 cars on Route 9 | 33 smashed (outside)
# 0 sales floor aisle | 1 front windows from inside | 2 counter | 3 coffee bar + magazines | 4 coolers | 5 back room: lockers, chem cage | 6 back room aisle | 7 office desk | 8 office filing | 9 restroom stall | 10 alley + shed | 11 alley CCTV | 12 forecourt: storefront logo | 13 forecourt: pumps | 14 blackout + flashlight | 15 emergency lights | 16 act 3: handprints | 17 act 3: DANNY door | 18 act 3: mirror | 19 window decals | 20 decals | 21 magazine rack | 22 propane cage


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
    add_decal(SPOT_SPILL_X, SPOT_SPILL_Y, 0.6, 0x5A2E14, 90)       # soda (textured)
    add_decal(16 * CELL, 20.5 * CELL, 0.35, 0x8C9CA4, 30)           # mop streak (flat)
    add_decal(14 * CELL, 25.5 * CELL, 0.45, 0x60080A, 85)           # blood (textured)
    add_decal(20 * CELL, 25.5 * CELL, 0.12, 0x60080A, 75)           # drop (flat)
    i = spawn_obj(RK_RAY, RAY_GLIMPSE_X[1], RAY_GLIMPSE_Y[1], 90)
    i = spawn_obj(RK_RAY, RAY_GLIMPSE_X[2], RAY_GLIMPSE_Y[2], 200)
    global tst_face
    tst_face = spawn_obj(RK_CUSTOMER, 13.2 * CELL, 20.6 * CELL, 180)
    obj_c1[tst_face] = 2
    obj_c3[tst_face] = 3
    i = spawn_obj(RK_CAR, 12.0, ROAD_LANE_Y[0], 0)
    obj_c1[i] = 1
    i = spawn_obj(RK_CAR, 20.0, ROAD_LANE_Y[1], 180)
    obj_c1[i] = 7
    i = spawn_obj(RK_CUSTOMER, 27 * CELL, 14.6 * CELL, 90)
    obj_c1[i] = 3
    obj_c2[i] = 1
    obj_c3[i] = 2


def world_setup(v):
    """Round-3 map mutations for views 26-33 (each view starts from the original map)."""
    map_snapshot()
    if v == 26:
        shelf_shift(1, 0, 1)
    if v == 27:
        map_set_cell(21, 37, TY_INT_WALL)
        map_set_cell(21, 38, TY_INT_WALL)
    if v == 28 or v == 33:
        window_set_state(6, 1)
        window_set_state(7, 1)
    if v == 29:
        window_set_state(9, 2)
    if v == 30:
        flood_set(60)
    if v == 31:
        zone_set_power(0, 0)
    obj_pose[tst_face] = 4 if v == 35 else 0


with sprite("Game", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global dt, light_level, flashlight_on, px, py, yaw, pitch, vm_kind, act, cam_z
        engine_init()
        player_init()
        light_level = 0
        flashlight_on = 0
        act = 1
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
                act = VIEW_ACT[v]
            if v == 1:
                set_door(0, 0)
            if v == 2:
                set_door(0, 1)
            if f % 2 == 0 and v >= 23:
                world_setup(v)
            vm_kind = 65 if v == 14 else -1
            player_update()
            if v < len(VIEW_X):
                if VIEW_Z[v] > 0:
                    cam_z = VIEW_Z[v]
            render_world()
            pick_center(2.5)
            f += 1
