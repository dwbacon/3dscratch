"""Round 3 jobs (JOBS agent). Imported by tasks.py; tasks calls the hooks below.

Every job is an entry in one table (index j): a fixed station (toilet, mirror, coffee pot,
windows, flood...) or a dynamic mess (spills, vomit, boxes...). An entry has a type
(T_* tables), a need (hits left, 0 = fine), an object and/or a spot, and a decal.
[E] (or holding E) with the right tool in hand works it off; R also mops.

Hooks used by tasks.py
  jobs_init(), jobs_tick() -> 1 while a POV (scratch card / breaker / drawer) owns the input,
  jobs_find_target(best) -> best, jobs_prompt(k, o) -> text or "", jobs_interact(k, o) -> 1/0,
  jobs_use() -> 1/0 (R), jobs_q() -> 1/0 (Q), jobs_breaker(o) / jobs_drawer(o) -> 1 if opened,
  jobs_checkout_done(), jobs_draw() (game.py, after render)
API for other agents
  jobs_spawn_mess(kind, x, y)    0 soda, 1 coffee, 2 mud, 3 vomit, 4 broken jar (CUSTOMERS)
  jobs_misplaced_item(x, y)      idiot put an item on the wrong shelf (CUSTOMERS)
  jobs_restroom_used()           a customer used the restroom (CUSTOMERS, optional)
  jobs_lotto_request(obj, text)  "two Lucky 7s and a Cash Blast" -> cust_lotto_result(obj, ok)
  jobs_lotto_cashout(obj, cents) a customer has a winning ticket to cash
  jobs_delivery_arrived()        TRAFFIC's truck is at the alley (else 11 PM by itself)
  jobs_window_break()            drunk's stone through the front window (else ~11:45 PM)
  jobs_ring()                    ring a spam call now
  ITEM_NAME/ITEM_CENTS/ITEM_BARCODE/ITEM_AGE/ITEM_SHELF  checkout catalogue (CUSTOMERS)
Globals: job_phone (0 idle, 1 ringing, 2 in a call), job_cleaned, job_todo (list, HUD top 3),
  job_pov, job_rr_gross (dirty restroom things), job_pumps_off, job_dl (delivery 0..3)
"""

from jobs_stubs import *      # fallbacks for other agents' functions (game.py imports it first)
from world import *
from kinds3 import *
from money import *
from physics import *          # REALISM: spills spread, boxes set down, ticket feed

JT = 400                      # task_tk for job entry j = JT + j
JOB_ALPHA = 85
JOB_DIRT_MAX = 10             # mop strokes on messes before the bucket water is filthy
JOB_HOLD = 0.4                # holding E repeats a hit this often
K_BOX_J = 9
K_WET_SIGN_J = 34
K_CUST_ITEM_J = 147

# ---- job types ----------------------------------------------------------------------------
JB_NAME = ["Soda spill", "Coffee spill", "Muddy footprints", "Vomit", "Broken jar", "Puddle in the restroom",
          "Glass shards", "Boxes knocked over", "Item on the wrong shelf", "Litter on the lot",
          "Filthy toilet", "Clogged toilet", "Grimy mirror", "Paper dispenser empty", "Graffiti in the stall",
          "Coffee pot empty", "Hot dog roller", "Cigarette wall empty", "Ice chest empty", "Dirty window",
          "Back room flooding", "Broken window", "Rain coming in"]
JB_TOOL = ["mop", "mop", "broom", "mop", "broom", "mop", "broom", "", "", "", "spray", "plunger", "spray", "",
          "spray", "", "", "", "", "squeegee", "push", "plywood", "mop"]
JB_HITS = [4, 3, 4, 6, 3, 3, 4, 2, 1, 1, 4, 3, 3, 1, 4, 1, 1, 3, 2, 3, 4, 6, 3]
JB_VERB = ["Mop the soda", "Mop the coffee", "Sweep the mud", "Mop up the vomit", "Sweep up the glass",
          "Mop the puddle", "Sweep the shards", "Pick up the boxes", "Put it back", "Pick up the litter",
          "Scrub the toilet", "Plunge the toilet", "Wipe the mirror", "Refill the paper", "Scrub the graffiti",
          "Brew a fresh pot", "Load fresh hot dogs", "Restock cigarettes", "Restock bagged ice",
          "Squeegee the window", "Push the water to the drain", "Nail the plywood up", "Mop up the rain"]
JB_LINE = ["job_first_soda", "job_first_coffee", "job_first_mud", "job_first_vomit", "job_first_jar",
          "job_first_piss", "", "job_first_boxes", "job_first_misplaced", "", "job_first_toilet", "job_first_clog",
          "job_first_mirror", "", "job_first_graffiti", "job_first_pot", "job_first_hotdog", "job_first_cig",
          "job_first_ice", "job_first_windows", "job_first_flood", "job_first_window", ""]
JB_RGB = [0x5A2E14, 0x3A2010, 0x4A3A22, 0x8A8A30, 0x7A2A1A, 0xC8B850, 0xA0B0B8, -1, -1, -1, -1, -1, -1, -1,
         -1, -1, -1, -1, -1, -1, -1, -1, 0x3A4A5A]
JB_R = [0.5, 0.4, 0.7, 0.5, 0.4, 0.45, 0.7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.5, 0, 0.35]
JB_MODEL = [-1, -1, K_FOOTPRINTS, K_VOMIT, -1, -1, -1, K_BOX_J, K_CUST_ITEM_J, K_LITTER]
JB_DOCK = [0, 0, 0, 0, 349, 0, 0, 200, 0, 0, 0, 0, 0, 0, 0, 0, 150, 0, 0, 0, 0, 0, 0]
JB_SFX = ["mop_stroke", "mop_stroke", "broom", "mop_stroke", "broom", "mop_stroke", "broom", "box_pickup", "shelf_place",
         "bag_rustle", "wipe", "plunger", "wipe", "pickup", "wipe", "coffee_brew", "sizzle", "shelf_place", "ice_bag",
         "squeegee", "mop_squish", "punch", "mop_stroke"]
JN_MESS_T = 10                  # types 0..9 are messes (story_event "mess")

# ---- fixed stations (entries 0..JN_ST-1) ---------------------------------------------------
JS_TOILET, JS_MIRROR, JS_DISP, JS_GRAF, JS_POT, JS_HD, JS_CIG, JS_ICE = 0, 1, 2, 3, 4, 5, 6, 7
JS_WIN, JS_FLOOD, JS_BOARD, JS_RAIN = 8, 11, 12, 13
JST_TYPE = [10, 12, 13, 14, 15, 16, 17, 18, 19, 19, 19, 20, 21, 22]
JST_KIND = [K_TOILET, K_SINK_MIRROR, K_PAPER_DISP, K_GRAFFITI, K_COFFEE_POT, K_HOTDOG_ROLLER, K_CIG_RACK, K_ICE_CHEST,
           -1, -1, -1, -1, -1, -1]
JST_X = [27 * CELL, 25.5 * CELL, 29 * CELL - 0.06, 27 * CELL + 0.02, 4.4 * CELL, 33.5 * CELL, 40 * CELL, 31.5 * CELL,
        12 * CELL, 30 * CELL, 14 * CELL, SPOT_DRAIN_X, 8 * CELL, 8 * CELL]
JST_Y = [42 * CELL - 0.38, 36 * CELL + 0.25, 39 * CELL, 40.5 * CELL, 15.2 * CELL, 16.5 * CELL, 15 * CELL - 0.06,
        13 * CELL - 0.42, 12.5 * CELL, 12.5 * CELL, 14.3 * CELL, SPOT_DRAIN_Y, 14.2 * CELL, 15.2 * CELL]
