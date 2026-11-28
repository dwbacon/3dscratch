"""World-behaviour footage (REALISM): the real game modules, a scripted camera operator standing
on the shop floor (not the checkout POV), events triggered through the real APIs, every frame
rendered.

  bin/scratchpy run games/nightshift/dev/film_world.py --frames 3200 --full --png OUT/f.png --png-every 1

Scenes (each prints "SCENE <name> <frame>" when it starts, so the PNG run can be cut into clips):
  door     a customer walks in through the glass doors (they swing, then close slowly), browses,
           reaches for the shelf
  queue    Karen waits with her arms crossed behind a customer who sets things on the counter,
           pays (register drawer slides out, receipt prints) and leaves
  drunk    the drunk staggers along an aisle, knocks an item off the shelf, a bottle smashes
  spill    a soda cup falls, the spill spreads, the wet-floor sign unfolds, mop strokes shrink it
  delivery the back exit swings open, six boxes are set down and stacked one by one
  coffee   coffee pours from the brew head into a cup
  road     night road + lot: a car pulls in to a pump with its headlights on the wet asphalt,
           the driver gets out and walks to the store
"""

import math
from ..story_stubs import *
from ..jobs_stubs import *
from ..anomaly_stubs import *
from ..world import *
from ..engine import *
from ..player import *
from ..font import *
from ..ui import *
from ..audio import *
from ..npc import *
from ..customers import *
from ..traffic import *
from ..tasks import *
from ..jobs import *
from ..story import *
from ..money import *
from ..core import *
from ..cctv import *
from ..anomaly import *

FW_DT = 1 / 30


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


