"""Director: clock, acts, objectives, scheduled events, phone calls, endings (agent G).

Public API
  story_init(), story_update()
  story_on_interact(kind, obj) -> 1 if the story handled this E press
      (tasks calls it first; kind = object kind id or a string such as "phone",
      obj = object id or -1; map hits are resolved with pick_x/pick_y/pick_cell)
  story_prompt() -> prompt text for story things under the crosshair ("" if none)
  story_power_restored()  tasks calls it when the breaker is reset (act 3)
  story_retry()           UI calls it for "retry from 1:00 AM" (ending 3)
  story_clock_text()      "9:05 PM"
Globals (story-owned): clock, act, objective, ending_id, light_level, power_on,
  story_debug, story_skip_to_act (integrator debug: set 2/3/4 to jump),
  story_auto (1 = pretend tasks complete themselves; for headless tests),
  story_log (list of event strings, newest last).
Reads (others own): dt, px, py, yaw, held, tiredness, pick_*, obj_k,
  customers_hurt/killed, npc_ray_calmed, npc_caught, npc_gil_result.
"""

import math
from world import *
from script_lines import *
# audio/npc/tasks/ui/engine functions resolve program-wide (game.py imports them);
# not imported here so dev/test_story.py can supply its own stubs.

# ------------------------------------------------------------ compile-time data
L_IDS = [l[0] for l in LINES]
L_DUR = [0.6 + len(l[2].split()) * 0.36 for l in LINES]      # rough TTS seconds
NOTE_IDS = [n[0] for n in NOTES]
NOTE_TITLE = [n[1] for n in NOTES]
NOTE_BODY = [n[2] for n in NOTES]
END_TITLE = [e[1] for e in ENDINGS]
END_BODY = [e[2] for e in ENDINGS]

# readable notes placed in the world (index into NOTES), by position
NOTE_SPOT_N = [NOTE_IDS.index("note_marla"), NOTE_IDS.index("note_schedule"),
               NOTE_IDS.index("note_clipping"), NOTE_IDS.index("note_quit")]
NOTE_SPOT_X = [SPOT_REGISTER_X - 0.6, SPOT_NOTE_SCHEDULE_X, SPOT_NOTE_CLIPPING_X, SPOT_CCTV_X - 0.7]
NOTE_SPOT_Y = [SPOT_REGISTER_Y, SPOT_NOTE_SCHEDULE_Y, SPOT_NOTE_CLIPPING_Y, SPOT_CCTV_Y]
NOTE_SPOT_Z = [1.02, 1.45, 1.45, 1.02]
NOTE_SPOT_LABEL = ["[E] Read sticky note", "[E] Read old schedule", "[E] Read clipping", "[E] Read note"]
N_PHOTO = NOTE_IDS.index("note_photo")
N_MEDS = NOTE_IDS.index("note_meds")

RADIO_X = (SPOT_REGISTER_X + SPOT_PHONE_X) / 2          # small radio between register and phone
RADIO_Y = SPOT_REGISTER_Y
RADIO_SEGS = ["radio_weather_1", "radio_song_1", "radio_weather_2", "radio_news_1",
              "radio_song_2", "radio_weather_3", "radio_late_1", "radio_late_2"]

ST_K_PHONE = 13      # DESIGN.md section 5 fixed kind ids
ST_K_PHOTO = 17
T_D = LEGEND.index("D")
OUTDOOR_MAX = LEGEND.index("I")      # map types 0..4 are outdoors
BACK_ZONE_Y = SPOT_EXIT_Y - CELL * 0.5

# act timeline (clock = minutes after 6 PM)
C_START = 180        # 9:00 PM
C_CLOSE = 420        # 1:00 AM
C_POWER = 480        # 2:00 AM
C_VM = 510           # 2:30 AM
C_HUNT = 540         # 3:00 AM
C_CUT2 = 600         # 4:00 AM
C_FIVE = 660         # 5:00 AM
C_CUT3 = 680         # 5:20 AM
C_DAWN = 720         # 6:00 AM
RATE_ACT1 = 0.30     # game minutes per real second (act 1 ~13-18 min with gates)
RATE_ACT3 = 0.42     # act 3 ~10 min

# act-1 steps
S_CLOCK_IN = 0
S_CALL1 = 1
S_COFFEE = 2
S_CHECKOUT = 3
S_RESTOCK = 4
S_SPILL = 5
S_RAY = 6
S_CALL2 = 7
S_GIL = 8
S_LATE = 9
S_CALL3 = 10
S_WIND = 11
# act-2 steps
S_LOCK = 20
S_TRASH = 21
S_BACKIN = 22
# act-3 steps
S_NIGHT = 30
S_PHOTO = 31         # Ray calmed: the photo scene plays, then ending 2


