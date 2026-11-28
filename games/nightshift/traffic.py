"""Route 9 traffic, pull-ins, the pumps, the delivery truck and the act-3 cars (TRAFFIC).

Road: lanes EB y = -1.9 (yaw 0) and WB y = -5.3 (yaw 180), north of the map.
Lot: cars enter by the west driveway, stop at a pump (or pull over on the shoulder in
front of the store), leave by the east driveway. Every car follows a queue of route
segments (compile-time tables), so one routine drives everything. Scheduled on the
story clock. Written for size: car ids are 1..TR_MAX (lists are read with [c - 1],
which compiles to a plain item lookup).

API
  traffic_init(), traffic_retry(), traffic_update()
  pump_state[i] (i = 0..3 = pump 1..4): 0 idle, 1 CALL (driver waits at the pump for
      authorization), 2 WAIT (driver went inside), 3 PUMPING, 4 DONE, 5 OFF, 6 BLOCKED
  pump_auth[i] cents authorized (0 = open / post-pay), pump_cents[i] pumped so far, pump_car[i] (-1 none)
  pump_authorize(i, cents)    console / prepay (cents 0 = open authorization: drive-off risk)
  pump_shutoff_all(), pump_on_all()
  traffic_request_car()       CUSTOMERS: 1 = a car is coming, I'll call cust_arrive_from_car
  traffic_customer_done(car), traffic_customer_lost(car), traffic_car_pump(car), traffic_owed(car)
  traffic_delivery_done()     the delivery driver is back in the truck -> it leaves
  traffic_ghost_car(on)       the broken-down car, empty, lights on (2 AM; auto unless tr_ghost_auto = 0)
  traffic_slow_car()          the no-lights car crawling past (act 3; auto ~1:40 AM)
  tr_calls, tr_driveoffs, tr_delivery_state (0 none, 1 arriving, 2 parked, 3 leaving, 4 gone)
"""

import math
import random
from world import *
from engine import *
from models import MODEL_COUNT, N_KINDS, VARIANT_RGB
from kinds3 import *
from audio import *
from script_lines import *
from money import money_fmt

# --- car types: sedan, pickup, minivan, hatch, semi, box truck (K_CAR until modeled) ---
_TR_KINDS = [K_CAR_SEDAN, K_CAR_PICKUP, K_CAR_MINIVAN, K_CAR_HATCH, K_TRUCK_SEMI, K_DELIVERY_TRUCK]
TR_KIND = [k if (k < N_KINDS and MODEL_COUNT[k] > 0) else 14 for k in _TR_KINDS]
TR_HALF = [2.3, 2.65, 2.5, 2.05, 8.0, 3.7]           # half length (m)
TR_ARM = [h * 0.75 for h in TR_HALF]                  # centre -> rear axle (steering pivot)
TY_SEMI, TY_TRUCK = 4, 5
TR_PAINTS = [0, 1, 2, 4, 7, 11] + ([32, 33, 34, 35, 36] if len(VARIANT_RGB) > 36 else [])
TR_NPAINT = len(TR_PAINTS)
TR_GHOST_PAINT = 33 if len(VARIANT_RGB) > 36 else 7
TR_HAS_NOZZLE = 1 if (K_GAS_NOZZLE < N_KINDS and MODEL_COUNT[K_GAS_NOZZLE] > 0) else 0

TR_MAX = 8
TR_Q = 6                        # route segments queued per car
TR_C_START = 180                # 9:00 PM (story clock: minutes after 6 PM)
TR_C_POWER = 480                # 2:00 AM
EB = -1.9
WB = -5.3
NL = 2.6                        # lot lanes north / south of the pump islands
SL = 6.1
TURN_R = 1.6                    # minimum turning radius (m)
PUMP_RATE = 90                  # cents per second

# stop spots: pumps 0..3 (car heading east), 4 = shoulder in front of the store
TR_SPOT_X = [8.0, 10.1, 20.6, 22.0, 15.0]
TR_SPOT_Y = [NL, SL, NL, SL, 0.5]
TR_DOOR_X = [PUMP_X[0] + 0.1, PUMP_X[1] + 0.1, PUMP_X[2] + 0.1, PUMP_X[3] + 0.1, 14.0]
TR_DOOR_Y = [NL + 1.2, SL - 1.2, NL + 1.2, SL - 1.2, 1.5]
TR_DOOR_YAW = [90, 270, 90, 270, 90]
TR_PICK_ORDER = [3, 2, 0, 1]
TR_SPOT_YAW = [180, 0, 0, 0, 0]         # pump 1 is reached by a U-turn: the car faces west
TR_NOZ_X = [TR_SPOT_X[0] + 1.4] + [s - 1.4 for s in TR_SPOT_X[1:]]
TR_NOZ_Y = [NL + 0.85, SL - 0.85, NL + 0.85, SL - 0.85, 0]
TRUCK_DOOR_X, TRUCK_DOOR_Y = 13.8, 28.5