JST_Z = [0, 0, 0, 0, 0, 0, 0, 0, 1.3, 1.3, 1.3, 0, 1.4, 0]
JST_YAW = [270, 90, 180, 0, 0, 0, 90, 270, 0, 0, 0, 0, 0, 0]
JN_ST = 14
JRR_X0, JRR_X1, JRR_Y0, JRR_Y1 = 23 * CELL, 29 * CELL, 36 * CELL, 42 * CELL

# aim height above obj_z for every kind (floor-anchored models: absolute height)
JOB_AIM_H = [([0, 0, 0, 0, 0.9, 0.4, 0.3, 0.06, 0.2, 0.15, 0.6, 1.2, 0.2, 0.05, 0.8, 0.3, 1.0, 0.1, 0.15, 0.3, 0.15]
              + [0.5] * 179)[k] for k in range(200)]
_AIM3 = [(K_TOILET, 0.45), (K_SINK_MIRROR, 1.35), (K_PAPER_DISP, 1.2), (K_SPRAY_BOTTLE, 1.0), (K_LOTTO_CASE, 1.2),
         (K_HOTDOG_ROLLER, 1.1), (K_COFFEE_POT, 1.05), (K_ICE_CHEST, 0.5), (K_LITTER, 0.05), (K_WIND_BUCKET, 0.3),
         (K_PUMP_PANEL, 1.1), (K_CIG_RACK, 1.4), (K_VOMIT, 0.03), (K_FOOTPRINTS, 0.03), (K_GRAFFITI, 1.3),
         (K_PLUNGER, 0.4), (K_RAG, 0.9), (K_BROOM, 0.8), (K_RACCOON, 0.25), (K_CUST_ITEM_J, 0.3)]
JOB_AIM = [([h for kk, h in _AIM3 if kk == k] + [JOB_AIM_H[k]])[0] for k in range(200)]

# stations that are only targets while they need something (obj_pose != 0)
JOB_POSED = [1 if k in [K_TOILET, K_SINK_MIRROR, K_PAPER_DISP, K_COFFEE_POT, K_HOTDOG_ROLLER, K_CIG_RACK, K_ICE_CHEST]
             else 0 for k in range(200)]

# tools lying around: kind -> held name, fallback spot
JTOOL_K = [K_BROOM, K_SPRAY_BOTTLE, K_RAG, K_PLUNGER, K_WIND_BUCKET]
JTOOL_N = ["broom", "spray", "rag", "plunger", "squeegee"]
JTOOL_X = [29.3 * CELL, 23.5 * CELL, 23.5 * CELL, 28.4 * CELL, 12.75 * CELL + 0.45]
JTOOL_Y = [34.6 * CELL, 39.4 * CELL, 40.2 * CELL, 41.4 * CELL, 7 * CELL]
JTOOL_Z = [0, 0, 0, 0, 0.15]

# ---- spam calls -----------------------------------------------------------------------------
JCALL_KEY = ["warranty", "prank", "wrong", "survey", "oldman"]
JCALL_N = [3, 3, 3, 3, 4]

# ---- scratch cards --------------------------------------------------------------------------
JLOTTO_G = ["LUCKY 7s", "CASH BLAST", "WILD CHERRY"]
JNUMW = ["a", "an", "one", "two", "three", "four"]
JNUMV = [1, 1, 1, 2, 3, 4]

# ---- delivery -------------------------------------------------------------------------------
JDIR_MESS = [0, 1, 2, 4, 9, 0, 2]
JDIR_CTR = [JS_POT, JS_CIG, JS_ICE]
JDL_CAT = ["SNACKS", "DRINKS", "CIGS", "PAPER", "CLEANING", "RAY"]
JDL_SX = [6 * CELL, 9 * CELL, 12 * CELL, 15 * CELL, 18 * CELL]          # labeled back-room shelves
JDL_SY = 35 * CELL
JDL_FILL_C = [0, 1, 4]                                                     # store shelves filled from them
JDL_FX = [12 * CELL, 12 * CELL, 14 * CELL]
JDL_FY = [20 * CELL, 30 * CELL, 28 * CELL]
JDL_FZ = [1.0, 1.2, 1.0]
JPLY_X, JPLY_Y = 14 * CELL, 41.3 * CELL

# ---- misc -----------------------------------------------------------------------------------
JRC_X = [5 * CELL, 14 * CELL, 18 * CELL, 25 * CELL]
JRC_Y = [36 * CELL, 39.5 * CELL, 36.5 * CELL, 34.8 * CELL]
JBK_NAMES = ["STORE", "COOLERS", "SIGN", "PUMPS", "OFFICE", "BACK"]
JBILLS = [2000, 1000, 500, 100]
JBILL_TXT = ["$20", "$10", "$5", "$1"]
JCL_NAMES = ["Mop the floor", "Clean the restroom", "Empty the trash", "Shut off the pumps", "Lock the front door",
            "Count the drawer", "Flip the sign"]

# ---- checkout catalogue (CUSTOMERS' scanning POV) -------------------------------------------
_ITEMS = [("Coffee", 189, 0, 0, -1), ("Chips", 249, 1, 0, 0), ("Soda 20oz", 229, 1, 0, 1), ("Gum", 129, 1, 0, 0),
          ("Jerky", 699, 1, 0, 0), ("Candy bar", 159, 1, 0, 0), ("Energy drink", 349, 1, 0, 1),
          ("Motor oil", 899, 1, 0, -1), ("Water", 179, 1, 0, 1), ("Hot dog", 199, 0, 0, -1), ("Lighter", 249, 1, 0, 2),
          ("Aspirin", 599, 1, 0, 4), ("REDS", 1049, 1, 1, 2), ("GOLDS", 1049, 1, 1, 2), ("MENTHOL GREEN", 1099, 1, 1, 2),
          ("Pine Value", 749, 1, 1, 2), ("Lucky 7s", 200, 0, 1, -1), ("Cash Blast", 500, 0, 1, -1),
          ("Wild Cherry", 100, 0, 1, -1), ("Beer 6-pack", 999, 1, 1, 1), ("Bagged ice", 349, 0, 0, -1),
          ("Propane swap", 2499, 0, 0, -1), ("Toilet paper", 299, 1, 0, 3), ("Paper towels", 349, 1, 0, 3),
          ("Windshield fluid", 499, 1, 0, 4), ("Donut", 129, 0, 0, 0), ("Nachos", 299, 0, 0, -1)]
ITEM_NAME = [i[0] for i in _ITEMS]
ITEM_CENTS = [i[1] for i in _ITEMS]
ITEM_BARCODE = [i[2] for i in _ITEMS]      # 0 = type the price in
ITEM_AGE = [i[3] for i in _ITEMS]          # 1 = check ID
ITEM_SHELF = [i[4] for i in _ITEMS]        # JDL_CAT index it restocks from, -1 none


