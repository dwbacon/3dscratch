"""Director: clock, acts, objectives, scheduled events, phone calls, endings (agent G / STORY).

Public API
  story_init(), story_update()
  story_on_interact(kind, obj) -> 1 if the story handled this E press
      (tasks calls it first; kind = object kind id or a string such as "phone",
      obj = object id or -1; map hits are resolved with pick_x/pick_y/pick_cell)
  story_prompt() -> prompt text for story things under the crosshair ("" if none)
  story_power_restored()  tasks calls it when the breaker is reset (act 3)
  story_retry()           UI calls it for "retry from 1:00 AM" (endings 3 and 5)
  story_clock_text()      "9:05 PM"
  story_event(name, value)  every other module reports moments here (see REQUESTS.md):
      served(tip) complaint karen karen_manager minor_sold nurse_hint shoplift drunk trooper_fine
      drive_off(cents) ghost_car mess mess_clean spam_call delivery_box closing_item
      restroom_clean window_broken window_fixed drawer_short(cents) anomaly_seen anomaly_fixed
  story_dread_death()     ANOMALY may call it when dread reaches 100 (story also polls)
  Director load budget (round 3c): director_load, director_cap, director_pause_t,
      director_can_spawn(cost), director_can_anomaly()
Globals (story-owned): clock, act, objective, ending_id, light_level, power_on, story_phase
  (1 normal shift, 2 the store is changing, 3 closing + after hours), story_radio_music,
  story_debug, story_skip_to_act, story_auto, story_log, director_*.
Reads (others own): dt, px, py, yaw, held, tiredness, pick_*, obj_k, cash/RENT_DUE (money),
  dread/anomaly_open/anomaly_fixed (ANOMALY), job_phone (JOBS),
  customers_hurt/killed, npc_ray_calmed, npc_caught, npc_gil_result, npc_queue_len.
"""

import math
from world import *
from script_lines import *
# audio/npc/tasks/ui/engine/anomaly functions resolve program-wide (game.py imports them);
# not imported here so dev/test_story.py can supply its own stubs (story_stubs.py = fallbacks).

# ------------------------------------------------------------ compile-time data
L_IDS = [l[0] for l in LINES]
L_DUR = [0.6 + len(l[2].split()) * 0.36 for l in LINES]      # rough TTS seconds
NOTE_IDS = [n[0] for n in NOTES]
NOTE_TITLE = [n[1] for n in NOTES]
NOTE_BODY = [n[2] for n in NOTES]
END_TITLE = [e[1] for e in ENDINGS]
END_BODY = [e[2] for e in ENDINGS]
MT_IDS = [m[0] for m in MARLA_TEXTS]
MT_TEXT = [m[1] for m in MARLA_TEXTS]

# story_event names -> per-event counters; Marla texts on the 1st / 2nd time; "bad" points
EVENTS = [
    ("served", "", "", 0), ("complaint", "mt_complaint_1", "mt_complaint_2", 1),
    ("karen_manager", "mt_karen", "", 0), ("drive_off", "mt_driveoff_1", "mt_driveoff_2", 1),
    ("minor_sold", "mt_minor", "", 2), ("trooper_fine", "mt_minor", "", 2),
    ("shoplift", "mt_shoplift", "", 1), ("mess", "", "", 0), ("mess_clean", "", "", 0),
    ("window_broken", "mt_window", "", 0), ("window_fixed", "", "", 0),
    ("drawer_short", "mt_drawer", "mt_fire", 1), ("closing_item", "", "", 0),
    ("delivery_box", "", "", 0), ("anomaly_seen", "mt_lostfound", "mt_cam4", 0),
    ("anomaly_fixed", "", "mt_cam4_2", 0), ("nurse_hint", "", "", 0), ("tip", "", "", 0),
]
EV_NAMES = [e[0] for e in EVENTS]
EV_T1 = [MT_IDS.index(e[1]) if e[1] else -1 for e in EVENTS]
EV_T2 = [MT_IDS.index(e[2]) if e[2] else -1 for e in EVENTS]
EV_BAD = [e[3] for e in EVENTS]
E_SERVED = 0
E_COMPLAINT = 1
E_DRIVE = 3
E_MINOR = 4
E_SHOP = 6
E_MESS = 7
E_CLEAN = 8
E_WIN = 9
E_WINFIX = 10
E_CLOSING = 12
E_BOX = 13
E_SEEN = 14
E_FIXED = 15
E_NURSE = 16
E_TIP = 17
# Marla's texts on the clock (act 1-2): (clock, text)
TIMED_TEXTS = [(212, "mt_coffee"), (245, "mt_recital"), (345, "mt_wine"), (404, "mt_close")]
TT_CLOCK = [t[0] for t in TIMED_TEXTS]
TT_TEXT = [MT_IDS.index(t[1]) for t in TIMED_TEXTS]
GRADE_LETTER = ["C", "C", "C", "C", "C", "B", "B", "B", "A", "A", "A", "S", "S"]

# readable notes placed in the world (index into NOTES), by position
NOTE_SPOT_N = [NOTE_IDS.index("note_marla"), NOTE_IDS.index("note_schedule"),
               NOTE_IDS.index("note_clipping"), NOTE_IDS.index("note_quit")]
NOTE_SPOT_X = [SPOT_REGISTER_X - 0.6, SPOT_NOTE_SCHEDULE_X, SPOT_NOTE_CLIPPING_X, SPOT_CCTV_X - 0.7]
NOTE_SPOT_Y = [SPOT_REGISTER_Y, SPOT_NOTE_SCHEDULE_Y, SPOT_NOTE_CLIPPING_Y, SPOT_CCTV_Y]
NOTE_SPOT_Z = [1.02, 1.45, 1.45, 1.02]
NOTE_SPOT_LABEL = ["[E] Read sticky note", "[E] Read old schedule", "[E] Read clipping", "[E] Read note"]
N_PHOTO = NOTE_IDS.index("note_photo")
N_MEDS = NOTE_IDS.index("note_meds")
N_BOX_RAY = NOTE_IDS.index("note_box_ray")

# story items with an inspect close-up (round 3c): (note id, cell x, cell y, z m, label, art id)
# art: 0 photo, 1 paper, 2 card/badge, 3 poster/flyer, 4 crayon drawing, 5 receipt, 6 box
ITEMS = [
    ("insp_staff_1985", 44.75, 15.5, 1.6, "[E] Look at the old photo", 0),
    ("insp_staff_1996", 44.75, 17.5, 1.5, "[E] Look at the plaque", 0),
    ("insp_staff_2001", 44.75, 23.0, 1.6, "[E] Look at the staff photo", 0),
    ("insp_receipts", 36.0, 19.4, 1.05, "[E] Look at the receipt spike", 5),
    ("insp_police_card", 44.5, 19.4, 1.05, "[E] Read the card", 2),
    ("insp_flyer", 19.5, 13.9, 1.4, "[E] Read the flyer", 3),
    ("insp_memorial_card", 29.0, 13.9, 0.95, "[E] Look at the card", 2),
    ("insp_punch_card", 4.6, 15.4, 0.95, "[E] Look at the punch card", 2),
    ("insp_cooler_sticker", 14.0, 29.6, 0.7, "[E] Look at the sticker", 2),
    ("insp_witness", 8.0, 32.15, 1.5, "[E] Read the poster", 3),
    ("insp_box_danny", 12.0, 35.15, 1.0, "[E] Look in the box", 6),
    ("insp_height_marks", 29.4, 32.15, 1.2, "[E] Look at the door frame", 1),
    ("insp_badge", 37.0, 32.15, 1.5, "[E] Look at the badge", 2),
    ("insp_mech_letter", 38.3, 32.15, 1.5, "[E] Read the letter", 1),
    ("insp_bday_card", 39.3, 34.1, 1.0, "[E] Open the drawer", 2),
    ("insp_logbook", 43.5, 34.1, 1.0, "[E] Read the logbook", 1),
    ("insp_drawing", 44.75, 36.0, 1.4, "[E] Look at the drawing", 4),
    ("insp_marla_letter", 36.5, 41.5, 0.6, "[E] Look in the filing box", 1),
    ("insp_lost_found_log", 33.3, 40.5, 1.0, "[E] Read the clipboard", 1),
    ("insp_ray_note", 40.0, 41.6, 1.5, "[E] Check the old jacket", 1),
]
ITEM_N = [NOTE_IDS.index(it[0]) for it in ITEMS]
ITEM_X = [it[1] * CELL for it in ITEMS]
ITEM_Y = [it[2] * CELL for it in ITEMS]
ITEM_Z = [it[3] for it in ITEMS]
ITEM_LABEL = [it[4] for it in ITEMS]
ITEM_ART = [it[5] for it in ITEMS]
ITEM_COUNT = len(ITEMS)
IT_1985 = 0
IT_BOX = 10
# item groups for Sam's "the story assembles" lines
# group per item: 1 childhood (1985 photo, punch card, sticker, height marks, drawing),
# 2 the road (flyer, memorial card, witness poster), 3 Ray (badge, logbook, Marla's letter, Ray's note)
IT_GROUP = [1, 0, 0, 0, 0, 2, 2, 1, 1, 2, 0, 1, 3, 0, 0, 3, 1, 3, 0, 3]
IT_KID = 1
IT_ROAD = 2
IT_RAY = 3

