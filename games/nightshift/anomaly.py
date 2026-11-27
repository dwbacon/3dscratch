"""Anomalies, dread, microsleep and strangers in corners (ANOMALY agent). ROUND3 sections 6-7.

The store slowly stops being a store. Each anomaly = one of Danny's things (the SOURCE,
kinds 160-175) placed somewhere + an EFFECT on the world. Fix: pick the source up
([E] Take it) and drop it in the LOST & FOUND box in the office ([E] at the box): the
effect snaps back (flicker + snap_back). A few are fixed in place ([E] at it), and the
figure that is only on camera is fixed by rebooting that camera (CCTV, hold R).
Some sources are camera-first: invisible in person until you've seen them on CCTV.

Public API (STORY drives pacing)
  anomaly_init()                 new game (integrator: call from core_new_game after tasks_init)
  anomaly_update()               frame loop, after tasks/jobs (game.py)
  anomaly_draw()                 after core_draw, before ui_draw (overlay: CCTV, dread, blink, HUD counter)
  anomaly_set_rate(per_min)      automatic spawns per minute (0 = only scripted); caps/director still apply
  anomaly_spawn(type)            type name (AN_NAMES), "subtle" (harmless cosmetic) or "any"; returns 1 if queued.
                                 The very first anomaly of the night is always the taught "raincoat".
  anomaly_clear_all()            revert every effect, remove every source (retry / new game)
  an_job_blocked(job)            JOBS: "register" | "coffee" | "phone" -> 1 (and Sam says why) if blocked
Globals: dread (0..100), anomaly_open, anomaly_fixed, an_block_register, an_block_coffee,
  an_block_phone, an_clock_stuck (HUD shows 2:14, the clock is held), an_faces (0..3),
  an_taught (first fix done), an_blink (1 while eyes are shut: microsleep), an_dead.
"""

from world import *
from kinds3 import *
from cctv import *

AN_NAMES = ["raincoat", "shoes", "drawing", "balloon", "doll", "poster", "toycar", "tv", "cans",
            "candles", "clock", "door", "chair", "figure", "handprint"]
AN_N = 15
AT_RAINCOAT, AT_SHOES, AT_DRAWING, AT_BALLOON, AT_DOLL, AT_POSTER, AT_TOYCAR, AT_TV, AT_CANS = 0, 1, 2, 3, 4, 5, 6, 7, 8
AT_CANDLES, AT_CLOCK, AT_DOOR, AT_CHAIR, AT_FIGURE, AT_HAND = 9, 10, 11, 12, 13, 14
AN_KIND = [K_AN_JACKET, K_AN_SHOES, K_AN_DRAWING, K_AN_BALLOON, K_AN_DOLL, K_AN_PHOTO_WALL, K_AN_TOYCAR,
           K_AN_TV, K_AN_STACK, K_AN_CANDLES, K_AN_CLOCK, K_AN_EXTRA_DOOR, K_AN_CHAIR, K_AN_FIGURE,
           K_AN_HANDPRINT]
# 1 = Lost & Found, 2 = [E] in place, 3 = reboot the camera
AN_FIX = [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 3, 2]
AN_HEAVY = [1, 1, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0]       # changes the map / lights
AN_SUBTLE = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1]
# random picks need AN_OK[t] >= act * 2 - 2 (>= 7 when "subtle" is asked): -9 never (the raincoat is
# scripted), 1 = act 1 only (needs customers), 6 = any act, 7 = any act and subtle
AN_OK = [-9, 6, 6, 6, 1, 1, 6, 6, 6, 6, 6, 6, 7, 6, 7]
AN_CAMOK = [0, 0, 0, 0, 1, 0, 1, 1, 0, 1, 0, 0, 0, 0, 0]       # may be camera-first
AN_DREAD = [0.06, 0.06, 0.06, 0.06, 0.045, 0.045, 0.045, 0.045, 0.045, 0.06, 0.05, 0.03, 0.012, 0.03, 0.012]
AN_PICKZ = [1.3, 0.1, 1.35, 1.0, 0.3, 1.4, 0.08, 1.15, 0.5, 0.2, 2.3, 1.2, 1.3, 1.5, 1.15]
AN_LINE = ["an_shelf", "an_shelf", "an_sealed", "an_loop", "an_faces", "an_double", "an_block_register",
           "an_block_phone", "an_block_coffee", "an_dark", "an_clock", "an_door", "an_chair", "an_figure_cam",
           "an_handprint"]
