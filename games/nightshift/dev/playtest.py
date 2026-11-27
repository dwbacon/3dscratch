"""Playtest bot: a scripted player plays a whole night through the real game code.

  bin/scratchpy run games/nightshift/dev/playtest.py --frames 60000 --full --answer danny
  (or python3 games/nightshift/dev/run_playtest.py danny  -- same, with a longer wall-clock limit)

Variants (--answer): danny (default) | dawn | caught | arrested.

The game loop is game.py's, with the same modules and core.py's flow (New Game is
requested through ui_new_game_requested, exactly like the title menu). Nothing is
skipped: no story_auto, no direct task_finish. The bot only does what a player can:
  * walks (px/py at walking speed along a grid path, collision with walkable()),
  * looks (yaw/pitch), crouches, runs,
  * presses E / Q / R / F / A / D through `task_sim` (the same edge-detected path as
    the keyboard in tasks.py). Gil's "[E] Talk him down" is read by core.py from the
    real keyboard only, so the bot mirrors core.py: when it presses E while core.py
    shows that prompt, it calls npc_calm(npc_gil) (see PLAYTEST.md / integrator note).
It knows where Ray is (npc_ray_x/y) the way a player watching the CCTV would.
render_world() is skipped by default (headless speed); everything else runs.

Prints a timeline: story log, objective changes, task flags, act changes, bot actions,
periodic status lines and the ending.
"""

import math
from ..world import *
from ..engine import *
from ..player import *
from ..font import *
from ..ui import *
from ..audio import *
from ..npc import *
from ..tasks import *
from ..story import *
from ..core import *

BOT_RENDER = 0                 # 1 = also draw the 3D view every frame (slow headless)
BOT_STATUS_EVERY = 30          # game minutes between status lines
GIL_PROMPT = "[E] Talk him down   [Q] Tell him to leave"
# hiding spots for the evade strategy (cells): office NE, office SE, back room W, restroom,
# sales floor NW, sales floor SE, back room SE
HIDE_X = [c * CELL for c in [43.5, 43.5, 8.5, 25, 6.5, 44, 30.5]]
HIDE_Y = [c * CELL for c in [32.5, 41.5, 36.5, 39.5, 14.5, 29.5, 41.5]]
N_HIDE = 7


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


# ------------------------------------------------------------------ bot helpers

def bot_log(text):
    print(f"[{story_clock_text()}] BOT {text}")


def bot_look(x, y, z):
    global yaw, pitch
    dx = x - px
    dy = y - py
    yaw = atan2d(dy, dx)
    pitch = max(-42, min(42, atan2d(z - pz, math.sqrt(dx * dx + dy * dy))))


def bot_cam():
    global cam_x, cam_y, cam_z, cam_yaw, horizon
    cam_x = px
    cam_y = py
    cam_z = pz
    cam_yaw = yaw
    horizon = -tand(pitch) * PROJ


def bot_press(k):
    """Press a key for one frame (task_sim), leaving key-up frames between presses."""
    global task_sim, bot_key_cd, bot_pressed
    if bot_key_cd <= 0:
        task_sim = k
        bot_pressed = k
        bot_key_cd = 0.3


def bot_target_ok(want, wobj):
    if want < 0:
        return 1
    if task_tk == want and (wobj < 0 or task_to == wobj):
        return 1
    return 0


def bot_find_stand(x, y, z, want, wobj):
    """bot_sx/bot_sy: a reachable walkable spot from which tasks would target (x, y, z)."""
    global bot_sx, bot_sy, px, py, yaw, pitch, bot_stand_ok
    spx = px
    spy = py
    syaw = yaw
    spit = pitch
    pc = npc_snap(npc_cell(px, py))
    base = npc_field(pc) * NCELL
    best = 99999
    bot_sx = x
    bot_sy = y
    bot_stand_ok = 0
    for r in range(6):
        d = 0.55 + r * 0.2
        for a in range(16):
            sx = x + cosd(a * 22.5) * d
            sy = y + sind(a * 22.5) * d
            if walkable(sx, sy, RADIUS + 0.03) == 1 and (sx - bot_bad_x) ** 2 + (sy - bot_bad_y) ** 2 > 0.12:
                c = npc_cell(sx, sy)
                if c >= 0:
                    pd = npc_fd[base + c]
                    if pd >= 0:
                        px = sx
                        py = sy
                        bot_look(x, y, z)
                        task_find_target()
                        if bot_target_ok(want, wobj) == 1:
                            score = pd * CELL + d * 3
                            if score < best:
                                best = score
                                bot_sx = sx
                                bot_sy = sy
                                bot_stand_ok = 1
    px = spx
    py = spy
    yaw = syaw
    pitch = spit
    task_find_target()
    if bot_stand_ok == 0:
        bot_log(f"no stand spot for target kind {want} at ({round(x, 1)}, {round(y, 1)})")