RADIO_X = (SPOT_REGISTER_X + SPOT_PHONE_X) / 2          # small radio between register and phone
RADIO_Y = SPOT_REGISTER_Y
RADIO_SEGS = ["radio_weather_1", "radio_song_1", "radio_weather_2", "radio_news_1",
              "radio_song_2", "radio_weather_3", "radio_late_1", "radio_late_2"]
# stations: 0 off, 1 oldies, 2 Night Line (call-in), 3 weather, 4 static, 5 act-3 only
RADIO_NAMES = ["Radio off", "99.1 Oldies", "Night Line (talk)", "Pine County Weather", "Static", "???"]
RADIO_BED = ["", "radio_oldies", "radio_talk", "radio_talk", "radio_static", "radio_lullaby"]
RADIO_BED_LEN = [0, 10.0, 10.0, 10.0, 6.0, 12.0]
RADIO_POOL = ["radio_oldies_1", "radio_oldies_2", "radio_oldies_3", "radio_tune_talk",
              "radio_weather_1", "radio_weather_2", "radio_weather_3", "radio_weather_4",
              "radio_a3_1", "radio_a3_2", "radio_a3_3", "radio_a3_4"]
RADIO_P0 = [0, 0, 3, 4, 0, 8]
RADIO_PN = [0, 3, 1, 4, 0, 4]
RADIO_GAP = [999, 110, 90, 80, 999, 45]

ST_K_PHONE = 13      # DESIGN.md section 5 fixed kind ids
ST_K_PHOTO = 17
T_D = LEGEND.index("D")
ST_T_REST = LEGEND.index("r")              # restroom tile
OUTDOOR_MAX = LEGEND.index("I")      # map types 0..4 are outdoors
BACK_ZONE_Y = SPOT_EXIT_Y - CELL * 0.5
COOLER_Y = 30 * CELL                 # the cooler wall (row 30), glass faces north
FRONT_WIN_Y = 13 * CELL

# act timeline (clock = minutes after 6 PM).  Round 3c target (bot): act 1 9:00-10:45 ~30 min,
# the store changes 10:45-1:00 ~20 min + closing ~6 min, act 3 1:00-6:00 ~20 min.
C_START = 180        # 9:00 PM
C_CHANGE = 285       # 10:45 PM: phase 2, the store starts to change
C_HALF = 330         # 11:30 PM: up to 2 anomalies, Night Line call-in
C_CLOSE = 420        # 1:00 AM
C_POWER = 480        # 2:00 AM
C_VM = 510           # 2:30 AM
C_HUNT = 540         # 3:00 AM
C_CUT2 = 600         # 4:00 AM
C_FIVE = 660         # 5:00 AM
C_CUT3 = 680         # 5:20 AM
C_DAWN = 720         # 6:00 AM
RATE_ACT1 = 0.06     # game minutes per real second, phase 1 (9:00-10:45 ~30 min with gates)
RATE_P2 = 0.11       # phase 2 (10:45-1:00 ~20 min)
RATE_CLOSE = 0.06    # act 2 closing
RATE_ACT3 = 0.25     # act 3 (~20 min to dawn; the hour before the power cut runs 1.5x)
HOURS_PAID = 9       # 9 PM - 6 AM

# act-1 steps (the bot uses these names)
S_CLOCK_IN = 0
S_CALL1 = 1
S_COFFEE = 2
S_CHECKOUT = 3
S_RESTOCK = 4
S_SPILL = 5
S_RAY = 6
S_CALL2 = 7
S_CHANGE = 8         # phase 2: the first anomaly, taught
S_GIL = 9
S_LATE = 10
S_CALL3 = 11
S_WIND = 12
# act-2 steps
S_LOCK = 20
S_TRASH = 21
S_BACKIN = 22
# act-3 steps
S_NIGHT = 30
S_PHOTO = 31         # Ray calmed: the photo scene plays, then ending 2

# story_done flags: 1..23 act 1-2 beats, 30..39 act 3, 40..47 calls done, 50..99 round 3
F_BREATH = 50
F_COOLER = 51
F_LOT = 52
F_LOT2 = 53
F_TUT_TEXT = 54
F_TUT_SEEN = 55
F_TUT_FIX = 56
F_CALLIN = 57
F_RENT1 = 58
F_RENT2 = 59
F_RENT_MADE = 60
F_RECEIPT = 61
F_BOXRAY = 62
F_ITEM_KID = 63
F_ITEM_ROAD = 64
F_ITEM_RAY = 65
F_ITEM_COAT = 66
F_ITEM_BOX = 67
F_DREAD1 = 68
F_DREAD2 = 69
F_DREAD3 = 70
F_HUNT_EARLY = 71
F_CLOSE_DONE = 72
F_AN_MANY = 73
F_RADIO_KID = 74
F_HALF = 75
F_A2_TEXTS = 76
F_STORM = 81