# flags per route point
F_STOP, F_REV, F_YIELD, F_PAUSE, F_END, F_GIVE, F_PIVOT = 1, 2, 4, 8, 16, 32, 64
# route segments: (x, y, flags) lists; RT_* flatten them
TR_SEGS = [
    [(-3.0, EB, 0), (-1.0, EB, F_GIVE), (2.0, -1.3, 0), (3.3, 0.3, 0)],                 # 0 turn in (gives way to cars leaving)
    [(3.2, 2.0, 0), (3.1, 3.6, 0), (3.5, 5.0, 0), (4.6, 5.75, 0), (5.9, SL, 0), (7.4, SL, 0)],   # 1 down into the south lane
    [(11.4, SL, 0), (14.6, 5.9, F_PIVOT), (16.2, 4.35, F_PIVOT), (14.6, 2.75, 0), (12.6, NL, 0), (10.8, NL, 0)],   # 2 U-turn (pump 1, faces west)
    [(11.4, SL, F_PIVOT), (13.0, 4.6, F_PIVOT), (14.4, 3.1, 0), (15.8, NL, 0), (18.0, NL, 0)],   # 3 gap: south -> north lane
    [(TR_SPOT_X[0], NL, F_STOP)],                                                       # 4 stop pump 1
    [(TR_SPOT_X[1], SL, F_STOP)],                                                       # 5 stop pump 2
    [(TR_SPOT_X[2], NL, F_STOP)],                                                       # 6 stop pump 3
    [(TR_SPOT_X[3], SL, F_STOP)],                                                       # 7 stop pump 4
    [(-3.0, EB, 0), (11.0, -1.3, 0), (13.0, 0.3, 0), (TR_SPOT_X[4], 0.5, F_STOP)],      # 8 pull over (EB)
    [(16.6, 0.4, F_YIELD), (18.6, -0.9, 0), (21.0, EB, 0), (95.0, EB, F_END)],          # 9 back onto the road
    [(24.0, 2.6, F_PIVOT), (25.2, 1.3, F_YIELD + F_PIVOT)],                            # 10 north lane out (east)
    [(23.4, 6.0, 0), (24.7, 3.8, F_PIVOT), (24.7, 1.4, F_YIELD)],                       # 11 south lane out (east)
    [(25.2, -0.2, 0), (26.3, -1.4, 0), (28.3, EB, 0), (95.0, EB, F_END)],                # 12 join east
    [(25.0, -0.8, 0), (24.4, -2.7, 0), (23.1, -4.7, 0), (20.9, WB, 0), (-65.0, WB, F_END)],   # 13 join west
    [(95.0, EB, F_END)],                                                                # 14 drive east
    [(-65.0, WB, F_END)],                                                               # 15 drive west
    [(27.5, EB, 0), (30.2, -1.0, 0), (31.0, 1.2, 0), (31.0, 22.0, 0), (32.4, 25.4, 0), (34.5, 26.8, 0),
     (37.0, 27.0, F_PAUSE), (28.0, 27.0, F_REV), (10.1, 27.0, F_REV + F_STOP)],         # 16 truck backs into the alley
    [(16.0, 27.0, 0), (28.0, 27.0, 0), (30.6, 25.0, 0), (31.0, 21.0, 0), (31.0, 1.0, 0), (31.2, 0.2, F_YIELD),
     (32.3, -1.3, 0), (34.5, EB, 0), (95.0, EB, F_END)],                                # 17 truck leaves
    [(4.6, NL, F_YIELD), (3.6, NL, F_PIVOT), (3.3, 1.4, F_PIVOT), (3.4, 0.3, F_PIVOT)],  # 18 pump 1 out (west driveway)
    [(4.4, -1.2, 0), (6.6, EB, 0), (95.0, EB, F_END)],                                   # 19 west driveway -> east
    [(2.4, -2.7, 0), (1.0, -4.7, 0), (-1.2, WB, 0), (-65.0, WB, F_END)],                # 20 west driveway -> west
]
RT_X = [p[0] for s in TR_SEGS for p in s]
RT_Y = [p[1] for s in TR_SEGS for p in s]
RT_F = [p[2] for s in TR_SEGS for p in s]
RT_START = [sum(len(s) for s in TR_SEGS[:i]) for i in range(len(TR_SEGS))]
RT_LEN = [len(s) for s in TR_SEGS]
S_EB_IN, S_SL_IN, S_GAP_U, S_GAP_N, S_STOP0, S_PARK, S_PARK_OUT = 0, 1, 2, 3, 4, 8, 9
S_NL_OUT, S_SL_OUT, S_JOIN_E, S_JOIN_W, S_ROAD_E, S_ROAD_W = 10, 11, 12, 13, 14, 15
S_TRUCK_IN, S_TRUCK_OUT, S_WEST_OUT, S_WJOIN_E, S_WJOIN_W = 16, 17, 18, 19, 20

# plans / stopped states / pump states
P_PASS, P_PREPAY, P_POSTPAY, P_PARK, P_BROKEN, P_SLOW, P_TRUCK, P_GHOST = 0, 1, 2, 3, 4, 5, 6, 7
S_INSIDE, S_CALL, S_PUMP, S_SOON, S_BROKEN, S_TRUCK = 1, 2, 3, 4, 5, 6
PS_IDLE, PS_CALL, PS_WAIT, PS_PUMPING, PS_DONE, PS_OFF, PS_BLOCKED = 0, 1, 2, 3, 4, 5, 6