with sprite("Game", costumes=[("canvas", "assets/canvas.svg", 800, 600)], visible=False):
    def cam(x, y, lx, ly, lz, k):
        """Camera operator: ease toward standing spot (x, y), keep looking at (lx, ly, lz)."""
        global px, py, yaw, pitch
        px += (x - px) * k
        py += (y - py) * k
        want = atan2d(ly - py, lx - px)
        dyaw = (want - yaw + 540) % 360 - 180
        yaw += dyaw * min(1, k * 2.2)
        hd = math.sqrt((lx - px) ** 2 + (ly - py) ** 2) + 0.01
        pitch += (max(-40, min(25, atan2d(lz - 1.62, hd))) - pitch) * min(1, k * 2.2)

    def cut(x, y, lx, ly, lz):
        global px, py, yaw, pitch
        px = x
        py = y
        yaw = atan2d(ly - py, lx - px)
        hd = math.sqrt((lx - px) ** 2 + (ly - py) ** 2) + 0.01
        pitch = max(-40, min(25, atan2d(lz - 1.62, hd)))

    def scene(name):
        global fw_t
        print("SCENE " + name + " " + str(fw_frame))
        fw_t = 0

    def walker(pers, x, y):
        """A customer with personality pers placed at (x, y), walking to the front door."""
        n = npc_walk_in(R_CUST, cust_kind_for(pers), 0)
        cust_setup(n, pers)
        npc_n[n] = 1
        o = npc_obj[n]
        obj_x[o] = x
        obj_y[o] = y
        return n

    def fw_step():
        global fw_st, fw_t, fw_n, fw_n2, fw_o, task_sim, clock, task_brew_cup, task_brew_t, task_mop_wet
        global tr_auto_pullins, cust_auto, flashlight_on
        task_sim = ""
        fw_t += FW_DT
        if fw_st == 0:
            scene("door")
            cut(17.6, 10.3, SPOT_FRONT_DOOR_X, 13.5 * CELL, 1.2)
            fw_n = walker(P_NORMAL, SPOT_FRONT_DOOR_X - 4.5, NPC_SIDEWALK_Y)
            fw_st = 1
        elif fw_st == 1:
            o = npc_obj[fw_n]
            if npc_st[fw_n] == ST_BROWSE_GO and fw_o == 0:
                fw_o = 1                        # (pick the shelf in front of the camera)
                npc_face[fw_n] = BROWSE_YAW[2]
                npc_goto(fw_n, BROWSE_X[2], BROWSE_Y[2])
            if npc_st[fw_n] == ST_BROWSE:
                npc_t[fw_n] = 99
            # pan with them: the door, then to the shelf
            cam(17.6, 10.3, obj_x[o], obj_y[o], 1.0, 0.06)
            if fw_t > 17:
                fw_st = 10
                fw_o = 0
        # ---------------- queue + pay
        elif fw_st == 10:
            scene("queue")
            npc_remove(fw_n)
            fw_n = walker(P_NORMAL, SPOT_QUEUE_X - 2, SPOT_QUEUE_Y + 1.5)
            npc_join_queue(fw_n)
            fw_n2 = walker(P_KAREN, SPOT_QUEUE_X - 3, SPOT_QUEUE_Y + 2.4)
            npc_join_queue(fw_n2)
            cut(SPOT_QUEUE_X + 2.6, SPOT_QUEUE_Y + 1.1, SPOT_QUEUE_X, SPOT_QUEUE_Y - 0.4, 1.0)
            fw_st = 11
        elif fw_st == 11:
            cam(SPOT_QUEUE_X + 2.6, SPOT_QUEUE_Y + 1.1, SPOT_QUEUE_X - 0.2, SPOT_QUEUE_Y - 0.2, 1.0, 0.05)
            r = phys_find(8)
            if fw_t > 6.5 and fw_t < 6.6:
                obj_pose[r] = 1                 # rung up: drawer kicks open, receipt prints
            if fw_t > 8 and fw_t < 8.1:
                npc_checkout_done(npc_obj[fw_n])
            if fw_t > 9.3 and fw_t < 9.4:
                obj_pose[r] = 0
            if fw_t > 15:
                fw_st = 20
        # ---------------- drunk
        elif fw_st == 20:
            scene("drunk")
            npc_remove(fw_n)
            npc_remove(fw_n2)
            fw_n = walker(P_DRUNK, BROWSE_X[1] - 3.5, BROWSE_Y[1] + 0.2)
            npc_st[fw_n] = ST_BROWSE_GO
            npc_face[fw_n] = 90
            npc_goto(fw_n, BROWSE_X[1], BROWSE_Y[1])
            cut(BROWSE_X[1] + 2.4, 8.75, BROWSE_X[1] - 1.5, BROWSE_Y[1], 0.8)
            fw_st = 21
        elif fw_st == 21:
            o = npc_obj[fw_n]
            cam(BROWSE_X[1] + 2.4, 8.75, obj_x[o], obj_y[o] + 0.3, 0.7, 0.05)
            if npc_st[fw_n] == ST_BROWSE and fw_o == 0:
                fw_o = 1
                fw_t = 0
                npc_t[fw_n] = 99
            if fw_o == 1 and fw_t > 0.9:
                fw_o = 2
                x = obj_x[o] + cosd(90) * 0.45
                y = obj_y[o] + sind(90) * 0.45
                j = jobs_misplaced_item(x, y)
                phys_knock(job_eo[j], 0.2, -1.0, 0.25, -0.9, 0)
            if fw_o == 2 and fw_t > 2.6:
                fw_o = 3
                x = obj_x[o] + 0.8
                y = obj_y[o] - 0.3
                j = jobs_spawn_mess(0, x, y)
                phys_spread(job_ed[j], dec_r[job_ed[j]], 1.0, 0.5)
                b = spawn_obj(147, x, y + 0.6, 90)
                obj_pose[b] = 2
                phys_knock(b, 0.25, -1.0, 0.1, -0.9, 1)
            if fw_t > 6 and fw_o == 3:
                fw_st = 30
                fw_o = 0
        # ---------------- spill
        elif fw_st == 30:
            scene("spill")
            npc_remove(fw_n)
            cut(SPOT_SPILL_X - 2.6, SPOT_SPILL_Y + 0.3, SPOT_SPILL_X, SPOT_SPILL_Y, 0.4)
            task_spawn_spill(SPOT_SPILL_X, SPOT_SPILL_Y)
            fw_st = 31
        elif fw_st == 31:
            cam(SPOT_SPILL_X - 2.6, SPOT_SPILL_Y + 0.3, SPOT_SPILL_X + 0.4, SPOT_SPILL_Y + 0.15, 0.4, 0.05)
            if fw_t > 4 and fw_o < 5 and fw_t > 4 + fw_o * 0.7:
                fw_o += 1
                task_mop_wet = 5
                task_mop_stroke()
            if fw_t > 9:
                fw_st = 40
                fw_o = 0
        # ---------------- delivery
        elif fw_st == 40:
            scene("delivery")
            cut(12.5 * CELL, 39.6 * CELL, 6.5 * CELL, 41.0 * CELL, 0.6)
            flashlight_on = 1
            set_door(4, 1)
            fw_st = 41
        elif fw_st == 41:
            cam(12.5 * CELL, 39.6 * CELL, 7.0 * CELL, 41.2 * CELL, 0.6, 0.05)
            if fw_t > 0.8 and fw_o == 0:
                fw_o = 1
                jobs_delivery_arrived()
            if fw_t > 8.5 and fw_o == 1:
                fw_o = 2
                set_door(4, 0)
            if fw_t > 10.5:
                flashlight_on = 0
                fw_st = 50
                fw_o = 0
        # ---------------- coffee
        elif fw_st == 50:
            scene("coffee")
            cut(SPOT_COFFEE_X + 1.1, SPOT_COFFEE_Y + 0.35, SPOT_COFFEE_X, SPOT_COFFEE_Y, 1.15)
            task_brew_cup = task_spawn(K_CUP, SPOT_COFFEE_X + 0.1, SPOT_COFFEE_Y, SPOT_COFFEE_Z + 0.03, 0)
            fw_st = 51
        elif fw_st == 51:
            cam(SPOT_COFFEE_X + 1.0, SPOT_COFFEE_Y + 0.3, SPOT_COFFEE_X + 0.1, SPOT_COFFEE_Y, 1.15, 0.05)
            if fw_t > 0.8 and fw_o == 0:
                fw_o = 1
                task_brew_t = 3.2
            if fw_t > 5.5:
                fw_st = 55
                fw_o = 0
        # ---------------- register close-up: drawer + receipt
        elif fw_st == 55:
            scene("register")
            cut(SPOT_CLERK_X + 0.9, SPOT_CLERK_Y + 0.1, SPOT_REGISTER_X, SPOT_REGISTER_Y, 1.0)
            fw_st = 56
        elif fw_st == 56:
            cam(SPOT_CLERK_X + 0.9, SPOT_CLERK_Y + 0.1, SPOT_REGISTER_X, SPOT_REGISTER_Y, 1.05, 0.05)
            r = phys_find(8)
            if fw_t > 1 and fw_o == 0:
                fw_o = 1
                obj_pose[r] = 1
            if fw_t > 3.6 and fw_o == 1:
                fw_o = 2
                obj_pose[r] = 0
            if fw_t > 5.5:
                fw_st = 60
                fw_o = 0
        # ---------------- road + lot at night
        elif fw_st == 60:
            scene("road")
            clock = 200
            cut(19.0, 0.6, 9.0, -3.5, 0.8)
            fw_st = 61
        elif fw_st == 61:
            if fw_t > 1 and fw_o == 0:
                fw_o = 1
                npc_spawn_pers(P_NORMAL)       # asks TRAFFIC for a car: it pulls in to a pump
            o = phys_find(120)
            n = -1
            for k in range(NPC_MAX):
                if npc_obj[k] >= 0 and npc_carid[k] >= 0:
                    n = k
            if fw_t < 9:
                cam(19.0, 0.6, 6.0, -3.0, 0.8, 0.03)       # the road: cars pass, one turns in
            elif fw_t < 9.05:
                cut(19.0, -0.4, 19.5, 6.0, 0.9)
            elif n >= 0 and obj_hide[npc_obj[n]] == 0:
                o = npc_obj[n]
                cam(19.0, -0.4, (obj_x[o] + 19.5) / 2, (obj_y[o] + 6.0) / 2, 1.0, 0.03)    # the driver walks in
            else:
                cam(19.0, -0.4, 19.5, 6.0, 0.9, 0.03)
            if fw_t > 26:
                print("FILM DONE")
                fw_st = 99

    @when_flag_clicked
    def main():
        global dt, game_state, fw_st, fw_t, fw_n, fw_n2, fw_o, fw_frame, act, clock, cust_auto, cust_bot
        hide()
        while load_done == 0:
            wait(0)
        ui_init()
        core_new_game()
        game_state = "playing"
        act = 1
        clock = 190
        cust_auto = 0
        cust_bot = 1
        fw_st = 0
        fw_t = 0
        fw_n = -1
        fw_n2 = -1
        fw_o = 0
        fw_frame = 0
        while fw_st != 99:
            dt = FW_DT
            fw_step()
            player_update()
            npc_update()
            traffic_update()
            tasks_update()
            cust_update()
            money_update()
            core_update()
            if cust_pov_on == 0:
                render_world()
            core_draw()
            money_draw()
            jobs_draw()
            ui_draw()
            fw_frame += 1
            wait(0)
