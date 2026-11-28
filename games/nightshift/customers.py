"""Customers (round 3, CUSTOMERS agent): personalities, the checkout POV, dialogue choices,
shoplifters, the drunk, regulars, scams, ID checks, TRAFFIC hand-offs, wrong faces.

npc.py runs the bodies (paths, queue, violence); this module decides who they are and what
happens at the counter. External ids are OBJECT ids unless a name says slot ("n").

Frame hooks (all called by npc.py / game.py):
  cust_input()    start of npc_update (before tasks): keys; swallows tasks' E/Q/R while busy
  cust_tick()     end of npc_update: director, thieves, timers
  cust_update()   game.py, right after tasks_update: prompts ("[E] Ring up customer")
  cust_draw_pov() ui_draw_hud: the full-screen checkout view

Public API
  cust_arrive_from_car(car_id, x, y) -> obj | -1     TRAFFIC: driver walks in from the pump
  cust_lost_driver(car_id, x, y) -> obj | -1         TRAFFIC: broken-down car, asks for a tow
  cust_delivery_driver(x, y) -> obj | -1             TRAFFIC: "left it out back", walks back
  npc_set_face(obj, f) / cust_wrong_faces(f)         ANOMALY: 0 normal 1 stretched 2 blank 3 Ray 4 grin
  npc_spawn_double(obj) -> obj                        ANOMALY: same customer, in line twice
  cust_lotto_result(obj, ok)                         JOBS (optional)
  cust_stats_line() -> str                           STORY: ending screen
Globals: cust_pov_on, cust_busy, cust_bot (bot: E always progresses), cust_auto, cust_gap_min/max,
  cust_stat_* (served, tips, complaints, refused, caught, stolen, minor, scam_lost, scam_caught),
  cust_complaints, cust_karen_angry, cust_thief_obj, cust_wrong_served, cust_double_served,
  cust_drawer_cash (cents of cash taken tonight, for the drawer count)
"""

from world import *
from models import MPAL_INT, VARIANT_SKIN, MODEL_COUNT, N_KINDS

CUST_FACE_POSE = [0, 3, 2, 4, 5]    # npc_facev -> obj_pose (MODELS: 2 blank, 3 stretched, 4 Ray, 5 grin)
CUST_POV = 1                        # 1: checkout is the scanning POV (tasks' old checkout disabled)

# ---- personalities ---------------------------------------------------------------------
P_NORMAL = 0
P_KAREN = 1
P_IDIOT = 2
P_ID = 3
P_TRUCKER = 4
P_NURSE = 5
P_DRUNK = 6
P_THIEF = 7
P_SCAM = 8
P_KID = 9
P_RUDE = 10
P_OLD = 11
P_COP = 12
P_LOST = 13
P_FIRST_TALKER = 14                 # these never use the register
P_TROOPER = 14
P_DELIVERY = 15
P_DOORIDIOT = 16
N_PERS = 17
#                  nor kar idi id  tru nur dru thi sca kid rud old cop los tro del door
CUST_WANT_KIND = [0, 140, 0, 142, 141, 144, 143, 142, 0, 146, 0, 145, 3, 0, 3, 0, 0]
CUST_FALLBACK = [0, 0, 0, 22, 23, 0, 24, 22, 0, 0, 0, 21, 3, 0, 3, 23, 0]
CUST_KIND_TBL = [CUST_WANT_KIND[p] if CUST_WANT_KIND[p] > 0 and CUST_WANT_KIND[p] < N_KINDS and
                 MODEL_COUNT[CUST_WANT_KIND[p]] > 0 else CUST_FALLBACK[p] for p in range(N_PERS)]
CUST_WALK_ONLY = [0, 0, 0, 0, 0, 0, 1, 1, 0, 1, 0, 0, 0, 0, 0, 1, 1]
CUST_PATIENCE = [1, 1.6, 1.2, 1, 1.3, 1, 2, 1, 1, 1.5, 0.6, 2, 1, 2, 1, 1, 1]
CUST_WEIGHT = [40, 5, 8, 8, 4, 4, 3, 5, 9, 3, 5, 4, 0, 0, 0, 0, 0]
CUST_CAP = [999, 2, 4, 4, 2, 1, 1, 2, 5, 1, 3, 2, 0, 0, 0, 0, 0]
CUST_AFTER = [0, 200, 0, 0, 0, 270, 300, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]   # clock (min after 6 PM)

# ---- catalogue (counter items) ---------------------------------------------------------
CO_NAME = ["COFFEE", "CHIPS", "SODA 20OZ", "GUM", "JERKY", "CANDY BAR", "ENERGY DRINK", "MOTOR OIL",
           "WATER", "HOT DOG", "LIGHTER", "ASPIRIN", "BEER 12PK", "WINE", "DONUT", "CHARGER", "ICE",
           "MILK", "BREAD", "WASHER FLUID"]
CO_CENTS = [189, 249, 229, 129, 699, 159, 349, 899, 179, 199, 249, 599, 1699, 1199, 129, 1499, 299,
            389, 329, 499]
CO_BAR = [0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1]       # 0 = type the price
CO_AGE = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0]
CO_COL = [0xE8E0D0, 0xE0A020, 0xC02828, 0x40B0E0, 0x8A4A28, 0x6A3A1A, 0x30D060, 0x202020, 0x9AD0F0,
          0xD08040, 0xE04080, 0xF0F0F0, 0xD8B040, 0x702040, 0xE0B080, 0x303038, 0xC8E8F8, 0xF8F8F8,
          0xC89858, 0x3070E0]
CO_W = [26, 46, 22, 24, 40, 40, 22, 30, 22, 50, 14, 26, 64, 18, 34, 34, 50, 30, 56, 30]
CO_H = [34, 52, 50, 16, 52, 16, 46, 54, 52, 18, 24, 34, 40, 66, 18, 42, 48, 50, 30, 60]
CO_POOL = [1, 2, 3, 5, 6, 8, 1, 2, 5, 10, 11, 16, 7, 19, 0, 9, 14, 17, 18, 15, 4]
N_CO_POOL = 21

# ---- behind the counter (the wall you turn around to) ----------------------------------
W_NAME = ["REDS", "GOLDS", "MENTHOL GREEN", "PINE VALUE", "LUCKY 7s", "CASH BLAST", "WILD CHERRY", "PROPANE"]
W_CENTS = [1049, 1049, 1099, 749, 200, 500, 100, 2499]
W_COL = [0xC81E1E, 0xD8A830, 0x1E9A4A, 0x6A5030, 0xE83A8A, 0x2A8AE8, 0xE8C020, 0x8A9AA8]
W_AGE = [1, 1, 1, 1, 1, 1, 1, 0]
W_LINE = ["cust3_req_1", "cust3_req_2", "cust3_req_3", "cust3_req_4", "cust3_req_5", "cust3_req_6",
          "cust3_req_7", "cust3_req_8"]
N_WALL = 8

# change drawer denominations (cents)
D_CENTS = [2000, 1000, 500, 100, 25, 10, 5, 1]
D_NAME = ["$20", "$10", "$5", "$1", "25c", "10c", "5c", "1c"]

# checkout phases
CO_SCAN = 1
CO_PRICE = 2
CO_ID = 3
CO_DLG = 4
CO_PAY = 5
CO_CHANGE = 6
CO_DONE = 7
CO_LEAVE = 8

# dialogues
DLG_KAREN = 1
DLG_QC = 2
DLG_FAKE = 3
DLG_PAID = 4
DLG_RETURN = 5
DLG_COUPON = 6
DLG_TAG = 7
DLG_KID = 8
DLG_RUDE = 9
DLG_LOST = 10
DLG_NOID = 11
DLG_DRUNK = 12
DLG_IDCARD = 13

# custom NPC states (npc.py ST_C_FIRST = 40)
ST_C_GO = 40
ST_C_WAIT = 41
ST_C_TALK = 42
ST_C_RATTLE = 43
ST_C_THROW = 44
ST_C_HOME = 45
A_NONE = 0
A_SICK = 1
A_KEY = 2
A_TALK = 3
A_THROW = 4

CUST_KEYS = ["e", "q", "r", "x", "space", "1", "2", "3", "left arrow", "right arrow", "up arrow",
             "down arrow", "a", "d", "w", "s", "enter"]
CK_E = 0
CK_Q = 1
CK_R = 2
CK_X = 3
CK_SP = 4
CK_1 = 5
CK_2 = 6
CK_3 = 7
CK_L = 8
CK_RT = 9
CK_U = 10
CK_D = 11
CK_A = 12
CK_DD = 13
CK_W = 14
CK_S = 15
CK_EN = 16
CUST_DIGITS = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]
CUST_TODAY = "10/17/2026"   # the anniversary night (Danny died Oct 17, 1998)
CUST_TODAY_Y = 2026
CUST_TODAY_M = 10
CUST_TODAY_D = 14
CUST_MIN_DOB = "10/14/2005"          # 21 years before CUST_TODAY
CUST_NAMES = ["J. MILLER", "K. NGUYEN", "T. BAKER", "D. ORTIZ", "S. PRICE", "A. KOWALSKI", "B. HALE", "R. DIAZ"]
CUST_RESTROOM_X = 25.5 * CELL
CUST_RESTROOM_Y = 40.5 * CELL
CUST_RR_DOOR_X = SPOT_RESTROOM_DOOR_X
CUST_RR_DOOR_Y = SPOT_RESTROOM_DOOR_Y - 1.0
CUST_TALK_X = SPOT_QUEUE_X - 1.4
CUST_TALK_Y = SPOT_QUEUE_Y + 0.6
CUST_WIN_X = 8.6 * CELL             # JOBS' broken pane (cell 8, row 13): the drunk throws from the sidewalk


def cust_init():
    global cust_pov_on, cust_busy, cust_bot, cust_auto, cust_gap_min, cust_gap_max, cust_next_t
    global cust_co_n, cust_co_obj, cust_res_obj, cust_armed, cust_confront_n, cust_faces_all
    global cust_stat_served, cust_stat_tips, cust_stat_complaints, cust_stat_refused, cust_stat_caught
    global cust_stat_stolen, cust_stat_minor, cust_stat_scam_lost, cust_stat_scam_caught
    global cust_complaints, cust_karen_angry, cust_thief_obj, cust_wrong_served, cust_double_served
    global cust_drawer_cash, cust_stolen_cents, cust_trooper_at, cust_closed, cust_marla_calls
    global cust_trucker_visits, cust_door_idiot, cust_px, cust_py, cust_yaw, cust_pitch
    global cust_pend, cust_count, cust_next, cust_kprev, cust_kedge, cust_dprev, cust_lotto_wait
    global cust_prepay_pump
    cust_prepay_pump = []
    cust_pov_on = 0
    cust_busy = 0
    cust_bot = 0
    cust_auto = 1
    cust_gap_min = 40
    cust_gap_max = 70
    cust_next_t = 45
    cust_co_n = -1
    cust_co_obj = -1
    cust_res_obj = -1
    cust_armed = 0
    cust_confront_n = -1
    cust_faces_all = 0
    cust_stat_served = 0
    cust_stat_tips = 0
    cust_stat_complaints = 0
    cust_stat_refused = 0
    cust_stat_caught = 0
    cust_stat_stolen = 0
    cust_stat_minor = 0
    cust_stat_scam_lost = 0
    cust_stat_scam_caught = 0
    cust_complaints = 0
    cust_karen_angry = 0
    cust_thief_obj = -1
    cust_wrong_served = 0
    cust_double_served = 0
    cust_drawer_cash = 0
    cust_stolen_cents = 0
    cust_trooper_at = -1
    cust_closed = 0
    cust_marla_calls = 0
    cust_trucker_visits = 0
    cust_door_idiot = 0
    cust_px = 0
    cust_py = 0
    cust_yaw = 0
    cust_pitch = 0
    cust_lotto_wait = 0
    cust_pend = []
    cust_count = [0] * N_PERS
    cust_next = [0] * NPC_MAX
    cust_kprev = [0] * 17
    cust_kedge = [0] * 17
    cust_dprev = [0] * 10
    cust_co_reset()
    ui_hide_choice()