AN_PROMPT = ["[E] Take it", "[E] Take it", "[E] Take it down", "[E] Untie it", "[E] Take it", "[E] Take it down",
             "[E] Take it", "[E] Take it", "[E] Take one", "[E] Take them", "[E] Take it down",
             "[E] Open it", "[E] Put the chair back", "", "[E] Wipe it off"]
# source placements, 2 variants per type: index t * 2 + v (meters / deg; wall things: back on the wall face)
AN_SX = [20.8 * CELL, 20.8 * CELL, 17.5 * CELL, 11.0 * CELL, 12.5 * CELL, 25.5 * CELL, 25.5 * CELL, 29.5 * CELL,
         28.4 * CELL, 6.5 * CELL, 45 * CELL - 0.03, 3 * CELL + 0.03, 25.5 * CELL, 8.0 * CELL,
         40.2 * CELL, 3.6 * CELL, 6.5 * CELL, 30.0 * CELL, 30.0 * CELL, 44.5 * CELL,
         36.0 * CELL, 3 * CELL + 0.03, 45 * CELL - 0.02, 3 * CELL + 0.02, 35.0 * CELL, 3.6 * CELL,
         0, 0, 12.0 * CELL, 30.0 * CELL,
         26.0 * CELL, 9.0 * CELL, 20.5 * CELL, 17.0 * CELL, 40.0 * CELL, 12.0 * CELL, 14.0 * CELL, 20.0 * CELL]
AN_SY = [32 * CELL + 0.03, 32 * CELL + 0.03, 20.6 * CELL, 21.2 * CELL, 30 * CELL - 0.03, 30 * CELL - 0.03,
         33.5 * CELL, 32.6 * CELL, 26.5 * CELL, 29.4 * CELL, 22.0 * CELL, 25.0 * CELL, 40.5 * CELL, 36.0 * CELL,
         32.6 * CELL, 15.6 * CELL, 16.5 * CELL, 21.0 * CELL, 3.4 * CELL, 11.4 * CELL,
         31 * CELL - 0.03, 20.5 * CELL, 24.5 * CELL, 27.5 * CELL, 19.4 * CELL, 18.5 * CELL,
         0, 0, 14 * CELL + 0.03, 14 * CELL + 0.03,
         1.2 * CELL, 9.5 * CELL, 15.5 * CELL, 24.6 * CELL, 22.0 * CELL, 36.0 * CELL, 45.5 * CELL, 36.5 * CELL]
AN_SYAW = [90, 90, 30, 200, 270, 270, 0, 0, 180, 0, 180, 0, 40, 120, 90, 0, 0, 0, 90, 180,
           270, 0, 180, 0, 30, 0, 0, 0, 90, 90, 0, 0, 0, 0, 0, 0, 0, 0]
# (index 30 + camera: the camera-only figure, one standing spot in each camera's frame)
# strangers in corners (act 1): lot edge, cooler glass, aisle ends
AN_ST_X = [8.0 * CELL, 40.0 * CELL, 1.5 * CELL, 46.5 * CELL, 20.0 * CELL, 10.0 * CELL, 7.0 * CELL, 28.6 * CELL, 7.0 * CELL]
AN_ST_Y = [11.5 * CELL, 11.0 * CELL, 8.0 * CELL, 9.5 * CELL, 29.6 * CELL, 29.6 * CELL, 21.0 * CELL, 25.0 * CELL, 29.0 * CELL]
AN_FIX_LINES = ["an_fix_1", "an_fix_2", "an_fix_3", "an_fix_4"]
AN_DREAD_LV = [30, 50, 75, 999]
AN_DREAD_LINE = ["an_dread_30", "an_dread_50", "an_dread_75"]
AN_LF_X, AN_LF_Y = 34.7 * CELL, 39.2 * CELL       # fallback Lost & Found spot (office, inside the door)
AN_REACH = 1.7
AN_TY_WALL = LEGEND.index("w")
AN_GLITCH_C = [0xFF2040, 0x20FFE0, 0xF2F2EA, 0x000000]


