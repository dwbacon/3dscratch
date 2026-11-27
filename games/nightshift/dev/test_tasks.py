"""Headless scenario test for interaction + jobs (agent F).

  bin/scratchpy run games/nightshift/dev/test_tasks.py --frames 2600 --full

A scripted 'player' walks through every job: each step teleports next to a
target (first walkable spot ~0.85 m away with a clear view), aims the view at
it and presses a key through `task_sim` (the same path as the keyboard). The
real tasks/engine/player/story modules run; npc/audio calls are stubbed here
so the checkout and hits can be checked. Prints task_debug after every step
and a PASS/FAIL line per job at the end. Real keys work too (--keys).
"""

import math
from ..traffic_stubs import *
from ..anomaly_stubs import *
from ..story_stubs import *
from ..jobs_stubs import *
from ..world import *
from ..engine import *
from ..player import *
from ..font import *
from ..ui import *
from ..audio import *
from ..npc import *
from ..customers import *
from ..tasks import *
from ..story import *
from ..cctv import *


# ---- stubs (main-file definitions replace the imported ones) ----
def sfx(name):
    global t_last_sfx
    t_last_sfx = name


def npc_waiting_at_register():
    return t_npc_wait


def npc_checkout_done(i):
    global t_npc_wait, t_paid
    t_npc_wait = -1
    t_paid += 1


def npc_hit(i, damage):
    global t_hits
    t_hits += damage


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


def look_at(x, y, z):
    global yaw, pitch
    dx = x - px
    dy = y - py
    yaw = atan2d(dy, dx)
    pitch = max(-42, min(42, atan2d(z - pz, math.sqrt(dx * dx + dy * dy))))


def stand_near(x, y, z):
    """Teleport to the first walkable point ~0.85 m from (x, y) and look at it."""
    global px, py
    for r in range(3):
        d = 0.85 + r * 0.25
        for a in range(8):
            sx = x + cosd(a * 45) * d
            sy = y + sind(a * 45) * d
            if walkable(sx, sy, RADIUS) == 1:
                px = sx
                py = sy
                look_at(x, y, z)
                if task_score(x, y, z, 3) < 9999:
                    return
    print("no stand spot near " + str(x) + "," + str(y))


def stand_at_obj(o):
    stand_near(obj_x[o], obj_y[o], obj_z[o] + TASK_KIND_H[obj_k[o] - 4])


def press(k):
    global task_sim
    task_sim = k


def report(name):
    print(("PASS " if task_done(name) == 1 else "FAIL ") + name)


