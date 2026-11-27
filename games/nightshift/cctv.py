"""CCTV you can look around with (ANOMALY agent).

Eight cameras, watched from the office monitor (any time) or the small monitor on
the counter's west leg (both are K_MONITOR objects; tasks routes [E] on a monitor
to task_cctv_enter(), which calls cctv_enter()).

Controls while watching
  A / D, or tap Left / Right    previous / next camera
  hold Left / Right             pan (+-60 deg around the camera's base direction)
  hold Up / Down                tilt
  F                             zoom 2x (digital: the view dollies in along the ray)
  hold R 2 s                    reboot this camera (clears a figure that is only on camera)
  Q or E                        leave
The renderer just draws the world from the camera pose (cam_* / horizon); cctv_draw()
lays the overlay on top (name, timestamp, REC dot, scanlines, static).

Globals: task_cctv_on, task_cctv_cam (kept from tasks.py: story reads them),
  cc_pan, cc_tilt, cc_zoom, cc_boot_t, cc_static_t, cc_reboot_hold, cc_rebooted (cam index
  rebooted this frame, -1 none: anomaly.py reads it).
"""

from world import *
from models_env import K_WALL_CAM

CC_N = 8
CC_NAMES = ["ROAD", "LOT / PUMPS", "FRONT DOOR", "AISLES", "COUNTER", "BACK ROOM", "ALLEY / SHED",
            "RESTROOM HALL"]
# camera mounts (meters; from cells) and base view direction / tilt (deg)
CC_X = [26.0 * CELL, 4.0 * CELL, 22.5 * CELL, 30.4 * CELL, 44.4 * CELL, 3.6 * CELL, 24.0 * CELL, 21.5 * CELL]
CC_Y = [4.3 * CELL, 3.0 * CELL, 9.0 * CELL, 29.5 * CELL, 25.5 * CELL, 32.5 * CELL, 43.4 * CELL, 41.5 * CELL]
CC_Z = [4.4, 4.0, 3.6, 3.0, 3.0, 2.6, 3.0, 2.6]
CC_YAW = [255, 25, 90, 205, 222, 15, 165, 262]
CC_TILT = [-18, -24, -24, -22, -24, -20, -24, -18]
# cameras whose mount is not already placed by MODELS (models_place.py places the old four
# at world.py CCTV_X/Y): spawned at runtime by cctv_init()
CC_SPAWN = [1, 0, 1, 1, 1, 0, 0, 1]
CC_PAN_MAX = 60
CC_PAN_SPEED = 55               # deg/s
CC_TAP = 0.18                   # Left/Right held shorter than this = switch camera
CC_REBOOT_HOLD = 2.0
CC_BOOT_TIME = 1.3
CC_ZOOM_MAX = 4.5               # m the camera may dolly in
CC_HELP = "A/D  CAMERA    ARROWS  PAN / TILT    F  ZOOM    HOLD R  REBOOT    Q  LEAVE"


def cctv_init():
    global task_cctv_on, task_cctv_cam, cc_rebooted, cc_t, cc_boot_t
    task_cctv_on = 0
    task_cctv_cam = 1
    cc_rebooted = -1
    cc_t = 0
    cc_boot_t = 0
    cctv_switch(0)
    for c in range(CC_N):
        if CC_SPAWN[c] == 1:
            i = spawn_obj(K_WALL_CAM, CC_X[c] - cosd(CC_YAW[c]) * 0.25, CC_Y[c] - sind(CC_YAW[c]) * 0.25, CC_YAW[c])
            obj_z[i] = CC_Z[c] + 0.15
    # small monitor on the counter's west leg: "[E] Watch the cameras" without walking to the office
    i = spawn_obj(12, 33.5 * CELL, 17.0 * CELL, 0)
    obj_z[i] = 1.0