# ============================================================================== init
def jobs_init():
    global job_phone, job_call, job_call_seg, job_ring_t, job_call_idle, job_calls, job_call_next
    global job_dir_t, job_hold_t, job_dirt, job_hd_t, job_hd_burnt, job_cleaned, job_pov, job_clip
    global job_kj, job_ku, job_kd, job_pu, job_pd, job_todo_t, job_rr_gross, job_pumps_off, job_bonus
    global job_lr_obj, job_lr_on, job_lr_t, job_lr_g, job_pay, job_pay_st, job_pay_void, job_payouts
    global job_sc_win, job_sc_ray, job_sc_x, job_sc_y, job_sc_done, job_sc_t, job_ray_card, job_sel
    global job_dl, job_dcat, job_rc, job_rc_n, job_rc_run, job_rc_i, job_rc_t, job_win_broken
    global job_flood_t, job_flood_trip, job_dw_c, job_fx, job_fy, job_fyaw, job_fpitch, job_sign, job_cue
    global job_lotto, job_panel, job_rr_can, job_simkey, job_mx, job_my
    job_simkey = ""
    job_mx = 0
    job_my = 0
    job_phone = 0
    job_call = 0
    job_call_seg = 0
    job_ring_t = 0
    job_call_idle = 0
    job_calls = 0
    job_call_next = 0
    job_dir_t = 45
    job_hold_t = 0
    job_dirt = 0
    job_hd_t = 0
    job_hd_burnt = 0
    job_cleaned = 0
    job_pov = 0
    job_clip = 0
    job_kj = 1
    job_ku = 1
    job_kd = 1
    job_pu = 0
    job_pd = 0
    job_todo_t = 0
    job_rr_gross = 0
    job_pumps_off = 0
    job_bonus = 0
    job_lr_obj = -1
    job_lr_on = 0
    job_lr_t = 0
    job_lr_g = 0
    job_pay = 0
    job_pay_st = 0
    job_pay_void = 0
    job_payouts = 0
    job_sc_win = 0
    job_sc_ray = 0
    job_sc_x = 5
    job_sc_y = 2
    job_sc_done = 0
    job_sc_t = 0
    job_ray_card = 0
    job_sel = 0
    job_dl = 0
    job_dcat = -1
    job_rc_n = 0
    job_rc_run = 0
    job_rc_i = 0
    job_rc_t = 0
    job_win_broken = 0
    job_flood_t = 0
    job_flood_trip = 0
    job_dw_c = 0
    job_fx = 0
    job_fy = 0
    job_fyaw = 0
    job_fpitch = 0
    job_sign = -1
    job_cue = random.randint(0, 4)
    job_et = []
    job_en = []
    job_eo = []
    job_ex = []
    job_ey = []
    job_ez = []
    job_ed = []
    job_seen = [0] * 23
    job_cl = [0] * 7
    job_want = [0, 0, 0]
    job_have = [0, 0, 0]
    job_sc = [1] * 40
    job_bk = [1] * 6
    job_dw_n = [0, 0, 0, 0]
    job_dw_e = [0, 0, 0, 0]
    job_db = []
    job_dbc = []
    job_dbs = []
    job_fill = [0, 0, 0]
    job_todo = []
    for s in range(JN_ST):
        o = -1
        if JST_KIND[s] >= 0:
            o = jobs_find_obj(JST_KIND[s], JST_X[s], JST_Y[s], JST_Z[s], JST_YAW[s])
        job_et.append(JST_TYPE[s])
        job_en.append(0)
        job_eo.append(o)
        job_ex.append(JST_X[s])
        job_ey.append(JST_Y[s])
        job_ez.append(JST_Z[s])
        job_ed.append(-1)
    obj_hide[job_eo[JS_GRAF]] = 1
    for t in range(len(JTOOL_K)):
        jobs_find_obj(JTOOL_K[t], JTOOL_X[t], JTOOL_Y[t], JTOOL_Z[t], 90)
    job_lotto = jobs_find_obj(K_LOTTO_CASE, 37.3 * CELL, 19.2 * CELL, 0, 270)
    job_panel = jobs_find_obj(K_PUMP_PANEL, 42.2 * CELL, 19.2 * CELL, 0, 270)
    job_rr_can = spawn_obj(10, 23.6 * CELL, 36.6 * CELL, 90)        # restroom trash can (tasks' trash flow)
    job_rc = spawn_obj(K_RACCOON, JRC_X[0], JRC_Y[0], 0)
    obj_hide[job_rc] = 1


def jobs_find_obj(kind, x, y, z, yaw):
    """The placed object of this kind (models_place), else spawn our own."""
    for i in range(len(obj_k)):
        if obj_k[i] == kind:
            return i
    i = spawn_obj(kind, x, y, yaw)
    obj_z[i] = z
    return i


# ============================================================================== entries
def jobs_new(t, x, y):
    """Dynamic mess entry of type t at (x, y) -> j (reuses finished slots)."""
    j = -1
    for k in range(JN_ST, len(job_et)):
        if job_en[k] <= 0 and j < 0:
            j = k
    if j < 0:
        if len(job_et) >= JN_ST + 10:
            return -1
        job_et.append(t)
        job_en.append(0)
        job_eo.append(-1)
        job_ex.append(x)
        job_ey.append(y)
        job_ez.append(0)
        job_ed.append(-1)
        j = len(job_et) - 1
    job_et[j] = t
    job_ex[j] = x
    job_ey[j] = y
    job_eo[j] = -1
    if t < JN_MESS_T:
        if JB_MODEL[t] >= 0:
            job_eo[j] = spawn_obj(JB_MODEL[t], x, y, random.randint(0, 359))
            if JB_MODEL[t] == K_CUST_ITEM_J:
                obj_z[job_eo[j]] = -1.0             # counter-height model: on the floor (REALISM)
    jobs_activate(j, t)
    return j


def jobs_activate(j, t):
    if job_en[j] > 0:
        return
    job_et[j] = t
    job_en[j] = JB_HITS[t]
    if j < JN_ST and job_eo[j] >= 0:
        obj_pose[job_eo[j]] = 2 if t == 11 else 1
        obj_hide[job_eo[j]] = 0
    if JB_RGB[t] >= 0:
        job_ed[j] = add_decal(job_ex[j], job_ey[j], JB_R[t], JB_RGB[t], JOB_ALPHA)
        if t <= 1 or t == 3 or t == 5 or t == 22:
            phys_spread(job_ed[j], JB_R[t], 3.0 if t == 22 else 1.0, 0)     # liquids spread out
    if job_seen[t] == 0:
        job_seen[t] = 1
        if JB_LINE[t] != "":
            play_line(JB_LINE[t])
    if t < JN_MESS_T:
        story_event("mess", t)


def jobs_mess_spot(t):
    """Where a random mess of type t lands."""
    global job_mx, job_my
    job_mx = random.uniform(9, 27) * CELL
    job_my = (20.5 + 4 * random.randint(0, 2)) * CELL
    if abs(job_mx - SPOT_SPILL_X) < 2.5 and abs(job_my - SPOT_SPILL_Y) < 2.5:
        job_mx += 4.0             # keep clear of the story's soda spill (bots mop it by target)
    if t == 1:
        job_mx = random.uniform(5.5, 7) * CELL
        job_my = random.uniform(15.5, 18.5) * CELL
    if t == 2:
        job_mx = random.uniform(21.5, 25) * CELL
        job_my = random.uniform(15, 17) * CELL
    if t == 9:
        job_mx = random.uniform(8, 40) * CELL
        job_my = random.uniform(9, 11.5) * CELL


def jobs_spawn_mess(kind, x, y):
    return jobs_new(max(0, min(4, kind)), x, y)


def jobs_misplaced_item(x, y):
    return jobs_new(8, x, y)


def jobs_restroom_used():
    jobs_dirty_rr(random.randint(0, 5))


def jobs_dirty_rr(r):
    """0 toilet, 1 mirror, 2 paper, 3 graffiti, 4 clog, 5 someone pissed everywhere."""
    global job_sign
    if r == 4:
        jobs_activate(JS_TOILET, 11)
    elif r == 5:
        jobs_activate(JS_TOILET, 10)
        jobs_new(5, 25 * CELL, 39 * CELL)
        jobs_new(5, 26.5 * CELL, 41 * CELL)
        if job_sign < 0:
            job_sign = spawn_obj(K_WET_SIGN_J, 23.6 * CELL, 38 * CELL, 200)
            phys_unfold(job_sign)
    else:
        jobs_activate(r, JST_TYPE[r])


