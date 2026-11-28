"""Traffic test scene (TRAFFIC agent): Route 9, pull-ins, pumps, delivery truck, act-3 cars.

  bin/scratchpy run games/nightshift/dev/test_traffic.py --frames 1500 --full --png /tmp/tr.png --png-every 100

Real engine + traffic.py; CUSTOMERS/JOBS hand-offs are the traffic_stubs fallbacks (cars self-serve),
the test "console" authorizes any CALL pump after 4 s. 3 sim steps of 0.05 s per frame, the story
clock runs at 0.5 game min per sim second from 9:35 PM; at 200 s it jumps to act 3 (1:58 AM).
Camera: follows the first car on the lot from (14, 1.0); 40-58 s and after 215 s looks at Route 9
from the shoulder; 60-72 s the player stands in the north lane (honk); the alley while the
delivery truck is around. HIT / OVERLAP lines flag a car corner inside a pump island or the store
front, or two cars closer than 2 m.
"""

from ..traffic_stubs import *
from ..world import *
from ..engine import *
from ..player import *
from ..audio import *
from ..script_lines import *
from ..traffic import *


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


def ui_notify(text):
    print(f"[{round(t_sim)}s] NOTE {text}")


with sprite("Game", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    def view(x, y, look, pt, z):
        global px_v, py_v, yaw_v
        global px, py, yaw, pitch, cam_z
        px = x
        py = y
        yaw = look
        pitch = pt
        player_update()
        cam_z = z

    def report():
        n = 0
        for c in range(1, TR_MAX + 1):
            if tr_mode[c - 1] != 0:
                n += 1
                o = tr_obj[c - 1]
                print(f"   car {c} k{obj_k[o]} m{tr_mode[c - 1]} plan{tr_plan[c - 1]} pump{tr_pump[c - 1]} st{tr_st[c - 1]} at {round(obj_x[o], 1)},{round(obj_y[o], 1)} yaw {round(obj_yaw[o])} v {round(tr_v[c - 1], 1)} seg {tr_si[c - 1]}/{tr_nq[c - 1]}")
        print(f"[{round(t_sim)}s] clock {round(clock)} act {act} cars {n} pumps {pump_state} cents {pump_cents} truck {tr_delivery_state} driveoffs {tr_driveoffs} calls {tr_calls}")

    @when_flag_clicked
    def main():
        global dt, light_level, flashlight_on, act, clock, t_sim, npc_obj, npc_pump_used, vm_kind
        engine_init()
        player_init()
        npc_obj = []
        npc_pump_used = [0, 0, 0, 0]
        light_level = 0
        flashlight_on = 0
        vm_kind = -1
        act = 1
        clock = 215
        t_sim = 0
        traffic_init()
        px_v = 13.0
        py_v = 1.0
        yaw_v = 160
        auth_t = [0, 0, 0, 0]
        fr = 0
        while True:
            for s in range(3):
                dt = 0.05
                t_sim += dt
                clock += dt * 0.5
                if t_sim > 200 and act == 1:
                    act = 3
                    clock = 478
                    pump_shutoff_all()
                for p in range(4):
                    if pump_state[p] == 1:
                        auth_t[p] += dt
                        if auth_t[p] > 4:
                            pump_authorize(p, 0)
                            print(f"[{round(t_sim)}s] console: authorize pump {p + 1}")
                    else:
                        auth_t[p] = 0
                if tr_delivery_state == 2 and tr_truck_wait == 1 and clock > tr_truck_clock + 6:
                    traffic_delivery_done()
                traffic_update()
                for c in range(1, TR_MAX + 1):
                    if tr_mode[c - 1] != 0:
                        o = tr_obj[c - 1]
                        for c2 in range(c + 1, TR_MAX + 1):
                            if tr_mode[c2 - 1] != 0:
                                ox = obj_x[o] - obj_x[tr_obj[c2 - 1]]
                                oy = obj_y[o] - obj_y[tr_obj[c2 - 1]]
                                if ox * ox + oy * oy < 4 and fr % 3 == 0:
                                    print(f"OVERLAP cars {c} {c2} at {round(obj_x[o], 1)},{round(obj_y[o], 1)} t {round(t_sim, 1)} | {tr_plan[c - 1]} {tr_pump[c - 1]} seg {tr_si[c - 1]}.{tr_wi[c - 1]} v {round(tr_v[c - 1], 1)} yaw {round(obj_yaw[o])} | {tr_plan[c2 - 1]} {tr_pump[c2 - 1]} seg {tr_si[c2 - 1]}.{tr_wi[c2 - 1]} v {round(tr_v[c2 - 1], 1)} yaw {round(obj_yaw[tr_obj[c2 - 1]])} at {round(obj_x[tr_obj[c2 - 1]], 1)},{round(obj_y[tr_obj[c2 - 1]], 1)}")
                        for q in range(4):
                            hl = TR_HALF[tr_ty[c - 1]] * (1 if q < 2 else -1)
                            hw = 0.85 * (1 if q % 2 == 0 else -1)
                            qx = obj_x[o] + cosd(obj_yaw[o]) * hl - sind(obj_yaw[o]) * hw
                            qy = obj_y[o] + sind(obj_yaw[o]) * hl + cosd(obj_yaw[o]) * hw
                            bad = 0
                            if qy > 3.65 and qy < 4.75 and ((qx > 6.05 and qx < 9.55) or (qx > 19.25 and qx < 22.75)):
                                bad = 1
                            if qy > 7.8 and qy < 25.8 and qx > 1.2 and qx < 27.6:
                                bad = 2
                            if bad > 0 and fr % 3 == 0:
                                print(f"HIT {bad} car {c} plan {tr_plan[c - 1]} pump {tr_pump[c - 1]} seg {tr_si[c - 1]}.{tr_wi[c - 1]} at {round(qx, 2)},{round(qy, 2)} ctr {round(obj_x[o], 2)},{round(obj_y[o], 2)} yaw {round(obj_yaw[o])} t {round(t_sim, 1)}")
            # track a car: the first one in the lot, else the nearest one on the road
            tc = 0
            for c in range(1, TR_MAX + 1):
                if tc == 0 and tr_mode[c - 1] > 0 and tr_plan[c - 1] != 6 and tr_plan[c - 1] != 0:
                    tc = c
            if tc == 0:
                bd = 999
                for c in range(1, TR_MAX + 1):
                    if tr_mode[c - 1] == 1:
                        dd = abs(obj_x[tr_obj[c - 1]] - 14)
                        if dd < bd:
                            bd = dd
                            tc = c
            cx = 14
            cy = 1.0
            if (t_sim > 40 and t_sim < 58) or t_sim > 215:
                view(12, 0.4, 320, -2, 1.62)          # Route 9 from the shoulder
            elif t_sim > 60 and t_sim < 72:
                view(7.5, 2.7, 180, -4, 1.62)          # stand in the north lane: honk
            elif tr_delivery_state >= 1 and tr_delivery_state <= 3 and act == 1:
                view(2.6, 26.9, 0, -6, 2.4)
            elif tc > 0:
                view(cx, cy, atan2d(obj_y[tr_obj[tc - 1]] - cy, obj_x[tr_obj[tc - 1]] - cx), -14, 3.6)
            else:
                view(cx, cy, 300, -6, 3.0)
            render_world()
            if fr % 50 == 0:
                report()
            fr += 1
