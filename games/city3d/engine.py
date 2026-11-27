"""OPEN CITY renderer: a pen-drawn heightfield raycaster with 3D box models.

Per screen column, one ray walks the map front to back:
  * near field: fine grid (1 cell), textured building walls, lit terrain
  * far field:  coarse grid (4x4 cells, max-pooled), flat-shaded, out to the
    mountains ~110 units away
Every cell contributes its top surface (road, sidewalk, grass, rock, snow,
roof) and, where the height rises, a face. A per-column "y buffer" keeps only
what is visible, and runs of equal color are merged into one stroke.

Cars, people, trees and lamps are made of oriented boxes, drawn per column too
(ray/box intersection), so they are depth-tested against the buildings, lit by
the sun and look correct from every angle.

Strokes are clamped to the stage, so Scratch's sprite fencing never bends a
line (the drawing sprite also wears a huge transparent costume).
"""

from world import *


def stroke(sx, y0, y1, color):
    pen_set_color(color)
    go_to_xy(sx, y0)
    pen_down()
    set_y(y1)
    pen_up()


def fill_band(y0, y1, color):
    """Full-width band: one thick stroke whose round caps fall off-screen."""
    h = y1 - y0
    pen_set_color(color)
    pen_set_size(h)
    go_to_xy(-240 - h / 2, (y0 + y1) / 2)
    pen_down()
    go_to_xy(240 + h / 2, (y0 + y1) / 2)
    pen_up()


def fill_rect(x0, y0, x1, y1, color):
    """Solid rectangle from 4px strips."""
    pen_set_color(color)
    strips = math.ceil((y1 - y0) / 4)
    s = (y1 - y0) / strips
    pen_set_size(s + 0.5)
    y = y0 + s / 2
    for i in range(strips):
        go_to_xy(x0 + s / 2, y)
        pen_down()
        go_to_xy(x1 - s / 2, y)
        pen_up()
        y += s


def update_camera():
    global dir_x, dir_y, plane_x, plane_y
    dir_x = cosd(cam_angle)
    dir_y = sind(cam_angle)
    plane_x = -dir_y * FOV_PLANE
    plane_y = dir_x * FOV_PLANE


def draw_sky():
    band = (180 - horizon) / SKY_BANDS
    for i in range(SKY_BANDS):
        top = 180 - i * band
        fill_band(top - band - 1, top + 1, SKY[i])
    rel = (SUN_AZIMUTH - cam_angle + 540) % 360 - 180
    if abs(rel) < 50:
        go_to_xy(PROJ * tand(rel), horizon + 110)
        pen_set_color(0x30FFF2C0)
        pen_set_size(90)
        pen_down()
        pen_up()
        pen_set_color(0x60FFF6D8)
        pen_set_size(46)
        pen_down()
        pen_up()
        pen_set_color(0xFFFCE8)
        pen_set_size(24)
        pen_down()
        pen_up()
    # haze just below the horizon, behind the farthest terrain
    fill_band(horizon - 30, horizon + 1, SURFACE[(FOG_LEVELS - 1) * N_KINDS + GRASS])


def draw_wall_slice(sx, y0, y1, ybase, scale, base, upper):
    """Textured building strip from y0 to y1 (screen). ybase = screen y of the
    building's ground. Run-length: one stroke per run of equal texels."""
    texel = scale / TEX
    lod = 1
    while texel * lod < 1.5 and lod < TEX:
        lod *= 2
    step = texel * lod
    t = math.floor((y0 - ybase) / step) * lod
    if t < 0:
        t = 0
    if t >= TEX:
        base = upper
    color = WALL_SHADED[base + (TEX - 1 - t % TEX) * TEX]
    go_to_xy(sx, y0)
    pen_set_color(color)
    pen_down()
    y = ybase + (t + lod) * texel
    while y < y1:
        t += lod
        if t == TEX:
            base = upper
        nxt = WALL_SHADED[base + (TEX - 1 - t % TEX) * TEX]
        if nxt != color:
            set_y(y)
            color = nxt
            pen_set_color(color)
        y += step
    set_y(y1)
    pen_up()