def jobs_tool_ok(t):
    tool = JB_TOOL[t]
    if tool == "spray":
        return 1 if held == "spray" or held == "rag" else 0
    if tool == "push":
        return 1 if held == "mop" or held == "squeegee" or held == "broom" else 0
    if tool == "mop" and held == "mop":
        return 1 if task_mop_wet > 0 and job_dirt < JOB_DIRT_MAX else 0
    return 1 if held == tool else 0


def jobs_hit(j):
    """One stroke / press on entry j with the right tool."""
    global task_mop_wet, job_dirt, job_hold_t, task_cool
    t = job_et[j]
    if JB_TOOL[t] == "mop":
        task_mop_wet -= 1
        job_dirt += 1
    job_en[j] -= 1
    job_hold_t = JOB_HOLD
    task_cool = 0.3
    task_act("stroke" if held != "" else "reach", 0.35)
    sfx(JB_SFX[t])
    if job_ed[j] >= 0:
        dec_a[job_ed[j]] = JOB_ALPHA * job_en[j] / JB_HITS[t]
    if j == JS_FLOOD:
        flood_set(job_en[j] * 7)
    if job_en[j] <= 0:
        jobs_done(j)


def jobs_done(j):
    global job_cleaned, job_hd_t, job_hd_burnt, job_sign, held
    t = job_et[j]
    job_en[j] = 0
    job_cleaned += 1
    if job_ed[j] >= 0:
        dec_a[job_ed[j]] = 0
        job_ed[j] = -1
    if job_eo[j] >= 0:
        if j >= JN_ST:
            free_obj(job_eo[j])
            job_eo[j] = -1
        else:
            obj_pose[job_eo[j]] = 0
            if j == JS_GRAF:
                obj_hide[job_eo[j]] = 1
    if JB_DOCK[t] > 0 and (t != 16 or job_hd_burnt == 1):
        money_add(-JB_DOCK[t], "docked: " + JB_NAME[t])
    if t == 16:
        job_hd_t = 0
        job_hd_burnt = 0
    if t == 21:
        held = ""
        story_event("window_fixed", 0)
        jobs_x_window(2)
        play_line("job_window_done")
    if t < JN_MESS_T or t == 20 or t == 22:
        story_event("mess_clean", t)
    if job_sign >= 0 and jobs_count_t(5) == 0:
        free_obj(job_sign)
        job_sign = -1
    if t >= 10 and t <= 14 or t == 5:
        if jobs_rr_dirty() == 0:
            story_event("restroom_clean", 0)
            play_line("job_rr_clean")


def jobs_count_t(t):
    n = 0
    for j in range(len(job_et)):
        if job_en[j] > 0 and job_et[j] == t:
            n += 1
    return n


def jobs_rr_dirty():
    n = 0
    for j in range(len(job_et)):
        if job_en[j] > 0 and (j <= JS_GRAF or job_et[j] == 5):
            n += 1
    if obj_pose[job_rr_can] == 1:
        n += 1
    return n


def jobs_floor_dirty():
    n = 0
    for j in range(JN_ST, len(job_et)):
        if job_en[j] > 0 and JB_TOOL[job_et[j]] != "":
            n += 1
    if task_spill_dec >= 0:
        if dec_a[task_spill_dec] > 0:
            n += 1
    return n + job_en[JS_FLOOD] + job_en[JS_RAIN]


# ============================================================================== targeting
def jobs_find_target(best):
    """Spot-type targets (messes without models, windows, flood, shelves...) -> best score."""
    global task_tk, task_to
    for j in range(len(job_et)):
        if job_en[j] > 0 and (job_eo[j] < 0 or j >= JN_ST):
            s = task_score(job_ex[j], job_ey[j], job_ez[j], TASK_SPILL_REACH if job_ez[j] == 0 else TASK_REACH)
            if s < best:
                best = s
                task_tk = JT + j
                task_to = -1
    if held == "dbox":
        for c in range(5):
            s = task_score(JDL_SX[c], JDL_SY, 1.0, TASK_REACH)
            if s < best:
                best = s
                task_tk = JT + 50 + c
                task_to = -1
        if job_dl == 2:
            for c in range(3):
                s = task_score(JDL_FX[c], JDL_FY[c], JDL_FZ[c], TASK_REACH)
                if s < best:
                    best = s
                    task_tk = JT + 60 + c
                    task_to = -1
    elif held == "" and job_dl == 2:
        for c in range(3):
            if job_fill[c] == 0:
                s = task_score(JDL_SX[JDL_FILL_C[c]], JDL_SY, 1.0, TASK_REACH)
                if s < best:
                    best = s
                    task_tk = JT + 50 + JDL_FILL_C[c]
                    task_to = -1
    if held == "" and job_en[JS_BOARD] > 0:
        s = task_score(JPLY_X, JPLY_Y, 0.6, TASK_REACH)
        if s < best:
            best = s
            task_tk = JT + 70
            task_to = -1
    return best


def jobs_entry_of(k, o):
    if k >= JT and k < JT + 50:
        return k - JT
    if o >= 0:
        if o in job_eo:
            return job_eo.index(o)
    return -1


def jobs_need_text(j):
    t = job_et[j]
    if jobs_tool_ok(t) == 1:
        v = JB_VERB[t]
        if t == 16 and job_hd_burnt == 1:
            v = "Toss the burnt dogs, load fresh"
        if JB_HITS[t] > 1:
            v = v + " (" + str(JB_HITS[t] - job_en[j]) + "/" + str(JB_HITS[t]) + ")"
        return "[E] " + v
    tool = JB_TOOL[t]
    if tool == "mop" and held == "mop":
        if job_dirt >= JOB_DIRT_MAX:
            return "Mop water's filthy - dump it at the utility sink"
        return "Mop's dry - dip it in the bucket"
    if tool == "":
        return JB_NAME[t] + " - free your hands"
    if tool == "push":
        tool = "mop"
    if tool == "plywood":
        return "Broken window - plywood and hammer are in the back room"
    return JB_NAME[t] + " - need the " + tool


def jobs_prompt(k, o):
    j = jobs_entry_of(k, o)
    if j >= 0:
        if job_en[j] > 0:
            return jobs_need_text(j)
        return ""
    if k >= JT + 50:
        c = k - JT - 50
        if k == JT + 70:
            return "[E] Take plywood + hammer"
        if c >= 10:
            return "[E] Fill the " + JDL_CAT[JDL_FILL_C[c - 10]] + " shelf" if job_dcat == JDL_FILL_C[c - 10] else "This shelf takes " + JDL_CAT[JDL_FILL_C[c - 10]]
        if held == "dbox":
            if job_dcat == c or job_dcat == 5:
                return "[E] Put the box on " + JDL_CAT[c]
            return "Shelf: " + JDL_CAT[c] + " (box says " + JDL_CAT[job_dcat] + ")"
        return "[E] Take a " + JDL_CAT[c] + " box to the store"
    if k == K_PHONE and job_phone > 0:
        return "[E] Answer the phone" if job_phone == 1 else "[E] Keep listening  [Q] Hang up"
    if k == K_BOX_J and o in job_db:
        return "[E] Pick up box: " + JDL_CAT[job_dbc[job_db.index(o)]] if held == "" else "Delivery box"
    if k == K_LOTTO_CASE:
        if job_pay > 0:
            if job_pay_st == 0:
                return "[E] Scan the winning ticket"
            return ("Ticket VOID!" if job_pay_void == 1 else "Valid: " + money_fmt(job_pay)) + "  [E] Pay out  [Q] Refuse"
        if job_lr_on == 1:
            return "[R] " + JLOTTO_G[job_lr_g] + "  [E] Tear one (" + str(job_have[0] + job_have[1] + job_have[2]) + "/" + str(job_want[0] + job_want[1] + job_want[2]) + ")"
        if held == "":
            return "[E] Buy yourself a scratch card ($2)"
        return "Scratch cards"
    if k == K_PUMP_PANEL:
        if job_pumps_off == 1:
            return "Pumps: all OFF"
        if act >= 2:
            return "[E] Shut off all pumps"
        if jobs_pump_call() >= 0:
            return "[E] Authorize pump " + str(jobs_pump_call() + 1)
        return "Pump console: pumps on"
    if k == K_RACCOON:
        return "[E] Shoo it out with the broom" if held == "broom" else "A raccoon! Get the broom"
    if k in JTOOL_K:
        return "[E] Pick up the " + JTOOL_N[JTOOL_K.index(k)] if held == "" else ""
    return ""


