"""Interaction and jobs (agent F). See DESIGN.md sections 4-6.

Controls handled here: E interact, Q drop / put down, R or left click use the
held item / attack, F flashlight (act 3). Space is jump (player.py).

Targeting: every frame `task_find_target()` picks the object or named spot
nearest to the view center within reach (angle to yaw/pitch + distance, with a
wall check) and sets `task_tk` (target kind) / `task_to` (object id or -1) and
the global `prompt`.

Target kinds: object kinds with KIND_USE[k] == 1 (kinds3.py); 200+ = extra spots
other modules add with `task_add_spot(x, y, z, label)`; 300+ = spots (TS_*); 400+ = jobs.py
entries. Every E press also sets task_e_kind / task_e_obj (-1 if none) for later modules
(ANOMALY reads them for kinds 160-176 and may override `prompt` after tasks_update).
Before any of our own E handling we call `story_on_interact(kind, obj)`; if it
returns 1 the story handled it (phone, notes, the front door during the shift).

Public API
  tasks_init(), tasks_update(), task_done(name) -> 1/0
  task_spawn_spill(x, y)          make the soda spill (decal) appear
  task_add_spot(x, y, z, label)   extra interactable spot -> kind id (200+)
  task_spawn_photo()              put Danny's photo on the back-room shelf
Globals (owner: tasks): held, prompt, tiredness, health, flashlight_on,
  task_restock_fill (0..6), task_debug, task_cctv_on, task_cctv_cam,
  task_flash_batt (0..100), task_checkout_on, task_checkout_items,
  task_checkout_total, task_has_flashlight, task_tk, task_to, task_sim
"""

from world import *
from kinds3 import *
from jobs import *            # round 3 jobs (JOBS)
from physics import *         # REALISM: drops, spills, wet sign

# --- tuning ------------------------------------------------------------------------
TASK_REACH = 1.6
TASK_SPILL_REACH = 2.1          # the mop is long
TASK_HIT_REACH = 1.2
TASK_BREW_TIME = 4.0
TASK_SIPS = 3
TASK_SIP_REST = 15              # tiredness per sip
TASK_TIRED_RATE = 0.035         # tiredness per second (20 -> 100 in ~38 min without coffee; round 3 night is ~80 min)
TASK_ADRENALINE = 0.35          # act 3 with Ray inside: wide awake (tiredness per second, down)
TASK_BOX_ITEMS = 6
TASK_DIPS_PER_FILL = 3
TASK_STROKES_PER_DIP = 4
TASK_STROKE_CLEAN = 11          # spill opacity removed per wet stroke
TASK_SPILL_ALPHA = 90
TASK_SPILL_CLOCK = 999999       # disabled by the integrator: the story triggers the spill (task_spawn_spill)
TASK_FLASH_DRAIN = 0.4          # battery % per second
TASK_BREAKER_TIME = 90          # seconds of power after a reset (story may cut it again)
TASK_CCTV_PITCH = -24
SOIL_RGB = 0x5A2E14             # soda
STREAK_RGB = 0x8C9CA4           # wet streaks
N_STREAKS = 8

# spot kinds
TS_SINK = 300                   # spot kinds live above the object kinds (0..199) and extra spots (200+)
TS_DOOR = 301                   # 301..305 = door 0..4
TS_SHELF = 306
TS_MOPRACK = 307
TS_SPILL = 308
TS_EXTRA = 200

# kinds (DESIGN 5)
K_CUSTOMER, K_RAY, K_BODY, K_COP = 0, 1, 2, 3
K_MOP, K_BUCKET, K_COFFEE_MACHINE, K_CUP, K_REGISTER, K_BOX, K_TRASHCAN = 4, 5, 6, 7, 8, 9, 10
K_PUMP, K_MONITOR, K_PHONE, K_CAR, K_BAG, K_DUMPSTER, K_PHOTO = 11, 12, 13, 14, 15, 16, 17
K_PUNCH_CLOCK, K_BREAKER, K_SIGN = 18, 19, 20

# aim height (m above obj_z) per kind 4..20
TASK_KIND_H = [0.9, 0.4, 0.3, 0.06, 0.2, 0.15, 0.6, 1.2, 0.2, 0.05, 0.8, 0.3, 1.0, 0.1, 0.15, 0.3, 0.15]

# doors used with set_door(id, open): 0 front, 1 sales floor -> back room, 2 office,
# 3 restroom, 4 back exit (world.py DOOR_ID / DOOR_X / DOOR_Y: centre of each door's cells).
TASK_DOOR_X = DOOR_X
TASK_DOOR_Y = DOOR_Y
TASK_DOOR_NAMES = ["front door", "door", "office door", "restroom door", "back exit"]
DOOR_FRONT, DOOR_BACK, DOOR_OFFICE, DOOR_RESTROOM, DOOR_EXIT = 0, 1, 2, 3, 4

TASK_NAMES = ["clock_in", "coffee", "restock", "mop", "checkout", "trash", "lock_up", "breaker"]

TASK_ITEM_NAMES = ["Coffee", "Chips", "Soda 20oz", "Gum", "Jerky", "Candy bar", "Energy drink",
                   "Motor oil", "Water", "Hot dog", "Lighter", "Aspirin", "Cigarettes", "Lottery"]
TASK_ITEM_CENTS = [189, 249, 229, 129, 699, 159, 349, 899, 179, 199, 249, 599, 1049, 200]

# viewmodel kinds (3D agent's VM_MODELS from 60, models_vm.py; switch to its named
# constants once they exist). -1 = no hands on screen.
TVM_REACH, TVM_MOP, TVM_CUP, TVM_BOX, TVM_BAG, TVM_FLASH, TVM_PHOTO, TVM_BUCKET, TVM_FIST = 60, 61, 62, 63, 64, 65, 66, 67, 68
TASK_VM_HELD = ["mop", "cup", "box", "bag", "flashlight", "photo", "bucket", "spray", "rag", "plunger", "card",
                "broom", "dbox", "plywood", "squeegee"]
TASK_VM_KIND = [TVM_MOP, TVM_CUP, TVM_BOX, TVM_BAG, TVM_FLASH, TVM_PHOTO, TVM_BUCKET, K_VM_SPRAY, K_VM_RAG, K_VM_PLUNGER,
                K_VM_CARD, K_VM_BROOM, TVM_BOX, K_VM_BOARD, K_VM_SQUEEGEE]
TASK_VM_SLIDE = 4.0             # show/hide speed (1/s): ~0.25 s raise / lower
TASK_VM_DROP = 0.45             # meters below the frame when hidden

# K_WET_SIGN from models_env.py (MODELS.md); -1 until it lands
TASK_WET_SIGN_KIND = 34
TASK_SODA_CUP_KIND = 58          # K_SODA_CUP (models_env): the cup that spilled         # K_WET_SIGN (models_env.py)

CCTV_NAMES = ["PUMPS", "SALES FLOOR", "BACK ROOM", "ALLEY"]