with stage():
    declare(an_on=[], an_obj=[], an_var=[], an_cam1=[], an_seen=[], an_wait=[])


# ------------------------------------------------------------------ init / reset
def anomaly_init():
    global dread, anomaly_open, anomaly_fixed, an_rate, an_acc, an_block_register, an_block_coffee, an_block_phone
    global an_clock_stuck, an_clock_hold, an_faces, an_taught, an_blink, an_dead, an_ever, an_inited, an_last_clock
    global an_tt, an_to, an_ke, an_flash_t, an_blink_t, an_blink_cd, an_whisper_cd, an_line_cd, an_lbl, an_dbl
    global an_loop_on, an_loop_px, an_dark, an_fig_cam, an_fig_t, an_st_obj, an_st_t, an_st_cd, an_st_seen
    global an_hint_t, an_lf, an_mop_hidden, an_wrong_n, an_double_n, an_said, an_held_t
    dread = 0
    anomaly_open = 0
    anomaly_fixed = 0
    an_rate = 0
    an_acc = 0
    an_block_register = 0
    an_block_coffee = 0
    an_block_phone = 0
    an_clock_stuck = 0
    an_clock_hold = 0
    an_faces = 0
    an_taught = 0
    an_blink = 0
    an_dead = 0
    an_ever = 0
    an_inited = 1
    an_last_clock = clock
    an_tt = -1
    an_to = -1
    an_ke = 1
    an_flash_t = 0
    an_blink_t = 0
    an_blink_cd = 30
    an_whisper_cd = 20
    an_line_cd = 0
    an_lbl = -1
    an_dbl = -1
    an_loop_on = 0
    an_loop_px = px
    an_dark = 0
    an_fig_cam = -1
    an_fig_t = 0
    an_st_obj = -1
    an_st_t = 0
    an_st_cd = 140
    an_st_seen = 0
    an_hint_t = -1
    an_mop_hidden = 0
    an_wrong_n = cust_wrong_served
    an_double_n = cust_double_served
    an_said = 0
    an_held_t = 0
    an_on = [0] * AN_N           # 0 off, 1 pending (waiting for a good moment), 2 open
    an_obj = [-1] * AN_N
    an_var = [0] * AN_N
    an_cam1 = [0] * AN_N         # camera-first
    an_seen = [0] * AN_N
    an_wait = [0] * AN_N
    cctv_init()
    an_lf = -1
    for i in range(len(obj_k)):
        if obj_k[i] == K_LOST_FOUND:
            an_lf = i
    if an_lf < 0:
        an_lf = spawn_obj(K_LOST_FOUND, AN_LF_X, AN_LF_Y, 0)


def anomaly_clear_all():
    """Every effect reverted, every source gone (story_retry / new game)."""
    global anomaly_open, an_acc, an_st_obj
    for t in range(AN_N):
        if an_on[t] == 2:
            an_revert(t)
        an_on[t] = 0
    anomaly_open = 0
    an_acc = 0
    if an_st_obj >= 0:
        free_obj(an_st_obj)
        an_st_obj = -1


def anomaly_set_rate(per_min):
    global an_rate
    an_rate = per_min


# ------------------------------------------------------------------ spawning
def an_cap():
    """Most anomalies open at once (ROUND3 7: 1 before 11:30 PM, 2 until close, 3-5 after hours)."""
    if act >= 3:
        return min(5, 3 + math.floor(max(0, clock - 540) / 40))
    return 1 if clock < 330 else 2


def an_count(heavy):
    n = 0
    for t in range(AN_N):
        if an_on[t] > 0 and AN_HEAVY[t] >= heavy:
            n += 1
    return n