def traffic_init():
    global tr_ready, tr_obj, tr_mode, tr_ty, tr_v, tr_vmax, tr_plan, tr_pump, tr_si, tr_wi, tr_nq, tr_sq
    global tr_t, tr_st, tr_snd, tr_drv, tr_owed, tr_done, tr_noz, tr_doff
    global pump_state, pump_auth, pump_cents, pump_car, pump_target, pump_pre, tr_pumps_off
    global tr_calls, tr_driveoffs, tr_next_road, tr_next_pull, tr_doff_clock, tr_call_note, tr_served
    global tr_delivery_state, tr_delivery_clock, tr_truck, tr_truck_wait, tr_truck_clock
    global tr_broken_clock, tr_broken_ty, tr_broken_done, tr_ghost, tr_ghost_auto, tr_ghost_seen
    global tr_slow_clock, tr_slow_done, tr_slow_car, tr_slow_said, tr_honked, tr_auto_pullins
    tr_ready = 1
    tr_obj = []
    tr_mode = []
    tr_ty = []
    tr_v = []
    tr_vmax = []
    tr_plan = []
    tr_pump = []
    tr_si = []
    tr_wi = []
    tr_nq = []
    tr_t = []
    tr_st = []
    tr_snd = []
    tr_drv = []
    tr_owed = []
    tr_done = []
    tr_noz = []
    tr_doff = []
    tr_sq = []
    for i in range(TR_MAX):
        tr_obj.append(0)
        tr_mode.append(0)
        tr_ty.append(0)
        tr_v.append(0)
        tr_vmax.append(0)
        tr_plan.append(0)
        tr_pump.append(0)
        tr_si.append(0)
        tr_wi.append(0)
        tr_nq.append(0)
        tr_t.append(0)
        tr_st.append(0)
        tr_snd.append(0)
        tr_drv.append(0)
        tr_owed.append(0)
        tr_done.append(0)
        tr_noz.append(0)
        tr_doff.append(0)
        for k in range(TR_Q):
            tr_sq.append(0)
    pump_state = [0, 0, 0, 0]
    pump_auth = [0, 0, 0, 0]
    pump_cents = [0, 0, 0, 0]
    pump_car = [-1, -1, -1, -1]
    pump_target = [0, 0, 0, 0]
    pump_pre = [-1, -1, -1, -1]
    tr_pumps_off = 0
    tr_calls = 0
    tr_driveoffs = 0
    tr_served = 0
    tr_next_road = 2
    tr_next_pull = TR_C_START + random.uniform(10, 20)
    tr_doff_clock = TR_C_START + 20
    tr_call_note = 0
    tr_delivery_state = 0
    tr_delivery_clock = random.uniform(255, 268)      # 10:15-10:28 PM
    tr_truck = 0
    tr_truck_wait = 0
    tr_truck_clock = 0
    tr_broken_clock = random.uniform(222, 236)        # 9:42-9:56 PM
    tr_broken_ty = random.randint(0, 3)
    tr_broken_done = 0
    tr_ghost = 0
    tr_ghost_auto = 1
    tr_ghost_seen = 0
    tr_slow_clock = random.uniform(455, 468)          # 1:35-1:48 AM
    tr_slow_done = 0
    tr_slow_car = 0
    tr_slow_said = 0
    tr_honked = 0
    tr_auto_pullins = 1


def traffic_retry():
    """Retry from 1:00 AM (act 3): clear every car and shut the pumps; act-3 events can recur."""
    global tr_slow_done, tr_ghost, tr_ghost_seen, tr_truck, tr_slow_car, tr_pumps_off
    for c in range(1, TR_MAX + 1):
        tr_free(c)
    tr_slow_done = 0
    tr_ghost = 0
    tr_ghost_seen = 0
    tr_truck = 0
    tr_slow_car = 0
    tr_pumps_off = 1
    for p in range(4):
        pump_state[p] = PS_OFF


# ------------------------------------------------------------------ helpers

def tr_free(c):
    """remove car c (and its driver/nozzle objects), release its spot."""
    if tr_mode[c - 1] > 0:
        free_obj(tr_obj[c - 1])
        tr_unpump(c)
    tr_mode[c - 1] = 0
    tr_free_spot(c)


def tr_free_spot(c):
    p = tr_pump[c - 1]
    if p >= 0 and p < 4:
        if pump_car[p] == c:
            pump_car[p] = -1
            pump_state[p] = PS_OFF if tr_pumps_off == 1 else PS_IDLE
            pump_auth[p] = 0
            pump_cents[p] = 0
            npc_pump_used[p] = 0
    tr_pump[c - 1] = -1


def tr_unpump(c):
    """the driver gets back in (remove my static driver) and the nozzle goes back."""
    if tr_drv[c - 1] >= 0:
        free_obj(tr_drv[c - 1])
        tr_drv[c - 1] = -1
    if tr_noz[c - 1] >= 0:
        free_obj(tr_noz[c - 1])
        tr_noz[c - 1] = -1


def tr_spawn(ty, plan, eb, x):
    """a car entering Route 9 at x (eb = 1 eastbound); its route is queued by the caller."""
    ly = EB if eb == 1 else WB
    for c in range(1, TR_MAX + 1):
        if tr_mode[c - 1] > 0:
            if abs(obj_x[tr_obj[c - 1]] - x) < 14 and abs(obj_y[tr_obj[c - 1]] - ly) < 1:
                return 0
    for c in range(1, TR_MAX + 1):
        if tr_mode[c - 1] == 0:
            o = spawn_obj(TR_KIND[ty], x, ly, 0 if eb == 1 else 180)
            obj_c1[o] = TR_PAINTS[random.randint(0, TR_NPAINT - 1)]
            tr_obj[c - 1] = o
            tr_mode[c - 1] = 1
            tr_ty[c - 1] = ty
            tr_vmax[c - 1] = random.uniform(14, 20) if ty < TY_SEMI else random.uniform(12, 16)
            tr_v[c - 1] = tr_vmax[c - 1]
            tr_plan[c - 1] = plan
            tr_pump[c - 1] = -1
            tr_nq[c - 1] = 0
            tr_si[c - 1] = 0
            tr_wi[c - 1] = 0
            tr_t[c - 1] = 0
            tr_st[c - 1] = 0
            tr_drv[c - 1] = -1
            tr_noz[c - 1] = -1
            tr_owed[c - 1] = 0
            tr_done[c - 1] = 0
            tr_doff[c - 1] = 0
            return c
    return 0