def tasks_init():
    global held, prompt, tiredness, health, flashlight_on, task_debug, task_sim
    global task_tk, task_to, task_held_obj, task_act_t, task_cool, task_restock_fill
    global task_act_len, task_act_kind, task_vm_cur, task_vm_show, task_wet_sign, task_spill_cup
    global task_rig_carry, task_rig_yv, task_rig_lyaw, task_rig_lat, task_rig_par, task_rig_sk
    global vm_kind, vm_fwd, vm_left, vm_up, vm_yaw, vm_pitch
    global task_cup_obj, task_cup_sips, task_brew_t, task_brew_cup, task_cup_ready
    global task_bucket_water, task_mop_wet, task_spill_dec, task_spill_x, task_spill_y, task_streak_i
    global task_bags_dumped, task_co_state, task_co_npc, task_co_n, task_co_scanned, task_co_cents, task_co_t
    global task_checkout_on, task_checkout_items, task_checkout_total, task_checkouts
    global task_sign_closed, task_door_locked, task_drawer_counted, task_count_t
    global task_flash_batt, task_has_flashlight, task_power_t, task_cctv_on, task_cctv_cam
    global task_cv_px, task_cv_py, task_cv_yaw, task_cv_pitch, task_photo_obj, task_mop_back
    global task_ke, task_kq, task_kr, task_kf, task_ka, task_kd, task_kx
    global task_o_register, task_o_coffee, task_o_cups, task_o_mop, task_o_bucket, task_o_monitor
    global task_o_phone, task_o_punch, task_o_breaker, task_o_sign, task_o_dumpster, task_o_can1, task_o_can2
    global task_e_kind, task_e_obj
    held = ""
    prompt = ""
    tiredness = 20
    health = 100
    flashlight_on = 0
    task_debug = ""
    task_sim = ""
    task_tk = -1
    task_to = -1
    task_held_obj = -1
    task_act_t = 0
    task_act_len = 1
    task_act_kind = ""
    task_cool = 0
    task_vm_cur = -1
    task_vm_show = 0
    task_rig_carry = 0
    task_rig_yv = 0
    task_rig_lyaw = 0
    task_rig_lat = 0
    task_rig_par = 1
    task_rig_sk = 0
    task_wet_sign = -1
    task_spill_cup = -1
    vm_kind = -1
    vm_fwd = 0
    vm_left = 0
    vm_up = 0
    vm_yaw = 0
    vm_pitch = 0
    task_restock_fill = 0
    task_cup_obj = -1
    task_cup_sips = 0
    task_brew_t = 0
    task_brew_cup = -1
    task_cup_ready = 0
    task_bucket_water = 0
    task_mop_wet = 0
    task_spill_dec = -1
    task_spill_x = SPOT_SPILL_X
    task_spill_y = SPOT_SPILL_Y
    task_streak_i = 0
    task_bags_dumped = 0
    task_co_state = 0
    task_co_npc = -1
    task_co_n = 0
    task_co_scanned = 0
    task_co_cents = 0
    task_co_t = 0
    task_checkout_on = 0
    task_checkout_items = ""
    task_checkout_total = ""
    task_checkouts = 0
    task_sign_closed = 0
    task_door_locked = 0
    task_drawer_counted = 0
    task_count_t = 0
    task_flash_batt = 100
    task_has_flashlight = 0
    task_power_t = 0
    task_cctv_on = 0
    task_cctv_cam = 0
    task_cv_px = 0
    task_cv_py = 0
    task_cv_yaw = 0
    task_cv_pitch = 0
    task_photo_obj = -1
    task_mop_back = 1
    task_ke = 1             # treat keys as held at start so nothing fires on frame 1
    task_kq = 1
    task_kr = 1
    task_kf = 1
    task_ka = 1
    task_kd = 1
    task_kx = 1
    task_flags = [0] * len(TASK_NAMES)
    task_boxes = []
    task_box_n = []
    task_bags = []
    task_co_list = []
    task_streaks = []
    task_xs_x = []
    task_xs_y = []
    task_xs_z = []
    task_xs_label = []
    # --- props at their spots ---
    task_o_register = task_spawn(K_REGISTER, SPOT_REGISTER_X, SPOT_REGISTER_Y, SPOT_REGISTER_Z, 270)
    task_o_phone = task_spawn(K_PHONE, SPOT_PHONE_X, SPOT_PHONE_Y, SPOT_PHONE_Z, 270)
    task_o_coffee = task_spawn(K_COFFEE_MACHINE, SPOT_COFFEE_X, SPOT_COFFEE_Y, SPOT_COFFEE_Z, 0)
    task_o_cups = task_spawn(K_CUP, SPOT_CUPS_X, SPOT_CUPS_Y, SPOT_COFFEE_Z, 0)
    obj_pose[task_o_cups] = 1
    task_o_mop = task_spawn(K_MOP, SPOT_MOP_X, SPOT_MOP_Y, 0, 90)
    # east of the mop, against the north wall: west of the mop it would close the gap
    # between the stock shelving and the sink corner (the only way through the back room)
    task_o_bucket = task_spawn(K_BUCKET, SPOT_MOP_X + 0.85, SPOT_MOP_Y - 0.1, 0, 90)
    obj_c1[task_o_bucket] = 4
    for b in range(3):
        o = task_spawn(K_BOX, SPOT_PALLET_X - 0.25 + b * 0.25, SPOT_PALLET_Y - 0.2 + (b % 2) * 0.35,
                       task_floor_z(SPOT_PALLET_X, SPOT_PALLET_Y), b * 25)
        task_boxes.append(o)
        task_box_n.append(TASK_BOX_ITEMS)
    task_o_can1 = task_spawn(K_TRASHCAN, SPOT_TRASH_FRONT_X, SPOT_TRASH_FRONT_Y, 0, 90)
    obj_pose[task_o_can1] = 1
    task_o_can2 = task_spawn(K_TRASHCAN, SPOT_TRASH_COUNTER_X, SPOT_TRASH_COUNTER_Y, 0, 90)
    obj_pose[task_o_can2] = 1
    for p in range(len(PUMP_X)):
        task_spawn(K_PUMP, PUMP_X[p], PUMP_Y[p], 0.15, 90)
    task_o_monitor = task_spawn(K_MONITOR, SPOT_CCTV_X, SPOT_CCTV_Y, SPOT_CCTV_Z, 90)
    task_o_punch = task_spawn(K_PUNCH_CLOCK, SPOT_PUNCH_X, SPOT_PUNCH_Y, SPOT_PUNCH_Z - 0.15, 0)
    task_o_breaker = task_spawn(K_BREAKER, SPOT_BREAKER_X, SPOT_BREAKER_Y, SPOT_BREAKER_Z - 0.3, 180)
    task_o_sign = task_spawn(K_SIGN, SPOT_SIGN_X, SPOT_SIGN_Y, 1.5, 270)
    task_o_dumpster = task_spawn(K_DUMPSTER, SPOT_DUMPSTER_X, SPOT_DUMPSTER_Y, 0, 270)
    task_e_kind = -1
    task_e_obj = -1
    jobs_init()


def task_spawn(kind, x, y, z, yaw):
    i = spawn_obj(kind, x, y, yaw)
    obj_z[i] = z
    return i


def task_floor_z(x, y):
    """Top of whatever stands at (x, y): floor 0, counter 1.0, pallet ... (<= 1.3 m)."""
    gx = math.floor(x / CELL)
    gy = math.floor(y / CELL)
    if gx < 0 or gy < 0 or gx >= MAP_W or gy >= MAP_H:
        return 0
    lo = LO[gy * MAP_W + gx]
    if lo > 1.3:
        return 0
    return lo


def task_done(name):
    if name in TASK_NAMES:
        return task_flags[TASK_NAMES.index(name)]
    return 0


def task_finish(name):
    if task_flags[TASK_NAMES.index(name)] == 0:
        task_flags[TASK_NAMES.index(name)] = 1
        ui_notify("Done: " + name)


def task_add_spot(x, y, z, label):
    task_xs_x.append(x)
    task_xs_y.append(y)
    task_xs_z.append(z)
    task_xs_label.append(label)
    return TS_EXTRA + len(task_xs_x) - 1


