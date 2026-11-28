"""Customers, Gil, Ray (agent E). See DESIGN.md section 6.

External ids are OBJECT ids (the same numbers as `pick_obj`): npc_hit(obj, dmg),
npc_checkout_done(obj), npc_calm(obj), npc_send_away(obj); npc_waiting_at_register()
returns an object id or -1. Internally NPCs live in slots 0..NPC_MAX-1.

Public API
  npc_init(), npc_update()
  npc_schedule(kind, at_clock)   kind: 0 customer, 1 Ray (Ray comes in as a customer),
                                 3 cop, NPC_GIL (99); spawned when clock >= at_clock
  npc_spawn_customer(kind)       spawn now (0 customer or 3 cop); returns obj or -1
  npc_spawn_gil(), npc_calm(obj), npc_send_away(obj)
  npc_ray_glimpse(spot), npc_ray_customer()
  npc_set_ray_mode(mode)         "off" | "stalk" | "hunt"
  npc_waiting_at_register(), npc_checkout_done(obj), npc_hit(obj, damage)
  npc_clear()                    remove every NPC (bodies stay), reset Ray flags
  npc_closing()                  1:00 AM: cancel arrivals, browsers go to the register
  npc_people_near(x, y, r)       count of NPC people near a point
Globals written (read by story/ui/tasks)
  customers_hurt, customers_killed, health (punches)
  npc_caught, npc_ray_calmed     1 when Ray reached the player / was shown the photo
  npc_ray_mode, npc_ray_state    strings; npc_ray_obj (-1 none), npc_ray_x, npc_ray_y, npc_ray_dist
  npc_ray_seen                   1 once the player looked straight at a glimpse
  npc_glimpses                   glimpses triggered so far
  npc_ray_visited                1 after Ray's act-1 coffee visit was rung up
  npc_gil                        Gil's object id or -1
  npc_gil_result                 0 pending, 1 calmed, 2 left on his own, 3 sent away, 4 hurt
  npc_walkouts                   customers who left without being rung up
  npc_count, npc_queue_len, npc_panic (1 while someone flees/fights), npc_debug
Doors: door ids come from world.py DOOR_ID (front glass door 0, back-room door 1,
office 2, restroom 3, back exit 4); see npc_door_of.
"""

from world import *
from models import MODEL_SOLID, MODEL_COUNT, N_KINDS
from kinds3 import *
from models_place import *
from engine import *
from physics import *          # REALISM: doors, falling things, spills (phys_update)
from audio import *
from script_lines import *
from customers import *        # round 3: personalities + checkout POV (CUSTOMERS)

# object kinds (DESIGN.md section 5), prefixed to avoid clashing with other modules
NPC_K_CUSTOMER = 0
NPC_K_RAY = 1
NPC_K_BODY = 2
NPC_K_COP = 3
NPC_K_CAR = 14
NPC_GIL = 99

NPC_MAX = 12


# ---- round 3 (CUSTOMERS): fallback stubs for functions other agents own -----------------
# npc.py is imported before tasks/story/traffic/jobs in game.py and the compiler keeps the
# LAST definition of a function, so the real ones (in modules imported later) win.
# Never stub functions of world/engine/player/font/ui/audio here (they come earlier).
def traffic_request_car():
    return 0


def traffic_customer_done(car_id):
    pass


def traffic_customer_lost(car_id):
    pass


def traffic_delivery_done():
    pass


def traffic_car_pump(car_id):
    return -1


def traffic_owed(car_id):
    return 0


def pump_authorize(pump, cents):
    pass


def jobs_spawn_mess(kind, x, y):
    if kind == 3:
        add_decal(x, y, 0.35, 0x7A7A2A, 80)


def jobs_misplaced_item(x, y):
    pass


def jobs_window_break():
    pass


def jobs_checkout_done():
    pass


def story_event(name, value):
    pass


def director_can_spawn(cost):
    return 1


def an_job_blocked(what):
    return 0


