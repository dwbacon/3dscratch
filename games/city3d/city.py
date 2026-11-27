"""COURIER: a first-person 3D city, rendered entirely with Scratch's pen.

Build:   scratchpy build games/city3d/city.py
Play:    scratchpy preview games/city3d/city.py      (or load city.sb3 in TurboWarp)
Test:    scratchpy run games/city3d/city.py --frames 90 --full --png city.png

How to play
  A customer (green dot on the minimap) is waiting somewhere in town.
  Get to them before the clock runs out: each delivery adds time.
  Getting hit by traffic costs 5 seconds.
  Arrows / WASD: walk and turn.  Shift: run.  Space: restart after game over.
  Until you press a key, the camera tours the city on autopilot.
"""

from world import *
from engine import *

CUSTOMER = 5            # sprite type used for the customer
START_TIME = 60


def spawn(x, y, kind, vx, vy):
    obj_x.append(x)
    obj_y.append(y)
    obj_t.append(kind)
    obj_vx.append(vx)
    obj_vy.append(vy)


def spawn_world():
    obj_x.clear()
    obj_y.clear()
    obj_t.clear()
    obj_vx.clear()
    obj_vy.clear()
    spawn(0, 0, CUSTOMER, 0, 0)          # object 0 is always the customer
    for k in range(MAP_W // BLOCK):
        for j in range(MAP_W // BLOCK):
            if (k * 3 + j * 5) % 4 == 0:
                spawn(k * BLOCK + 2.3, j * BLOCK + 4.5, 0, 0, 0)       # tree
            if (k + j) % 3 == 1:
                spawn(j * BLOCK + 5.5, k * BLOCK + 2.25, 1, 0, 0)      # street lamp
    for k in range(MAP_W // BLOCK):
        # two lanes of traffic on every avenue
        spawn(k * BLOCK + 0.5, 4 + k * 5, 2 + k % 3, 0, 0.06 + (k % 3) * 0.015)
        spawn(k * BLOCK + 1.5, 30 - k * 3, 2 + (k + 1) % 3, 0, -0.05 - (k % 2) * 0.02)
        spawn(6 + k * 7, k * BLOCK + 1.5, 2 + (k + 2) % 3, 0.07, 0)
    for k in range(6):
        spawn(k * BLOCK + 2.5, 20.5 + k, 5, 0, 0.015)          # pedestrians
        spawn(15 + k * 3, k * BLOCK + 7.5, 5, -0.012, 0)


def walkable(x, y):
    if x < 0.2 or y < 0.2 or x > MAP_W - 0.2 or y > MAP_W - 0.2:
        return 0
    return 1 if HEIGHT[math.floor(y) * MAP_W + math.floor(x)] == 0 else 0


def move_objects():
    for i in range(1, len(obj_x)):
        nx = obj_x[i] + obj_vx[i]
        ny = obj_y[i] + obj_vy[i]
        if nx < 0.3 or ny < 0.3 or nx > MAP_W - 2.3 or ny > MAP_W - 2.3:
            # wrap traffic around the map edge
            if obj_t[i] >= 2 and obj_t[i] <= 4:
                if nx < 0.3:
                    nx = MAP_W - 2.4
                elif nx > MAP_W - 2.3:
                    nx = 0.4
                if ny < 0.3:
                    ny = MAP_W - 2.4
                elif ny > MAP_W - 2.3:
                    ny = 0.4
                obj_x[i] = nx
                obj_y[i] = ny
            else:
                obj_vx[i] = -obj_vx[i]
                obj_vy[i] = -obj_vy[i]
        elif walkable(nx, ny):
            obj_x[i] = nx
            obj_y[i] = ny
        else:
            obj_vx[i] = -obj_vx[i]
            obj_vy[i] = -obj_vy[i]


def try_move(dist):
    global px, py
    nx = px + dir_x * dist
    ny = py + dir_y * dist
    # slide along walls: try each axis separately
    if walkable(nx + 0.2 * (1 if dir_x > 0 else -1), py):
        px = nx
    if walkable(px, ny + 0.2 * (1 if dir_y > 0 else -1)):
        py = ny


def autopilot():
    """Drive down the street; at intersections sometimes turn; avoid walls."""
    global angle, turn_frames, turn_target
    if turn_frames > 0:
        angle += (turn_target - angle) / turn_frames
        turn_frames -= 1
        return
    ahead = walkable(px + dir_x * 1.5, py + dir_y * 1.5)
    at_cross = px % BLOCK < 2 and py % BLOCK < 2
    if ahead == 0 or (at_cross and random.randint(1, 45) == 1):
        turn_target = angle + (90 if random.randint(0, 1) == 1 else -90)
        if walkable(px + cosd(turn_target) * 1.5, py + sind(turn_target) * 1.5) == 0:
            turn_target = angle + 180
        turn_frames = 14
    else:
        try_move(0.1)


def handle_input():
    global angle, autopilot_on
    speed = 0.15 if key_pressed("shift") else 0.085
    if key_pressed("up arrow") or key_pressed("w"):
        autopilot_on = 0
        try_move(speed)
    if key_pressed("down arrow") or key_pressed("s"):
        autopilot_on = 0
        try_move(-speed * 0.6)
    if key_pressed("left arrow") or key_pressed("a"):
        autopilot_on = 0
        angle -= 4
    if key_pressed("right arrow") or key_pressed("d"):
        autopilot_on = 0
        angle += 4


def new_job():
    """Put the customer on a random sidewalk 10-24 units away."""
    global target_x, target_y, job_dist
    tries = 0
    while tries < 200:
        tries += 1
        cx = random.randint(1, MAP_W - 3)
        cy = random.randint(1, MAP_W - 3)
        if HEIGHT[cy * MAP_W + cx] == 0 and (cx % BLOCK == 2 or cy % BLOCK == 2):
            d = abs(cx - px) + abs(cy - py)
            if d > 10 and d < 24:
                break
    target_x = cx + 0.5
    target_y = cy + 0.5
    job_dist = d
    obj_x[0] = target_x
    obj_y[0] = target_y


def reset_game():
    global px, py, angle, score, time_left, hit_cooldown, state
    px = 25
    py = 25.5
    angle = 0
    score = 0
    time_left = START_TIME
    hit_cooldown = 0
    state = "play"
    new_job()


def update_game(dt):
    global score, time_left, hit_cooldown, state, px, py, flash
    if state != "play":
        return
    time_left -= dt
    if time_left <= 0:
        time_left = 0
        state = "over"
        return
    # delivery
    if abs(px - target_x) < 0.8 and abs(py - target_y) < 0.8:
        score += 1
        time_left += 8 + job_dist * 0.6
        flash = 10
        new_job()
    # traffic
    if hit_cooldown > 0:
        hit_cooldown -= dt
    else:
        for i in range(1, len(obj_x)):
            if obj_t[i] >= 2 and obj_t[i] <= 4:
                if abs(obj_x[i] - px) < 0.45 and abs(obj_y[i] - py) < 0.45:
                    time_left -= 5
                    hit_cooldown = 1.5
                    flash = -10
                    # knocked back along the car's direction
                    if walkable(px + obj_vx[i] * 12, py + obj_vy[i] * 12):
                        px += obj_vx[i] * 12
                        py += obj_vy[i] * 12


with stage():
    pass


with sprite("Camera", visible=False):
    @when_flag_clicked
    def main():
        global autopilot_on, frames, turn_frames, turn_target, hud, flash
        autopilot_on = 1
        turn_frames = 0
        turn_target = 0
        frames = 0
        flash = 0
        zbuf = [0] * COLS
        order = []
        depth = []
        obj_x = []
        obj_y = []
        obj_t = []
        obj_vx = []
        obj_vy = []
        spawn_world()
        reset_game()
        state = "attract"
        hide()
        reset_timer()
        last = 0
        fps_last = 0
        fps = 30
        while True:
            now = timer()
            dt = now - last
            last = now
            was_auto = autopilot_on
            handle_input()
            if autopilot_on == 1:
                autopilot()
            elif was_auto == 1:
                reset_game()
            if state == "over" and key_pressed("space"):
                reset_game()
            update_game(min(dt, 0.1))
            move_objects()
            render_frame(target_x, target_y)
            if flash != 0:
                # screen flash: green on delivery, red on a hit
                fill_rect(-240, -180, 240, -172, 0x2ED573 if flash > 0 else 0xFF4757)
                flash += -1 if flash > 0 else 1
            frames += 1
            if frames % 10 == 0:
                fps = round(10 / (now - fps_last))
                fps_last = now
            if state == "attract":
                hud = f"COURIER  -  press an arrow key to play   ({fps} fps)"
            elif state == "play":
                hud = f"Deliveries: {score}   Time: {math.ceil(time_left)}s   Distance: {round(abs(target_x - px) + abs(target_y - py))}   ({fps} fps)"
            else:
                hud = f"Time's up! {score} deliveries. Press space to play again."


with sprite("HUD", x=-232, y=-176):
    @when_flag_clicked
    def show_hud():
        set_effect("ghost", 100)     # invisible sprite, visible speech bubble
        go_to_front()
        wait(0.1)                    # let the Camera set `hud` first
        while True:
            say(of("hud", "Camera"))
            wait(0.2)