def task_spawn_spill(x, y):
    global task_spill_dec, task_spill_x, task_spill_y, task_wet_sign, task_spill_cup
    if task_spill_dec >= 0:
        dec_a[task_spill_dec] = TASK_SPILL_ALPHA
        dec_r[task_spill_dec] = 0.6
        return
    task_spill_x = x
    task_spill_y = y
    task_spill_dec = add_decal(x, y, 0.6, SOIL_RGB, TASK_SPILL_ALPHA)
    phys_spread(task_spill_dec, 0.6, 1.1, 0.4)          # REALISM: the cup lands, then it spreads
    if TASK_WET_SIGN_KIND >= 0 and task_wet_sign == -1:
        task_wet_sign = task_spawn(TASK_WET_SIGN_KIND, x + 0.9, y + 0.45, 0, 200)   # (in the aisle, not in the shelf)
        phys_unfold(task_wet_sign)
    if task_spill_cup == -1:
        task_spill_cup = task_spawn(TASK_SODA_CUP_KIND, x - 0.35, y + 0.2, 0, 30)
        phys_knock(task_spill_cup, 1.15, 0, -0.5, 0.35, 0)


def task_spawn_photo():
    global task_photo_obj
    if task_photo_obj == -1:
        task_photo_obj = task_spawn(K_PHOTO, SPOT_PHOTO_X, SPOT_PHOTO_Y, SPOT_PHOTO_Z, 0)


def task_show_checkout(items_text, total_text):
    """Checkout list for the UI. INTEGRATOR: add `ui_show_checkout(items_text, total_text)`
    here once ui.py has it (ui is imported before tasks, so no fallback stub here)."""
    global task_checkout_items, task_checkout_total
    task_checkout_items = items_text
    task_checkout_total = total_text
    ui_show_checkout(items_text, total_text)


def task_money(cents):
    c = cents % 100
    return "$" + str(math.floor(cents / 100)) + ("." if c >= 10 else ".0") + str(c)


# --- input ------------------------------------------------------------------------------

def task_read_keys():
    """Edge-triggered keys: sets task_pe/task_pq/task_pr/task_pf/task_pa/task_pd/task_px to 1 on the frame a key goes down."""
    global task_ke, task_kq, task_kr, task_kf, task_ka, task_kd, task_kx
    global task_pe, task_pq, task_pr, task_pf, task_pa, task_pd, task_px
    k = 1 if key_pressed("e") or task_sim == "e" else 0
    task_pe = 1 if k == 1 and task_ke == 0 else 0
    task_ke = k
    k = 1 if key_pressed("q") or task_sim == "q" else 0
    task_pq = 1 if k == 1 and task_kq == 0 else 0
    task_kq = k
    k = 1 if key_pressed("r") or mouse_down() or task_sim == "r" else 0
    task_pr = 1 if k == 1 and task_kr == 0 else 0
    task_kr = k
    k = 1 if key_pressed("f") or task_sim == "f" else 0
    task_pf = 1 if k == 1 and task_kf == 0 else 0
    task_kf = k
    k = 1 if key_pressed("a") or key_pressed("left arrow") or task_sim == "a" else 0
    task_pa = 1 if k == 1 and task_ka == 0 else 0
    task_ka = k
    k = 1 if key_pressed("d") or key_pressed("right arrow") or task_sim == "d" else 0
    task_pd = 1 if k == 1 and task_kd == 0 else 0
    task_kd = k
    k = 1 if key_pressed("escape") or task_sim == "x" else 0
    task_px = 1 if k == 1 and task_kx == 0 else 0
    task_kx = k


# --- targeting ------------------------------------------------------------------------

def task_score(x, y, z, reach):
    """Score of a target point (lower = better), or 9999 if out of reach / view / behind a wall."""
    dx = x - px
    dy = y - py
    d = math.sqrt(dx * dx + dy * dy)
    if d > reach:
        return 9999
    ang = (atan2d(dy, dx) - yaw + 540) % 360 - 180
    tol = 8 + atand(0.3 / max(d, 0.2))
    if abs(ang) > tol:
        return 9999
    v = atan2d(z - pz, d) - pitch
    if abs(v) > 30 + tol:
        return 9999
    # walls between us and the target (full-height cells only)
    if d > 0.5:
        for s in range(1, 4):
            gx = math.floor((px + dx * s / 4) / CELL)
            gy = math.floor((py + dy * s / 4) / CELL)
            if LO[gy * MAP_W + gx] > 2.4:
                return 9999
    return abs(ang) + abs(v) * 0.4 + d * 6


def task_find_target():
    global task_tk, task_to
    best = 9999
    task_tk = -1
    task_to = -1
    for i in range(len(obj_k)):
        k = obj_k[i]
        # only usable kinds (kinds3 KIND_USE): env decor and customer builds are not targets
        if k >= 0 and k <= K3_LAST and obj_hide[i] == 0 and i != task_brew_cup:
            s = 9999
            if KIND_USE[k] == 1 and k != K_MOP_SINK:
                if JOB_POSED[k] == 0 or obj_pose[i] != 0:     # stations only while they need something
                    s = task_score(obj_x[i], obj_y[i], obj_z[i] + JOB_AIM[k], TASK_REACH)
            if s < best:
                best = s
                task_tk = k
                task_to = i
    s = task_score(SPOT_SINK_X, SPOT_SINK_Y, 0.9, TASK_REACH)
    if s < best:
        best = s
        task_tk = TS_SINK
        task_to = -1
    for dd in range(len(TASK_DOOR_X)):
        s = task_score(TASK_DOOR_X[dd], TASK_DOOR_Y[dd], 1.2, TASK_REACH) + 4
        if s < best:
            best = s
            task_tk = TS_DOOR + dd
            task_to = -1
    s = task_score(SPOT_RESTOCK_X, SPOT_RESTOCK_Y, SPOT_RESTOCK_Z, TASK_REACH)
    if s < best:
        best = s
        task_tk = TS_SHELF
        task_to = -1
    if held == "mop" and task_mop_back == 0:
        s = task_score(SPOT_MOP_X, SPOT_MOP_Y, 0.8, TASK_REACH)
        if s < best:
            best = s
            task_tk = TS_MOPRACK
            task_to = -1
    if task_spill_dec >= 0:
        if dec_a[task_spill_dec] > 0:
            s = task_score(task_spill_x, task_spill_y, 0, TASK_SPILL_REACH)
            if held == "mop" and task_mop_wet > 0:
                s = s * 0.5         # while mopping (wet mop), the spill wins over things around it
            if s < best:
                best = s
                task_tk = TS_SPILL
                task_to = -1
    for j in range(len(task_xs_x)):
        s = task_score(task_xs_x[j], task_xs_y[j], task_xs_z[j], TASK_REACH)
        if s < best:
            best = s
            task_tk = TS_EXTRA + j
            task_to = -1
    best = jobs_find_target(best)


def task_near_clerk():
    dx = px - SPOT_CLERK_X
    dy = py - SPOT_CLERK_Y
    return 1 if dx * dx + dy * dy < 1.0 else 0