def bot_open_door(d):
    """Aim at door d and press E when tasks targets it."""
    global bot_door_t, px, py
    bot_look(DOOR_X[d], DOOR_Y[d], 1.2)
    bot_cam()
    task_find_target()
    if task_tk == TS_DOOR + d:
        if bot_key_cd <= 0:
            bot_log(f"opens door {d}")
        bot_press("e")
        bot_door_t = 0
    else:
        bot_door_t += dt
        if bot_door_t > 3:
            bot_log(f"BUG? can't target door {d} (tk {task_tk}); stepping closer")
            bot_door_t = 0
            px = px + (DOOR_X[d] - px) * 0.3
            py = py + (DOOR_Y[d] - py) * 0.3


def bot_make_grid():
    """Cells whose centre a player (RADIUS) can stand on, all doors counted open."""
    global bot_fd_target
    for d in range(N_DOORS):
        bot_door_save[d] = door_open[d]
        door_open[d] = 1
    for i in range(len(obj_k)):           # people move: they are not walls
        bot_hide_save[i] = obj_hide[i]
        k = obj_k[i]
        if k == 0 or k == 1 or k == 3 or (k >= 21 and k <= 24):
            obj_hide[i] = 1
    for c in range(NCELL):
        bot_grid[c] = walkable((c % MAP_W + 0.5) * CELL, (math.floor(c / MAP_W) + 0.5) * CELL, RADIUS - 0.03)
        if DOOR_ID[c] == 0:
            bot_grid[c] = 0                # the front doors never let you out (story rule)
    for d in range(N_DOORS):
        door_open[d] = bot_door_save[d]
    for i in range(len(obj_k)):
        obj_hide[i] = bot_hide_save[i]
    bot_fd_target = -1


def bot_snap(c):
    if c < 0:
        return -1
    if bot_grid[c] == 1:
        return c
    cx = c % MAP_W
    cy = math.floor(c / MAP_W)
    for r in range(1, 4):
        for k in range(8):
            nx = cx + NPC_DX[k] * r
            ny = cy + NPC_DY[k] * r
            if nx >= 0 and ny >= 0 and nx < MAP_W and ny < MAP_H:
                if bot_grid[ny * MAP_W + nx] == 1:
                    return ny * MAP_W + nx
    return -1


def bot_bfs(tc):
    """4-connected distance field to cell tc over bot_grid."""
    global bot_fd_target
    bot_fd_target = tc
    for i in range(NCELL):
        bot_fd[i] = -1
    if tc < 0:
        return
    bot_fd[tc] = 0
    bot_q[0] = tc
    head = 0
    tail = 1
    while head < tail:
        c = bot_q[head]
        head += 1
        d = bot_fd[c] + 1
        for k in range(4):
            m = c + NPC_DY[k] * MAP_W + NPC_DX[k]
            if m >= 0 and m < NCELL:
                if bot_grid[m] == 1 and bot_fd[m] == -1:
                    bot_fd[m] = d
                    bot_q[tail] = m
                    tail += 1


def bot_best(c):
    """direction 0..7 descending bot_fd from c (no corner cutting), or -1."""
    bd = bot_fd[c]
    cx = c % MAP_W
    cy = math.floor(c / MAP_W)
    best = -1
    bg = 0
    for k in range(8):
        nx = cx + NPC_DX[k]
        ny = cy + NPC_DY[k]
        if nx >= 0 and ny >= 0 and nx < MAP_W and ny < MAP_H:
            nd = bot_fd[ny * MAP_W + nx]
            if nd >= 0:
                g = bd - nd
                if k >= 4:
                    g = g * 0.7071
                    if bot_fd[cy * MAP_W + nx] < 0 or bot_fd[ny * MAP_W + cx] < 0:
                        g = 0
                if g > bg:
                    bg = g
                    best = k
    return best


