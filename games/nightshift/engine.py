"""LAST STOP renderer: interior heightfield raycaster with baked lighting.

Per screen column one ray walks the grid front to back. Two buffers per column:
  ybot  everything below it is drawn (floor, low fixtures, lower wall faces)
  ytop  everything above it is drawn (ceiling, headers, upper wall faces)
Each cell contributes its floor top (lo) and ceiling bottom (hi); where the next
cell's lo is higher we draw the face that rises, where its hi is lower we draw
the header that hangs down. The ray stops when ybot meets ytop.

Lighting is baked at compile time (world.py): per cell and light state a palette
index L for floors (LF), walls (LW, taken from the cell in front of the face) and
ceilings (LC, which also marks lit fixtures as emissive). A color is always
TABLE[L * N + material]; the flashlight only remaps L through BOOST.

After the walls, each column keeps a few occlusion snapshots (distance, ybot,
ytop) so decals and box-model objects drawn afterwards are clipped correctly
(a customer behind a shelf shows only above it).
"""

from world import *
from models import *
from models_place import *

# MPAL_C[L * N_MPAL + p]: model palette (models.py) lit at every light level
MPAL_C = [rgb(min(255, round(MPAL_R[p] * LIT_R[L])), min(255, round(MPAL_G[p] * LIT_G[L])),
              min(255, round(MPAL_B[p] * LIT_B[L]))) if L < N_LIT else
          rgb(min(255, MPAL_R[p] + 30), min(255, MPAL_G[p] + 30), min(255, MPAL_B[p] + 30))
          for L in range(NLP) for p in range(N_MPAL)]
E_GLOW = E_WHITE                # light level used for glowing parts
R2 = 0.70710678
FACE_ANG = [0, 180, 90, 270]    # local face (+x, -x, +y, -y) -> angle

FL_R2 = 0.30                    # flashlight cone radius^2 (screen units, 1 = half width)
FL_DIST = [1 / (1 + (i / 4 / 5.5) ** 2) for i in range(80)]
TEX_D = 14.0                    # walls farther than this are drawn flat
SUB_D = 3.6                     # floors nearer than this draw their 0.3 m quadrants (FQ)
GL_TEX_D = 9.0                  # signs / handprints on glass nearer than this
DEC_TEX_R = 0.2                 # decals at least this big use their decals.png texture


def stroke(sx, y0, y1, color):
    """Vertical span y0..y1 in one column. The pen's round caps are kept inside the
    span (endpoints inset by the cap radius) so span boundaries stay straight; the pen
    is a bit wider than a column so the rounded corners are covered by the neighbors."""
    pen_set_color(color)
    if y1 - y0 > eng_cap2:
        go_to_xy(sx, y0 + eng_cap)
        pen_down()
        set_y(y1 - eng_cap)
    else:
        go_to_xy(sx, (y0 + y1) / 2)
        pen_down()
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
    global eng_vm, eng_frames, pick_obj, pick_dist, pick_cell, pick_x, pick_y, eng_state, eng_flick_t
    global eng_cols, eng_col_w, eng_pen, eng_cap, eng_cap2, sp_x, sp_y, sp_d, vm_kind, vm_fwd, vm_left, vm_up, vm_yaw, vm_pitch
    global eng_tv, eng_lb
    eng_frames = 0
    eng_tv = 0
    eng_lb = 0
    pick_obj = -1
    pick_dist = 0
    pick_cell = -1
    pick_x = 0
    pick_y = 0
    sp_x = 0
    sp_y = 0
    sp_d = 0
    eng_state = 0
    eng_flick_t = 0
    eng_cols = COLS
    eng_col_w = COL_W
    eng_pen = COL_W * 1.42
    eng_cap = eng_col_w * 0.5
    eng_cap2 = eng_cap * 2
    vm_kind = -1
    vm_fwd = 0
    vm_left = 0
    vm_up = 0
    vm_yaw = 0
    vm_pitch = 0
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
    dec_k = []
    door_open = []
    for d in range(N_DOORS):
        door_open.append(DOOR_OPEN_DEFAULT[d])
    ray_dx = [0] * MAX_COLS
    ray_dy = [0] * MAX_COLS
    fl_col = [0] * MAX_COLS
    gl_d = [FAR] * MAX_COLS
    gd_t = [-1] * MAX_COLS
    gd_u = [0] * MAX_COLS
    gd_l = [0] * MAX_COLS
    gd_s = [1] * MAX_COLS
    gd_y0 = [0] * MAX_COLS
    gd_y1 = [0] * MAX_COLS
    gf_lo = [999] * MAX_COLS
    gf_hi = [-999] * MAX_COLS
    occ_n = [0] * MAX_COLS
    occ_d = [0] * (MAX_COLS * MAX_OCC)
    occ_b = [0] * (MAX_COLS * MAX_OCC)
    occ_t = [0] * (MAX_COLS * MAX_OCC)
    order = []
    depth = []
    hits = []
    hit_b = []
    hit_f = []
    hit_l = []
    hit_u = []
    eng_vm = spawn_obj(0, 0, 0, 0)
    obj_k[eng_vm] = -1
    obj_hide[eng_vm] = 1
    for e in range(N_ENVP):
        if ENVP_K[e] != K_CEIL_LIGHT:
            i = spawn_obj(ENVP_K[e], ENVP_X[e], ENVP_Y[e], ENVP_YAW[e])
            obj_z[i] = ENVP_Z[e]


# --- objects & decals (DESIGN.md section 5) ---------------------------------------------

def spawn_obj(kind, x, y, yaw):
    for i in range(len(obj_k)):
        if obj_k[i] == -1:
            obj_k[i] = kind
            obj_x[i] = x
            obj_y[i] = y
            obj_z[i] = 0
            obj_yaw[i] = yaw
            obj_c1[i] = 0
            obj_c2[i] = 1
            obj_c3[i] = 4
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