def cctv_enter():
    global task_cctv_on, task_cv_px, task_cv_py, task_cv_yaw, task_cv_pitch, cc_lt, cc_rt, cc_ka, cc_kd, cc_kf
    global cc_boot_t
    task_cctv_on = 1
    task_cv_px = px
    task_cv_py = py
    task_cv_yaw = yaw
    task_cv_pitch = pitch
    cc_boot_t = 0
    cc_lt = 0
    cc_rt = 0
    cc_ka = 1
    cc_kd = 1
    cc_kf = 1
    cctv_switch(0)
    sfx("cctv_on")


def cctv_switch(d):
    global task_cctv_cam, cc_pan, cc_tilt, cc_zoom, cc_zoom_on, cc_static_t, cc_reboot_hold
    task_cctv_cam = (task_cctv_cam + d + CC_N) % CC_N
    cc_pan = 0
    cc_tilt = 0
    cc_zoom = 0
    cc_zoom_on = 0
    cc_static_t = 0.3
    cc_reboot_hold = 0
    if d != 0:
        sfx("cctv_switch")


def cctv_leave():
    global task_cctv_on, cam_x, cam_y, cam_z, cam_yaw, horizon, prompt
    task_cctv_on = 0
    cam_x = px
    cam_y = py
    cam_z = pz
    cam_yaw = yaw
    horizon = -tand(pitch) * PROJ
    prompt = ""


def cctv_arrow(down, t, d):
    """Left / Right arrow: a tap switches camera, holding it pans. t = seconds held (0 = up)."""
    global cc_pan
    if down == 1:
        t += dt
        if t > CC_TAP:
            cc_pan = max(-CC_PAN_MAX, min(CC_PAN_MAX, cc_pan + d * CC_PAN_SPEED * max(0.3, set_sens / 50) * dt))
        return t
    if t > 0 and t <= CC_TAP:
        cctv_switch(d)
    return 0


def cctv_update():
    """Runs inside tasks_update (after player_update): freeze the player, drive the camera."""
    global px, py, yaw, pitch, noise, prompt, cam_x, cam_y, cam_z, cam_yaw, horizon
    global cc_tilt, cc_zoom, cc_zoom_on, cc_boot_t, cc_static_t, cc_reboot_hold, cc_rebooted
    global cc_lt, cc_rt, cc_ka, cc_kd, cc_kf, cc_t
    px = task_cv_px
    py = task_cv_py
    yaw = task_cv_yaw
    pitch = task_cv_pitch
    noise = 0
    prompt = ""
    cc_rebooted = -1
    cc_t += dt
    cc_static_t -= dt
    if task_pq == 1 or task_pe == 1:
        cctv_leave()
        return
    k = 1 if key_pressed("a") else 0
    if k > cc_ka:
        cctv_switch(-1)
    cc_ka = k
    k = 1 if key_pressed("d") else 0
    if k > cc_kd:
        cctv_switch(1)
    cc_kd = k
    cc_lt = cctv_arrow(1 if key_pressed("left arrow") else 0, cc_lt, -1)
    cc_rt = cctv_arrow(1 if key_pressed("right arrow") else 0, cc_rt, 1)
    k = (1 if key_pressed("up arrow") else 0) - (1 if key_pressed("down arrow") else 0)
    cc_tilt = max(-24, min(28, cc_tilt + k * CC_PAN_SPEED * 0.7 * dt))
    k = 1 if key_pressed("f") else 0
    if k > cc_kf:
        cc_zoom_on = 1 - cc_zoom_on
        sfx("cctv_switch")
    cc_kf = k
    c = task_cctv_cam
    a = CC_YAW[c] + cc_pan
    tilt = CC_TILT[c] + cc_tilt
    # zoom 2x: the view dollies in along its ray, stopping short of anything solid
    target = 0
    if cc_zoom_on == 1:
        while target < CC_ZOOM_MAX and map_lo(min(NC - 1, max(0, math.floor((CC_Y[c] + sind(a) * (target + 0.6)) / CELL)
                                                             * MAP_W + math.floor((CC_X[c] + cosd(a) * (target + 0.6)) / CELL)))) < 1.9:
            target += 0.25
    cc_zoom += (target - cc_zoom) * min(1, dt * 6)
    # R: hold 2 s to reboot this camera
    if cc_boot_t > 0:
        cc_boot_t -= dt
        cc_static_t = 0.45
    elif key_pressed("r"):
        cc_reboot_hold += dt
        if cc_reboot_hold >= CC_REBOOT_HOLD:
            cc_boot_t = CC_BOOT_TIME
            cc_rebooted = c
            cctv_switch(0)
            sfx("cam_reboot")
    else:
        cc_reboot_hold = 0
    cam_x = CC_X[c] + cosd(a) * cc_zoom * cosd(tilt)
    cam_y = CC_Y[c] + sind(a) * cc_zoom * cosd(tilt)
    cam_z = max(0.4, CC_Z[c] + sind(tilt) * cc_zoom)
    cam_yaw = a + sind(cc_t * 23) * 0.3            # a hint of servo jitter
    horizon = -tand(tilt) * PROJ