def bot_walk(x, y, speed):
    """Walk toward (x, y) along the grid path; 1 = arrived. Opens closed doors on the way."""
    global px, py, yaw, pitch, moving, noise, running, bot_stuck_t, bot_stucks
    dx = x - px
    dy = y - py
    dist = math.sqrt(dx * dx + dy * dy)
    if dist < 0.1:
        return 1
    c = npc_cell(px, py)
    tc = bot_snap(npc_cell(x, y))
    ax = x
    ay = y
    if dist > CELL * 0.9 and c >= 0 and tc >= 0:
        if bot_fd_target != tc:
            bot_bfs(tc)
        if bot_fd[c] < 0:
            # standing off the grid (next to a prop): head for the nearest neighbour cell that
            # leads to the target; if none, walk straight at it
            cx = c % MAP_W
            cy = math.floor(c / MAP_W)
            bn = -1
            bnd = 99999
            for k in range(8):
                n2 = (cy + NPC_DY[k]) * MAP_W + cx + NPC_DX[k]
                if n2 >= 0 and n2 < NCELL:
                    if bot_fd[n2] >= 0 and bot_fd[n2] < bnd:
                        bnd = bot_fd[n2]
                        bn = n2
            if bn >= 0:
                ax = (bn % MAP_W + 0.5) * CELL
                ay = (math.floor(bn / MAP_W) + 0.5) * CELL
        elif bot_fd[c] > 0:
            k = bot_best(c)
            if k >= 0:
                c1 = c + NPC_DY[k] * MAP_W + NPC_DX[k]
                dr = npc_door_closed(c1)
                if dr >= 0:
                    bot_open_door(dr)
                    return 0
                ax = (c1 % MAP_W + 0.5) * CELL
                ay = (math.floor(c1 / MAP_W) + 0.5) * CELL
                if bot_best(c1) == k:
                    c2 = c1 + NPC_DY[k] * MAP_W + NPC_DX[k]
                    if npc_door_closed(c2) < 0 and bot_fd[c2] >= 0:
                        ax = (c2 % MAP_W + 0.5) * CELL
                        ay = (math.floor(c2 / MAP_W) + 0.5) * CELL
    mdx = ax - px
    mdy = ay - py
    md = math.sqrt(mdx * mdx + mdy * mdy) + 0.0001
    step = min(speed * dt, md)
    mx = mdx / md * step
    my = mdy / md * step
    ox = px
    oy = py
    xok = walkable(px + mx, py, RADIUS)
    if xok == 1:
        px += mx
    yok = walkable(px, py + my, RADIUS)
    if yok == 1:
        py += my
    # blocked on one axis (door frame, shelf corner): line up with the waypoint on the other
    if xok == 0 and abs(ay - py) > 0.01:
        sy = max(-step, min(step, ay - py))
        if walkable(px, py + sy, RADIUS) == 1:
            py += sy
    if yok == 0 and abs(ax - px) > 0.01:
        sx = max(-step, min(step, ax - px))
        if walkable(px + sx, py, RADIUS) == 1:
            px += sx
    yaw = atan2d(mdy, mdx)
    pitch = 0
    moving = 1
    running = 1 if speed > WALK + 0.1 else 0
    noise = max(noise, 60 if running == 1 else (8 if crouching == 1 else 25))
    if dt <= 0:
        return 0
    if abs(px - ox) + abs(py - oy) < step * 0.3:
        bot_stuck_t += dt
        if bot_stuck_t > 1.5:
            bot_stuck_t = 0
            bot_stucks += 1
            bot_log(f"STUCK at ({round(px, 2)}, {round(py, 2)}) going to ({round(ax, 2)}, {round(ay, 2)}); re-gridding + nudge.")
            bot_make_grid()
            px = px + mdx * 0.5
            py = py + mdy * 0.5
    else:
        bot_stuck_t = 0
    return 0


def bot_goal(gid, x, y, z, want, wobj, key):
    """Go to a spot that targets (x, y, z) as kind `want` (obj wobj) and press `key`.
    Returns 1 on the frames the key was pressed while targeting it."""
    global bot_gid, bot_goal_t, bot_bad_x, bot_bad_y
    if bot_gid != gid:
        bot_gid = gid
        bot_goal_t = 0
        bot_bad_x = -99
        bot_bad_y = -99
        bot_find_stand(x, y, z, want, wobj)
    bot_goal_t += dt
    if bot_goal_t > 12 and (bot_sx - px) ** 2 + (bot_sy - py) ** 2 < 1.5:
        # close to the stand spot but can't get onto it (a prop in the way): pick another
        bot_bad_x = bot_sx
        bot_bad_y = bot_sy
        bot_goal_t = 0
        bot_find_stand(x, y, z, want, wobj)
    if bot_goal_t > 40:
        bot_log(f"goal '{gid}' taking long (40 s); re-planning. at ({round(px, 2)}, {round(py, 2)}) stand ({round(bot_sx, 2)}, {round(bot_sy, 2)}) ok {bot_stand_ok} tk {task_tk} to {task_to} prompt '{prompt}'")
        bot_goal_t = 0
        bot_find_stand(x, y, z, want, wobj)
    if bot_walk(bot_sx, bot_sy, WALK) == 1:
        bot_look(x, y, z)
        bot_cam()
        task_find_target()
        if bot_target_ok(want, wobj) == 1:
            if bot_key_cd <= 0:
                bot_press(key)
                return 1
        elif bot_goal_t > 8:
            bot_goal_t = 0
            bot_log(f"goal '{gid}': at stand spot but target is kind {task_tk} not {want}; re-planning")
            bot_find_stand(x, y, z, want, wobj)
    return 0


def bot_obj_goal(gid, o, key):
    return bot_goal(gid, obj_x[o], obj_y[o], obj_z[o] + TASK_KIND_H[obj_k[o] - 4], obj_k[o], o, key)


def bot_idle_spot():
    """Stand behind the counter, facing the floor."""
    global yaw, pitch
    if bot_walk(SPOT_CLERK_X - 0.6, SPOT_CLERK_Y - 0.1, WALK) == 1:
        yaw = 150
        pitch = 0
        return 1
    return 0


# ------------------------------------------------------------------ act 1 / 2 jobs

def bot_checkout():
    """Ring up the first customer in line. 1 while busy."""
    global bot_gid, bot_dbg_t
    if task_co_state == 0 and npc_waiting_at_register() < 0:
        return 0
    if bot_walk(SPOT_CLERK_X, SPOT_CLERK_Y, WALK) == 0:
        return 1
    bot_gid = "checkout"
    bot_look(SPOT_REGISTER_X, SPOT_REGISTER_Y, SPOT_REGISTER_Z + 0.2)
    bot_cam()
    if task_co_state == 0:
        if prompt == "[E] Ring up customer":
            bot_press("e")
    elif task_co_state == 1:
        bot_press("r")
    elif task_co_state == 2:
        bot_press("e")
    return 1


