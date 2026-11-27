"""Pen-based raycasting renderer for the city.

* multi-height textured buildings, see taller towers over short ones
* 4 sun-lit wall directions x 8 fog levels, all precomputed
* run-length texture strips: one pen stroke per run of equal texels
* texture LOD so distant walls cost a few strokes, not 32
* road markings and curbs projected from 3D ground lines
* billboard sprites with a per-column depth buffer and ground shadows

Plain Python functions; each becomes a custom block that runs without screen
refresh, so a whole frame is drawn at once. Degree trig (sind/cosd) maps 1:1
onto Scratch's sin/cos blocks.
"""

from world import *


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
    """Solid rectangle from 4px strips (round caps only round the corners slightly)."""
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


def draw_sky_and_ground():
    band = 180 / SKY_BANDS
    for i in range(SKY_BANDS):
        top = 180 - i * band
        fill_band(top - band - 1, top + 1, SKY[i])
    # sun + glow, fixed in world direction
    rel = (SUN_AZIMUTH - angle + 540) % 360 - 180
    if abs(rel) < 45:
        sx = PROJ * tand(rel)
        go_to_xy(sx, 118)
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
    band = 180 / GROUND_BANDS
    for i in range(GROUND_BANDS):
        top = HORIZON - i * band
        fill_band(top - band - 1, top + 1, GROUND[i])


def update_camera():
    global dir_x, dir_y, plane_x, plane_y
    dir_x = cosd(angle)
    dir_y = sind(angle)
    plane_x = -dir_y * FOV_PLANE
    plane_y = dir_x * FOV_PLANE


def ground_line(x0, y0, x1, y1, width):
    """Draw a line lying on the ground, in world units, with near-plane clipping."""
    rx0 = x0 - px
    ry0 = y0 - py
    rx1 = x1 - px
    ry1 = y1 - py
    d0 = rx0 * dir_x + ry0 * dir_y
    d1 = rx1 * dir_x + ry1 * dir_y
    if d0 < NEAR and d1 < NEAR:
        return
    l0 = (rx0 * plane_x + ry0 * plane_y) / FOV_PLANE
    l1 = (rx1 * plane_x + ry1 * plane_y) / FOV_PLANE
    if d0 < NEAR:
        t = (NEAR - d0) / (d1 - d0)
        l0 = l0 + (l1 - l0) * t
        d0 = NEAR
    elif d1 < NEAR:
        t = (NEAR - d1) / (d0 - d1)
        l1 = l1 + (l0 - l1) * t
        d1 = NEAR
    pen_set_size(max(1, width * PROJ * 2 / (d0 + d1)))
    go_to_xy(PROJ * l0 / d0, HORIZON - CAM_Z * PROJ / d0)
    pen_down()
    go_to_xy(PROJ * l1 / d1, HORIZON - CAM_Z * PROJ / d1)
    pen_up()


def draw_road_markings():
    """Dashed center lines and curbs for streets near the camera."""
    lo_x = math.floor((px - MARK_RANGE) / BLOCK)
    hi_x = math.floor((px + MARK_RANGE) / BLOCK)
    lo_y = math.floor((py - MARK_RANGE) / BLOCK)
    hi_y = math.floor((py + MARK_RANGE) / BLOCK)
    y_from = max(0, py - MARK_RANGE)
    y_to = min(MAP_W, py + MARK_RANGE)
    x_from = max(0, px - MARK_RANGE)
    x_to = min(MAP_W, px + MARK_RANGE)
    for k in range(max(0, lo_x), hi_x + 1):
        sx = k * BLOCK
        # curbs: one segment per block, broken at cross streets
        pen_set_color(CURB)
        for j in range(max(0, lo_y), hi_y + 1):
            ga = j * BLOCK + 2
            gb = j * BLOCK + BLOCK
            if gb > y_from and ga < y_to:
                ground_line(sx, ga, sx, gb, 0.05)
                ground_line(sx + 2, ga, sx + 2, gb, 0.05)
        pen_set_color(LANE)
        d = math.floor(y_from) + 0.25
        while d < y_to:
            if d % BLOCK > 2:
                ground_line(sx + 1, d, sx + 1, d + 0.5, 0.06)
            d += 1
    for k in range(max(0, lo_y), hi_y + 1):
        sy = k * BLOCK
        pen_set_color(CURB)
        for j in range(max(0, lo_x), hi_x + 1):
            ga = j * BLOCK + 2
            gb = j * BLOCK + BLOCK
            if gb > x_from and ga < x_to:
                ground_line(ga, sy, gb, sy, 0.05)
                ground_line(ga, sy + 2, gb, sy + 2, 0.05)
        pen_set_color(LANE)
        d = math.floor(x_from) + 0.25
        while d < x_to:
            if d % BLOCK > 2:
                ground_line(d, sy + 1, d + 0.5, sy + 1, 0.06)
            d += 1