def cust_co_reset():
    global cust_co_ph, cust_co_view, cust_co_sel, cust_co_lx, cust_co_latch, cust_co_auto, cust_co_total
    global cust_co_msg, cust_co_msg_t, cust_co_req, cust_co_req_ok, cust_co_wsel, cust_co_card, cust_co_paid
    global cust_co_due, cust_co_give, cust_co_gsel, cust_co_dlg, cust_co_ret, cust_co_t, cust_co_pstr
    global cust_co_loss, cust_co_tip, cust_co_trig_scan, cust_co_trig_pay, cust_co_id_ok, cust_co_id_dob
    global cust_co_id_exp, cust_co_id_name, cust_co_id_card, cust_co_id_done, cust_co_drag, cust_co_mx
    global cust_co_nosale, cust_co_wrong, cust_co_reminded, cust_co_qc_done, cust_co_t0, cust_co_latch
    global co_it, co_st, co_reg, co_give
    cust_co_ph = CO_SCAN
    cust_co_view = 0
    cust_co_sel = 0
    cust_co_lx = -130
    cust_co_latch = 0
    cust_co_auto = 0
    cust_co_total = 0
    cust_co_msg = ""
    cust_co_msg_t = 0
    cust_co_req = -1
    cust_co_req_ok = 0
    cust_co_wsel = 0
    cust_co_card = 0
    cust_co_paid = 0
    cust_co_due = 0
    cust_co_give = 0
    cust_co_gsel = 3
    cust_co_dlg = 0
    cust_co_ret = CO_SCAN
    cust_co_t = 0
    cust_co_t0 = 0
    cust_co_pstr = ""
    cust_co_loss = 0
    cust_co_tip = 0
    cust_co_trig_scan = -1
    cust_co_trig_pay = 0
    cust_co_id_ok = 1
    cust_co_id_dob = ""
    cust_co_id_exp = ""
    cust_co_id_name = ""
    cust_co_id_card = 1
    cust_co_id_done = 0
    cust_co_drag = 0
    cust_co_mx = 0
    cust_co_nosale = 0
    cust_co_wrong = 0
    cust_co_reminded = 0
    cust_co_qc_done = 0
    co_it = []
    co_st = []
    co_reg = []
    co_give = []


# ------------------------------------------------------------------ small helpers

def cust_kind_for(pers):
    return CUST_KIND_TBL[pers]


def cust_say(n, line_id):
    """a customer line, always heard (queued if someone is talking)."""
    if n >= 0:
        npc_say_n(n, line_id, 1)
    else:
        npc_say(line_id, 1)


def cust_msg(text):
    global cust_co_msg, cust_co_msg_t
    cust_co_msg = text
    cust_co_msg_t = 2.5


def cust_complain(n):
    global cust_complaints, cust_stat_complaints
    cust_complaints += 1
    cust_stat_complaints += 1
    story_event("complaint", 0)


def cust_lose(cents, reason):
    """the store lost money through Sam: Marla docks it."""
    global cust_co_loss
    if cents > 0:
        cust_co_loss += cents
        money_add(-cents, reason)


def cust_tip(cents):
    global cust_co_tip, cust_stat_tips
    if cents > 0:
        cust_co_tip += cents
        cust_stat_tips += cents
        money_add(cents, "tip")


def cust_pick_pers():
    """weighted personality for the next customer (caps per night, some only later)."""
    pick_tot = 0
    for p in range(N_PERS):
        if cust_count[p] < CUST_CAP[p] and clock >= CUST_AFTER[p]:
            pick_tot += CUST_WEIGHT[p]
    pick_r = random.uniform(0, pick_tot)
    for p in range(N_PERS):
        if cust_count[p] < CUST_CAP[p] and clock >= CUST_AFTER[p]:
            pick_r -= CUST_WEIGHT[p]
            if pick_r <= 0:
                return p
    return P_NORMAL


def cust_setup(n, pers):
    """give a freshly spawned NPC (slot n) its personality."""
    global cust_trucker_visits
    cust_count[pers] = cust_count[pers] + 1
    cust_prepay_clear(n)
    npc_pers[n] = pers
    cust_next[n] = A_NONE
    o = npc_obj[n]
    npc_req[n] = -1
    if pers == P_NORMAL or pers == P_TRUCKER or pers == P_RUDE:
        if random.random() < 0.4:
            npc_req[n] = random.randint(0, N_WALL - 1)
    if pers == P_KAREN:
        npc_var[n] = random.randint(0, 2)
        obj_c1[o] = 10
    elif pers == P_IDIOT:
        npc_var[n] = (cust_count[pers] - 1) % 5
    elif pers == P_ID:
        npc_var[n] = random.randint(0, 3)
        if random.random() < 0.4:
            npc_req[n] = random.randint(0, 3)
    elif pers == P_SCAM:
        npc_var[n] = random.randint(0, 5)
        if npc_var[n] == 1:
            npc_req[n] = random.randint(0, 3)
    elif pers == P_TRUCKER:
        cust_trucker_visits += 1
        npc_n[n] = 2
    elif pers == P_NURSE:
        obj_c1[o] = 2
        obj_c2[o] = 2
        npc_n[n] = 1
    elif pers == P_THIEF:
        npc_n[n] = 2
    elif pers == P_DRUNK:
        npc_n[n] = 2
    elif pers == P_OLD or pers == P_KID:
        npc_n[n] = 1
    elif pers == P_DELIVERY:
        obj_c1[o] = 8
        cust_go(n, NPC_DOOR_OUT_X - 0.8, NPC_DOOR_OUT_Y - 0.4, A_TALK)
    elif pers == P_TROOPER:
        npc_n[n] = 0
    elif pers == P_DOORIDIOT:
        npc_st[n] = ST_C_RATTLE
        npc_t[n] = 0
        npc_t2[n] = 0
        npc_goto(n, NPC_DOOR_OUT_X + 0.4, NPC_DOOR_OUT_Y - 0.3)
    if cust_faces_all > 0 and npc_role[n] == R_CUST:
        npc_set_face(o, cust_faces_all)


def cust_go(n, x, y, action):
    npc_st[n] = ST_C_GO
    npc_t2[n] = 0
    cust_next[n] = action
    npc_goto(n, x, y)


# ------------------------------------------------------------------ TRAFFIC hand-offs

def cust_driver_spawn(pers, car_id, x, y):
    global npc_spawned
    dr_kind = cust_kind_for(pers)
    dr_n = npc_new(R_CUST, dr_kind, x, y, 90)
    if dr_n < 0:
        return -1
    npc_carid[dr_n] = car_id
    npc_hx[dr_n] = x
    npc_hy[dr_n] = y
    dr_best = traffic_car_pump(car_id)
    npc_pump[dr_n] = -1
    npc_n[dr_n] = random.randint(0, 2)
    npc_st[dr_n] = ST_TO_DOOR
    npc_goto(dr_n, NPC_DOOR_OUT_X, NPC_DOOR_OUT_Y)
    npc_spawned += 1
    cust_setup(dr_n, pers)
    if pers != P_LOST and pers != P_IDIOT and dr_best >= 0:
        npc_prepay[dr_n] = random.randint(2, 4) * 1000      # unless they pumped first (traffic_owed at the till)
        cust_prepay_pump.append(dr_n)
        cust_prepay_pump.append(dr_best)
    return npc_obj[dr_n]


def cust_arrive_from_car(car_id, x, y):
    arr_pers = cust_pick_pers()
    if len(cust_pend) > 0:
        arr_pers = cust_pend[0]
        cust_pend.pop(0)
    if CUST_WALK_ONLY[arr_pers] == 1 or arr_pers >= P_FIRST_TALKER or arr_pers == P_COP:
        arr_pers = P_NORMAL
    return cust_driver_spawn(arr_pers, car_id, x, y)


def cust_lost_driver(car_id, x, y):
    lost_o = cust_driver_spawn(P_LOST, car_id, x, y)
    if lost_o >= 0:
        npc_n[npc_find(lost_o)] = 0
    return lost_o


def cust_delivery_driver(x, y):
    dl_n = npc_new(R_CUST, cust_kind_for(P_DELIVERY), x, y, 0)
    if dl_n < 0:
        return -1
    npc_hx[dl_n] = x
    npc_hy[dl_n] = y
    cust_setup(dl_n, P_DELIVERY)
    return npc_obj[dl_n]


def cust_prepay_clear(n):
    pc_i = 0
    while pc_i < len(cust_prepay_pump):
        if cust_prepay_pump[pc_i] == n:
            del cust_prepay_pump[pc_i]
            del cust_prepay_pump[pc_i]
        else:
            pc_i += 2


def cust_prepay_of(n):
    """pump index (0..3) this driver prepays for, or -1."""
    for i in range(0, len(cust_prepay_pump), 2):
        if cust_prepay_pump[i] == n:
            return cust_prepay_pump[i + 1]
    return -1


# ------------------------------------------------------------------ ANOMALY hooks

def npc_set_face(obj, f):
    """f: 0 normal, 1 stretched, 2 blank, 3 Ray, 4 grin (obj_pose 3/2/4/5 = MODELS' face textures)."""
    sf_n = npc_find(obj)
    if sf_n >= 0:
        npc_facev[sf_n] = f
        if obj_k[obj] != NPC_K_BODY:
            obj_pose[obj] = CUST_FACE_POSE[f]


def cust_wrong_faces(f):
    global cust_faces_all
    cust_faces_all = f
    for n in range(NPC_MAX):
        if npc_obj[n] >= 0 and npc_role[n] == R_CUST:
            npc_set_face(npc_obj[n], f)


def npc_spawn_double(obj):
    db_src = npc_find(obj)
    if db_src < 0:
        return -1
    db_o = npc_obj[db_src]
    db_n = npc_new(R_CUST, obj_k[db_o], NPC_DOOR_IN_X, NPC_DOOR_IN_Y, 270)
    if db_n < 0:
        return -1
    db_o2 = npc_obj[db_n]
    obj_c1[db_o2] = obj_c1[db_o]
    obj_c2[db_o2] = obj_c2[db_o]
    obj_c3[db_o2] = obj_c3[db_o]
    npc_pers[db_n] = P_NORMAL
    npc_dbl[db_n] = 1
    npc_set_face(db_o2, npc_facev[db_src])
    npc_join_queue(db_n)
    return db_o2


def cust_lotto_result(obj, ok):
    global cust_lotto_wait
    cust_lotto_wait = 0