# ------------------------------------------------------------ init
def story_init():
    global clock, act, light_level, objective, ending_id, power_on
    global story_step, story_t, story_talk, story_phone, story_call, story_ring_t
    global story_debug, story_skip_to_act, story_auto, story_say_cd, story_leave_n
    global story_safe_x, story_safe_y, story_where, story_amb, story_radio_on, story_radio_n
    global story_light_t, story_glimpse_spot, story_glimpse_t, story_tired_cd
    global story_retry_req, story_end_t, story_ray_t, story_gil_t, story_photo_seen, story_spots_ok
    global story_idle_t, story_idle_n, story_started, story_cust_next
    global story_phase, story_radio_st, story_radio_bed_t, story_radio_line_t, story_radio_k, story_radio_music
    global story_mt_cd, story_mt_bad, story_items_read, story_tt_i, story_an_rate, story_cell_rest
    global story_an_tut, story_an_tut_t, story_restroom_t, story_slow_t
    global director_load, director_cap, director_pause_t, story_storm_t, story_storm_obj
    global dread, anomaly_open, anomaly_fixed, job_phone, aud_dread
    clock = C_START
    act = 1
    light_level = 0
    power_on = 1
    ending_id = 0
    objective = "Clock in at the office (back room)"
    story_step = S_CLOCK_IN
    story_t = 0
    story_talk = 0
    story_phone = 0          # 0 idle, 1 ringing, 2 in a call
    story_call = ""
    story_ring_t = 0
    story_debug = ""
    story_skip_to_act = 0
    story_auto = 0
    story_say_cd = 0
    story_leave_n = 0
    story_safe_x = SPOT_START_X
    story_safe_y = SPOT_START_Y
    story_where = 0
    story_amb = ""
    story_radio_on = 1
    story_radio_n = 0
    story_light_t = 0
    story_glimpse_spot = -1
    story_glimpse_t = 0
    story_tired_cd = 60
    story_retry_req = 0
    story_end_t = 0
    story_ray_t = 0
    story_gil_t = 0
    story_photo_seen = 0
    story_spots_ok = 0
    story_idle_t = 0
    story_idle_n = 0
    story_done = [0] * 128
    story_spot_kind = []
    story_log = []
    story_note_read = [0] * 8
    story_item_read = [0] * ITEM_COUNT
    story_mt_used = [0] * MARLA_TEXT_COUNT
    story_mt_q = []
    story_started = 0
    story_cust_next = 50
    story_phase = 1
    story_radio_st = 1           # the radio is on oldies when you arrive
    story_radio_bed_t = 3
    story_radio_line_t = 60
    story_radio_k = 0
    story_radio_music = 1
    story_mt_cd = 30
    story_mt_bad = 0
    story_ev_n = [0] * len(EV_NAMES)
    story_grp_n = [0] * 4
    story_tt_i = 0
    story_an_rate = 0
    story_cell_rest = 0
    story_items_read = 0
    story_an_tut = 0             # 0 not yet, 1 out there, 2 done (fixed or timed out)
    story_an_tut_t = 0
    story_restroom_t = 0
    story_slow_t = 0
    story_storm_t = 0
    story_storm_obj = ""
    director_load = 0
    director_cap = 4
    director_pause_t = 0
    # globals other modules own; their init runs after ours and wins (fallback values)
    dread = 0
    anomaly_open = 0
    anomaly_fixed = 0
    job_phone = 0
    aud_dread = 0
    anomaly_set_rate(0)          # STORY drives the pacing (see story_an_pacing)


# ------------------------------------------------------------ helpers
def story_log_add(text):
    story_log.append(f"[{story_clock_text()}] {text}")


def story_say(line_id):
    """Queue a line (audio queues it) and count its rough length."""
    global story_talk
    play_line(line_id)
    if line_id in L_IDS:
        story_talk += L_DUR[L_IDS.index(line_id)]


def story_seq(prefix, n):
    for k in range(1, n + 1):
        story_say(f"{prefix}_{k}")


def story_task(name):
    if task_done(name) == 1:
        return 1
    if story_auto == 1 and story_t > 6:
        return 1
    return 0


def story_goto(step, obj_text):
    global story_step, story_t, objective
    story_step = step
    story_t = 0
    objective = obj_text
    story_log_add(f"step {step}: {obj_text}")


def story_clock_text():
    m = math.floor(clock) % 1440
    h = (18 + math.floor(m / 60)) % 24
    mm = m % 60
    suffix = "PM"
    if h < 12:
        suffix = "AM"
    h12 = h % 12
    if h12 == 0:
        h12 = 12
    if mm < 10:
        return f"{h12}:0{mm} {suffix}"
    return f"{h12}:{mm} {suffix}"


def story_set_amb(name):
    global story_amb
    if story_amb != name:
        story_amb = name
        ambience(name)


def story_phone_free():
    """1 if neither the story nor JOBS' spam calls are using the store phone."""
    if story_phone == 0 and job_phone == 0:
        return 1
    return 0


def story_ring(call):
    global story_phone, story_call, story_ring_t
    story_phone = 1
    story_call = call
    story_ring_t = 0
    sfx("phone_ring")
    story_log_add(f"phone rings ({call})")


def story_answer():
    global story_phone, story_talk
    story_phone = 2
    story_talk = 0
    sfx("phone_pickup")
    story_log_add(f"call: {story_call}")
    if story_call == "intro":
        story_seq("marla_intro", 8)
    elif story_call == "mid":
        story_seq("marla_mid", 8)
    elif story_call == "late":
        story_seq("marla_late", 8)
    elif story_call == "breath":
        story_seq("call_breath", 4)
    else:
        story_seq("marla_vm", 7)


def story_flicker(seconds):
    global light_level, story_light_t
    if light_level == 0:
        light_level = 1
        story_light_t = seconds
        sfx("flicker")


def story_power_cut(first):
    global light_level, power_on, story_light_t
    power_on = 0
    light_level = 3
    story_light_t = -2.5          # negative: blackout, then emergency lights
    sfx("power_down")
    story_set_amb("blackout")
    if first == 1:
        set_music("night")
        story_say("sam_power_out")
        story_say("sam_power_out_2")
    else:
        story_say("sam_power_again")
    story_log_add("POWER FAILS")


def story_storm_cut():
    """Act 1: the storm trips the breakers once (a normal-job problem, not horror)."""
    global light_level, power_on, story_light_t, story_storm_t, story_storm_obj, objective
    power_on = 0
    light_level = 2
    story_light_t = 0
    story_storm_t = 120
    story_storm_obj = objective
    objective = "Power's out: reset the breakers (office)"
    sfx("power_down")
    story_say("sam_storm_out")
    story_log_add("STORM BLACKOUT (act 1)")


def story_power_restored():
    global power_on, light_level, objective, story_storm_t
    if power_on == 1:
        return
    power_on = 1
    light_level = 0
    sfx("power_up")
    story_set_amb("store")
    if act == 1:
        story_storm_t = 0
        story_say("sam_storm_back")
        if objective == "Power's out: reset the breakers (office)":
            objective = story_storm_obj
    else:
        story_say("sam_power_back")
    if act == 3:
        objective = story_night_objective()
    story_log_add("power restored")


def story_night_objective():
    if power_on == 0:
        return "Reset the breaker in the office"
    if held == "photo" or story_photo_seen == 1:
        return "Survive until 6:00 AM - or show Ray the photo"
    return "Survive until 6:00 AM. Watch the cameras."


def story_glimpse(spot):
    global story_glimpse_spot, story_glimpse_t
    story_x_ray_glimpse(spot)
    story_glimpse_spot = spot
    story_glimpse_t = 9
    story_log_add(f"Ray glimpse at spot {spot}")


def facing(x, y, cone):
    """1 if the player looks within `cone` degrees of point (x, y)."""
    a = atan2d(y - py, x - px) - yaw
    a = (a + 540) % 360 - 180
    return abs(a) < cone


def dist_to(x, y):
    return math.sqrt((x - px) * (x - px) + (y - py) * (y - py))


def story_refuse_leave():
    global story_leave_n, story_say_cd
    if story_say_cd > 0:
        return
    story_say_cd = 3.5
    if act == 3:
        story_say(f"sam_door_locked_{story_leave_n % 3 + 1}")
    elif story_leave_n == 0:
        story_say("shift_not_over")
    else:
        story_say(f"shift_not_over_{story_leave_n % 4 + 2}")
    story_leave_n += 1


def story_flag(k):
    """1 the first time flag k is asked for (then it stays set)."""
    if story_done[k] == 1:
        return 0
    story_done[k] = 1
    return 1


# ------------------------------------------------------------ Marla's texts
def story_text(mid):
    """Queue one of Marla's texts by id (each one shows at most once a night)."""
    story_text_k(MT_IDS.index(mid))


def story_text_k(k):
    if k >= 0:
        if story_mt_used[k] == 0:
            story_mt_used[k] = 1
            story_mt_q.append(k)


def story_texts_update():
    global story_mt_cd, story_tt_i
    story_mt_cd -= dt
    if story_tt_i < len(TT_CLOCK) and act <= 2:
        if clock >= TT_CLOCK[story_tt_i]:
            story_text_k(TT_TEXT[story_tt_i])
            story_tt_i += 1
    if story_mt_cd <= 0 and len(story_mt_q) > 0:
        k = story_mt_q[0]
        story_mt_q.pop(0)
        story_mt_cd = 16
        sfx("text_buzz")
        ui_notify("MARLA: " + MT_TEXT[k])
        story_log_add(f"text {MT_IDS[k]}")


