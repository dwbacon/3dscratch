"""Reference object renderer for the MODELS.md format (3D models agent).

Self-contained (only models.py constants; the MV_* camera/light constants mirror
world.py) so the renderer agent can
copy it into engine.py. Per screen column ray/part intersection with:
boxes + octagonal prisms, per-part yaw, walk swing, pose visibility, LOD
(parts sorted, MODEL_COUNT_FAR), textured side faces (MTEX), glow, top and
bottom faces, painter's order per column, depth test against mv_zbuf.

Expects the object lists obj_k/x/y/z/yaw/c1/c2/c3/anim/pose/hide (DESIGN §5)
and the camera globals cam_x, cam_y, cam_z, cam_yaw, horizon.
"""

from ..models import *

MV_COLS = 120
MV_COL_W = 480 / MV_COLS
MV_FOV = 0.77
MV_PROJ = 240 / MV_FOV
MV_NEAR = 0.05
MV_CAP = (MV_COL_W + 1) / 2
MV_FOG_LEVELS = 12
MV_FOG_STEP = 1.6
MV_NIGHT = [10, 12, 18]
MV_FACE_LIGHT = [100, 72, 88, 80]
# shading rows: 0..3 = faces +x, -x, +y, -y (world FACE_LIGHT), 4 = top, 5 = glow
MV_ROWS = 6
_MV_LIGHT = [MV_FACE_LIGHT[0], MV_FACE_LIGHT[1], MV_FACE_LIGHT[2], MV_FACE_LIGHT[3], 96, 100]
MV_PAL_C = [rgb(round(min(255, MPAL_R[p] * _MV_LIGHT[s] / 100) + (MV_NIGHT[0] - min(255, MPAL_R[p] * _MV_LIGHT[s] / 100)) * f * (0.5 if s == 5 else 1) / MV_FOG_LEVELS),
              round(min(255, MPAL_G[p] * _MV_LIGHT[s] / 100) + (MV_NIGHT[1] - min(255, MPAL_G[p] * _MV_LIGHT[s] / 100)) * f * (0.5 if s == 5 else 1) / MV_FOG_LEVELS),
              round(min(255, MPAL_B[p] * _MV_LIGHT[s] / 100) + (MV_NIGHT[2] - min(255, MPAL_B[p] * _MV_LIGHT[s] / 100)) * f * (0.5 if s == 5 else 1) / MV_FOG_LEVELS))
          for s in range(MV_ROWS) for f in range(MV_FOG_LEVELS) for p in range(N_MPAL)]
# world-normal angle (deg, quantized to 90) -> light row: 0 = +x, 90 = +y, 180 = -x, 270 = -y
MV_ANG_ROW = [0, 2, 1, 3]
MV_R2 = 0.70710678
MV_FACE_ANG = [0, 180, 90, 270]


def mv_stroke(sx, y0, y1, color):
    """Vertical span [y0, y1] drawn exactly: the round pen cap (radius MV_CAP) is
    kept inside the span, so thin texel rows and stacked parts don't bleed."""
    if y1 > 180:
        y1 = 180
    if y0 < -180:
        y0 = -180
    if y1 > y0:
        pen_set_color(color)
        if y1 - y0 > MV_CAP * 2:
            go_to_xy(sx, y0 + MV_CAP)
            pen_down()
            set_y(y1 - MV_CAP)
        else:
            go_to_xy(sx, (y0 + y1) / 2)
            pen_down()
        pen_up()


def mv_color(i, c):
    if c >= 0:
        return c
    if c == -1:
        return obj_c1[i]
    if c == -2:
        return obj_c2[i]
    if c == -3:
        return obj_c3[i]
    return obj_c3[i] + VARIANT_SKIN