# ------------------------------------------------------------ init
def story_init():
    global clock, act, light_level, objective, ending_id, power_on
    global story_step, story_t, story_talk, story_phone, story_call, story_ring_t
    global story_debug, story_skip_to_act, story_auto, story_say_cd, story_leave_n
    global story_safe_x, story_safe_y, story_where, story_amb, story_radio_on, story_radio_n
    global story_light_t, story_glimpse_spot, story_glimpse_t, story_tired_cd
    global story_retry_req, story_end_t, story_ray_t, story_gil_t, story_photo_seen, story_spots_ok
    global story_idle_t, story_idle_n, story_started, story_cust_next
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
    story_done = [0] * 64
    story_spot_kind = []
    story_log = []
    story_note_read = [0] * 8
    story_started = 0
    story_cust_next = 50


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
        story_seq("marla_intro", 7)
    elif story_call == "mid":
        story_seq("marla_mid", 8)
    elif story_call == "late":
        story_seq("marla_late", 8)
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


def story_power_restored():
    global power_on, light_level, objective
    if power_on == 1:
        return
    power_on = 1
    light_level = 0
    story_set_amb("store")
    story_say("sam_power_back")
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


# ------------------------------------------------------------ zones / leaving
def story_zone():
    """0 inside, 1 front/sides outside (leaving), 2 back alley."""
    cx = math.floor(px / CELL)
    cy = math.floor(py / CELL)
    if cx < 0 or cy < 0 or cx >= MAP_W or cy >= MAP_H:
        return 1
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
        if act == 3 and power_on == 0:
            story_set_amb("blackout")
        else:
            story_set_amb("store")
    else:
        story_set_amb("rain")


# ------------------------------------------------------------ update
def story_update():
    global clock, story_t, story_talk, story_say_cd, story_ring_t, story_phone
    global light_level, story_light_t, story_glimpse_t, story_tired_cd, story_debug
    global story_idle_t, story_idle_n, story_radio_n, story_started
    if story_spots_ok == 0:
        story_register_spots()      # after tasks_init, which clears its spot list
    if story_started == 0:
        story_started = 1           # first playing frame (not during the title menu)
        story_log_add("9:00 PM shift starts")
        set_music("shift")
        story_set_amb("store")
        story_say("sam_intro_1")
        story_say("sam_intro_2")
        story_say("sam_intro_3")
    if story_skip_to_act > 0:
        story_skip(story_skip_to_act)
    if story_retry_req == 1 or ui_retry_requested == 1:
        story_retry()
    story_t += dt
    story_talk = max(0, story_talk - dt)
    story_say_cd -= dt
    if act == 4:
        story_debug = f"END {ending_id}"
        return
    story_check_leave()

    # phone
    if story_phone == 1:
        story_ring_t += dt
        if story_ring_t % 4 < dt:
            sfx("phone_ring")
        if story_call == "vm" and story_ring_t > 14:
            story_log_add("voicemail plays")
            story_answer()           # the machine picks up; Marla talks anyway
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
        elif story_radio_on == 1 and power_on == 1:
            story_say(RADIO_SEGS[story_radio_n % len(RADIO_SEGS)])
            story_radio_n += 1

    # tiredness nags
    story_tired_cd -= dt
    if tiredness > 75 and story_tired_cd <= 0 and story_talk <= 0:
        story_tired_cd = 70
        story_say(f"sam_tired_{math.floor(clock) % 3 + 1}")

    if story_done[22] == 1 and story_talk <= 0 and story_done[23] == 0:
        story_done[23] = 1
        story_x_show_note(N_MEDS)          # Ray's empty pill bottle from the dumpster
    if act == 1:
        story_act1()
    elif act == 2:
        story_act2()
    elif act == 3:
        story_act3()
    story_debug = f"{story_clock_text()} act {act} step {story_step} t {round(story_t)} phone {story_phone} light {light_level} zone {story_where}"


def story_call_index():
    if story_call == "intro":
        return 0
    if story_call == "mid":
        return 1
    if story_call == "late":
        return 2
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
def story_quiet_rate():
    """Late shift: when nobody is waiting and nothing is being said, the clock runs
    twice as fast (no dead minutes before closing)."""
    if npc_queue_len == 0 and story_talk <= 0 and story_phone == 0:
        return RATE_ACT1 * 2
    return RATE_ACT1