def cast_column(col):
    cam = (2 * col + 1) / COLS - 1
    rdx = dir_x + plane_x * cam
    rdy = dir_y + plane_y * cam
    if abs(rdx) < 0.00001:
        rdx = 0.00001
    if abs(rdy) < 0.00001:
        rdy = 0.00001
    ray_dx[col] = rdx
    ray_dy[col] = rdy
    sx = -240 + (col + 0.5) * COL_W
    mx = math.floor(cam_x)
    my = math.floor(cam_y)
    ddx = abs(1 / rdx)
    ddy = abs(1 / rdy)
    # light row of the faces this ray can hit: 0 +x, 1 -x, 2 +y, 3 -y facing
    if rdx < 0:
        step_x = -1
        sdx = (cam_x - mx) * ddx
        light_x = 0
    else:
        step_x = 1
        sdx = (mx + 1 - cam_x) * ddx
        light_x = 1
    if rdy < 0:
        step_y = -1
        sdy = (cam_y - my) * ddy
        light_y = 2
    else:
        step_y = 1
        sdy = (my + 1 - cam_y) * ddy
        light_y = 3
    cell = my * W + mx
    cur_h = TOP[cell]
    cur_kind = KIND[cell]
    ybuf = -180
    zbuf[col] = FAR
    run_color = -1
    run_y = -180
    d = NEAR
    inside = 1
    for k in range(NEAR_STEPS):
        if sdx < sdy:
            dn = sdx
            sdx += ddx
            mx += step_x
            light = light_x
        else:
            dn = sdy
            sdy += ddy
            my += step_y
            light = light_y
        fog = min(FOG_LEVELS - 1, math.floor(dn / FOG_STEP))
        if dn > NEAR:
            # top surface of the cell we are leaving
            yf = horizon + (cur_h - cam_z) * PROJ / dn
            if yf > ybuf:
                c = SURFACE[fog * N_KINDS + cur_kind]
                if c != run_color:
                    if run_color != -1 and ybuf > run_y:
                        stroke(sx, run_y, ybuf, run_color)
                    run_color = c
                    run_y = ybuf
                ybuf = min(yf, 180)
        if mx < 0 or my < 0 or mx >= W or my >= W:
            inside = 0
            break
        cell = my * W + mx
        h = TOP[cell]
        if h > cur_h and dn > NEAR:
            scale = PROJ / dn
            yt = horizon + (h - cam_z) * scale
            if yt > ybuf:
                if BUILD[cell] > 0:
                    if run_color != -1 and ybuf > run_y:
                        stroke(sx, run_y, ybuf, run_color)
                    run_color = -1
                    hit = cam_y + dn * rdy if light == light_x else cam_x + dn * rdx
                    u = math.floor((hit - math.floor(hit)) * TEX)
                    if light == 1 or light == 2:
                        u = TEX - 1 - u
                    shade = min(SHADES - 1, math.floor(dn / FOG_DIST))
                    row = (light * SHADES + shade) * N_WALLS
                    style = STYLE[cell]
                    draw_wall_slice(sx, ybuf, min(yt, 180), horizon + (ELEV[cell] - cam_z) * scale, scale,
                                    (row + style) * TEXELS + u, (row + UPPER_STYLE[style]) * TEXELS + u)
                    run_y = min(yt, 180)
                    if zbuf[col] == FAR:
                        zbuf[col] = dn
                else:
                    c = FACE[(light * FOG_LEVELS + fog) * N_CLASSES + 6 + KIND[cell]]
                    if c != run_color and yt - ybuf > MIN_FACE:
                        if run_color != -1 and ybuf > run_y:
                            stroke(sx, run_y, ybuf, run_color)
                        run_color = c
                        run_y = ybuf
                    if h - cur_h > OCCLUDER and zbuf[col] == FAR:
                        zbuf[col] = dn
                ybuf = min(yt, 180)
        cur_h = h
        cur_kind = KIND[cell]
        d = dn
        if ybuf >= 180:
            break

    if inside == 1 and ybuf < 180:
        # far field: the same walk on the coarse 4x4 grid, flat shaded
        qx = cam_x / C
        qy = cam_y / C
        mx = math.floor(qx)
        my = math.floor(qy)
        if rdx < 0:
            sdx = (qx - mx) * ddx
        else:
            sdx = (mx + 1 - qx) * ddx
        if rdy < 0:
            sdy = (qy - my) * ddy
        else:
            sdy = (my + 1 - qy) * ddy
        cls = 6 + cur_kind
        for k in range(FAR_STEPS):
            if sdx < sdy:
                dn = sdx * C
                sdx += ddx
                mx += step_x
                light = light_x
            else:
                dn = sdy * C
                sdy += ddy
                my += step_y
                light = light_y
            if mx < 0 or my < 0 or mx >= CW or my >= CW:
                break
            if dn > d:
                fog = min(FOG_LEVELS - 1, math.floor(dn / FOG_STEP))
                yf = horizon + (cur_h - cam_z) * PROJ / dn
                if yf > ybuf:
                    c = FAR_TOP[fog * N_CLASSES + cls]
                    if c != run_color:
                        if run_color != -1 and ybuf > run_y:
                            stroke(sx, run_y, ybuf, run_color)
                        run_color = c
                        run_y = ybuf
                    ybuf = min(yf, 180)
                q = my * CW + mx
                h = COARSE_TOP[q]
                if h > cur_h:
                    yt = horizon + (h - cam_z) * PROJ / dn
                    if yt > ybuf:
                        c = FACE[(light * FOG_LEVELS + fog) * N_CLASSES + COARSE_CLASS[q]]
                        if c != run_color:
                            if run_color != -1 and ybuf > run_y:
                                stroke(sx, run_y, ybuf, run_color)
                            run_color = c
                            run_y = ybuf
                        ybuf = min(yt, 180)
                cur_h = h
                cls = COARSE_CLASS[q]
                if ybuf >= 180:
                    break
    if run_color != -1 and ybuf > run_y:
        stroke(sx, run_y, ybuf, run_color)


