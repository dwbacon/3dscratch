"""LAST STOP renderer (gray-box stage): interior heightfield raycaster.

Per screen column one ray walks the grid front to back. Two buffers per column:
  ybot  everything below it is drawn (floor, low fixtures, lower wall faces)
  ytop  everything above it is drawn (ceiling, headers, upper wall faces)
Each cell contributes its floor top (lo) and ceiling bottom (hi); where the
next cell's lo is higher we draw the face that rises, where its hi is lower
we draw the header that hangs down. The ray stops when ybot meets ytop.
Equal-colored spans are merged (one pen stroke per run).
"""

from world import *


def stroke(sx, y0, y1, color):
    pen_set_color(color)
    go_to_xy(sx, y0)
    pen_down()
    set_y(y1)
    pen_up()


def fill_band(y0, y1, color):
    h = y1 - y0
    pen_set_color(color)
    pen_set_size(h)
    go_to_xy(-240 - h / 2, (y0 + y1) / 2)
    pen_down()
    go_to_xy(240 + h / 2, (y0 + y1) / 2)
    pen_up()


def engine_init():
    global eng_frames, pick_obj, pick_dist, pick_cell, pick_x, pick_y
    eng_frames = 0
    pick_obj = -1
    pick_dist = 0
    pick_cell = -1
    pick_x = 0
    pick_y = 0
    obj_k = []
    obj_x = []
    obj_y = []
    obj_z = []
    obj_yaw = []
    obj_c1 = []
    obj_c2 = []
    obj_c3 = []
    obj_anim = []
    obj_pose = []
    obj_hide = []
    dec_x = []
    dec_y = []
    dec_r = []
    dec_rgb = []
    dec_a = []
    door_open = [1] * 8


# --- objects & decals (DESIGN.md section 5); drawing comes with the full renderer ---

def spawn_obj(kind, x, y, yaw):
    for i in range(len(obj_k)):
        if obj_k[i] == -1:
            obj_k[i] = kind
            obj_x[i] = x
            obj_y[i] = y
            obj_z[i] = 0
            obj_yaw[i] = yaw
            obj_anim[i] = 0
            obj_pose[i] = 0
            obj_hide[i] = 0
            return i
    obj_k.append(kind)
    obj_x.append(x)
    obj_y.append(y)
    obj_z.append(0)
    obj_yaw.append(yaw)
    obj_c1.append(0)
    obj_c2.append(1)
    obj_c3.append(4)
    obj_anim.append(0)
    obj_pose.append(0)
    obj_hide.append(0)
    return len(obj_k) - 1


def free_obj(i):
    obj_k[i] = -1


def add_decal(x, y, r, color, alpha):
    dec_x.append(x)
    dec_y.append(y)
    dec_r.append(r)
    dec_rgb.append(color)
    dec_a.append(alpha)
    return len(dec_x) - 1


def set_door(door_id, is_open):
    door_open[door_id] = is_open


def pick_center(reach):
    global pick_obj, pick_dist, pick_cell
    pick_obj = -1
    pick_dist = reach
    pick_cell = -1


def screen_point(x, y, z):
    """Project a world point: sets sp_x, sp_y, sp_d (sp_d <= 0 means behind the camera)."""
    global sp_x, sp_y, sp_d
    rx = x - cam_x
    ry = y - cam_y
    sp_d = rx * cosd(cam_yaw) + ry * sind(cam_yaw)
    if sp_d <= NEAR:
        sp_d = 0
        return
    lat = -rx * sind(cam_yaw) + ry * cosd(cam_yaw)
    sp_x = PROJ * lat / sp_d
    sp_y = horizon + (z - cam_z) * PROJ / sp_d