def task_prompt_for(k, o):
    """Prompt text for target kind k / object o given what we hold."""
    jp = jobs_prompt(k, o)
    if jp != "":
        return jp
    if k == K_MOP:
        return "[E] Pick up mop" if held == "" else "Hands full  [Q] put down"
    if k == K_BUCKET:
        if held == "mop":
            if task_bucket_water > 0:
                return "[E] Dip the mop" + (" (it's wet)" if task_mop_wet > 0 else "")
            return "Bucket is empty - fill it at the sink"
        if held == "":
            return "[E] Pick up bucket" + (" (water)" if task_bucket_water > 0 else " (empty)")
        return "Mop bucket"
    if k == K_COFFEE_MACHINE:
        if task_brew_t > 0:
            return "Brewing... " + str(math.ceil(task_brew_t))
        if task_cup_ready == 1:
            return "[E] Take your coffee" if held == "" else "Coffee's ready - free your hands"
        if held == "cup":
            if task_cup_sips == 0:
                return "[E] Put the cup under the machine"
            return "[R] Drink"
        return "Coffee machine - grab a cup first"
    if k == K_CUP:
        if obj_pose[o] == 1:
            if held == "":
                return "[E] Take a cup"
            return "Cups"
        return "[E] Pick up cup" if held == "" else "Cup"
    if k == K_REGISTER:
        return task_register_prompt()
    if k == K_BOX:
        return "[E] Pick up stock box" if held == "" else "Stock box"
    if k == K_TRASHCAN:
        if obj_pose[o] == 1:
            return "[E] Take out the trash bag" if held == "" else "Trash can"
        return "Trash can (empty)"
    if k == K_MONITOR:
        return "[E] Watch the cameras"
    if k == K_PHONE:
        return "[E] Phone"
    if k == K_BAG:
        return "[E] Pick up trash bag" if held == "" else "Trash bag"
    if k == K_DUMPSTER:
        if held == "bag":
            return "[E] Throw the bag in"
        return "Dumpster"
    if k == K_PHOTO:
        return "[E] Take the photo" if held == "" else "A framed photo"
    if k == K_PUNCH_CLOCK:
        if task_done("clock_in") == 0:
            return "[E] Clock in"
        return "Punch clock - you're clocked in"
    if k == K_BREAKER:
        if power_on == 0 or light_level >= 2:
            return "[E] Reset the breaker"
        return "Breaker panel"
    if k == K_SIGN:
        if obj_pose[o] == 1:
            return "Sign: CLOSED"
        if act >= 2:
            return "[E] Flip the sign to CLOSED"
        return "Sign: OPEN"
    if k == TS_SINK:
        if held == "bucket":
            if job_dirt > 0:
                return "[E] Dump the dirty water and refill"
            if task_bucket_water < TASK_DIPS_PER_FILL:
                return "[E] Fill the bucket"
            return "Bucket is full"
        return "Utility sink"
    if k >= TS_DOOR and k < TS_DOOR + 5:
        dd = k - TS_DOOR
        if dd == DOOR_FRONT and act >= 2:
            if task_door_locked == 1:
                return "Front door: locked"
            return "[E] Lock the front door"
        if door_open[dd] == 1:
            return "[E] Close " + TASK_DOOR_NAMES[dd]
        return "[E] Open " + TASK_DOOR_NAMES[dd]
    if k == TS_SHELF:
        if task_restock_fill >= TASK_BOX_ITEMS:
            return "Shelf is stocked"
        if held == "box":
            return "[E] Stock the shelf (" + str(task_restock_fill) + "/6)"
        return "Empty shelf slot - bring a stock box"
    if k == TS_MOPRACK:
        return "[E] Put the mop back"
    if k == TS_SPILL:
        if held == "mop":
            if task_mop_wet > 0:
                return "[R] Mop the spill"
            if task_bucket_water > 0 and obj_hide[task_o_bucket] == 0:
                if (obj_x[task_o_bucket] - px) ** 2 + (obj_y[task_o_bucket] - py) ** 2 < (TASK_REACH + 0.4) ** 2:
                    return "[E] Dip the mop in the bucket"
            return "The mop is dry - dip it in the bucket"
        return "Sticky soda spill - get the mop and bucket"
    if k >= TS_EXTRA and k < TS_SINK:
        return task_xs_label[k - TS_EXTRA]
    return ""


def task_register_prompt():
    if task_co_state == 1:
        return "[R] Scan item " + str(task_co_scanned + 1) + "/" + str(task_co_n)
    if task_co_state == 2:
        return "[E] Take payment " + task_money(task_co_cents)
    if task_co_state == 3:
        return "Drawer open..."
    if task_count_t > 0:
        return "Counting the drawer..."
    if npc_waiting_at_register() >= 0:
        if task_near_clerk() == 1:
            return "[E] Ring up customer"
        return "Customer waiting - go behind the counter"
    if act >= 2 and task_drawer_counted == 0:
        if task_near_clerk() == 1:
            return "[E] Count the drawer"
        return "Register - go behind the counter"
    return "Register"


# --- interact (E) ---------------------------------------------------------------

def task_pick(o, what, sound):
    global held, task_held_obj, task_act_t
    held = what
    task_held_obj = o
    if o >= 0:
        obj_hide[o] = 1
    task_act_t = 0
    sfx(sound)


def task_act(kind, length):
    """Start a short hand animation (viewmodel): reach, punch, stroke, drink, dip, place."""
    global task_act_t, task_act_len, task_act_kind
    task_act_kind = kind
    task_act_t = length
    task_act_len = length


def task_interact(k, o):
    global held, task_held_obj, task_cup_obj, task_cup_sips, task_brew_t, task_brew_cup, task_cup_ready
    global task_bucket_water, task_mop_wet, task_restock_fill, task_bags_dumped, task_act_t
    global task_sign_closed, task_door_locked, task_mop_back
    global task_e_kind, task_e_obj, job_dirt
    task_e_kind = k
    task_e_obj = o
    if jobs_interact(k, o) == 1:
        return
    sk = k
    if k == TS_DOOR + DOOR_FRONT:
        sk = "front_door"
    if story_on_interact(sk, o) == 1:
        return
    if k == K_MOP:
        if held == "":
            task_pick(o, "mop", "pickup")
            task_mop_back = 0
    elif k == K_BUCKET:
        if held == "mop":
            if task_bucket_water > 0:
                task_bucket_water -= 1
                task_mop_wet = TASK_STROKES_PER_DIP
                task_act("dip", 0.45)
                sfx("mop_dip")
                if task_bucket_water == 0:
                    obj_c1[o] = 4
        elif held == "":
            task_pick(o, "bucket", "pickup")
    elif k == K_COFFEE_MACHINE and an_block_coffee == 1:
        ui_notify("The machine pours black water.")
    elif k == K_COFFEE_MACHINE:
        if task_cup_ready == 1 and held == "" and task_brew_t <= 0:
            task_pick(task_brew_cup, "cup", "pickup")
            task_cup_obj = task_brew_cup
            task_brew_cup = -1
            task_cup_ready = 0
            task_cup_sips = TASK_SIPS
        elif held == "cup" and task_cup_sips == 0 and task_brew_t <= 0 and task_cup_ready == 0:
            # place the cup on the drip plate
            task_brew_cup = task_held_obj
            obj_x[task_brew_cup] = SPOT_COFFEE_X + 0.1 * cosd(obj_yaw[o])
            obj_y[task_brew_cup] = SPOT_COFFEE_Y + 0.1 * sind(obj_yaw[o])
            obj_z[task_brew_cup] = SPOT_COFFEE_Z + 0.03
            obj_hide[task_brew_cup] = 0
            held = ""
            task_held_obj = -1
            task_brew_t = TASK_BREW_TIME
            sfx("coffee_brew")
    elif k == K_CUP:
        if held == "":
            if obj_pose[o] == 1:
                if task_cup_obj >= 0 and task_cup_obj != task_brew_cup:
                    free_obj(task_cup_obj)      # only one loose cup at a time
                task_cup_obj = task_spawn(K_CUP, obj_x[o], obj_y[o], obj_z[o], 0)
                task_cup_sips = 0
                task_pick(task_cup_obj, "cup", "pickup")
            else:
                task_pick(o, "cup", "pickup")
    elif k == K_REGISTER and an_block_register == 1 and task_co_state == 0:
        ui_notify("The register just prints 2:14.")      # ANOMALY: dead register / shaking hands
    elif k == K_REGISTER:
        task_register_interact(o)
    elif k == K_BOX:
        if held == "":
            task_pick(o, "box", "box_pickup")
    elif k == K_TRASHCAN:
        if held == "" and obj_pose[o] == 1:
            obj_pose[o] = 0
            b = task_spawn(K_BAG, obj_x[o], obj_y[o], 0, 0)
            task_bags.append(b)
            task_pick(b, "bag", "bag_rustle")
    elif k == K_MONITOR:
        task_cctv_enter()
    elif k == K_PHONE:
        ui_notify("Nobody on the line.")
    elif k == K_BAG:
        if held == "":
            task_pick(o, "bag", "bag_rustle")
    elif k == K_DUMPSTER:
        if held == "bag":
            free_obj(task_held_obj)
            held = ""
            task_held_obj = -1
            task_bags_dumped += 1
            sfx("dumpster_lid")
            if task_bags_dumped >= 2:
                task_finish("trash")
    elif k == K_PHOTO:
        if held == "":
            task_pick(o, "photo", "pickup")
    elif k == K_PUNCH_CLOCK:
        if task_done("clock_in") == 0:
            sfx("punch_clock")
            task_finish("clock_in")
    elif k == K_BREAKER:
        if power_on == 0 or light_level >= 2:
            if jobs_breaker(o) == 0:
                task_breaker_reset()
    elif k == K_SIGN:
        if act >= 2 and obj_pose[o] == 0:
            obj_pose[o] = 1
            task_sign_closed = 1
            sfx("sign_flip")
            task_check_lockup()
    elif k == TS_SINK:
        if held == "bucket" and (task_bucket_water < TASK_DIPS_PER_FILL or job_dirt > 0):
            if job_dirt > 0:
                sfx("mop_slosh")
            job_dirt = 0
            task_bucket_water = TASK_DIPS_PER_FILL
            obj_c1[task_held_obj] = 0
            task_act("dip", 0.6)
            sfx("bucket_fill")
    elif k >= TS_DOOR and k < TS_DOOR + 5:
        task_door_interact(k - TS_DOOR)
    elif k == TS_SHELF:
        if held == "box" and task_restock_fill < TASK_BOX_ITEMS:
            task_stock_item()
    elif k == TS_SPILL:
        # dry mop aimed at the spill with the bucket right there: dip it (no fiddly re-aiming)
        if held == "mop" and task_mop_wet <= 0 and task_bucket_water > 0 and obj_hide[task_o_bucket] == 0:
            if (obj_x[task_o_bucket] - px) ** 2 + (obj_y[task_o_bucket] - py) ** 2 < (TASK_REACH + 0.4) ** 2:
                task_interact(K_BUCKET, task_o_bucket)
    elif k == TS_MOPRACK:
        if held == "mop":
            obj_x[task_held_obj] = SPOT_MOP_X
            obj_y[task_held_obj] = SPOT_MOP_Y
            obj_z[task_held_obj] = 0
            obj_hide[task_held_obj] = 0
            held = ""
            task_held_obj = -1
            task_mop_back = 1
            sfx("drop")