def bot_punch_customer():
    """Arrested variant: punch the customer at the front of the line (once each)."""
    global bot_punched, bot_gid
    n = npc_waiting_at_register()
    if n < 0 or customers_hurt >= 3 or held != "":
        return 0
    bot_gid = "punch"
    tx = obj_x[n]
    ty = obj_y[n] + 0.75          # stand south of the customer (they face the counter)
    if bot_walk(tx, ty, WALK) == 0:
        return 1
    bot_look(obj_x[n], obj_y[n], 1.3)
    bot_cam()
    if bot_key_cd <= 0:
        bot_press("r")
        bot_punched += 1
        bot_log(f"punches customer obj {n} (hurt so far {customers_hurt})")
    return 1


def bot_gil():
    global bot_gid, yaw, pitch
    if npc_gil < 0 or npc_gil_result != 0 or obj_k[npc_gil] < 0:
        return 0
    if npc_st[npc_find(npc_gil)] != ST_GIL_PACE and npc_st[npc_find(npc_gil)] != ST_GIL_BANG:
        return 0
    bot_gid = "gil"
    d = math.sqrt((obj_x[npc_gil] - px) ** 2 + (obj_y[npc_gil] - py) ** 2)
    if d > 1.4:
        bot_walk(obj_x[npc_gil] + 0.9, obj_y[npc_gil], WALK)
        return 1
    bot_look(obj_x[npc_gil], obj_y[npc_gil], 1.5)
    bot_cam()
    bot_press("e")
    return 1


def bot_phone():
    if story_phone != 1:
        return 0
    if story_call == "vm":
        return 0                  # the machine picks it up
    if bot_walk(SPOT_PHONE_X - 0.2, SPOT_PHONE_Y - 0.85, WALK) == 1:
        bot_look(SPOT_PHONE_X, SPOT_PHONE_Y, SPOT_PHONE_Z)
        bot_cam()
        if prompt == "[E] Answer the phone":
            bot_press("e")
    return 1


def bot_coffee():
    if task_brew_t > 0:
        bot_look(SPOT_COFFEE_X, SPOT_COFFEE_Y, SPOT_COFFEE_Z + 0.3)
        return 1
    if task_cup_ready == 1:
        if held != "":
            bot_press("q")
            return 1
        bot_obj_goal("coffee_take", task_o_coffee, "e")
        return 1
    if held == "cup":
        if task_cup_sips > 0:
            bot_press("r")
            return 1
        bot_obj_goal("coffee_place", task_o_coffee, "e")
        return 1
    if held != "":
        bot_press("q")
        return 1
    bot_obj_goal("cups", task_o_cups, "e")
    return 1


def bot_restock():
    if held == "box":
        bot_goal("shelf", SPOT_RESTOCK_X, SPOT_RESTOCK_Y, SPOT_RESTOCK_Z, TS_SHELF, -1, "e")
        return 1
    if held != "":
        bot_press("q")
        return 1
    for b in range(len(task_boxes)):
        if task_boxes[b] >= 0:
            bot_obj_goal(f"box{b}", task_boxes[b], "e")
            return 1
    bot_log("BUG? no stock boxes left")
    return 0


def bot_mop():
    """Bucket -> sink -> drop by the spill -> mop -> dip -> mop until clean."""
    global bot_mop_phase, yaw
    bdx = obj_x[task_o_bucket] - task_spill_x
    bdy = obj_y[task_o_bucket] - task_spill_y
    bucket_near = 1 if bdx * bdx + bdy * bdy < 4 and obj_hide[task_o_bucket] == 0 else 0
    if held == "bucket":
        if task_bucket_water < TASK_DIPS_PER_FILL:
            bot_goal("sink", SPOT_SINK_X, SPOT_SINK_Y, 0.9, TS_SINK, -1, "e")
            return 1
        # carry it to the spill and put it down beside it
        if bot_walk(task_spill_x + 1.1, task_spill_y, WALK) == 1:
            yaw = 270                 # face along the aisle so it lands on open floor
            bot_cam()
            bot_press("q")
        return 1
    if held == "mop":
        if task_mop_wet > 0:
            bot_goal("spill", task_spill_x, task_spill_y, 0, TS_SPILL, -1, "r")
            return 1
        if task_bucket_water > 0:
            bot_obj_goal("dip", task_o_bucket, "e")
            return 1
        # out of water: put the mop down and refill
        bot_press("q")
        return 1
    if held != "":
        bot_press("q")
        return 1
    if bucket_near == 1 and task_bucket_water > 0:
        o = task_o_mop
        bot_obj_goal("mop", o, "e")
        return 1
    bot_obj_goal("bucket", task_o_bucket, "e")
    return 1