def decal_kind(color):
    """The decals.png texture closest to an 0xRRGGBB color (-1: none close, draw flat)."""
    cr = (color // 65536) % 256
    cg = (color // 256) % 256
    cb = color % 256
    best = -1
    bd = DEC_MATCH
    for k in range(N_DECALS):
        if DEC_HAS[k] == 1:
            d = (cr - DEC_AVG_R[k]) * (cr - DEC_AVG_R[k]) + (cg - DEC_AVG_G[k]) * (cg - DEC_AVG_G[k]) + \
                (cb - DEC_AVG_B[k]) * (cb - DEC_AVG_B[k])
            if d < bd:
                bd = d
                best = k
    return best


def add_decal(x, y, r, color, alpha):
    """Floor decal of radius r (m). Colors close to a decals.png texture (soda, blood,
    mud, oil, footprints) draw that texture; others draw a flat ellipse."""
    kind = decal_kind(color)
    for i in range(len(dec_x)):
        if dec_a[i] <= 0:
            dec_x[i] = x
            dec_y[i] = y
            dec_r[i] = r
            dec_rgb[i] = color
            dec_a[i] = alpha
            dec_k[i] = kind
            return i
    dec_x.append(x)
    dec_y.append(y)
    dec_r.append(r)
    dec_rgb.append(color)
    dec_a.append(alpha)
    dec_k.append(kind)
    return len(dec_x) - 1


def set_door(door_id, is_open):
    door_open[door_id] = is_open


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
    sp_x = PROJ * lat / (sp_d * FOV_PLANE) * FOV_PLANE
    sp_y = horizon + (z - cam_z) * PROJ / sp_d


def cell_blocked(cell):
    """1 if the cell can't be walked through (solid map cell or a closed door)."""
    if SOLID[cell] == 1:
        return 1
    d = DOOR_ID[cell]
    if d >= 0:
        if door_open[d] == 0:
            return 1
    return 0


def walkable_ex(x, y, radius, ignore):
    """walkable() that ignores object id `ignore` (an NPC testing its own position)."""
    for k in range(4):
        cx = x + (radius if k % 2 == 0 else -radius)
        cy = y + (radius if k < 2 else -radius)
        gx = math.floor(cx / CELL)
        gy = math.floor(cy / CELL)
        if gx < 0 or gy < 0 or gx >= MAP_W or gy >= MAP_H:
            return 0
        if cell_blocked(gy * MAP_W + gx) == 1:
            return 0
    for i in range(len(obj_k)):
        k = obj_k[i]
        if k >= 0 and i != ignore:
            r = MODEL_SOLID[k]
            if r > 0 and obj_hide[i] == 0:
                dx = obj_x[i] - x
                dy = obj_y[i] - y
                if dx * dx + dy * dy < (r + radius) * (r + radius):
                    return 0
    return 1


def walkable(x, y, radius):
    """1 if a circle of `radius` at (x, y) touches no solid cell, closed door or solid object."""
    return walkable_ex(x, y, radius, -1)


# --- the crosshair ray -----------------------------------------------------------------

def pick_center(reach):
    """Cast the screen-center ray: nearest object part within reach (pick_obj), else
    the map surface it hits (pick_cell, pick_x, pick_y, pick_dist)."""
    global pick_obj, pick_dist, pick_cell, pick_x, pick_y
    rdx = cosd(cam_yaw)
    rdy = sind(cam_yaw)
    slope = -horizon / PROJ         # height change per meter of depth along the center ray
    pick_obj = -1
    pick_cell = -1
    pick_dist = reach
    best = reach
    for i in range(len(obj_k)):
        k = obj_k[i]
        if k >= 0 and obj_hide[i] == 0:
            rx = obj_x[i] - cam_x
            ry = obj_y[i] - cam_y
            r = MODEL_RADIUS[k]
            if rx * rx + ry * ry < (best + r) * (best + r):
                hc = cosd(obj_yaw[i])
                hs = sind(obj_yaw[i])
                ox = -rx * hc - ry * hs
                oy = rx * hs - ry * hc
                dx = rdx * hc + rdy * hs
                dy = -rdx * hs + rdy * hc
                if abs(dx) < 0.00001:
                    dx = 0.00001
                if abs(dy) < 0.00001:
                    dy = 0.00001
                first = MODEL_FIRST[k]
                for b in range(first, first + MODEL_COUNT[k]):
                    pose = MP_POSE[b]
                    if pose == 0 or (pose == 1 and obj_pose[i] == 1) or (pose == 2 and obj_pose[i] != 1):
                        bx = MP_CX[b] + obj_anim[i] * MP_SWING[b]
                        t1 = (bx - MP_HL[b] - ox) / dx
                        t2 = (bx + MP_HL[b] - ox) / dx
                        if t1 > t2:
                            t1, t2 = t2, t1
                        t3 = (MP_CY[b] - MP_HW[b] - oy) / dy
                        t4 = (MP_CY[b] + MP_HW[b] - oy) / dy
                        if t3 > t4:
                            t3, t4 = t4, t3
                        tn = max(t1, t3, 0)
                        tf = min(t2, t4)
                        if tn < tf and tn < best:
                            za = cam_z + slope * tn - obj_z[i]
                            zb = cam_z + slope * tf - obj_z[i]
                            if max(za, zb) >= MP_Z0[b] and min(za, zb) <= MP_Z1[b]:
                                best = tn
                                pick_obj = i
    # map: walk the grid until the ray meets a floor, a face or a ceiling
    mx = math.floor(cam_x / CELL)
    my = math.floor(cam_y / CELL)
    if abs(rdx) < 0.00001:
        rdx = 0.00001
    if abs(rdy) < 0.00001:
        rdy = 0.00001
    ddx = abs(1 / rdx)
    ddy = abs(1 / rdy)
    gx = cam_x / CELL
    gy = cam_y / CELL
    if rdx < 0:
        stx = -1
        sdx = (gx - mx) * ddx
    else:
        stx = 1
        sdx = (mx + 1 - gx) * ddx
    if rdy < 0:
        sty = -1
        sdy = (gy - my) * ddy
    else:
        sty = 1
        sdy = (my + 1 - gy) * ddy
    cell = my * MAP_W + mx
    t0 = 0
    hit_t = -1
    for s in range(40):
        if sdx < sdy:
            t1 = sdx * CELL
        else:
            t1 = sdy * CELL
        # floor / ceiling inside the current cell between t0 and t1
        zf = LO[cell]
        if slope < 0:
            tf = (zf - cam_z) / slope
            if tf >= t0 and tf <= t1:
                hit_t = tf
                break
        elif slope > 0 and SKY[cell] == 0:
            tf = (HI[cell] - cam_z) / slope
            if tf >= t0 and tf <= t1:
                hit_t = tf
                break
        if t1 > reach:
            break
        if sdx < sdy:
            sdx += ddx
            mx += stx
        else:
            sdy += ddy
            my += sty
        if mx < 0 or my < 0 or mx >= MAP_W or my >= MAP_H:
            break
        cell = my * MAP_W + mx
        z = cam_z + slope * t1
        lo = LO[cell]
        d = DOOR_ID[cell]
        if d >= 0:
            if door_open[d] == 0:
                lo = HI[cell]
        if z < lo or z > HI[cell]:
            hit_t = t1
            break
        t0 = t1
    if hit_t >= 0 and hit_t <= reach and (pick_obj == -1 or hit_t < best):
        pick_obj = -1
        pick_dist = hit_t
        pick_x = cam_x + rdx * hit_t
        pick_y = cam_y + rdy * hit_t
        pick_cell = cell
    elif pick_obj >= 0:
        pick_dist = best
        pick_x = cam_x + rdx * best
        pick_y = cam_y + rdy * best
        pick_cell = math.floor(pick_y / CELL) * MAP_W + math.floor(pick_x / CELL)


# --- walls ---------------------------------------------------------------------------------

def tex_slice(sx, y0, y1, scale, base, u, tb):
    """Textured strip y0..y1 (screen) of a wall face; base = wall tile (art.py), the
    1 m height band picks the actual tile (TILE_BANDS); u = texel column; tb = L * N_TPAL.
    Run-length: one pen move per change of color; LOD steps texels when tiny."""
    tpx = scale / TEX
    lod = 1
    while tpx * lod < 1.6 and lod < 16:
        lod *= 2
    t = math.floor((cam_z + (y0 - horizon) / scale) * TEX / lod) * lod
    if t < 0:
        t = 0
    band = min(3, t // TEX)
    ofs = BANDS[base * 4 + band] * TEXELS + u
    nb = (band + 1) * TEX
    color = TEX_C[tb + TEXQ[ofs + (TEX - 1 - t % TEX) * TEX]]
    ya = y0
    y = horizon + ((t + lod) / TEX - cam_z) * scale
    step = tpx * lod
    while y < y1:
        t += lod
        if t >= nb and band < 3:
            band += 1
            nb += TEX
            ofs = BANDS[base * 4 + band] * TEXELS + u
        nxt = TEX_C[tb + TEXQ[ofs + (TEX - 1 - t % TEX) * TEX]]
        if nxt != color:
            stroke(sx, ya, y, color)
            ya = y
            color = nxt
        y += step
    stroke(sx, ya, y1, color)


def flash_level(sx2, ymid, dn):
    """Flashlight boost level 0..NF-1 for a surface at screen y ymid and depth dn."""
    ny = ymid / 240
    e = 1 - (sx2 + ny * ny) / FL_R2
    if e < 0.1:
        e = 0.1
    return math.floor(min(1, e * 1.8) * FL_DIST[min(79, math.floor(dn * 4))] * (NF - 1) + 0.5)


def cast_column(col):
    global eng_lb
    cam = (2 * col + 1) / eng_cols - 1
    rdx = dir_x + plane_x * cam
    rdy = dir_y + plane_y * cam
    if abs(rdx) < 0.00001:
        rdx = 0.00001
    if abs(rdy) < 0.00001:
        rdy = 0.00001
    ray_dx[col] = rdx
    ray_dy[col] = rdy
    sx = -240 + (col + 0.5) * eng_col_w
    fsx = fl_col[col]
    flash = flashlight_on
    lb = eng_lb
    tv = eng_tv
    gx = cam_x / CELL
    gy = cam_y / CELL
    mx = math.floor(gx)
    my = math.floor(gy)
    ddx = abs(1 / rdx)
    ddy = abs(1 / rdy)
    if rdx < 0:
        step_x = -1
        sdx = (gx - mx) * ddx
    else:
        step_x = 1
        sdx = (mx + 1 - gx) * ddx
    if rdy < 0:
        step_y = -1
        sdy = (gy - my) * ddy
    else:
        step_y = 1
        sdy = (my + 1 - gy) * ddy
    cell = my * MAP_W + mx
    cur_cell = cell
    cur_lo = LO[cell]
    cur_hi = HI[cell]
    cur_sky = SKY[cell]
    cur_t = TYPE[cell]
    cmx = mx
    cmy = my
    pdn = 0
    ybot = -180
    ytop = 180
    run_c = -1          # bottom run (floor side)
    run_y = -180
    top_c = -1          # top run (ceiling side)
    top_y = 180
    ob = col * MAX_OCC
    on = 0
    gl_y0 = 0
    gl_y1 = 0
    gl_c = 0
    gl_frame = 0
    gl_s = 1
    goff = 0
    gl_d[col] = FAR
    gd_t[col] = -1
    gf_lo[col] = 999
    gf_hi[col] = -999
    exited = 0
    for k in range(MAX_STEPS):
        if sdx < sdy:
            dn = sdx * CELL
            sdx += ddx
            mx += step_x
            xside = 1
        else:
            dn = sdy * CELL
            sdy += ddy
            my += step_y
            xside = 0
        if dn < NEAR:
            dn = NEAR
        scale = PROJ / dn
        # floor (top of the low part) of the cell we are leaving
        yf = horizon + (cur_lo - cam_z) * scale
        if yf > ybot:
            L = GLASSL[goff + LF[lb + cur_cell]]
            if flash == 1:
                L = BOOST[L * NF + flash_level(fsx, (yf + ybot) / 2, dn)]
            fb = L * N_FM
            if dn < SUB_D and cur_lo < 0.5:
                # near floor: the cell's four 0.3 m quadrants, split where the ray
                # crosses the cell's middle lines
                qb = cur_cell * 4
                xm = (cmx + 0.5) * CELL
                ym = (cmy + 0.5) * CELL
                q = (1 if cam_x + rdx * pdn > xm else 0) + (2 if cam_y + rdy * pdn > ym else 0)
                ea = dn
                fa = 0
                eb = dn
                fb2 = 0
                e = (xm - cam_x) / rdx
                if e > pdn and e < dn:
                    ea = e
                    fa = 1
                e = (ym - cam_y) / rdy
                if e > pdn and e < dn:
                    if e < ea:
                        eb = ea
                        fb2 = fa
                        ea = e
                        fa = 2
                    else:
                        eb = e
                        fb2 = 2
                ys = yf if fa == 0 else horizon + (cur_lo - cam_z) * PROJ / ea
                if ys > ybot:
                    c = FLOOR_C[fb + FQ[qb + q]]
                    if c != run_c:
                        if run_c != -1 and ybot > run_y:
                            stroke(sx, run_y, ybot, run_c)
                        run_c = c
                        run_y = ybot
                    ybot = min(ys, ytop)
                if fa > 0:
                    q = q - fa if (q // fa) % 2 == 1 else q + fa
                    ys = yf if fb2 == 0 else horizon + (cur_lo - cam_z) * PROJ / eb
                    if ys > ybot:
                        c = FLOOR_C[fb + FQ[qb + q]]
                        if c != run_c:
                            if run_c != -1 and ybot > run_y:
                                stroke(sx, run_y, ybot, run_c)
                            run_c = c
                            run_y = ybot
                        ybot = min(ys, ytop)
                    if fb2 > 0:
                        q = q - fb2 if (q // fb2) % 2 == 1 else q + fb2
                        if yf > ybot:
                            c = FLOOR_C[fb + FQ[qb + q]]
                            if c != run_c:
                                if run_c != -1 and ybot > run_y:
                                    stroke(sx, run_y, ybot, run_c)
                                run_c = c
                                run_y = ybot
                            ybot = min(yf, ytop)
            else:
                if dn < CHECK_D:
                    c = FLOOR_C[fb + FMC[cur_cell]]
                else:
                    c = FLOOR_C[fb + FMT[cur_t]]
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
                L = GLASSL[goff + LC[lb + cur_cell]]
                if flash == 1:
                    L = BOOST[L * NF + flash_level(fsx, (yc + ytop) / 2, dn)]
                if dn < CHECK_D:
                    c = CEIL_C[L * N_CM + CM[cur_cell]]
                else:
                    c = CEIL_C[L * N_CM + CMF[cur_cell]]
                if c != top_c:
                    if top_c != -1 and top_y > ytop:
                        stroke(sx, ytop, top_y, top_c)
                    top_c = c
                    top_y = ytop
                ytop = max(yc, ybot)
        if ybot >= ytop:
            break
        if mx < 0 or my < 0 or mx >= MAP_W or my >= MAP_H:
            exited = 1
            break
        cell = my * MAP_W + mx
        t = TYPE[cell]
        lo = LO[cell]
        hi = HI[cell]
        door = -1
        if t >= TY_DOOR_FRONT and t <= TY_DOOR_EXIT:
            dd = DOOR_ID[cell]
            if door_open[dd] == 0:
                door = DOOR_KIND[dd]
                if door > 0:
                    lo = hi
        # light of the faces we see: the cell in front of them (the one we leave)
        L = GLASSL[goff + LW[lb + cur_cell]]
        if xside == 1:
            along = cam_y + dn * rdy
            side = 0 if step_x < 0 else 1
        else:
            L = DIM[L]
            along = cam_x + dn * rdx
            side = 2 if step_y < 0 else 3
        # wall mapping of this face (world.py FACE_*): world-aligned 1 m tiles with a
        # per-meter variant, or stretched over a run (decor, doors), or the logo sequence
        fi = cell * 4 + side
        g = FACE_G[fi]
        tile = -1
        u = 0
        if g >= 0 and dn <= TEX_D:
            us = FACE_US[fi]
            if us == 0:
                tile = TV4[tv + g * 4 + (math.floor(along) * 7 + (mx if xside == 1 else my) * 13) % 4]
                u = math.floor((along - math.floor(along)) * TEX)
            elif us > 0:
                e = (along - FACE_U0[fi]) * us
                tile = TV4[tv + g * 4]
                u = math.floor((e - math.floor(e)) * TEX)
            else:
                e = (FACE_U0[fi] - along) * -us
                tile = TV4[tv + g * 4] + max(0, min(4, math.floor(e)))
                u = TEX - 1 - math.floor((e - math.floor(e)) * TEX)
            if side == 0 or side == 3:
                u = TEX - 1 - u
        # rising face: from our floor up to the next cell's low part
        if lo > cur_lo:
            yl = min(horizon + (lo - cam_z) * scale, ytop)
            if yl > ybot:
                if flash == 1:
                    L = BOOST[L * NF + flash_level(fsx, (yl + ybot) / 2, dn)]
                if tile >= 0:
                    if run_c != -1 and ybot > run_y:
                        stroke(sx, run_y, ybot, run_c)
                    run_c = -1
                    tex_slice(sx, ybot, yl, scale, tile, u, L * N_TPAL)
                    run_y = yl
                else:
                    c = WALL_C[L * N_WM + t]
                    if c != run_c:
                        if run_c != -1 and ybot > run_y:
                            stroke(sx, run_y, ybot, run_c)
                        run_c = c
                        run_y = ybot
                ybot = yl
                if on < MAX_OCC:
                    occ_d[ob + on] = dn
                    occ_b[ob + on] = ybot
                    occ_t[ob + on] = ytop
                    on += 1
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
                if tile >= 0:
                    tex_slice(sx, yh, ytop, scale, tile, u, L * N_TPAL)
                else:
                    stroke(sx, yh, ytop, WALL_C[L * N_WM + t])
                ytop = yh
                top_y = ytop
                if on < MAX_OCC:
                    occ_d[ob + on] = dn
                    occ_b[ob + on] = ybot
                    occ_t[ob + on] = ytop
                    on += 1
        if ybot >= ytop:
            break
        # glass: windows, and the front doors when closed
        if gl_c == 0:
            if t == TY_WINDOW or door == 0:
                gl_y0 = ybot
                gl_y1 = ytop
                gl_s = scale
                gl_c = GLASS_TINT if door == -1 else GLASS_DOOR_TINT
                goff = NLP
                gl_d[col] = dn
                gl_frame = 0
                fr = along / (CELL * 2) - math.floor(along / (CELL * 2))
                if door == 0:
                    fr = (along / CELL - DOOR_U0[cell]) / 2
                    fr = fr - math.floor(fr)
                if fr < 0.035 or fr > 0.965:
                    gl_frame = 1
                elif dn < GL_TEX_D:
                    # signs / handprints on the glass: drawn after the objects (glass_pass)
                    gt = GLASS_FT[fi]
                    if gt >= 0:
                        if tv > 0:
                            gt = GL_A3[gt]
                        if gt > 0:
                            gd_t[col] = gt
                            gu = math.floor(fr * TEX)
                            if side == 0 or side == 3:
                                gu = TEX - 1 - gu
                            gd_u[col] = gu
                            gd_l[col] = L * N_TPAL
                            gd_s[col] = scale
                            gd_y0[col] = ybot
                            gd_y1[col] = ytop
        pdn = dn
        cmx = mx
        cmy = my
        cur_cell = cell
        cur_lo = lo
        cur_hi = hi
        cur_sky = nsky
        cur_t = t
    if exited == 1 and ytop > ybot:
        # beyond the lot: the pine treeline against the night sky
        a = math.floor(atan2d(rdy, rdx) * 2 + 720) % 720
        yt = min(ytop, horizon + (TREELINE[a] - cam_z) * PROJ / TREE_DIST)
        if yt > ybot:
            if run_c != -1 and ybot > run_y:
                stroke(sx, run_y, ybot, run_c)
            run_c = -1
            stroke(sx, max(ybot, horizon - 2), yt, TREE_C)
    if run_c != -1 and ybot > run_y:
        stroke(sx, run_y, ybot, run_c)
    if top_c != -1 and top_y > ytop:
        stroke(sx, ytop, top_y, top_c)
    occ_n[col] = on
    if gl_c != 0:
        fc = WALL_C[LW[lb + cur_cell] * N_WM + WM_FRAME]
        if gl_frame == 1:
            stroke(sx, gl_y0, gl_y1, fc)
        else:
            if gl_c == GLASS_DOOR_TINT:
                # door rails: kick rail and push bar
                ya = max(gl_y0, horizon - cam_z * gl_s)
                yb = min(gl_y1, horizon + (0.24 - cam_z) * gl_s)
                if yb > ya:
                    stroke(sx, ya, yb, fc)
                ya = max(gl_y0, horizon + (0.98 - cam_z) * gl_s)
                yb = min(gl_y1, horizon + (1.04 - cam_z) * gl_s)
                if yb > ya:
                    stroke(sx, ya, yb, fc)
            # rain running down the glass
            h = (col * 37 + (col * col) % 23) % 11
            if h < 3:
                ry = gl_y1 - ((eng_frames * (5 + h) + col * 53) % 160)
                if ry > gl_y0 and ry - 14 < gl_y1:
                    stroke(sx, max(gl_y0, ry - 14), min(gl_y1, ry), RAIN_STREAK)


# --- decals and objects ----------------------------------------------------------------

def occ_clip(col, d):
    """Sets eng_cb / eng_ct: the open window of column `col` at depth d."""
    global eng_cb, eng_ct
    eng_cb = -180
    eng_ct = 180
    ob = col * MAX_OCC
    for j in range(occ_n[col]):
        if occ_d[ob + j] > d:
            return
        eng_cb = occ_b[ob + j]
        eng_ct = occ_t[ob + j]


def draw_decals():
    for i in range(len(dec_x)):
        if dec_a[i] > 0:
            screen_point(dec_x[i], dec_y[i], 0)
            if sp_d > 0.3 and sp_d < 18:
                a = dec_r[i] * PROJ / sp_d
                b = dec_r[i] * PROJ * cam_z / (sp_d * sp_d)
                if sp_x + a > -240 and sp_x - a < 240 and sp_y < 180 and sp_y + b > -180:
                    col = math.floor((sp_x + 240) / eng_col_w)
                    if col >= 0 and col < eng_cols:
                        occ_clip(col, sp_d)
                        if eng_cb < sp_y + b * 0.3 and eng_ct > sp_y:
                            # trim the ends where something stands in front
                            xa = sp_x - a
                            c = col - 1
                            while c >= 0 and -240 + (c + 1) * eng_col_w > xa:
                                occ_clip(c, sp_d)
                                if eng_cb >= sp_y + b * 0.3:
                                    xa = -240 + (c + 1) * eng_col_w
                                    c = -1
                                c -= 1
                            xb = sp_x + a
                            c = col + 1
                            while c < eng_cols and -240 + c * eng_col_w < xb:
                                occ_clip(c, sp_d)
                                if eng_cb >= sp_y + b * 0.3:
                                    xb = -240 + c * eng_col_w
                                    c = eng_cols
                                c += 1
                            cell = math.floor(dec_y[i] / CELL) * MAP_W + math.floor(dec_x[i] / CELL)
                            L = LF[eng_lb + cell]
                            if flashlight_on == 1:
                                L = BOOST[L * NF + flash_level((sp_x / 240) * (sp_x / 240), sp_y, sp_d)]
                            if dec_k[i] >= 0 and dec_r[i] >= DEC_TEX_R:
                                draw_decal_tex(i, xa, xb, L, cell)
                                continue
                            rgbv = dec_rgb[i]
                            r = min(255, math.floor((rgbv // 65536) % 256 * LUM_R[L]))
                            g = min(255, math.floor((rgbv // 256) % 256 * LUM_G[L]))
                            bb = min(255, math.floor(rgbv % 256 * LUM_B[L]))
                            al = math.floor(min(100, dec_a[i]) * 2.3)
                            pen_set_color(al * 16777216 + r * 65536 + g * 256 + bb)
                            hb = max(1, b)
                            pen_set_size(hb * 2)
                            x0 = max(-240, xa + hb)
                            x1 = min(240, xb - hb)
                            if x1 < x0:
                                x0 = (x0 + x1) / 2
                                x1 = x0
                            go_to_xy(x0, sp_y)
                            pen_down()
                            go_to_xy(x1, sp_y)
                            pen_up()


def draw_decal_tex(i, xa, xb, L, cell):
    """Textured decal (DEC_TEX, 8x8): rows by depth, runs of equal texels as horizontal
    strokes clipped to xa..xb, alpha-blended by hand over the floor color (opaque pen)."""
    r = dec_r[i]
    lat = sp_x * sp_d / PROJ
    fc = FLOOR_C[L * N_FM + FMC[cell]]
    fr = (fc // 65536) % 256
    fg = (fc // 256) % 256
    fb = fc % 256
    a = min(100, dec_a[i]) / 100
    lr = LUM_R[L] * a
    lg = LUM_G[L] * a
    lbb = LUM_B[L] * a
    kb = dec_k[i] * DEC_N * DEC_N
    rs = 2 * r / DEC_N
    for j in range(DEC_N):
        d0 = sp_d + r - j * rs
        d1 = d0 - rs
        if d1 > 0.3:
            y0 = horizon - cam_z * PROJ / d0
            y1 = horizon - cam_z * PROJ / d1
            h = y0 - y1
            if h < 0.6:
                h = 0.6
            ym = (y0 + y1) / 2
            if ym > -181 and ym < 181:
                dm = d1 + rs * 0.5
                hw = r * PROJ / dm
                x = PROJ * lat / dm - hw
                tw = 2 * hw / DEC_N
                pen_set_size(h)
                run = -1
                xs = x
                for k in range(DEC_N + 1):
                    c = -1
                    if k < DEC_N:
                        p = DEC_TEX[kb + j * DEC_N + k]
                        if p >= 0:
                            c = rgb_int(fr + (min(255, (p // 65536) % 256 * lr) - fr * a),
                                        fg + (min(255, (p // 256) % 256 * lg) - fg * a),
                                        fb + (min(255, p % 256 * lbb) - fb * a))
                    if c != run:
                        if run != -1:
                            x0 = max(xs, xa)
                            x1 = min(x, xb)
                            if x1 > x0:
                                pen_set_color(run)
                                if x1 - x0 > h:
                                    go_to_xy(x0 + h / 2, ym)
                                    pen_down()
                                    go_to_xy(x1 - h / 2, ym)
                                else:
                                    go_to_xy((x0 + x1) / 2, ym)
                                    pen_down()
                                pen_up()
                        run = c
                        xs = x
                    x += tw


def rgb_int(r, g, b):
    return math.floor(r) * 65536 + math.floor(g) * 256 + math.floor(b)


def glass_strip(sx, slot, u, tb, s, cb, ct):
    """Opaque texels (GTQ) of a glass tile's 1-2 m band in one column, clipped to cb..ct."""
    lod = 1
    while s / TEX * lod < 1.6 and lod < 8:
        lod *= 2
    step = s / TEX * lod
    base = slot * TEXELS + u
    y = horizon + (2 - cam_z) * s
    ys = y
    run = -1
    row = 0
    while row < TEX and y > cb:
        q = GTQ[base + row * TEX]
        c = -1
        if q >= 0:
            c = TEX_C[tb + q]
        if c != run:
            if run != -1:
                cstroke(sx, y, ys, run, cb, ct)
            run = c
            ys = y
        y -= step
        row += lod
    if run != -1:
        cstroke(sx, y, ys, run, cb, ct)


def glass_pass():
    """Signs and (act 3) handprints on windows / glass doors, over whatever is seen through
    the glass; objects standing in front of the glass (gf_lo..gf_hi) stay on top."""
    pen_set_size(eng_pen)
    for col in range(eng_cols):
        if gd_t[col] > 0:
            sx = -240 + (col + 0.5) * eng_col_w
            if gf_lo[col] < gf_hi[col]:
                glass_strip(sx, gd_t[col], gd_u[col], gd_l[col], gd_s[col], gd_y0[col], min(gd_y1[col], gf_lo[col]))
                glass_strip(sx, gd_t[col], gd_u[col], gd_l[col], gd_s[col], max(gd_y0[col], gf_hi[col]), gd_y1[col])
            else:
                glass_strip(sx, gd_t[col], gd_u[col], gd_l[col], gd_s[col], gd_y0[col], gd_y1[col])


def sort_objects():
    """Visible objects, farthest first (painter's order between objects)."""
    order.clear()
    depth.clear()
    for i in range(len(obj_k)):
        k = obj_k[i]
        if k >= 0 and obj_hide[i] == 0:
            rx = obj_x[i] - cam_x
            ry = obj_y[i] - cam_y
            dd = rx * dir_x + ry * dir_y
            r = MODEL_RADIUS[k]
            if dd > -r and dd < MODEL_DRAW_DIST[k] and abs(rx * plane_x + ry * plane_y) / FOV_PLANE < (dd + r) * FOV_PLANE + r:
                j = len(order)
                while j > 0 and depth[j - 1] < dd:
                    j -= 1
                order.insert(j, i)
                depth.insert(j, dd)


def part_color(i, p):
    if p >= 0:
        return p
    if p == -1:
        return obj_c1[i]
    if p == -2:
        return obj_c2[i]
    if p == -3:
        return obj_c3[i]
    return obj_c3[i] + VARIANT_SKIN


def cstroke(sx, y0, y1, color, cb, ct):
    """stroke() clipped to the open window cb..ct of the column."""
    if y0 < cb:
        y0 = cb
    if y1 > ct:
        y1 = ct
    if y1 > y0:
        stroke(sx, y0, y1, color)


def draw_object(i, dd, hz, clip):
    """Box/prism model of object i (MODELS.md), per screen column. dd = depth of its
    origin; hz = horizon screen y; clip = 1 to depth-test against the walls."""
    kind = obj_k[i]
    rx = obj_x[i] - cam_x
    ry = obj_y[i] - cam_y
    lat = (rx * plane_x + ry * plane_y) / FOV_PLANE
    r = MODEL_RADIUS[kind]
    if dd + r < NEAR:
        return
    near_d = max(NEAR, dd - r)
    xa = min(PROJ * (lat - r) / near_d, PROJ * (lat - r) / (dd + r))
    xb = max(PROJ * (lat + r) / near_d, PROJ * (lat + r) / (dd + r))
    c0 = max(0, math.floor((xa + 240) / eng_col_w))
    c1 = min(eng_cols - 1, math.floor((xb + 240) / eng_col_w))
    if c0 > c1:
        return
    hc = cosd(obj_yaw[i])
    hs = sind(obj_yaw[i])
    # camera origin in the object's local frame (x forward, y right)
    ox = -rx * hc - ry * hs
    oy = rx * hs - ry * hc
    base_z = obj_z[i] - cam_z
    swing = obj_anim[i]
    pose1 = 1 if obj_pose[i] == 1 else 2
    first = MODEL_FIRST[kind]
    count = MODEL_COUNT[kind] if dd < LOD_DIST else MODEL_COUNT_FAR[kind]
    textured = 1 if dd < TEX_DIST * 2.5 else 0
    eye = -base_z
    cell = math.floor(obj_y[i] / CELL) * MAP_W + math.floor(obj_x[i] / CELL)
    if cell < 0 or cell >= NC:
        cell = 0
    L = LW[eng_lb + cell]
    if flashlight_on == 1:
        sxc = PROJ * lat / max(0.3, dd) / 240
        L = BOOST[L * NF + flash_level(sxc * sxc, hz + (base_z + MODEL_TOP[kind] * 0.5) * PROJ / max(0.3, dd), dd)]
    ld = DIM[L]
    lbot = DIM[ld]
    cb = -180
    ct = 180
    big = 1 if (r > 1.2 and clip == 1) else 0
    pen_set_size(eng_pen)
    for col in range(c0, c1 + 1):
        dx0 = ray_dx[col] * hc + ray_dy[col] * hs
        dy0 = -ray_dx[col] * hs + ray_dy[col] * hc
        if clip == 1:
            occ_clip(col, near_d if big == 1 else dd)
            cb = eng_cb
            ct = eng_ct
        if ct > cb:
            sx = -240 + (col + 0.5) * eng_col_w
            hits.clear()
            hit_b.clear()
            hit_f.clear()
            hit_l.clear()
            hit_u.clear()
            for b in range(first, first + count):
                if MP_POSE[b] == 0 or MP_POSE[b] == pose1:
                    qx = ox - (MP_CX[b] + swing * MP_SWING[b])
                    qy = oy - MP_CY[b]
                    dx = dx0
                    dy = dy0
                    if MP_ROT[b] == 1:
                        cr = MP_COS[b]
                        sr = MP_SIN[b]
                        tt = qx * cr + qy * sr
                        qy = -qx * sr + qy * cr
                        qx = tt
                        tt = dx * cr + dy * sr
                        dy = -dx * sr + dy * cr
                        dx = tt
                    if abs(dx) < 0.00001:
                        dx = 0.00001
                    if abs(dy) < 0.00001:
                        dy = 0.00001
                    hl = MP_HL[b]
                    hw = MP_HW[b]
                    t1 = (-hl - qx) / dx
                    t2 = (hl - qx) / dx
                    fx = 1
                    if t1 > t2:
                        t1, t2 = t2, t1
                        fx = 0
                    t3 = (-hw - qy) / dy
                    t4 = (hw - qy) / dy
                    fy = 3
                    if t3 > t4:
                        t3, t4 = t4, t3
                        fy = 2
                    if t1 > t3:
                        tn = t1
                        face = fx
                    else:
                        tn = t3
                        face = fy
                    tf = min(t2, t4)
                    if MP_SHAPE[b] == 1 and tn < tf:
                        dg = MP_DIAG[b]
                        du = (dx + dy) * R2
                        pu = (qx + qy) * R2
                        if abs(du) < 0.00001:
                            du = 0.00001
                        t5 = (-dg - pu) / du
                        t6 = (dg - pu) / du
                        if t5 > t6:
                            t5, t6 = t6, t5
                        dv = (dx - dy) * R2
                        pv = (qx - qy) * R2
                        if abs(dv) < 0.00001:
                            dv = 0.00001
                        t7 = (-dg - pv) / dv
                        t8 = (dg - pv) / dv
                        if t7 > t8:
                            t7, t8 = t8, t7
                        tn = max(tn, t5, t7)
                        tf = min(tf, t6, t8)
                        hx = qx + dx * tn
                        hy = qy + dy * tn
                        if abs(hx) * hw >= abs(hy) * hl:
                            face = 0 if hx > 0 else 1
                        else:
                            face = 2 if hy > 0 else 3
                    if tn < tf and tn > NEAR:
                        u = -1
                        if MP_TEX[b] >= 0 and textured == 1:
                            if face == 0 or MP_TEXALL[b] == 1:
                                hx = qx + dx * tn
                                hy = qy + dy * tn
                                if face == 0:
                                    u = (hw - hy) / (2 * hw)
                                elif face == 1:
                                    u = (hy + hw) / (2 * hw)
                                elif face == 2:
                                    u = (hx + hl) / (2 * hl)
                                else:
                                    u = (hl - hx) / (2 * hl)
                                u = min(15, max(0, math.floor(u * 16)))
                        # far first, except a part standing on another (seen from
                        # above) is drawn after it: car cabin on the body, lids, screens
                        j = len(hits)
                        z1b = MP_Z1[b]
                        while j > 0:
                            e = hit_b[j - 1]
                            if MP_Z0[e] >= z1b - 0.002 and eye > z1b:
                                j -= 1
                            elif MP_Z0[b] >= MP_Z1[e] - 0.002 and eye > MP_Z1[e]:
                                break
                            elif hits[j - 1] < tn:
                                j -= 1
                            else:
                                break
                        hits.insert(j, tn)
                        hit_b.insert(j, b)
                        hit_f.insert(j, tf)
                        fa = math.floor(((obj_yaw[i] + FACE_ANG[face] + MP_YAW[b] + 45) % 360) / 90)
                        hit_l.insert(j, GLASSL[(NLP if tn > gl_d[col] else 0) + (L if fa % 2 == 0 else ld)])
                        hit_u.insert(j, u)
            gfd = gl_d[col] if (clip == 1 and gd_t[col] > 0) else 0
            for j in range(len(hits)):
                b = hit_b[j]
                tn = hits[j]
                scale = PROJ / tn
                if big == 1:
                    occ_clip(col, tn)
                    cb = eng_cb
                    ct = eng_ct
                z0 = base_z + MP_Z0[b]
                z1 = base_z + MP_Z1[b]
                y0 = hz + z0 * scale
                y1 = hz + z1 * scale
                lj = hit_l[j]
                if MP_GLOW[b] == 1:
                    lj = E_GLOW
                lb = lj * N_MPAL
                sc = part_color(i, MP_SIDE[b])
                u = hit_u[j]
                if tn < gfd:
                    if y0 < gf_lo[col]:
                        gf_lo[col] = max(cb, y0 - 2)
                    if y1 > gf_hi[col]:
                        gf_hi[col] = min(ct, y1 + 2)
                if y1 > cb and y0 < ct:
                    if u >= 0 and y1 - y0 > 12:
                        tb = MP_TEX[b] * 256 + u
                        dz = (y1 - y0) / 16
                        st = 1 if y1 - y0 > 28 else 2
                        run_c = -1
                        run_top = y1
                        v = 0
                        while v < 16:
                            ti = MTEX[tb + v * 16]
                            c = MPAL_C[lb + (sc if ti < 0 else ti)]
                            if c != run_c:
                                if run_c != -1:
                                    cstroke(sx, y1 - v * dz, run_top, run_c, cb, ct)
                                run_c = c
                                run_top = y1 - v * dz
                            v += st
                        cstroke(sx, y0, run_top, run_c, cb, ct)
                    else:
                        cstroke(sx, y0, y1, MPAL_C[lb + sc], cb, ct)
                if z1 < 0:
                    ytp = hz + z1 * PROJ / hit_f[j]
                    if ytp > y1 + 0.5:
                        cstroke(sx, y1, ytp, MPAL_C[(E_GLOW if MP_GLOW[b] == 1 else L) * N_MPAL + part_color(i, MP_TOP[b])], cb, ct)
                elif z0 > 0:
                    ybt = hz + z0 * PROJ / hit_f[j]
                    if ybt < y0 - 0.5:
                        cstroke(sx, ybt, y0, MPAL_C[(E_GLOW if MP_GLOW[b] == 1 else lbot) * N_MPAL + part_color(i, MP_TOP[b])], cb, ct)


def draw_viewmodel():
    """First-person hands/held item: VM kind vm_kind drawn at the camera with the
    camera-space offset (vm_fwd, vm_left, vm_up), no depth test, last."""
    if vm_kind < 0:
        return
    i = eng_vm
    obj_k[i] = vm_kind
    obj_x[i] = cam_x + vm_fwd * dir_x + vm_left * dir_y
    obj_y[i] = cam_y + vm_fwd * dir_y - vm_left * dir_x
    obj_z[i] = cam_z + vm_up
    obj_yaw[i] = cam_yaw + vm_yaw
    obj_pose[i] = 0
    obj_anim[i] = 0
    draw_object(i, vm_fwd, tand(vm_pitch) * PROJ, 0)
    obj_k[i] = -1


def draw_objects():
    sort_objects()
    for k in range(len(order)):
        draw_object(order[k], depth[k], horizon, 1)


# --- frame -----------------------------------------------------------------------------

def draw_rain():
    """Screen-space rain when the camera is outdoors (light under the canopy)."""
    cell = math.floor(cam_y / CELL) * MAP_W + math.floor(cam_x / CELL)
    if cell < 0 or cell >= NC:
        return
    nr = 0
    if SKY[cell] == 1:
        nr = 60
    elif TYPE[cell] == TY_CANOPY or TYPE[cell] == 4:
        nr = 22
    if nr == 0:
        return
    pen_set_size(1.2)
    pen_set_color(RAIN_C)
    f = eng_frames
    for k in range(nr):
        x = (k * 97 + (k * k) % 61 + f * 7) % 500 - 250
        y = 190 - (k * 53 + f * (19 + k % 7)) % 380
        go_to_xy(x, y)
        pen_down()
        go_to_xy(x - 3, y - 16 - k % 9)
        pen_up()


def update_light_state():
    global eng_state, eng_flick_t, eng_lb
    if light_level == 1:
        eng_flick_t -= dt
        if eng_flick_t <= 0:
            if eng_state == 0 and random.random() < 0.55:
                eng_state = 1
                eng_flick_t = random.uniform(0.04, 0.22)
            else:
                eng_state = 0
                eng_flick_t = random.uniform(0.05, 0.9)
    elif light_level == 2:
        eng_state = 2
    elif light_level == 3:
        eng_state = 3
    else:
        eng_state = 0
    eng_lb = eng_state * NC


def render_world():
    global eng_frames, dir_x, dir_y, plane_x, plane_y, eng_cols, eng_col_w, eng_pen, eng_cap, eng_cap2, eng_tv
    q = max(0, min(2, set_quality))
    eng_cols = QUALITY_COLS[q]
    eng_col_w = 480 / eng_cols
    eng_pen = eng_col_w * 1.42
    eng_cap = eng_col_w * 0.5
    eng_cap2 = eng_cap * 2
    update_light_state()
    eng_tv = N_TV * 4 if act >= 3 else 0
    dir_x = cosd(cam_yaw)
    dir_y = sind(cam_yaw)
    plane_x = -dir_y * FOV_PLANE
    plane_y = dir_x * FOV_PLANE
    pen_clear()
    hz = max(-180, min(180, horizon))
    if hz < 180:
        fill_band(hz, 180, SKY_TOP)
        fill_band(hz, min(180, hz + 40), SKY_LOW)
    if hz > -180:
        fill_band(-180, hz, GROUND_FAR)
    if flashlight_on == 1:
        for col in range(eng_cols):
            v = ((col + 0.5) * eng_col_w - 240) / 240
            fl_col[col] = v * v
    pen_set_size(eng_pen)
    for col in range(eng_cols):
        cast_column(col)
    draw_decals()
    draw_objects()
    glass_pass()
    draw_rain()
    draw_viewmodel()
    eng_frames += 1