def task_door_interact(dd):
    global task_door_locked
    if dd == DOOR_FRONT and act >= 2:
        if task_door_locked == 0:
            set_door(DOOR_FRONT, 0)
            task_door_locked = 1
            sfx("door_lock")
            task_check_lockup()
        return
    if door_open[dd] == 1:
        set_door(dd, 0)
        sfx("door_close")
    else:
        set_door(dd, 1)
        sfx("door_open")


def task_stock_item():
    global task_restock_fill, held, task_held_obj, task_act_t
    bi = task_boxes.index(task_held_obj)
    task_box_n[bi] -= 1
    task_restock_fill += 1
    task_act("place", 0.3)
    sfx("shelf_place")
    if task_restock_fill >= TASK_BOX_ITEMS:
        task_finish("restock")
    if task_box_n[bi] <= 0:
        # empty box: flatten it and toss it
        free_obj(task_held_obj)
        task_boxes[bi] = -1
        held = ""
        task_held_obj = -1


def task_check_lockup():
    if task_sign_closed == 1 and task_door_locked == 1 and task_drawer_counted == 1:
        task_finish("lock_up")


def task_breaker_reset():
    global task_power_t
    task_power_t = TASK_BREAKER_TIME
    sfx("breaker")
    story_power_restored()          # story owns power_on / light_level
    task_finish("breaker")


# --- checkout -------------------------------------------------------------------

def task_register_interact(o):
    global task_co_state, task_co_npc, task_co_n, task_co_scanned, task_co_cents, task_co_t
    global task_checkout_on, task_count_t
    if task_co_state == 0:
        co_who = npc_waiting_at_register()
        if co_who >= 0 and task_near_clerk() == 1:
            task_co_npc = co_who
            task_co_n = random.randint(1, 4)
            task_co_scanned = 0
            task_co_cents = 0
            task_co_list.clear()
            for j in range(task_co_n):
                task_co_list.append(random.randint(0, len(TASK_ITEM_NAMES) - 1))
            task_co_state = 1
            task_checkout_on = 1
            task_show_checkout("", "$0.00")
        elif co_who < 0 and act >= 2 and task_drawer_counted == 0 and task_near_clerk() == 1 and task_count_t <= 0:
            if jobs_drawer(o) == 1:
                return
            task_count_t = 3
            obj_pose[o] = 1
            sfx("register_drawer")
    elif task_co_state == 2:
        task_co_state = 3
        task_co_t = 1.0
        obj_pose[o] = 1
        sfx("register_drawer")


def task_scan_item():
    global task_co_scanned, task_co_cents, task_co_state, task_act_t
    it = task_co_list[task_co_scanned]
    task_co_cents += TASK_ITEM_CENTS[it]
    task_co_scanned += 1
    task_act("place", 0.2)
    sfx("scanner_beep")
    text = ""
    for j in range(task_co_scanned):
        text = text + TASK_ITEM_NAMES[task_co_list[j]] + "  " + task_money(TASK_ITEM_CENTS[task_co_list[j]]) + "\n"
    task_show_checkout(text, "TOTAL " + task_money(task_co_cents))
    if task_co_scanned >= task_co_n:
        task_co_state = 2


def task_checkout_update():
    global task_co_state, task_co_t, task_checkout_on, task_checkouts, task_count_t, task_drawer_counted
    if task_co_state == 3:
        task_co_t -= dt
        if task_co_t <= 0:
            obj_pose[task_o_register] = 0
            npc_checkout_done(task_co_npc)
            task_checkouts += 1
            jobs_checkout_done()
            task_co_state = 0
            task_checkout_on = 0
            ui_hide_checkout()
            task_show_checkout("", "")
            task_finish("checkout")
    elif task_co_state > 0:
        # customer gave up / left: cancel
        if npc_waiting_at_register() != task_co_npc:
            task_co_state = 0
            task_checkout_on = 0
            ui_hide_checkout()
            task_show_checkout("", "")
    if task_count_t > 0:
        task_count_t -= dt
        if task_count_t <= 0:
            obj_pose[task_o_register] = 0
            task_drawer_counted = 1
            ui_notify("Drawer: $412.35 - matches the tape")
            task_check_lockup()


# --- use (R / click) ------------------------------------------------------------

def task_use():
    global task_cup_sips, tiredness, task_act_t, task_cool
    if jobs_use() == 1:
        return
    if task_co_state == 1 and task_near_clerk() == 1:
        task_scan_item()
        task_cool = 0.25
        return
    if task_co_state >= 2 and task_near_clerk() == 1:
        return                      # don't swing at the customer while taking payment
    if held == "cup":
        if task_cup_sips > 0:
            task_cup_sips -= 1
            tiredness = max(0, tiredness - TASK_SIP_REST)
            task_act("drink", 0.9)
            task_cool = 0.8
            sfx("sip")
            if task_cup_sips == 0:
                task_finish("coffee")
        else:
            ui_notify("The cup is empty.")
        return
    if held == "mop":
        if task_tk == TS_SPILL:
            task_mop_stroke()
            return
        task_attack(15, "mop")
        return
    if held == "":
        task_attack(20 if flashlight_on == 1 else 10, "fist")
        return
    if held == "flashlight":
        task_attack(20, "fist")