def mv_draw_object(i, hz, use_zbuf):
    """Draw object i; hz = horizon screen y (viewmodels pass 0)."""
    kind = obj_k[i]
    rx = obj_x[i] - cam_x
    ry = obj_y[i] - cam_y
    cyaw = cosd(cam_yaw)
    syaw = sind(cam_yaw)
    dd = rx * cyaw + ry * syaw
    lat = -rx * syaw + ry * cyaw
    r = MODEL_RADIUS[kind]
    if dd + r < MV_NEAR:
        return
    near_d = max(MV_NEAR, dd - r)
    xa = min(MV_PROJ * (lat - r) / near_d, MV_PROJ * (lat - r) / (dd + r))
    xb = max(MV_PROJ * (lat + r) / near_d, MV_PROJ * (lat + r) / (dd + r))
    c0 = max(0, math.floor((xa + 240) / MV_COL_W))
    c1 = min(MV_COLS - 1, math.floor((xb + 240) / MV_COL_W))
    if c0 > c1:
        return
    hc = cosd(obj_yaw[i])
    hs = sind(obj_yaw[i])
    ox = -rx * hc - ry * hs
    oy = rx * hs - ry * hc
    base_z = obj_z[i] - cam_z
    eye = -base_z
    swing = obj_anim[i]
    pose1 = 1 if obj_pose[i] == 1 else 2
    pose2 = obj_pose[i] + 10
    face_tx = FACE_TEX[min(obj_pose[i], 7)]
    first = MODEL_FIRST[kind]
    count = MODEL_COUNT[kind] if dd < LOD_DIST else MODEL_COUNT_FAR[kind]
    fog = min(MV_FOG_LEVELS - 1, math.floor(max(0, dd) / MV_FOG_STEP))
    textured = 1 if dd < TEX_DIST * 2.5 else 0
    for col in range(c0, c1 + 1):
        cam = (2 * col + 1) / MV_COLS - 1
        rdx = cyaw - syaw * MV_FOV * cam
        rdy = syaw + cyaw * MV_FOV * cam
        dx0 = rdx * hc + rdy * hs
        dy0 = -rdx * hs + rdy * hc
        zb = 1000
        if use_zbuf == 1:
            zb = mv_zbuf[col]
        sx = -240 + (col + 0.5) * MV_COL_W
        mv_hits.clear()
        mv_hb.clear()
        mv_hf.clear()
        mv_ha.clear()
        mv_hu.clear()
        for b in range(first, first + count):
            if MP_POSE[b] != 0 and MP_POSE[b] != pose1 and MP_POSE[b] != pose2:
                continue
            px = ox - (MP_CX[b] + swing * MP_SWING[b])
            py = oy - MP_CY[b]
            dx = dx0
            dy = dy0
            if MP_ROT[b] == 1:
                cr = MP_COS[b]
                sr = MP_SIN[b]
                t = px * cr + py * sr
                py = -px * sr + py * cr
                px = t
                t = dx * cr + dy * sr
                dy = -dx * sr + dy * cr
                dx = t
            if abs(dx) < 0.00001:
                dx = 0.00001
            if abs(dy) < 0.00001:
                dy = 0.00001
            hl = MP_HL[b]
            hw = MP_HW[b]
            t1 = (-hl - px) / dx
            t2 = (hl - px) / dx
            fx = 1              # entering through -x
            if t1 > t2:
                t1, t2 = t2, t1
                fx = 0          # ray going -x: entering through the +x (front) face
            t3 = (-hw - py) / dy
            t4 = (hw - py) / dy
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
            if MP_SHAPE[b] == 1:
                dg = MP_DIAG[b]
                du = (dx + dy) * MV_R2
                pu = (px + py) * MV_R2
                if abs(du) < 0.00001:
                    du = 0.00001
                t5 = (-dg - pu) / du
                t6 = (dg - pu) / du
                if t5 > t6:
                    t5, t6 = t6, t5
                dv = (dx - dy) * MV_R2
                pv = (px - py) * MV_R2
                if abs(dv) < 0.00001:
                    dv = 0.00001
                t7 = (-dg - pv) / dv
                t8 = (dg - pv) / dv
                if t7 > t8:
                    t7, t8 = t8, t7
                tn = max(tn, max(t5, t7))
                tf = min(tf, min(t6, t8))
                # classify the face by where the hit lands (prism: nearest box side)
                hx = px + dx * tn
                hy = py + dy * tn
                if abs(hx) * hw >= abs(hy) * hl:
                    face = 0 if hx > 0 else 1
                else:
                    face = 2 if hy > 0 else 3
            if tn < tf and tn > MV_NEAR and tn < zb:
                # u along the face (0 = viewer's left)
                u = 0
                if MP_TEX[b] >= 0:
                    hx = px + dx * tn
                    hy = py + dy * tn
                    if face == 0:
                        u = (hw - hy) / (2 * hw)
                    elif face == 1:
                        u = (hy + hw) / (2 * hw)
                    elif face == 2:
                        u = (hx + hl) / (2 * hl)
                    else:
                        u = (hl - hx) / (2 * hl)
                    u = min(15, max(0, math.floor(u * 16)))
                    if face != 0 and MP_TEXALL[b] == 0:
                        u = -1
                else:
                    u = -1
                # draw order (far first), except a part standing on top of another
                # (seen from above) is drawn after it: the lower part's top face
                # must not paint over it (car cabin on the body, lids, screens)
                j = len(mv_hits)
                z0b = MP_Z0[b]
                z1b = MP_Z1[b]
                while j > 0:
                    e = mv_hb[j - 1]
                    if MP_Z0[e] >= z1b - 0.002 and eye > z1b:
                        j -= 1              # e sits on b: draw e later
                    elif z0b >= MP_Z1[e] - 0.002 and eye > MP_Z1[e]:
                        break               # b sits on e: b later
                    elif mv_hits[j - 1] < tn:
                        j -= 1
                    else:
                        break
                mv_hits.insert(j, tn)
                mv_hb.insert(j, b)
                mv_hf.insert(j, tf)
                mv_ha.insert(j, face)
                mv_hu.insert(j, u)
        for j in range(len(mv_hits)):
            b = mv_hb[j]
            tn = mv_hits[j]
            scale = MV_PROJ / tn
            z0 = base_z + MP_Z0[b]
            z1 = base_z + MP_Z1[b]
            y0 = hz + z0 * scale
            y1 = hz + z1 * scale
            # world light row from the face normal angle
            face = mv_ha[j]
            fa = obj_yaw[i] + MV_FACE_ANG[face] + MP_YAW[b]
            row = MV_ANG_ROW[math.floor(((fa + 45) % 360) / 90)]
            if MP_GLOW[b] == 1:
                row = 5
            base = (row * MV_FOG_LEVELS + fog) * N_MPAL
            sc = mv_color(i, MP_SIDE[b])
            u = mv_hu[j]
            if u >= 0 and textured == 1 and y1 - y0 > 12:
                tb = (face_tx if (MP_FACE[b] == 1 and face_tx >= 0) else MP_TEX[b]) * 256 + u
                dz = (y1 - y0) / 16
                step = 1 if y1 - y0 > 24 else 2
                run_c = -1
                run_top = y1
                v = 0
                while v < 16:
                    ti = MTEX[tb + v * 16]
                    c = MV_PAL_C[base + (sc if ti < 0 else ti)]
                    if c != run_c:
                        if run_c != -1:
                            mv_stroke(sx, y1 - v * dz, run_top, run_c)
                        run_c = c
                        run_top = y1 - v * dz
                    v += step
                mv_stroke(sx, y0, run_top, run_c)
            else:
                mv_stroke(sx, y0, y1, MV_PAL_C[base + sc])
            if z1 < 0:
                yt = hz + z1 * MV_PROJ / mv_hf[j]
                if yt > y1 + 0.5:
                    trow = 5 if MP_GLOW[b] == 1 else 4
                    mv_stroke(sx, y1, yt, MV_PAL_C[(trow * MV_FOG_LEVELS + fog) * N_MPAL + mv_color(i, MP_TOP[b])])
            if z0 > 0:
                yb = hz + z0 * MV_PROJ / mv_hf[j]
                if yb < y0 - 0.5:
                    brow = 5 if MP_GLOW[b] == 1 else 1
                    mv_stroke(sx, yb, y0, MV_PAL_C[(brow * MV_FOG_LEVELS + fog) * N_MPAL + mv_color(i, MP_TOP[b])])
