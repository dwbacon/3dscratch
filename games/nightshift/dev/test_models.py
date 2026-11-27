"""Model showroom (3D models agent): one page of models per frame.

    bin/scratchpy run games/nightshift/dev/test_models.py --frames 24 --png /tmp/models.png --png-every 1

Uses the reference renderer dev/model_view.py (until engine.py draws objects).
Page list: SHOW_* below (camera at the origin looking +x unless the page says otherwise).
"""

from ..models import *
from .model_view import *

# pages: (cam_x, cam_y, cam_z, cam_yaw, horizon)
_SR_CAMS = [
    (0, 0, 1.62, 0, 0),         # 0 people, front
    (0, 0, 1.62, 0, 0),         # 1 people, 3/4 and walking
    (0, 0, 1.62, 0, -10),       # 2 Ray / cop / body close
    (0, 0, 1.30, 0, 25),        # 3 small props A (looking down)
    (0, 0, 1.30, 0, 25),        # 4 small props B
    (0, 0, 1.40, 0, 40),        # 5 pose variants
    (0, 0, 1.62, 0, 0),         # 6 pump, dumpster, car
    (0, 0, 1.62, 0, 0),         # 7 car 3/4 + pump side
    (0, 0, 1.62, 0, 0),         # 8 env A
    (0, 0, 1.40, 0, 30),        # 9 env B
    (0, 0, 1.62, 0, 10),        # 10 env C
    (0, 0, 1.62, 0, 0),         # 11 people, back view
    (0, 0, 1.45, 0, 70),        # 12 counter story props (floor-anchored, on a 1 m counter)
    (0, 0, 1.40, 0, 60),        # 13 small floor items (pill bottle, soda cup, torn bags, bins)
    (0, 0, 1.62, 0, 0),         # 14 wall items (camera, emergency light, clipping, schedule, frames)
    (0, 0, 1.55, 0, 55),        # 15 office desk (quit note + drawer, clutter, lamp)
    (0, 0, 1.62, 0, 15),        # 16 room fill (pallet, hand truck, boxes, squeegee, news box, shed)
    (0, 0, 1.62, 0, -40),       # 17 outside, big (pole sign, light pole, cars, utility pole)
]
N_SR_PAGES = len(_SR_CAMS)
SR_CAM_X = [c[0] for c in _SR_CAMS]
SR_CAM_Y = [c[1] for c in _SR_CAMS]
SR_CAM_Z = [c[2] for c in _SR_CAMS]
SR_CAM_YAW = [c[3] for c in _SR_CAMS]
SR_HORIZON = [c[4] for c in _SR_CAMS]