def bot_closing():
    """Act 2 S_LOCK: sign, front door, drawer."""
    if held != "":
        bot_press("q")
        return 1
    if task_sign_closed == 0:
        bot_obj_goal("sign", task_o_sign, "e")
        return 1
    if task_door_locked == 0:
        bot_goal("lock", DOOR_X[0], DOOR_Y[0], 1.2, TS_DOOR + 0, -1, "e")
        return 1
    if task_drawer_counted == 0 and task_count_t <= 0:
        if bot_walk(SPOT_CLERK_X, SPOT_CLERK_Y, WALK) == 1:
            bot_look(SPOT_REGISTER_X, SPOT_REGISTER_Y, SPOT_REGISTER_Z + 0.2)
            bot_cam()
            if prompt == "[E] Count the drawer":
                bot_press("e")
        return 1
    return 0


def bot_trash():
    if held == "bag":
        bot_obj_goal("dumpster", task_o_dumpster, "e")
        return 1
    if held != "":
        bot_press("q")
        return 1
    if obj_pose[task_o_can1] == 1:
        bot_obj_goal("can1", task_o_can1, "e")
        return 1
    if obj_pose[task_o_can2] == 1:
        bot_obj_goal("can2", task_o_can2, "e")
        return 1
    return 0


# ------------------------------------------------------------------ act 3

def bot_ray_near(r):
    return 1 if npc_ray_obj >= 0 and npc_ray_dist < r else 0


def bot_danger():
    """1 while Ray is close or after us (with a few seconds of hysteresis)."""
    global bot_danger_t
    if npc_ray_obj >= 0 and npc_ray_mode != "off":
        rbase = npc_field(npc_snap(npc_cell(npc_ray_x, npc_ray_y))) * NCELL
        rme = npc_fd[rbase + npc_snap(npc_cell(px, py))]      # his WALKING distance to us
        if (rme >= 0 and rme * CELL < 9) or npc_ray_state == "chase" or npc_ray_state == "investigate":
            bot_danger_t = 6
    bot_danger_t -= dt
    return 1 if bot_danger_t > 0 else 0


def bot_evade():
    """Dawn strategy, what a careful player does with the CCTV in mind:
    * Ray close (< 6 m) or chasing: run away along his distance field (away from him,
      never past him),
    * otherwise go (crouched, quiet) to the hiding spot that is far from Ray and that we
      reach well before he could; wait there crouched, facing the way he'd come."""
    global bot_hide, bot_hide_t, crouching, pz, bot_gid, px, py, bot_rme, bot_rme_t, bot_moved_t
    bot_gid = "evade"
    bot_hide_t -= dt
    if flashlight_on == 1:
        bot_press("f")                  # hiding: light off (it carries far in the dark)
    chased = 1 if npc_ray_state == "chase" else 0
    if npc_ray_obj < 0:
        crouching = 1
        pz = CROUCH_EYE
        return 1
    rc = npc_snap(npc_cell(npc_ray_x, npc_ray_y))
    rbase = npc_field(rc) * NCELL
    hidden = 0
    if MAP[math.floor(py / CELL)][math.floor(px / CELL)] == "r" and door_open[3] == 0:
        hidden = 1                      # in the restroom with the door shut: stay put, stay quiet
    if chased == 1 or (npc_ray_dist < 6 and hidden == 0):
        # flee: step to the neighbour cell farthest from Ray (by his walking distance)
        c = npc_cell(px, py)
        cx = c % MAP_W
        cy = math.floor(c / MAP_W)
        best = -1
        bd = npc_fd[rbase + c]
        for k in range(8):
            n2 = (cy + NPC_DY[k]) * MAP_W + cx + NPC_DX[k]
            if n2 >= 0 and n2 < NCELL:
                if bot_grid[n2] == 1 and npc_door_closed(n2) < 0:
                    d = npc_fd[rbase + n2]
                    if d > bd:
                        bd = d
                        best = n2
        if best >= 0:
            bot_walk((best % MAP_W + 0.5) * CELL, (math.floor(best / MAP_W) + 0.5) * CELL, RUN)
        else:
            bot_hide_t = 0
        bot_hide_t = min(bot_hide_t, 0.5)     # re-pick a hiding spot as soon as it's calmer
        return 1
    # Ray coming our way (his walking distance to us shrinking and under ~12 m): move on
    rme = npc_fd[rbase + npc_snap(npc_cell(px, py))]
    if hidden == 0 and rme >= 0 and rme < 20 and rme < bot_rme - 1 and bot_hide_t > 0.5 and bot_moved_t <= 0:
        bot_hide_t = 0
        bot_moved_t = 4
        bot_rme = rme
        bot_log(f"evade: Ray is coming ({round(rme * CELL, 1)} m by path), moving on")
    bot_moved_t -= dt
    bot_rme_t -= dt
    if bot_rme_t <= 0:
        bot_rme_t = 1.5
        bot_rme = rme
    if bot_hide_t <= 0:
        bot_hide_t = 4
        bot_bfs(bot_snap(npc_cell(px, py)))    # my walking distances (bot grid)
        rbase = npc_field(rc) * NCELL
        best = -1
        bs = -99999
        for h in range(N_HIDE):
            hc = npc_snap(npc_cell(HIDE_X[h], HIDE_Y[h]))
            if hc >= 0:
                rd = npc_fd[rbase + hc]
                md = bot_fd[bot_snap(hc)]
                if rd >= 0 and md >= 0:
                    sc = rd - md * 1.3
                    if h == 3:
                        sc = sc + 150           # a door that shuts, no window, no patrol stop: the best place
                    if h <= 1:
                        sc = sc - 30            # the office: a dead end he checks on his rounds
                    if rd < md + 6 and npc_ray_dist < 12:
                        sc = sc - 100           # he'd get there first / we'd walk into him
                    if h == bot_hide and rme >= 0 and rme < 20 and (h != 3 or door_open[3] == 1):
                        sc = sc - 60            # he's heading here
                    if sc > bs:
                        bs = sc
                        best = h
        if best < 0:
            bot_log("evade: no reachable hiding spot?")
        if best >= 0 and best != bot_hide:
            bot_hide = best
            bot_log(f"evade: hides at spot {best} (Ray {round(npc_ray_dist, 1)} m away, {npc_ray_state})")
    if bot_hide < 0:
        bot_hide = 0
    crouching = 1
    if bot_hide == 3:
        # the restroom: get in, shut the door behind us, keep still
        inside = 1 if MAP[math.floor(py / CELL)][math.floor(px / CELL)] == "r" else 0
        if inside == 1 and door_open[3] == 1:
            if bot_walk(23.6 * CELL, 37.5 * CELL, WALK * 0.55) == 1:
                bot_look(DOOR_X[3], DOOR_Y[3], 1.2)
                bot_cam()
                task_find_target()
                if task_tk == TS_DOOR + 3:
                    if bot_key_cd <= 0:
                        bot_log("closes the restroom door behind him")
                    bot_press("e")
            pz = CROUCH_EYE
            return 1
        if inside == 1 and door_open[3] == 0:
            pz = CROUCH_EYE             # door shut: crouch and keep still (silent)
            bot_look(DOOR_X[3], DOOR_Y[3], 1.0)
            return 1
    hc = bot_snap(npc_cell(HIDE_X[bot_hide], HIDE_Y[bot_hide]))
    spd = WALK * 0.55
    if rme >= 0 and rme < 25:
        spd = WALK                      # he's close: walk (not crouch) to get away
        crouching = 0
    if bot_walk((hc % MAP_W + 0.5) * CELL, (math.floor(hc / MAP_W) + 0.5) * CELL, spd) == 1:
        crouching = 1
        bot_look(npc_ray_x, npc_ray_y, 1.2)
    pz = CROUCH_EYE
    return 1