def anomaly_spawn(type_name):
    """Queue an anomaly; it opens at a good moment (eyes shut / out of sight). 1 if queued."""
    global an_ever
    t = -1
    if an_ever == 0:
        t = AT_RAINCOAT                     # the first one is always the taught raincoat
    elif type_name in AN_NAMES:
        t = AN_NAMES.index(type_name)
    else:
        k = random.randint(0, AN_N - 1)
        for j in range(AN_N):
            u = (k + j) % AN_N
            if t < 0 and an_on[u] == 0 and AN_OK[u] >= (7 if type_name == "subtle" else act * 2 - 2):
                if AN_HEAVY[u] == 0 or an_count(1) < (2 if act >= 3 else 1):
                    t = u
    if t < 0 or an_on[t] != 0 or (t != AT_RAINCOAT and an_count(0) >= an_cap()):
        return 0
    an_ever = 1
    an_on[t] = 1
    an_wait[t] = 0
    an_var[t] = 0 if t == AT_RAINCOAT else (random.randint(0, CC_N - 1) if t == AT_FIGURE else random.randint(0, 1))
    an_cam1[t] = 1 if AN_CAMOK[t] == 1 and act >= 2 and random.random() < 0.5 else 0
    return 1


def an_si(t):
    """Index of type t's current source spot in AN_SX / AN_SY / AN_SYAW."""
    return 30 + an_var[t] if t == AT_FIGURE else t * 2 + an_var[t]


def an_sees(ox, oy, oz, oyaw, cone, maxd, x, y, z):
    """1 if (x, y, z) is within maxd m and cone deg of the view from (ox, oy, oz, oyaw) with nothing in
    between (runtime map). Leaves the distance in an_d and the angle off-centre in an_a."""
    global an_d, an_a
    dx = x - ox
    dy = y - oy
    an_d = math.sqrt(dx * dx + dy * dy)
    an_a = abs((atan2d(dy, dx) - oyaw + 540) % 360 - 180)
    if an_d > maxd or an_a > cone:
        return 0
    n = math.ceil(an_d / (CELL * 0.5))
    for k in range(1, n):
        f = k / n
        c = math.floor((oy + dy * f) / CELL) * MAP_W + math.floor((ox + dx * f) / CELL)
        if c >= 0 and c < NC:
            if map_lo(c) > oz + (z - oz) * f - 0.02:
                return 0
    return 1


def an_player_sees(x, y, z, cone, maxd):
    if task_cctv_on == 1:
        return 0
    return an_sees(px, py, pz, yaw, cone, maxd, x, y, z)


def an_can_apply(t):
    """The effect may switch on now (nobody standing where a shelf or wall appears)."""
    if t == AT_RAINCOAT:
        x0, y0, x1, y1 = 4, 35, 20, 35
    elif t == AT_SHOES:
        x0, y0, x1, y1 = 8, 24, 27, 25
    elif t == AT_DRAWING:
        x0, y0, x1, y1 = 22, 36, 28, 41
    elif t == AT_POSTER:
        return 1 if npc_waiting_at_register() >= 0 else 0
    else:
        return 1
    if (x0 - 1) * CELL < px < (x1 + 2) * CELL and (y0 - 1) * CELL < py < (y1 + 2) * CELL:
        return 0
    return 1 if npc_people_near((x0 + x1 + 1) * CELL / 2, (y0 + y1 + 1) * CELL / 2,
                                ((x1 - x0) + (y1 - y0) + 4) * CELL / 2) == 0 else 0


def an_apply(t, on):
    """Switch type t's effect on (1) or off (0: snap back)."""
    global an_mop_hidden, an_loop_on, an_loop_px, an_faces, an_block_register, an_block_phone, an_block_coffee
    global an_dark, an_clock_stuck, an_clock_hold, an_dbl
    if t == AT_RAINCOAT:
        # the raincoat hangs where the mop should be; the stock shelving beside it slides one cell
        shelf_shift(3, 0, on)
        if on == 1 and held != "mop" and abs(obj_x[task_o_mop] - SPOT_MOP_X) + abs(obj_y[task_o_mop] - SPOT_MOP_Y) < 0.6:
            an_mop_hidden = 1
            obj_hide[task_o_mop] = 1
        if on == 0 and an_mop_hidden == 1:
            an_mop_hidden = 0
            obj_hide[task_o_mop] = 0
    elif t == AT_SHOES:
        shelf_shift(1, 0, on * 2)
    elif t == AT_DRAWING:
        if on == 1:
            set_door(3, 0)
            map_set_cell(22, 37, AN_TY_WALL)
            map_set_cell(22, 38, AN_TY_WALL)
        else:
            map_restore_cell(22, 37)
            map_restore_cell(22, 38)
    elif t == AT_BALLOON:
        an_loop_on = on
        an_loop_px = px
    elif t == AT_DOLL:
        an_faces = random.randint(1, 3) * on
        cust_wrong_faces(an_faces)
    elif t == AT_POSTER:
        an_dbl = npc_spawn_double(npc_waiting_at_register()) if on == 1 else -1
    elif t == AT_TOYCAR:
        an_block_register = on
    elif t == AT_TV:
        an_block_phone = on
    elif t == AT_CANS:
        an_block_coffee = on
    elif t == AT_CANDLES:
        if on == 1:
            an_dark = 1 + an_var[t]          # breaker zone + 1: 1 sales floor, 2 back room
        zone_set_power(an_dark - 1, 1 - on)
        if on == 0:
            an_dark = 0
    elif t == AT_CLOCK:
        an_clock_stuck = on
        an_clock_hold = clock