# ------------------------------------------------------------------ npc.py hooks

def cust_on_browse(n):
    """arrived at a browse spot."""
    ob_o = npc_obj[n]
    ob_p = npc_pers[n]
    if ob_p == P_THIEF and npc_n[n] == 0 and npc_stealing[n] == 0:
        npc_stealing[n] = 1          # pockets a candy bar (CCTV / the player can see it)
    elif ob_p == P_DRUNK and random.random() < 0.6:
        # REALISM: he bumps the shelf; something tumbles off it (a box-sized item) or a bottle
        # falls and smashes, and the spill spreads where it broke
        ob_x = obj_x[ob_o] + cosd(npc_face[n]) * 0.45
        ob_y = obj_y[ob_o] + sind(npc_face[n]) * 0.45
        if random.random() < 0.45:
            ob_j = jobs_misplaced_item(ob_x, ob_y)
            if ob_j >= 0:
                phys_knock(job_eo[ob_j], 0.2, -1.0, -cosd(npc_face[n]) * 0.9, -sind(npc_face[n]) * 0.9, 0)
        else:
            ob_j = jobs_spawn_mess(4 if random.random() < 0.5 else 0, ob_x, ob_y)
            if ob_j >= 0:
                phys_spread(job_ed[ob_j], dec_r[job_ed[ob_j]], 1.0, 0.5)
            ob_b = spawn_obj(147, ob_x + cosd(npc_face[n]) * 0.25, ob_y + sind(npc_face[n]) * 0.25, npc_face[n])
            obj_pose[ob_b] = 2
            phys_knock(ob_b, 0.25, -1.0, -cosd(npc_face[n]) * 0.6, -sind(npc_face[n]) * 0.6, 1)
        cust_say(n, "cust3_drunk_knock")
    elif ob_p == P_IDIOT and npc_var[n] % 100 == 4 and npc_ev[n] == 0:
        npc_ev[n] = 1
        jobs_misplaced_item(obj_x[ob_o] + cosd(npc_face[n]) * 0.5, obj_y[ob_o] + sind(npc_face[n]) * 0.5)


def cust_before_queue(n):
    """done browsing: 1 if customers.py sends them somewhere else instead of the line."""
    bq_p = npc_pers[n]
    if bq_p == P_THIEF:
        npc_leave(n)                 # walks out with it (or without, if you caught them)
        return 1
    if bq_p == P_DRUNK and npc_ev[n] == 0:
        npc_ev[n] = 1
        cust_say(n, "cust3_drunk_sick")
        cust_go(n, CUST_RESTROOM_X, CUST_RESTROOM_Y, A_SICK)
        return 1
    if bq_p == P_TROOPER:
        cust_go(n, CUST_TALK_X, CUST_TALK_Y, A_TALK)
        return 1
    return 0


def cust_front_greet(n):
    """first in line: the opening line."""
    fg_p = npc_pers[n]
    fg_v = npc_var[n] % 100
    if fg_p == P_IDIOT and fg_v == 3 and npc_ev[n] < 3:
        npc_ev[n] = npc_ev[n] + 1
        cust_say(n, f"cust3_idiot_key_{npc_ev[n]}")
        if npc_ev[n] < 3:
            npc_dequeue(n)
            npc_said[n] = 0
            cust_go(n, CUST_RR_DOOR_X, CUST_RR_DOOR_Y, A_KEY)
        else:
            npc_say("cust3_sam_key", 1)
        return
    if fg_p == P_KAREN:
        cust_say(n, "cust3_karen_hi")
        story_event("karen", 0)
    elif fg_p == P_RUDE:
        cust_say(n, "cust3_rude_1")
    elif fg_p == P_DRUNK:
        cust_say(n, "cust3_drunk_1")
    elif fg_p == P_TRUCKER:
        cust_say(n, "cust3_trucker_2" if cust_trucker_visits > 1 else "cust3_trucker_1")
    elif fg_p == P_NURSE:
        cust_say(n, "cust3_nurse_1")
    elif fg_p == P_OLD:
        cust_say(n, "cust3_old_1")
    elif fg_p == P_KID:
        cust_say(n, "cust3_kid_hi")
    elif fg_p == P_LOST:
        cust_say(n, "cust3_lost_1")
    elif fg_p == P_NORMAL and npc_mood[n] == 2:
        cust_say(n, "cust3_hurry_1")
    elif fg_p == P_NORMAL and npc_mood[n] == 1:
        cust_say(n, "cust3_tired_1")
    else:
        npc_say_n(n, f"cust_greet_{random.randint(1, CUST_GREET_COUNT)}", 0)


def cust_front_talk(n):
    pass


def cust_walked_out(n):
    if npc_pers[n] == P_KAREN:
        cust_complain(n)


def cust_on_outside(n):
    """walked out the front door (no car): 1 if customers.py took over."""
    global cust_stat_stolen, cust_stolen_cents, cust_thief_obj
    if npc_stealing[n] == 1:
        npc_stealing[n] = 0
        cust_stat_stolen += 1
        cust_stolen_cents += 318
        cust_thief_obj = -1
        story_event("shoplift", 0)
    if npc_pers[n] == P_DRUNK and npc_ev[n] >= 2:
        npc_ev[n] = 1
        npc_st[n] = ST_C_THROW
        npc_t[n] = 0
        npc_goto(n, CUST_WIN_X, 11.4 * CELL)
        return 1
    if npc_pers[n] == P_DELIVERY:
        npc_st[n] = ST_C_HOME
        npc_goto(n, npc_hx[n], npc_hy[n])
        return 1
    return 0


def cust_on_closing():
    global cust_closed, cust_stolen_cents
    cust_closed = 1
    if cust_stolen_cents > 0:
        money_add(-cust_stolen_cents, "shoplifted")
        ui_notify("Marla: shoplifting comes out of your pay. " + money_fmt(cust_stolen_cents))
        cust_stolen_cents = 0


def cust_checkout_bye(n):
    """checkout finished (npc_checkout_done): goodbye line; returns how long they linger."""
    by_p = npc_pers[n]
    if by_p == P_NURSE:
        cust_say(n, "cust3_nurse_2")
        cust_say(n, "cust3_nurse_3")
        cust_say(n, "cust3_nurse_4")
        cust_say(n, "cust3_nurse_5")
        story_event("nurse_hint", 0)
        return 11
    if by_p == P_TRUCKER:
        cust_say(n, "cust3_trucker_tip")
        return 1.5
    if by_p == P_OLD:
        cust_say(n, "cust3_old_2")
        return 3
    if by_p == P_KAREN or by_p == P_RUDE or by_p == P_SCAM:
        return 0.6
    npc_say_n(n, f"cust_bye_{random.randint(1, CUST_BYE_COUNT)}", 0)
    return 1.0


def cust_update_state(n):
    """customers.py's own NPC states (npc.py ST_C_FIRST and up)."""
    global cust_trooper_at
    us_o = npc_obj[n]
    us_st = npc_st[n]
    npc_t2[n] = npc_t2[n] + dt
    if us_st == ST_C_GO or us_st == ST_C_HOME:
        us_r = npc_walk(n, NPC_WALK_SPEED * (0.8 if npc_pers[n] == P_DRUNK else 1))
        if us_r == 2:
            set_door(npc_door[n], 1)
        if us_r == 1 or npc_t2[n] > 40:
            if us_st == ST_C_HOME:
                if npc_pers[n] == P_DELIVERY:
                    traffic_delivery_done()
                npc_remove(n)
                return
            npc_st[n] = ST_C_WAIT
            npc_t[n] = 3
            if cust_next[n] == A_SICK:
                npc_t[n] = 6
            if cust_next[n] == A_TALK:
                npc_st[n] = ST_C_TALK
                npc_t[n] = 0
                npc_t2[n] = 0
                npc_said[n] = 0
    elif us_st == ST_C_WAIT:
        npc_t[n] = npc_t[n] - dt
        obj_anim[us_o] = obj_anim[us_o] * 0.85
        if npc_t[n] <= 0:
            if cust_next[n] == A_SICK:
                jobs_spawn_mess(3, obj_x[us_o] + 0.4, obj_y[us_o] + 0.3)
                npc_sfx(n, "splat")
                story_event("drunk", 0)
            cust_next[n] = A_NONE
            npc_join_queue(n)
    elif us_st == ST_C_TALK:
        npc_face_player(n, 200)
        obj_anim[us_o] = obj_anim[us_o] * 0.85
        us_d = math.sqrt((px - obj_x[us_o]) ** 2 + (py - obj_y[us_o]) ** 2)
        if npc_said[n] == 0 and (us_d < 7 or npc_t2[n] > 14):
            npc_said[n] = 1
            npc_t[n] = 0
            if npc_pers[n] == P_DELIVERY:
                cust_say(n, "cust3_delivery_1")
                cust_say(n, "cust3_delivery_2")
            else:
                cust_say(n, "cust3_trooper_1")
                cust_say(n, "cust3_trooper_2")
                money_add(-5000, "fine")
                story_event("trooper_fine", 5000)
                if us_d >= 7:
                    ui_notify("A state trooper left a $50 citation on the counter.")
        if npc_said[n] == 1:
            npc_t[n] = npc_t[n] + dt
            if npc_t[n] > 6:
                if npc_pers[n] == P_DELIVERY:
                    npc_st[n] = ST_C_HOME
                    npc_t2[n] = 0
                    npc_goto(n, npc_hx[n], npc_hy[n])
                else:
                    npc_leave(n)
    elif us_st == ST_C_RATTLE:
        # locked out after closing: rattles the door, knocks, gives up
        if npc_walk(n, NPC_WALK_SPEED) == 1 or npc_t[n] > 0:
            npc_t[n] = npc_t[n] + dt
            npc_turn(us_o, 90, 300)
            obj_anim[us_o] = obj_anim[us_o] * 0.85
            if npc_t[n] > npc_said[n] * 4 and npc_said[n] < 4:
                npc_said[n] = npc_said[n] + 1
                npc_sfx(n, "door_rattle")
                if npc_said[n] == 1:
                    cust_say(n, "cust3_idiot_door_1")
                elif npc_said[n] == 2:
                    cust_say(n, "cust3_idiot_door_2")
                elif npc_said[n] == 3:
                    npc_say("cust3_sam_door", 1)
            if npc_t[n] > 18:
                npc_st[n] = ST_WALK_OFF
                npc_goto(n, NPC_WEST_X, NPC_SIDEWALK_Y)
    elif us_st == ST_C_THROW:
        if npc_walk(n, NPC_WALK_SPEED) == 1 or npc_t2[n] > 20:
            npc_t[n] = npc_t[n] + dt
            npc_turn(us_o, 90, 300)
            if npc_t[n] > 0.9 and npc_said[n] < 9:
                npc_said[n] = 9
                cust_say(n, "cust3_drunk_throw")
            if npc_t[n] > 2.2:
                obj_anim[us_o] = -1
                sfx_at("glass_break", obj_x[us_o], obj_y[us_o] + 1)
                jobs_window_break()
                story_event("window_broken", 0)
                npc_aggr[n] = 2
                npc_st[n] = ST_WALK_OFF
                npc_goto(n, NPC_EAST_X, NPC_SIDEWALK_Y)


# ------------------------------------------------------------------ input (before tasks)