def do_step(n):
    """One scripted action; returns frames to wait before the next step (0 = done)."""
    global act, power_on, light_level, t_npc_wait, px, py, yaw, t_cust
    if n == 0:
        stand_at_obj(task_o_punch)
        press("e")
    elif n == 1:
        stand_near(SPOT_CUPS_X, SPOT_CUPS_Y, SPOT_COFFEE_Z)
        press("e")
    elif n == 2:
        stand_at_obj(task_o_coffee)
        press("e")
    elif n == 3:
        return 150          # brewing
    elif n == 4:
        press("e")          # take coffee
    elif n >= 5 and n <= 7:
        press("r")          # sip x3
        return 30
    elif n == 8:
        press("q")          # drop the empty cup
    elif n == 9:
        stand_at_obj(task_boxes[0])
        press("e")
    elif n >= 10 and n <= 15:
        stand_near(SPOT_RESTOCK_X, SPOT_RESTOCK_Y, SPOT_RESTOCK_Z)
        press("e")
    elif n == 16:
        task_spawn_spill(SPOT_SPILL_X, SPOT_SPILL_Y)
        stand_at_obj(task_o_bucket)
        press("e")
    elif n == 17:
        stand_near(SPOT_SINK_X, SPOT_SINK_Y, 0.9)
        press("e")
    elif n == 18:
        stand_near(SPOT_SPILL_X, SPOT_SPILL_Y, 0)
        px = px + (px - SPOT_SPILL_X) * 0.3
        py = py + (py - SPOT_SPILL_Y) * 0.3
        look_at(SPOT_SPILL_X, SPOT_SPILL_Y, 0)
        yaw += 50
        press("q")          # put the bucket down next to the spill
    elif n == 19:
        stand_at_obj(task_o_mop)
        press("e")
    elif n == 20 or n == 25 or n == 30:
        stand_at_obj(task_o_bucket)
        press("e")          # dip
    elif (n > 20 and n < 25) or (n > 25 and n < 30) or n == 31:
        stand_near(task_spill_x, task_spill_y, 0)
        press("r")          # mop stroke
        return 20
    elif n == 32:
        stand_near(SPOT_MOP_X, SPOT_MOP_Y, 0.8)
        press("e")          # put the mop back
    elif n == 33:
        stand_at_obj(task_o_can1)
        press("e")
    elif n == 34 or n == 36:
        stand_at_obj(task_o_dumpster)
        press("e")
    elif n == 35:
        stand_at_obj(task_o_can2)
        press("e")
    elif n == 37:
        t_npc_wait = 5
        px = SPOT_CLERK_X
        py = SPOT_CLERK_Y
        look_at(SPOT_REGISTER_X, SPOT_REGISTER_Y, SPOT_REGISTER_Z + 0.2)
        press("e")
    elif n >= 38 and n <= 41:
        press("r")          # scan (extra presses do nothing)
    elif n == 42:
        press("e")          # payment
        return 40
    elif n == 43:
        act = 2
        stand_at_obj(task_o_sign)
        press("e")
    elif n == 44:
        stand_near(SPOT_FRONT_DOOR_X, SPOT_FRONT_DOOR_Y + 0.2, 1.2)
        press("e")
    elif n == 45:
        px = SPOT_CLERK_X
        py = SPOT_CLERK_Y
        look_at(SPOT_REGISTER_X, SPOT_REGISTER_Y, SPOT_REGISTER_Z + 0.2)
        press("e")
        return 100
    elif n == 46:
        act = 3
        power_on = 0
        light_level = 2
        stand_at_obj(task_o_breaker)
        press("e")
    elif n == 47:
        press("f")
    elif n == 48:
        px = SPOT_CCTV_SEAT_X
        py = SPOT_CCTV_SEAT_Y
        look_at(SPOT_CCTV_X, SPOT_CCTV_Y, SPOT_CCTV_Z + 0.2)
        press("e")
    elif n == 49 or n == 50:
        press("d")
    elif n == 51:
        print("cctv cam_x=" + str(round(cam_x, 2)) + " cam_y=" + str(round(cam_y, 2)) + " " + prompt)
        press("q")          # ANOMALY's CCTV leaves on Q
    elif n == 52:
        task_spawn_photo()          # the story's power cut normally puts it out
        stand_at_obj(task_photo_obj)
        press("e")
    elif n == 53:
        press("q")
        t_cust = spawn_obj(0, px + cosd(yaw) * 0.8, py + sind(yaw) * 0.8, 0)
    elif n == 54:
        press("r")          # punch
    elif n == 55:
        return 0
    return 12


with sprite("Test", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global dt, t_npc_wait, t_paid, t_hits, t_last_sfx, t_cust
        t_npc_wait = -1
        t_paid = 0
        t_hits = 0
        t_last_sfx = ""
        t_cust = -1
        engine_init()
        player_init()
        ui_init()
        story_init()
        npc_init()
        tasks_init()
        reset_timer()
        last = timer()
        step = 0
        wait_f = 5
        max_vm = -1
        while True:
            now = timer()
            dt = min(0.1, now - last)
            last = now
            player_update()
            wait_f -= 1
            if wait_f <= 0 and step >= 0:
                wait_f = do_step(step)
                if wait_f == 0:
                    step = -1
                    print("--- results: paid " + str(t_paid) + "  hits " + str(t_hits) + "  spill a="
                          + str(round(dec_a[task_spill_dec])) + "  fill " + str(task_restock_fill))
                    report("clock_in")
                    report("coffee")
                    report("restock")
                    report("mop")
                    report("trash")
                    report("checkout")
                    report("lock_up")
                    report("breaker")
                    print("flashlight " + str(flashlight_on) + " held " + held + " max vm " + str(max_vm))
                else:
                    step += 1
            tasks_update()
            max_vm = max(max_vm, vm_kind)
            if step >= 0 and wait_f == 1:
                print(str(step) + ": " + task_debug + " | " + prompt + " | sfx " + t_last_sfx + " vm " + str(vm_kind))
            render_world()