def story_bad(n):
    """Count a thing Marla is unhappy about; at 4 she threatens to fire you."""
    global story_mt_bad
    story_mt_bad += n
    if story_mt_bad >= 4:
        story_text("mt_fire")


# ------------------------------------------------------------ events from other modules
def story_event(name, value):
    global story_an_tut, director_pause_t, objective
    if act == 4 or not (name in EV_NAMES):
        return
    e = EV_NAMES.index(name)
    story_ev_n[e] += 1
    n = story_ev_n[e]
    story_bad(EV_BAD[e])
    if n == 1:
        story_text_k(EV_T1[e])
    elif n == 2:
        story_text_k(EV_T2[e])
    if e == E_SERVED:
        if value > 0:
            story_ev_n[E_TIP] += 1
            if story_ev_n[E_TIP] == 6:
                story_text("mt_praise_tips")
        if n == 14 and story_ev_n[E_COMPLAINT] == 0:
            story_text("mt_praise")
    elif e == E_DRIVE:
        money_add(-max(value, 500), "docked: drive-off")
        story_say("sam_rent_docked")
    elif e == E_MESS:
        if story_mess_open() >= 3:
            story_text("mt_mess")
            if clock > C_HALF:
                story_text("mt_mess_2")
    elif e == E_CLOSING:
        director_pause_t = 60
        if n == 7:
            story_say("sam_closing_done")
    elif e == E_BOX and n == 1:
        story_x_show_note(N_BOX_RAY)
        story_say("sam_box_ray_1")
        story_say("sam_box_ray_2")
    elif e == E_SEEN and n == 1 and act == 1:
        objective = "Take the raincoat to the Lost & Found box (office)"
    elif e == E_FIXED and story_an_tut == 1:
        story_an_tut = 2
    elif e == E_NURSE:
        story_say("sam_nurse")


def story_mess_open():
    return max(0, story_ev_n[E_MESS] - story_ev_n[E_CLEAN])


def story_dread_death():
    """Dread reached 100: ending 5, THE LAST STOP (retry from 1:00 AM like ending 3)."""
    if act >= 1 and act <= 3:
        story_log_add("DREAD 100")
        story_end(5)


# ------------------------------------------------------------ director load budget
def director_update():
    """Every active demand costs load; new messes/calls/anomalies spawn only under the cap."""
    global director_load, director_cap, director_pause_t
    director_pause_t -= dt
    ld = 2 * npc_queue_len + story_mess_open() + 2 * anomaly_open + 3 * max(0, story_ev_n[E_WIN] - story_ev_n[E_WINFIX])
    if story_phone + job_phone > 0:
        ld += 1
    if act == 2:
        ld += 3
    director_load = ld + 4 * (1 - power_on)
    if act == 3:
        director_cap = min(16, 12 + (clock - C_CLOSE) / 60)
    else:
        director_cap = min(11, 4 + (clock - C_START) / 30)       # 4 at 9 PM, 10 by midnight


def director_can_spawn(cost):
    if director_load + cost <= director_cap:
        return 1
    return 0


def director_can_anomaly():
    """ANOMALY may ask before a rate spawn (its own caps apply too): budget + closing-chore pause."""
    if director_pause_t > 0 or story_an_tut == 0:
        return 0
    return director_can_spawn(2)


def story_an_pacing():
    """Anomaly rate in act 1: 0.3/min once the raincoat is dealt with, 0.4 from 11:30 PM."""
    global story_an_rate
    r = 0
    if story_an_tut == 2:
        r = 0.3
        if clock >= C_HALF:
            r = 0.4
    if r != story_an_rate:
        story_an_rate = r
        anomaly_set_rate(r)
        story_log_add(f"anomaly rate {r}/min")


# ------------------------------------------------------------ zones / leaving
def story_zone():
    """0 inside, 1 front/sides outside (leaving), 2 back alley. Also sets story_cell_rest."""
    global story_cell_rest
    cx = math.floor(px / CELL)
    cy = math.floor(py / CELL)
    story_cell_rest = 0
    if cx < 0 or cy < 0 or cx >= MAP_W or cy >= MAP_H:
        return 1
    if TYPE[cy * MAP_W + cx] == ST_T_REST:
        story_cell_rest = 1
    if TYPE[cy * MAP_W + cx] <= OUTDOOR_MAX:
        if py > BACK_ZONE_Y:
            return 2
        return 1
    return 0



def story_check_leave():
    global story_safe_x, story_safe_y, px, py, story_where
    z = story_zone()
    story_where = z
    allowed = 1
    if z == 1:
        allowed = 0          # never walk off: shift (acts 1-2) / locked in (act 3)
    elif z == 2:
        if act == 1:
            allowed = 0
        elif act == 2 and story_step == S_LOCK:
            allowed = 0
    if allowed == 1:
        story_safe_x = px
        story_safe_y = py
    else:
        px = story_safe_x
        py = story_safe_y
        if z == 2 and act <= 2:
            if story_say_cd <= 0:
                story_say("sam_not_alley")
                story_say_cd = 3.5
        else:
            story_refuse_leave()
    if z == 0:
        if power_on == 0:
            story_set_amb("blackout")
        else:
            story_set_amb("store")
    elif z == 1:
        story_set_amb("road")
    else:
        story_set_amb("rain")


# ------------------------------------------------------------ radio
def story_radio_set(st):
    global story_radio_st, story_radio_on, story_radio_bed_t, story_radio_line_t, story_radio_music
    story_radio_st = st
    story_radio_on = min(1, st)
    story_radio_bed_t = 0.4
    story_radio_line_t = 2.5
    story_radio_music = 1 if st == 1 else 0
    sfx("radio_tune")
    ui_notify(RADIO_NAMES[st])


def story_radio_next():
    """[E] on the radio: off -> oldies -> Night Line -> weather -> static (-> ??? after hours)."""
    n = story_radio_st + 1
    if n == 5 and act != 3 or n > 5:
        n = 0
    story_radio_set(n)


def story_radio_update():
    """Station beds (re-triggered sfx at the radio) and a line every RADIO_GAP seconds.
    Mains power only, except the act-3 station."""
    global story_radio_bed_t, story_radio_line_t, story_radio_k
    st = story_radio_st
    if st == 5 and act != 3:
        story_radio_set(0)
    if st == 0 or power_on == 0 and st != 5:
        return
    story_radio_bed_t -= dt
    if story_radio_bed_t <= 0:
        story_radio_bed_t = RADIO_BED_LEN[st]
        sfx_at(RADIO_BED[st], RADIO_X, RADIO_Y)
    story_radio_line_t -= dt
    if story_radio_line_t > 0 or story_talk > 0 or story_phone != 0 or RADIO_PN[st] == 0:
        return
    story_radio_k += 1
    story_radio_line_t = RADIO_GAP[st]
    if st == 2 and clock >= C_HALF and story_done[F_CALLIN] == 0:
        story_done[F_CALLIN] = 1
        story_log_add("Night Line: the dad who lost his boy")
        story_seq("radio_callin", 8)
        story_say("sam_radio_callin")
    else:
        story_say(RADIO_POOL[RADIO_P0[st] + story_radio_k % RADIO_PN[st]])
        if st == 5 and story_radio_k % 4 == 1:
            story_say("sam_radio_kid")