# objects: (page, kind, x, y, z, yaw, c1, c2, c3, pose, anim)
_SR_PEOPLE = [0, 3, 1, 21, 22, 23, 24]
_SR_PC = [(0, 6, 12), (4, 4, 4), (0, 0, 0), (8, 6, 14), (7, 4, 15), (1, 3, 0), (9, 6, 13)]
_SR_SMALL_A = [4, 5, 6, 7, 8, 9, 10]
_SR_SMALL_B = [12, 13, 15, 17, 18, 19, 20]
_SR_POSE = [7, 8, 10, 20, 19, 16]
_SR_ENV_A = [26, 27, 31, 32, 33, 35]
_SR_ENV_B = [28, 29, 30, 34, 36, 37, 38]
_SR_ENV_C = [39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 25]
_SR_OBJS = (
    [(0, k, 3.6, (j - 3) * 0.72, 0, 180, _SR_PC[j][0], _SR_PC[j][1], _SR_PC[j][2], 0, 0)
     for j, k in enumerate(_SR_PEOPLE)]
    + [(1, k, 3.6, (j - 3) * 0.72, 0, 220, _SR_PC[j][0], _SR_PC[j][1], _SR_PC[j][2], 0, 0.9 if j % 2 == 0 else -0.9)
       for j, k in enumerate(_SR_PEOPLE)]
    + [(2, 1, 2.0, -0.55, 0, 180, 0, 0, 0, 0, 0), (2, 0, 2.0, 0.15, 0, 180, 1, 6, 13, 0, 0),
       (2, 3, 2.0, 0.85, 0, 200, 0, 0, 0, 0, 0), (2, 2, 2.6, -0.6, 0, 120, 0, 6, 12, 0, 0)]
    + [(3, k, 2.3, (j - 3) * 0.48, 0, 180, 0, 0, 4, 0, 0) for j, k in enumerate(_SR_SMALL_A)]
    + [(4, k, 2.3, (j - 3) * 0.48, 0.3 if k in (18, 19, 20) else 0, 180, 0, 0, 4, 0, 0)
       for j, k in enumerate(_SR_SMALL_B)]
    + [(5, k, 2.4, (j - 2.5) * 0.75, 0, 180, 0, 0, 4, 1, 0) for j, k in enumerate(_SR_POSE)]
    + [(6, 11, 4.5, -1.6, 0, 180, 0, 0, 4, 0, 0), (6, 16, 5.5, 0.4, 0, 180, 0, 0, 4, 0, 0),
       (6, 14, 8.5, 2.6, 0, 160, 1, 0, 4, 0, 0)]
    + [(7, 14, 6.0, -0.8, 0, 215, 0, 0, 4, 0, 0), (7, 11, 4.0, 2.0, 0, 230, 0, 0, 4, 0, 0),
       (7, 14, 9.0, 3.5, 0, 20, 10, 0, 4, 0, 0)]
    + [(8, k, 4.2, (j - 2.5) * 1.3, 0, 180, 0, 0, 4, 0, 0) for j, k in enumerate(_SR_ENV_A)]
    + [(9, k, 2.6, (j - 3) * 0.8, 0, 180, 0, 0, 4, 0, 0) for j, k in enumerate(_SR_ENV_B)]
    + [(10, k, 4.6, (j - 5) * 0.62, 2.6 if k == 25 else 1.3 if k == 44 else 2.0 if k == 47 else 0, 180, 0, 0, 4, 0, 0)
       for j, k in enumerate(_SR_ENV_C)]
    + [(11, k, 3.6, (j - 3) * 0.72, 0, 0, _SR_PC[j][0], _SR_PC[j][1], _SR_PC[j][2], 0, 0)
       for j, k in enumerate(_SR_PEOPLE)]
    + [(12, k, 0.75, (j - 2.5) * 0.2, 0, 180, 0, 0, 4, 0, 0) for j, k in enumerate([52, 56, 57, 49, 97, 30])]
    + [(12, 91, 1.05, 0.0, 0, 180, 0, 0, 4, 0, 0)]
    + [(13, k, 1.6, (j - 2.5) * 0.55, 0, 150, 0, 0, 4, 0, 0) for j, k in enumerate([55, 58, 80, 87, 76, 59])]
    + [(14, 50, 2.2, -1.1, 2.3, 180, 0, 0, 4, 0, 0), (14, 51, 2.2, -0.5, 2.25, 180, 0, 0, 4, 0, 0)]
    + [(14, k, 1.6, (j - 2) * 0.32, 0, 180, 0, 0, 4, 0, 0) for j, k in enumerate([54, 98, 85, 79, 86])]
    + [(14, 84, 1.6, 0.95, 0, 180, 0, 0, 4, 0, 0)]
    + [(15, 53, 0.25, -0.45, 0, 180, 0, 0, 4, 0, 0), (15, 77, 0.85, 0.1, 0, 180, 0, 0, 4, 0, 0),
       (15, 78, 0.95, 0.55, 0, 180, 0, 0, 4, 0, 0)]
    + [(16, k, 4.2, (j - 3.5) * 0.95, 0, 160, 0, 0, 4, 0, 0) for j, k in enumerate([69, 70, 71, 72, 83, 75, 82, 81])]
    + [(17, 89, 14.0, -5.0, 0, 180, 0, 0, 4, 0, 0), (17, 73, 12.0, 4.5, 0, 180, 0, 0, 4, 0, 0),
       (17, 74, 9.0, -1.5, 0, 200, 0, 0, 4, 0, 0), (17, 88, 9.5, 2.2, 0, 160, 0, 0, 4, 0, 0),
       (17, 90, 15.0, 0.5, 0, 180, 0, 0, 4, 0, 0), (17, 96, 6.0, -3.0, 0, 180, 0, 0, 4, 0, 0)]
    + [(17, 92 + n, 5.0, 1.0 + n * 0.5, 0, 180, 0, 0, 4, 0, 0) for n in range(4)]
)
N_SR_OBJS = len(_SR_OBJS)
SR_PAGE = [o[0] for o in _SR_OBJS]
SR_K = [o[1] for o in _SR_OBJS]
SR_X = [o[2] for o in _SR_OBJS]
SR_Y = [o[3] for o in _SR_OBJS]
SR_Z = [o[4] for o in _SR_OBJS]
SR_YAW = [o[5] for o in _SR_OBJS]
SR_C1 = [o[6] for o in _SR_OBJS]
SR_C2 = [o[7] for o in _SR_OBJS]
SR_C3 = [o[8] for o in _SR_OBJS]
SR_POSE = [o[9] for o in _SR_OBJS]
SR_ANIM = [o[10] for o in _SR_OBJS]
N_VM = 9
FLOOR_COL = rgb(70, 72, 70)
BACK_COL = rgb(26, 28, 34)