def cust_read_keys(all_keys):
    for i in range(17):
        if all_keys == 1 or i == CK_E:
            rk_k = 1 if key_pressed(CUST_KEYS[i]) or task_sim == CUST_KEYS[i] else 0
            cust_kedge[i] = 1 if rk_k == 1 and cust_kprev[i] == 0 else 0
            cust_kprev[i] = rk_k
        else:
            cust_kedge[i] = 0


def cust_input():
    global cust_armed, cust_busy, task_ke, task_kq, task_kr, px, py, yaw, pitch, noise
    cust_busy = 0
    if game_state != "playing":
        return
    if cust_pov_on == 1:
        cust_read_keys(1)
        cust_busy = 1
        px = cust_px
        py = cust_py
        yaw = cust_yaw
        pitch = cust_pitch
        noise = 0
        cust_pov_input()
    else:
        cust_armed = 0
        if act < 3 and task_cctv_on == 0 and npc_front() >= 0 and task_near_clerk() == 1:
            if abs(npc_adiff(yaw, 90)) < 65:
                cust_armed = 1
        if cust_confront_n >= 0:
            cust_armed = 2
        cust_read_keys(0)
        if cust_armed > 0:
            cust_busy = 1
            if cust_kedge[CK_E] == 1:
                if cust_armed == 1:
                    cust_pov_open()
                else:
                    cust_confront(cust_confront_n)
    if cust_busy == 1:
        # tasks' edge detection must not see E/Q/R this frame (no double actions, no punches)
        task_ke = 1
        task_kq = 1
        task_kr = 1


def cust_update():
    """game.py, after tasks_update: our prompts win over tasks' ("Register")."""
    global prompt
    if game_state != "playing":
        return
    if cust_pov_on == 1:
        prompt = ""
    elif cust_armed == 1:
        prompt = "[E] Ring up customer"
    elif cust_armed == 2:
        prompt = "[E] Hey! Put that back."


def cust_confront(n):
    global cust_stat_caught, cust_thief_obj
    if npc_obj[n] < 0 or npc_stealing[n] == 0:
        return
    if random.random() < 0.6:
        npc_stealing[n] = 0
        cust_stat_caught += 1
        cust_thief_obj = -1
        cust_say(n, "cust3_thief_caught")
        npc_leave(n)
    else:
        cust_say(n, "cust3_thief_run")
        npc_flee(n)


# ------------------------------------------------------------------ per frame (end of npc_update)

def cust_tick():
    global cust_next_t, cust_confront_n, cust_trooper_at, cust_door_idiot, cust_co_msg_t, cust_thief_obj
    if cust_co_msg_t > 0:
        cust_co_msg_t -= dt
    if cust_pov_on == 1:
        cust_pov_tick()
    # thieves the player is looking at (close)
    cust_confront_n = -1
    for n in range(NPC_MAX):
        if npc_obj[n] >= 0 and npc_stealing[n] == 1:
            cust_thief_obj = npc_obj[n]
            tk_o = npc_obj[n]
            tk_d = math.sqrt((obj_x[tk_o] - px) ** 2 + (obj_y[tk_o] - py) ** 2)
            if tk_d < 3.2 and npc_st[n] != ST_FLEE:
                if abs(npc_adiff(atan2d(obj_y[tk_o] - py, obj_x[tk_o] - px), yaw)) < 22:
                    cust_confront_n = n
    # a trooper comes by after a sale to a minor
    if cust_trooper_at >= 0 and clock >= cust_trooper_at and act <= 2:
        cust_trooper_at = -1
        npc_spawn_pers(P_TROOPER)
    # locked out after closing (once)
    if cust_door_idiot == 0 and act == 2 and task_door_locked == 1 and cust_closed == 1:
        cust_door_idiot = 1
        npc_spawn_pers(P_DOORIDIOT)
    # ambient customers: always someone coming in acts 1-2 until closing
    if cust_auto == 1 and act <= 2 and cust_closed == 0 and npc_spawned >= 1:
        cust_next_t -= dt
        if cust_next_t <= 0:
            tk_c = 0
            for n in range(NPC_MAX):
                if npc_obj[n] >= 0 and npc_role[n] == R_CUST:
                    tk_c += 1
            if tk_c < 3 and len(npc_queue) < 3 and director_can_spawn(2) == 1:
                npc_spawn_pers(cust_pick_pers())
                cust_next_t = random.uniform(cust_gap_min, cust_gap_max)
            else:
                cust_next_t = 8


# ------------------------------------------------------------------ checkout POV

def cust_pov_open():
    global cust_pov_on, cust_co_n, cust_co_obj, cust_res_obj, cust_px, cust_py, cust_yaw, cust_pitch
    po_o = npc_front()
    po_n = npc_find(po_o)
    if po_n < 0:
        return
    if an_job_blocked("register") == 1:
        return                       # ANOMALY: dead register / shaking hands (it says why)
    cust_px = px
    cust_py = py
    cust_yaw = 90
    cust_pitch = 0
    cust_pov_on = 1
    cust_co_n = po_n
    cust_co_obj = po_o
    sfx("ui_click")
    if cust_res_obj == po_o:
        return                       # back from stepping away: carry on where we were
    cust_res_obj = po_o
    cust_co_reset()
    cust_co_basket(po_n)


def cust_pov_close():
    """leave the POV and forget the session (customer gone)."""
    global cust_pov_on, cust_co_n, cust_res_obj
    cust_pov_on = 0
    cust_co_n = -1
    cust_res_obj = -1
    ui_hide_choice()


def cust_pov_away():
    """step away from the register ([X]): the customer waits (and gets impatient)."""
    global cust_pov_on, cust_co_n
    cust_pov_on = 0
    cust_co_n = -1
    ui_hide_choice()


def cust_add(it):
    co_it.append(it)
    co_st.append(0)


def cust_reg(text, cents):
    global cust_co_total
    cust_co_total += cents
    co_reg.append(text + "  " + money_fmt(cents))
    if len(co_reg) > 7:
        co_reg.pop(0)


def cust_co_basket(n):
    """what this customer puts on the counter, what they ask for, and how the talk goes."""
    global cust_co_req, cust_co_trig_scan, cust_co_trig_pay, cust_co_card, cust_co_paid, cust_co_id_ok
    global cust_co_id_dob, cust_co_id_exp, cust_co_id_name, cust_co_id_card, cust_co_t0
    cb_p = npc_pers[n]
    cb_v = npc_var[n] % 100
    cb_r = npc_role[n]
    cust_co_req = npc_req[n]
    cust_co_t0 = timer()
    if cb_r == R_RAYC or cb_r == R_GIL:
        cust_add(0)
    elif cb_r == R_COP:
        cust_add(0)
        cust_add(14)
    elif cb_p == P_TRUCKER:
        cust_add(4)
        cust_add(6)
        cust_add(6)
        cust_add(0)
    elif cb_p == P_NURSE:
        cust_add(0)
    elif cb_p == P_OLD:
        cust_add(17)
        cust_add(18)
    elif cb_p == P_KID:
        cust_add(5)
        cust_add(2)
    elif cb_p == P_IDIOT:
        cust_add(3 if cb_v == 0 else 8)
        if cb_v == 1:
            npc_say("cust3_idiot_pump7", 1)
            npc_say("cust3_sam_pump7", 1)
            npc_say("cust3_idiot_pump7b", 1)
            cust_reg("PREPAY PUMP 4", 2000)
            cust_prepay_pump.append(n)
            cust_prepay_pump.append(3)
        elif cb_v == 2:
            npc_say("cust3_idiot_gascan", 1)
            npc_say("cust3_sam_gascan", 1)
        elif cb_v == 4:
            npc_say("cust3_idiot_shelf", 1)
    elif cb_p == P_ID or cb_p == P_DRUNK:
        cust_add(12)
        if random.random() < 0.5:
            cust_add(1)
        if cb_p == P_ID:
            cust_say(n, "cust3_id_beer")
    elif cb_p == P_KAREN:
        if cb_v == 0:
            cust_add(1)
            cust_add(2)
            cust_co_trig_pay = DLG_KAREN
        elif cb_v == 1:
            cust_add(2)
            cust_add(2)
            cust_co_trig_pay = DLG_KAREN
    elif cb_p == P_SCAM:
        if cb_v == 0:
            cust_add(3)
            cust_co_trig_pay = DLG_QC
        elif cb_v == 1:
            cust_add(1)
            cust_co_trig_pay = DLG_FAKE
        elif cb_v == 4:
            cust_add(13)
            cust_co_trig_pay = DLG_COUPON
        elif cb_v == 5:
            cust_add(7)
            cust_add(8)
            cust_co_trig_scan = 0
    elif cb_p != P_LOST:
        cb_k = 1 if npc_mood[n] == 2 else random.randint(1, 3)
        for i in range(cb_k):
            cust_add(CO_POOL[random.randint(0, N_CO_POOL - 1)])
    # prepay from the pump (TRAFFIC drivers)
    cb_pp = cust_prepay_of(n)
    cb_owed = 0
    if npc_carid[n] >= 0:
        cb_owed = traffic_owed(npc_carid[n])
    if cb_owed > 0:
        cust_reg("GAS PUMP " + str(cb_pp + 1), cb_owed)
        npc_prepay[n] = 0
        cust_prepay_clear(n)
    elif cb_pp >= 0 and npc_prepay[n] > 0:
        cust_reg("PREPAY PUMP " + str(cb_pp + 1), npc_prepay[n])
        npc_say_n(n, f"cust3_prepay_{cb_pp + 1}", 1)
    if cust_co_req >= 0:
        npc_say_n(n, W_LINE[cust_co_req], 1)
    # payment
    cust_co_card = 1 if random.random() < 0.5 else 0
    if cb_p == P_IDIOT and cb_v == 0:
        cust_co_card = 0
        cust_co_paid = 10000
        npc_say("cust3_idiot_100", 1)
    if cb_p == P_OLD or cb_p == P_KID or cb_r == R_RAYC or cb_p == P_SCAM or cb_p == P_DRUNK:
        cust_co_card = 0
    if cb_p == P_KID:
        cust_co_trig_pay = DLG_KID
    # ID card (age-restricted sales)
    cust_co_id_name = CUST_NAMES[random.randint(0, 7)]
    cb_age = random.randint(22, 64)
    cust_co_id_ok = 1
    cust_co_id_card = 1
    cb_exp = CUST_TODAY_Y + random.randint(1, 4)
    if cb_p == P_ID:
        if cb_v == 1:
            cb_age = random.randint(16, 20)
            cust_co_id_ok = 0
        elif cb_v == 2:
            cust_co_id_card = 0
            if random.random() < 0.5:
                cb_age = random.randint(17, 20)
                cust_co_id_ok = 0
        elif cb_v == 3:
            cb_exp = CUST_TODAY_Y - random.randint(1, 3)
            cust_co_id_ok = 0
        else:
            cb_age = 21 if random.random() < 0.4 else random.randint(22, 40)
    cb_m = random.randint(1, 12)
    cb_d = random.randint(1, 28)
    cb_y = CUST_TODAY_Y - cb_age
    if cb_age == 21:
        cb_m = random.randint(1, CUST_TODAY_M - 1)      # turned 21 earlier this year: legal (close call)
    elif cb_age < 21 and cb_age >= 20 and random.random() < 0.5:
        cb_y = CUST_TODAY_Y - 21                          # born 21 years ago, but later in the year: not yet
        cb_m = random.randint(CUST_TODAY_M + 1, 12)
    cust_co_id_dob = ("0" if cb_m < 10 else "") + str(cb_m) + "/" + ("0" if cb_d < 10 else "") + str(cb_d) + "/" + str(cb_y)
    cust_co_id_exp = ("0" if cb_m < 10 else "") + str(cb_m) + "/" + str(cb_exp)
    # opening dialogues
    if cb_p == P_KAREN and cb_v == 2:
        cust_say(n, "cust3_karen_scratch")
        cust_dialog(DLG_KAREN, CO_SCAN)
    elif cb_p == P_SCAM and cb_v == 2:
        cust_add(6)
        cust_say(n, "cust3_scam_paid")
        cust_dialog(DLG_PAID, CO_SCAN)
    elif cb_p == P_SCAM and cb_v == 3:
        cust_say(n, "cust3_scam_return")
        cust_dialog(DLG_RETURN, CO_SCAN)
    elif cb_p == P_RUDE:
        cust_say(n, "cust3_rude_2")
        cust_dialog(DLG_RUDE, CO_SCAN)
    elif cb_p == P_LOST:
        cust_dialog(DLG_LOST, CO_SCAN)
    elif cb_p == P_DRUNK:
        cust_say(n, "cust3_drunk_2")
        cust_dialog(DLG_DRUNK, CO_SCAN)


