"""First-person controller: mouse look, WASD with strafe, run, crouch, head bob.

Scratch can't capture the mouse, so looking works like this:
  * horizontal: the further the pointer is from the center, the faster you
    turn (dead zone in the middle, full speed at the edges); arrows also turn
  * vertical: the pointer height sets where you look (up/down), smoothed
"""

from world import *

DEAD_ZONE = 70                  # px around the center that doesn't turn
TURN_MAX = 150                  # deg/s at the screen edge
PITCH_MAX = 42


def player_init():
    global px, py, pz, yaw, pitch, cam_x, cam_y, cam_z, cam_yaw, horizon
    global moving, running, crouching, noise, pl_bob, pl_speed
    px = SPOT_START_X
    py = SPOT_START_Y
    pz = EYE
    yaw = 90
    pitch = 0
    moving = 0
    running = 0
    crouching = 0
    noise = 0
    pl_bob = 0
    pl_speed = 0
    cam_x = px
    cam_y = py
    cam_z = pz
    cam_yaw = yaw
    horizon = 0


def player_update():
    global px, py, pz, yaw, pitch, cam_x, cam_y, cam_z, cam_yaw, horizon
    global moving, running, crouching, noise, pl_bob, pl_speed
    sens = set_sens / 50
    # --- look ---
    mx = mouse_x()
    if abs(mx) > DEAD_ZONE:
        edge = (abs(mx) - DEAD_ZONE) / (240 - DEAD_ZONE)
        yaw += (1 if mx > 0 else -1) * edge * edge * TURN_MAX * sens * dt
    if key_pressed("left arrow"):
        yaw -= 110 * dt
    if key_pressed("right arrow"):
        yaw += 110 * dt
    target_pitch = max(-PITCH_MAX, min(PITCH_MAX, mouse_y() / 180 * PITCH_MAX * sens))
    pitch += (target_pitch - pitch) * min(1, dt * 10)
    # --- move ---
    fwd = 0
    if key_pressed("w") or key_pressed("up arrow"):
        fwd += 1
    if key_pressed("s") or key_pressed("down arrow"):
        fwd -= 1
    side = 0
    if key_pressed("d"):
        side += 1
    if key_pressed("a"):
        side -= 1
    crouching = 1 if key_pressed("c") else 0
    running = 1 if key_pressed("shift") and fwd > 0 and crouching == 0 else 0
    target = 0
    if fwd != 0 or side != 0:
        target = RUN if running == 1 else (WALK * 0.55 if crouching == 1 else WALK)
    # ease in and out like a person, not a camera on rails
    pl_speed += (target - pl_speed) * min(1, dt * 8)
    moving = 1 if pl_speed > 0.15 else 0
    if fwd != 0 or side != 0:
        length = math.sqrt(fwd * fwd + side * side)
        fx = cosd(yaw)
        fy = sind(yaw)
        mvx = (fx * fwd - fy * side) / length * pl_speed * dt
        mvy = (fy * fwd + fx * side) / length * pl_speed * dt
        if walkable(px + mvx, py, RADIUS):
            px += mvx
        if walkable(px, py + mvy, RADIUS):
            py += mvy
    # --- head bob and eye height ---
    if moving == 1:
        pl_bob += pl_speed * dt * 360 / 1.3      # one step cycle every ~0.65 m
    target_z = CROUCH_EYE if crouching == 1 else EYE
    pz += (target_z - pz) * min(1, dt * 10)
    bob = sind(pl_bob * 2) * 0.035 * min(1, pl_speed / WALK) if moving == 1 else 0
    noise = 0 if moving == 0 else (60 if running == 1 else (8 if crouching == 1 else 25))
    cam_x = px
    cam_y = py
    cam_z = pz + bob
    cam_yaw = yaw + sind(pl_bob) * 0.6 * min(1, pl_speed / WALK)
    horizon = -tand(pitch) * PROJ