def story_act1_ambient():
    """Hints in the corners: fire on the clock once the shift has reached a step."""
    if story_step >= S_CHECKOUT and clock > 203 and story_done[5] == 0:
        story_done[5] = 1
        story_glimpse(0)                     # figure at pump 4, in the rain
    if story_step >= S_CHECKOUT and clock > 225 and story_done[6] == 0 and story_radio_on == 1:
        story_done[6] = 1
        story_say("radio_weather_1")
        story_say("radio_weather_2")
    if story_step >= S_RESTOCK and clock > 250 and story_done[8] == 0:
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
            story_log_add("restroom locked from inside")
    if story_step >= S_RAY and story_done[9] == 1 and story_done[12] == 0:
        if dist_to(SPOT_RESTROOM_DOOR_X, SPOT_RESTROOM_DOOR_Y) < 2.2:
            story_done[12] = 1
            story_say("sam_restroom_3")
    if story_step >= S_GIL and clock >= 360 and story_done[15] == 0:
        story_done[15] = 1
        if story_radio_on == 1:
            story_log_add("midnight radio news")
            story_say("radio_news_1")
            story_say("radio_news_2")
    if story_step >= S_GIL and clock >= 370 and story_done[16] == 0:
        story_done[16] = 1
        story_flicker(1.6)
        story_say("sam_flicker")
    if story_step >= S_GIL and clock >= 382 and story_done[17] == 0:
        story_done[17] = 1
        story_glimpse(1)                     # someone at the window


def story_act1():
    global act, objective, story_cust_next
    story_act1_ambient()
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
            npc_schedule(0, clock + 5)           # first customer pulls in while the coffee brews
    elif s == S_COFFEE:
        advance(195, RATE_ACT1)
        if story_t > 40 and story_done[4] == 0:
            story_done[4] = 1
            story_say("tut_coffee_2")
        if story_task("coffee"):
            story_say("sam_coffee_1")
            story_goto(S_CHECKOUT, "Ring up customers at the register")
            npc_schedule(0, clock + 2)
            npc_schedule(0, clock + 8)
            npc_schedule(0, clock + 15)
            story_log_add("3 more customers scheduled")
            story_cust_next = 50
    elif s == S_CHECKOUT:
        advance(240, RATE_ACT1)
        # never softlock: if nobody is in line for a while, another car pulls in
        if story_t > story_cust_next:
            story_cust_next = story_t + 35
            if npc_queue_len == 0 and npc_count < 3:
                npc_schedule(0, clock)
                story_log_add("extra customer (nobody in line)")
        if story_task("checkout"):
            story_say("sam_checkout_done")
            story_goto(S_RESTOCK, "Restock aisle two (boxes in the back room)")
            story_say("tut_restock")
    elif s == S_RESTOCK:
        advance(265, RATE_ACT1)
        if story_t > 50 and story_done[7] == 0:
            story_done[7] = 1
            story_say("tut_restock_2")
        if story_task("restock"):
            story_say("sam_restock_done")
            story_goto(S_SPILL, "Keep an eye on the store")
            npc_schedule(0, clock + 1)
    elif s == S_SPILL:
        advance(290, RATE_ACT1)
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
        if story_done[10] == 1 and story_task("mop"):
            story_say("sam_mop_done")
            story_goto(S_RAY, "Ring up customers at the register")
            story_x_ray_customer()
            story_log_add("Ray comes in for coffee")
            npc_schedule(3, clock + 14)
    elif s == S_RAY:
        advance(325, story_quiet_rate())
        if story_t > 30 and story_done[19] == 0:
            story_done[19] = 1
            npc_schedule(0, clock + 2)
        if story_t > 50 and story_done[13] == 0:
            story_done[13] = 1
            story_say("sam_after_ray")
            story_say("sam_after_ray_2")
        if story_t > 70 and clock >= 318 and npc_queue_len == 0:
            story_goto(S_CALL2, "Answer the phone")
            story_ring("mid")
    elif s == S_CALL2:
        advance(330, RATE_ACT1)
        if story_auto == 1 and story_phone == 1 and story_t > 6:
            story_answer()
        if call_done(1):
            story_goto(S_GIL, "Keep the store running")
            story_x_spawn_gil()
            story_log_add("Gil arrives")
            npc_schedule(0, clock + 4)
    elif s == S_GIL:
        advance(360, RATE_ACT1)
        if story_t > 20 and story_done[14] == 0:
            story_done[14] = 1
            objective = "Help the man at the coffee machine"
        if npc_gil_result >= 1 or story_t > 150:
            # npc: 1 calmed, 2 left on his own, 3 sent away, 4 hurt
            if npc_gil_result == 1:
                story_say("sam_after_gil")
            elif npc_gil_result >= 2:
                story_say("sam_after_gil_bad")
            story_goto(S_LATE, "Ring up customers at the register")
            npc_schedule(0, clock + 3)
            npc_schedule(0, clock + 12)
            npc_schedule(0, clock + 20)
    elif s == S_LATE:
        advance(395, story_quiet_rate())
        if clock >= 395:
            story_goto(S_CALL3, "Answer the phone")
            story_ring("late")
    elif s == S_CALL3:
        advance(400, RATE_ACT1)
        if story_auto == 1 and story_phone == 1 and story_t > 6:
            story_answer()
        if call_done(2):
            story_goto(S_WIND, "Finish up. Closing at 1:00 AM")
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
    global act, clock
    act = 2
    clock = C_CLOSE
    sfx("clock_chime")
    npc_closing()
    story_say("tut_lock")
    story_goto(S_LOCK, "Close up: lock the door, flip the sign, count the drawer")
    story_log_add("ACT 2 closing")