# dialogue texts: row = DLG_ROW[kind] (+ var for Karen): title, [1/E], [2/Q], [3/R]
CUST_DLG_TXT = [
    "Her coupon expired last March.", "Apologize, honor it", "Stand firm: it's expired", "Call the manager",
    "She wants the 'advertised price' (sign is old).", "Apologize, give it to her", "Stand firm: scanner price", "Call the manager",
    "Refund for a LOSING scratch card?", "Apologize, refund $5", "Stand firm: no refunds", "Call the manager",
    "'A twenty for these ones and this ten?'", "Sure, swap it", "One transaction at a time", "That's a scam. Bye.",
    "The $50 bill feels too smooth.", "Take it", "Check it with the pen", "Ask for another way to pay",
    "'I already paid you, remember?'", "Must have. Go ahead", "Let me check the tape", "The register says no",
    "Return a $14.99 charger, no receipt.", "Refund the cash", "Store credit only", "No receipt, no return",
    "The coupon is a blurry photocopy.", "Accept it ($3 off)", "Refuse the copy", "",
    "'The tag said 99 cents.'", "Fine, 99 cents", "The scanner price is the price", "Go check the shelf tag",
    "The kid has $1.60. It's $3.88.", "Let it slide (you cover it)", "Put something back", "",
    "He's on the phone, tossing cash at you.", "Stay polite", "'Hang up or wait.'", "Refuse service",
    "Car died at the pump. A tow?", "Give the tow number on the board", "Let them use the store phone", "'No idea, sorry.'",
    "No ID. 'I'm 25, I swear.'", "Sell it anyway", "No ID, no sale", "",
    "He can barely stand. He wants more beer.", "Sell it", "Refuse: you've had enough", "Call him a cab",
    "Read the date of birth.", "Accept the ID", "Refuse the sale", "",
]
DLG_ROW = [0, 0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]   # index = DLG_* kind


def cust_dialog(kind, ret):
    global cust_co_ph, cust_co_dlg, cust_co_ret
    cust_co_dlg = kind
    cust_co_ret = ret
    cust_co_ph = CO_DLG
    dl_r = DLG_ROW[kind]
    if kind == DLG_KAREN:
        dl_r = npc_var[cust_co_n] % 100
    ui_show_choice(CUST_DLG_TXT[dl_r * 4], CUST_DLG_TXT[dl_r * 4 + 1], CUST_DLG_TXT[dl_r * 4 + 2], CUST_DLG_TXT[dl_r * 4 + 3])


def cust_bot_choice(kind):
    """the bot's answer (cust_bot): the 'good employee' option."""
    if kind == DLG_IDCARD or kind == DLG_NOID:
        if cust_co_id_ok == 1 and cust_co_id_card == 1:
            return 1
        return 2
    if kind == DLG_KID:
        return 1
    if kind == DLG_LOST:
        return 1
    if kind == DLG_DRUNK:
        return 3
    if kind == DLG_RUDE:
        return 1
    return 2


def cust_dialog_result(opt):
    """apply the choice, then return to cust_co_ret (or end the visit)."""
    global cust_co_ph, cust_co_card, cust_co_paid, cust_co_nosale, cust_marla_calls, cust_karen_angry
    global cust_stat_refused, cust_stat_minor, cust_trooper_at, cust_stat_scam_lost, cust_stat_scam_caught
    global cust_co_id_done
    n = cust_co_n
    dr_k = cust_co_dlg
    dr_v = npc_var[n] % 100
    ui_hide_choice()
    cust_co_ph = cust_co_ret
    if dr_k == DLG_KAREN:
        dr_amt = 150 if dr_v == 0 else 129 if dr_v == 1 else 500
        if opt == 1:
            cust_lose(dr_amt, "Karen refund")
            cust_say(n, "cust3_karen_comply")
            if dr_v == 0 or dr_v == 1:
                cust_co_paid = cust_co_paid
                cust_reg("MANAGER OVERRIDE", -dr_amt)
        elif opt == 2:
            cust_say(n, "cust3_karen_firm")
            cust_complain(n)
            cust_karen_angry = 1
            if random.random() < 0.5:
                cust_co_nosale = 1
        else:
            cust_marla_calls += 1
            if cust_marla_calls == 1:
                npc_say("cust3_karen_marla", 1)
            else:
                npc_say("cust3_karen_marla2", 1)
                money_add(-300, "Marla's time")
            cust_say(n, "cust3_karen_leave")
            cust_co_nosale = 1
        if dr_v == 2:
            cust_co_nosale = 1
    elif dr_k == DLG_QC:
        if opt == 1:
            cust_lose(1000, "quick-change scam")
            cust_stat_scam_lost += 1
            cust_say(n, "cust3_scam_qc_ok")
        else:
            cust_stat_scam_caught += 1
            cust_say(n, "cust3_scam_qc_no")
    elif dr_k == DLG_FAKE:
        if opt == 1:
            cust_lose(5000, "fake bill")
            cust_stat_scam_lost += 1
        else:
            cust_stat_scam_caught += 1
            if opt == 2:
                npc_say("cust3_sam_fake", 1)
            cust_say(n, "cust3_scam_fake_caught")
            cust_co_card = 1
    elif dr_k == DLG_PAID:
        if opt == 1:
            cust_lose(cust_item_total(), "\"I already paid\"")
            cust_stat_scam_lost += 1
            cust_say(n, "cust3_scam_win")
            cust_co_nosale = 1
        elif opt == 2:
            cust_stat_scam_caught += 1
            cust_say(n, "cust3_scam_paid_tape")
            cust_co_nosale = 1
        else:
            cust_stat_scam_caught += 1
            cust_say(n, "cust3_scam_lose")
    elif dr_k == DLG_RETURN:
        if opt == 1:
            cust_lose(1499, "no-receipt return")
            cust_stat_scam_lost += 1
            cust_say(n, "cust3_scam_win")
        else:
            cust_stat_scam_caught += 1
            cust_say(n, "cust3_scam_lose")
            if opt == 3 or random.random() < 0.5:
                cust_complain(n)
        cust_co_nosale = 1
    elif dr_k == DLG_COUPON:
        if opt == 1:
            cust_lose(300, "fake coupon")
            cust_stat_scam_lost += 1
            cust_reg("COUPON", -300)
        else:
            cust_stat_scam_caught += 1
            cust_say(n, "cust3_scam_lose")
    elif dr_k == DLG_TAG:
        if opt == 1:
            cust_lose(CO_CENTS[7] - 99, "price tag")
            cust_reg("PRICE OVERRIDE", 99 - CO_CENTS[7])
            cust_stat_scam_lost += 1
            cust_say(n, "cust3_scam_win")
        else:
            cust_stat_scam_caught += 1
            if opt == 3:
                npc_say("cust3_sam_tag", 1)
            cust_say(n, "cust3_scam_lose")
    elif dr_k == DLG_KID:
        if opt == 1:
            cust_lose(cust_co_total - 160, "covered the kid")
            cust_co_paid = cust_co_total
            cust_say(n, "cust3_kid_thanks")
            story_event("kid", 0)
        else:
            cust_say(n, "cust3_kid_sad")
            for i in range(len(co_it)):
                if co_it[i] == 2 and co_st[i] == 1:
                    co_st[i] = 2
                    cust_reg("VOID SODA", -CO_CENTS[2])
            cust_co_paid = 160
    elif dr_k == DLG_RUDE:
        if opt == 1:
            cust_say(n, "cust3_rude_polite")
        elif opt == 2:
            cust_say(n, "cust3_rude_back")
            cust_complain(n)
        else:
            cust_say(n, "cust3_rude_out")
            cust_complain(n)
            cust_co_nosale = 1
    elif dr_k == DLG_LOST:
        if opt == 1:
            cust_say(n, "cust3_lost_tip")
            cust_tip(500)
        elif opt == 2:
            cust_say(n, "cust3_lost_tip")
            cust_tip(200)
        else:
            cust_say(n, "cust3_lost_no")
        cust_co_nosale = 1
    elif dr_k == DLG_DRUNK:
        if opt == 1:
            if random.random() < 0.5:
                npc_ev[n] = 2              # throws a stone through the window on his way out anyway
        elif opt == 2:
            cust_say(n, "cust3_drunk_refused")
            npc_ev[n] = 2
            cust_co_nosale = 1
        else:
            npc_say("cust3_sam_cab", 1)
            cust_co_nosale = 1
    elif dr_k == DLG_IDCARD or dr_k == DLG_NOID:
        cust_co_id_done = 1
        if opt == 1:
            if cust_co_id_ok == 0 or cust_co_id_card == 0:
                if npc_pers[n] == P_ID and npc_var[n] % 100 != 3 and (cust_co_id_ok == 0):
                    cust_stat_minor += 1
                    story_event("minor_sold", 0)
                    if cust_trooper_at < 0:
                        cust_trooper_at = clock + random.randint(25, 45)
            cust_say(n, "cust3_id_ok")
        else:
            cust_stat_refused += 1
            cust_void_age()
            if cust_co_id_ok == 1 and cust_co_id_card == 1:
                cust_say(n, "cust3_id_refused_adult")
                if random.random() < 0.5:
                    cust_complain(n)
            else:
                cust_say(n, "cust3_id_refused_minor")
            cust_co_nosale = 1 if cust_item_left() == 0 and cust_co_total <= 0 else 0
    if cust_co_nosale == 1:
        cust_end_visit(0)
    elif cust_co_ret == CO_PAY:
        cust_try_pay()


def cust_void_age():
    for i in range(len(co_it)):
        if co_it[i] < 100:
            if CO_AGE[co_it[i]] == 1 and co_st[i] == 1:
                co_st[i] = 2
                cust_reg("VOID " + CO_NAME[co_it[i]], -CO_CENTS[co_it[i]])
            elif CO_AGE[co_it[i]] == 1 and co_st[i] == 0:
                co_st[i] = 2
        elif W_AGE[co_it[i] - 100] == 1 and co_st[i] == 1:
            co_st[i] = 2
            cust_reg("VOID " + W_NAME[co_it[i] - 100], -W_CENTS[co_it[i] - 100])