def task_mop_stroke():
    global task_mop_wet, task_act_t, task_cool, task_streak_i
    task_act("stroke", 0.45)
    task_cool = 0.45
    sfx("mop_stroke")
    if task_mop_wet <= 0:
        ui_notify("The mop is dry.")
        return
    task_mop_wet -= 1
    a = dec_a[task_spill_dec] - TASK_STROKE_CLEAN
    phys_resize(task_spill_dec, dec_r[task_spill_dec] * 0.9, 0.35)    # REALISM: the stroke pushes it in
    # a faint wet streak where the mop went
    sx = task_spill_x + random.uniform(-0.5, 0.5)
    sy = task_spill_y + random.uniform(-0.5, 0.5)
    if len(task_streaks) < N_STREAKS:
        task_streaks.append(add_decal(sx, sy, random.uniform(0.2, 0.35), STREAK_RGB, 30))
    else:
        sd = task_streaks[task_streak_i % N_STREAKS]
        dec_x[sd] = sx
        dec_y[sd] = sy
        dec_a[sd] = 30
        task_streak_i += 1
    if a <= 0:
        a = 0
        task_finish("mop")
    dec_a[task_spill_dec] = a


def task_attack(damage, how):
    global task_act_t, task_cool, noise
    task_act("stroke" if how == "mop" else "punch", 0.35)
    task_cool = 0.5
    noise = max(noise, 30)
    best = -1
    bd = TASK_HIT_REACH + 0.3
    for i in range(len(obj_k)):
        k = obj_k[i]
        if (k == K_CUSTOMER or k == K_RAY or k == K_COP or (k >= 21 and k <= 24) or (k >= 140 and k <= 146)) and obj_hide[i] == 0 and obj_pose[i] != 1:   # customer builds + personalities
            dx = obj_x[i] - px
            dy = obj_y[i] - py
            d = math.sqrt(dx * dx + dy * dy)
            if d < bd:
                ang = (atan2d(dy, dx) - yaw + 540) % 360 - 180
                if abs(ang) < 35:
                    bd = d
                    best = i
    if best >= 0:
        sfx("punch_hit")
        npc_hit(best, damage)
    else:
        sfx("swing")


# --- drop (Q) -----------------------------------------------------------------------

def task_drop():
    global held, task_held_obj, noise
    if held == "" or held == "flashlight":
        return
    o = task_held_obj
    if o >= 0:
        dx = px + cosd(yaw) * 0.6
        dy = py + sind(yaw) * 0.6
        if walkable(dx, dy, 0.12) == 0 and task_floor_z(dx, dy) == 0:
            dx = px + cosd(yaw) * 0.3
            dy = py + sind(yaw) * 0.3
            if walkable(dx, dy, 0.08) == 0 and task_floor_z(dx, dy) == 0:
                dx = px             # facing a shelf/wall: put it down at your feet (never lose the bucket)
                dy = py
        obj_x[o] = dx
        obj_y[o] = dy
        obj_yaw[o] = yaw + 90
        # REALISM: set down from hand height (a short drop + bump), the bucket slides a little
        sv = 0.75 if obj_k[o] == K_BUCKET else 0.15
        phys_drop(o, task_floor_z(dx, dy) + 0.3, task_floor_z(dx, dy), cosd(yaw) * sv, sind(yaw) * sv)
    held = ""
    task_held_obj = -1
    noise = max(noise, 20)
    sfx("drop")


# --- CCTV (owned by ANOMALY: the camera code lives in cctv.py) ----------------------

def task_cctv_enter():
    cctv_enter()


def task_cctv_update():
    """Runs after player_update: freeze the player and override the camera (cctv.py)."""
    cctv_update()


# --- per frame -----------------------------------------------------------------------

def tasks_update():
    global prompt, tiredness, task_act_t, task_cool, task_brew_t, task_cup_ready
    global flashlight_on, task_flash_batt, task_power_t, task_debug, task_sim, task_e_kind, task_e_obj
    task_read_keys()
    task_e_kind = -1
    task_e_obj = -1
    if jobs_tick() == 1:            # a jobs POV (scratch card, breaker, drawer) owns the input
        task_sim = ""
        task_vm_hide()
        return
    task_sim = ""
    if task_cctv_on == 1:
        task_cctv_update()
        task_debug = "cctv cam " + str(task_cctv_cam)
        task_vm_hide()
        return
    if act >= 3 and npc_ray_mode != "off":
        tiredness = max(0, tiredness - TASK_ADRENALINE * dt)
    else:
        tiredness = min(100, tiredness + TASK_TIRED_RATE * dt)
    if task_act_t > 0:
        task_act_t -= dt
    if task_cool > 0:
        task_cool -= dt
    # coffee brewing
    if task_brew_t > 0:
        task_brew_t -= dt
        if task_brew_t <= 0:
            task_cup_ready = 1
            sfx("coffee_done")
    # automatic spill if the story hasn't made one
    if task_spill_dec == -1 and act == 1 and clock >= TASK_SPILL_CLOCK:
        task_spawn_spill(SPOT_SPILL_X, SPOT_SPILL_Y)
    # wet streaks dry up
    for j in range(len(task_streaks)):
        sd = task_streaks[j]
        if dec_a[sd] > 0:
            dec_a[sd] = max(0, dec_a[sd] - dt * 1.5)
    # act 3: flashlight (the story puts Danny's photo out when the power fails)
    if task_pf == 1 and (act >= 3 or task_has_flashlight == 1):
        if flashlight_on == 1:
            flashlight_on = 0
            sfx("flashlight_off")
        elif task_flash_batt > 0:
            flashlight_on = 1
            sfx("flashlight_on")
    if flashlight_on == 1:
        task_flash_batt -= TASK_FLASH_DRAIN * dt
        if task_flash_batt <= 0:
            task_flash_batt = 0
            flashlight_on = 0
            sfx("flashlight_off")
    if task_power_t > 0:
        task_power_t -= dt
    task_checkout_update()
    # a locked front door that a leaving customer pushed open swings shut again behind them
    if task_door_locked == 1 and door_open[DOOR_FRONT] == 1:
        if npc_people_near(TASK_DOOR_X[DOOR_FRONT], TASK_DOOR_Y[DOOR_FRONT], 1.6) == 0:
            set_door(DOOR_FRONT, 0)
    # target + prompt
    pick_center(TASK_REACH + 0.4)   # keeps pick_* fresh for story (notes, radio)
    task_find_target()
    prompt = story_prompt()
    if prompt == "":
        if task_tk >= 0:
            prompt = task_prompt_for(task_tk, task_to)
        elif held != "" and held != "flashlight":
            prompt = "[Q] Put down"
    if task_pe == 1:
        if task_tk >= 0:
            was = held
            task_act_t = 0
            task_interact(task_tk, task_to)
            if task_act_t <= 0 and held == "" and was == "" and task_cctv_on == 0:
                task_act("reach", 0.35)
        else:
            story_on_interact(-1, -1)
    elif task_pq == 1:
        if jobs_q() == 0:
            task_drop()
    if task_pr == 1 and task_cool <= 0:
        task_use()
    task_viewmodel()
    task_debug = "held=" + held + " tk=" + str(task_tk) + " to=" + str(task_to) + " tired=" + str(round(tiredness)) \
        + " cup=" + str(task_cup_sips) + " brew=" + str(round(task_brew_t, 1)) + " water=" + str(task_bucket_water) \
        + " wet=" + str(task_mop_wet) + " fill=" + str(task_restock_fill) + " bags=" + str(task_bags_dumped) \
        + " co=" + str(task_co_state) + " flags=" + str(task_flags[0]) + str(task_flags[1]) + str(task_flags[2]) \
        + str(task_flags[3]) + str(task_flags[4]) + str(task_flags[5]) + str(task_flags[6]) + str(task_flags[7])