def cctv_sees(x, y, z):
    """1 if the current camera image shows world point (x, y, z) (in the frame, nothing in between)."""
    if task_cctv_on == 0 or cc_boot_t > 0:
        return 0
    return an_sees(cam_x, cam_y, cam_z, cam_yaw, 33, 18, x, y, z)


def cctv_draw():
    """Overlay on the camera image (called by anomaly_draw before ui_draw)."""
    c = task_cctv_cam
    if cc_boot_t > 0:
        ui_overlay(0x050608)
        draw_text_center("REBOOTING CAM " + str(c + 1), 0, 10, 2, 0x9AA0AE)
        return
    # green-grey security tint + scanlines + a rolling bright band
    ui_overlay(ui_argb(0.16, 0x203828))
    pen_set_size(1.5)
    pen_set_color(ui_argb(0.22, 0))
    y = 180 - math.floor(cc_t * 18) % 9
    while y > -180:
        go_to_xy(-240, y)
        pen_down()
        set_x(240)
        pen_up()
        y -= 9
    ui_bar(-240, 240, 180 - (cc_t * 60) % 400, 14, ui_argb(0.06, 0xFFFFFF))
    # static after a switch / reboot, and a little all the time
    n = 70 if cc_static_t > 0 else (10 if random.random() < 0.03 else 0)
    pen_set_size(2)
    for k in range(n):
        g = random.randint(60, 230)
        pen_set_color(ui_argb(0.8, g * 65793))
        go_to_xy(random.randint(-240, 240), random.randint(-180, 180))
        pen_down()
        change_x(random.randint(4, 40))
        pen_up()
    # name, REC dot, timestamp (top centre: the objective is top left, the clock top right), help, pan
    draw_text_shadow("CAM " + str(c + 1) + "/8  " + CC_NAMES[c] + ("   ZOOM 2X" if cc_zoom > 0.3 else ""), -20, 172, 1,
                     0xF2F2EA, 0x000000)
    if math.floor(cc_t * 1.6) % 2 == 0:
        pen_set_color(0xE0323A)
        pen_set_size(7)
        go_to_xy(-32, 168)
        pen_down()
        pen_up()
    draw_text_shadow("REC  " + ui_clock_text(), -20, 158, 1, 0xD8DCD0, 0x000000)
    draw_text_center(CC_HELP, 0, -160, 1, 0xD8DCD0)
    ui_bar(150, 210, 150, 3, ui_argb(0.5, 0xD8DCD0))
    ui_bar(176 + cc_pan / CC_PAN_MAX * 28, 184 + cc_pan / CC_PAN_MAX * 28, 150, 5, 0xF2F2EA)
    if cc_reboot_hold > 0.05:
        draw_text_center("REBOOT CAM " + str(c + 1) + "...", 0, 40, 1, 0xFFC060)
        ui_bar(-60, -60 + 120 * cc_reboot_hold / CC_REBOOT_HOLD, 26, 5, 0xFFC060)