def cust_item_total():
    it_t = 0
    for i in range(len(co_it)):
        if co_st[i] != 2:
            if co_it[i] < 100:
                it_t += CO_CENTS[co_it[i]]
            else:
                it_t += W_CENTS[co_it[i] - 100]
    return it_t


def cust_item_left():
    il_c = 0
    for i in range(len(co_it)):
        if co_st[i] == 0:
            il_c += 1
    return il_c


def cust_first_left():
    for i in range(len(co_it)):
        if co_st[i] == 0:
            return i
    return -1


def cust_needs_id():
    n = cust_co_n
    return 1 if npc_pers[n] == P_ID and cust_co_id_done == 0 else 0


def cust_scanned(i):
    """item i went over the scanner (or got its price typed in)."""
    global cust_co_sel, cust_co_lx, cust_co_auto, cust_co_ph
    sc_it = co_it[i]
    co_st[i] = 1
    sfx("scanner_beep")
    cust_reg(CO_NAME[sc_it], CO_CENTS[sc_it])
    cust_co_auto = 0
    cust_co_lx = -130
    nx_i = cust_first_left()
    cust_co_sel = nx_i if nx_i >= 0 else 0
    if CO_AGE[sc_it] == 1 and cust_needs_id() == 1:
        cust_start_id()
    elif i == cust_co_trig_scan:
        cust_say(cust_co_n, "cust3_scam_tag")
        cust_dialog(DLG_TAG, CO_SCAN)


def cust_start_id():
    cust_msg("VERIFY AGE")
    if cust_co_id_card == 1:
        cust_say(cust_co_n, "cust3_id_show")
        cust_dialog(DLG_IDCARD, CO_SCAN)
    else:
        cust_say(cust_co_n, "cust3_id_noid")
        cust_dialog(DLG_NOID, CO_SCAN)


def cust_try_pay():
    """everything rung up: on to payment (with the pay-time talk first)."""
    global cust_co_ph, cust_co_trig_pay, cust_co_paid, cust_co_reminded
    if cust_co_req >= 0 and cust_co_req_ok == 0:
        if cust_co_reminded == 0:
            cust_co_reminded = 1
            cust_say(cust_co_n, "cust3_remind_1")
        cust_msg("THEY ASKED FOR SOMETHING BEHIND YOU")
        return
    if cust_co_trig_pay > 0:
        tp_k = cust_co_trig_pay
        cust_co_trig_pay = 0
        if tp_k == DLG_KAREN:
            cust_say(cust_co_n, "cust3_karen_coupon" if npc_var[cust_co_n] % 100 == 0 else "cust3_karen_advert")
        elif tp_k == DLG_FAKE:
            cust_say(cust_co_n, "cust3_scam_fake")
        elif tp_k == DLG_COUPON:
            cust_say(cust_co_n, "cust3_scam_coupon")
        elif tp_k == DLG_KID:
            cust_say(cust_co_n, "cust3_kid_1")
        if tp_k != DLG_QC:
            cust_dialog(tp_k, CO_PAY)
            return
        cust_co_trig_pay = DLG_QC             # quick-change happens while you count the change
    if cust_co_total <= 0:
        cust_end_visit(1)
        return
    cust_co_ph = CO_PAY
    if cust_co_card == 0 and cust_co_paid < cust_co_total:
        tp_p = 500
        while tp_p < cust_co_total:
            tp_p = 1000 if tp_p == 500 else 2000 if tp_p == 1000 else tp_p + 2000
        cust_co_paid = tp_p
        if npc_pers[cust_co_n] == P_OLD or npc_role[cust_co_n] == R_RAYC:
            cust_co_paid = cust_co_total
        if npc_pers[cust_co_n] == P_SCAM and npc_var[cust_co_n] % 100 == 1:
            cust_co_paid = 5000 if cust_co_total < 5000 else cust_co_paid
    cust_say(cust_co_n, "cust3_card_1" if cust_co_card == 1 else "cust3_cash_1")


def cust_end_visit(paid):
    """close the sale: paid 1 = rung up (npc_checkout_done), 0 = no sale (they just leave)."""
    global cust_stat_served, cust_wrong_served, cust_double_served, task_checkouts, cust_co_ph, cust_co_t
    n = cust_co_n
    o = cust_co_obj
    ev_tip = cust_co_tip
    if paid == 1:
        cust_stat_served += 1
        if npc_facev[n] > 0:
            cust_wrong_served += 1
        if npc_dbl[n] == 1:
            cust_double_served += 1
            story_event("double_served", 0)
        pp_i = cust_prepay_of(n)
        if pp_i >= 0:
            pump_authorize(pp_i, npc_prepay[n] if npc_prepay[n] > 0 else 2000)
            cust_prepay_clear(n)
        task_checkouts += 1
        task_finish("checkout")
        jobs_checkout_done()
        story_event("served", ev_tip)
        cust_pov_close()
        npc_checkout_done(o)
    else:
        cust_pov_close()
        if npc_obj[n] == o:
            npc_leave(n)


def cust_take_wall(w):
    """picked a pack/ticket/tank off the wall behind the counter."""
    global cust_co_req_ok, cust_co_view, cust_co_wrong
    if cust_co_req < 0 or cust_co_req_ok == 1:
        cust_msg("NOBODY ASKED FOR THAT")
        return
    if w == cust_co_req:
        cust_co_req_ok = 1
        co_it.append(100 + w)
        co_st.append(1)
        sfx("scanner_beep")
        cust_reg(W_NAME[w], W_CENTS[w])
        cust_co_view = 0
        if W_AGE[w] == 1 and cust_needs_id() == 1:
            cust_start_id()
    else:
        cust_co_wrong += 1
        cust_say(cust_co_n, "cust3_wrongpick_" + str(1 + cust_co_wrong % 2))
        cust_msg("WRONG ONE")


def cust_hand_change():
    global cust_co_ph, cust_co_t, cust_drawer_cash
    hc_diff = cust_co_give - cust_co_due
    cust_drawer_cash += cust_co_paid - cust_co_give
    sfx("coins")
    if hc_diff < 0:
        cust_say(cust_co_n, "cust3_short")
        money_add(hc_diff, "short change")
    elif hc_diff > 0:
        cust_say(cust_co_n, "cust3_over")
        money_add(-hc_diff, "gave too much")
    elif random.random() < 0.25 and npc_pers[cust_co_n] == P_NORMAL:
        cust_say(cust_co_n, "cust3_tip")
        cust_tip(100)
    if npc_pers[cust_co_n] == P_TRUCKER:
        cust_tip(500)
    cust_co_ph = CO_DONE
    cust_co_t = 0.9