# ============================================================================== interact (E)
def jobs_interact(k, o):
    """1 if JOBS handled this E press (tasks calls it before the story)."""
    global job_phone, job_call_seg, job_call_idle, held, task_held_obj, job_dcat, job_dl, job_pay_st, job_pay
    global job_pumps_off, job_rc_run, job_lr_obj
    if job_phone > 0 and k == K_PHONE:
        if an_block_phone == 1:
            ui_notify("Only rain on the line.")
            return 1
        if job_phone == 1:
            job_phone = 2
            job_call_seg = 0
            sfx("phone_pickup")
        if line_busy() == 0 or job_call_seg == 0:
            job_call_seg += 1
            job_call_idle = 0
            if job_call_seg > JCALL_N[job_call]:
                jobs_call_end(1)
            else:
                play_line("job_call_" + JCALL_KEY[job_call] + "_" + str(job_call_seg))
        return 1
    if story_phone == 1:
        return 0                       # the story's ringing phone answers from anywhere close
    j = jobs_entry_of(k, o)
    if j >= 0:
        if job_en[j] > 0 and jobs_tool_ok(job_et[j]) == 1:
            jobs_hit(j)
            return 1
        return 1 if k >= JT or job_en[j] > 0 or j < JN_ST else 0
    if k == JT + 70:
        if held == "":
            held = "plywood"
            task_held_obj = -1
            sfx("box_pickup")
        return 1
    if k >= JT + 50:
        jobs_shelf(k - JT - 50)
        return 1
    if k == K_BOX_J and o in job_db:
        if held == "":
            b = job_db.index(o)
            job_dcat = job_dbc[b]
            task_pick(o, "dbox", "box_pickup")
            if job_dcat == 5:
                story_event("delivery_box", 0)
                play_line("job_box_ray")
        return 1
    if k == K_LOTTO_CASE:
        jobs_lotto_e()
        return 1
    if k == K_PUMP_PANEL:
        if act == 1 and jobs_pump_call() >= 0:
            pump_authorize(jobs_pump_call(), 0)
            sfx("pump_beep")
        if act >= 2 and job_pumps_off == 0:
            job_pumps_off = 1
            obj_pose[o] = 1
            pump_shutoff_all()
            sfx("breaker_clunk")
        return 1
    if k == K_RACCOON:
        if held == "broom" and job_rc_run == 0:
            job_rc_run = 1
            sfx("raccoon")
            task_act("stroke", 0.4)
            play_line("job_raccoon_shoo")
        return 1
    if k in JTOOL_K:
        if held == "":
            task_pick(o, JTOOL_N[JTOOL_K.index(k)], "pickup")
        return 1
    return 0


def jobs_pump_call():
    """First pump whose driver waits at the pump for authorization (TRAFFIC pump_state 1), or -1."""
    for i in range(4):
        if pump_state[i] == 1:
            return i
    return -1


def jobs_near(x, y, r):
    return 1 if (px - x) * (px - x) + (py - y) * (py - y) < r * r else 0


def jobs_shelf(c):
    """Back-room shelf c (0..4), store shelf 10..12."""
    global held, task_held_obj, job_dcat, job_dl
    if c >= 10:
        f = c - 10
        if held == "dbox" and job_dcat == JDL_FILL_C[f]:
            job_fill[f] = 1
            held = ""
            job_dcat = -1
            task_act("place", 0.4)
            sfx("shelf_place")
            if job_fill[0] + job_fill[1] + job_fill[2] == 3:
                job_dl = 3
                play_line("job_delivery_done")
        return
    if held == "dbox" and (job_dcat == c or job_dcat == 5):
        if task_held_obj >= 0:
            job_dbs[job_db.index(task_held_obj)] = 2
        held = ""
        task_held_obj = -1
        job_dcat = -1
        task_act("place", 0.4)
        sfx("box_drop")
        if not (0 in job_dbs) and not (1 in job_dbs) and job_dl == 1:
            job_dl = 2
            play_line("job_delivery_sorted")
    elif held == "" and job_dl == 2 and c in JDL_FILL_C:
        if job_fill[JDL_FILL_C.index(c)] == 0:
            held = "dbox"
            task_held_obj = -1
            job_dcat = c
            sfx("box_pickup")


def jobs_use():
    """R: mop strokes on job messes, cycle the scratch-card game at the lotto case."""
    global job_lr_g
    if task_tk == K_LOTTO_CASE and job_lr_on == 1:
        job_lr_g = (job_lr_g + 1) % 3
        sfx("ui_click")
        return 1
    if held == "mop":
        j = jobs_entry_of(task_tk, task_to)
        if j >= 0:
            if job_en[j] > 0 and jobs_tool_ok(job_et[j]) == 1:
                jobs_hit(j)
            elif job_en[j] > 0:
                ui_notify(jobs_need_text(j))
            return 1
    return 0


def jobs_q():
    """Q: hang up, refuse a winning ticket, put the scratch card away (POV handles its own)."""
    global job_pay, job_pay_st
    if job_phone == 2:
        jobs_call_end(0)
        return 1
    if task_tk == K_LOTTO_CASE and job_pay > 0 and job_pay_st == 1:
        job_pay = 0
        play_line("job_ticket_refuse")
        return 1
    if held == "plywood":
        return 1                   # don't drop the plywood in a void
    return 0


# ============================================================================== phone
def jobs_ring():
    global job_phone, job_ring_t, job_call, job_calls
    if job_phone == 0 and story_phone == 0 and job_calls < len(JCALL_KEY):
        job_phone = 1
        job_ring_t = 0
        job_call = (job_cue + job_calls) % len(JCALL_KEY)
        job_calls += 1
        sfx("phone_ring")


def jobs_call_end(full):
    global job_phone, tiredness
    if job_phone == 2:
        sfx("phone_hangup")
        story_event("spam_call", job_call)
        if full == 1:
            if job_call == 3:
                money_add(500, "survey gift card")
            if job_call == 4:
                tiredness = max(0, tiredness - 15)
        else:
            stop_lines()
    job_phone = 0


def jobs_phone_tick():
    global job_phone, job_ring_t, job_call_idle
    if job_phone == 1:
        job_ring_t += dt
        if story_phone != 0:
            job_phone = 0
        elif job_ring_t > 22:
            job_phone = 0
            story_event("missed_call", job_call)
            play_line("job_missed_call")
        elif job_ring_t % 3 < dt:
            sfx("phone_ring")
    elif job_phone == 2:
        if line_busy() == 0:
            job_call_idle += dt
        if job_call_idle > 10 or jobs_near(SPOT_PHONE_X, SPOT_PHONE_Y, 3) == 0:
            jobs_call_end(job_call_seg >= JCALL_N[job_call])