def ground_point(wx, wy):
    """Project a world point lying on the ground. Sets gp_x, gp_y, gp_d."""
    global gp_x, gp_y, gp_d
    rx = wx - cam_x
    ry = wy - cam_y
    gp_d = rx * dir_x + ry * dir_y
    if gp_d < NEAR:
        return
    lat = (rx * plane_x + ry * plane_y) / FOV_PLANE
    z = ELEV[max(0, min(W - 1, math.floor(wy))) * W + max(0, min(W - 1, math.floor(wx)))]
    gp_x = PROJ * lat / gp_d
    gp_y = horizon + (z - cam_z) * PROJ / gp_d


def dash(x0, y0, x1, y1):
    """A lane dash on the ground, drawn only where no wall is in front of it."""
    ground_point(x0, y0)
    if gp_d < NEAR or gp_d > 26:
        return
    ax = gp_x
    ay = gp_y
    ad = gp_d
    ground_point(x1, y1)
    if gp_d < NEAR:
        return
    if max(ax, gp_x) < -240 or min(ax, gp_x) > 240 or max(ay, gp_y) < -180 or min(ay, gp_y) > 180:
        return
    col = math.floor(((ax + gp_x) / 2 + 240) / COL_W)
    if col < 0 or col >= COLS or (ad + gp_d) / 2 > zbuf[col]:
        return
    pen_set_size(max(1, 0.07 * PROJ * 2 / (ad + gp_d)))
    go_to_xy(max(-240, min(240, ax)), max(-180, min(180, ay)))
    pen_down()
    go_to_xy(max(-240, min(240, gp_x)), max(-180, min(180, gp_y)))
    pen_up()