def an_open(t):
    global anomaly_open, dread
    i = an_si(t)
    o = spawn_obj(AN_KIND[t], AN_SX[i], AN_SY[i], AN_SYAW[i])
    an_obj[t] = o
    if t == AT_FIGURE:
        obj_yaw[o] = atan2d(CC_Y[an_var[t]] - obj_y[o], CC_X[an_var[t]] - obj_x[o])
    if an_cam1[t] == 1 or t == AT_FIGURE:
        obj_hide[o] = 1
    an_apply(t, 1)
    an_on[t] = 2
    an_seen[t] = 0
    an_wait[t] = 0
    anomaly_open += 1
    dread = min(100, dread + 2)
    sfx("anomaly_appear")


def an_revert(t):
    """Effect off, source gone (also out of Sam's hands)."""
    global held, task_held_obj
    an_apply(t, 0)
    o = an_obj[t]
    if o >= 0:
        if held == "danny" and task_held_obj == o:
            held = ""
            task_held_obj = -1
        free_obj(o)
    an_obj[t] = -1


def an_fixed(t):
    """The thing is back where it belongs."""
    global anomaly_open, anomaly_fixed, dread, an_flash_t, an_taught
    an_revert(t)
    an_on[t] = 0
    anomaly_open = max(0, anomaly_open - 1)
    anomaly_fixed += 1
    dread = max(0, dread - 15)
    an_flash_t = 0.55
    sfx("snap_back")
    sfx("flicker")
    an_say("an_fix_first" if an_taught == 0 else AN_FIX_LINES[anomaly_fixed % 4], 1 - an_taught)
    an_taught = 1
    story_event("anomaly_fixed", AN_NAMES[t])


def an_say(line_id, force):
    global an_line_cd
    if force == 1 or an_line_cd <= 0:
        play_line(line_id)
        an_line_cd = 9


def an_seen_now(t, line_id):
    if an_seen[t] == 0:
        an_seen[t] = 1
        an_say(line_id, 1)
        story_event("anomaly_seen", AN_NAMES[t])