def bot_act3():
    global bot_cctv_done, bot_gid, crouching, pz, yaw, bot_brk
    # danny: the photo first (it appears on the back-room shelf when the power fails)
    if variant == "danny" and task_photo_obj >= 0 and held != "photo" and obj_hide[task_photo_obj] == 0:
        if bot_danger() == 1:
            return bot_evade()          # not without the photo
        if flashlight_on == 0 and light_level >= 2 and task_flash_batt > 5:
            bot_press("f")
            return 1
        if held != "":
            bot_press("q")
            return 1
        bot_obj_goal("photo", task_photo_obj, "e")
        return 1
    # 1. power: breaker (the dawn strategy only bothers the first time, then stays hidden)
    if power_on == 0 and light_level >= 2 and task_done("breaker") == 0 and npc_ray_dist > 15 and npc_ray_mode == "stalk":
        bot_brk = 1                     # (dawn) commit to the first breaker run while he's far off
    if power_on == 1 or npc_ray_dist < 6:
        bot_brk = 0
    if power_on == 0 and light_level >= 2 and (variant == "danny" or variant == "caught" or bot_brk == 1):
        if flashlight_on == 0 and task_flash_batt > 5:
            bot_press("f")
            return 1
        if variant == "dawn" or variant == "arrested":
            if bot_danger() == 1:
                return bot_evade()
        bot_obj_goal("breaker", task_o_breaker, "e")
        return 1
    if flashlight_on == 1 and (power_on == 1 or variant == "dawn" or variant == "arrested"):
        bot_press("f")                  # light off: it makes you visible from far away
        return 1
    # 2. look at the cameras once
    if bot_cctv_done < 3 and power_on == 1:
        if task_cctv_on == 1:
            if bot_key_cd <= 0:
                if bot_cctv_done < 2:
                    bot_press("d")
                    bot_log(f"CCTV: switches camera ({CCTV_NAMES[(task_cctv_cam + 1) % 4]}); Ray state {npc_ray_state}")
                else:
                    bot_press("e")
                    bot_log("CCTV: leaves the monitor")
                bot_cctv_done += 1
            return 1
        if held != "":
            bot_press("q")
            return 1
        bot_obj_goal("cctv", task_o_monitor, "e")
        return 1
    # 3. the photo
    if variant == "caught":
        if held != "":
            bot_press("q")
            return 1
        if npc_ray_obj >= 0 and npc_ray_mode != "off":
            bot_gid = "to_ray"
            bot_walk(npc_ray_x, npc_ray_y, WALK)
        else:
            bot_idle_spot()
        return 1
    if task_photo_obj >= 0 and held != "photo" and obj_hide[task_photo_obj] == 0 and variant == "danny":
        if variant == "dawn" or variant == "arrested":
            if bot_danger() == 1:
                return bot_evade()
        if held != "":
            bot_press("q")
            return 1
        bot_obj_goal("photo", task_photo_obj, "e")
        return 1
    if held == "photo" and variant != "danny":
        bot_press("q")                  # (after a retry) don't carry it: this run wants dawn
        return 1
    if variant == "danny":
        if npc_ray_obj >= 0 and npc_ray_mode != "off":
            bot_gid = "show_photo"
            if npc_ray_dist > 1.7:
                bot_walk(npc_ray_x, npc_ray_y, WALK)
            bot_look(npc_ray_x, npc_ray_y, 1.5)
        return 1
    return bot_evade()


