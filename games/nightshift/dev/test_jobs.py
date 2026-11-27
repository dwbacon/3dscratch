"""Headless scenario test for the round-3 jobs (JOBS agent).

  bin/scratchpy run games/nightshift/dev/test_jobs.py --frames 3000

Same approach as test_tasks.py: teleport next to a target, aim, press a key through
`task_sim`; the real tasks/jobs/engine/player/story modules run, npc/audio are stubbed.
Prints a PASS/FAIL line per job at the end.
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
from ..money import *


# ---- stubs (main-file definitions replace the imported ones) ----
def sfx(name):
    global t_last_sfx
    t_last_sfx = name


def play_line(line_id):
    global t_line
    t_line = line_id


def line_busy():
    return 0


def npc_waiting_at_register():
    return -1


def cust_lotto_result(obj, ok):
    global t_lotto
    t_lotto = ok


def pump_shutoff_all():
    global t_pumps
    t_pumps = 1


def story_event(name, value):
    global t_events
    t_events = t_events + name + " "


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


def look_at(x, y, z):
    global yaw, pitch
    dx = x - px
    dy = y - py
    yaw = atan2d(dy, dx)
    pitch = max(-42, min(42, atan2d(z - pz, math.sqrt(dx * dx + dy * dy))))


def stand_near(x, y, z):
    global px, py
    for r in range(4):
        d = 0.8 + r * 0.25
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


def stand_obj(o):
    stand_near(obj_x[o], obj_y[o], obj_z[o] + JOB_AIM[obj_k[o]])


def stand_j(j):
    if job_eo[j] >= 0:
        stand_obj(job_eo[j])
    else:
        stand_near(job_ex[j], job_ey[j], job_ez[j])


def find_kind(k):
    for i in range(len(obj_k)):
        if obj_k[i] == k:
            return i
    return -1


def press(k):
    global task_sim
    task_sim = k


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)


def do_step(n):
    global act, power_on, light_level, px, py, job_sel, job_sc_x, job_sc_y, t_m0, t_j, clock, task_bucket_water
    global task_mop_wet, job_dirt, job_simkey
    if n == 0:
        t_j = jobs_new(2, 20 * CELL, 21 * CELL)          # mud
        stand_obj(find_kind(K_BROOM))
        press("e")
    elif n >= 1 and n <= 4:
        stand_j(t_j)
        press("e")
    elif n == 5:
        check("mud swept with broom", job_en[t_j] == 0)
        press("q")
        jobs_dirty_rr(1)                                  # mirror
    elif n == 6:
        stand_obj(find_kind(K_SPRAY_BOTTLE))
        press("e")
    elif n >= 7 and n <= 9:
        stand_j(JS_MIRROR)
        press("e")
    elif n == 10:
        check("mirror wiped (spray)", job_en[JS_MIRROR] == 0 and held == "spray")
        press("q")
        jobs_dirty_rr(4)                                  # clog
    elif n == 11:
        stand_obj(find_kind(K_PLUNGER))
        press("e")
    elif n >= 12 and n <= 14:
        stand_j(JS_TOILET)
        press("e")
    elif n == 15:
        check("toilet unclogged (plunger)", job_en[JS_TOILET] == 0)
        press("q")
        jobs_ring()
    elif n == 16:
        stand_obj(task_o_phone)
        press("e")
    elif n >= 17 and n <= 21:
        press("e")
    elif n == 22:
        check("spam call answered + finished", job_phone == 0 and job_calls == 1 and "spam_call" in t_events)
        jobs_lotto_request(-1, "two Lucky 7s and a Cash Blast")
        check("lotto request parsed 2/1/0", job_want[0] == 2 and job_want[1] == 1 and job_want[2] == 0)
        stand_obj(job_lotto)
        press("e")
    elif n == 23:
        press("e")
    elif n == 24:
        press("r")
    elif n == 25:
        press("e")
    elif n == 26:
        check("scratch cards handed over right", t_lotto == 1 and job_lr_obj == -1)
        t_m0 = cash
        job_simkey = ""                                    # a real key press (bots never buy cards)
        jobs_lotto_e()                                     # buy a card -> POV
    elif n >= 27 and n <= 66:
        if n == 27:
            check("bought a card, scratch POV open", job_pov == 1 and cash == t_m0 - 200)
        job_sc_x = (n - 27) % 10 + 0.5
        job_sc_y = math.floor((n - 27) / 10) + 0.5
        press("e")
        return 2
    elif n == 67:
        check("card scratched", job_sc_done == 1)
        t_m0 = cash
        press("q")
    elif n == 68:
        check("card put away (+win " + str(job_sc_win) + ")", job_pov == 0 and cash == t_m0 + job_sc_win)
        jobs_delivery_arrived()
    elif n >= 69 and n <= 80:
        if (n - 69) % 2 == 0:
            for b in range(6):
                if job_dbs[5 - b] == 0:
                    t_j = job_db[5 - b]
            stand_obj(t_j)
            press("e")
        else:
            c = job_dcat
            if c == 5 or c < 0:
                c = 0
            stand_near(JDL_SX[c], JDL_SY, 1.0)
            press("e")
    elif n == 81:
        check("delivery sorted (Ray box event)", job_dl == 2 and "delivery_box" in t_events)
    elif n >= 82 and n <= 87:
        f = math.floor((n - 82) / 2)
        if (n - 82) % 2 == 0:
            stand_near(JDL_SX[JDL_FILL_C[f]], JDL_SY, 1.0)
        else:
            stand_near(JDL_FX[f], JDL_FY[f], JDL_FZ[f])
        press("e")
    elif n == 88:
        check("store shelves filled", job_dl == 3)
        jobs_window_break()
        stand_obj(find_kind(K_BROOM))
        press("e")
    elif n >= 89 and n <= 92:
        stand_j(JN_ST)
        press("e")
    elif n == 93:
        check("window shards swept", jobs_count_t(6) == 0)
        press("q")
    elif n == 94:
        stand_near(JPLY_X, JPLY_Y, 0.6)
        press("e")
    elif n >= 95 and n <= 100:
        stand_j(JS_BOARD)
        press("e")
    elif n == 101:
        check("window boarded", job_en[JS_BOARD] == 0 and held == "")
        obj_hide[job_rc] = 0
        stand_obj(find_kind(K_BROOM))
        press("e")
    elif n == 102:
        stand_obj(job_rc)
        press("e")
    elif n == 103:
        return 120
    elif n == 104:
        check("raccoon shooed", obj_hide[job_rc] == 1)
        press("q")
        act = 2
        stand_obj(job_panel)
        press("e")
    elif n == 105:
        check("pumps shut off", job_pumps_off == 1 and t_pumps == 1)
        px = SPOT_CLERK_X
        py = SPOT_CLERK_Y
        job_simkey = ""
        jobs_drawer(task_o_register)
        for b in range(4):
            job_dw_e[b] = job_dw_n[b]
        t_m0 = cash
        press("e")
    elif n == 106:
        check("drawer counted + balanced", task_drawer_counted == 1 and cash == t_m0 and job_pov == 0)
        act = 3
        power_on = 0
        light_level = 2
        job_simkey = ""
        jobs_breaker(task_o_breaker)
    elif n >= 107 and n <= 118:
        if job_pov == 2:
            for s in range(6):
                if job_bk[5 - s] == 0:
                    job_sel = 5 - s
            press("e")
    elif n == 119:
        check("breaker POV restored power", job_pov == 0 and task_done("breaker") == 1)
        check("closing checklist tracked (pumps, drawer)", job_cl[3] == 1 and job_cl[5] == 1)
        print("events: " + t_events)
        print("todo: " + str(len(job_todo)) + " cleaned " + str(job_cleaned) + " cash " + money_fmt(cash))
        return 0
    return 6


with sprite("Test", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global dt, t_last_sfx, t_line, t_lotto, t_pumps, t_events, t_m0, t_j, act, clock
        t_last_sfx = ""
        t_line = ""
        t_lotto = -1
        t_pumps = 0
        t_events = ""
        t_m0 = 0
        t_j = -1
        engine_init()
        player_init()
        ui_init()
        story_init()
        npc_init()
        tasks_init()
        money_init()
        act = 1
        reset_timer()
        last = timer()
        step = 0
        wait_f = 5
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
                    print("--- done")
                else:
                    step += 1
            tasks_update()
            if step >= 0 and wait_f == 1:
                print(str(step) + ": tk " + str(task_tk) + " held " + held + " | " + prompt + " | " + t_last_sfx)