# ------------------------------------------------------------------ per frame
def anomaly_update():
    global dread, an_acc, an_ke, an_flash_t, an_line_cd, an_lbl, prompt, task_ke, an_tt, an_to
    global an_last_clock, clock, an_hint_t, an_held_t
    if an_inited != 1 or (act == 1 and clock < an_last_clock - 30) or obj_k[an_lf] != K_LOST_FOUND:
        anomaly_init()
    an_last_clock = clock
    an_flash_t -= dt
    an_line_cd -= dt
    if an_clock_stuck == 1:
        clock = an_clock_hold                   # time stops advancing (the HUD shows 2:14)
    # scheduled spawns (STORY sets the rate; it also scripts single ones)
    if an_rate > 0:
        an_acc = min(1, an_acc + an_rate / 60 * dt)
        if an_acc >= 1 and an_count(0) < an_cap() and director_can_anomaly() == 1:
            an_acc = 1 - anomaly_spawn("any")
    if an_ever == 0 and act == 1 and clock >= 305:
        anomaly_spawn("raincoat")               # the story never asked: teach it anyway
    an_microsleep()
    for t in range(AN_N):
        if an_on[t] == 1:
            # pending -> open at a good moment: eyes shut, or the spot is out of sight
            an_wait[t] += dt
            if an_can_apply(t) == 1:
                i = an_si(t)
                if an_blink == 1 or t == AT_FIGURE or an_wait[t] > 30 or \
                        an_player_sees(AN_SX[i], AN_SY[i], 1.0, 50, 16) == 0:
                    an_open(t)
            elif an_wait[t] > 90:
                an_on[t] = 0                    # never found a good moment
        elif an_on[t] == 2:
            an_update_open(t)
    if an_dark > 0:
        if zone_power[an_dark - 1] == 1:
            zone_set_power(an_dark - 1, 0)      # the breaker won't help
    an_loop()
    an_strangers()
    an_dread_update()
    # targeting: Danny's things + the Lost & Found box; while we have a target tasks never sees E
    k = 1 if key_pressed("e") or task_sim == "e" else 0
    pe = 1 if k == 1 and an_ke == 0 and cust_busy != 1 else 0
    an_ke = k
    an_tt = -1
    an_lbl = -1
    if task_cctv_on == 1:
        return
    best = 9999
    for t in range(AN_N):
        o = an_obj[t]
        if an_on[t] == 2 and AN_FIX[t] != 3 and o >= 0:
            if obj_hide[o] == 0:
                if an_player_sees(obj_x[o], obj_y[o], obj_z[o] + AN_PICKZ[t], 16, 5) == 1:
                    if AN_FIX[t] == 1:
                        an_lbl = o              # "SOMETHING OF DANNY'S" over it
                    if an_d < AN_REACH and an_a + an_d * 4 < best:
                        best = an_a + an_d * 4
                        an_tt = t
                        an_to = o
    if an_player_sees(obj_x[an_lf], obj_y[an_lf], obj_z[an_lf] + 0.4, 20, AN_REACH) == 1:
        if an_a + an_d * 4 < best:
            an_tt = 99
    if an_tt == 99:
        prompt = "[E] Put it in the Lost & Found" if held == "danny" else "LOST & FOUND"
    elif an_tt >= 0:
        prompt = AN_PROMPT[an_tt] if held == "" or AN_FIX[an_tt] != 1 else "Hands full"
    elif held == "danny" and (prompt == "" or prompt == "[Q] Put down"):
        prompt = "[Q] Put down   (Lost & Found: office)"
    if an_tt >= 0:
        task_ke = 1
        if pe == 1:
            an_interact()
    if held == "danny" and an_taught == 0:
        an_held_t += dt
        if an_held_t > 25 and an_hint_t < 0:
            an_hint_t = 0
            an_say("an_hint_lf", 1)


def an_interact():
    global held, task_held_obj, px, py, yaw, pitch, an_blink_t
    t = an_tt
    if t == 99:
        if held == "danny":
            for j in range(AN_N):
                if an_on[j] == 2 and an_obj[j] == task_held_obj:
                    an_fixed(j)
            if held == "danny":                 # a Danny thing from an anomaly cleared some other way
                free_obj(task_held_obj)
                held = ""
                task_held_obj = -1
        else:
            ui_notify("LOST & FOUND: odd gloves, a phone charger, a little yellow boot.")
    elif AN_FIX[t] == 1:
        if held == "":
            task_pick(an_to, "danny", "pickup")
            an_say("an_take_1" if anomaly_fixed % 2 == 0 else "an_take_2", 0)
    else:
        an_fixed(t)
        if t == AT_DOOR:
            # a short wrong corridor, and back: you come out at the dead end of the back hallway
            px = 31.5 * CELL
            py = 40.8 * CELL
            yaw = 270
            pitch = 0
            an_blink_t = 1.0
            an_say("an_door", 1)