# ------------------------------------------------------------ update
def story_update():
    global clock, story_t, story_talk, story_say_cd, story_ring_t, story_phone
    global light_level, story_light_t, story_glimpse_t, story_tired_cd, story_debug
    global story_idle_t, story_idle_n, story_radio_n, story_started, aud_dread
    global story_restroom_t, story_slow_t
    if story_spots_ok == 0:
        story_register_spots()      # after tasks_init, which clears its spot list
    if story_started == 0:
        story_started = 1           # first playing frame (not during the title menu)
        story_log_add("9:00 PM shift starts")
        set_music("shift")
        story_set_amb("store")
        story_say("sam_intro_1")
        story_say("sam_intro_2")
        story_say("sam_rent_1")
        story_say("sam_rent_2")
        story_say("sam_intro_3")
    if story_skip_to_act > 0:
        story_skip(story_skip_to_act)
    if story_retry_req == 1 or ui_retry_requested == 1:
        story_retry()
    story_t += dt
    story_talk = max(0, story_talk - dt)
    story_say_cd -= dt
    aud_dread = dread
    if act == 4:
        story_debug = f"END {ending_id}"
        return
    story_check_leave()
    director_update()
    story_texts_update()
    story_radio_update()

    # phone
    if story_phone == 1:
        story_ring_t += dt
        if story_ring_t % 4 < dt:
            sfx("phone_ring")
        if story_call == "vm" and story_ring_t > 14:
            story_log_add("voicemail plays")
            story_answer()           # the machine picks up; Marla talks anyway
        if story_call == "breath" and story_ring_t > 24:
            story_phone = 0          # nobody answered: it stops
            story_done[40 + story_call_index()] = 1
            story_log_add("breathing call: unanswered")
    elif story_phone == 2 and story_talk <= 0:
        story_phone = 0
        sfx("phone_hangup")
        story_done[40 + story_call_index()] = 1

    # lights: flicker back to normal; blackout -> emergency
    if story_light_t > 0:
        story_light_t -= dt
        if story_light_t <= 0 and light_level == 1:
            light_level = 0
    elif story_light_t < 0:
        story_light_t += dt
        if story_light_t >= 0 and light_level == 3 and power_on == 0:
            light_level = 2

    # glimpse reaction: only if the player actually looked that way
    if story_glimpse_t > 0:
        story_glimpse_t -= dt
        if facing(RAY_GLIMPSE_X[story_glimpse_spot], RAY_GLIMPSE_Y[story_glimpse_spot], 30):
            story_glimpse_t = 0
            story_glimpse_react(story_glimpse_spot)

    # quiet moments: Sam thinks out loud when nothing has been said for a while
    if story_talk > 0 or story_phone > 0:
        story_idle_t = 0
    else:
        story_idle_t += dt
    if story_idle_t > 95 and (act == 1 or (act == 3 and story_step == S_NIGHT)):
        story_idle_t = 0
        story_idle_n += 1
        if act == 1:
            story_say(f"sam_idle_{(story_idle_n - 1) % SAM_IDLE_COUNT + 1}")
        elif story_idle_n % 2 == 0:
            story_say(f"sam_night_{math.floor(story_idle_n / 2 - 1) % SAM_NIGHT_COUNT + 1}")
        elif story_radio_st == 0 and power_on == 1:
            story_say(RADIO_SEGS[story_radio_n % len(RADIO_SEGS)])
            story_radio_n += 1

    # tiredness nags
    story_tired_cd -= dt
    if tiredness > 75 and story_tired_cd <= 0 and story_talk <= 0:
        story_tired_cd = 70
        story_say(f"sam_tired_{math.floor(clock) % 3 + 1}")

    story_watch()
    if story_done[22] == 1 and story_talk <= 0 and story_done[23] == 0:
        story_done[23] = 1
        story_x_show_note(N_MEDS)          # Ray's empty pill bottle from the dumpster
    if act == 1:
        story_act1()
    elif act == 2:
        story_act2()
    elif act == 3:
        story_act3()
    story_debug = f"{story_clock_text()} act {act} step {story_step} t {round(story_t)} phone {story_phone} light {light_level} zone {story_where} load {director_load}/{round(director_cap)}"


def story_watch():
    """Marla's camera, rent, dread: reactions that don't belong to one step."""
    global story_restroom_t, story_slow_t
    if act <= 2:
        story_restroom_t = (story_restroom_t + dt) * story_cell_rest
        if story_restroom_t > 55:
            story_text("mt_bathroom")
        story_slow_t = (story_slow_t + dt) * min(1, max(0, npc_queue_len - 2))
        if story_slow_t > 30:
            story_text("mt_slow")
        if dread >= 50:
            story_text("mt_sick")            # ANOMALY voices Sam's dread lines
    if cash >= RENT_DUE and story_done[F_RENT_MADE] == 0:
        story_done[F_RENT_MADE] = 1
        story_say("sam_rent_made")
    if anomaly_open >= 3 and story_done[F_AN_MANY] == 0:
        story_done[F_AN_MANY] = 1
        story_say("sam_an_many")
    if dread >= 100:
        story_dread_death()


def story_call_index():
    if story_call == "intro":
        return 0
    if story_call == "mid":
        return 1
    if story_call == "late":
        return 2
    if story_call == "breath":
        return 4
    return 3


def call_done(n):
    return story_done[40 + n]


def story_glimpse_react(spot):
    if spot == 0:
        story_say("sam_glimpse_pump")
        story_say("sam_glimpse_pump_2")
    elif spot == 1:
        story_say("sam_glimpse_window")
    elif spot == 2:
        story_say("sam_glimpse_cctv")


def advance(cap, rate):
    """Advance the clock, but hold at `cap` until the current gate opens."""
    global clock
    if clock < cap:
        clock = min(cap, clock + dt * rate)


# ------------------------------------------------------------ act 1: the shift
def story_rate():
    if story_phase >= 2:
        return RATE_P2
    return RATE_ACT1


def story_quiet_rate():
    """When nobody is waiting and nothing is being said, the clock runs 1.5x
    (no dead minutes)."""
    if npc_queue_len == 0 and story_talk <= 0 and story_phone == 0 and director_load <= 1:
        return story_rate() * 1.5
    return story_rate()


def story_act1_ambient():
    """Strangers in corners: fire on the clock once the shift has reached a step."""
    global story_storm_t
    if story_step >= S_CHECKOUT and clock > 203 and story_done[5] == 0:
        story_done[5] = 1
        story_glimpse(0)                     # figure at pump 4, in the rain
    if story_step >= S_RESTOCK and clock > 236 and story_done[8] == 0:
        story_done[8] = 1
        story_glimpse(2)                     # behind the building (CCTV / alley)
        sfx("knock")
        if py > SPOT_BACK_DOOR_Y:
            story_say("sam_knock")
    if story_step >= S_RESTOCK and story_done[9] == 0:
        if dist_to(SPOT_RESTROOM_DOOR_X, SPOT_RESTROOM_DOOR_Y) < 2.2:
            story_done[9] = 1
            sfx("door_rattle")
            story_say("sam_restroom_1")
            story_say("sam_restroom_2")
    if story_step >= S_RAY and story_done[9] == 1 and story_done[12] == 0:
        if dist_to(SPOT_RESTROOM_DOOR_X, SPOT_RESTROOM_DOOR_Y) < 2.2:
            story_done[12] = 1
            story_say("sam_restroom_3")
    # the one real call, after JOBS' spam calls: rain and breathing (Ray, from across the road)
    if story_step >= S_SPILL and clock >= 257 and story_done[F_BREATH] == 0:
        if story_phone_free() == 1 and story_talk <= 0 and story_step != S_CALL2:
            story_done[F_BREATH] = 1
            story_ring("breath")
    # storm blackout (JOBS' breaker POV resets it -> story_power_restored); never longer than 2 min
    if story_step >= S_RAY and clock >= 262 and story_done[F_STORM] == 0 and story_phone == 0:
        story_done[F_STORM] = 1
        story_storm_cut()
    if story_storm_t > 0 and power_on == 0:
        story_storm_t -= dt
        if story_storm_t <= 0 or story_auto == 1:
            story_log_add("storm blackout: power comes back by itself")
            story_power_restored()
    # phase 2 ambience
    if clock >= 350 and story_done[F_RENT1] == 0:
        story_done[F_RENT1] = 1
        if cash + HOURS_PAID * WAGE_PER_HOUR < RENT_DUE:
            story_say("sam_rent_short")
            story_text("mt_rent")
    if story_step >= S_GIL and clock >= 360 and story_done[15] == 0:
        story_done[15] = 1
        if story_radio_st == 0 or story_radio_st == 3:
            story_say("radio_news_1")
            story_say("radio_news_2")
    if story_step >= S_GIL and clock >= 366 and story_done[F_RECEIPT] == 0:
        story_done[F_RECEIPT] = 1
        sfx("receipt_print")                 # the register prints by itself
        story_say("sam_receipt_214")
    if story_step >= S_GIL and clock >= 370 and story_done[16] == 0:
        story_done[16] = 1
        story_flicker(1.6)
        story_say("sam_flicker")
    if story_step >= S_GIL and clock >= 382 and story_done[17] == 0:
        story_done[17] = 1
        story_glimpse(1)                     # someone at the window