def draw_wall_slice(sx, y0, y1, ybase, scale, base, upper):
    """Textured strip between screen y0..y1. ybase = screen y of the ground.
    `base` points at texel (row 0, this column) of the lit/fogged ground-floor
    style, `upper` at the style used for the stories above it."""
    texel = scale / TEX
    lod = 1
    while texel * lod < 1.5 and lod < TEX:
        lod *= 2
    step = texel * lod
    t = math.floor((y0 - ybase) / step) * lod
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
            # run-length: only stroke when the color changes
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
    sx = -240 + col * COL_W + COL_W / 2
    mx = math.floor(px)
    my = math.floor(py)
    ddx = abs(1 / rdx)
    ddy = abs(1 / rdy)
    if rdx < 0:
        step_x = -1
        sdx = (px - mx) * ddx
        face_x = 0          # we see east faces
    else:
        step_x = 1
        sdx = (mx + 1 - px) * ddx
        face_x = 1
    if rdy < 0:
        step_y = -1
        sdy = (py - my) * ddy
        face_y = 2
    else:
        step_y = 1
        sdy = (my + 1 - py) * ddy
        face_y = 3
    occl = -180
    zbuf[col] = FAR
    first = 1
    for step in range(MAX_STEPS):
        if sdx < sdy:
            sdx += ddx
            mx += step_x
            side = 0
        else:
            sdy += ddy
            my += step_y
            side = 1
        if mx < 0 or my < 0 or mx >= MAP_W or my >= MAP_W:
            break
        cell = my * MAP_W + mx
        h = HEIGHT[cell]
        if h > 0:
            if side == 0:
                perp = sdx - ddx
                hit = py + perp * rdy
                face = face_x
            else:
                perp = sdy - ddy
                hit = px + perp * rdx
                face = face_y
            if first == 1:
                zbuf[col] = perp
                first = 0
            scale = PROJ / perp
            top = HORIZON + (h - CAM_Z) * scale
            if top > occl:
                bottom = HORIZON - CAM_Z * scale
                u = math.floor((hit - math.floor(hit)) * TEX)
                if face == 1 or face == 2:
                    u = TEX - 1 - u
                fog = min(SHADES - 1, math.floor(perp / FOG_DIST))
                light = (face * SHADES + fog) * N_WALLS
                style = STYLE[cell]
                base = (light + style) * TEXELS + u
                upper = (light + UPPER_STYLE[style]) * TEXELS + u
                draw_wall_slice(sx, max(bottom, occl), min(top, 180), bottom, scale, base, upper)
                occl = top
                if occl >= 180:
                    break


def draw_sprite_column(sx, y0, row_h, tex_base, u):
    """One column of a billboard: run-length strokes, transparent texels skipped."""
    lod = 1
    while row_h * lod < 1.5 and lod < TEX:
        lod *= 2
    down = 0
    color = -2
    y = y0
    r = 0
    while r < TEX:
        c = SPRITE_SHADED[tex_base + (TEX - 1 - r) * TEX + u]
        if c != color:
            if down == 1:
                set_y(y)
            if c == -1:
                pen_up()
                down = 0
            else:
                pen_set_color(c)
                if down == 0:
                    go_to_xy(sx, y)
                    pen_down()
                    down = 1
            color = c
        y += row_h * lod
        r += lod
    if down == 1:
        set_y(y)
    pen_up()