# ============================================================================== scratch cards
def jobs_lotto_request(obj, text):
    global job_lr_obj, job_lr_on, job_lr_t
    job_lr_obj = obj
    job_lr_on = 1
    job_lr_t = 30
    for g in range(3):
        job_want[g] = 0
        job_have[g] = 0
    w = ""
    p1 = ""
    p2 = ""
    for ch in text + " ":
        if ch == " " or ch == ",":
            if len(w) >= 4:
                g = -1
                if w[0] == "l" and w[1] == "u":
                    g = 0
                elif w[0] == "c" and w[1] == "a" and w[2] == "s":
                    g = 1
                elif w[0] == "c" and w[1] == "h":
                    g = 2
                if g >= 0:
                    n = p2 if g == 2 else p1
                    job_want[g] += JNUMV[JNUMW.index(n)] if n in JNUMW else 1
            if w != "":
                p2 = p1
                p1 = w
            w = ""
        else:
            w = w + ch
    if job_want[0] + job_want[1] + job_want[2] == 0:
        job_want[0] = 1
    play_line("job_lotto_request")


def jobs_lotto_cashout(obj, cents):
    global job_pay, job_pay_st, job_pay_void, job_payouts
    if job_pay == 0:
        job_pay = cents
        job_pay_st = 0
        job_pay_void = 1 if random.randint(1, 4) == 1 else 0
        job_payouts += 1
        play_line("job_first_winner")


def jobs_lotto_e():
    global job_pay, job_pay_st, job_lr_obj, job_lr_on, job_pov, job_sc_win, job_sc_ray, job_sc_done, job_ray_card
    global job_sc_x, job_sc_y
    if job_pay > 0:
        if job_pay_st == 0:
            job_pay_st = 1
            sfx("scanner_beep")
        else:
            sfx("register_drawer")
            if job_pay_void == 1:
                money_add(-job_pay, "paid a void ticket")
            job_pay = 0
        return
    if job_lr_on == 1:
        job_have[job_lr_g] += 1
        sfx("ticket_tear")
        phys_tear()
        task_act("reach", 0.3)
        if job_have[0] + job_have[1] + job_have[2] >= job_want[0] + job_want[1] + job_want[2]:
            ok = 1 if job_have[0] == job_want[0] and job_have[1] == job_want[1] and job_have[2] == job_want[2] else 0
            cust_lotto_result(job_lr_obj, ok)
            ui_notify("Cards handed over" if ok == 1 else "Wrong cards...")
            job_lr_on = 0
        return
    if held != "" or job_simkey != "":
        return                         # (bots never buy cards)
    if money_can_pay(200) == 0:
        ui_notify("Not even two bucks on me.")
        return
    money_add(-200, "bought")
    sfx("ticket_tear")
    phys_tear()
    job_sc_ray = 0
    r = random.randint(1, 100)
    job_sc_win = 0
    if r <= 22:
        job_sc_win = 200 * random.randint(1, 3)
    elif r <= 26:
        job_sc_win = 1000 * random.randint(1, 2)
    if act == 1 and clock >= 330 and job_ray_card == 0 and random.randint(1, 2) == 1:
        job_sc_ray = 1
        job_ray_card = 1
        job_sc_win = 0
    for c in range(40):
        job_sc[c] = 1
    job_sc_x = 5
    job_sc_y = 2
    job_sc_done = 0
    jobs_pov_open(1)


def jobs_checkout_done():
    """tasks calls this when a checkout finishes: sometimes the customer has a winner to cash."""
    if job_payouts < 3 and random.randint(1, 6) == 1:
        jobs_lotto_cashout(-1, 100 * random.randint(3, 20))


# ============================================================================== POVs
def jobs_pov_open(n):
    global job_pov, job_fx, job_fy, job_fyaw, job_fpitch, job_sel
    job_pov = n
    job_sel = 0
    job_fx = px
    job_fy = py
    job_fyaw = yaw
    job_fpitch = pitch


def jobs_breaker(o):
    """E at the breaker during a power cut: the switch panel (bots keep the instant reset)."""
    if job_simkey != "":
        return 0
    for s in range(6):
        job_bk[s] = 1
    job_bk[random.randint(0, 5)] = 0
    job_bk[random.randint(0, 5)] = 0
    job_bk[0] = 0
    jobs_pov_open(2)
    return 1


def jobs_drawer(o):
    """E at the register at close: count the drawer by denomination (bots keep the instant count)."""
    global job_dw_c
    if job_simkey != "":
        return 0
    job_dw_n[0] = random.randint(3, 9)
    job_dw_n[1] = random.randint(2, 8)
    job_dw_n[2] = random.randint(2, 9)
    job_dw_n[3] = random.randint(4, 14)
    for b in range(4):
        job_dw_e[b] = 0
    job_dw_c = random.randint(100, 900)
    obj_pose[o] = 1
    sfx("register_drawer")
    jobs_pov_open(3)
    return 1


def jobs_pov_tick():
    global px, py, yaw, pitch, cam_x, cam_y, cam_yaw, horizon, job_pov, job_sel, job_sc_x, job_sc_y
    global job_sc_done, job_sc_t, prompt, task_drawer_counted, noise
    px = job_fx
    py = job_fy
    yaw = job_fyaw
    pitch = job_fpitch
    cam_x = px
    cam_y = py
    cam_yaw = yaw
    horizon = -tand(pitch) * PROJ
    noise = 0
    if job_pov == 1:
        mx = (1 if key_pressed("right arrow") or key_pressed("d") else 0) - (1 if key_pressed("left arrow") or key_pressed("a") else 0)
        my = (1 if key_pressed("up arrow") or key_pressed("w") else 0) - (1 if key_pressed("down arrow") or key_pressed("s") else 0)
        job_sc_x = max(0, min(9.99, job_sc_x + mx * 7 * dt))
        job_sc_y = max(0, min(3.99, job_sc_y + my * 5 * dt))
        if task_ke == 1 and job_sc_done == 0:
            n = 0
            for c in range(40):
                if job_sc[c] == 1 and abs(c % 10 + 0.5 - job_sc_x) < 0.9 and abs(math.floor(c / 10) + 0.5 - job_sc_y) < 0.9:
                    job_sc[c] = 0
                n += job_sc[c]
            job_sc_t -= dt
            if job_sc_t <= 0:
                job_sc_t = 0.5
                sfx("scratch_off")
            if n <= 8:
                job_sc_done = 1
                if job_sc_win > 0:
                    sfx("win_ding")
        prompt = "Hold [E] + move to scratch   [Q] Put it away" if job_sc_done == 0 else (
            "[R] Turn it over   [Q] Put it away" if job_sc_ray == 1 else "[Q] Put it away")
        if task_pr == 1 and job_sc_done == 1 and job_sc_ray == 1:
            n = NOTE_IDS.index("job_note_ray_card")
            ui_show_note(NOTE_TITLE[n], NOTE_BODY[n])
            story_event("ray_card", 0)
        if task_pq == 1:
            if job_sc_done == 1 and job_sc_win > 0:
                money_add(job_sc_win, "scratch win")
            elif job_sc_done == 1:
                play_line("job_scratch_lose")
            job_pov = 0
    elif job_pov == 2:
        job_sel = (job_sel + task_pd - task_pa + 6) % 6
        prompt = "[A/D] Pick a switch   [E] Flip   [Q] Leave"
        if task_pe == 1:
            if job_bk[job_sel] == 0:
                job_bk[job_sel] = 1
                sfx("breaker_clunk")
            else:
                job_bk[job_sel] = 0
                job_bk[(job_sel + random.randint(1, 5)) % 6] = 0
                sfx("flicker")
                play_line("job_breaker_wrong")
            if not (0 in job_bk):
                job_pov = 0
                task_breaker_reset()
        if task_pq == 1:
            job_pov = 0
    elif job_pov == 3:
        job_sel = (job_sel + job_pd - job_pu + 4) % 4
        job_dw_e[job_sel] = max(0, job_dw_e[job_sel] + task_pd - task_pa)
        prompt = "[W/S] Row  [A/D] Count bills  [E] Done"
        if task_pe == 1:
            ok = 1
            for b in range(4):
                if job_dw_e[b] != job_dw_n[b]:
                    ok = 0
            if ok == 1:
                ui_notify("Drawer balances: " + money_fmt(jobs_dw_total(0)))
            else:
                money_add(-500, "drawer miscount")
                story_event("drawer_short", 500)
                play_line("job_drawer_wrong")
            obj_pose[task_o_register] = 0
            task_drawer_counted = 1
            task_check_lockup()
            job_pov = 0
        if task_pq == 1:
            obj_pose[task_o_register] = 0
            job_pov = 0