def cast_column(col):
    cam = (2 * col + 1) / COLS - 1
    rdx = cosd(cam_yaw) - sind(cam_yaw) * FOV_PLANE * cam
    rdy = sind(cam_yaw) + cosd(cam_yaw) * FOV_PLANE * cam
    if abs(rdx) < 0.00001:
        rdx = 0.00001
    if abs(rdy) < 0.00001:
        rdy = 0.00001
    sx = -240 + (col + 0.5) * COL_W
    gx = cam_x / CELL
    gy = cam_y / CELL
    mx = math.floor(gx)
    my = math.floor(gy)
    ddx = abs(1 / rdx)
    ddy = abs(1 / rdy)
    if rdx < 0:
        step_x = -1
        sdx = (gx - mx) * ddx
        face_x = 0
    else:
        step_x = 1
        sdx = (mx + 1 - gx) * ddx
        face_x = 1
    if rdy < 0:
        step_y = -1
        sdy = (gy - my) * ddy
        face_y = 2
    else:
        step_y = 1
        sdy = (my + 1 - gy) * ddy
        face_y = 3
    cell = my * MAP_W + mx
    cur_lo = LO[cell]
    cur_hi = HI[cell]
    cur_sky = SKY[cell]
    cur_t = TYPE[cell]
    ybot = -180
    ytop = 180
    run_c = -1          # bottom run (floor side)
    run_y = -180
    top_c = -1          # top run (ceiling side)
    top_y = 180
    for k in range(MAX_STEPS):
        if sdx < sdy:
            dn = sdx * CELL
            sdx += ddx
            mx += step_x
            face = face_x
        else:
            dn = sdy * CELL
            sdy += ddy
            my += step_y
            face = face_y
        if dn < NEAR:
            dn = NEAR
        scale = PROJ / dn
        fog = min(FOG_LEVELS - 1, math.floor(dn / FOG_STEP))
        # floor (top of the low part) of the cell we are leaving
        yf = horizon + (cur_lo - cam_z) * scale
        if yf > ybot:
            c = FLOOR_C[fog * N_TYPES + cur_t]
            if c != run_c:
                if run_c != -1 and ybot > run_y:
                    stroke(sx, run_y, ybot, run_c)
                run_c = c
                run_y = ybot
            ybot = min(yf, ytop)
        # ceiling (bottom of the hanging part) of the cell we are leaving
        if cur_sky == 0:
            yc = horizon + (cur_hi - cam_z) * scale
            if yc < ytop:
                c = CEIL_C[fog * N_TYPES + cur_t]
                if c != top_c:
                    if top_c != -1 and top_y > ytop:
                        stroke(sx, ytop, top_y, top_c)
                    top_c = c
                    top_y = ytop
                ytop = max(yc, ybot)
        if ybot >= ytop:
            break
        if mx < 0 or my < 0 or mx >= MAP_W or my >= MAP_H:
            break
        cell = my * MAP_W + mx
        t = TYPE[cell]
        lo = LO[cell]
        hi = HI[cell]
        wall_c = WALL_C[(face * FOG_LEVELS + fog) * N_TYPES + t]
        # rising face: from our floor up to the next cell's low part
        if lo > cur_lo:
            yl = min(horizon + (lo - cam_z) * scale, ytop)
            if yl > ybot:
                if wall_c != run_c:
                    if run_c != -1 and ybot > run_y:
                        stroke(sx, run_y, ybot, run_c)
                    run_c = wall_c
                    run_y = ybot
                ybot = yl
        nsky = SKY[cell]
        if cur_sky == 1 and nsky == 0:
            # from open sky into a roofed cell: nothing above its roof line is visible
            yr = horizon + (ROOF[cell] - cam_z) * scale
            if yr < ytop:
                if top_c != -1 and top_y > ytop:
                    stroke(sx, ytop, top_y, top_c)
                top_c = -1
                ytop = max(yr, ybot)
                top_y = ytop
        # hanging face: the next cell's header, from its bottom up to the top buffer
        if nsky == 0 and hi < (cur_hi if cur_sky == 0 else ROOF[cell]):
            yh = max(horizon + (hi - cam_z) * scale, ybot)
            if yh < ytop:
                if top_c != -1 and top_y > ytop:
                    stroke(sx, ytop, top_y, top_c)
                top_c = -1
                stroke(sx, yh, ytop, wall_c)
                ytop = yh
                top_y = ytop
        if ybot >= ytop:
            break
        cur_lo = lo
        cur_hi = hi
        cur_sky = SKY[cell]
        cur_t = t
    if run_c != -1 and ybot > run_y:
        stroke(sx, run_y, ybot, run_c)
    if top_c != -1 and top_y > ytop:
        stroke(sx, ytop, top_y, top_c)


def render_world():
    global eng_frames
    pen_clear()
    fill_band(-180, 180, NIGHT_SKY)
    pen_set_size(COL_W + 1)
    for col in range(COLS):
        cast_column(col)
    eng_frames += 1


def walkable(x, y, radius):
    """1 if a circle of `radius` at (x, y) touches no solid cell."""
    for k in range(4):
        cx = x + (radius if k % 2 == 0 else -radius)
        cy = y + (radius if k < 2 else -radius)
        gx = math.floor(cx / CELL)
        gy = math.floor(cy / CELL)
        if gx < 0 or gy < 0 or gx >= MAP_W or gy >= MAP_H:
            return 0
        if SOLID[gy * MAP_W + gx] == 1:
            return 0
    return 1
