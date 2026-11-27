"""ANOMALY dev scene: every CCTV camera, then every anomaly opened and looked at, then fixed.

  bin/scratchpy run games/nightshift/dev/test_anomaly.py --frames 420 --full --png /tmp/an.png --png-every 10

Each step lasts 6 frames (one PNG per step with --png-every 10, taken on the step's last frame).
Steps 0-7: cameras 1-8; 8-10: pan left/right, zoom; 11..: anomalies (see T_VIEW); then the
Lost & Found fix of the raincoat (map snaps back) and a dread/microsleep/HUD check.
Prints a PASS/FAIL line per check at the end.
"""

import math
from ..traffic_stubs import *
from ..anomaly_stubs import *
from ..jobs_stubs import *
from ..story_stubs import *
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
from ..story import *
from ..money import *
from ..core import *
from ..anomaly import *

STEP = 10
TYB = LEGEND.index("B")
TYW = LEGEND.index("w")
TYS = LEGEND.index("S")
# per anomaly type: where to stand (cells) to look at its source / effect
AN_TV_X = [21.6, 29.0, 12.5, 29.0, 31.0, 41.0, 25.5, 40.2, 9.5, 30.0, 36.0, 41.0, 38.5, 0, 12.0]
AN_TV_Y = [34.4, 22.0, 28.7, 33.5, 24.5, 22.0, 37.5, 36.0, 16.5, 10.5, 27.0, 24.5, 22.0, 0, 17.0]
N_CAM_STEPS = 11
EXTRA = 6




with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


def look_at(x, y, z):
    global yaw, pitch
    dx = x - px
    dy = y - py
    yaw = atan2d(dy, dx)
    pitch = max(-30, min(30, atan2d(z - pz, math.sqrt(dx * dx + dy * dy))))


def stand(cx, cy):
    global px, py
    px = cx * CELL
    py = cy * CELL


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)


def setup_step(s):
    global task_cctv_cam, cc_pan, cc_zoom_on, held, task_held_obj, tiredness, dread, an_blink_cd
    if task_cctv_on == 1 and s >= N_CAM_STEPS:
        cctv_leave()
    if s < 8:
        if task_cctv_on == 0:
            cctv_enter()
        task_cctv_cam = s
        cc_pan = 0
        print("step " + str(s) + ": CAM " + str(s + 1) + " " + CC_NAMES[s])
    elif s == 8:
        task_cctv_cam = 3
        cc_pan = -55
        print("step 8: CAM 4 panned left")
    elif s == 9:
        cc_pan = 55
        print("step 9: CAM 4 panned right")
    elif s == 10:
        task_cctv_cam = 1
        cc_pan = 0
        cc_zoom_on = 1
        print("step 10: CAM 2 zoomed")
    elif s < N_CAM_STEPS + AN_N:
        sa_t = s - N_CAM_STEPS
        an_var[sa_t] = 0
        an_cam1[sa_t] = 0
        if sa_t == AT_FIGURE:
            an_var[sa_t] = 3
        an_ever_set()
        an_on[sa_t] = 1
        an_open(sa_t)
        if sa_t == AT_FIGURE:
            cctv_enter()
            task_cctv_cam = 3
        else:
            stand(AN_TV_X[sa_t], AN_TV_Y[sa_t])
            look_at(AN_SX[an_si(sa_t)], AN_SY[an_si(sa_t)], AN_PICKZ[sa_t])
            if sa_t == AT_DRAWING:
                stand(19.0, 37.5)
                look_at(22 * CELL, 37.5 * CELL, 1.2)
        print("step " + str(s) + ": open " + AN_NAMES[sa_t] + "  open=" + str(anomaly_open) + " fixed=" + str(anomaly_fixed)
              + " taught=" + str(an_taught) + " held=" + held)
    else:
        e = s - N_CAM_STEPS - AN_N
        if e == 0:
            # carry the raincoat to the Lost & Found and drop it in
            check("shelf run 3 shifted", map_type(35 * MAP_W + 10) == TYB)
            check("restroom door sealed", map_type(37 * MAP_W + 22) == TYW)
            check("register blocked", an_job_blocked("register") == 1)
            check("clock stuck", ui_clock_text() == "2:14 AM")
            task_pick(an_obj[AT_RAINCOAT], "danny", "pickup")
            stand(AN_LF_X / CELL + 1.6, AN_LF_Y / CELL)
            look_at(obj_x[an_lf], obj_y[an_lf], obj_z[an_lf] + 0.4)
            anomaly_update()
            check("Lost & Found targeted", an_tt == 99)
            n0 = anomaly_open
            an_interact()
            check("raincoat fixed", anomaly_open == n0 - 1 and an_on[AT_RAINCOAT] == 0 and held == "")
            check("shelf run 3 back", map_type(35 * MAP_W + 10) != TYB)
            check("STORE IS WRONG counter on", an_taught == 1)
            stand(21.5, 36.5)
            look_at(20.8 * CELL, 32 * CELL, 1.0)
            print("step " + str(s) + ": raincoat fixed via Lost & Found  " + t_dbg())
        elif e == 1:
            dread = 60
            print("step " + str(s) + ": dread 60 (vignette + glitch + drift)")
        elif e == 2:
            tiredness = 90
            an_blink_cd = 0
            print("step " + str(s) + ": microsleep")
        elif e == 3:
            anomaly_clear_all()
            check("clear_all: nothing open", anomaly_open == 0)
            check("clear_all: restroom door back", map_type(37 * MAP_W + 22) != TYW)
            check("clear_all: aisle back", map_type(24 * MAP_W + 15) != TYS)
            check("clear_all: clock runs", an_clock_stuck == 0 and an_block_register == 0)
            dread = 0
            tiredness = 20
            stand(29.0, 22.0)
            look_at(17.5 * CELL, 20.6 * CELL, 0.5)
            print("step " + str(s) + ": all cleared")
        elif e == 4:
            # rate spawn + caps
            anomaly_set_rate(60)
            print("step " + str(s) + ": rate 60/min (cap " + str(an_cap()) + ")")
        elif e == 5:
            check("cap respected", an_count(0) <= an_cap())
            anomaly_set_rate(0)
            anomaly_clear_all()
            check("subtle spawn", anomaly_spawn("subtle") == 1 and an_on[AT_CHAIR] + an_on[AT_HAND] == 1)
            check("cap blocks a 2nd before 11:30 PM", anomaly_spawn("any") == 0)
            print("step " + str(s) + ": busy " + str(an_count(0)) + "  " + t_dbg())


def t_dbg():
    return "dread " + str(round(dread)) + " open " + str(anomaly_open) + " fixed " + str(anomaly_fixed) + " cap " + str(an_cap())


def an_ever_set():
    global an_ever
    an_ever = 1


with sprite("Game", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global dt, game_state, ui_debug_text
        ui_init()
        core_new_game()
        anomaly_init()
        game_state = "playing"
        hide()
        f = 0
        while True:
            dt = 1 / 30
            if f % STEP == 4:
                setup_step(f // STEP)       # PNGs land on f % 10 == 0: 6 frames after the setup
            ui_debug_text = "step " + str((f - 4) // STEP)
            ui_update()
            if game_state == "playing":
                if task_cctv_on == 0:
                    player_update()
                traffic_update()
                tasks_update()
                anomaly_update()
            render_world()
            anomaly_draw()
            ui_draw()
            f += 1
            if f // STEP >= N_CAM_STEPS + AN_N + EXTRA:
                stop_all()