# ------------------------------------------------------------------ per frame

def bot_update():
    """Decide and act for this frame (after player_update, before story/npc/tasks)."""
    global bot_key_cd, bot_pressed, bot_idle_t, bot_idle_max, bot_doing, crouching, pz, bot_door_t
    bot_key_cd -= dt
    bot_pressed = ""
    crouching = 0
    pz = EYE
    doing = "idle"
    if act == 1 or act == 2:
        punching = 0
        if variant == "arrested":     # (Scratch evaluates both sides of `and`: no calls in conditions)
            if story_phone != 1:
                punching = bot_punch_customer()
        if punching == 1:
            doing = "punch"
        elif bot_phone() == 1:
            doing = "phone"
        elif bot_checkout() == 1:
            doing = "checkout"
        elif bot_gil() == 1:
            doing = "gil"
        elif act == 1 and story_step == S_CLOCK_IN:
            bot_obj_goal("punch_clock", task_o_punch, "e")
            doing = "clock_in"
        elif act == 1 and story_step == S_COFFEE and task_done("coffee") == 0:
            bot_coffee()
            doing = "coffee"
        elif act == 1 and task_cup_sips == 0 and held == "cup":
            bot_press("q")
            doing = "drop cup"
        elif act == 1 and story_step >= S_RESTOCK and task_done("restock") == 0:
            bot_restock()
            doing = "restock"
        elif act == 1 and story_step >= S_SPILL and task_spill_dec >= 0 and task_done("mop") == 0:
            bot_mop()
            doing = "mop"
        elif act == 1 and held == "mop" and task_mop_back == 0:
            bot_goal("mop_back", SPOT_MOP_X, SPOT_MOP_Y, 0.8, TS_MOPRACK, -1, "e")
            doing = "mop back"
        elif act == 2 and story_step == S_LOCK:
            if bot_closing() == 1:
                doing = "closing"
            else:
                bot_idle_spot()
        elif act == 2 and story_step == S_TRASH:
            if bot_trash() == 1:
                doing = "trash"
        elif act == 2 and story_step == S_BACKIN:
            bot_walk(SPOT_EXIT_X, SPOT_EXIT_Y - 1.0, WALK)
            doing = "back inside"
        elif tiredness > 70 or (held == "cup" and task_cup_sips > 0) or task_brew_t > 0 or task_cup_ready == 1:
            bot_coffee()                # another cup when the eyelids get heavy
            doing = "coffee refill"
        else:
            if held == "bucket" or held == "box" or held == "cup":
                bot_press("q")
            bot_idle_spot()
    elif act == 3:
        bot_act3()
        doing = "act3 " + bot_gid
    if doing != bot_doing:
        bot_log(f"-> {doing}")
        bot_doing = doing
    if doing == "idle" and act == 1:
        bot_idle_t += dt
        if bot_idle_t > bot_idle_max:
            bot_idle_max = bot_idle_t
        if bot_idle_t > 60 and bot_idle_t - dt <= 60:
            bot_log(f"PACING: nothing to do for 60 s (step {story_step}, objective '{objective}')")
    else:
        bot_idle_t = 0
    bot_cam()


def bot_after():
    """After core_update: mirror core.py's Gil talk for the simulated E press."""
    if bot_pressed == "e" and prompt == GIL_PROMPT and npc_gil >= 0:
        bot_log("talks Gil down")
        npc_calm(npc_gil)