def story_act2():
    s = story_step
    if s == S_LOCK:
        advance(428, RATE_ACT1)
        if story_task("lock_up"):
            story_say("sam_locked")
            story_say("tut_trash")
            story_goto(S_TRASH, "Take the trash out to the dumpster")
    elif s == S_TRASH:
        advance(440, RATE_ACT1)
        if story_t > 40 and story_done[20] == 0:
            story_done[20] = 1
            story_say("tut_trash_2")
        if story_where == 2 and story_done[21] == 0:
            story_done[21] = 1
            story_say("sam_trash_out")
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
        advance(440, RATE_ACT1)
        if story_where == 0 or story_auto == 1:
            sfx("door_slam")
            story_say("sam_trash_done")
            story_say("sam_act2_end")
            story_start_act3()


# ------------------------------------------------------------ act 3: after hours
def story_start_act3():
    global act, story_idle_n
    act = 3
    story_idle_n = 1
    for k in range(30, 40):
        story_done[k] = 0
    story_goto(S_NIGHT, "Wait for morning (6:00 AM)")
    story_log_add("ACT 3 after hours")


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
    if clock >= C_HUNT and story_done[33] == 0:
        story_done[33] = 1
        story_x_ray_mode("hunt")
        set_music("tension")
        story_say("sam_three")
        if power_on == 1:
            story_power_cut(0)
        story_log_add("Ray hunts")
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


def story_end(n):
    global act, ending_id, objective, light_level
    act = 4
    ending_id = n
    objective = ""
    if n != 3:
        light_level = 0
    story_x_ray_mode("off")
    set_music("ending")
    story_log_add(f"ENDING {n}: {END_TITLE[n - 1]}")
    if n == 1:
        story_seq("end_dawn", 3)
    elif n == 2:
        story_seq("end_danny", 3)
    elif n == 3:
        story_say("end_caught_1")
    else:
        story_seq("end_arrest", 2)
    story_x_show_ending(END_TITLE[n - 1], END_BODY[n - 1])


def story_retry():
    """Ending 3: back to 1:00 AM, store already closed, Ray not yet in."""
    global clock, act, ending_id, light_level, power_on
    global px, py, yaw, health, story_retry_req, game_state, story_photo_seen, ui_retry_requested
    story_retry_req = 0
    ui_retry_requested = 0
    clock = C_CLOSE
    ending_id = 0
    light_level = 0
    power_on = 1
    npc_clear()                  # removes NPCs, resets npc_caught / npc_ray_calmed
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
    """Notes (0..3) and the radio (4) become tasks' extra spots with prompts."""
    global story_spots_ok
    story_spots_ok = 1
    story_spot_kind.clear()
    for k in range(len(NOTE_SPOT_X)):
        story_spot_kind.append(task_add_spot(NOTE_SPOT_X[k], NOTE_SPOT_Y[k], NOTE_SPOT_Z[k], NOTE_SPOT_LABEL[k]))
    story_spot_kind.append(task_add_spot(RADIO_X, RADIO_Y, 1.05, "[E] Radio"))


def story_spot_of(kind):
    """0..3 note, 4 radio, -1 not a story spot. Falls back to the crosshair hit point."""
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


def story_on_interact(kind, obj):
    global story_radio_on, story_radio_n
    if act == 4:
        return 0
    if story_is_phone(kind, obj):
        if story_phone == 1:
            story_answer()
        elif story_phone == 0:
            sfx("phone_pickup")
            ui_notify("Dial tone. You hang up.")
        return 1
    k = story_spot_of(kind)
    if k == 4:
        if story_radio_on == 1:
            story_radio_on = 0
            sfx("radio_off")
            ui_notify("Radio off")
        else:
            story_radio_on = 1
            sfx("radio_on")
            if power_on == 1:
                story_say(RADIO_SEGS[story_radio_n % len(RADIO_SEGS)])
                story_radio_n += 1
            else:
                story_say("radio_static")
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


def story_x_show_ending(title, body):
    ui_show_ending(title, body)       # ui sets game_state = "ending"