def tr_push(c, seg):
    n = tr_nq[c - 1]
    tr_sq[(c - 1) * TR_Q + n] = seg
    tr_nq[c - 1] = n + 1


def tr_route(c):
    """start following a freshly queued route."""
    tr_si[c - 1] = 0
    tr_wi[c - 1] = 0
    tr_t[c - 1] = 0
    tr_mode[c - 1] = 1


def tr_pick(allow_park):
    """a free pump 0..3, 4 = shoulder, -1 none. Every pump route passes the pump-2 spot."""
    best = -1
    if tr_pumps_off == 0 and act < 3:
        for i in range(4):
            p = TR_PICK_ORDER[i]
            if best < 0 and pump_car[p] < 0 and npc_pump_used[p] == 0 and pump_state[p] == PS_IDLE and pump_car[1] < 0:
                if random.random() < 0.7 or p == 1:
                    best = p
    if allow_park == 1 and (best < 0 or random.random() < 0.25):
        best = 4
        for c in range(1, TR_MAX + 1):
            if tr_mode[c - 1] > 0 and tr_pump[c - 1] == 4:
                best = -1
    return best


def tr_pull_in(plan, p, ty):
    """a car down the road that will stop at spot p; returns car id or 0."""
    c = tr_spawn(ty, plan, 1, -42)           # pull-ins come from the west (right turn in)
    if c > 0:
        tr_pump[c - 1] = p
        if p == 4:
            tr_push(c, S_PARK)
            return c
        pump_car[p] = c
        npc_pump_used[p] = 1
        tr_push(c, S_EB_IN)
        tr_push(c, S_SL_IN)
        if p == 0:
            tr_push(c, S_GAP_U)
        if p == 2:
            tr_push(c, S_GAP_N)
        tr_push(c, S_STOP0 + p)
    return c


def tr_leave(c):
    """drive away from the spot car c is stopped at."""
    p = tr_pump[c - 1]
    o = tr_obj[c - 1]
    tr_unpump(c)
    obj_pose[o] = 0
    sfx_at("car_start", obj_x[o], obj_y[o])
    tr_nq[c - 1] = 0
    if p == 4:
        tr_push(c, S_PARK_OUT)
    elif p == 0:
        tr_push(c, S_WEST_OUT)
        tr_push(c, S_WJOIN_E if random.random() < 0.55 else S_WJOIN_W)
    else:
        if p == 1 and pump_car[3] >= 0 and pump_car[2] < 0:
            tr_push(c, S_GAP_N)
            p = 2
        tr_push(c, S_NL_OUT if p == 2 else S_SL_OUT)
        tr_push(c, S_JOIN_E if random.random() < 0.55 else S_JOIN_W)
    tr_free_spot(c)
    tr_route(c)
    tr_vmax[c - 1] = random.uniform(14, 19)
    tr_st[c - 1] = 0


# ------------------------------------------------------------------ public API

def traffic_request_car():
    """CUSTOMERS: 1 = a car is on its way and will call cust_arrive_from_car when parked."""
    if tr_ready == 1 and act < 2:
        p = tr_pick(1)
        if p >= 0:
            if tr_pull_in(P_PARK if p == 4 else P_PREPAY, p, random.randint(0, 3)) > 0:
                return 1
    return 0


def traffic_customer_done(car_id):
    if car_id >= 1 and car_id <= TR_MAX:
        tr_done[car_id - 1] = 1


def traffic_customer_lost(car_id):
    """the driver will never come back: the car stays parked, its pump blocked."""
    if car_id >= 1 and car_id <= TR_MAX:
        tr_done[car_id - 1] = 2
        p = tr_pump[car_id - 1]
        if p >= 0 and p < 4:
            pump_state[p] = PS_BLOCKED


def traffic_car_pump(car_id):
    if car_id >= 1 and car_id <= TR_MAX:
        if tr_pump[car_id - 1] < 4:
            return tr_pump[car_id - 1]
    return -1


def traffic_owed(car_id):
    if car_id >= 1 and car_id <= TR_MAX:
        return tr_owed[car_id - 1]
    return 0


def pump_authorize(i, cents):
    """console / prepay: cents > 0 prepaid amount, 0 = open authorization (post-pay)."""
    if i >= 0 and i <= 3:
        st = pump_state[i]
        if st == PS_IDLE or st == PS_CALL or st == PS_WAIT:
            sfx_at("pump_beep", PUMP_X[i], PUMP_Y[i])
            c = pump_car[i]
            if c > 0 and tr_mode[c - 1] == 2:
                tr_start_pump(c, cents)
            else:
                pump_pre[i] = cents          # paid before the car got here