def jobs_dw_total(entered):
    t = job_dw_c
    for b in range(4):
        t += JBILLS[b] * (job_dw_e[b] if entered == 1 else job_dw_n[b])
    return t


# ============================================================================== per frame
def jobs_tick():
    """Start of tasks_update (after its key read). Returns 1 while a POV owns the input."""
    global job_kj, job_ku, job_kd, job_pu, job_pd, job_clip, job_hold_t, job_todo_t, job_lr_obj, job_lr_on, job_lr_t, job_simkey
    job_simkey = task_sim
    k = 1 if key_pressed("j") else 0
    if k == 1 and job_kj == 0:
        job_clip = 1 - job_clip
        sfx("clipboard")
    job_kj = k
    k = 1 if key_pressed("w") or key_pressed("up arrow") else 0
    job_pu = 1 if k == 1 and job_ku == 0 else 0
    job_ku = k
    k = 1 if key_pressed("s") or key_pressed("down arrow") else 0
    job_pd = 1 if k == 1 and job_kd == 0 else 0
    job_kd = k
    if job_hold_t > 0:
        job_hold_t -= dt
    if job_lr_on == 1:
        job_lr_t -= dt
        if job_lr_t <= 0:
            job_lr_on = 0
    jobs_phone_tick()
    jobs_closing()
    if act <= 2:
        jobs_director()
        jobs_world_tick()
    job_todo_t -= dt
    if job_todo_t <= 0:
        job_todo_t = 0.5
        jobs_build_todo()
    if job_pov > 0:
        jobs_pov_tick()
        return 1
    # holding E keeps working the same job
    if task_ke == 1 and task_pe == 0 and job_hold_t <= 0 and task_tk >= 0:
        j = jobs_entry_of(task_tk, task_to)
        if j >= 0:
            if job_en[j] > 0 and jobs_tool_ok(job_et[j]) == 1 and JB_TOOL[job_et[j]] != "":
                jobs_hit(j)
    return 0


def jobs_director():
    """Something to do every 20-40 s in acts 1-2 (within STORY's load budget)."""
    global job_dir_t, job_rc_n, job_rc_run, job_rc_i, job_win_broken, job_dl, job_hd_t, job_hd_burnt, job_call_next
    global job_bonus
    if task_done("clock_in") == 0:
        return
    # scheduled: delivery at 11 PM, the window around 11:45 PM, flood + closing in act 2
    if act == 1 and clock >= 300 and job_dl == 0:
        jobs_delivery_arrived()
    if act == 1 and clock >= 345 and job_win_broken == 0 and (director_can_spawn(3) == 1 or clock >= 365):
        jobs_window_break()
    if act == 2 and job_seen[20] == 0:
        jobs_activate(JS_FLOOD, 20)
        flood_set(job_en[JS_FLOOD] * 7)
    if task_done("coffee") == 1 and job_en[JS_HD] == 0:
        job_hd_t += dt
        if job_hd_t > 300 or job_seen[16] == 0:
            job_hd_burnt = 1 if job_seen[16] == 1 else 0
            jobs_activate(JS_HD, 16)
    job_dir_t -= dt
    if job_dir_t > 0 or task_done("coffee") == 0:
        return
    job_dir_t = random.uniform(20, 34) if act == 1 else random.uniform(30, 45)
    busy = 0
    for j in range(len(job_et)):
        if job_en[j] > 0:
            busy += 1
    if busy >= 5 or director_can_spawn(1) == 0:
        return
    e = random.randint(0, 9)
    if e <= 2:
        t = JDIR_MESS[random.randint(0, 6)]
        jobs_mess_spot(t)
        jobs_new(t, job_mx, job_my)
    elif e <= 4:
        jobs_dirty_rr(random.randint(0, 5))
    elif e == 5:
        jobs_counter_need(JDIR_CTR[random.randint(0, 2)])
    elif e == 6 and timer() > job_call_next and job_phone == 0:
        job_call_next = timer() + 120
        jobs_ring()
    elif e == 7 and act == 1 and clock >= 250 and job_rc_n < 2 and obj_hide[job_rc] == 1:
        job_rc_n += 1
        job_rc_run = 0
        job_rc_i = random.randint(0, 3)
        obj_x[job_rc] = JRC_X[job_rc_i]
        obj_y[job_rc] = JRC_Y[job_rc_i]
        obj_hide[job_rc] = 0
        sfx_at("raccoon_crash", obj_x[job_rc], obj_y[job_rc])
        play_line("job_first_raccoon")
    elif e == 8 and job_en[JS_WIN] + job_en[JS_WIN + 1] + job_en[JS_WIN + 2] == 0:
        for w in range(3):
            jobs_activate(JS_WIN + w, 19)
    elif e == 9:
        jobs_mess_spot(9)
        jobs_new(9, job_mx, job_my)


def jobs_counter_need(s):
    jobs_activate(s, JST_TYPE[s])


def jobs_world_tick():
    """Raccoon, growing water, hot dogs."""
    global job_rc_i, job_rc_t, job_rc_run, job_flood_t, job_flood_trip
    if obj_hide[job_rc] == 0:
        tx = SPOT_EXIT_X if job_rc_run == 1 else JRC_X[job_rc_i]
        ty = SPOT_EXIT_Y - 0.4 if job_rc_run == 1 else JRC_Y[job_rc_i]
        dx = tx - obj_x[job_rc]
        dy = ty - obj_y[job_rc]
        d = math.sqrt(dx * dx + dy * dy)
        sp = (2.6 if job_rc_run == 1 else 0.9) * dt
        if d > sp:
            obj_x[job_rc] += dx / d * sp
            obj_y[job_rc] += dy / d * sp
            obj_yaw[job_rc] = atan2d(dy, dx)
            obj_anim[job_rc] = sind(timer() * 900)
        elif job_rc_run == 1:
            obj_hide[job_rc] = 1
        else:
            job_rc_i = (job_rc_i + random.randint(1, 3)) % 4
        job_rc_t += dt
        if job_rc_t > 22 and job_rc_run == 0:
            job_rc_t = 0
            sfx_at("raccoon_crash", obj_x[job_rc], obj_y[job_rc])
            jobs_new(7, obj_x[job_rc], obj_y[job_rc])
    # water: the flood (act 2) and rain through the broken window grow until handled
    job_flood_t += dt
    if job_flood_t > 12:
        job_flood_t = 0.01
        if job_en[JS_FLOOD] > 0 and job_en[JS_FLOOD] < 14:
            job_en[JS_FLOOD] += 1
            flood_set(job_en[JS_FLOOD] * 7)
        if job_en[JS_RAIN] > 0 and job_en[JS_BOARD] > 0 and job_en[JS_RAIN] < 10:
            job_en[JS_RAIN] += 1
            phys_resize(job_ed[JS_RAIN], JB_R[22] * (0.6 + job_en[JS_RAIN] * 0.2), 11.5)   # grows with the rain
            dec_a[job_ed[JS_RAIN]] = JOB_ALPHA
        if job_en[JS_FLOOD] >= 14 and job_flood_trip == 0:
            job_flood_trip = 1
            story_flicker(3.0)
            play_line("job_flood_trip")