def cust_pov_input():
    """keys (and mouse) in the checkout view."""
    global cust_co_view, cust_co_sel, cust_co_lx, cust_co_auto, cust_co_wsel, cust_co_ph, cust_co_t
    global cust_co_pstr, cust_co_give, cust_co_gsel, cust_co_due, cust_co_drag, cust_co_mx, cust_co_trig_pay
    global cust_drawer_cash, cust_co_latch
    if npc_obj[cust_co_n] != cust_co_obj or npc_st[cust_co_n] != ST_QUEUE_WAIT:
        cust_pov_close()             # customer walked off / got hurt
        return
    if cust_kedge[CK_X] == 1:
        cust_pov_away()
        return
    pi_opt = 0
    if cust_kedge[CK_1] == 1 or cust_kedge[CK_E] == 1:
        pi_opt = 1
    elif cust_kedge[CK_2] == 1 or cust_kedge[CK_Q] == 1:
        pi_opt = 2
    elif cust_kedge[CK_3] == 1 or cust_kedge[CK_R] == 1:
        pi_opt = 3
    if cust_co_ph == CO_DLG:
        if pi_opt == 1 and cust_bot == 1:
            pi_opt = cust_bot_choice(cust_co_dlg)
        if pi_opt == 3 and ui_choice_r == "":
            pi_opt = 0
        if pi_opt > 0:
            cust_dialog_result(pi_opt)
        return
    if cust_co_ph == CO_DONE:
        return
    # turn around: the wall behind the counter
    if cust_kedge[CK_SP] == 1 and (cust_co_ph == CO_SCAN or cust_co_ph == CO_PAY):
        cust_co_view = 1 - cust_co_view
        sfx("ui_click")
        return
    pi_lr = 0
    if cust_kedge[CK_L] == 1 or cust_kedge[CK_A] == 1:
        pi_lr = -1
    if cust_kedge[CK_RT] == 1 or cust_kedge[CK_DD] == 1:
        pi_lr = 1
    pi_ud = 0
    if cust_kedge[CK_U] == 1 or cust_kedge[CK_W] == 1:
        pi_ud = -1
    if cust_kedge[CK_D] == 1 or cust_kedge[CK_S] == 1:
        pi_ud = 1
    if cust_co_view == 1:
        if pi_lr != 0:
            cust_co_wsel = (cust_co_wsel + pi_lr + N_WALL) % N_WALL
        if pi_ud != 0:
            cust_co_wsel = (cust_co_wsel + 4) % N_WALL
        if mouse_down() and cust_co_drag == 0:
            cust_co_drag = 1
            pi_c = math.floor((mouse_x() + 220) / 110)
            pi_r = 0 if mouse_y() > 0 else 1
            if pi_c >= 0 and pi_c < 4 and mouse_y() > -120 and mouse_y() < 120:
                cust_co_wsel = pi_r * 4 + pi_c
                cust_take_wall(cust_co_wsel)
        if not mouse_down():
            cust_co_drag = 0
        if pi_opt == 1:
            if cust_bot == 1 and cust_co_req >= 0:
                cust_co_wsel = cust_co_req
            cust_take_wall(cust_co_wsel)
        return
    if cust_co_ph == CO_SCAN:
        if cust_item_left() == 0:
            cust_try_pay()
            return
        if co_st[cust_co_sel] != 0:
            cust_co_sel = cust_first_left()
        if pi_ud != 0:
            for k in range(len(co_it)):
                cust_co_sel = (cust_co_sel + pi_ud + len(co_it)) % len(co_it)
                if co_st[cust_co_sel] == 0:
                    break
            cust_co_lx = -130
        pi_x0 = cust_co_lx
        if pi_opt == 1:
            cust_co_auto = 1
        pi_v = 0
        if key_pressed("right arrow") or key_pressed("d") or cust_co_auto == 1:
            pi_v = 260
        if key_pressed("left arrow") or key_pressed("a"):
            pi_v = -260
            cust_co_auto = 0
        cust_co_lx = cust_co_lx + pi_v * dt
        # mouse: drag the item along the lane
        if mouse_down():
            if cust_co_drag == 1 or (abs(mouse_x() - cust_co_lx) < 40 and abs(mouse_y() + 100) < 45):
                cust_co_drag = 1
                cust_co_lx = mouse_x()
        else:
            cust_co_drag = 0
        cust_co_lx = max(-200, min(200, cust_co_lx))
        pi_spd = abs(cust_co_lx - pi_x0) / max(dt, 0.001)
        if cust_co_lx < -30:
            cust_co_latch = 0
        if pi_x0 < 0 and cust_co_lx >= 0 and cust_co_latch == 0:
            pi_it = co_it[cust_co_sel]
            if CO_BAR[pi_it] == 0:
                cust_co_lx = 0
                cust_co_auto = 0
                cust_co_ph = CO_PRICE
                cust_co_pstr = ""
                cust_msg("NO BARCODE - TYPE THE PRICE")
            elif pi_spd > 600 or (random.random() < 0.13 and cust_bot == 0):
                cust_co_latch = 1
                cust_co_auto = 0
                sfx("ui_click")
                cust_msg("NO READ - TRY AGAIN")
            else:
                cust_scanned(cust_co_sel)
        return
    if cust_co_ph == CO_PRICE:
        for k in range(10):
            pi_dk = 1 if key_pressed(CUST_DIGITS[k]) or task_sim == CUST_DIGITS[k] else 0
            if pi_dk == 1 and cust_dprev[k] == 0 and len(cust_co_pstr) < 5:
                cust_co_pstr = cust_co_pstr + CUST_DIGITS[k]
                sfx("ui_click")
            cust_dprev[k] = pi_dk
        if pi_opt == 2:
            cust_co_pstr = ""
        if pi_opt == 1 or cust_kedge[CK_EN] == 1:
            pi_it = co_it[cust_co_sel]
            if cust_bot == 1:
                cust_co_pstr = str(CO_CENTS[pi_it])
            if cust_co_pstr == "":
                return
            pi_cents = int(cust_co_pstr)
            co_st[cust_co_sel] = 1
            sfx("scanner_beep")
            cust_reg(CO_NAME[pi_it], pi_cents)
            if pi_cents < CO_CENTS[pi_it]:
                cust_lose(CO_CENTS[pi_it] - pi_cents, "rang up too low")
            elif pi_cents > CO_CENTS[pi_it]:
                cust_say(cust_co_n, "cust3_overcharge")
                cust_complain(cust_co_n)
            cust_co_lx = -130
            nx_i = cust_first_left()
            cust_co_sel = nx_i if nx_i >= 0 else 0
            cust_co_ph = CO_SCAN
        return
    if cust_co_ph == CO_PAY:
        if pi_opt == 1:
            if cust_co_card == 1:
                sfx("register_drawer")
                cust_msg("APPROVED")
                cust_co_ph = CO_DONE
                cust_co_t = 1.0
            else:
                sfx("register_drawer")
                cust_co_due = cust_co_paid - cust_co_total
                cust_co_give = 0
                co_give.clear()
                if cust_co_due <= 0:
                    cust_drawer_cash += cust_co_paid
                    cust_co_ph = CO_DONE
                    cust_co_t = 0.9
                else:
                    cust_co_ph = CO_CHANGE
                    cust_co_gsel = 3
                    if cust_co_trig_pay == DLG_QC:
                        cust_co_trig_pay = 0
                        cust_say(cust_co_n, "cust3_scam_qc_1")
                        cust_dialog(DLG_QC, CO_CHANGE)
        return
    if cust_co_ph == CO_CHANGE:
        if pi_lr != 0:
            cust_co_gsel = (cust_co_gsel + pi_lr + 8) % 8
        if pi_ud != 0:
            cust_co_gsel = (cust_co_gsel + 4) % 8
        pi_add = -1
        if pi_opt == 1:
            pi_add = cust_co_gsel
            if cust_bot == 1:
                pi_add = -1
                for k in range(8):
                    if pi_add < 0 and D_CENTS[k] <= cust_co_due - cust_co_give:
                        pi_add = k
                if pi_add < 0:
                    cust_hand_change()
                    return
        if mouse_down() and cust_co_drag == 0:
            cust_co_drag = 1
            pi_c = math.floor((mouse_x() + 226) / 82)
            pi_r = 0 if mouse_y() > -70 else 1
            if pi_c >= 0 and pi_c < 4 and mouse_y() < -32 and mouse_y() > -108:
                pi_add = pi_r * 4 + pi_c
                cust_co_gsel = pi_add
            elif mouse_x() > 112 and mouse_y() < -16 and mouse_y() > -86:
                cust_hand_change()
                return
        if not mouse_down():
            cust_co_drag = 0
        if pi_add >= 0:
            co_give.append(pi_add)
            cust_co_give += D_CENTS[pi_add]
            sfx("coins" if pi_add >= 4 else "ui_click")
        if pi_opt == 2 and len(co_give) > 0:
            cust_co_give -= D_CENTS[co_give[len(co_give) - 1]]
            co_give.pop()
        if pi_opt == 3:
            cust_hand_change()


def cust_pov_tick():
    global cust_co_t
    if cust_co_ph == CO_DONE:
        cust_co_t -= dt
        if cust_co_t <= 0:
            cust_end_visit(1)


# ------------------------------------------------------------------ drawing (called from ui_draw_hud)

def cust_box(x0, y0, x1, y1, color):
    """filled rectangle (top-left x0,y0 / bottom-right x1,y1): horizontal strips <= 10 px."""
    bx_h = y0 - y1
    bx_n = math.ceil(bx_h / 10)
    if bx_n < 1:
        return
    bx_s = bx_h / bx_n
    bx_r = min(bx_s / 2, (x1 - x0) / 2)
    pen_set_color(color)
    pen_set_size(bx_s + 0.6)
    bx_y = y0 - bx_s / 2
    for i in range(bx_n):
        go_to_xy(x0 + bx_r, bx_y)
        pen_down()
        set_x(x1 - bx_r)
        pen_up()
        bx_y -= bx_s


def cust_dot(x, y, size, color):
    pen_set_color(color)
    pen_set_size(size)
    go_to_xy(x, y)
    pen_down()
    pen_up()


def cust_line(x0, y0, x1, y1, size, color):
    pen_set_color(color)
    pen_set_size(size)
    go_to_xy(x0, y0)
    pen_down()
    go_to_xy(x1, y1)
    pen_up()


def cust_draw_person():
    """the customer across the counter: torso, head, hair, face (wrong faces too)."""
    n = cust_co_n
    o = cust_co_obj
    dp_shirt = MPAL_INT[obj_c1[o]]
    dp_hair = MPAL_INT[obj_c3[o]]
    dp_skin = MPAL_INT[obj_c3[o] + VARIANT_SKIN]
    dp_p = npc_pers[n]
    dp_f = npc_facev[n]
    dp_kid = 1 if dp_p == P_KID else 0
    dp_hy = 84 - dp_kid * 30
    if npc_role[n] == R_RAYC:
        dp_shirt = 0x3A3A30
        dp_hair = 0x9A9A98
        dp_skin = 0xC8A088
    if npc_role[n] == R_COP:
        dp_shirt = 0x2A3A5A
    # torso and arms
    cust_box(-82 + dp_kid * 30, dp_hy - 30, 82 - dp_kid * 30, -12, dp_shirt)
    cust_line(-70 + dp_kid * 30, dp_hy - 40, -96 + dp_kid * 30, -10, 26, dp_shirt)
    cust_line(70 - dp_kid * 30, dp_hy - 40, 96 - dp_kid * 30, -10, 26, dp_shirt)
    if dp_p == P_NURSE:
        cust_line(-16, dp_hy - 32, 0, dp_hy - 52, 4, 0xE8E8E8)
        cust_line(16, dp_hy - 32, 0, dp_hy - 52, 4, 0xE8E8E8)
    if npc_role[n] == R_COP:
        cust_dot(40, dp_hy - 52, 12, 0xE0C040)
    cust_box(-12, dp_hy - 16, 12, dp_hy - 34, dp_skin)
    # head
    dp_long = 1 if dp_f == 1 else 0
    cust_dot(0, dp_hy + 10, 66, dp_hair)
    if dp_p == P_KAREN:
        cust_box(-36, dp_hy + 26, 36, dp_hy - 20, dp_hair)       # the bob
    cust_dot(0, dp_hy - dp_long * 10, 56, dp_skin)
    if dp_long == 1:
        cust_dot(0, dp_hy - 34, 44, dp_skin)
    if dp_p == P_TRUCKER:
        cust_box(-34, dp_hy + 38, 34, dp_hy + 22, 0x2050A0)       # cap
        cust_box(-34, dp_hy + 24, 48, dp_hy + 18, 0x2050A0)
    if dp_p == P_TRUCKER or npc_role[n] == R_RAYC:
        cust_dot(0, dp_hy - 18, 34, dp_hair)                       # beard
    if dp_p == P_DRUNK:
        cust_dot(-14, dp_hy - 6, 10, 0xE07060)
        cust_dot(14, dp_hy - 6, 10, 0xE07060)
    # face
    dp_blink = 1 if (timer() * 0.7 + n * 0.37) % 3 < 0.12 and npc_dbl[n] == 0 else 0
    if dp_f == 2:
        return                                                     # blank: nothing there
    if dp_f == 1:
        cust_dot(-11, dp_hy, 12, 0x000000)
        cust_dot(11, dp_hy, 12, 0x000000)
        cust_box(-7, dp_hy - 26, 7, dp_hy - 50, 0x1A0808)
        return
    if dp_f == 3:
        cust_dot(0, dp_hy - 16, 36, 0x9A9A98)
    if dp_p == P_KAREN:
        cust_box(-24, dp_hy + 8, 24, dp_hy - 4, 0x101010)
    elif dp_blink == 1:
        cust_line(-15, dp_hy + 2, -7, dp_hy + 2, 2, 0x202020)
        cust_line(7, dp_hy + 2, 15, dp_hy + 2, 2, 0x202020)
    else:
        cust_dot(-11, dp_hy + 2, 6, 0x202020)
        cust_dot(11, dp_hy + 2, 6, 0x202020)
    if dp_f == 4:
        cust_line(-20, dp_hy - 12, 20, dp_hy - 12, 4, 0x802020)
        cust_line(-20, dp_hy - 12, -24, dp_hy - 6, 4, 0x802020)
        cust_line(20, dp_hy - 12, 24, dp_hy - 6, 4, 0x802020)
    elif dp_p == P_RUDE or dp_p == P_KAREN or (dp_p == P_SCAM and cust_co_ph == CO_DLG):
        cust_line(-8, dp_hy - 14, 8, dp_hy - 12, 3, 0x602020)
        cust_line(-18, dp_hy + 12, -6, dp_hy + 8, 3, dp_hair)
        cust_line(18, dp_hy + 12, 6, dp_hy + 8, 3, dp_hair)
    elif dp_p == P_KID or dp_p == P_NURSE or dp_p == P_TRUCKER:
        cust_line(-8, dp_hy - 12, 0, dp_hy - 15, 3, 0x803030)
        cust_line(0, dp_hy - 15, 8, dp_hy - 12, 3, 0x803030)
    else:
        cust_line(-7, dp_hy - 13, 7, dp_hy - 13, 3, 0x803030)