def story_act1():
    global act, objective, story_cust_next, story_phase, story_an_tut, story_an_tut_t
    story_act1_ambient()
    story_an_pacing()
    s = story_step
    if s == S_CLOCK_IN:
        advance(183, RATE_ACT1)
        if story_t > 25 and story_done[1] == 0:
            story_done[1] = 1
            story_say("tut_clock_in")
        if story_t > 70 and story_done[2] == 0:
            story_done[2] = 1
            story_say("tut_clock_in_2")
        if story_task("clock_in"):
            story_say("sam_clocked_in")
            story_goto(S_CALL1, "Answer the phone by the register")
    elif s == S_CALL1:
        advance(188, RATE_ACT1)
        if story_t > 3 and story_phone == 0 and call_done(0) == 0 and story_done[3] == 0:
            story_done[3] = 1
            story_ring("intro")
            story_say("tut_phone")
        if story_auto == 1 and story_phone == 1 and story_t > 8:
            story_answer()
        if call_done(0):
            story_goto(S_COFFEE, "Make yourself a coffee")
            story_say("tut_coffee")
            story_text("mt_hello")
            npc_schedule(0, clock + 3)           # first customer pulls in while the coffee brews
    elif s == S_COFFEE:
        advance(195, RATE_ACT1)
        if story_t > 40 and story_done[4] == 0:
            story_done[4] = 1
            story_say("tut_coffee_2")
        if story_task("coffee"):
            story_say("sam_coffee_1")
            story_goto(S_CHECKOUT, "Ring up customers at the register")
            npc_schedule(0, clock + 1)
            npc_schedule(0, clock + 4)
            npc_schedule(0, clock + 8)
            story_log_add("3 more customers scheduled")
            story_cust_next = 50
    elif s == S_CHECKOUT:
        advance(215, RATE_ACT1)
        # never softlock: if nobody is in line for a while, another car pulls in
        if story_t > story_cust_next:
            story_cust_next = story_t + 35
            if npc_queue_len == 0 and npc_count < 3:
                npc_schedule(0, clock)
                story_log_add("extra customer (nobody in line)")
        if story_task("checkout") or story_t > 420:          # never block the night on a gate
            story_say("sam_checkout_done")
            story_goto(S_RESTOCK, "Restock aisle two (boxes in the back room)")
            story_say("tut_restock")
    elif s == S_RESTOCK:
        advance(232, RATE_ACT1)
        if story_t > 40:
            story_text("mt_restock")
        if story_t > 50 and story_done[7] == 0:
            story_done[7] = 1
            story_say("tut_restock_2")
        if story_task("restock") or story_t > 360:
            story_say("sam_restock_done")
            story_goto(S_SPILL, "Keep the store running")
            npc_schedule(0, clock + 1)
    elif s == S_SPILL:
        advance(250, RATE_ACT1)
        if story_done[10] == 0 and task_done("mop") == 1:
            story_done[10] = 1                   # tasks' own early spill was already mopped
        if story_t > 18 and story_done[10] == 0:
            story_done[10] = 1
            task_spawn_spill(SPOT_SPILL_X, SPOT_SPILL_Y)
            sfx("spill")
            story_say("cust_spill")
            story_say("sam_spill")
            story_goto(S_SPILL, "Mop up the spill in aisle one")
            story_done[10] = 1
            story_log_add("soda spilled")
        if story_done[10] == 1 and story_t > 30 and story_done[11] == 0:
            story_done[11] = 1
            story_say("tut_mop")
            story_say("tut_mop_2")
        if story_done[10] == 1 and (story_task("mop") or story_t > 360):
            story_say("sam_mop_done")
            story_goto(S_RAY, "Ring up customers at the register")
            story_x_ray_customer()
            story_log_add("Ray comes in for coffee")
            npc_schedule(3, clock + 8)
    elif s == S_RAY:
        advance(272, story_quiet_rate())
        if story_t > 30 and story_done[19] == 0:
            story_done[19] = 1
            npc_schedule(0, clock + 1)
        if story_t > 50 and story_done[13] == 0:
            story_done[13] = 1
            story_say("sam_after_ray")
            story_say("sam_after_ray_2")
        if story_t > 70 and clock >= 266 and npc_queue_len == 0 and story_phone_free() == 1:
            story_goto(S_CALL2, "Answer the phone")
            story_ring("mid")
    elif s == S_CALL2:
        advance(C_CHANGE, RATE_ACT1)
        if story_auto == 1 and story_phone == 1 and story_t > 6:
            story_answer()
        if call_done(1):
            story_phase = 2
            story_goto(S_CHANGE, "Keep the store running")
            set_music("none")
            story_log_add("PHASE 2: the store starts to change")
    elif s == S_CHANGE:
        # the first anomaly is scripted and taught: the raincoat where the mop should be,
        # the aisle beside it shifted; Marla texts about the Lost & Found box
        advance(300, RATE_P2)
        if story_t > 8 and story_an_tut == 0:
            story_an_tut = 1
            story_an_tut_t = 0
            anomaly_spawn("raincoat")
            sfx("anomaly_appear")
            story_log_add("first anomaly (tutorial): raincoat by the mop")
        if story_an_tut == 1:
            story_an_tut_t += dt
            if story_an_tut_t > 40 and story_ev_n[E_SEEN] == 0:
                objective = "Something's wrong in the back room"
            if story_an_tut_t > 240 or story_auto == 1 and story_an_tut_t > 10:
                story_an_tut = 2               # never block the night on it
                story_log_add("tutorial anomaly: moving on")
        if story_an_tut == 2 and story_talk <= 0:
            if story_item_read[IT_1985] == 1:
                story_say("sam_item_raincoat")
            set_music("shift")
            story_goto(S_GIL, "Keep the store running")
            story_x_spawn_gil()
            story_log_add("Gil arrives")
            npc_schedule(0, clock + 4)
    elif s == S_GIL:
        advance(C_HALF, RATE_P2)
        if story_t > 20 and story_done[14] == 0:
            story_done[14] = 1
            objective = "Help the man at the coffee machine"
        if npc_gil_result >= 1 or story_t > 150:
            # npc: 1 calmed, 2 left on his own, 3 sent away, 4 hurt
            if npc_gil_result == 1:
                story_say("sam_after_gil")
            elif npc_gil_result >= 2:
                story_say("sam_after_gil_bad")
            story_goto(S_LATE, "Keep the store running. Closing at 1:00 AM")
            npc_schedule(0, clock + 3)
            npc_schedule(0, clock + 10)
            npc_schedule(0, clock + 18)
    elif s == S_LATE:
        advance(395, story_quiet_rate())
        if clock >= 395 and story_phone_free() == 1:
            story_goto(S_CALL3, "Answer the phone")
            story_ring("late")
    elif s == S_CALL3:
        advance(400, RATE_P2)
        if story_auto == 1 and story_phone == 1 and story_t > 6:
            story_answer()
        if call_done(2):
            story_goto(S_WIND, "Finish up. Closing at 1:00 AM")
            story_text("mt_sorry")
            set_music("tension")
    elif s == S_WIND:
        advance(C_CLOSE, story_quiet_rate())
        if clock >= 410 and story_done[18] == 0:
            story_done[18] = 1
            story_flicker(0.8)
        if clock >= C_CLOSE:
            story_start_act2()