def tr_start_pump(c, cents):
    p = tr_pump[c - 1]
    pump_auth[p] = cents
    pump_cents[p] = 0
    pump_pre[p] = -1
    pump_target[p] = cents if cents > 0 else random.randint(1400, 4299)
    pump_state[p] = PS_PUMPING
    if tr_st[c - 1] == S_CALL:
        tr_st[c - 1] = S_PUMP
    sfx_at("pump_handle", PUMP_X[p], PUMP_Y[p])
    if TR_HAS_NOZZLE == 1:
        tr_noz[c - 1] = spawn_obj(K_GAS_NOZZLE, TR_NOZ_X[p], TR_NOZ_Y[p], TR_DOOR_YAW[p])


def pump_shutoff_all():
    global tr_pumps_off
    tr_pumps_off = 1
    for p in range(4):
        if pump_car[p] < 0:
            pump_state[p] = PS_OFF


def pump_on_all():
    global tr_pumps_off
    tr_pumps_off = 0
    for p in range(4):
        if pump_state[p] == PS_OFF:
            pump_state[p] = PS_IDLE


def traffic_delivery_done():
    global tr_truck_wait
    tr_truck_wait = 0


def traffic_delivery_left():
    """CUSTOMERS' name for traffic_delivery_done (their stub in npc.py)."""
    traffic_delivery_done()


def traffic_ghost_car(on):
    """the broken-down car back at pump 4, empty, headlights on, engine idling."""
    global tr_ghost
    if on == 1:
        if tr_ghost == 0:
            if pump_car[3] > 0:
                tr_free(pump_car[3])
            c = tr_spawn(tr_broken_ty, P_GHOST, 1, TR_SPOT_X[3])
            if c > 0:
                o = tr_obj[c - 1]
                obj_y[o] = SL
                obj_c1[o] = TR_GHOST_PAINT
                tr_mode[c - 1] = 2
                tr_st[c - 1] = S_BROKEN
                tr_pump[c - 1] = 3
                pump_car[3] = c
                pump_state[3] = PS_BLOCKED
                tr_ghost = c
    elif tr_ghost > 0:
        tr_free(tr_ghost)
        tr_ghost = 0


def traffic_slow_car():
    """the no-lights car crawling west past the store (act 3)."""
    global tr_slow_done, tr_slow_car
    if tr_slow_done == 0:
        c = tr_spawn(0, P_SLOW, 0, 62)
        if c > 0:
            tr_slow_done = 1
            tr_slow_car = c
            tr_push(c, S_ROAD_W)
            obj_c1[tr_obj[c - 1]] = 4
            obj_pose[tr_obj[c - 1]] = 1                  # no lights
            tr_vmax[c - 1] = 3.2
            tr_v[c - 1] = 3.2
            story_event("ghost_car", 0)


# ------------------------------------------------------------------ driving

def tr_block(c, x, y, hx, hy, v):
    """speed limit from whatever is ahead (other cars, the player, people); sets tr_by_player."""
    global tr_by_player
    tr_by_player = 0
    look = 5 + v * 1.7
    half = TR_HALF[tr_ty[c - 1]]
    lim = 99
    for j in range(1, TR_MAX + 1):
        if tr_mode[j - 1] > 0 and j != c:
            oj = tr_obj[j - 1]
            rx = obj_x[oj] - x
            ry = obj_y[oj] - y
            fw = rx * hx + ry * hy
            # parked cars only block their own lane (lot paths are laid out around the spots)
            if fw > 0 and abs(ry * hx - rx * hy) < (1.0 if tr_mode[j - 1] == 2 and y > -1.2 else 1.9):
                # two cars waiting on each other: the lower id goes first
                jx = cosd(obj_yaw[oj])
                jy = sind(obj_yaw[oj])
                if c > j or tr_mode[j - 1] == 2 or tr_v[j - 1] > 0.5 or rx * jx + ry * jy > 0 or abs(rx * jy - ry * jx) > 1.9:
                    g = (fw - half - TR_HALF[tr_ty[j - 1]] - 1.2) * 1.3
                    if g < lim:
                        lim = g
    if y > -1.2:
        # the player and people on the lot
        rx = px - x
        ry = py - y
        fw = rx * hx + ry * hy
        if fw > 0 and fw < look + half and abs(ry * hx - rx * hy) < 1.3:
            g = (fw - half - 1.0) * 1.3
            if g < lim:
                lim = g
                tr_by_player = 1
        for n in range(len(npc_obj)):
            po = npc_obj[n]
            if po >= 0:
                rx = obj_x[po] - x
                ry = obj_y[po] - y
                fw = rx * hx + ry * hy
                if fw > 0 and fw < look + half and abs(ry * hx - rx * hy) < 1.2:
                    g = (fw - half - 0.9) * 1.3
                    if g < lim and obj_hide[po] == 0:
                        lim = g
    if lim < 0:
        return 0
    return lim


def tr_road_clear(c, x, y, road):
    """nobody else moving near (x, y) and (road = 1) no through traffic about to cross x."""
    hx = cosd(obj_yaw[tr_obj[c - 1]])
    hy = sind(obj_yaw[tr_obj[c - 1]])
    for j in range(1, TR_MAX + 1):
        if tr_mode[j - 1] == 1 and j != c:
            o = tr_obj[j - 1]
            d = obj_x[o] - x
            if cosd(obj_yaw[o]) < 0:
                d = -d
            if road == 1 and obj_y[o] < -1.5 and d < 5 and d > -55:
                return 0
            if abs(obj_x[o] - x) + abs(obj_y[o] - y) < 7 and (obj_x[o] - x) * hx + (obj_y[o] - y) * hy > 0:
                return 0
    return 1