def job_delivery_arrived():
    jobs_delivery_arrived()          # TRAFFIC's name


def jobs_delivery_arrived():
    global job_dl
    if job_dl > 0:
        return
    job_dl = 1
    play_line("job_delivery_driver")
    for c in range(6):
        o = spawn_obj(K_BOX_J, (4.5 + (c % 2) * 0.75) * CELL, (39.5 + math.floor(c / 2) * 0.9) * CELL, c * 37)
        job_db.append(o)
        job_dbc.append(c)
        job_dbs.append(0)
        phys_delivery(o, c)                 # REALISM: set down and stacked one by one


def jobs_window_break():
    global job_win_broken
    if job_win_broken == 1:
        return
    job_win_broken = 1
    story_event("window_broken", 0)
    sfx("glass_break")
    jobs_x_window(1)
    jobs_new(6, 8 * CELL, 14.9 * CELL)
    jobs_activate(JS_RAIN, 22)
    jobs_activate(JS_BOARD, 21)


def jobs_x_window(state):
    """WORLD's broken-window state (0 ok, 1 broken, 2 boarded) for the pane at cell (8, 13)."""
    window_set_state(13 * MAP_W + 8, state)


def jobs_closing():
    global job_bonus
    if act != 2 and not (act == 3 and job_bonus == 0):
        return
    n = 0
    for i in range(7):
        d = jobs_cl_done(i)
        if d == 1 and job_cl[i] == 0:
            story_event("closing_item", i)
            sfx("clipboard")
        job_cl[i] = d
        n += d
    if act == 3 and job_bonus == 0:
        job_bonus = 1
        if n >= 7:
            money_add(1500, "clean store bonus")
        elif n >= 5:
            money_add(500, "store bonus")


def jobs_cl_done(i):
    if i == 0:
        return 1 if jobs_floor_dirty() == 0 else 0
    if i == 1:
        return 1 if jobs_rr_dirty() == 0 else 0
    if i == 2:
        return task_done("trash")
    if i == 3:
        return job_pumps_off
    if i == 4:
        return task_door_locked
    if i == 5:
        return task_drawer_counted
    return task_sign_closed


def jobs_build_todo():
    global job_rr_gross
    job_todo.clear()
    job_rr_gross = jobs_rr_dirty()
    if job_phone == 1:
        job_todo.append("Phone ringing")
    if job_lr_on == 1:
        job_todo.append("Scratch cards for a customer")
    if job_pay > 0:
        job_todo.append("Winning ticket to cash (lotto case)")
    if job_dl == 1:
        job_todo.append("Sort the delivery onto the back shelves")
    if job_dl == 2:
        job_todo.append("Fill store shelves from the delivery")
    if obj_hide[job_rc] == 0:
        job_todo.append("Raccoon in the stock room")
    for j in range(len(job_et)):
        if job_en[j] > 0 and len(job_todo) < 9:
            if not (JB_NAME[job_et[j]] in job_todo):
                job_todo.append(JB_NAME[job_et[j]])
    if act == 2:
        for i in range(7):
            if job_cl[i] == 0 and len(job_todo) < 12:
                job_todo.append("CLOSE: " + JCL_NAMES[i])


# ============================================================================== drawing
def jobs_draw():
    """After render_world (game.py). HUD top 3, clipboard, POV overlays."""
    if game_state != "playing":
        return
    if job_pov == 1:
        jobs_draw_card()
    elif job_pov == 2:
        jobs_draw_breaker()
    elif job_pov == 3:
        jobs_draw_drawer()
    elif job_clip == 1:
        ui_rect(-120, 150, 120, -110, 0x6A4A2A)
        ui_rect(-110, 140, 110, -100, 0xF0EAD8)
        draw_text_center("TONIGHT", 0, 124, 2, 0x202020)
        y = 100
        for i in range(len(job_todo)):
            draw_text("- " + job_todo[i], -100, y, 1, 0x302010)
            y -= 14
        if len(job_todo) == 0:
            draw_text("Nothing right now. Breathe.", -100, y, 1, 0x605040)
        draw_text("[J] close", -100, -90, 1, 0x806040)
    elif len(job_todo) > 0:
        y = 120
        for i in range(min(3, len(job_todo))):
            draw_text_shadow("- " + job_todo[i], -228, y, 1, UI_AMBER, 0x000000)
            y -= 12


def jobs_draw_card():
    ui_overlay(0x90000000)
    ui_rect(-118, 70, 118, -70, 0xE04030 if job_sc_ray == 0 else 0xD0B020)
    draw_text_center(JLOTTO_G[0] if job_sc_ray == 0 else "LUCKY 7s", 0, 52, 2, 0xFFFFFF)
    if job_sc_done == 1 or job_sc_win > 0:
        t = "$2 $5 $10" if job_sc_win == 0 else money_fmt(job_sc_win) + "  " + money_fmt(job_sc_win) + "  " + money_fmt(job_sc_win)
        draw_text_center(t, 0, -4, 2, 0x202020)
    pen_set_color(0xB8B8C0)
    pen_set_size(19)
    for c in range(40):
        if job_sc[c] == 1:
            go_to_xy(-90 + (c % 10) * 20, -30 + math.floor(c / 10) * 20)
            pen_down()
            pen_up()
    pen_set_color(0x806020)
    pen_set_size(10)
    go_to_xy(-100 + job_sc_x * 20, -40 + job_sc_y * 20)
    pen_down()
    pen_up()
    if job_sc_done == 1:
        draw_text_center("WIN " + money_fmt(job_sc_win) + "!" if job_sc_win > 0 else "NO WIN", 0, -60, 2, 0xFFFFFF)


def jobs_draw_breaker():
    ui_overlay(0x90000000)
    ui_rect(-150, 80, 150, -60, 0x6A7078)
    draw_text_center("BREAKER PANEL", 0, 62, 2, 0xF0F0F0)
    for s in range(6):
        x = -125 + s * 50
        ui_rect(x - 2, 40, x + 42, -20, 0xFFC060 if s == job_sel else 0x30343A)
        ui_rect(x + 12, 34 if job_bk[s] == 1 else 8, x + 28, 6 if job_bk[s] == 1 else -14, 0x40C060 if job_bk[s] == 1 else 0xD04030)
        draw_text_center(JBK_NAMES[s], x + 20, -34, 1, 0xF0F0F0)


def jobs_draw_drawer():
    ui_overlay(0x90000000)
    ui_rect(-170, 100, 170, -80, 0x2A2A30)
    draw_text_center("COUNT THE DRAWER", 0, 82, 2, 0xF0F0F0)
    for b in range(4):
        y = 52 - b * 30
        draw_text(JBILL_TXT[b], -160, y, 2, 0xFFC060 if b == job_sel else 0xC0C0C0)
        for n in range(job_dw_n[b]):
            ui_rect(-110 + n * 12, y + 8, -80 + n * 12, y - 8, 0x7AA070 if n % 2 == 0 else 0x6A9060)
        draw_text("x " + str(job_dw_e[b]), 110, y, 2, 0xFFFFFF)
    draw_text("coins " + money_fmt(job_dw_c), -160, -70, 1, 0xC0C0C0)
    draw_text("COUNT " + money_fmt(jobs_dw_total(1)), 40, -70, 1, 0xFFFFFF)