# person kinds the player can hit (index = kind 0..199): customers, builds, round-3 people
NPC_PERSON_KIND = [1 if k in (0, 1, 3, 21, 22, 23, 24) or 140 <= k <= 146 else 0 for k in range(200)]
NCELL = MAP_W * MAP_H
NPC_SLOTS = 32                       # flow-field cache; slot 0 = dynamic (toward the player)
# walkable for people: open map cells, minus the cells under solid decor (ice chest,
# end caps, crates, ...) so paths go around props instead of into them
NPC_WALK = [0 if SOLID[i] == 1 else
            (0 if len([e for e in range(N_ENVP) if MODEL_SOLID[ENVP_K[e]] >= 0.25 and ENVP_Z[e] < 1.2 and
                       (ENVP_X[e] - (i % MAP_W + 0.5) * CELL) ** 2 + (ENVP_Y[e] - (i // MAP_W + 0.5) * CELL) ** 2
                       < MODEL_SOLID[ENVP_K[e]] ** 2]) > 0 else 1)
            for i in range(MAP_W * MAP_H)]
NPC_WALK_DECOR = [1 if SOLID[i] == 1 else NPC_WALK[i] for i in range(MAP_W * MAP_H)]   # decor only (SOLID checked live)
NPC_FRONTCELL = [1 if TYPE[i] == LEGEND.index("D") else 0 for i in range(MAP_W * MAP_H)]
# sight blockers: tall things, except glass (windows, front door); interior doors are checked live
NPC_OPAQUE = [1 if LO[i] >= 1.5 and TYPE[i] != LEGEND.index("G") and TYPE[i] != LEGEND.index("D") else 0 for i in range(MAP_W * MAP_H)]
NPC_DX = [1, -1, 0, 0, 1, 1, -1, -1]
NPC_DY = [0, 0, 1, -1, 1, -1, 1, -1]
NPC_LINE_IDS = [ln[0] for ln in LINES]
NPC_BLOOD = rgb(96, 8, 10)

# colour slots -> VARIANT_RGB indices (models agent owns the palette; keep these valid)
# c1 jacket/top, c2 pants, c3 hair (skin tone is paired with c3 by the models: VARIANT_SKIN + c3)
NPC_SHIRTS = [0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11]
NPC_PANTS = [6, 6, 4, 3, 7, 8]
NPC_SKINS = [12, 13, 14, 15, 12, 15]
NPC_CAPS = [0, 1, 2, 4, 7, 11]       # K_CUST_CAP: c3 is the cap colour
# customer builds (models_env CUSTOMER_KINDS): 0 base, 21 tall, 22 hoodie, 23 cap, 24 heavy
NPC_CUST_KINDS = [0, 21, 22, 23, 24]
NPC_RADIUS = 0.2                     # body radius for walkable_ex
NPC_BLOCK_GHOST = 0.8                # s blocked by objects/people before walking through them

# roles
R_CUST = 0
R_RAYC = 1
R_GIL = 2
R_COP = 3
R_GLIMPSE = 4
R_HUNTER = 5
NPC_ROLE_NAMES = ["cust", "rayC", "gil", "cop", "rayG", "rayH"]

# states
ST_FREE = 0
ST_CAR_IN = 1
ST_TO_DOOR = 2
ST_ENTER = 3
ST_BROWSE_GO = 4
ST_BROWSE = 5
ST_QUEUE_GO = 6
ST_QUEUE_WAIT = 7
ST_PAY = 8
ST_LEAVE_IN = 9
ST_LEAVE_OUT = 10
ST_TO_CAR = 11
ST_CAR_OUT = 12
ST_WALK_OFF = 13
ST_FLINCH = 14
ST_FLEE = 15
ST_FIGHT = 16
ST_GIL_PACE = 17
ST_GIL_BANG = 18
ST_GIL_CALM = 19
ST_GLIMPSE = 20
ST_GLIMPSE_ESC = 21
ST_R_PATROL = 22
ST_R_LOOK = 23
ST_R_INVEST = 24
ST_R_CHASE = 25
ST_R_SEARCH = 26
ST_R_FORCE = 27
ST_R_CALMED = 28
ST_R_CAUGHT = 29
ST_STARE = 30
ST_C_FIRST = 40                      # 40+: customers.py states (cust_update_state)
NPC_ST_NAMES = ["free", "car_in", "to_door", "enter", "browse_go", "browse", "queue_go", "queue_wait",
                "pay", "leave_in", "leave_out", "to_car", "car_out", "walk_off", "flinch", "flee", "fight",
                "gil_pace", "gil_bang", "gil_calm", "glimpse", "glimpse_esc", "patrol", "look", "investigate",
                "chase", "search", "force_door", "calmed", "caught", "stare", "", "", "", "", "", "", "", "", "",
                "c_go", "c_wait", "c_talk", "c_rattle", "c_throw", "c_home"]

# places (meters, derived from cells so they follow CELL)
NPC_DOOR_OUT_X = SPOT_FRONT_DOOR_X
NPC_DOOR_OUT_Y = 12.3 * CELL
NPC_DOOR_IN_X = SPOT_FRONT_DOOR_X
NPC_DOOR_IN_Y = 15.2 * CELL
NPC_WEST_X = 0.5 * CELL
NPC_EAST_X = (MAP_W - 0.5) * CELL
NPC_SIDEWALK_Y = 11.5 * CELL
NPC_COFFEE_X = SPOT_COFFEE_X + 0.75
NPC_COFFEE_Y = SPOT_COFFEE_Y
NPC_QUEUE_GAP = 0.7
NPC_QUEUE_MAX = 8
BROWSE_X = [c * CELL for c in [10.5, 16.5, 22.5, 13.5, 19.5, 11.5, 24.5, 9.5, 21.5, 17.5, 5.6, 29.4]]
BROWSE_Y = [c * CELL for c in [17.5, 17.5, 17.5, 20.5, 21.5, 24.5, 25.5, 29.5, 29.5, 28.5, 17.5, 22.5]]
BROWSE_YAW = [90, 90, 90, 270, 90, 270, 90, 90, 90, 270, 180, 180]
N_BROWSE = 12
PATROL_X = [c * CELL for c in [5.5, 20, 30.5, 31.5, 18.5, 4.5, 12.5, 6, 30, 30.5, 6, 29, 40, 38, 36, 42, 20.4]]
PATROL_Y = [c * CELL for c in [32.5, 32.5, 33.5, 40.5, 40.5, 39.5, 36.5, 14.5, 14.5, 22, 25, 29.5, 24, 28.5, 34, 38, 37.6]]
N_PATROL = 17
PATROL_RESTROOM = 16                 # outside the restroom door: he stops and tries the handle
RAY_DRAWN = 0.35                     # hunt: chance a patrol leg heads for the stop nearest the player
# where each glimpse slips away to (spot 2, by the shed: back into the shed)
GLIMPSE_ESC_X = [46.5 * CELL, 0.5 * CELL, SPOT_SHED_X, 27.5 * CELL, 27.5 * CELL]
GLIMPSE_ESC_Y = [9.5 * CELL, 11.2 * CELL, SPOT_SHED_Y, 36.5 * CELL, 36.5 * CELL]
# act 3: where Ray appears (alley, by his shed) before walking in through the back exit
NPC_FROM_SHED = 99
RAY_SHED_WAIT = 18                   # s he lingers at the shed after cutting the power
NPC_RAY_ENTRY_X = SPOT_SHED_X           # he steps out of his storm shed ...
NPC_RAY_ENTRY_Y = SPOT_SHED_Y           # ... and walks in through the back exit
# cars park beside the pump islands: pumps 1, 3 north lane, 2, 4 south lane
CAR_PARK_Y = [2.6, 5.8, 2.6, 5.8]
CAR_ROAD_Y = 0.6

NPC_WALK_SPEED = 1.25
NPC_RUN_SPEED = 3.0
NPC_ITEM_POSES = [0, 2, 3, 4]         # K_CUST_ITEM looks: chips, beer, energy+candy, smokes
NPC_ACCEL = 2.6                    # m/s^2 (REALISM: start / stop easing)
NPC_GAIT_A = 2.6                   # obj_anim amplitude: shoes +-0.28 m = 0.56 m steps
NPC_GAIT_DEG = 90 / (0.108 * NPC_GAIT_A)   # walk phase per meter so the planted foot doesn't slide
RAY_CHASE_SPEED = 2.4
RAY_STALK_CHASE = 1.9                # before 3:00 AM: faster than walking, slower than running
RAY_SPOT_PAUSE = 0.9                 # he stops and stares for a beat when he first sees you


def npc_init():
    global customers_hurt, customers_killed, npc_caught, npc_ray_calmed, npc_ray_mode, npc_ray_state
    global npc_ray_obj, npc_ray_x, npc_ray_y, npc_ray_dist, npc_ray_seen, npc_glimpses, npc_ray_visited
    global npc_gil, npc_gil_result, npc_walkouts, npc_count, npc_queue_len, npc_panic, npc_debug
    global npc_spawned, npc_line_cd, npc_dbg_t, npc_dyn_t, npc_fnext, npc_ray_n, npc_mutter_t, npc_r_heard_t
    global npc_coins_obj
    npc_coins_obj = -1
    global npc_obj, npc_role, npc_st, npc_t, npc_t2, npc_tx, npc_ty, npc_tc, npc_fs, npc_hp, npc_ph
    global npc_n, npc_imp, npc_car, npc_pump, npc_wp, npc_face, npc_hurt, npc_lc, npc_said, npc_aggr
    global npc_door, npc_prev, npc_aware, npc_vis, npc_vis_t, npc_lsx, npc_lsy, npc_near, npc_blk
    global npc_queue, npc_fcell, npc_fd, npc_bq, npc_door_of, npc_pump_used, npc_sk, npc_sa
    customers_hurt = 0
    customers_killed = 0
    npc_caught = 0
    npc_ray_calmed = 0
    npc_ray_mode = "off"
    npc_ray_state = "none"
    npc_ray_obj = -1
    npc_ray_x = 0
    npc_ray_y = 0
    npc_ray_dist = 99
    npc_ray_seen = 0
    npc_glimpses = 0
    npc_ray_visited = 0
    npc_gil = -1
    npc_gil_result = 0
    npc_walkouts = 0
    npc_count = 0
    npc_queue_len = 0
    npc_panic = 0
    npc_debug = ""
    npc_line_cd = 0
    npc_dbg_t = 0
    npc_dyn_t = 0
    npc_fnext = 1
    npc_ray_n = -1
    npc_mutter_t = 12
    npc_spawned = 0
    npc_r_heard_t = 0
    npc_obj = [-1] * NPC_MAX
    npc_role = [0] * NPC_MAX
    npc_st = [0] * NPC_MAX
    npc_t = [0] * NPC_MAX
    npc_t2 = [0] * NPC_MAX
    npc_tx = [0] * NPC_MAX
    npc_ty = [0] * NPC_MAX
    npc_tc = [-1] * NPC_MAX
    npc_fs = [0] * NPC_MAX
    npc_hp = [0] * NPC_MAX
    npc_ph = [0] * NPC_MAX
    npc_n = [0] * NPC_MAX
    npc_imp = [0] * NPC_MAX
    npc_car = [-1] * NPC_MAX
    npc_pump = [-1] * NPC_MAX
    npc_wp = [0] * NPC_MAX
    npc_face = [0] * NPC_MAX
    npc_hurt = [0] * NPC_MAX
    npc_lc = [0] * NPC_MAX
    npc_said = [0] * NPC_MAX
    npc_aggr = [0] * NPC_MAX
    npc_door = [-1] * NPC_MAX
    npc_prev = [0] * NPC_MAX
    npc_aware = [0] * NPC_MAX
    npc_vis = [0] * NPC_MAX
    npc_vis_t = [0] * NPC_MAX
    npc_near = [0] * NPC_MAX
    npc_blk = [0] * NPC_MAX
    npc_lsx = [0] * NPC_MAX
    npc_lsy = [0] * NPC_MAX
    # REALISM: walking speed (eases in/out), gesture timer/length/kind, item set on the counter
    npc_v = [0] * NPC_MAX
    npc_mv = [0] * NPC_MAX
    npc_gt = [0] * NPC_MAX
    npc_gl = [1] * NPC_MAX
    npc_gk = [0] * NPC_MAX
    npc_item = [-1] * NPC_MAX
    npc_queue = []
    npc_sk = []
    npc_sa = []
    npc_pump_used = [0, 0, 0, 0]
    # round 3 (CUSTOMERS): personality and per-NPC flags (see customers.py)
    global npc_pers, npc_var, npc_mood, npc_req, npc_stealing, npc_facev, npc_dbl, npc_carid
    global npc_hx, npc_hy, npc_ev, npc_prepay, npc_map_seen, npc_wgrid
    npc_pers = [0] * NPC_MAX
    npc_var = [0] * NPC_MAX
    npc_mood = [0] * NPC_MAX
    npc_req = [-1] * NPC_MAX
    npc_stealing = [0] * NPC_MAX
    npc_facev = [0] * NPC_MAX
    npc_dbl = [0] * NPC_MAX
    npc_carid = [-1] * NPC_MAX
    npc_hx = [0] * NPC_MAX
    npc_hy = [0] * NPC_MAX
    npc_ev = [0] * NPC_MAX
    npc_prepay = [0] * NPC_MAX
    npc_wgrid = [0] * NCELL
    for c in range(NCELL):
        npc_wgrid[c] = NPC_WALK[c]
    npc_map_seen = map_version
    npc_fcell = [-1] * NPC_SLOTS
    npc_fd = [-1] * (NPC_SLOTS * NCELL)
    npc_bq = [0] * NCELL
    # door id per cell: world.py DOOR_ID (0 front, 1 back room, 2 office, 3 restroom, 4 exit)
    npc_door_of = [-1] * NCELL
    for c in range(NCELL):
        npc_door_of[c] = DOOR_ID[c]
    cust_init()


def npc_rebuild_walk():
    """WORLD changed the map (map_version): walk grid from the live SOLID list + decor, drop cached fields."""
    global npc_map_seen
    npc_map_seen = map_version
    for c in range(NCELL):
        npc_wgrid[c] = NPC_WALK_DECOR[c] if m_solid[c] == 0 else 0
    for s in range(NPC_SLOTS):
        npc_fcell[s] = -2


# ------------------------------------------------------------------ helpers

def npc_cell(x, y):
    cell_cx = math.floor(x / CELL)
    cell_cy = math.floor(y / CELL)
    if cell_cx < 0 or cell_cy < 0 or cell_cx >= MAP_W or cell_cy >= MAP_H:
        return -1
    return cell_cy * MAP_W + cell_cx


def npc_adiff(a, b):
    return (a - b + 540) % 360 - 180


def npc_say(line_id, force):
    """play_line only if the id exists; NPC chatter is rate limited unless force."""
    global npc_line_cd
    if line_id in NPC_LINE_IDS:
        if force == 1 or npc_line_cd <= 0:
            play_line(line_id)
            npc_line_cd = 5


def npc_say_n(n, line_id, force):
    """npc_say for NPC n: a wrong-faced customer only ever repeats one line."""
    if npc_facev[n] > 0:
        npc_say("cust3_wrong_1", force)
    else:
        npc_say(line_id, force)


def npc_sfx(n, name):
    """positional one-shot at NPC n (audio attenuates by distance)."""
    sfx_at(name, obj_x[npc_obj[n]], obj_y[npc_obj[n]])


def npc_find(obj):
    if obj < 0:
        return -1
    for n in range(NPC_MAX):
        if npc_obj[n] == obj:
            return n
    return -1


def npc_door_closed(c):
    """door id if cell c is a closed door, else -1."""
    if c < 0:
        return -1
    door_closed_d = npc_door_of[c]
    if door_closed_d >= 0:
        if door_open[door_closed_d] == 0:
            return door_closed_d
    return -1


def npc_los(x0, y0, x1, y1):
    """1 if no sight-blocking cell lies strictly between the two points (grid DDA)."""
    los_rdx = x1 - x0
    los_rdy = y1 - y0
    if abs(los_rdx) < 0.00001:
        los_rdx = 0.00001
    if abs(los_rdy) < 0.00001:
        los_rdy = 0.00001
    los_gx = x0 / CELL
    los_gy = y0 / CELL
    los_mx = math.floor(los_gx)
    los_my = math.floor(los_gy)
    los_ex = math.floor(x1 / CELL)
    los_ey = math.floor(y1 / CELL)
    los_ddx = abs(1 / los_rdx)
    los_ddy = abs(1 / los_rdy)
    if los_rdx < 0:
        los_sx = -1
        los_sdx = (los_gx - los_mx) * los_ddx
    else:
        los_sx = 1
        los_sdx = (los_mx + 1 - los_gx) * los_ddx
    if los_rdy < 0:
        los_sy = -1
        los_sdy = (los_gy - los_my) * los_ddy
    else:
        los_sy = 1
        los_sdy = (los_my + 1 - los_gy) * los_ddy
    los_n = abs(los_ex - los_mx) + abs(los_ey - los_my)
    for k in range(los_n - 1):
        if los_sdx < los_sdy:
            los_sdx += los_ddx * CELL
            los_mx += los_sx
        else:
            los_sdy += los_ddy * CELL
            los_my += los_sy
        if los_mx < 0 or los_my < 0 or los_mx >= MAP_W or los_my >= MAP_H:
            return 0
        los_c = los_my * MAP_W + los_mx
        if NPC_OPAQUE[los_c] == 1:
            return 0
        if NPC_FRONTCELL[los_c] == 0 and npc_door_closed(los_c) >= 0:
            return 0
    return 1


def npc_snap(c):
    """nearest walkable cell to c (c itself if walkable)."""
    if c < 0:
        return -1
    if npc_wgrid[c] == 1:
        return c
    snap_cx = c % MAP_W
    snap_cy = math.floor(c / MAP_W)
    for r in range(1, 4):
        for k in range(8):
            snap_nx = snap_cx + NPC_DX[k] * r
            snap_ny = snap_cy + NPC_DY[k] * r
            if snap_nx >= 0 and snap_ny >= 0 and snap_nx < MAP_W and snap_ny < MAP_H:
                if npc_wgrid[snap_ny * MAP_W + snap_nx] == 1:
                    return snap_ny * MAP_W + snap_nx
    return -1


# ------------------------------------------------------------------ pathfinding

def npc_bfs(slot, tcell):
    """4-connected BFS distance field (in cells) from tcell into slot."""
    bfs_base = slot * NCELL
    for i in range(NCELL):
        npc_fd[bfs_base + i] = -1
    npc_fcell[slot] = tcell
    if tcell < 0:
        return
    npc_fd[bfs_base + tcell] = 0
    npc_bq[0] = tcell
    bfs_head = 0
    bfs_tail = 1
    while bfs_head < bfs_tail:
        bfs_c = npc_bq[bfs_head]
        bfs_head += 1
        bfs_d = npc_fd[bfs_base + bfs_c] + 1
        bfs_cx = bfs_c % MAP_W
        if bfs_cx > 0:
            bfs_m = bfs_c - 1
            if npc_wgrid[bfs_m] == 1:
                if npc_fd[bfs_base + bfs_m] == -1:
                    npc_fd[bfs_base + bfs_m] = bfs_d
                    npc_bq[bfs_tail] = bfs_m
                    bfs_tail += 1
        if bfs_cx < MAP_W - 1:
            bfs_m = bfs_c + 1
            if npc_wgrid[bfs_m] == 1:
                if npc_fd[bfs_base + bfs_m] == -1:
                    npc_fd[bfs_base + bfs_m] = bfs_d
                    npc_bq[bfs_tail] = bfs_m
                    bfs_tail += 1
        if bfs_c >= MAP_W:
            bfs_m = bfs_c - MAP_W
            if npc_wgrid[bfs_m] == 1:
                if npc_fd[bfs_base + bfs_m] == -1:
                    npc_fd[bfs_base + bfs_m] = bfs_d
                    npc_bq[bfs_tail] = bfs_m
                    bfs_tail += 1
        if bfs_c < NCELL - MAP_W:
            bfs_m = bfs_c + MAP_W
            if npc_wgrid[bfs_m] == 1:
                if npc_fd[bfs_base + bfs_m] == -1:
                    npc_fd[bfs_base + bfs_m] = bfs_d
                    npc_bq[bfs_tail] = bfs_m
                    bfs_tail += 1


def npc_field(tcell):
    """cached static field slot for a target cell (computed on first use)."""
    global npc_fnext
    for s in range(1, NPC_SLOTS):
        if npc_fcell[s] == tcell:
            return s
    s = npc_fnext
    npc_fnext += 1
    if npc_fnext >= NPC_SLOTS:
        npc_fnext = 1
    npc_bfs(s, tcell)
    return s


def npc_best(base, c):
    """direction index 0..7 that descends the field fastest from cell c, or -1."""
    best_d = npc_fd[base + c]
    best_cx = c % MAP_W
    best_cy = math.floor(c / MAP_W)
    best_best = -1
    best_bg = 0
    for k in range(8):
        best_nx = best_cx + NPC_DX[k]
        best_ny = best_cy + NPC_DY[k]
        if best_nx >= 0 and best_ny >= 0 and best_nx < MAP_W and best_ny < MAP_H:
            best_nd = npc_fd[base + best_ny * MAP_W + best_nx]
            if best_nd >= 0:
                best_g = best_d - best_nd
                if k >= 4:
                    best_g = best_g * 0.7071
                    if npc_fd[base + best_cy * MAP_W + best_nx] < 0 or npc_fd[base + best_ny * MAP_W + best_cx] < 0:
                        best_g = 0
                if best_g > best_bg:
                    best_bg = best_g
                    best_best = k
    return best_best


def npc_goto(n, x, y):
    npc_tx[n] = x
    npc_ty[n] = y
    npc_tc[n] = npc_snap(npc_cell(x, y))
    npc_near[n] = 0


def npc_turn(o, want, rate):
    turn_a = npc_adiff(want, obj_yaw[o])
    turn_lim = rate * dt
    if turn_a > turn_lim:
        turn_a = turn_lim
    if turn_a < -turn_lim:
        turn_a = -turn_lim
    obj_yaw[o] = obj_yaw[o] + turn_a


def npc_move_toward(n, ax, ay, speed, final):
    """step toward (ax, ay); collision against solid cells with axis sliding."""
    move_toward_o = npc_obj[n]
    move_toward_x = obj_x[move_toward_o]
    move_toward_y = obj_y[move_toward_o]
    move_toward_dx = ax - move_toward_x
    move_toward_dy = ay - move_toward_y
    move_toward_dist = math.sqrt(move_toward_dx * move_toward_dx + move_toward_dy * move_toward_dy)
    if move_toward_dist < 0.0001:
        return
    # REALISM: accelerate / brake like a person (no instant start), slow down to turn sharply
    move_toward_v = min(speed, npc_v[n] + NPC_ACCEL * dt)
    if move_toward_v < npc_v[n] - NPC_ACCEL * 1.5 * dt:
        move_toward_v = npc_v[n] - NPC_ACCEL * 1.5 * dt
    move_toward_v = move_toward_v * max(0.3, cosd(min(80, abs(npc_adiff(atan2d(move_toward_dy, move_toward_dx), obj_yaw[move_toward_o])))))
    npc_v[n] = move_toward_v
    npc_mv[n] = 1
    move_toward_step = move_toward_v * dt
    if final == 1 and move_toward_step > move_toward_dist:
        move_toward_step = move_toward_dist
    move_toward_nx = move_toward_x + move_toward_dx / move_toward_dist * move_toward_step
    move_toward_ny = move_toward_y + move_toward_dy / move_toward_dist * move_toward_step
    move_toward_c0 = npc_cell(move_toward_x, move_toward_y)
    move_toward_inside = 1
    if move_toward_c0 >= 0:
        move_toward_inside = npc_wgrid[move_toward_c0]
    move_toward_c = npc_cell(move_toward_nx, move_toward_ny)
    if move_toward_inside == 0 or move_toward_c < 0:
        # outside the map / inside a solid cell (car door, spawn spot): just walk
        obj_x[move_toward_o] = move_toward_nx
        obj_y[move_toward_o] = move_toward_ny
    elif npc_blk[n] > NPC_BLOCK_GHOST:
        # stuck against a person or a prop for a while: grid-only (walk through them)
        npc_blk[n] = npc_blk[n] - dt * 3
        if npc_wgrid[move_toward_c] == 1:
            obj_x[move_toward_o] = move_toward_nx
            obj_y[move_toward_o] = move_toward_ny
    elif npc_wgrid[move_toward_c] == 1 and walkable_ex(move_toward_nx, move_toward_ny, NPC_RADIUS, move_toward_o) == 1:
        obj_x[move_toward_o] = move_toward_nx
        obj_y[move_toward_o] = move_toward_ny
        npc_blk[n] = max(0, npc_blk[n] - dt)
    else:
        move_toward_moved = 0
        move_toward_c = npc_cell(move_toward_nx, move_toward_y)
        # slide along one axis (only counts if that axis actually moves us)
        if abs(move_toward_nx - move_toward_x) > 0.002:
            if move_toward_c >= 0 and npc_wgrid[move_toward_c] == 1:
                if walkable_ex(move_toward_nx, move_toward_y, NPC_RADIUS, move_toward_o) == 1:
                    obj_x[move_toward_o] = move_toward_nx
                    move_toward_moved = 1
        if move_toward_moved == 0 and abs(move_toward_ny - move_toward_y) > 0.002:
            move_toward_c = npc_cell(move_toward_x, move_toward_ny)
            if move_toward_c >= 0 and npc_wgrid[move_toward_c] == 1:
                if walkable_ex(move_toward_x, move_toward_ny, NPC_RADIUS, move_toward_o) == 1:
                    obj_y[move_toward_o] = move_toward_ny
                    move_toward_moved = 1
        if move_toward_moved == 0:
            npc_blk[n] = npc_blk[n] + dt
            if npc_blk[n] > NPC_BLOCK_GHOST:
                npc_blk[n] = 2.0        # walk through for ~0.4 s
    if npc_pers[n] == P_DRUNK:
        # wobbly walk: sway sideways (only onto walkable cells) and stagger the heading
        move_toward_w = sind(npc_ph[n] * 0.45) * 0.55 * dt
        move_toward_c = npc_cell(obj_x[move_toward_o] - move_toward_dy / move_toward_dist * move_toward_w,
                                 obj_y[move_toward_o] + move_toward_dx / move_toward_dist * move_toward_w)
        if move_toward_c >= 0 and npc_wgrid[move_toward_c] == 1:
            obj_x[move_toward_o] = obj_x[move_toward_o] - move_toward_dy / move_toward_dist * move_toward_w
            obj_y[move_toward_o] = obj_y[move_toward_o] + move_toward_dx / move_toward_dist * move_toward_w
        move_toward_dx = move_toward_dx + sind(npc_ph[n] * 0.3) * move_toward_dist * 0.5
    npc_turn(move_toward_o, atan2d(move_toward_dy, move_toward_dx), 320 if speed < 2 else 520)
    # gait: feet move linearly (planted foot keeps pace with the ground, 0 sliding), arms opposite
    npc_ph[n] = npc_ph[n] + move_toward_v * dt * NPC_GAIT_DEG
    move_toward_p = (npc_ph[n] % 360) / 180
    obj_anim[move_toward_o] = (2 * abs(move_toward_p - 1) - 1) * NPC_GAIT_A * min(1, 0.35 + move_toward_v)


def npc_walk(n, speed):
    """follow the field toward (npc_tx, npc_ty). 1 = arrived, 2 = blocked by a closed door (npc_door[n])."""
    walk_o = npc_obj[n]
    walk_x = obj_x[walk_o]
    walk_y = obj_y[walk_o]
    walk_tx = npc_tx[n]
    walk_ty = npc_ty[n]
    walk_dx = walk_tx - walk_x
    walk_dy = walk_ty - walk_y
    walk_dist = math.sqrt(walk_dx * walk_dx + walk_dy * walk_dy)
    if walk_dist < 0.07:
        obj_anim[walk_o] = obj_anim[walk_o] * 0.8
        npc_v[n] = 0
        return 1
    # close but jostled by other people (or the player): good enough after a moment
    if walk_dist < 0.45:
        npc_near[n] = npc_near[n] + dt
        if npc_near[n] > 1.0:
            return 1
    # the spot is taken by a prop or a person (blocked for a moment): close enough
    if walk_dist < 0.7 and npc_blk[n] > 0.3:
        return 1
    walk_c = npc_cell(walk_x, walk_y)
    walk_ax = walk_tx
    walk_ay = walk_ty
    if walk_c >= 0 and npc_tc[n] >= 0:
        walk_s = npc_fs[n]
        if npc_fcell[walk_s] != npc_tc[n] or walk_s == 0:
            walk_s = npc_field(npc_tc[n])
            npc_fs[n] = walk_s
        walk_base = walk_s * NCELL
        walk_d = npc_fd[walk_base + walk_c]
        if walk_d > 0 and walk_dist > CELL * 0.8:
            walk_k = npc_best(walk_base, walk_c)
            if walk_k >= 0:
                walk_c1 = walk_c + NPC_DY[walk_k] * MAP_W + NPC_DX[walk_k]
                walk_dr = npc_door_closed(walk_c1)
                if walk_dr >= 0:
                    npc_door[n] = walk_dr
                    obj_anim[walk_o] = obj_anim[walk_o] * 0.8
                    return 2
                walk_ax = (walk_c1 % MAP_W + 0.5) * CELL
                walk_ay = (math.floor(walk_c1 / MAP_W) + 0.5) * CELL
                walk_k2 = npc_best(walk_base, walk_c1)
                if walk_k2 == walk_k:
                    walk_c2 = walk_c1 + NPC_DY[walk_k] * MAP_W + NPC_DX[walk_k]
                    if npc_door_closed(walk_c2) < 0:
                        walk_ax = (walk_c2 % MAP_W + 0.5) * CELL
                        walk_ay = (math.floor(walk_c2 / MAP_W) + 0.5) * CELL
    walk_final = 0
    if walk_ax == walk_tx and walk_ay == walk_ty:
        walk_final = 1
    # brake into the final spot (0.3 m/s at the mark)
    npc_move_toward(n, walk_ax, walk_ay, min(speed, 0.3 + walk_dist * 1.4) if walk_final == 1 else speed, walk_final)
    npc_lc[n] = npc_cell(obj_x[walk_o], obj_y[walk_o])     # (the door chime rings when the door opens: physics.py)
    return 0


def npc_chase_field():
    """dynamic field (slot 0) toward the player's cell, rebuilt at most every 0.3 s."""
    global npc_dyn_t
    chase_field_pc = npc_snap(npc_cell(px, py))
    if chase_field_pc != npc_fcell[0] and npc_dyn_t <= 0:
        npc_bfs(0, chase_field_pc)
        npc_dyn_t = 0.3


def npc_walk_dyn(n, speed):
    """move toward the player along the dynamic field; 2 = closed door in the way."""
    walk_dyn_o = npc_obj[n]
    walk_dyn_x = obj_x[walk_dyn_o]
    walk_dyn_y = obj_y[walk_dyn_o]
    walk_dyn_c = npc_cell(walk_dyn_x, walk_dyn_y)
    walk_dyn_ax = px
    walk_dyn_ay = py
    if walk_dyn_c >= 0:
        walk_dyn_d = npc_fd[walk_dyn_c]
        if walk_dyn_d > 1:
            walk_dyn_k = npc_best(0, walk_dyn_c)
            if walk_dyn_k >= 0:
                walk_dyn_c1 = walk_dyn_c + NPC_DY[walk_dyn_k] * MAP_W + NPC_DX[walk_dyn_k]
                walk_dyn_dr = npc_door_closed(walk_dyn_c1)
                if walk_dyn_dr >= 0:
                    npc_door[n] = walk_dyn_dr
                    return 2
                walk_dyn_ax = (walk_dyn_c1 % MAP_W + 0.5) * CELL
                walk_dyn_ay = (math.floor(walk_dyn_c1 / MAP_W) + 0.5) * CELL
                walk_dyn_k2 = npc_best(0, walk_dyn_c1)
                if walk_dyn_k2 == walk_dyn_k:
                    walk_dyn_c2 = walk_dyn_c1 + NPC_DY[walk_dyn_k] * MAP_W + NPC_DX[walk_dyn_k]
                    if npc_door_closed(walk_dyn_c2) < 0:
                        walk_dyn_ax = (walk_dyn_c2 % MAP_W + 0.5) * CELL
                        walk_dyn_ay = (math.floor(walk_dyn_c2 / MAP_W) + 0.5) * CELL
    npc_move_toward(n, walk_dyn_ax, walk_dyn_ay, speed, 0)
    return 0


# ------------------------------------------------------------------ spawning

def npc_alloc():
    for n in range(NPC_MAX):
        if npc_obj[n] == -1:
            return n
    return -1


def npc_new(role, kind, x, y, yaw):
    new_n = npc_alloc()
    if new_n < 0:
        return -1
    new_kind = kind
    if role == R_CUST and kind == NPC_K_CUSTOMER:
        new_kind = NPC_CUST_KINDS[random.randint(0, len(NPC_CUST_KINDS) - 1)]
    new_o = spawn_obj(new_kind, x, y, yaw)
    obj_c1[new_o] = NPC_SHIRTS[random.randint(0, len(NPC_SHIRTS) - 1)]
    obj_c2[new_o] = NPC_PANTS[random.randint(0, len(NPC_PANTS) - 1)]
    obj_c3[new_o] = NPC_SKINS[random.randint(0, len(NPC_SKINS) - 1)]
    if new_kind == 23:
        obj_c3[new_o] = NPC_CAPS[random.randint(0, len(NPC_CAPS) - 1)]
    obj_z[new_o] = 0
    npc_obj[new_n] = new_o
    npc_role[new_n] = role
    npc_st[new_n] = ST_FREE
    npc_t[new_n] = 0
    npc_t2[new_n] = 0
    npc_tc[new_n] = -1
    npc_fs[new_n] = 1
    npc_hp[new_n] = 60
    npc_ph[new_n] = random.randint(0, 359)
    npc_n[new_n] = 0
    npc_imp[new_n] = 0
    npc_car[new_n] = -1
    npc_pump[new_n] = -1
    npc_wp[new_n] = 0
    npc_face[new_n] = -1
    npc_hurt[new_n] = 0
    npc_lc[new_n] = -1
    npc_said[new_n] = 0
    npc_aggr[new_n] = 0
    npc_door[new_n] = -1
    npc_aware[new_n] = 0
    npc_vis[new_n] = 0
    npc_vis_t[new_n] = 0
    npc_near[new_n] = 0
    npc_blk[new_n] = 0
    npc_pers[new_n] = 0
    npc_var[new_n] = 0
    npc_mood[new_n] = random.randint(0, 2)
    npc_req[new_n] = -1
    npc_stealing[new_n] = 0
    npc_facev[new_n] = 0
    npc_dbl[new_n] = 0
    npc_carid[new_n] = -1
    npc_hx[new_n] = x
    npc_hy[new_n] = y
    npc_ev[new_n] = 0
    npc_prepay[new_n] = 0
    npc_v[new_n] = 0
    npc_gt[new_n] = 0
    npc_gk[new_n] = 0
    npc_item[new_n] = -1
    if cust_faces_all > 0 and role == R_CUST:
        npc_set_face(new_o, cust_faces_all)
    return new_n


def npc_remove(n):
    """despawn an NPC (and its car); a body keeps its object."""
    global npc_ray_n, npc_gil
    remove_o = npc_obj[n]
    if remove_o < 0:
        return
    npc_dequeue(n)
    npc_drop_item(n)
    if npc_carid[n] >= 0:
        traffic_customer_lost(npc_carid[n])     # driver gone (dead, arrested, cleared): car stays
        npc_carid[n] = -1
    if cust_co_n == n:
        cust_pov_close()
    if obj_k[remove_o] != NPC_K_BODY:
        free_obj(remove_o)
    if npc_car[n] >= 0:
        free_obj(npc_car[n])
        npc_car[n] = -1
    if npc_pump[n] >= 0:
        npc_pump_used[npc_pump[n]] = 0
        npc_pump[n] = -1
    if npc_ray_n == n:
        npc_ray_n = -1
    if npc_gil == remove_o:
        npc_gil = -1
    npc_obj[n] = -1
    npc_st[n] = ST_FREE


def npc_walk_in(role, kind, from_east):
    walk_in_x = NPC_WEST_X
    if from_east == 1:
        walk_in_x = NPC_EAST_X
    walk_in_n = npc_new(role, kind, walk_in_x, NPC_SIDEWALK_Y, 0)
    if walk_in_n < 0:
        return -1
    npc_st[walk_in_n] = ST_TO_DOOR
    npc_goto(walk_in_n, NPC_DOOR_OUT_X, NPC_DOOR_OUT_Y)
    return walk_in_n


def npc_spawn_customer(kind):
    """customer (kind NPC_K_CUSTOMER or NPC_K_COP) arriving by car if a pump is free; returns obj or -1.
    Round 3: a customer gets a personality (customers.py); TRAFFIC may bring the car instead."""
    spawn_customer_pers = P_NORMAL
    if kind == NPC_K_COP:
        spawn_customer_pers = P_COP
    elif npc_spawned >= 2:
        spawn_customer_pers = cust_pick_pers()
    return npc_spawn_pers(spawn_customer_pers)


def npc_spawn_pers(pers):
    """spawn a customer with personality pers now (car at a free pump, TRAFFIC's car, or on foot)."""
    global npc_spawned
    spawn_customer_role = R_CUST
    spawn_customer_kind = cust_kind_for(pers)
    if pers == P_COP:
        spawn_customer_role = R_COP
        spawn_customer_kind = NPC_K_COP
    if spawn_customer_role == R_CUST and pers < P_FIRST_TALKER and CUST_WALK_ONLY[pers] == 0:
        if traffic_request_car() == 1:
            cust_pend.append(pers)              # TRAFFIC calls cust_arrive_from_car when it's parked
            npc_spawned += 1
            return -1
    spawn_customer_free = []
    for p in range(4):
        if npc_pump_used[p] == 0:
            spawn_customer_free.append(p)
    if len(spawn_customer_free) == 0 or CUST_WALK_ONLY[pers] == 1:
        spawn_customer_n = npc_walk_in(spawn_customer_role, spawn_customer_kind, random.randint(0, 1))
        if spawn_customer_n < 0:
            return -1
    else:
        spawn_customer_n = npc_new(spawn_customer_role, spawn_customer_kind, -5, CAR_ROAD_Y, 0)
        if spawn_customer_n < 0:
            return -1
        p = spawn_customer_free[random.randint(0, len(spawn_customer_free) - 1)]
        npc_pump[spawn_customer_n] = p
        npc_pump_used[p] = 1
        spawn_customer_car = spawn_obj(NPC_K_CAR, -5, CAR_ROAD_Y, 0)
        obj_c1[spawn_customer_car] = NPC_SHIRTS[random.randint(0, len(NPC_SHIRTS) - 1)]
        npc_car[spawn_customer_n] = spawn_customer_car
        obj_hide[npc_obj[spawn_customer_n]] = 1
        npc_st[spawn_customer_n] = ST_CAR_IN
        npc_wp[spawn_customer_n] = 1
        sfx_at("car_arrive", 0, CAR_ROAD_Y)
    npc_n[spawn_customer_n] = random.randint(1, 3)
    if npc_spawned < 2:
        npc_n[spawn_customer_n] = 1            # the first customers of the night don't dawdle
    npc_spawned += 1
    if spawn_customer_role == R_COP:
        npc_hp[spawn_customer_n] = 120
        npc_n[spawn_customer_n] = 1
    cust_setup(spawn_customer_n, pers)
    return npc_obj[spawn_customer_n]


def npc_schedule(kind, at_clock):
    npc_sk.append(kind)
    npc_sa.append(at_clock)


def npc_spawn_gil():
    global npc_gil, npc_gil_result
    spawn_gil_n = npc_walk_in(R_GIL, NPC_K_CUSTOMER, 0)
    if spawn_gil_n < 0:
        return -1
    spawn_gil_o = npc_obj[spawn_gil_n]
    obj_c1[spawn_gil_o] = 11          # maroon flannel
    obj_c2[spawn_gil_o] = 6
    obj_c3[spawn_gil_o] = 14          # gray hair
    npc_hp[spawn_gil_n] = 70
    npc_n[spawn_gil_n] = 0
    npc_gil = spawn_gil_o
    npc_gil_result = 0
    return spawn_gil_o


def npc_kill_ray():
    if npc_ray_n >= 0:
        npc_remove(npc_ray_n)


def npc_ray_glimpse(spot):
    global npc_ray_n
    if npc_ray_n >= 0:
        if npc_role[npc_ray_n] == R_HUNTER or npc_role[npc_ray_n] == R_RAYC:
            return -1
        npc_kill_ray()
    ray_glimpse_x = RAY_GLIMPSE_X[spot]
    ray_glimpse_y = RAY_GLIMPSE_Y[spot]
    ray_glimpse_n = npc_new(R_GLIMPSE, NPC_K_RAY, ray_glimpse_x, ray_glimpse_y, atan2d(py - ray_glimpse_y, px - ray_glimpse_x))
    if ray_glimpse_n < 0:
        return -1
    npc_st[ray_glimpse_n] = ST_GLIMPSE
    npc_n[ray_glimpse_n] = spot
    npc_t[ray_glimpse_n] = 0
    npc_t2[ray_glimpse_n] = 0
    npc_ray_n = ray_glimpse_n
    return npc_obj[ray_glimpse_n]


def npc_ray_customer():
    global npc_ray_n
    npc_kill_ray()
    ray_customer_n = npc_walk_in(R_RAYC, NPC_K_RAY, 1)
    if ray_customer_n < 0:
        return -1
    npc_n[ray_customer_n] = 0
    npc_hp[ray_customer_n] = 999
    npc_ray_n = ray_customer_n
    return npc_obj[ray_customer_n]


def npc_set_ray_mode(mode):
    global npc_ray_mode, npc_ray_n, npc_caught, npc_ray_calmed
    npc_ray_mode = mode
    if mode == "off":
        npc_kill_ray()
        return
    if npc_ray_n >= 0:
        if npc_role[npc_ray_n] == R_HUNTER:
            return
        npc_kill_ray()
    npc_caught = 0
    npc_ray_calmed = 0
    set_ray_mode_best = 0
    set_ray_mode_bd = -1
    # start at the patrol point with the longest walk to the player, but at most ~27 m of path
    npc_bfs(0, npc_snap(npc_cell(px, py)))
    for k in range(N_PATROL):
        set_ray_mode_d = npc_fd[npc_snap(npc_cell(PATROL_X[k], PATROL_Y[k]))]
        if set_ray_mode_d > set_ray_mode_bd and set_ray_mode_d * CELL < 27:
            set_ray_mode_bd = set_ray_mode_d
            set_ray_mode_best = k
    set_ray_mode_ex = npc_fd[npc_snap(npc_cell(SPOT_EXIT_X, SPOT_EXIT_Y - 1.0))]
    if py < SPOT_EXIT_Y - 1.5 and set_ray_mode_ex * CELL > 12:
        # he comes from his shed in the alley, in through the back exit (forcing it if it's shut)
        set_ray_mode_n = npc_new(R_HUNTER, NPC_K_RAY, NPC_RAY_ENTRY_X, NPC_RAY_ENTRY_Y, 270)
        if set_ray_mode_n < 0:
            return
        # he stands at the shed door for a while first (visible on the alley camera)
        npc_st[set_ray_mode_n] = ST_R_LOOK
        npc_t[set_ray_mode_n] = RAY_SHED_WAIT
        npc_face[set_ray_mode_n] = 270
        npc_n[set_ray_mode_n] = NPC_FROM_SHED
    else:
        # the player is in the alley or right by the exit: start him at the far patrol point
        set_ray_mode_n = npc_new(R_HUNTER, NPC_K_RAY, PATROL_X[set_ray_mode_best], PATROL_Y[set_ray_mode_best], 0)
        if set_ray_mode_n < 0:
            return
        npc_st[set_ray_mode_n] = ST_R_LOOK
        npc_t[set_ray_mode_n] = 2
        npc_n[set_ray_mode_n] = set_ray_mode_best
    npc_hp[set_ray_mode_n] = 999
    npc_ray_n = set_ray_mode_n


def npc_closing():
    """1:00 AM: no more arrivals; anyone still browsing heads for the register."""
    cust_on_closing()
    npc_sk.clear()
    npc_sa.clear()
    for n in range(NPC_MAX):
        if npc_obj[n] >= 0:
            if npc_role[n] == R_CUST and (npc_st[n] == ST_BROWSE or npc_st[n] == ST_BROWSE_GO):
                npc_n[n] = 0
                npc_join_queue(n)


def npc_people_near(x, y, r):
    """number of visible NPC people within r m of (x, y)."""
    people_near_c = 0
    for n in range(NPC_MAX):
        people_near_o = npc_obj[n]
        if people_near_o >= 0:
            if obj_hide[people_near_o] == 0 and npc_role[n] != R_GLIMPSE:
                if (obj_x[people_near_o] - x) ** 2 + (obj_y[people_near_o] - y) ** 2 < r * r:
                    people_near_c += 1
    return people_near_c


def npc_clear():
    global npc_caught, npc_ray_calmed, npc_ray_mode
    cust_pov_close()
    cust_pend.clear()
    for n in range(NPC_MAX):
        npc_remove(n)
    npc_queue.clear()
    npc_sk.clear()
    npc_sa.clear()
    npc_caught = 0
    npc_ray_calmed = 0
    npc_ray_mode = "off"


# ------------------------------------------------------------------ register queue

def npc_dequeue(n):
    for q in range(len(npc_queue)):
        if npc_queue[q] == n:
            del npc_queue[q]
            for j in range(len(npc_queue)):
                dequeue_m = npc_queue[j]
                if npc_st[dequeue_m] == ST_QUEUE_WAIT or npc_st[dequeue_m] == ST_QUEUE_GO:
                    npc_st[dequeue_m] = ST_QUEUE_GO
                    npc_goto(dequeue_m, SPOT_QUEUE_X, SPOT_QUEUE_Y + NPC_QUEUE_GAP * min(j, NPC_QUEUE_MAX - 1))
            return


def npc_join_queue(n):
    npc_queue.append(n)
    join_queue_j = len(npc_queue) - 1
    npc_st[n] = ST_QUEUE_GO
    npc_goto(n, SPOT_QUEUE_X, SPOT_QUEUE_Y + NPC_QUEUE_GAP * min(join_queue_j, NPC_QUEUE_MAX - 1))


def npc_waiting_at_register():
    """Round 3: checkout is customers.py's scanning POV, so tasks' old checkout never starts (-1)."""
    if CUST_POV == 1:
        return -1
    return npc_front()


def npc_front():
    """object id of the customer waiting at the front of the line (ready to be rung up), or -1."""
    if len(npc_queue) > 0:
        waiting_at_register_n = npc_queue[0]
        if npc_st[waiting_at_register_n] == ST_QUEUE_WAIT:
            return npc_obj[waiting_at_register_n]
    return -1


def npc_checkout_done(obj):
    global npc_ray_visited, npc_gil_result
    checkout_done_n = npc_find(obj)
    if checkout_done_n < 0:
        return
    if npc_st[checkout_done_n] != ST_QUEUE_WAIT and npc_st[checkout_done_n] != ST_QUEUE_GO:
        return
    npc_dequeue(checkout_done_n)
    if npc_role[checkout_done_n] == R_RAYC:
        npc_sfx(checkout_done_n, "coins")
        npc_say("ray_not_danny", 1)
        npc_ray_visited = 1
        npc_st[checkout_done_n] = ST_STARE
        npc_t[checkout_done_n] = 4.5
        return
    if npc_role[checkout_done_n] == R_GIL:
        npc_say("gil_thanks", 1)
    elif npc_role[checkout_done_n] == R_COP:
        npc_say(f"cop_coffee_{random.randint(2, 3)}", 0)
    checkout_done_hold = 1.0
    if npc_role[checkout_done_n] == R_CUST:
        checkout_done_hold = cust_checkout_bye(checkout_done_n)
    npc_st[checkout_done_n] = ST_PAY
    npc_t[checkout_done_n] = max(checkout_done_hold, 1.2)
    npc_gesture(checkout_done_n, 3, 1.1)        # hands over the cash, takes the bag


def npc_leave(n):
    npc_dequeue(n)
    npc_st[n] = ST_LEAVE_IN
    npc_goto(n, NPC_DOOR_IN_X, NPC_DOOR_IN_Y)


# ------------------------------------------------------------------ violence & reactions

def npc_is_person(n):
    is_person_r = npc_role[n]
    return is_person_r == R_CUST or is_person_r == R_RAYC or is_person_r == R_GIL or is_person_r == R_COP


def npc_flee(n):
    npc_dequeue(n)
    npc_st[n] = ST_FLEE
    npc_t[n] = 0
    npc_goto(n, NPC_DOOR_OUT_X, NPC_DOOR_OUT_Y)


def npc_panic_from(x, y, skip):
    panic_from_said = 0
    for m in range(NPC_MAX):
        if m != skip and npc_obj[m] >= 0:
            if npc_is_person(m) == 1 and npc_role[m] != R_RAYC:
                panic_from_st = npc_st[m]
                if panic_from_st != ST_FLEE and panic_from_st != ST_FIGHT and panic_from_st != ST_CAR_IN and panic_from_st != ST_CAR_OUT and panic_from_st != ST_FLINCH:
                    panic_from_o = npc_obj[m]
                    panic_from_dx = obj_x[panic_from_o] - x
                    panic_from_dy = obj_y[panic_from_o] - y
                    if panic_from_dx * panic_from_dx + panic_from_dy * panic_from_dy < 196 and obj_hide[panic_from_o] == 0:
                        if npc_los(obj_x[panic_from_o], obj_y[panic_from_o], x, y) == 1:
                            if npc_role[m] == R_COP:
                                npc_st[m] = ST_FIGHT
                                npc_t[m] = 0
                            else:
                                npc_flee(m)
                            if panic_from_said == 0:
                                npc_say(f"cust_scared_{random.randint(1, 4)}", 1)
                                panic_from_said = 1


def npc_hit(obj, damage):
    """the player hit object obj (an NPC): flinch, bleed, flee or fight back, maybe fall."""
    global customers_hurt, customers_killed, npc_gil_result, npc_gil
    hit_n = npc_find(obj)
    if hit_n < 0:
        return
    hit_o = npc_obj[hit_n]
    hit_role = npc_role[hit_n]
    if hit_role == R_HUNTER:
        if npc_st[hit_n] != ST_R_CALMED and npc_st[hit_n] != ST_R_CAUGHT:
            npc_st[hit_n] = ST_FLINCH
            npc_t[hit_n] = 1.1
            npc_lsx[hit_n] = px
            npc_lsy[hit_n] = py
        return
    if hit_role == R_GLIMPSE:
        return
    if npc_st[hit_n] == ST_CAR_IN or npc_st[hit_n] == ST_CAR_OUT:
        return
    add_decal(obj_x[hit_o] + random.uniform(-0.2, 0.2), obj_y[hit_o] + random.uniform(-0.2, 0.2),
              random.uniform(0.08, 0.15), NPC_BLOOD, 75)
    if npc_hurt[hit_n] == 0:
        npc_hurt[hit_n] = 1
        customers_hurt += 1
    if hit_role == R_GIL:
        npc_gil_result = 4
    if hit_role != R_RAYC:
        npc_hp[hit_n] = npc_hp[hit_n] - damage
    npc_dequeue(hit_n)
    npc_panic_from(obj_x[hit_o], obj_y[hit_o], hit_n)
    if npc_hp[hit_n] <= 0:
        # falls: the object becomes a body lying where they stood
        customers_killed += 1
        obj_k[hit_o] = NPC_K_BODY
        obj_pose[hit_o] = 1
        obj_anim[hit_o] = 0
        add_decal(obj_x[hit_o] + cosd(obj_yaw[hit_o]) * 0.2, obj_y[hit_o] + sind(obj_yaw[hit_o]) * 0.2, 0.45, NPC_BLOOD, 85)
        npc_sfx(hit_n, "body_fall")
        if npc_car[hit_n] >= 0:
            npc_car[hit_n] = -1       # the car stays parked at the pump
            npc_pump[hit_n] = -1
        if npc_gil == hit_o:
            npc_gil = -1
        npc_remove(hit_n)
        return
    if hit_role == R_GIL:
        npc_say("gil_hit", 1)
    elif hit_role != R_RAYC:
        npc_say(f"cust_hit_{random.randint(1, CUST_HIT_COUNT)}", 1)
    if npc_aggr[hit_n] == 0:
        hit_chance = 0.35
        if hit_role == R_COP:
            hit_chance = 1
        if hit_role == R_GIL:
            hit_chance = 0.1
        if hit_role == R_RAYC:
            hit_chance = 0
        npc_aggr[hit_n] = 2
        if random.random() < hit_chance:
            npc_aggr[hit_n] = 1
    npc_st[hit_n] = ST_FLINCH
    npc_t[hit_n] = 0.45
    obj_anim[hit_o] = -1


# ------------------------------------------------------------------ per-role updates

def npc_car_wp(n, k):
    """car waypoint k for this NPC's pump: sets npc_wx, npc_wy."""
    global npc_wx, npc_wy
    car_wp_p = npc_pump[n]
    car_wp_cx = PUMP_X[car_wp_p] + 0.3
    car_wp_cy = CAR_PARK_Y[car_wp_p]
    npc_wx = car_wp_cx
    npc_wy = car_wp_cy
    if k == 0:
        npc_wx = -5
        npc_wy = CAR_ROAD_Y
    elif k == 1:
        npc_wx = car_wp_cx - 5
        npc_wy = CAR_ROAD_Y
    elif k == 2:
        npc_wx = car_wp_cx - 1.8
    elif k == 4:
        npc_wx = car_wp_cx + 2.5
    elif k == 5:
        npc_wx = car_wp_cx + 6
        npc_wy = CAR_ROAD_Y
    elif k == 6:
        npc_wx = MAP_W * CELL + 6
        npc_wy = CAR_ROAD_Y


def npc_drive(n, speed):
    """move the car toward its current waypoint; 1 when it reached the last one of the leg."""
    drive_car = npc_car[n]
    npc_car_wp(n, npc_wp[n])
    drive_dx = npc_wx - obj_x[drive_car]
    drive_dy = npc_wy - obj_y[drive_car]
    drive_dist = math.sqrt(drive_dx * drive_dx + drive_dy * drive_dy)
    drive_step = speed * dt
    if drive_dist <= drive_step:
        obj_x[drive_car] = npc_wx
        obj_y[drive_car] = npc_wy
        if npc_wp[n] == 3 or npc_wp[n] == 6:
            return 1
        npc_wp[n] = npc_wp[n] + 1
        return 0
    obj_x[drive_car] = obj_x[drive_car] + drive_dx / drive_dist * drive_step
    obj_y[drive_car] = obj_y[drive_car] + drive_dy / drive_dist * drive_step
    drive_want = atan2d(drive_dy, drive_dx)
    if npc_wp[n] == 3:
        drive_want = 0
    drive_a = npc_adiff(drive_want, obj_yaw[drive_car])
    obj_yaw[drive_car] = obj_yaw[drive_car] + drive_a * min(1, dt * 4)
    return 0


def npc_exit_x(n):
    return PUMP_X[npc_pump[n]] + 1.2


def npc_exit_y(n):
    return CAR_PARK_Y[npc_pump[n]] + 1.2


def npc_after_enter(n):
    """inside the store: browse, or a role-specific first stop."""
    after_enter_role = npc_role[n]
    if after_enter_role == R_GIL or after_enter_role == R_RAYC or after_enter_role == R_COP:
        npc_st[n] = ST_BROWSE_GO
        npc_face[n] = 180
        npc_goto(n, NPC_COFFEE_X, NPC_COFFEE_Y)
        return
    npc_next_browse(n)


def npc_next_browse(n):
    if npc_n[n] <= 0:
        if cust_before_queue(n) == 1:
            return
        npc_join_queue(n)
        return
    npc_n[n] = npc_n[n] - 1
    next_browse_k = random.randint(0, N_BROWSE - 1)
    npc_st[n] = ST_BROWSE_GO
    npc_face[n] = BROWSE_YAW[next_browse_k]
    npc_goto(n, BROWSE_X[next_browse_k], BROWSE_Y[next_browse_k])


def npc_face_player(n, rate):
    face_player_o = npc_obj[n]
    npc_turn(face_player_o, atan2d(py - obj_y[face_player_o], px - obj_x[face_player_o]), rate)


def npc_update_person(n):
    global npc_walkouts, npc_gil_result, npc_gil, health, npc_panic, npc_ray_visited, npc_coins_obj
    update_person_o = npc_obj[n]
    update_person_st = npc_st[n]
    update_person_role = npc_role[n]
    if update_person_st == ST_CAR_IN:
        if npc_drive(n, 6) == 1:
            obj_x[update_person_o] = npc_exit_x(n)
            obj_y[update_person_o] = npc_exit_y(n)
            obj_yaw[update_person_o] = 90
            obj_hide[update_person_o] = 0
            sfx_at("car_door", obj_x[npc_car[n]], obj_y[npc_car[n]])
            npc_st[n] = ST_TO_DOOR
            npc_goto(n, NPC_DOOR_OUT_X, NPC_DOOR_OUT_Y)
    elif update_person_st == ST_TO_DOOR:
        update_person_r = npc_walk(n, NPC_WALK_SPEED)
        if update_person_r == 2:
            set_door(npc_door[n], 1)
        if update_person_r == 1:
            npc_st[n] = ST_ENTER
            npc_goto(n, NPC_DOOR_IN_X, NPC_DOOR_IN_Y)
    elif update_person_st == ST_ENTER:
        update_person_r = npc_walk(n, NPC_WALK_SPEED)
        if update_person_r == 2:
            set_door(npc_door[n], 1)
        if update_person_r == 1:
            npc_after_enter(n)
    elif update_person_st == ST_BROWSE_GO:
        if npc_walk(n, NPC_WALK_SPEED) == 1:
            npc_st[n] = ST_BROWSE
            npc_t[n] = random.uniform(2.5, 6)
            if update_person_role == R_CUST:
                cust_on_browse(n)
                npc_gesture(n, 1, 1.5)          # reaches for something on the shelf
            if update_person_role == R_GIL:
                npc_say("gil_order", 0)
                npc_st[n] = ST_GIL_PACE
                npc_t[n] = 0
                npc_t2[n] = 0
                npc_said[n] = 0
                npc_n[n] = 0
            if update_person_role == R_COP:
                npc_say("cop_coffee_1", 0)
    elif update_person_st == ST_BROWSE:
        npc_turn(update_person_o, npc_face[n], 300)
        obj_anim[update_person_o] = obj_anim[update_person_o] * 0.85
        npc_t[n] = npc_t[n] - dt
        if npc_t[n] <= 0:
            if update_person_role == R_CUST:
                npc_next_browse(n)
            else:
                npc_join_queue(n)
    elif update_person_st == ST_QUEUE_GO:
        if npc_walk(n, NPC_WALK_SPEED) == 1:
            npc_st[n] = ST_QUEUE_WAIT
            if len(npc_queue) > 0 and npc_queue[0] == n and npc_said[n] == 0:
                npc_said[n] = 1
                if update_person_role == R_RAYC:
                    npc_say("ray_coins", 1)
                    if npc_coins_obj == -1:     # he counts his coins out on the counter
                        npc_coins_obj = spawn_obj(K_COINS, SPOT_REGISTER_X - 0.25, SPOT_REGISTER_Y + 0.1, 0)
                        obj_z[npc_coins_obj] = 0
                elif update_person_role == R_CUST or update_person_role == R_COP:
                    cust_front_greet(n)
            if len(npc_queue) > 0 and npc_queue[0] == n and update_person_role == R_CUST and npc_item[n] < 0:
                npc_gesture(n, 2, 1.3)          # sets the items on the counter
    elif update_person_st == ST_QUEUE_WAIT:
        npc_turn(update_person_o, 270, 300)
        obj_anim[update_person_o] = obj_anim[update_person_o] * 0.85
        update_person_first = 0
        if len(npc_queue) > 0:
            if npc_queue[0] == n:
                update_person_first = 1
        if cust_co_n == n:
            npc_face_player(n, 200)         # being rung up (checkout POV): patient
        elif update_person_first == 1 and npc_said[n] == 0 and (update_person_role == R_CUST or update_person_role == R_COP):
            npc_said[n] = 1
            cust_front_greet(n)
        else:
            npc_imp[n] = npc_imp[n] + dt * (1 if update_person_first == 1 else 0.4)
        if update_person_first == 1 and npc_pers[n] >= P_FIRST_TALKER:
            cust_front_talk(n)
        update_person_imp = npc_imp[n]
        if update_person_role == R_RAYC:
            npc_face_player(n, 200)
            if update_person_imp > 20 and npc_said[n] < 2:
                npc_said[n] = 2
                npc_say("ray_counting", 0)
            if update_person_imp > 75:
                # never rung up: he leaves the coins on the counter and goes (never blocks the line)
                npc_sfx(n, "coins")
                npc_say("ray_not_danny", 1)
                npc_ray_visited = 1
                npc_leave(n)
        elif update_person_role == R_CUST or update_person_role == R_COP:
            if update_person_imp > 25 and npc_said[n] < 2:
                npc_said[n] = 2
                npc_say_n(n, f"cust_wait_{random.randint(5, 6)}", 0)
            if update_person_imp > 50 and npc_said[n] < 3:
                npc_said[n] = 3
                npc_say_n(n, f"cust_wait_{random.randint(2, 3)}", 0)
            if update_person_imp > 80 * CUST_PATIENCE[npc_pers[n]]:
                npc_say_n(n, "cust_wait_4", 1)
                npc_walkouts += 1
                cust_walked_out(n)
                npc_leave(n)
        elif update_person_role == R_GIL:
            if update_person_imp > 90:
                npc_leave(n)
    elif update_person_st == ST_PAY:
        npc_t[n] = npc_t[n] - dt
        npc_face_player(n, 300)
        if npc_t[n] <= 0:
            npc_leave(n)
    elif update_person_st == ST_STARE:
        npc_t[n] = npc_t[n] - dt
        npc_face_player(n, 200)
        obj_anim[update_person_o] = 0
        if npc_t[n] <= 0:
            npc_leave(n)
    elif update_person_st == ST_LEAVE_IN or update_person_st == ST_LEAVE_OUT or update_person_st == ST_FLEE:
        update_person_spd = NPC_WALK_SPEED
        if update_person_st == ST_FLEE:
            update_person_spd = NPC_RUN_SPEED
            npc_panic = 1
        update_person_r = npc_walk(n, update_person_spd)
        if update_person_r == 2:
            set_door(npc_door[n], 1)
        if update_person_r == 1:
            if update_person_st == ST_LEAVE_IN:
                npc_st[n] = ST_LEAVE_OUT
                npc_goto(n, NPC_DOOR_OUT_X, NPC_DOOR_OUT_Y)
            elif npc_carid[n] >= 0:
                npc_st[n] = ST_TO_CAR
                npc_goto(n, npc_hx[n], npc_hy[n])
            elif npc_car[n] >= 0:
                npc_st[n] = ST_TO_CAR
                npc_aggr[n] = 3 if update_person_st == ST_FLEE else npc_aggr[n]
                npc_goto(n, npc_exit_x(n), npc_exit_y(n))
            elif cust_on_outside(n) == 1:
                pass
            else:
                npc_st[n] = ST_WALK_OFF
                if update_person_role == R_RAYC:
                    npc_goto(n, NPC_EAST_X, NPC_SIDEWALK_Y)
                else:
                    npc_goto(n, NPC_WEST_X, NPC_SIDEWALK_Y)
    elif update_person_st == ST_TO_CAR:
        update_person_spd = NPC_WALK_SPEED
        if npc_aggr[n] == 3:
            update_person_spd = NPC_RUN_SPEED
        update_person_r = npc_walk(n, update_person_spd)
        if update_person_r == 1 and npc_carid[n] >= 0:
            # TRAFFIC's car: hand the car back (it drives off) and despawn the driver
            sfx_at("car_door", obj_x[update_person_o], obj_y[update_person_o])
            traffic_customer_done(npc_carid[n])
            npc_carid[n] = -1
            npc_remove(n)
        elif update_person_r == 1:
            obj_hide[update_person_o] = 1
            sfx_at("car_door", obj_x[npc_car[n]], obj_y[npc_car[n]])
            npc_st[n] = ST_CAR_OUT
            sfx_at("car_leave", obj_x[npc_car[n]], obj_y[npc_car[n]])
            npc_wp[n] = 4
    elif update_person_st == ST_CAR_OUT:
        update_person_spd = 5
        if npc_aggr[n] == 3:
            update_person_spd = 9
        if npc_drive(n, update_person_spd) == 1:
            npc_remove(n)
    elif update_person_st == ST_WALK_OFF:
        update_person_spd = NPC_WALK_SPEED
        if npc_aggr[n] >= 2:
            update_person_spd = NPC_RUN_SPEED
        if npc_walk(n, update_person_spd) == 1:
            npc_remove(n)
    elif update_person_st == ST_FLINCH:
        npc_t[n] = npc_t[n] - dt
        obj_anim[update_person_o] = obj_anim[update_person_o] * 0.9
        if npc_t[n] <= 0:
            if npc_aggr[n] == 1:
                npc_st[n] = ST_FIGHT
                npc_t[n] = 0
                npc_t2[n] = 0
            else:
                npc_flee(n)
    elif update_person_st == ST_FIGHT:
        npc_panic = 1
        npc_t2[n] = npc_t2[n] + dt
        update_person_dx = px - obj_x[update_person_o]
        update_person_dy = py - obj_y[update_person_o]
        update_person_dist = math.sqrt(update_person_dx * update_person_dx + update_person_dy * update_person_dy)
        npc_chase_field()
        if update_person_dist > 12 or npc_t2[n] > 25:
            npc_flee(n)
        elif update_person_dist > 0.85:
            update_person_r = npc_walk_dyn(n, 2.2)
            if update_person_r == 2:
                set_door(npc_door[n], 1)
        else:
            npc_face_player(n, 500)
            npc_t[n] = npc_t[n] - dt
            obj_anim[update_person_o] = obj_anim[update_person_o] * 0.8
            if npc_t[n] <= 0:
                npc_t[n] = random.uniform(0.9, 1.3)
                obj_anim[update_person_o] = -1
                sfx("punch")
                sfx("hurt_grunt")
                update_person_dmg = random.randint(6, 9)
                if update_person_role == R_COP:
                    update_person_dmg = 12
                health = max(0, health - update_person_dmg)
    elif update_person_st >= ST_C_FIRST:
        cust_update_state(n)
    elif update_person_st == ST_GIL_PACE or update_person_st == ST_GIL_BANG:
        npc_update_gil(n)
    elif update_person_st == ST_GIL_CALM:
        npc_t[n] = npc_t[n] + dt
        npc_face_player(n, 200)
        obj_anim[update_person_o] = obj_anim[update_person_o] * 0.85
        if npc_t[n] > 3.5 * (npc_said[n] + 1) and npc_said[n] < GIL_CALM_COUNT:
            npc_said[n] = npc_said[n] + 1
            npc_say(f"gil_calm_{npc_said[n] + 1}", 1)
        if npc_said[n] >= GIL_CALM_COUNT - 1 and npc_t[n] > 3.5 * GIL_CALM_COUNT + 1:
            npc_join_queue(n)


def npc_update_gil(n):
    """panic episode at the coffee station: pace, mutter, hit the counter, leave after a while."""
    global npc_gil_result
    update_gil_o = npc_obj[n]
    npc_t2[n] = npc_t2[n] + dt
    npc_t[n] = npc_t[n] - dt
    if npc_st[n] == ST_GIL_BANG:
        npc_turn(update_gil_o, 180, 600)
        obj_anim[update_gil_o] = sind(npc_t[n] * 1400)
        if npc_t[n] <= 0:
            npc_st[n] = ST_GIL_PACE
            npc_t[n] = 0
        return
    if npc_t2[n] > 95:
        npc_say("gil_panic_6", 1)
        npc_gil_result = 2
        npc_aggr[n] = 2
        npc_leave(n)
        return
    if npc_tc[n] < 0 or npc_walk(n, 1.0) == 1:
        npc_n[n] = 1 - npc_n[n]
        update_gil_off = 1.3 if npc_n[n] == 1 else -1.3
        npc_goto(n, NPC_COFFEE_X + 0.2, NPC_COFFEE_Y + update_gil_off)
    if npc_t[n] <= 0:
        npc_t[n] = random.uniform(5, 8)
        npc_said[n] = npc_said[n] + 1
        if npc_said[n] % 3 == 0:
            npc_st[n] = ST_GIL_BANG
            npc_t[n] = 0.9
            npc_sfx(n, "counter_bang")
        else:
            npc_say(f"gil_panic_{(npc_said[n] - 1) % (GIL_PANIC_COUNT - 1) + 1}", 0)


def npc_calm(obj):
    global npc_gil_result
    calm_n = npc_find(obj)
    if calm_n < 0:
        return
    if npc_role[calm_n] == R_GIL and (npc_st[calm_n] == ST_GIL_PACE or npc_st[calm_n] == ST_GIL_BANG):
        npc_st[calm_n] = ST_GIL_CALM
        npc_t[calm_n] = 0
        npc_said[calm_n] = 0
        npc_gil_result = 1
        npc_say("gil_calm_1", 1)


def npc_send_away(obj):
    global npc_gil_result
    send_away_n = npc_find(obj)
    if send_away_n < 0:
        return
    if npc_is_person(send_away_n) == 0:
        return
    if npc_role[send_away_n] == R_GIL:
        npc_gil_result = 3
        npc_say(f"gil_out_{random.randint(1, 2)}", 1)
    npc_leave(send_away_n)


def npc_player_sees(n):
    """1 if the player is looking at this NPC within max_angle (uses cached LOS)."""
    player_sees_o = npc_obj[n]
    player_sees_a = abs(npc_adiff(atan2d(obj_y[player_sees_o] - py, obj_x[player_sees_o] - px), yaw))
    return player_sees_a


def npc_update_glimpse(n):
    global npc_ray_seen, npc_glimpses
    update_glimpse_o = npc_obj[n]
    update_glimpse_dx = obj_x[update_glimpse_o] - px
    update_glimpse_dy = obj_y[update_glimpse_o] - py
    update_glimpse_dist = math.sqrt(update_glimpse_dx * update_glimpse_dx + update_glimpse_dy * update_glimpse_dy)
    npc_vis_t[n] = npc_vis_t[n] - dt
    if npc_vis_t[n] <= 0:
        npc_vis_t[n] = 0.1
        npc_vis[n] = npc_los(px, py, obj_x[update_glimpse_o], obj_y[update_glimpse_o])
    update_glimpse_a = npc_player_sees(n)
    npc_t2[n] = npc_t2[n] + dt
    if npc_st[n] == ST_GLIMPSE:
        npc_face_player(n, 120)
        obj_anim[update_glimpse_o] = 0
        if npc_vis[n] == 1 and update_glimpse_a < 8:
            npc_t[n] = npc_t[n] + dt
        else:
            npc_t[n] = max(0, npc_t[n] - dt * 0.5)
        if npc_t[n] >= 0.4 or (update_glimpse_dist < 3 and npc_vis[n] == 1):
            if npc_t[n] >= 0.4:
                npc_ray_seen = 1
                if random.random() < 0.7:
                    sfx("stinger_1")
            npc_glimpses += 1
            npc_st[n] = ST_GLIMPSE_ESC
            npc_t[n] = 0
            npc_goto(n, GLIMPSE_ESC_X[npc_n[n]], GLIMPSE_ESC_Y[npc_n[n]])
        elif npc_t2[n] > 120 and (npc_vis[n] == 0 or update_glimpse_a > 45):
            npc_remove(n)
    else:
        if npc_vis[n] == 0 or update_glimpse_a > 45:
            npc_t[n] = npc_t[n] + dt
        if npc_walk(n, 1.6) == 1 or npc_t[n] > 0.5 or npc_t2[n] > 150:
            npc_remove(n)


def npc_ray_line(prefix, count, force):
    npc_say(f"{prefix}{random.randint(1, count)}", force)


def npc_hunter_patrol(n):
    hunter_patrol_k = random.randint(0, N_PATROL - 1)
    if hunter_patrol_k == npc_n[n]:
        hunter_patrol_k = (hunter_patrol_k + 3) % N_PATROL
    if npc_ray_mode == "hunt" and random.random() < RAY_DRAWN:
        # after 3 AM he's drawn toward you: the patrol stop nearest the player (he still has
        # to see or hear you; outside a shut restroom he only tries the handle and listens)
        hunter_patrol_bd = 9999
        for k in range(N_PATROL):
            hunter_patrol_d = (PATROL_X[k] - px) ** 2 + (PATROL_Y[k] - py) ** 2
            if hunter_patrol_d < hunter_patrol_bd and k != npc_n[n]:
                hunter_patrol_bd = hunter_patrol_d
                hunter_patrol_k = k
    npc_n[n] = hunter_patrol_k
    npc_st[n] = ST_R_PATROL
    npc_goto(n, PATROL_X[hunter_patrol_k], PATROL_Y[hunter_patrol_k])


def npc_update_hunter(n):
    global npc_caught, npc_ray_calmed, npc_mutter_t, npc_r_heard_t
    update_hunter_o = npc_obj[n]
    update_hunter_st = npc_st[n]
    update_hunter_hunt = 1 if npc_ray_mode == "hunt" else 0
    update_hunter_dx = px - obj_x[update_hunter_o]
    update_hunter_dy = py - obj_y[update_hunter_o]
    update_hunter_dist = math.sqrt(update_hunter_dx * update_hunter_dx + update_hunter_dy * update_hunter_dy)
    update_hunter_to_p = atan2d(update_hunter_dy, update_hunter_dx)
    update_hunter_facing = abs(npc_adiff(update_hunter_to_p, obj_yaw[update_hunter_o]))
    if update_hunter_st == ST_R_CALMED or update_hunter_st == ST_R_CAUGHT:
        npc_face_player(n, 120)
        obj_anim[update_hunter_o] = obj_anim[update_hunter_o] * 0.9
        return
    # Danny's photo: held, not running, close, Ray facing the player
    if held == "photo" and running == 0 and update_hunter_dist < 2 and update_hunter_facing < 50:
        npc_ray_calmed = 1
        npc_st[n] = ST_R_CALMED
        npc_say("ray_photo_1", 1)
        return
    if update_hunter_dist < 0.75 and update_hunter_st != ST_FLINCH:
        npc_caught = 1
        npc_st[n] = ST_R_CAUGHT
        npc_say("ray_caught_1", 1)
        return
    # sight
    npc_vis_t[n] = npc_vis_t[n] - dt
    if npc_vis_t[n] <= 0:
        npc_vis_t[n] = 0.12
        update_hunter_rng = 15 if update_hunter_hunt == 1 else 10
        if light_level >= 2:
            if flashlight_on == 1:
                update_hunter_rng = update_hunter_rng * 1.2
            else:
                update_hunter_rng = update_hunter_rng * 0.55
        if crouching == 1:
            update_hunter_rng = update_hunter_rng * 0.65
        update_hunter_see = 0
        if update_hunter_dist < update_hunter_rng and (update_hunter_facing < 55 or update_hunter_dist < 1.6):
            update_hunter_see = npc_los(obj_x[update_hunter_o], obj_y[update_hunter_o], px, py)
        npc_vis[n] = update_hunter_see
    if npc_vis[n] == 1:
        npc_aware[n] = min(1.5, npc_aware[n] + dt * (2.2 if update_hunter_hunt == 1 else 1.2))
        npc_lsx[n] = px
        npc_lsy[n] = py
    else:
        npc_aware[n] = max(0, npc_aware[n] - dt * 0.3)
    if npc_aware[n] >= 1 and update_hunter_st != ST_R_CHASE and update_hunter_st != ST_FLINCH and update_hunter_st != ST_R_FORCE:
        npc_st[n] = ST_R_CHASE
        npc_t[n] = 0
        npc_t2[n] = RAY_SPOT_PAUSE
        update_hunter_st = ST_R_CHASE
        npc_ray_line("ray_hunt_", RAY_HUNT_COUNT, 0)
    # hearing
    npc_r_heard_t = npc_r_heard_t - dt
    if update_hunter_st != ST_R_CHASE and update_hunter_st != ST_FLINCH and update_hunter_st != ST_R_FORCE and npc_r_heard_t <= 0:
        if noise > 0 and update_hunter_dist < noise * (0.25 if update_hunter_hunt == 1 else 0.18):
            npc_r_heard_t = 1
            npc_st[n] = ST_R_INVEST
            update_hunter_st = ST_R_INVEST
            npc_goto(n, px, py)
    npc_mutter_t = npc_mutter_t - dt
    if npc_mutter_t <= 0:
        npc_mutter_t = random.uniform(16, 28)
        if update_hunter_st == ST_R_SEARCH or update_hunter_st == ST_R_INVEST:
            npc_ray_line("ray_search_", RAY_SEARCH_COUNT, 0)
        elif update_hunter_st != ST_R_CHASE:
            npc_ray_line("ray_stalk_", RAY_STALK_COUNT, 0)
    update_hunter_ph0 = npc_ph[n]
    update_hunter_r = 0
    if update_hunter_st == ST_R_PATROL or update_hunter_st == ST_R_INVEST or update_hunter_st == ST_R_SEARCH:
        update_hunter_spd = 1.2 if update_hunter_hunt == 1 else 0.9
        if update_hunter_st != ST_R_PATROL:
            update_hunter_spd = 1.5
        update_hunter_r = npc_walk(n, update_hunter_spd)
        if update_hunter_r == 1:
            npc_st[n] = ST_R_LOOK
            npc_t[n] = random.uniform(2, 4) if update_hunter_st == ST_R_PATROL else 4
            npc_face[n] = obj_yaw[update_hunter_o]
            if update_hunter_st == ST_R_PATROL and npc_n[n] == PATROL_RESTROOM and door_open[3] == 0:
                # a shut restroom door: he rattles the handle and listens (keep still...)
                npc_sfx(n, "door_rattle")
                npc_say("ray_door", 0)
                npc_t[n] = 5
                npc_face[n] = 180
    elif update_hunter_st == ST_R_LOOK:
        npc_t[n] = npc_t[n] - dt
        npc_turn(update_hunter_o, npc_face[n] + 70 * sind(npc_t[n] * 70), 90)
        obj_anim[update_hunter_o] = obj_anim[update_hunter_o] * 0.85
        if npc_t[n] <= 0:
            if npc_n[n] == NPC_FROM_SHED:
                npc_n[n] = 0                # first stop: inside, through the back exit
                npc_st[n] = ST_R_PATROL
                npc_goto(n, PATROL_X[0], PATROL_Y[0])
            else:
                npc_hunter_patrol(n)
    elif update_hunter_st == ST_R_CHASE:
        update_hunter_cspd = RAY_CHASE_SPEED if update_hunter_hunt == 1 else RAY_STALK_CHASE
        if npc_vis[n] == 1:
            npc_t[n] = 0
        else:
            npc_t[n] = npc_t[n] + dt
        if npc_t2[n] > 0:
            # spotted you: a beat of staring before he comes (time to turn and run)
            npc_t2[n] = npc_t2[n] - dt
            npc_face_player(n, 300)
            obj_anim[update_hunter_o] = obj_anim[update_hunter_o] * 0.8
        elif npc_t[n] > (5 if update_hunter_hunt == 1 else 3):
            npc_st[n] = ST_R_SEARCH
            npc_aware[n] = 0
            npc_goto(n, npc_lsx[n], npc_lsy[n])
            npc_ray_line("ray_search_", RAY_SEARCH_COUNT, 0)
        elif npc_vis[n] == 1 and update_hunter_dist < 1.6:
            npc_move_toward(n, px, py, update_hunter_cspd, 0)
        else:
            npc_chase_field()
            update_hunter_r = npc_walk_dyn(n, update_hunter_cspd)
    elif update_hunter_st == ST_R_FORCE:
        npc_t[n] = npc_t[n] - dt
        npc_t2[n] = npc_t2[n] - dt
        obj_anim[update_hunter_o] = sind(npc_t[n] * 900) * 0.6
        if npc_t2[n] <= 0:
            npc_t2[n] = 0.8
            npc_sfx(n, "door_bang")
        if npc_t[n] <= 0:
            set_door(npc_door[n], 1)
            npc_sfx(n, "door_force")
            npc_st[n] = npc_prev[n]
            npc_t2[n] = 0
            if npc_prev[n] == ST_R_CHASE:
                npc_aware[n] = 1
    elif update_hunter_st == ST_FLINCH:
        npc_t[n] = npc_t[n] - dt
        obj_anim[update_hunter_o] = obj_anim[update_hunter_o] * 0.9
        if npc_t[n] <= 0:
            npc_st[n] = ST_R_CHASE
            npc_aware[n] = 1.5
            npc_t[n] = 0
            npc_t2[n] = 0
    if update_hunter_r == 2:
        npc_prev[n] = npc_st[n]
        npc_st[n] = ST_R_FORCE
        npc_t[n] = 2.5 if update_hunter_hunt == 1 else 4
        npc_t2[n] = 0
        npc_say("ray_door", 0)
    # heavy footsteps, twice per stride
    if math.floor(npc_ph[n] / 180) != math.floor(update_hunter_ph0 / 180) and update_hunter_dist < 14:
        npc_sfx(n, "heavy_step")


def npc_separate():
    """push overlapping people apart (and off the player)."""
    for a in range(NPC_MAX):
        separate_oa = npc_obj[a]
        if separate_oa >= 0:
            if obj_hide[separate_oa] == 0 and npc_role[a] != R_GLIMPSE:
                for b in range(a + 1, NPC_MAX):
                    separate_ob = npc_obj[b]
                    if separate_ob >= 0:
                        if obj_hide[separate_ob] == 0:
                            separate_dx = obj_x[separate_ob] - obj_x[separate_oa]
                            separate_dy = obj_y[separate_ob] - obj_y[separate_oa]
                            separate_d2 = separate_dx * separate_dx + separate_dy * separate_dy
                            if separate_d2 < 0.25 and separate_d2 > 0.000001:
                                separate_d = math.sqrt(separate_d2)
                                separate_push = (0.5 - separate_d) * 0.5 * min(1, dt * 8)
                                npc_nudge(separate_oa, -separate_dx / separate_d * separate_push, -separate_dy / separate_d * separate_push)
                                npc_nudge(separate_ob, separate_dx / separate_d * separate_push, separate_dy / separate_d * separate_push)
                if npc_role[a] != R_HUNTER:
                    separate_dx = obj_x[separate_oa] - px
                    separate_dy = obj_y[separate_oa] - py
                    separate_d2 = separate_dx * separate_dx + separate_dy * separate_dy
                    if separate_d2 < 0.2 and separate_d2 > 0.000001:
                        separate_d = math.sqrt(separate_d2)
                        separate_push = (0.45 - separate_d) * min(1, dt * 8)
                        npc_nudge(separate_oa, separate_dx / separate_d * separate_push, separate_dy / separate_d * separate_push)


def npc_nudge(o, mx, my):
    nudge_c = npc_cell(obj_x[o] + mx, obj_y[o] + my)
    if nudge_c >= 0 and npc_wgrid[nudge_c] == 1:
        obj_x[o] = obj_x[o] + mx
        obj_y[o] = obj_y[o] + my


def npc_update():
    global npc_line_cd, npc_dyn_t, npc_count, npc_queue_len, npc_panic, npc_dbg_t
    global npc_ray_obj, npc_ray_x, npc_ray_y, npc_ray_dist, npc_ray_state
    npc_line_cd = npc_line_cd - dt
    npc_dyn_t = npc_dyn_t - dt
    if map_version != npc_map_seen:
        npc_rebuild_walk()
    cust_input()
    # scheduled arrivals
    update_k = 0
    while update_k < len(npc_sk):
        if clock >= npc_sa[update_k]:
            update_kind = npc_sk[update_k]
            del npc_sk[update_k]
            del npc_sa[update_k]
            if update_kind == NPC_K_RAY:
                npc_ray_customer()
            elif update_kind == NPC_GIL:
                npc_spawn_gil()
            else:
                npc_spawn_customer(update_kind)
        else:
            update_k += 1
    npc_panic = 0
    update_cnt = 0
    for n in range(NPC_MAX):
        if npc_obj[n] >= 0:
            update_cnt += 1
            update_role = npc_role[n]
            if update_role == R_HUNTER:
                npc_update_hunter(n)
            elif update_role == R_GLIMPSE:
                npc_update_glimpse(n)
            else:
                npc_update_person(n)
    npc_separate()
    for n in range(NPC_MAX):
        if npc_obj[n] >= 0:
            npc_body(n)
    cust_tick()
    npc_count = update_cnt
    npc_queue_len = len(npc_queue)
    if npc_ray_n >= 0:
        update_o = npc_obj[npc_ray_n]
        npc_ray_obj = update_o
        npc_ray_x = obj_x[update_o]
        npc_ray_y = obj_y[update_o]
        npc_ray_dist = math.sqrt((px - npc_ray_x) * (px - npc_ray_x) + (py - npc_ray_y) * (py - npc_ray_y))
        npc_ray_state = NPC_ST_NAMES[npc_st[npc_ray_n]]
    else:
        npc_ray_obj = -1
        npc_ray_dist = 99
        npc_ray_state = "none"
    npc_dbg_t = npc_dbg_t - dt
    if npc_dbg_t <= 0:
        npc_dbg_t = 0.25
        npc_make_debug()
    phys_update()


# ------------------------------------------------------------------ REALISM: gestures, idle, items

def npc_gesture(n, kind, length):
    """right arm reaches out and back over length s (kind 1 shelf, 2 put items on the counter,
    3 pay / take the bag)."""
    npc_gt[n] = length
    npc_gl[n] = length
    npc_gk[n] = kind


def npc_drop_item(n):
    if npc_item[n] >= 0:
        free_obj(npc_item[n])
        npc_item[n] = -1


def npc_body(n):
    """after the state machine: gestures override the arms, idle people shift their weight,
    Karen crosses her arms while she waits."""
    body_o = npc_obj[n]
    body_k = obj_k[body_o]
    body_st = npc_st[n]
    if npc_mv[n] == 0:
        npc_v[n] = 0
    npc_mv[n] = 0
    if body_st != ST_QUEUE_WAIT and body_st != ST_QUEUE_GO and body_st != ST_PAY and npc_item[n] >= 0:
        npc_drop_item(n)
    if body_k == NPC_K_BODY:
        return
    if npc_gt[n] > 0:
        npc_gt[n] = npc_gt[n] - dt
        body_p = 1 - npc_gt[n] / npc_gl[n]
        body_a = 0
        if body_p > 0.2:
            body_a = sind(min(1, (body_p - 0.2) / 0.8) * 180)
        obj_anim[body_o] = 1.7 * body_a
        if body_p > 0.6 and npc_gk[n] == 2:
            npc_gk[n] = 0
            npc_drop_item(n)
            body_x = max(33.6 * CELL, min(44.4 * CELL, obj_x[body_o] + 0.32))
            npc_item[n] = spawn_obj(147, body_x, 19.55 * CELL, random.randint(-20, 20) + 270)
            obj_pose[npc_item[n]] = NPC_ITEM_POSES[random.randint(0, 3)]
            phys_drop(npc_item[n], 0.06, 0, 0, 0)
        if body_p > 0.6 and npc_gk[n] == 3:
            npc_gk[n] = 0
            npc_drop_item(n)
    elif npc_v[n] < 0.05 and abs(obj_anim[body_o]) < 0.3 and body_st != ST_STARE and body_st != ST_GLIMPSE:
        # standing: slow weight shifts from foot to foot (and the body sways a little with it)
        obj_anim[body_o] = 0.14 * sind(timer() * 38 + n * 97)
    if body_k == 140 or body_k == K_KAREN_CROSSED:
        obj_k[body_o] = K_KAREN_CROSSED if (body_st == ST_QUEUE_WAIT and npc_gt[n] <= 0) else 140


def npc_make_debug():
    global npc_debug
    make_debug_s = f"npc {npc_count} q{len(npc_queue)} hurt{customers_hurt} kill{customers_killed} ray:{npc_ray_mode}/{npc_ray_state}"
    for n in range(NPC_MAX):
        make_debug_o = npc_obj[n]
        if make_debug_o >= 0:
            make_debug_s = make_debug_s + f" | {n}:{NPC_ROLE_NAMES[npc_role[n]]} {NPC_ST_NAMES[npc_st[n]]} o{make_debug_o} hp{npc_hp[n]} ({obj_x[make_debug_o]:.1f},{obj_y[make_debug_o]:.1f})"
    npc_debug = make_debug_s