def tr_drive(c):
    """follow the queued route: steer about the rear axle, keep distance, stop where told."""
    global tr_honked
    o = tr_obj[c - 1]
    seg = tr_sq[(c - 1) * TR_Q + tr_si[c - 1]]
    k = RT_START[seg] + tr_wi[c - 1]
    wx = RT_X[k]
    wy = RT_Y[k]
    fl = RT_F[k]
    x = obj_x[o]
    y = obj_y[o]
    dx = wx - x
    dy = wy - y
    dist = math.sqrt(dx * dx + dy * dy)
    rev = 1 if fl % 4 >= 2 else 0
    y0 = obj_yaw[o]
    want = atan2d(dy, dx) + 180 * rev
    # tight exits (F_PIVOT): turn about the rear axle so the tail doesn't swing into the island
    arm = TR_ARM[tr_ty[c - 1]] if fl >= F_PIVOT else 0

    err = (want - y0 + 540) % 360 - 180
    ae = abs(err)
    cur = tr_v[c - 1]
    turn = cur / TURN_R * 57.3 * dt
    if err > turn:
        err = turn
    if err < -turn:
        err = -turn
    y1 = (y0 + err) % 360
    hx = cosd(y1)
    hy = sind(y1)
    x += (hx - cosd(y0)) * arm
    y += (hy - sind(y0)) * arm
    obj_yaw[o] = y1
    # speed target: cruise on the road, crawl in the lot / alley, slow into turns and stops
    vt = tr_vmax[c - 1]
    if y > -1.2:
        vt = 4.5 if rev == 0 else 1.6
    a = 99 if ae < 8 else (8.4 - ae * 0.078 if ae < 90 else 1.4)
    if fl % 2 == 1 or fl % 16 > 3:
        a = math.sqrt(6 * dist)
    elif fl % 32 < 16:
        a = 4 + dist * 0.4                    # brake for the turn-in / the lot
    if a < vt:
        vt = a
    if rev == 1:
        hx = -hx
        hy = -hy
        tr_snd[c - 1] -= dt
        if tr_snd[c - 1] <= 0:
            tr_snd[c - 1] = 0.7
            sfx_at("truck_beep", x, y)
    lim = tr_block(c, x, y, hx, hy, cur)
    if lim < vt:
        vt = lim
    a = cur + 3.5 * dt
    if vt < a:
        a = vt
    if a < cur - 8 * dt:
        a = cur - 8 * dt
    cur = a
    tr_v[c - 1] = cur
    # stopped by the player: honk
    if cur < 0.4 and tr_by_player == 1:
        tr_snd[c - 1] -= dt
        if tr_snd[c - 1] <= 0:
            tr_snd[c - 1] = 3.5
            sfx_at("car_horn", x, y)
            if tr_honked == 0:
                tr_honked = 1
                play_line("car_honk_1")
    x += hx * cur * dt
    y += hy * cur * dt
    obj_x[o] = x
    obj_y[o] = y
    if tr_plan[c - 1] == P_PASS and tr_doff[c - 1] == 0 and abs(x - px) < cur + 3:
        tr_doff[c - 1] = 1
        sfx_at("truck_pass" if tr_ty[c - 1] == TY_SEMI else "car_pass", x, y)
    # next point?
    tr_t[c - 1] += dt
    acc = 1.5
    if y > -1.2:
        acc = 0.5 + cur * 0.2
    if fl % 8 >= 4:
        acc = 0.6
    if fl % 2 == 1 or fl % 16 >= 8:
        acc = 0.35
    if dist < acc or tr_t[c - 1] > 14 or abs(x) > 100:
        if fl % 8 >= 4 or fl % 64 >= 32:
            # yield to through traffic before pulling out / give way in the driveway
            if tr_road_clear(c, x, y, 1 if fl % 8 >= 4 else 0) == 0 and tr_t[c - 1] < 25:
                tr_v[c - 1] = 0
                return
        if fl % 32 >= 16 or abs(x) > 100:
            tr_free(c)
            return
        tr_t[c - 1] = 0
        if fl % 2 == 1:
            tr_v[c - 1] = 0
            obj_x[o] = wx
            obj_y[o] = wy
            obj_yaw[o] = 0
            if tr_pump[c - 1] == 0:
                obj_yaw[o] = 180
            tr_mode[c - 1] = 2
            tr_arrive(c)
            return
        if fl % 16 >= 8:
            tr_v[c - 1] = 0
        tr_wi[c - 1] += 1
        if tr_wi[c - 1] >= RT_LEN[seg]:
            tr_wi[c - 1] = 0
            tr_si[c - 1] += 1
            if tr_si[c - 1] >= tr_nq[c - 1]:
                tr_free(c)


# ------------------------------------------------------------------ stopped cars