# --- viewmodel (3D hands, drawn by the renderer) -----------------------------------

def task_vm_hide():
    global vm_kind, task_vm_cur, task_vm_show
    vm_kind = -1
    task_vm_cur = -1
    task_vm_show = 0


def task_streak_at(x, y, r):
    """A faint wet streak decal (ring of N_STREAKS that dry up in tasks_update)."""
    global task_streak_i
    if len(task_streaks) < N_STREAKS:
        task_streaks.append(add_decal(x, y, r, STREAK_RGB, 30))
    else:
        sd = task_streaks[task_streak_i % N_STREAKS]
        dec_x[sd] = x
        dec_y[sd] = y
        dec_r[sd] = r
        dec_a[sd] = 30
        task_streak_i += 1


def ease01(p):
    return (1 - cosd(max(0, min(1, p)) * 180)) / 2


def task_viewmodel():
    """Held item / hands (DESIGN viewmodel rule). Fills the engine rig list in the BODY frame
    (f forward, l left, u up from the eye, along the body yaw, no pitch): the renderer draws it
    with the normal camera, so looking up or down shows a real held object. Hands are only on
    screen while carrying something, for a quick reach on E and for punches; they rise from
    below the frame (~0.25 s) and drop away. Mop / broom: two fists on a pole whose head lies
    flat on the floor (task_rig_pole); the rest are one model + offsets (task_rig_hand)."""
    global vm_kind, vm_fwd, vm_left, vm_up, vm_yaw, vm_pitch, vm_sh, fl_ox, task_vm_cur, task_vm_show
    global task_rig_carry, task_rig_yv, task_rig_lyaw, task_rig_lat, task_rig_par, task_rig_sk
    want = -1
    if held != "":
        if held in TASK_VM_HELD:
            want = TASK_VM_KIND[TASK_VM_HELD.index(held)]
            if want >= N_KINDS:
                want = -1
            elif MODEL_COUNT[want] == 0:
                want = -1                   # no viewmodel built yet
    elif flashlight_on == 1:
        want = TVM_FLASH
    p = 0
    if task_act_t > 0:
        p = 1 - task_act_t / task_act_len       # 0 -> 1 over the action
        if task_act_t > task_rig_lat + 0.0001:
            task_rig_par = -task_rig_par        # alternate stroke direction
            task_rig_sk = 0
    task_rig_lat = task_act_t
    arc = sind(p * 180)                         # 0 -> 1 -> 0
    vm_fwd = 0
    vm_left = 0
    vm_up = 0
    vm_yaw = 0
    vm_pitch = 0
    pose = 0
    rig_clear()
    if want == -1 and task_act_t > 0 and (task_act_kind == "reach" or task_act_kind == "punch"):
        # empty hand: rise from below, touch / thrust, drop out of view
        task_vm_cur = TVM_FIST if task_act_kind == "punch" else TVM_REACH
        task_vm_show = arc
        if task_act_kind == "punch":
            vm_fwd = sind(min(1, p * 1.6) * 180) * 0.32
            vm_left = 0.06 * arc
            vm_yaw = -8 * arc
        else:
            vm_fwd = arc * 0.22
            vm_left = arc * 0.08
            vm_pitch = 10 * arc
    else:
        if want != task_vm_cur:
            task_vm_show = max(0, task_vm_show - TASK_VM_SLIDE * dt)
            if task_vm_show <= 0:
                task_vm_cur = want
        elif want != -1:
            task_vm_show = min(1, task_vm_show + TASK_VM_SLIDE * dt)
    # turning lag (the held thing trails a fast turn a little) and the carry pose when running
    yv = ((yaw - task_rig_lyaw + 540) % 360 - 180) / max(0.01, dt)
    task_rig_lyaw = yaw
    task_rig_yv += (max(-200, min(200, yv)) - task_rig_yv) * min(1, dt * 10)
    task_rig_carry += ((1 if running == 1 and task_act_t <= 0 else 0) - task_rig_carry) * min(1, dt * 5)
    t = timer()
    sway_l = sind(t * 40) * 0.002 + task_rig_yv * 0.00012
    sway_u = sind(t * 80) * 0.003
    if moving == 1:
        sway_u -= abs(cosd(pl_bob)) * 0.010
        sway_l += sind(pl_bob) * 0.007
    if crouching == 1:
        sway_u -= 0.02
    hide = (1 - task_vm_show) * (1 - task_vm_show)
    vm_sh = 0
    fl_ox = 0
    vm_kind = task_vm_cur if task_vm_show > 0.01 else -1
    if vm_kind < 0:
        return
    if vm_kind == TVM_MOP or vm_kind == K_VM_BROOM:
        task_rig_pole(p, arc, sway_l, sway_u - hide * TASK_VM_DROP)
        return
    # one-hand tools: the arm aims where you look (swings about the shoulder with the pitch);
    # carried things follow less. Still body-anchored: look far down and they leave the top.
    ka = 0.4 if (held == "box" or held == "dbox" or held == "plywood" or held == "bag" or held == "bucket") else 0.75
    th = pitch * ka
    vm_fwd += 0.42 * cosd(th) - 0.05 * sind(th) - 0.42
    vm_up += 0.42 * sind(th) + 0.05 * cosd(th) - 0.05 + 0.06
    if task_act_t > 0:
        k = task_act_kind
        if k == "stroke" and held == "spray":       # raise, squeeze the trigger, mist
            vm_fwd += arc * 0.07
            vm_up += arc * 0.06
            vm_left += arc * 0.05
            if p > 0.25 and p < 0.6:
                pose = 1
            if p > 0.3:
                q = (p - 0.3) / 0.7
                rig_add(2, 0, 0.5 + vm_fwd + q * 0.45, -0.14 + vm_left + q * 0.06, -0.125 + vm_up + q * (0.04 + 0.45 * sind(th)), 0, 0, 0,
                        0.03 + q * 0.16, q)
        elif k == "stroke" and held == "rag":       # reach in and wipe in circles
            r = min(1, p * 5) * min(1, (1 - p) * 5)
            vm_fwd += 0.13 * r
            vm_left += 0.03 * r + 0.06 * r * cosd(p * 720)
            vm_up += 0.05 * r + 0.05 * r * sind(p * 720)
            vm_yaw += -6 * r * sind(p * 720)
        elif k == "stroke" and held == "plunger":   # pump down / up
            vm_up += -0.12 * abs(sind(p * 360))
            vm_fwd += 0.06 * arc
        elif k == "stroke" and held == "squeegee":  # press on the glass, pull down
            r = min(1, p * 6) * min(1, (1 - p) * 6)
            vm_fwd += 0.14 * r
            vm_up += (0.16 - 0.34 * ease01(p)) * r
            vm_left += 0.05 * r
        elif k == "stroke" and held == "plywood":   # hold the board, hammer swings (below)
            vm_left += 0.03 * arc
        elif k == "stroke":                         # generic swing
            vm_fwd += arc * 0.25
            vm_yaw += -10 * arc
            vm_up += -arc * 0.06
        elif k == "drink":                          # cup to the mouth
            vm_up += arc * 0.17
            vm_left += arc * 0.13
            vm_fwd += -arc * 0.14
        elif k == "dip" or k == "place":
            vm_up += -arc * 0.16
            vm_fwd += arc * 0.15
        elif k == "punch":                          # swing with something in hand
            vm_fwd += arc * 0.25
            vm_yaw += -10 * arc
    if held == "plywood":
        vm_left += 0.42                             # board in the left hand, hammer in the right
    vm_up += sway_u - hide * TASK_VM_DROP
    vm_left += sway_l
    vm_sh = tand(vm_pitch) * PROJ
    rig_add(0, vm_kind, vm_fwd, vm_left, vm_up, 0, 0, 0, vm_yaw, pose)
    if held == "plywood":
        hu = 0
        hf = 0
        if task_act_t > 0 and task_act_kind == "stroke":
            if p < 0.55:
                hu = 0.13 * ease01(p / 0.55)
                hf = -0.05 * ease01(p / 0.55)
            else:
                q = min(1, (p - 0.55) / 0.15)
                hu = 0.13 - 0.22 * q + 0.09 * max(0, (p - 0.75) / 0.25)
                hf = -0.05 + 0.16 * q - 0.11 * max(0, (p - 0.75) / 0.25)
        rig_add(0, K_VM_HAMMER, hf, sway_l - 0.02, hu + sway_u - hide * TASK_VM_DROP, 0, 0, 0, 0, 0)
    if vm_kind == TVM_FLASH:
        fl_ox = -vm_left * 1.2