def an_update_open(t):
    """Open anomaly upkeep: camera-first visibility, 'seen' events, the camera-only figure, doubles."""
    global an_fig_cam, an_fig_t, dread, an_dbl, an_hint_t
    o = an_obj[t]
    if o < 0 or (held == "danny" and task_held_obj == o):
        return
    x = obj_x[o]
    y = obj_y[o]
    z = obj_z[o] + AN_PICKZ[t]
    cam = cctv_sees(x, y, z)
    if t == AT_FIGURE:
        obj_hide[o] = 1 - task_cctv_on
        an_fig_t += dt
        if cam == 1:
            dread = min(100, dread + 4 * dt)
            an_fig_cam = task_cctv_cam
            an_fig_t = 0
            an_seen_now(t, "an_figure_cam")
        if cc_rebooted >= 0 and cc_rebooted == an_fig_cam and an_fig_t < 4:
            an_fig_cam = -1
            if random.random() < 0.65:
                an_fixed(t)
                an_say("an_figure_gone", 1)
            else:
                an_var[t] = (an_var[t] + random.randint(1, CC_N - 1)) % CC_N
                obj_x[o] = AN_SX[an_si(t)]
                obj_y[o] = AN_SY[an_si(t)]
                obj_yaw[o] = atan2d(CC_Y[an_var[t]] - obj_y[o], CC_X[an_var[t]] - obj_x[o])
                an_say("an_figure_moved", 1)
        return
    if an_cam1[t] == 1 and an_seen[t] == 0:
        obj_hide[o] = 1 - task_cctv_on        # only on the monitor until you've seen it there
        if cam == 1:
            an_seen_now(t, "an_seen_cam")
        else:
            an_wait[t] += dt
            if an_wait[t] > 45 and an_hint_t < 0:
                an_hint_t = 0
                an_say("an_cam_hint", 0)
        return
    obj_hide[o] = 0
    if cam == 1 or an_player_sees(x, y, z, 40, 5.5) == 1:
        an_seen_now(t, "an_raincoat_seen" if t == AT_RAINCOAT else AN_LINE[t])
    if t == AT_POSTER and an_dbl < 0:
        if npc_waiting_at_register() >= 0:
            an_dbl = npc_spawn_double(npc_waiting_at_register())


def an_loop():
    """Loop hallway: walking west through the back room puts you back where you came in."""
    global px, cam_x, an_loop_px
    if an_loop_on == 1 and an_loop_px >= 21 * CELL and px < 21 * CELL and 31.5 * CELL < py < 37 * CELL:
        if walkable(px + 7 * CELL, min(34.6 * CELL, py), RADIUS) == 1:
            px += 7 * CELL
            cam_x = px
            an_say("an_loop", 0)
    an_loop_px = px


# ------------------------------------------------------------------ dread
def an_dread_update():
    global dread, an_wrong_n, an_double_n, an_dead, an_whisper_cd, yaw, cam_yaw, an_said
    dread += (cust_wrong_served - an_wrong_n) * 8 + (cust_double_served - an_double_n) * 10
    rise = 0
    an_wrong_n = cust_wrong_served
    an_double_n = cust_double_served
    for t in range(AN_N):
        if an_on[t] == 2:
            rise += AN_DREAD[t]
    if light_level == 0 and an_dark == 0:
        rise -= 0.04                            # falls slowly in the light
    if story_radio_music == 1:
        rise -= 0.06                            # and with music
    if act >= 3 and light_level >= 2:
        rise += 0.02
    dread = max(0, min(100, dread + rise * dt))
    if dread >= 30:
        an_whisper_cd -= dt
        if an_whisper_cd <= 0:
            an_whisper_cd = random.uniform(16, 38) * (1.3 - dread / 130)
            sfx("whisper")
    # 30 vignette + whispers, 50 drift + glitches, 75 can't work + Ray hunts (STORY), 100 dies (STORY)
    if dread >= AN_DREAD_LV[an_said]:
        an_say(AN_DREAD_LINE[an_said], 1)
        an_said += 1
    if an_said > 0 and dread < AN_DREAD_LV[an_said - 1] - 8:
        an_said -= 1
    if dread >= 50 and task_cctv_on == 0:
        yaw += sind(timer() * 41) * sind(timer() * 13 + 1) * (dread - 50) / 50 * 14 * dt
        cam_yaw = yaw
    if dread >= 100 and an_dead == 0:
        an_dead = 1
        story_dread_death()


def an_job_blocked(job):
    """JOBS calls this before a register / coffee / phone action: 1 = refuse (Sam says why)."""
    b = ""
    if job == "register" and an_block_register == 1:
        b = "an_block_register"
    elif job == "coffee" and an_block_coffee == 1:
        b = "an_block_coffee"
    elif job == "phone" and an_block_phone == 1:
        b = "an_block_phone"
    elif dread >= 75 and job != "coffee":
        b = "an_shaking"
    if b == "":
        return 0
    an_say(b, 0)
    return 1