def draw_lane_dashes():
    pen_set_color(LANE)
    reach = 22
    k0 = max(0, math.floor((cam_x - reach - CITY0) / BLOCK))
    k1 = min((CITY1 - CITY0) // BLOCK - 1, math.floor((cam_x + reach - CITY0) / BLOCK))
    for k in range(k0, k1 + 1):
        lx = CITY0 + k * BLOCK + 1
        if abs(lx - cam_x) < reach:
            v = max(CITY0, math.floor(cam_y - reach)) + 0.25
            while v < min(CITY1, cam_y + reach):
                if (v - CITY0) % BLOCK > 2:
                    dash(lx, v, lx, v + 0.5)
                v += 1
    k0 = max(0, math.floor((cam_y - reach - CITY0) / BLOCK))
    k1 = min((CITY1 - CITY0) // BLOCK - 1, math.floor((cam_y + reach - CITY0) / BLOCK))
    for k in range(k0, k1 + 1):
        ly = CITY0 + k * BLOCK + 1
        if abs(ly - cam_y) < reach:
            v = max(CITY0, math.floor(cam_x - reach)) + 0.25
            while v < min(CITY1, cam_x + reach):
                if (v - CITY0) % BLOCK > 2:
                    dash(v, ly, v + 0.5, ly)
                v += 1


def sort_objects():
    """Visible objects, farthest first (painter's order between objects)."""
    order.clear()
    depth.clear()
    for i in range(len(obj_x)):
        if obj_k[i] >= 0:
            rx = obj_x[i] - cam_x
            ry = obj_y[i] - cam_y
            dd = rx * dir_x + ry * dir_y
            if dd > -1.5 and dd < 30 and abs(rx * plane_x + ry * plane_y) < (dd + 2) * FOV_PLANE * FOV_PLANE + 2:
                j = len(order)
                while j > 0 and depth[j - 1] < dd:
                    j -= 1
                order.insert(j, i)
                depth.insert(j, dd)


def part_color(i, p):
    if p == -1:
        return obj_c1[i]
    if p == -2:
        return obj_c2[i]
    if p == -3:
        return obj_c3[i]
    return p


def draw_object(i):
    kind = obj_k[i]
    rx = obj_x[i] - cam_x
    ry = obj_y[i] - cam_y
    dd = rx * dir_x + ry * dir_y
    lat = (rx * plane_x + ry * plane_y) / FOV_PLANE
    r = MODEL_RADIUS[kind]
    near_d = max(NEAR, dd - r)
    xa = min(PROJ * (lat - r) / near_d, PROJ * (lat - r) / (dd + r))
    xb = max(PROJ * (lat + r) / near_d, PROJ * (lat + r) / (dd + r))
    c0 = max(0, math.floor((xa + 240) / COL_W))
    c1 = min(COLS - 1, math.floor((xb + 240) / COL_W))
    if c0 > c1:
        return
    hc = cosd(obj_h[i])
    hs = sind(obj_h[i])
    # camera origin in the object's local frame (x forward, y left)
    ox = -rx * hc - ry * hs
    oy = rx * hs - ry * hc
    base_z = obj_z[i] - cam_z
    swing = obj_anim[i]
    first = MODEL_FIRST[kind]
    count = MODEL_COUNT[kind]
    fog = min(FOG_LEVELS - 1, math.floor(max(0, dd) / FOG_STEP))
    pen_set_size(COL_W + 1)
    for col in range(c0, c1 + 1):
        rdx = ray_dx[col]
        rdy = ray_dy[col]
        dx = rdx * hc + rdy * hs
        dy = -rdx * hs + rdy * hc
        if abs(dx) < 0.00001:
            dx = 0.00001
        if abs(dy) < 0.00001:
            dy = 0.00001
        zb = zbuf[col]
        sx = -240 + (col + 0.5) * COL_W
        hits.clear()
        hit_b.clear()
        hit_f.clear()
        hit_l.clear()
        for b in range(first, first + count):
            bx = BOX_CX[b] + swing * BOX_ANIM[b] * 0.09
            t1 = (bx - BOX_HL[b] - ox) / dx
            t2 = (bx + BOX_HL[b] - ox) / dx
            nx = -1
            if t1 > t2:
                t1, t2 = t2, t1
                nx = 1
            t3 = (BOX_CY[b] - BOX_HW[b] - oy) / dy
            t4 = (BOX_CY[b] + BOX_HW[b] - oy) / dy
            ny = -1
            if t3 > t4:
                t3, t4 = t4, t3
                ny = 1
            if t1 > t3:
                tn = t1
                wx = nx * hc            # local normal (nx, 0) in world space
                wy = nx * hs
            else:
                tn = t3
                wx = -ny * hs           # local normal (0, ny) in world space
                wy = ny * hc
            tf = min(t2, t4)
            if tn < tf and tn > NEAR and tn < zb:
                if abs(wx) > abs(wy):
                    light = 0 if wx > 0 else 1
                else:
                    light = 2 if wy > 0 else 3
                j = len(hits)
                while j > 0 and hits[j - 1] < tn:
                    j -= 1
                hits.insert(j, tn)
                hit_b.insert(j, b)
                hit_f.insert(j, tf)
                hit_l.insert(j, light)
        for j in range(len(hits)):
            b = hit_b[j]
            tn = hits[j]
            scale = PROJ / tn
            z1 = base_z + BOX_Z1[b]
            y0 = max(-180, horizon + (base_z + BOX_Z0[b]) * scale)
            y1 = min(180, horizon + z1 * scale)
            if y1 > y0:
                stroke(sx, y0, y1, PART[(hit_l[j] * FOG_LEVELS + fog) * N_PAL + part_color(i, BOX_SIDE[b])])
            if z1 < 0:
                ytop = min(180, horizon + z1 * PROJ / hit_f[j])
                if ytop > y1 + 0.5:
                    stroke(sx, max(-180, y1), ytop,
                           PART[(TOP_LIGHT * FOG_LEVELS + fog) * N_PAL + part_color(i, BOX_TOP[b])])


def draw_shadow(i):
    r = MODEL_RADIUS[obj_k[i]] * 0.8
    ground_point(obj_x[i] - plane_y * r, obj_y[i] + plane_x * r)
    if gp_d < NEAR:
        return
    ax = gp_x
    ay = gp_y
    ground_point(obj_x[i] + plane_y * r, obj_y[i] - plane_x * r)
    if gp_d < NEAR or abs(ax) > 300 or abs(gp_x) > 300 or ay < -180 or ay > 180:
        return
    col = math.floor((ax + gp_x) / 2 / COL_W + COLS / 2)
    if col < 0 or col >= COLS or gp_d > zbuf[col]:
        return
    pen_set_color(SHADOW)
    pen_set_size(max(2, 0.25 * PROJ / gp_d))
    go_to_xy(max(-240, min(240, ax)), ay)
    pen_down()
    go_to_xy(max(-240, min(240, gp_x)), gp_y)
    pen_up()


def draw_objects():
    sort_objects()
    for k in range(len(order)):
        i = order[k]
        if obj_k[i] >= K_HERO:
            draw_shadow(i)
        draw_object(i)


def draw_minimap(target_x, target_y):
    cell = 4
    span = 15
    half = span // 2
    ox = 240 - 6 - span * cell
    oy = 180 - 6 - span * cell
    fill_rect(ox - 3, oy - 3, ox + span * cell + 3, oy + span * cell + 3, 0x1A1D24)
    pen_set_size(cell)
    cx = math.floor(hero_x)
    cy = math.floor(hero_y)
    for gy in range(span):
        my = cy - half + gy
        if my >= 0 and my < W:
            for gx in range(span):
                mx = cx - half + gx
                if mx >= 0 and mx < W:
                    kind = KIND[my * W + mx]
                    if kind != GRASS:
                        pen_set_color(SURFACE[kind] if kind != ROOF else 0x8D99AE)
                        go_to_xy(ox + gx * cell + cell / 2, oy + (span - 1 - gy) * cell + cell / 2)
                        pen_down()
                        pen_up()
    mid_x = ox + half * cell + cell / 2 + (hero_x - cx - 0.5) * cell
    mid_y = oy + half * cell + cell / 2 - (hero_y - cy - 0.5) * cell
    pen_set_color(0x2ED573)
    pen_set_size(6)
    go_to_xy(mid_x + max(-half, min(half, target_x - hero_x)) * cell,
             mid_y - max(-half, min(half, target_y - hero_y)) * cell)
    pen_down()
    pen_up()
    pen_set_color(0xFF4757)
    pen_set_size(4)
    go_to_xy(mid_x, mid_y)
    pen_down()
    go_to_xy(mid_x + cosd(hero_angle) * 8, mid_y - sind(hero_angle) * 8)
    pen_up()


def render_frame(target_x, target_y):
    pen_clear()
    update_camera()
    draw_sky()
    pen_set_size(COL_W + 1)
    for col in range(COLS):
        cast_column(col)
    draw_lane_dashes()
    draw_objects()
    draw_minimap(target_x, target_y)
