"""NPC test scenarios (agent E). Time-driven phases, 3 sim steps of 0.05 s per frame.

  bin/scratchpy run games/nightshift/dev/test_npc.py --frames 3000 --full --png /tmp/npc.png --png-every 300

  0-75 s    customers: 3 cars + 1 walk-in, browse, queue, checkout (player at the till),
            then the player hits one customer until they fall (panic, flee)
  75-125 s  Gil episode, calmed by the player at 102 s; Ray buys coffee (rung up after 110 s)
  125-140 s Ray glimpse at pump 4; the player looks straight at him at 130 s
  140-175 s Ray hunt: player runs on the sales floor, gets caught
  175-215 s Ray hunt again: player holds the photo, steps in front of him -> calmed
  215-260 s stress: 8 customers + Ray hunting
  260-300 s doors closed, player outside the front door: Ray forces it
"""

from ..world import *
from ..engine import *
from ..audio import *
from ..script_lines import *
from ..npc import *


TEST_COLORS = [0x3366ff, 0xff2222, 0x880000, 0x22cc44]


with stage():
    declare(game_state="playing")


with sprite("Game", costumes=[("canvas", "assets/canvas.svg", 800, 600)], visible=False):
    def set_player(x, y, look):
        global px, py, yaw
        px = x
        py = y
        yaw = look

    def look_at(x, y):
        global yaw
        yaw = atan2d(y - py, x - px)

    def report(tag):
        print(f"[{round(t_sim)}s] {tag} {npc_debug}")

    def scenario():
        global t_sim, phase, noise, running, held, light_level, health, clock, act
        global crouching, flashlight_on, dt
        dt = 0.05
        t_sim += dt
        clock += dt / 2
        # --- phase 0: customers ---
        if phase == 0:
            npc_spawn_customer(0)
            npc_spawn_customer(0)
            npc_schedule(0, clock + 2)
            npc_schedule(3, clock + 6)
            set_player(SPOT_CLERK_X, SPOT_CLERK_Y, 90)
            phase = 1
        if phase == 1:
            scenario_w = npc_waiting_at_register()
            if scenario_w >= 0:
                if t_sim > 30:
                    print(f"[{round(t_sim)}s] checkout obj {scenario_w}")
                    npc_checkout_done(scenario_w)
            if t_sim > 62:
                phase = 2
                report("before violence")
        if phase == 2:
            # walk up to the nearest visible customer and hit them until they fall
            scenario_best = -1
            scenario_bd = 999
            for i in range(len(obj_k)):
                if obj_k[i] == 0 and obj_hide[i] == 0:
                    scenario_d = math.sqrt((obj_x[i] - px) ** 2 + (obj_y[i] - py) ** 2)
                    if scenario_d < scenario_bd:
                        scenario_bd = scenario_d
                        scenario_best = i
            if scenario_best >= 0 and math.floor(t_sim * 20) % 10 == 0:
                set_player(obj_x[scenario_best] - 0.6, obj_y[scenario_best], 0)
                print(f"pre {npc_debug}")
                npc_hit(scenario_best, 25)
                npc_make_debug()
                print(f"post {npc_debug}")
                print(f"[{round(t_sim)}s] hit obj {scenario_best} hp hurt={customers_hurt} killed={customers_killed} health={health}")
            if t_sim > 75:
                report("after violence")
                npc_clear()
                set_player(4.2, 14.0, 180)
                npc_spawn_gil()
                phase = 3
        if phase == 3:
            if t_sim > 78 and t_sim < 78.06:
                npc_ray_customer()
            scenario_w = npc_waiting_at_register()
            if scenario_w >= 0 and t_sim > 110:
                print(f"[{round(t_sim)}s] checkout obj {scenario_w} kind {obj_k[scenario_w]}")
                npc_checkout_done(scenario_w)
            if t_sim > 102 and npc_gil >= 0 and npc_gil_result == 0:
                look_at(obj_x[npc_gil], obj_y[npc_gil])
                npc_calm(npc_gil)
                report("calm gil")
            if t_sim > 125:
                report(f"gil result {npc_gil_result} ray visited {npc_ray_visited}")
                npc_clear()
                set_player(SPOT_START_X, SPOT_START_Y + 0.5, 90)
                npc_ray_glimpse(0)
                phase = 4
        if phase == 4:
            if t_sim > 130 and npc_ray_obj >= 0:
                look_at(npc_ray_x, npc_ray_y)
            if t_sim > 140:
                report(f"glimpse seen={npc_ray_seen} n={npc_glimpses}")
                npc_clear()
                set_player(10 * CELL, 21 * CELL, 0)
                npc_set_ray_mode("hunt")
                phase = 5
        if phase == 5:
            running = 1
            noise = 60
            if npc_caught == 1 or t_sim > 175:
                report(f"caught={npc_caught}")
                npc_clear()
                running = 0
                noise = 0
                held = "photo"
                set_player(20 * CELL, 25 * CELL, 0)
                npc_set_ray_mode("hunt")
                phase = 6
        if phase == 6:
            if npc_ray_obj >= 0:
                look_at(npc_ray_x, npc_ray_y)
            if t_sim > 185 and t_sim < 185.06 and npc_ray_obj >= 0:
                # step out right in front of him, holding the photo
                set_player(npc_ray_x + cosd(obj_yaw[npc_ray_obj]) * 1.5, npc_ray_y + sind(obj_yaw[npc_ray_obj]) * 1.5, 0)
                look_at(npc_ray_x, npc_ray_y)
                report("step in front of Ray")
            if npc_ray_calmed == 1 or npc_caught == 1 or t_sim > 215:
                report(f"photo calmed={npc_ray_calmed} caught={npc_caught}")
                # stress: 8 customers walking + Ray hunting a running player
                npc_clear()
                held = ""
                for k in range(8):
                    npc_spawn_customer(0)
                set_player(10 * CELL, 28.5 * CELL, 0)
                npc_set_ray_mode("hunt")
                phase = 7
        if phase == 7:
            running = 1
            noise = 60
            if t_sim > 260:
                report("stress end")
                npc_clear()
                for k in range(5):
                    set_door(k, 0)
                set_player(23 * CELL, 11 * CELL, 90)
                npc_set_ray_mode("hunt")
                phase = 8
        if phase == 8:
            # player outside the closed front door, making noise: Ray has to force it
            noise = 60
            if t_sim > 300 or npc_caught == 1:
                report(f"door test caught={npc_caught} doors={door_open[0]}{door_open[1]}{door_open[2]}")
                phase = 9
        npc_update()

    def draw_map():
        """top-down view: walls gray, NPCs colored dots, player white (also forces a redraw per frame)."""
        pen_clear()
        pen_set_size(6)
        for i in range(len(obj_k)):
            draw_map_k = obj_k[i]
            if draw_map_k >= 0 and draw_map_k <= 3 and obj_hide[i] == 0:
                pen_set_color(TEST_COLORS[draw_map_k])
                go_to_xy(obj_x[i] * 14 - 200, 170 - obj_y[i] * 12)
                pen_down()
                pen_up()
        pen_set_color(0x000000)
        go_to_xy(px * 14 - 200, 170 - py * 12)
        pen_down()
        pen_up()

    @when_flag_clicked
    def main():
        global t_sim, phase, noise, running, held, light_level, health, clock, act
        global crouching, flashlight_on, moving
        engine_init()
        npc_init()
        t_sim = 0
        phase = 0
        noise = 0
        running = 0
        moving = 0
        crouching = 0
        flashlight_on = 0
        held = ""
        light_level = 0
        health = 100
        clock = 180
        act = 1
        set_player(0, 0, 0)
        main_last_dbg = 0
        while True:
            draw_map()
            reset_timer()
            for k in range(3):
                scenario()
            main_ms = timer() * 1000 / 3
            if t_sim - main_last_dbg >= 5:
                main_last_dbg = t_sim
                report(f"({round(main_ms, 2)} ms/step)")