def tr_arrive(c):
    """car c just stopped at its spot / the alley."""
    global tr_delivery_state, tr_truck_wait, tr_truck_clock
    o = tr_obj[c - 1]
    p = tr_pump[c - 1]
    plan = tr_plan[c - 1]
    tr_st[c - 1] = S_INSIDE
    sfx_at("car_door", obj_x[o], obj_y[o])
    if plan == P_TRUCK:
        tr_delivery_state = 2
        tr_truck_clock = clock
        tr_st[c - 1] = S_TRUCK
        job_delivery_arrived()
        tr_truck_wait = 2 if cust_delivery_driver(TRUCK_DOOR_X, TRUCK_DOOR_Y) >= 0 else 1
        play_line("car_truck_1")
        return
    if plan == P_BROKEN:
        tr_st[c - 1] = S_BROKEN
        pump_state[3] = PS_BLOCKED
        sfx_at("car_start", obj_x[o], obj_y[o])
        if cust_lost_driver(c, TR_DOOR_X[p], TR_DOOR_Y[p]) < 0:
            tr_done[c - 1] = 1
        return
    if plan != P_POSTPAY:
        if cust_arrive_from_car(c, TR_DOOR_X[p], TR_DOOR_Y[p]) >= 0:
            if p < 4:
                pump_state[p] = PS_WAIT
                if pump_pre[p] >= 0:
                    tr_start_pump(c, pump_pre[p])
            return
        if p == 4:                            # nobody to walk in: sit a while, then go
            tr_st[c - 1] = S_SOON
            tr_t[c - 1] = -random.uniform(15, 35)
            return
        tr_plan[c - 1] = P_POSTPAY
    # post-pay / self-serve: the driver stands at the pump and presses CALL
    d = spawn_obj(0, TR_DOOR_X[p], TR_DOOR_Y[p], TR_DOOR_YAW[p])
    obj_c1[d] = random.randint(0, 11)
    obj_c2[d] = random.randint(4, 7)
    obj_c3[d] = random.randint(12, 15)
    tr_drv[c - 1] = d
    tr_st[c - 1] = S_CALL
    pump_state[p] = PS_CALL
    tr_t[c - 1] = 0
    if pump_pre[p] >= 0:
        tr_start_pump(c, pump_pre[p])
    else:
        tr_call_notify(p)


def tr_call_notify(p):
    global tr_call_note
    ui_notify("PUMP " + str(p + 1) + " IS WAITING - [E] PUMP CONSOLE")
    sfx_at("pump_beep", PUMP_X[p], PUMP_Y[p])
    if tr_call_note == 0:
        tr_call_note = 1
        play_line("car_pump_call")


def tr_stopped(c):
    global tr_served, tr_delivery_state, tr_ghost_seen
    o = tr_obj[c - 1]
    p = tr_pump[c - 1]
    st = tr_st[c - 1]
    t = tr_t[c - 1] + dt
    tr_t[c - 1] = t
    if p >= 0 and p < 4:
        if pump_state[p] == PS_PUMPING:
            pump_cents[p] += PUMP_RATE * dt
            tr_snd[c - 1] -= dt
            if tr_snd[c - 1] <= 0:
                tr_snd[c - 1] = 2.2
                sfx_at("pump_run", PUMP_X[p], PUMP_Y[p])
            if pump_cents[p] > pump_target[p]:
                pump_cents[p] = pump_target[p]
                pump_state[p] = PS_DONE
                sfx_at("pump_handle", PUMP_X[p], PUMP_Y[p])
                if pump_auth[p] == 0:
                    tr_owed[c - 1] = round(pump_cents[p])
                if st == S_PUMP:
                    tr_pumped(c, p)
                    return
    if st == S_INSIDE:
        if tr_done[c - 1] == 1:
            if p == 4 or pump_state[p] != PS_PUMPING:
                tr_served += 1
                tr_leave(c)
        elif tr_done[c - 1] == 0 and t > 420:
            tr_leave(c)                       # safety: the hand-off never came back
    elif st == S_CALL:
        if t > 25 and t - dt <= 25:
            tr_call_notify(p)
        if t > 50 and t - dt <= 50:
            sfx_at("car_horn", obj_x[o], obj_y[o])
        if t > 70:
            # gives up on the pump: goes inside to prepay, or leaves
            tr_unpump(c)
            if cust_arrive_from_car(c, TR_DOOR_X[p], TR_DOOR_Y[p]) >= 0:
                tr_st[c - 1] = S_INSIDE
                tr_t[c - 1] = 0
                pump_state[p] = PS_WAIT
            else:
                tr_leave(c)
    elif st == S_SOON:
        if t > 0:
            tr_leave(c)
    elif st == S_BROKEN:
        if tr_plan[c - 1] == P_GHOST:
            tr_snd[c - 1] -= dt
            if tr_snd[c - 1] <= 0:
                tr_snd[c - 1] = 2.5
                sfx_at("car_idle", obj_x[o], obj_y[o])
            if tr_ghost_seen == 0 and tr_looking_at(o, 30) == 1:
                tr_ghost_seen = 1
                play_line("car_ghost_1")
        elif tr_done[c - 1] >= 1 and (act >= 2 or clock > tr_broken_clock + 90):
            if tr_looking_at(o, 60) == 0:     # towed while nobody watched
                tr_free(c)
    elif st == S_TRUCK:
        if tr_truck_wait == 0 or (tr_truck_wait == 1 and clock > tr_truck_clock + 15) or clock > tr_truck_clock + 45 or act >= 2:
            tr_delivery_state = 3
            sfx_at("car_start", obj_x[o], obj_y[o])
            tr_nq[c - 1] = 0
            tr_push(c, S_TRUCK_OUT)
            tr_route(c)
            tr_st[c - 1] = 0