def sr_band(y0, y1, color):
    h = y1 - y0
    if h <= 0:
        return
    pen_set_color(color)
    pen_set_size(h)
    go_to_xy(-240 - h / 2, (y0 + y1) / 2)
    pen_down()
    go_to_xy(240 + h / 2, (y0 + y1) / 2)
    pen_up()


def sr_clear_objs():
    obj_k.clear()
    obj_x.clear()
    obj_y.clear()
    obj_z.clear()
    obj_yaw.clear()
    obj_c1.clear()
    obj_c2.clear()
    obj_c3.clear()
    obj_anim.clear()
    obj_pose.clear()
    obj_hide.clear()


def sr_add(k, x, y, z, yaw, c1, c2, c3, pose, anim):
    obj_k.append(k)
    obj_x.append(x)
    obj_y.append(y)
    obj_z.append(z)
    obj_yaw.append(yaw)
    obj_c1.append(c1)
    obj_c2.append(c2)
    obj_c3.append(c3)
    obj_anim.append(anim)
    obj_pose.append(pose)
    obj_hide.append(0)


def sr_draw_page(page):
    global cam_x, cam_y, cam_z, cam_yaw, horizon
    pen_clear()
    sr_clear_objs()
    if page < N_SR_PAGES:
        cam_x = SR_CAM_X[page]
        cam_y = SR_CAM_Y[page]
        cam_z = SR_CAM_Z[page]
        cam_yaw = SR_CAM_YAW[page]
        horizon = SR_HORIZON[page]
        sr_band(-180, horizon, FLOOR_COL)
        sr_band(horizon, 180, BACK_COL)
        pen_set_size(MV_COL_W + 1)
        for n in range(N_SR_OBJS):
            if SR_PAGE[n] == page:
                sr_add(SR_K[n], SR_X[n], SR_Y[n], SR_Z[n], SR_YAW[n], SR_C1[n], SR_C2[n], SR_C3[n], SR_POSE[n], SR_ANIM[n])
        # far to near
        for k in range(len(obj_k)):
            best = -1
            bd = -1
            for i in range(len(obj_k)):
                if obj_hide[i] == 0:
                    d = (obj_x[i] - cam_x) * cosd(cam_yaw) + (obj_y[i] - cam_y) * sind(cam_yaw)
                    if d > bd:
                        bd = d
                        best = i
            obj_hide[best] = 1
            mv_draw_object(best, horizon, 0)
    else:
        # viewmodel: drawn at the camera, horizon 0
        cam_x = 0
        cam_y = 0
        cam_z = 1.62
        cam_yaw = 0
        horizon = 0
        sr_band(-180, -20, FLOOR_COL)
        sr_band(-20, 180, BACK_COL)
        pen_set_size(MV_COL_W + 1)
        sr_add(VM_FIRST_KIND + page - N_SR_PAGES, 0, 0, cam_z, 0, 0, 0, 0, 0, 0)
        mv_draw_object(0, 0, 0)


with sprite("Show", visible=False):
    @when_flag_clicked
    def show_main():
        hide()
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
        mv_hits = []
        mv_hb = []
        mv_hf = []
        mv_ha = []
        mv_hu = []
        mv_zbuf = [1000] * MV_COLS
        page = 0
        while True:
            pen_set_size(MV_COL_W + 1)
            sr_draw_page(page % (N_SR_PAGES + N_VM))
            page += 1