def task_rig_free(x, y):
    """1 if the floor around (x, y) is open (walls / shelves only, objects don't count)."""
    for k in range(4):
        gx = math.floor((x + (0.12 if k % 2 == 0 else -0.12)) / CELL)
        gy = math.floor((y + (0.12 if k < 2 else -0.12)) / CELL)
        if gx < 0 or gy < 0 or gx >= MAP_W or gy >= MAP_H:
            return 0
        if cell_blocked(gy * MAP_W + gx) == 1:
            return 0
    return 1


def task_rig_arm(f, l, u, side):
    """Sleeve of the fist at (f, l, u) (side 1 left, -1 right): a forearm dropping back and out
    from the wrist to an elbow below the shoulder, so the arm comes up from your body."""
    rig_add(1, 0, 0.0, side * 0.2, -0.3, f - 0.17, l + side * 0.13, u - 0.21, 0.06, 0.045)
    rig_add(1, 0, f - 0.17, l + side * 0.13, u - 0.21, f - 0.03, l + side * 0.01, u - 0.012, 0.042, 0.028)


def task_rig_pole(p, arc, sl, su):
    """Mop / broom: head flat on the floor in front of the feet, a pole from it up into two
    fists, sleeves back to the shoulders. Stroke = side-to-side sweep (mop) or a flick (broom),
    dip = into the bucket and wring, running = pole carried upright."""
    global task_rig_sk
    broom = 1 if vm_kind == K_VM_BROOM else 0
    c = task_rig_carry
    # upper (left) fist at the top of the pole, held at chest height in the middle: the pole
    # stands nearly straight up the view, the right hand lower down it
    hf = 0.55
    hl = 0.0
    hu = -0.21
    d = 1.62
    lh = 0.07
    lift = 0
    hyaw = 0
    if task_act_t > 0 and task_act_kind == "stroke":
        if broom == 1:
            e = ease01(p * 1.15) * task_rig_par
            lh = 0.04 - 0.34 * e
            d = 1.55 + 0.2 * p
            lift = 0.07 * max(0, p - 0.8) * 5
            hyaw = 22 * e
            hl += -0.12 * e
            hu -= 0.05 * arc
            hf += 0.03 * arc
        else:
            sw = sind(p * 360) * task_rig_par
            lh = 0.07 + 0.36 * sw
            d = 1.62 + 0.2 * arc
            hyaw = -20 * cosd(p * 360) * task_rig_par
            hl += 0.10 * sw
            hf += 0.05 * arc
            hu -= 0.06 * arc
        if task_rig_sk < 2 and p > 0.3 + task_rig_sk * 0.4 and broom == 0:
            task_rig_sk += 1
            task_streak_at(cam_x + d * cosd(yaw) + lh * sind(yaw), cam_y + d * sind(yaw) - lh * cosd(yaw), 0.18)
    elif task_act_t > 0 and task_act_kind == "dip":
        # over to the bucket, plunge, lift into the wringer with a twist, back down
        bf = 1.0
        bl = -0.35
        o = task_o_bucket
        if o >= 0:
            rx = obj_x[o] - cam_x
            ry = obj_y[o] - cam_y
            f2 = rx * cosd(yaw) + ry * sind(yaw)
            l2 = rx * sind(yaw) - ry * cosd(yaw)
            if f2 > 0.55 and f2 < 2.2 and abs(l2) < f2:
                bf = f2
                bl = l2
        m = ease01(p / 0.3) * (1 - ease01((p - 0.85) / 0.15))
        d += (bf - d) * m
        lh += (bl - lh) * m
        lift = 0.62 * m
        if p > 0.3 and p < 0.7:
            lift -= 0.42 * sind((p - 0.3) / 0.4 * 180)
        if p > 0.68 and p < 0.86:
            hyaw = 160 * (p - 0.68) / 0.18
        hl += 0.25 * (bl - 0.07) * m
        hu += 0.08 * m
        if lift < 0.5:
            hu -= 0.10 * m
        hf += 0.08 * m
    # keep the head out of walls and shelves: pull it in toward the feet
    cy = cosd(yaw)
    sy = sind(yaw)
    k = 0
    while k < 6 and task_rig_free(cam_x + d * cy + lh * sy, cam_y + d * sy - lh * cy) == 0:
        d -= 0.1
        k += 1
    hl += sl
    hu += su
    # running: pole up over the right shoulder
    hf += (0.36 - hf) * c
    hl += (-0.12 - hl) * c
    hu += (-0.27 - hu) * c
    zf = -cam_z + lift
    ef = d + (hf - 0.28 - d) * c
    el = lh + (hl - 0.3 - lh) * c
    eu = zf + (hu + 1.25 - zf) * c
    # pole: the head end sits in the socket, the top end inside the upper fist
    sock = 0.15 if broom == 1 else 0.12
    if lift < 0.5 or task_act_kind != "dip" or task_act_t <= 0:
        if c < 0.5:
            rig_add(3, K_RIG_BROOMHEAD if broom == 1 else K_RIG_MOPHEAD, ef, el, eu,
                    0, 0, 0, hyaw - atan2d(el - hl, ef - hf), 0)
    pal = 4 if broom == 1 else 2
    rig_add(1, pal, hf, hl, hu + 0.02, ef, el, eu + sock * (1 - c), 0.0145, 0.0135)
    # lower (right) fist ~40 cm down the pole; it lets go and drops while carrying
    g = 0.26
    lf = hf + (ef - hf) * g
    ll = hl + (el - hl) * g
    lu = hu + (eu - hu) * g - c * 0.5
    ay = -atan2d(el - hl, ef - hf)
    task_rig_arm(hf, hl, hu, 1)
    rig_add(0, K_RIG_FIST_L, hf, hl, hu, 0, 0, 0, ay, 0)
    task_rig_arm(lf, ll, lu, -1)
    rig_add(0, K_RIG_FIST_R, lf, ll, lu, 0, 0, 0, ay, 0)

with sprite("TasksVM", visible=False):
    @when_flag_clicked
    def tasks_vm_watch():
        # tasks_update only runs while playing: hide the hands in menus / pause
        global vm_kind
        while True:
            if game_state != "playing":
                vm_kind = -1
            wait(0)