# ------------------------------------------------------------ act 2: closing
def story_start_act2():
    global act, clock, story_phase
    act = 2
    story_phase = 3
    clock = C_CLOSE
    sfx("clock_chime")
    npc_closing()
    story_say("tut_lock")
    story_say("sam_closing_list")
    story_text("mt_closing")
    story_text("mt_ray")
    anomaly_set_rate(0.4)
    story_goto(S_LOCK, "Close up: lock the door, flip the sign, count the drawer")
    story_log_add("ACT 2 closing")


def story_act2():
    s = story_step
    if s == S_LOCK:
        advance(432, RATE_CLOSE)
        if story_task("lock_up"):
            story_say("sam_locked")
            story_say("tut_trash")
            story_goto(S_TRASH, "Take the trash out to the dumpster")
    elif s == S_TRASH:
        advance(445, RATE_CLOSE)
        if story_t > 40 and story_done[20] == 0:
            story_done[20] = 1
            story_say("tut_trash_2")
        if story_where == 2 and story_done[21] == 0:
            story_done[21] = 1
            story_say("sam_trash_out")
            story_text("mt_phone_dying")
            set_music("none")
        if dist_to(SPOT_DUMPSTER_X, SPOT_DUMPSTER_Y) < 2.5 and story_done[22] == 0:
            story_done[22] = 1
            sfx("dumpster_lid")
            story_say("sam_dumpster_1")
            story_say("sam_dumpster_2")
            story_say("sam_dumpster_3")
            story_log_add("dumpster: torn bags, Ray's empty pill bottle")
        if story_task("trash"):
            story_goto(S_BACKIN, "Get back inside")
            story_glimpse(2)
    elif s == S_BACKIN:
        advance(445, RATE_CLOSE)
        if story_where == 0 or story_auto == 1:
            sfx("door_slam")
            story_say("sam_trash_done")
            story_say("sam_act2_end")
            story_start_act3()


# ------------------------------------------------------------ act 3: after hours
def story_start_act3():
    global act, story_idle_n, story_phase
    act = 3
    story_phase = 3
    story_idle_n = 1
    for k in range(30, 40):
        story_done[k] = 0
    story_done[F_HUNT_EARLY] = 0
    anomaly_set_rate(0.8)
    story_goto(S_NIGHT, "Wait for morning (6:00 AM)")
    story_log_add("ACT 3 after hours")


def story_start_hunt(early):
    story_done[33] = 1
    story_x_ray_mode("hunt")
    set_music("tension")
    if early == 1:
        story_say("sam_hunt_early")
        story_log_add("Ray hunts early (dread / anomalies)")
    else:
        story_say("sam_three")
        story_log_add("Ray hunts")
    if power_on == 1:
        story_power_cut(0)


def story_act3():
    global objective, story_photo_seen
    if story_step == S_PHOTO:
        if story_t > 2 and story_talk <= 0:
            story_end(2)
        return
    if clock < C_POWER:
        advance(C_DAWN, RATE_ACT3 * 1.5)      # the quiet hour before the power cut goes quicker
    else:
        advance(C_DAWN, RATE_ACT3)
    if clock >= C_POWER and story_done[30] == 0:
        story_done[30] = 1
        story_power_cut(1)
        story_x_ray_mode("stalk")
        task_spawn_photo()                   # Danny's photo, back-room shelf
        objective = story_night_objective()
    if story_auto == 1 and power_on == 0 and story_light_t >= 0 and clock > C_POWER + 12:
        story_power_restored()
    if story_done[30] == 1 and power_on == 1 and story_t > 0 and story_done[31] == 0:
        story_done[31] = 1
        story_say("sam_someone_inside")
        story_say("sam_hide")
        story_say("tut_cctv")
    if story_done[30] == 1 and power_on == 0 and light_level == 2 and story_talk <= 0 and story_done[37] == 0:
        story_done[37] = 1
        if flashlight_on == 0:
            story_say("tut_flashlight")
    if story_done[33] == 1 and story_talk <= 0 and story_done[38] == 0:
        story_done[38] = 1
        story_say("sam_hide_2")
    if clock >= C_VM and story_done[32] == 0:
        story_done[32] = 1
        story_ring("vm")
    # the store is wrong enough that Ray comes for you early
    if story_done[30] == 1 and story_done[33] == 0 and (dread >= 75 or anomaly_open >= 5):
        story_start_hunt(1)
    if clock >= C_HUNT and story_done[33] == 0:
        story_start_hunt(0)
    if clock >= C_HUNT:
        if story_flag(80):
            anomaly_set_rate(1.1)
    if clock >= C_CUT2 and story_done[34] == 0:
        story_done[34] = 1
        story_say("sam_four")
        if power_on == 1:
            story_power_cut(0)
    if clock >= C_FIVE and story_done[35] == 0:
        story_done[35] = 1
        story_say("sam_five")
    if clock >= C_CUT3 and story_done[36] == 0:
        story_done[36] = 1
        if power_on == 1:
            story_power_cut(0)
    if held == "photo" and story_photo_seen == 0:
        story_photo_seen = 1
        story_x_show_note(N_PHOTO)
        story_say("sam_photo_find")
        story_say("sam_photo_name")
        story_say("sam_photo_think")
        story_log_add("photo found")
    if story_done[30] == 1:
        objective = story_night_objective()

    # endings
    if npc_caught == 1:
        story_end(3)
    elif npc_ray_calmed == 1:
        story_goto(S_PHOTO, "")
        story_log_add("Ray sees the photo")
        set_music("none")
        story_x_ray_mode_calm()
        for k in range(2, RAY_PHOTO_COUNT + 1):
            story_say(f"ray_photo_{k}")
    elif clock >= C_DAWN:
        if customers_killed > 0 or customers_hurt >= 3:
            story_end(4)
        else:
            story_end(1)


# ------------------------------------------------------------ endings, stats, grade
def story_ratio_pts(a, total):
    """0..3.3 points for a done/total ratio (nothing to do = 2.2)."""
    return 3.3 * (a + 2) / (total + 3)


def story_grade(n):
    """S/A/B/C from money, customers served, cleanliness, anomalies put back (F if arrested)."""
    pts = 3 * min(1, cash / RENT_DUE) + min(3, story_ev_n[E_SERVED] / 9) + story_ratio_pts(story_ev_n[E_CLEAN], story_ev_n[E_MESS])
    pts += story_ratio_pts(anomaly_fixed, anomaly_fixed + anomaly_open) - story_mt_bad / 2
    if n == 4:
        return "F"
    return GRADE_LETTER[max(0, min(12, math.floor(pts)))]


def story_stats_text(n):
    t = "RENT: PAID"
    if cash < RENT_DUE:
        t = "RENT: SHORT " + money_fmt(RENT_DUE - cash)
    return (f"Served {story_ev_n[E_SERVED]}   complaints {story_ev_n[E_COMPLAINT]}   drive-offs {story_ev_n[E_DRIVE]}   "
            f"messes cleaned {story_ev_n[E_CLEAN]}/{story_ev_n[E_MESS]}\nDanny's things put back {anomaly_fixed}/{anomaly_fixed + anomaly_open}"
            f"   story items read {story_items_read}/{ITEM_COUNT}\n{money_line()}\n{t}     SHIFT GRADE: {story_grade(n)}")


def story_kind_dawn():
    """Gentler dawn: every piece of Danny put back, nothing left open, and the photo found."""
    if anomaly_fixed >= 5 and anomaly_open == 0 and story_photo_seen == 1:
        return 1
    return 0


def story_pay_wage():
    """Paycheck at dawn ($11.50/h x 9); money.py files it in the wage bucket."""
    money_add(HOURS_PAID * WAGE_PER_HOUR, "wage")