def bot_timeline():
    """Print new story log lines, objective/act/task changes, status lines."""
    global bot_log_n, bot_obj, bot_act, bot_flags, bot_status_c, bot_notes, bot_ray_st
    while bot_log_n < len(story_log):
        print(story_log[bot_log_n])
        bot_log_n += 1
    if objective != bot_obj:
        bot_obj = objective
        print(f"[{story_clock_text()}] OBJECTIVE: {objective}")
    if act != bot_act:
        bot_act = act
        print(f"[{story_clock_text()}] ===== ACT {act} =====  (real time {round(timer() / 60, 1)} min)")
    f = ""
    for k in range(len(TASK_NAMES)):
        f = f + str(task_done(TASK_NAMES[k]))
    if f != bot_flags:
        bot_flags = f
        print(f"[{story_clock_text()}] task_done flags {f}  (clock_in coffee restock mop checkout trash lock_up breaker)")
    if act == 3 and npc_ray_state != bot_ray_st:
        bot_ray_st = npc_ray_state
        print(f"[{story_clock_text()}] RAY {npc_ray_mode}/{npc_ray_state} at ({round(npc_ray_x, 1)}, {round(npc_ray_y, 1)}) "
              f"{round(npc_ray_dist, 1)} m from Sam at ({round(px, 1)}, {round(py, 1)}) light {light_level} flash {flashlight_on} crouch {crouching}")
    if ui_note_on != bot_notes:
        bot_notes = ui_note_on
        if ui_note_on == 1:
            print(f"[{story_clock_text()}] note on screen: {ui_note_title}")
    if clock >= bot_status_c:
        bot_status_c = bot_status_c + BOT_STATUS_EVERY
        print(f"[{story_clock_text()}] STATUS act {act} step {story_step} light {light_level} power {power_on} "
              f"held '{held}' tired {round(tiredness)} hp {health} checkouts {task_checkouts} walkouts {npc_walkouts} "
              f"hurt {customers_hurt} killed {customers_killed} gil {npc_gil_result} ray {npc_ray_mode}/{npc_ray_state} "
              f"d {round(npc_ray_dist, 1)} batt {round(task_flash_batt)} npcs {npc_count} q {npc_queue_len}")
        print(f"      {npc_debug}")


with sprite("Game", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global dt, fps, game_state, ui_new_game_requested, ui_retry_requested, variant
        global bot_brk, bot_moved_t, bot_rme, bot_rme_t, bot_ray_st, bot_danger_t, bot_bad_x, bot_bad_y, bot_hide_save, bot_grid, bot_fd, bot_q, bot_door_save, bot_stucks, bot_fd_target, bot_dbg_t, bot_key_cd, bot_pressed, bot_gid, bot_goal_t, bot_sx, bot_sy, bot_stand_ok, bot_stuck_t
        global bot_door_t, bot_idle_t, bot_idle_max, bot_doing, bot_punched, bot_hide, bot_hide_t
        global bot_cctv_done, bot_log_n, bot_obj, bot_act, bot_flags, bot_status_c, bot_notes
        ask_and_wait("variant? (danny / dawn / caught / arrested)")
        variant = answer()
        if variant == "":
            variant = "danny"
        print(f"PLAYTEST variant {variant}")
        bot_key_cd = 0
        bot_dbg_t = 0
        bot_pressed = ""
        bot_gid = ""
        bot_goal_t = 0
        bot_sx = 0
        bot_sy = 0
        bot_stand_ok = 0
        bot_stuck_t = 0
        bot_door_t = 0
        bot_idle_t = 0
        bot_idle_max = 0
        bot_doing = ""
        bot_punched = 0
        bot_hide = -1
        bot_hide_t = 0
        bot_cctv_done = 0
        bot_log_n = 0
        bot_obj = ""
        bot_act = 0
        bot_flags = ""
        bot_status_c = 180
        bot_notes = 0
        bot_stucks = 0
        bot_rme = 999
        bot_brk = 0
        bot_moved_t = 0
        bot_rme_t = 0
        bot_ray_st = ""
        bot_danger_t = 0
        bot_bad_x = -99
        bot_bad_y = -99
        bot_fd_target = -1
        bot_grid = [0] * NCELL
        bot_fd = [-1] * NCELL
        bot_q = [0] * NCELL
        bot_door_save = [0] * N_DOORS
        bot_hide_save = [0] * 400
        ui_init()
        core_new_game()
        game_state = "menu"
        hide()
        reset_timer()
        last = timer()
        frames = 0
        retried = 0
        end_frame = -1
        while True:
            now = timer()
            dt = min(0.1, now - last)
            last = now
            frames += 1
            if frames == 15:
                ui_new_game_requested = 1        # "New Game" on the title menu
            if frames == 17:
                bot_make_grid()
                print("title menu: New Game")
            core_flow()
            ui_update()
            if game_state == "playing":
                player_update()
                bot_update()
                story_update()
                npc_update()
                tasks_update()
                core_update()
                bot_after()
                bot_timeline()
            if BOT_RENDER == 1 and (game_state == "playing" or game_state == "paused"):
                render_world()
                core_draw()
            if game_state == "ending" and end_frame < 0:
                end_frame = frames
                bot_timeline()
                print(f"ENDING {ending_id}: {END_TITLE[ending_id - 1]}  (variant {variant}, frame {frames}, "
                      f"clock {story_clock_text()}, hurt {customers_hurt}, killed {customers_killed}, "
                      f"checkouts {task_checkouts}, walkouts {npc_walkouts}, gil {npc_gil_result}, "
                      f"longest act-1 idle {round(bot_idle_max)} s, bot stuck {bot_stucks}x, real time {round(timer() / 60, 1)} min)")
            if end_frame > 0 and frames > end_frame + 60:
                if ending_id == 3 and retried == 0:
                    retried = 1
                    end_frame = -1
                    ui_retry_requested = 1       # "Retry from 1:00 AM"
                    variant = "dawn"
                    print("RETRY requested (continuing as variant dawn)")
                else:
                    print("PLAYTEST DONE")
                    stop_all()