def tr_pumped(c, p):
    """a self-serve driver finished pumping: leave (prepaid), drive off, or go in to pay."""
    global tr_driveoffs
    o = tr_obj[c - 1]
    if pump_auth[p] == 0 and tr_doff[c - 1] == 1:
        tr_driveoffs += 1
        story_event("drive_off", tr_owed[c - 1])
        ui_notify("PUMP " + str(p + 1) + " DROVE OFF WITHOUT PAYING " + money_fmt(tr_owed[c - 1]))
        play_line("car_driveoff_1" if tr_driveoffs == 1 else "car_driveoff_2")
        sfx_at("car_brake", obj_x[o], obj_y[o])
        tr_leave(c)
        tr_vmax[c - 1] = 22
        return
    if pump_auth[p] == 0:
        tr_unpump(c)
        if cust_arrive_from_car(c, TR_DOOR_X[p], TR_DOOR_Y[p]) >= 0:
            tr_st[c - 1] = S_INSIDE
            tr_t[c - 1] = 0
            tr_done[c - 1] = 0
            return
    tr_leave(c)                               # prepaid, or paid at the pump


def tr_looking_at(o, rng):
    """1 if the object is in front of the player within rng m."""
    rx = obj_x[o] - px
    ry = obj_y[o] - py
    d = math.sqrt(rx * rx + ry * ry) + 0.01
    if d < rng and rx * cosd(yaw) + ry * sind(yaw) > d * 0.5:
        return 1
    return 0


# ------------------------------------------------------------------ schedule

def tr_schedule():
    """what enters Route 9 this frame (on the story clock)."""
    global tr_next_road, tr_next_pull, tr_doff_clock, tr_delivery_state, tr_truck, tr_broken_done
    # through traffic: busy at 9 PM, thinner after midnight, almost nothing after hours
    tr_next_road -= dt
    if tr_next_road <= 0:
        tr_next_road = random.uniform(6, 13)
        if clock > 360:
            tr_next_road = random.uniform(9, 20)
        if act == 2:
            tr_next_road = random.uniform(14, 30)
        if act >= 3:
            tr_next_road = random.uniform(55, 120) if clock < 540 else random.uniform(90, 200)
        n = 0
        for c in range(1, TR_MAX + 1):
            if tr_mode[c - 1] == 1:
                n += 1
        if n < 4:
            ty = random.randint(0, 3)
            if random.random() < 0.16 and act < 3:
                ty = TY_SEMI
            eb = random.randint(0, 1)
            c = tr_spawn(ty, P_PASS, eb, -60 if eb == 1 else 90)
            if c > 0:
                tr_push(c, S_ROAD_E if eb == 1 else S_ROAD_W)
    if act == 1:
        # self-serve pull-ins (post-pay at the pump: the drive-off risk)
        if clock >= tr_next_pull and tr_auto_pullins == 1:
            tr_next_pull = clock + 3
            p = tr_pick(0)
            if p >= 0:
                c = tr_pull_in(P_POSTPAY, p, random.randint(0, 3))
                if c > 0:
                    tr_next_pull = clock + random.uniform(14, 26)
                    if clock >= tr_doff_clock and random.random() < 0.45:
                        tr_doff[c - 1] = 1
                        tr_doff_clock = clock + random.uniform(50, 80)
        # the broken-down car (stalls at pump 4)
        if tr_broken_done == 0 and clock >= tr_broken_clock:
            if pump_car[3] < 0 and pump_car[1] < 0 and npc_pump_used[3] == 0 and pump_state[3] == PS_IDLE:
                c = tr_pull_in(P_BROKEN, 3, tr_broken_ty)
                if c > 0:
                    tr_broken_done = 1
                    obj_c1[tr_obj[c - 1]] = TR_GHOST_PAINT
                    tr_vmax[c - 1] = 11
        # the delivery truck (10:15-10:30 PM)
        if tr_delivery_state == 0 and clock >= tr_delivery_clock:
            c = tr_spawn(TY_TRUCK, P_TRUCK, 1, -30)
            if c > 0:
                tr_delivery_state = 1
                tr_truck = c
                tr_push(c, S_TRUCK_IN)
                obj_c1[tr_obj[c - 1]] = 7
                tr_vmax[c - 1] = 13
    if act >= 3:
        if tr_slow_done == 0 and clock >= tr_slow_clock:
            traffic_slow_car()
        if tr_ghost_auto == 1 and tr_ghost == 0 and clock >= TR_C_POWER:
            traffic_ghost_car(1)


def traffic_update():
    global tr_calls, tr_slow_said, tr_delivery_state, tr_truck, tr_clock
    # self-start, and catch a new game / retry even if core doesn't call us (clock jumped back)
    if tr_ready != 1 or clock < tr_clock - 30:
        if act >= 3 and tr_ready == 1:
            traffic_retry()
        else:
            traffic_init()
    tr_clock = clock
    tr_schedule()
    for c in range(1, TR_MAX + 1):
        m = tr_mode[c - 1]
        if m == 1:
            tr_drive(c)
        elif m == 2:
            tr_stopped(c)
    if tr_truck > 0 and tr_mode[tr_truck - 1] == 0:
        tr_truck = 0
        tr_delivery_state = 4
    n = 0
    for p in range(4):
        if pump_state[p] == PS_CALL:
            n += 1
    tr_calls = n
    if tr_slow_car > 0 and tr_slow_said == 0:
        if tr_mode[tr_slow_car - 1] == 0:
            tr_slow_said = 1
        elif abs(obj_x[tr_obj[tr_slow_car - 1]] - px) < 12:
            tr_slow_said = 1
            play_line("car_slow_1")