def cust_draw_item(it, x, y, scale, hl):
    """an item on the counter, (x, y) = bottom centre."""
    di_w = 0
    di_h = 0
    di_c = 0
    di_t = ""
    if it < 100:
        di_w = CO_W[it] * scale
        di_h = CO_H[it] * scale
        di_c = CO_COL[it]
        di_t = CO_NAME[it]
    else:
        di_w = 30 * scale
        di_h = 44 * scale
        di_c = W_COL[it - 100]
        di_t = W_NAME[it - 100]
    if hl == 1:
        cust_box(x - di_w / 2 - 3, y + di_h + 3, x + di_w / 2 + 3, y - 3, 0xFFC060)
    cust_box(x - di_w / 2, y + di_h, x + di_w / 2, y, di_c)
    if scale >= 1:
        cust_box(x - di_w / 2 + 3, y + di_h * 0.62, x + di_w / 2 - 3, y + di_h * 0.38, 0xF4F0E4)
        if it < 100:
            if CO_BAR[it] == 1:
                for k in range(4):
                    cust_line(x - 6 + k * 4, y + 4, x - 6 + k * 4, y + 12, 2 if k % 2 == 0 else 1, 0x101010)
            else:
                draw_text(money_fmt(CO_CENTS[it]), x - 14, y + 13, 1, 0xC02020)
        draw_text_center(di_t, x, y - 6, 1, 0xE8E8E0)


def cust_draw_pov():
    """full-screen checkout view (drawn first in ui_draw_hud, the HUD goes on top)."""
    if cust_co_n < 0:
        return
    if cust_co_view == 1:
        cust_draw_wall()
    else:
        cust_draw_counter()
    if cust_co_view == 0:
        cust_draw_register()
    if cust_co_msg_t > 0:
        ms_w = text_width(cust_co_msg, 2)
        cust_box(-ms_w / 2 - 8, 30, ms_w / 2 + 8, 8, 0x401010)
        draw_text(cust_co_msg, -ms_w / 2, 26, 2, 0xFFD0A0)
    cust_draw_hints()


def cust_draw_register():
    cust_box(104, 116, 236, -6, 0x1C2620)
    cust_box(108, 112, 232, -2, 0x0A1A10)
    draw_text("REGISTER 01", 114, 106, 1, 0x4CC070)
    rs_y = 92
    for i in range(len(co_reg)):
        draw_text(co_reg[i], 114, rs_y, 1, 0x8CF0A8)
        rs_y -= 11
    cust_line(112, 14, 228, 14, 1, 0x2E6A40)
    draw_text("TOTAL", 114, 10, 1, 0x4CC070)
    draw_text_right(money_fmt(cust_co_total), 228, 11, 1, 0xB8FFC8)
    if cust_co_ph == CO_ID or (cust_co_ph == CO_DLG and (cust_co_dlg == DLG_IDCARD or cust_co_dlg == DLG_NOID)):
        draw_text("TODAY " + CUST_TODAY, 114, 34, 1, 0xFFD070)
        draw_text("MIN DOB " + CUST_MIN_DOB, 114, 23, 1, 0xFFD070)
        cust_draw_idcard()


def cust_draw_hints():
    cust_box(-240, -158, 240, -180, 0x0C0C10)
    hn_t = ""
    if cust_co_ph == CO_DLG:
        hn_t = "Choose: [1]/[E]  [2]/[Q]  [3]/[R]"
    elif cust_co_view == 1:
        hn_t = "[Arrows] choose  [E]/click take  [SPACE] turn back  [X] step away"
    elif cust_co_ph == CO_SCAN:
        hn_t = "[Right]/drag slide over scanner  [E] slide  [Up/Down] item  [SPACE] turn around  [X] away"
    elif cust_co_ph == CO_PRICE:
        hn_t = "Type the price in cents (189 = $1.89)  [E] enter  [Q] clear"
    elif cust_co_ph == CO_PAY:
        hn_t = "[E] " + ("tap card" if cust_co_card == 1 else "open the drawer") + "   [SPACE] turn around"
    elif cust_co_ph == CO_CHANGE:
        hn_t = "[Arrows] pick  [E]/click add  [Q] take back  [R] hand it over"
    draw_text(hn_t, -232, -164, 1, 0xC8C8C0)


def cust_draw_counter():
    # store behind the customer, then the counter top
    cust_dot(0, 0, 620, 0x262A32)
    cust_box(-240, 100, -120, 20, 0x3A3026)
    cust_box(-230, 92, -130, 78, 0xB04030)
    cust_box(-230, 66, -130, 52, 0x4080B0)
    cust_box(-230, 40, -130, 28, 0xC0A040)
    cust_draw_person()
    cust_box(-240, -10, 240, -180, 0x6E5A44)
    cust_line(-240, -12, 240, -12, 4, 0x8A7458)
    # scanner glass and laser
    cust_box(-36, -78, 36, -126, 0x101418)
    cust_box(-30, -84, 30, -120, 0x1C2A30)
    cust_line(0, -84, 0, -120, 2, 0xFF2020 if (timer() * 6) % 2 < 1.6 else 0xA01010)
    # menu board for the no-barcode things
    draw_text("COFFEE 189  HOT DOG 199  DONUT 129", -232, -28, 1, 0xF0E0B0)
    # items waiting (back row), the one in the lane, bagged ones (right)
    dc_k = 0
    for i in range(len(co_it)):
        if co_st[i] == 0 and i != cust_co_sel:
            cust_draw_item(co_it[i], -214 + dc_k * 38, -70, 0.6, 0)
            dc_k += 1
    dc_k = 0
    for i in range(len(co_it)):
        if co_st[i] == 1:
            cust_draw_item(co_it[i], 66 + (dc_k % 5) * 30, -70 - math.floor(dc_k / 5) * 10, 0.55, 0)
            dc_k += 1
    if cust_co_sel < len(co_it):
        if co_st[cust_co_sel] == 0:
            cust_draw_item(co_it[cust_co_sel], cust_co_lx, -128, 1.5, 1)
    if cust_co_ph == CO_PRICE:
        cust_box(-70, 0, 70, -40, 0x101010)
        draw_text("PRICE:", -62, -8, 1, 0x8CF0A8)
        draw_text(cust_co_pstr + ("_" if (timer() * 3) % 2 < 1 else ""), -20, -10, 2, 0xB8FFC8)
    if cust_co_ph == CO_PAY:
        cust_box(-100, 2, 70, -40, 0x101410)
        if cust_co_card == 1:
            draw_text("CARD  " + money_fmt(cust_co_total), -92, -8, 2, 0xB8FFC8)
        else:
            draw_text("CASH  " + money_fmt(cust_co_paid), -92, -8, 2, 0xB8FFC8)
    if cust_co_ph == CO_CHANGE or (cust_co_ph == CO_DLG and cust_co_ret == CO_CHANGE):
        cust_draw_drawer()
    if cust_co_ph == CO_DONE:
        draw_text_center("THANK YOU", 0, 6, 2, 0xB8FFC8)


def cust_draw_drawer():
    cust_box(-232, -16, 104, -112, 0x202024)
    draw_text("PAID " + money_fmt(cust_co_paid) + "    CHANGE DUE " + money_fmt(cust_co_due), -226, -21, 1, 0xF0E0B0)
    for k in range(8):
        dd_x = -226 + (k % 4) * 82
        dd_y = -34 - math.floor(k / 4) * 38
        dd_c = 0x5A7A4A if k < 4 else 0x8A8A90
        if k == cust_co_gsel:
            cust_box(dd_x - 3, dd_y + 3, dd_x + 77, dd_y - 35, 0xFFC060)
        cust_box(dd_x, dd_y, dd_x + 74, dd_y - 32, dd_c)
        draw_text_center(D_NAME[k], dd_x + 37, dd_y - 9, 2, 0xF4F4EC)
    cust_box(112, -16, 236, -86, 0x2A5A30)
    draw_text_center("IN HAND", 174, -22, 1, 0xF4F4EC)
    draw_text_center(money_fmt(cust_co_give), 174, -36, 2, 0x9BE08A if cust_co_give == cust_co_due else 0xFFFFFF)
    draw_text_center("[R] HAND OVER", 174, -66, 1, 0xF4F4EC)


def cust_draw_idcard():
    if cust_co_id_card == 0:
        return
    cust_box(-230, 122, -40, 28, 0x30404A)
    cust_box(-226, 118, -44, 32, 0xCFE0EA)
    cust_box(-226, 118, -44, 104, 0x2A5A9A)
    draw_text("ROUTE STATE  DRIVER LICENSE", -220, 115, 1, 0xF4F4EC)
    cust_box(-220, 98, -176, 44, 0x9AAAB4)
    cust_dot(-198, 80, 26, MPAL_INT[obj_c3[cust_co_obj]])
    cust_dot(-198, 76, 22, MPAL_INT[obj_c3[cust_co_obj] + VARIANT_SKIN])
    cust_box(-212, 60, -184, 44, MPAL_INT[obj_c1[cust_co_obj]])
    draw_text(cust_co_id_name, -168, 96, 1, 0x202028)
    draw_text("DOB", -168, 80, 1, 0x803030)
    draw_text(cust_co_id_dob, -144, 80, 1, 0x101018)
    draw_text("EXP", -168, 64, 1, 0x505060)
    draw_text(cust_co_id_exp, -144, 64, 1, 0x101018)
    cust_line(-168, 48, -60, 52, 1, 0x3050A0)


def cust_draw_wall():
    """turned around: the cigarette wall, scratch tickets and the propane cage."""
    cust_dot(0, 0, 620, 0x3A2A1E)
    draw_text_center("BEHIND THE COUNTER", -60, 150, 1, 0xC8B8A0)
    for k in range(N_WALL):
        dw_x = -220 + (k % 4) * 110
        dw_y = 120 - math.floor(k / 4) * 130
        if k == cust_co_wsel:
            cust_box(dw_x - 4, dw_y + 4, dw_x + 98, dw_y - 112, 0xFFC060)
        cust_box(dw_x, dw_y, dw_x + 94, dw_y - 108, 0x2A2018)
        if k < 4:
            for j in range(3):
                cust_box(dw_x + 6 + j * 30, dw_y - 14, dw_x + 30 + j * 30, dw_y - 70, W_COL[k])
                cust_box(dw_x + 6 + j * 30, dw_y - 14, dw_x + 30 + j * 30, dw_y - 28, 0xF4F0E4)
        elif k < 7:
            for j in range(4):
                cust_box(dw_x + 8 + j * 20, dw_y - 12, dw_x + 24 + j * 20, dw_y - 70, W_COL[k])
                cust_dot(dw_x + 16 + j * 20, dw_y - 40, 6, 0xC8C8D0)
        else:
            cust_dot(dw_x + 47, dw_y - 46, 52, W_COL[k])
            cust_box(dw_x + 38, dw_y - 10, dw_x + 56, dw_y - 22, 0x606870)
        draw_text_center(W_NAME[k], dw_x + 47, dw_y - 80, 1, 0xF4F4EC)
        draw_text_center(money_fmt(W_CENTS[k]), dw_x + 47, dw_y - 94, 1, 0xC8C8C0)


def cust_stats_line():
    return ("Served " + str(cust_stat_served) + "  tips " + money_fmt(cust_stat_tips) + "  complaints "
            + str(cust_stat_complaints) + "  IDs refused " + str(cust_stat_refused) + "  thieves caught "
            + str(cust_stat_caught) + "/" + str(cust_stat_caught + cust_stat_stolen) + "  scams stopped "
            + str(cust_stat_scam_caught) + "/" + str(cust_stat_scam_caught + cust_stat_scam_lost))
