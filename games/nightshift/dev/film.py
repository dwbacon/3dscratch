"""Gameplay footage (integrator): the real game modules with a scripted 'player' that walks
(glides) between spots and presses keys through task_sim, rendering every frame.

  bin/scratchpy run games/nightshift/dev/film.py --frames 2400 --full --png OUT.png --png-every 1

Scenes (FILM_SCENE, or all in order): 1 mop a soda spill, 2 clean the pissed-in restroom,
3 ring up customers at the register (scanning POV). Encode the PNGs with ffmpeg at 30 fps.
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

FILM_DT = 1 / 30
FILM_START = 0               # 0 = all clips in order (1 mop, 2 restroom, 3 register, then the showcase); 50 = showcase only
# tool showcase: held item, pitch, seconds, action at 0.35 s ("" none) and its length
SC_HELD = ["mop", "mop", "mop", "mop", "mop", "mop", "mop", "mop", "broom", "broom", "broom", "broom", "broom", "broom",
           "spray", "rag", "plunger", "squeegee", "box", "plywood", "plywood", "cup", "flashlight", "card", "bag"]
SC_PITCH = [0, 0, -20, -20, -40, -40, -40, -14, 0, 0, -20, -20, -40, -40,
            -12, -18, -36, 4, -6, -6, -6, -6, -4, -14, -10]
SC_ACT = ["", "stroke", "", "stroke", "", "stroke", "dip", "run", "", "stroke", "", "stroke", "", "stroke",
          "stroke", "stroke", "stroke", "stroke", "", "stroke", "stroke", "drink", "", "", ""]
SC_LEN = [0, 0.45, 0, 0.45, 0, 0.45, 0.6, 0, 0, 0.35, 0, 0.35, 0, 0.35,
          0.35, 0.6, 0.6, 0.6, 0, 0.4, 0.4, 0.9, 0, 0, 0]
SC_DUR = [1.1, 1.0, 0.9, 1.0, 0.9, 1.0, 1.1, 2.0, 1.1, 0.8, 0.9, 0.8, 0.9, 0.8,
          1.5, 1.6, 1.6, 1.6, 1.4, 1.3, 0.9, 1.9, 1.4, 1.4, 1.4]
FILM_WALK = 1.5              # m/s
FILM_TURN = 140              # deg/s


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


with sprite("Game", costumes=[("canvas", "assets/canvas.svg", 800, 600)], visible=False):
    def spot_near(x, y, z):
        """Free spot ~0.8-1.5 m from (x, y) from which the target scores; sets f_tx, f_ty."""
        global f_tx, f_ty, px, py, f_near
        ox = px
        oy = py
        for r in range(4):
            d = f_near + r * 0.25
            for a in range(8):
                sx = x + cosd(a * 45 + 22) * d
                sy = y + sind(a * 45 + 22) * d
                if walkable(sx, sy, RADIUS) == 1:
                    px = sx
                    py = sy
                    if task_score(x, y, z, 3) < 9999:
                        f_tx = sx
                        f_ty = sy
                        px = ox
                        py = oy
                        f_near = 0.75
                        return
        px = ox
        py = oy
        f_near = 0.75
        f_tx = x - 0.9
        f_ty = y

    def aim(x, y, z):
        """Look target for the glide."""
        global f_ax, f_ay, f_az
        f_ax = x
        f_ay = y
        f_az = z

    def glide():
        """One frame toward (f_tx, f_ty) looking at (f_ax, f_ay, f_az); returns 1 when there."""
        global px, py, yaw, pitch
        dx = f_tx - px
        dy = f_ty - py
        d = math.sqrt(dx * dx + dy * dy)
        step = FILM_WALK * FILM_DT
        if d > step:
            px += dx / d * step
            py += dy / d * step
            want = atan2d(dy, dx) if d > 0.6 else atan2d(f_ay - py, f_ax - px)
        else:
            px = f_tx
            py = f_ty
            want = atan2d(f_ay - py, f_ax - px)
        dyaw = (want - yaw + 540) % 360 - 180
        yaw += max(-FILM_TURN * FILM_DT, min(FILM_TURN * FILM_DT, dyaw))
        hd = math.sqrt((f_ax - px) ** 2 + (f_ay - py) ** 2) + 0.01
        want_p = max(f_plim, min(30, atan2d(f_az - 1.62, hd))) if d < 0.6 else -6
        pitch += (want_p - pitch) * 0.15
        if d <= step and abs(dyaw) < 2 and abs(want_p - pitch) < 1.5:
            return 1
        return 0

    def obj_of(k):
        for i in range(len(obj_k)):
            if obj_k[i] == k and obj_hide[i] == 0:
                return i
        return -1

    def go_obj(o):
        spot_near(obj_x[o], obj_y[o], obj_z[o] + JOB_AIM[obj_k[o]])
        aim(obj_x[o], obj_y[o], obj_z[o] + JOB_AIM[obj_k[o]])

    def go_puddle(j):
        """Stand a mop's length north of a restroom puddle (open floor between), looking at it."""
        global f_tx, f_ty
        go_job(j)
        if job_ex[j] < 15.5:
            f_tx = job_ex[j]
            f_ty = job_ey[j] - 1.45
        else:
            f_tx = job_ex[j] - 0.75
            f_ty = job_ey[j] - 1.35

    def go_job(j):
        if job_eo[j] >= 0:
            go_obj(job_eo[j])
        else:
            spot_near(job_ex[j], job_ey[j], job_ez[j])
            aim(job_ex[j], job_ey[j], job_ez[j])

    def film_step():
        """Scenario state machine. f_st = step, f_t = time in step. Sets task_sim for key presses."""
        global f_st, f_t, f_press, task_sim, px, py, yaw, pitch, f_j1, f_j2, clock, cust_bot, cust_auto, f_tx, f_ty
        global task_bucket_water, held, f_i, f_fired, flashlight_on, f_near, job_dirt, f_plim, f_run
        task_sim = ""
        f_t += FILM_DT
        f_press -= FILM_DT
        # ---------------- scene 1: mop a soda spill
        if f_st == 0:                       # start in the back room by the mop
            print("MARK clip1 " + str(f_frame))
            px = SPOT_MOP_X - 1.6
            py = SPOT_MOP_Y + 0.9
            yaw = 300
            pitch = -6
            task_spawn_spill(SPOT_SPILL_X, SPOT_SPILL_Y)
            task_bucket_water = TASK_DIPS_PER_FILL      # filled at the utility sink before the clip
            go_obj(task_o_mop)
            f_st = 1
            f_t = 0
        elif f_st == 1:
            if glide() == 1 and f_t > 0.5:
                task_sim = "e"              # pick up the mop
                f_st = 2
                f_t = 0
        elif f_st == 2:
            if f_t > 0.8:
                f_near = 1.15
                go_obj(task_o_bucket)
                f_st = 3
                f_t = 0
        elif f_st == 3:
            if glide() == 1 and f_t > 0.3:
                task_sim = "e"              # dip it
                f_st = 4
                f_t = 0
        elif f_st == 4:
            if f_t > 1.2:                   # cut to the aisle (walking there is 15 s of corridor)
                px = SPOT_SPILL_X - 3.2
                py = SPOT_SPILL_Y + 0.4
                yaw = 0
                pitch = -10
                f_tx = SPOT_SPILL_X - 1.7   # a mop's length up the aisle: the head lands on the spill
                f_ty = SPOT_SPILL_Y
                aim(SPOT_SPILL_X, SPOT_SPILL_Y, 0)
                f_st = 5
                f_t = 0
        elif f_st == 5:
            if glide() == 1:
                # the bucket came along (wheeled): it stands to your right, in reach for dips
                obj_x[task_o_bucket] = px + cosd(yaw + 50) * 1.0
                obj_y[task_o_bucket] = py + sind(yaw + 50) * 1.0
                f_st = 6
                f_t = 0
                f_press = 0
        elif f_st == 6:                     # mop strokes until it's clean
            if f_press <= 0:
                f_press = 0.5
                task_sim = "r" if task_mop_wet > 0 else "e"     # E on the spill with a dry mop = dip
            if task_spill_dec < 0 or dec_a[task_spill_dec] <= 0 or f_t > 20:
                f_st = 7
                f_t = 0
        elif f_st == 7:
            if f_t > 1.5:
                f_st = 10
                f_t = 0
        # ---------------- scene 2: someone pissed everywhere
        elif f_st == 10:
            print("MARK clip2 " + str(f_frame))
            jobs_dirty_rr(5)
            jobs_dirty_rr(1)
            for j in range(len(job_et)):    # the puddle under the stall partition: onto open floor for the camera
                if job_et[j] == 5 and job_en[j] > 0 and job_ex[j] > 15.5:
                    job_ex[j] = 14.2
                    job_ey[j] = 24.5
                    if job_ed[j] >= 0:
                        dec_x[job_ed[j]] = 14.2
                        dec_y[job_ed[j]] = 24.5
            px = SPOT_RESTROOM_DOOR_X - 0.9
            py = SPOT_RESTROOM_DOOR_Y
            yaw = 0
            pitch = -8
            task_bucket_water_refill()
            f_j1 = job_find_open(5)
            go_puddle(f_j1)
            f_st = 11
            f_t = 0
        elif f_st == 11:
            if glide() == 1:
                f_st = 12
                f_t = 0
                f_press = 0
        elif f_st == 12:                    # mop the puddles
            if f_t < 0.05:
                # the wheeled bucket came along: it stands to your right, in reach for dips
                obj_x[task_o_bucket] = px + cosd(yaw + 55) * 0.95
                obj_y[task_o_bucket] = py + sind(yaw + 55) * 0.95
            if f_press <= 0:
                f_press = 0.5
                if task_mop_wet <= 0:
                    task_sim = "e"
                    task_interact(K_BUCKET, task_o_bucket)      # dip and wring
                    task_sim = ""
                    job_dirt = 0
                else:
                    task_sim = "e"
            if job_en[f_j1] == 0 or f_t > 10:
                f_j1 = job_find_open(5)
                if f_j1 >= 0:
                    go_puddle(f_j1)
                    f_st = 11
                else:
                    f_st = 13
                f_t = 0
        elif f_st == 13:
            if f_t > 0.6:
                task_sim = "q"              # put the mop down
                go_obj(obj_of(K_SPRAY_BOTTLE))
                f_st = 14
                f_t = 0
        elif f_st == 14:
            if glide() == 1 and f_t > 0.6:
                task_sim = "e"              # grab the spray
                f_st = 15
                f_t = 0
        elif f_st == 15:
            if f_t > 0.7:
                go_job(JS_TOILET)
                f_tx = 27.5 * CELL          # in the stall, ~1 m from the bowl, seat in view
                f_ty = 39.75 * CELL
                f_plim = -28
                f_st = 16
                f_t = 0
        elif f_st == 16:
            if glide() == 1:
                f_st = 17
                f_t = 0
                f_press = 0
        elif f_st == 17:                    # scrub the toilet
            if f_press <= 0:
                f_press = 0.4
                task_sim = "e"
            if job_en[JS_TOILET] == 0 or f_t > 10:
                task_sim = "q"              # spray down, the rag for the mirror
                f_plim = -42
                go_obj(obj_of(K_RAG))
                f_st = 21
                f_t = 0
        elif f_st == 21:
            if glide() == 1 and f_t > 0.6:
                task_sim = "e"
                f_st = 22
                f_t = 0
        elif f_st == 22:
            if f_t > 0.7:
                go_job(JS_MIRROR)
                f_tx = JST_X[JS_MIRROR]
                f_ty = JST_Y[JS_MIRROR] + 1.05
                f_st = 18
                f_t = 0
        elif f_st == 18:
            if glide() == 1:
                f_st = 19
                f_t = 0
                f_press = 0
        elif f_st == 19:                    # wipe the mirror
            if f_press <= 0:
                f_press = 0.7
                task_sim = "e"
            if job_en[JS_MIRROR] == 0 or f_t > 9:
                npc_spawn_pers(P_NORMAL)    # customers start walking in for scene 3
                f_st = 20
                f_t = 0
        elif f_st == 20:
            if f_t > 1.5:
                task_sim = "q"
                f_st = 30
                f_t = 0
        # ---------------- scene 3: the register
        elif f_st == 30:
            print("MARK clip3 " + str(f_frame))
            px = SPOT_CLERK_X
            py = SPOT_CLERK_Y + 0.6
            yaw = 90
            pitch = -8
            f_tx = SPOT_CLERK_X
            f_ty = SPOT_CLERK_Y
            aim(SPOT_REGISTER_X, SPOT_REGISTER_Y, 1.1)
            cust_bot = 1
            f_st = 31
            f_t = 0
        elif f_st == 31:
            glide()
            if f_t > 4 and f_t < 4.1:
                npc_spawn_pers(P_ID)
            if f_press <= 0:
                f_press = 0.55
                if cust_pov_on == 1 or cust_armed == 1 or prompt == "[E] Ring up customer":
                    task_sim = "e"
                    if cust_co_ph == CO_SCAN and cust_co_req >= 0 and cust_co_req_ok == 0 and cust_item_left() == 0:
                        if cust_co_view == 0:
                            task_sim = "space"
            if (cust_stat_served >= 2 and cust_pov_on == 0 and f_t > 6) or f_t > 75:
                f_st = 40
                f_t = 0
        elif f_st == 40:
            if f_t > 2:
                f_st = 50
                f_t = 0
        # ---------------- tool showcase: each tool's idle + action (pitch 0 / -20 / -40 for mop, broom)
        elif f_st == 50:
            cust_bot = 0
            px = SPOT_SPILL_X - 2.5
            py = SPOT_SPILL_Y
            yaw = 0
            f_i = 0
            f_fired = 0
            print("MARK showcase " + str(f_frame))
            f_st = 51
            f_t = 0
        elif f_st == 51:
            held = SC_HELD[f_i]
            flashlight_on = 1 if held == "flashlight" else 0
            if held == "flashlight":
                held = ""
            pitch += (SC_PITCH[f_i] - pitch) * 0.3
            if f_fired == 0 and f_t > (0.35 if f_i > 0 and SC_HELD[f_i] == SC_HELD[f_i - 1] else 0.65) and SC_ACT[f_i] != "":
                f_fired = 1
                if SC_ACT[f_i] == "run":
                    f_run = 1               # running with the mop: carried over the shoulder
                else:
                    task_act(SC_ACT[f_i], SC_LEN[f_i])
                print("MARK act " + SC_HELD[f_i] + " " + str(SC_PITCH[f_i]) + " " + SC_ACT[f_i] + " " + str(f_frame))
            if f_t > SC_DUR[f_i]:
                f_run = 0
                f_i += 1
                f_fired = 0
                f_t = 0
                if f_i >= len(SC_HELD):
                    held = ""
                    flashlight_on = 0
                    f_st = 52
        elif f_st == 52:
            if f_t > 0.5:
                print("FILM DONE " + str(f_frame))
                f_st = 99

    def task_bucket_water_refill():
        global task_bucket_water, task_mop_wet, job_dirt
        task_bucket_water = 4
        task_mop_wet = 3
        job_dirt = 0

    def job_find_open(t):
        for j in range(len(job_et)):
            if job_et[j] == t and job_en[j] > 0:
                return j
        return -1

    @when_flag_clicked
    def main():
        global dt, game_state, running, moving, pl_bob, f_run, f_plim, f_near, f_frame, f_i, f_fired, f_st, f_t, f_press, f_j1, f_j2, clock, act, cust_auto, f_tx, f_ty, f_ax, f_ay, f_az
        hide()
        while load_done == 0:
            wait(0)
        ui_init()
        core_new_game()
        game_state = "playing"
        act = 1
        clock = 90
        cust_auto = 0
        f_near = 0.75
        f_plim = -42
        f_run = 0
        f_st = FILM_START
        f_frame = 0
        f_i = 0
        f_fired = 0
        f_t = 0
        f_press = 0
        f_j1 = -1
        f_j2 = -1
        f_tx = px
        f_ty = py
        f_ax = px + 1
        f_ay = py
        f_az = 1
        while f_st != 99:
            dt = FILM_DT
            film_step()
            player_update()
            if f_run == 1:
                running = 1
                moving = 1
                pl_bob += 3.2 * FILM_DT * 180 / STEP_LEN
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
            f_frame += 1
            wait(0)