# ------------------------------------------------------------------ microsleep
def an_microsleep():
    """Tired eyes shut for about a second; new anomalies like to appear while they're shut."""
    global an_blink_t, an_blink_cd, an_blink
    an_blink_t -= dt
    an_blink = 1 if 0.25 < an_blink_t < 0.8 else 0
    if an_blink_t <= 0 and tiredness >= 70 and task_cctv_on == 0:
        an_blink_cd -= dt
        if an_blink_cd <= 0:
            an_blink_t = 1.05
            an_blink_cd = random.uniform(18, 40) * (1.4 - (tiredness - 70) / 50)
            sfx("blink")


# ------------------------------------------------------------------ strangers in corners (act 1)
def an_strangers():
    """A figure at the edge of the lot, a face by the cooler glass, someone at the end of an aisle:
    seen only from the corner of the eye, gone when you look straight at it or walk up."""
    global an_st_obj, an_st_t, an_st_cd, an_st_seen, dread
    o = an_st_obj
    if o >= 0:
        an_st_t -= dt
        if an_player_sees(obj_x[o], obj_y[o], 1.6, 38, 30) == 1:
            an_st_seen += dt
            if an_a < 13:
                an_st_t = 0
        if an_st_t <= 0 or an_d < 3.5:
            if an_st_seen > 0.25:
                dread = min(100, dread + 3)
                an_say("an_stranger_1" if random.random() < 0.5 else "an_stranger_2", 0)
                story_event("stranger", 0)
            free_obj(o)
            an_st_obj = -1
            an_st_cd = random.uniform(200, 340)
        return
    if act != 1 or clock < 200:
        return
    if story_glimpse_t > 0 or npc_ray_mode != "off":
        an_st_cd = max(an_st_cd, 60)           # never on top of a Ray glimpse
    an_st_cd -= dt
    if an_st_cd <= 0:
        an_st_cd = 6
        s = random.randint(0, len(AN_ST_X) - 1)
        # somewhere you could see, but aren't looking (> 55 deg off the view centre)
        if an_player_sees(AN_ST_X[s], AN_ST_Y[s], 1.6, 360, 20) == 1 and an_a > 55 and an_d > 6:
            an_st_obj = spawn_obj(K_AN_FIGURE, AN_ST_X[s], AN_ST_Y[s], atan2d(py - AN_ST_Y[s], px - AN_ST_X[s]))
            an_st_t = 30
            an_st_seen = 0


# ------------------------------------------------------------------ drawing
def anomaly_draw():
    if task_cctv_on == 1:
        cctv_draw()
    else:
        if dread >= 30:
            ui_vignette(min(1.4, (dread - 25) / 50), 0x1A0006)
        if dread >= 50 and random.random() < (dread - 50) / 50 * 0.22:
            for j in range(3):
                y = random.randint(-170, 170)
                ui_bar(-240, random.randint(-100, 240), y, random.randint(2, 9),
                       ui_argb(0.5, AN_GLITCH_C[random.randint(0, 3)]))
        if an_lbl >= 0:
            screen_point(obj_x[an_lbl], obj_y[an_lbl], obj_z[an_lbl] + 1.0)
            if sp_d > 0:
                draw_text_center("SOMETHING OF DANNY'S", sp_x, min(150, max(-120, sp_y + 14)), 1, 0xFFC060)
    if an_taught == 1 and anomaly_open > 0:
        draw_text_right("STORE IS WRONG: " + str(anomaly_open), 228, 116, 1, 0xFF7A6A)
    if an_flash_t > 0:
        ui_overlay(ui_argb(0.5, 0xFFFFF0 if math.floor(an_flash_t * 20) % 2 == 0 else 0))
    if an_blink_t > 0:
        lid = min(1, min((1.05 - an_blink_t) / 0.25, an_blink_t / 0.25)) * 190
        pen_set_color(0x000000)
        pen_set_size(lid * 2 + 1)
        go_to_xy(-240 - lid, 180)
        pen_down()
        set_x(240 + lid)
        pen_up()
        go_to_xy(-240 - lid, -180)
        pen_down()
        set_x(240 + lid)
        pen_up()