def story_end(end_n):  # (end_n only copied: the body reads ending_id)
    global act, ending_id, objective, light_level
    ending_id = end_n
    act = 4
    objective = ""
    if ending_id != 3 and ending_id != 5:
        light_level = 0
    story_x_ray_mode("off")
    set_music("ending")
    story_log_add(f"ENDING {ending_id}: {END_TITLE[ending_id - 1]}")
    if ending_id == 1 or ending_id == 2:
        story_pay_wage()
    body = END_BODY[ending_id - 1]
    title = END_TITLE[ending_id - 1]
    if ending_id == 1:
        if story_kind_dawn() == 1:
            title = DAWN_KIND[0]
            body = DAWN_KIND[1]
            story_seq("end_dawn_kind", 2)
            story_log_add("gentle dawn: everything put back")
        else:
            story_seq("end_dawn", 3)
    elif ending_id == 2:
        story_seq("end_danny", 3)
    elif ending_id == 3:
        story_say("end_caught_1")
    elif ending_id == 5:
        story_seq("end_last", 3)
    else:
        story_seq("end_arrest", 2)
    if ending_id == 1 or ending_id == 2:
        if cash >= RENT_DUE:
            story_say("end_rent_yes")
        else:
            story_say("end_rent_no")
    if ending_id != 3:
        body = body + "\n\n" + story_stats_text(ending_id)
        story_log_add(body)
    story_x_show_ending(title, body)


def story_retry():
    """Endings 3 and 5: back to 1:00 AM, store already closed, Ray not yet in."""
    global clock, act, ending_id, light_level, power_on, dread
    global px, py, yaw, health, story_retry_req, game_state, story_photo_seen, ui_retry_requested
    story_retry_req = 0
    ui_retry_requested = 0
    clock = C_CLOSE
    ending_id = 0
    light_level = 0
    power_on = 1
    npc_clear()                  # removes NPCs, resets npc_caught / npc_ray_calmed
    anomaly_clear_all()
    dread = min(dread, 40)
    health = 100
    if held != "photo":
        story_photo_seen = 0
    px = SPOT_CCTV_SEAT_X
    py = SPOT_CCTV_SEAT_Y
    yaw = 270
    set_music("night")
    story_start_act3()
    game_state = "playing"
    story_log_add("RETRY from 1:00 AM")


def story_skip(n):
    """Integrator debug fast-forward: 2 closing, 3 after hours (just before the power cut), 4 dawn."""
    global story_skip_to_act, clock, act
    story_skip_to_act = 0
    if n == 2:
        story_start_act2()
    elif n == 3:
        clock = C_POWER - 4
        story_start_act3()
    elif n >= 4:
        story_start_act3()
        for k in range(30, 39):
            story_done[k] = 1          # skip the night's events; end at dawn
        clock = C_DAWN


# ------------------------------------------------------------ interaction hook
def story_register_spots():
    """Notes (0..3), the radio (4) and the story items (5..) become tasks' extra spots."""
    global story_spots_ok
    story_spots_ok = 1
    story_spot_kind.clear()
    for k in range(len(NOTE_SPOT_X)):
        story_spot_kind.append(task_add_spot(NOTE_SPOT_X[k], NOTE_SPOT_Y[k], NOTE_SPOT_Z[k], NOTE_SPOT_LABEL[k]))
    story_spot_kind.append(task_add_spot(RADIO_X, RADIO_Y, 1.05, "[E] Radio (change station)"))
    for k in range(ITEM_COUNT):
        story_spot_kind.append(task_add_spot(ITEM_X[k], ITEM_Y[k], ITEM_Z[k], ITEM_LABEL[k]))


def story_spot_of(kind):
    """0..3 note, 4 radio, 5.. item, -1 not a story spot. Falls back to the crosshair hit point."""
    if kind == "radio":
        return 4
    for k in range(len(story_spot_kind)):
        if kind == story_spot_kind[k]:
            return k
    if kind == -1:
        for k in range(len(NOTE_SPOT_X)):
            dx = pick_x - NOTE_SPOT_X[k]
            dy = pick_y - NOTE_SPOT_Y[k]
            if dx * dx + dy * dy < 0.5 and dist_to(NOTE_SPOT_X[k], NOTE_SPOT_Y[k]) < 2.0:
                return k
    return -1


def story_is_phone(kind, obj):
    if kind == "phone" or kind == ST_K_PHONE:
        return 1
    if obj >= 0:
        if obj_k[obj] == ST_K_PHONE:
            return 1
    if story_phone == 1 and dist_to(SPOT_PHONE_X, SPOT_PHONE_Y) < 1.5:
        return 1
    return 0


def story_is_front_door(kind, obj):
    if kind == "front_door":
        return 1
    if obj < 0 and pick_cell >= 0:
        if TYPE[pick_cell] == T_D:
            return 1
    return 0


def story_in_group(k, group):
    return story_grp_n[group]


def story_read_item(k):
    """Inspect close-up of story item k; Sam connects the dots as more are read (first reads only)."""
    global story_items_read
    story_x_show_inspect(ITEM_N[k], ITEM_ART[k])
    if story_item_read[k] == 0:
        story_item_read[k] = 1
        story_items_read += 1
        g = IT_GROUP[k]
        story_grp_n[g] += 1
        if g == IT_KID and story_grp_n[g] == 2:
            story_say("sam_item_kid")
        elif g == IT_ROAD and story_grp_n[g] == 1:
            story_say("sam_item_road")
        elif g == IT_RAY and story_grp_n[g] == 2:
            story_say("sam_item_ray")
        if k == IT_BOX:
            story_say("sam_item_box")
            story_text("mt_danny")
        if k == IT_1985 and story_an_tut == 2:
            story_say("sam_item_raincoat")


def story_on_interact(kind, obj):
    if act == 4:
        return 0
    if story_is_phone(kind, obj):
        if story_phone == 1:
            story_answer()
            return 1
        return 0              # idle phone: JOBS (spam calls) / tasks handle it
    k = story_spot_of(kind)
    if k == 4:
        story_radio_next()
        return 1
    if k >= 5:
        story_read_item(k - 5)
        story_log_add(f"read {NOTE_IDS[ITEM_N[k - 5]]}")
        return 1
    if k >= 0:
        story_x_show_note(NOTE_SPOT_N[k])
        if k == 1 or k == 2:
            if story_step >= S_RAY or act > 1:
                if story_note_read[k] == 0:
                    story_say("sam_note_read")
        story_note_read[k] = 1
        story_log_add(f"read {NOTE_IDS[NOTE_SPOT_N[k]]}")
        return 1
    if story_is_front_door(kind, obj):
        if act == 1:
            story_refuse_leave()
            return 1
        if act == 3:
            story_refuse_leave()
            return 1
        return 0              # act 2: tasks handles lock-up
    return 0


def story_prompt():
    """Overrides tasks' prompt when non-empty: only the ringing phone."""
    if act == 4:
        return ""
    if story_phone == 1 and dist_to(SPOT_PHONE_X, SPOT_PHONE_Y) < 1.5:
        return "[E] Answer the phone"
    return ""


# ------------------------------------------------------------ calls into other modules
# Thin wrappers so the external API surface is in one place.

def story_x_ray_glimpse(spot):
    npc_ray_glimpse(spot)


def story_x_ray_customer():
    npc_ray_customer()


def story_x_spawn_gil():
    npc_spawn_gil()


def story_x_ray_mode(mode):
    npc_set_ray_mode(mode)            # "stalk" | "hunt" | "off"
    story_log_add(f"ray mode {mode}")


def story_x_ray_mode_calm():
    pass                              # npc keeps the calmed Ray standing; nothing to do yet


def story_x_show_note(n):
    ui_show_note(NOTE_TITLE[n], NOTE_BODY[n])
    story_log_add(f"note {NOTE_IDS[n]}")


def story_x_show_inspect(n, art):
    ui_show_inspect(NOTE_TITLE[n], NOTE_BODY[n], art)


def story_x_show_ending(title, body):
    ui_show_ending(title, body)       # ui sets game_state = "ending"
