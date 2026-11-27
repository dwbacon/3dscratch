"""First-person controller: WASD to move (A/D strafe), arrow keys to look,
Shift run, C crouch, Space jump, a very subtle head bob (<= 1 cm, no sway),
footstep sounds by floor type. (Mouse look was removed by request.)
"""

from world import *
from audio import sfx

TURN_SPEED = 120                # deg/s at sensitivity 50
PITCH_SPEED = 80
PITCH_MAX = 42
GRAVITY = 9.8
JUMP_V = 2.97                   # sqrt(2 g h) for a 0.45 m jump
STEP_LEN = 0.7                  # meters per footstep (walking)
# footstep sound per cell type (LEGEND order); names are the audio module's contract
STEP_SOUND = ["step_concrete" if ch in "=_,;IX#" else "step_carpet" if ch == "o" else
              "step_tile" if ch in ".rSCMKRDGd" else "step_concrete" for ch in LEGEND]


def player_init():
    global px, py, pz, yaw, pitch, cam_x, cam_y, cam_z, cam_yaw, horizon
    global moving, running, crouching, noise, pl_bob, pl_speed, pl_vz, pl_jz, airborne, pl_step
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
    pl_vz = 0
    pl_jz = 0
    airborne = 0
    pl_step = 0
    cam_x = px
    cam_y = py
    cam_z = pz
    cam_yaw = yaw
    horizon = 0


def player_update():
    global px, py, pz, yaw, pitch, cam_x, cam_y, cam_z, cam_yaw, horizon
    global moving, running, crouching, noise, pl_bob, pl_speed, pl_vz, pl_jz, airborne, pl_step, tele_count, tele_last
    sens = set_sens / 50
    # --- look: arrow keys ---
    if key_pressed("left arrow"):
        yaw -= TURN_SPEED * sens * dt
    if key_pressed("right arrow"):
        yaw += TURN_SPEED * sens * dt
    if key_pressed("up arrow"):
        pitch = min(PITCH_MAX, pitch + PITCH_SPEED * sens * dt)
    if key_pressed("down arrow"):
        pitch = max(-PITCH_MAX, pitch - PITCH_SPEED * sens * dt)
    # --- move: WASD ---
    fwd = 0
    if key_pressed("w"):
        fwd += 1
    if key_pressed("s"):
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
    # --- round 3: loop-hallway teleport zones (engine teleport_zone) ---
    for z in range(len(tz_on)):
        if tz_on[z] == 1 and px >= tz_x0[z] and px <= tz_x1[z] and py >= tz_y0[z] and py <= tz_y1[z]:
            if walkable(px + tz_dx[z], py + tz_dy[z], RADIUS) == 1:
                px += tz_dx[z]
                py += tz_dy[z]
                tele_count += 1
                tele_last = z
    # --- jump: simple ballistic hop, lands back on the floor ---
    noise = 0
    if airborne == 0 and key_pressed("space") and crouching == 0:
        airborne = 1
        pl_vz = JUMP_V
    if airborne == 1:
        pl_vz -= GRAVITY * dt
        pl_jz += pl_vz * dt
        if pl_jz <= 0:
            pl_jz = 0
            pl_vz = 0
            airborne = 0
            pl_step = 0
            noise = 45
            sfx(STEP_SOUND[TYPE[math.floor(py / CELL) * MAP_W + math.floor(px / CELL)]])
    # --- footsteps: a sound every STEP_LEN meters on the ground ---
    if moving == 1 and airborne == 0:
        pl_bob += pl_speed * dt * 180 / STEP_LEN
        pl_step += pl_speed * dt
        if pl_step >= STEP_LEN * (1.25 if running == 1 else 1):
            pl_step = 0
            sfx(STEP_SOUND[TYPE[math.floor(py / CELL) * MAP_W + math.floor(px / CELL)]])
    # --- eye height and a barely-there bob (one dip per step, <= 1 cm, no sway) ---
    target_z = CROUCH_EYE if crouching == 1 else EYE
    pz += (target_z - pz) * min(1, dt * 10)
    bob = 0
    if moving == 1 and airborne == 0:
        bob = -abs(sind(pl_bob)) * 0.009 * min(1, pl_speed / WALK)
    if moving == 1:
        noise = max(noise, 60 if running == 1 else (8 if crouching == 1 else 25))
    cam_x = px
    cam_y = py
    cam_z = pz + pl_jz + bob
    cam_yaw = yaw
    horizon = -tand(pitch) * PROJ