def sort_objects_by_depth():
    """Insertion sort of object indices, farthest first (painter's order)."""
    order.clear()
    depth.clear()
    for i in range(len(obj_x)):
        d = (obj_x[i] - px) * (obj_x[i] - px) + (obj_y[i] - py) * (obj_y[i] - py)
        if d < 400:
            j = len(order)
            while j > 0 and depth[j - 1] < d:
                j -= 1
            order.insert(j, i)
            depth.insert(j, d)


def draw_billboards():
    sort_objects_by_depth()
    inv_det = 1 / (plane_x * dir_y - dir_x * plane_y)
    for k in range(len(order)):
        i = order[k]
        rx = obj_x[i] - px
        ry = obj_y[i] - py
        tx = inv_det * (dir_y * rx - dir_x * ry)
        ty = inv_det * (-plane_y * rx + plane_x * ry)
        if ty > 0.3:
            scale = PROJ / ty
            kind = obj_t[i]
            hpx = SPRITE_HEIGHT[kind] * scale
            center_col = COLS / 2 * (1 + tx / ty)
            width_cols = hpx / COL_W
            start = math.floor(center_col - width_cols / 2)
            end = math.floor(center_col + width_cols / 2)
            if end >= 0 and start < COLS and ty < zbuf[max(0, min(COLS - 1, math.floor(center_col)))] + 1:
                fog = min(SHADES - 1, math.floor(ty / FOG_DIST))
                tex_base = (fog * N_SPRITES + kind) * TEXELS
                ground = HORIZON - CAM_Z * scale
                # soft ground shadow
                pen_set_color(SHADOW)
                pen_set_size(max(2, scale * 0.08))
                go_to_xy(-240 + start * COL_W + COL_W * 2, ground)
                pen_down()
                go_to_xy(-240 + end * COL_W - COL_W, ground)
                pen_up()
                pen_set_size(COL_W + 1)
                for c in range(max(0, start), min(COLS, end + 1)):
                    if ty < zbuf[c]:
                        u = math.floor((c - start) / (end - start + 1) * TEX)
                        draw_sprite_column(-240 + c * COL_W + COL_W / 2, ground, hpx / TEX, tex_base, u)


def draw_minimap(target_x, target_y):
    cell = 4
    span = 13
    ox = 240 - 6 - span * cell
    oy = 180 - 6 - span * cell
    fill_rect(ox - 3, oy - 3, ox + span * cell + 3, oy + span * cell + 3, 0x1A1D24)
    pen_set_size(cell)
    pen_set_color(0x8D99AE)
    cx = math.floor(px)
    cy = math.floor(py)
    half = span // 2
    for gy in range(span):
        my = cy - half + gy
        if my >= 0 and my < MAP_W:
            for gx in range(span):
                mx = cx - half + gx
                if mx >= 0 and mx < MAP_W:
                    if HEIGHT[my * MAP_W + mx] > 0:
                        go_to_xy(ox + gx * cell + cell / 2, oy + (span - 1 - gy) * cell + cell / 2)
                        pen_down()
                        pen_up()
    mid_x = ox + half * cell + cell / 2 + (px - cx - 0.5) * cell
    mid_y = oy + half * cell + cell / 2 - (py - cy - 0.5) * cell
    # target marker, clamped to the minimap edge
    tdx = max(-half, min(half, target_x - px))
    tdy = max(-half, min(half, target_y - py))
    pen_set_color(0x2ED573)
    pen_set_size(6)
    go_to_xy(mid_x + tdx * cell, mid_y - tdy * cell)
    pen_down()
    pen_up()
    pen_set_color(0xFF4757)
    pen_set_size(4)
    go_to_xy(mid_x, mid_y)
    pen_down()
    go_to_xy(mid_x + dir_x * 8, mid_y - dir_y * 8)
    pen_up()


def render_frame(target_x, target_y):
    pen_clear()
    update_camera()
    draw_sky_and_ground()
    draw_road_markings()
    pen_set_size(COL_W + 1)
    for col in range(COLS):
        cast_column(col)
    draw_billboards()
    draw_minimap(target_x, target_y)
