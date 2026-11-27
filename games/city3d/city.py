"""OPEN CITY: a third-person open-world city, drawn entirely with Scratch's pen.

Build:   scratchpy build games/city3d/city.py
Play:    scratchpy preview games/city3d/city.py      (or load the .sb3 in TurboWarp)
Test:    scratchpy run games/city3d/city.py --frames 120 --full --png city.png

Controls
  On foot:   W/S or Up/Down move, A/D sidestep, Left/Right turn, Shift run,
             Space punch, E get into the nearest car
  Driving:   W/Up accelerate, S/Down brake and reverse, A/D or Left/Right steer,
             E get out
  R          get back up after blacking out
Jobs: drive or walk to the green beacon for cash. Pedestrians you hit will
fight back; cash drops where they fall.
"""

from world import *
from engine import *

N_CARS = 18
N_PEDS = 22


def spawn(kind, x, y, h, c1, c2, c3):
    obj_x.append(x)
    obj_y.append(y)
    obj_z.append(ELEV[math.floor(y) * W + math.floor(x)])
    obj_h.append(h)
    obj_k.append(kind)
    obj_c1.append(c1)
    obj_c2.append(c2)
    obj_c3.append(c3)
    obj_anim.append(0)
    obj_spd.append(0)
    obj_state.append(0)
    obj_hp.append(3)
    obj_t.append(0)
    return len(obj_x) - 1


def cell_kind(x, y):
    if x < 0 or y < 0 or x >= W or y >= W:
        return -1
    return KIND[math.floor(y) * W + math.floor(x)]


def blocked(x, y, z):
    if x < 1 or y < 1 or x > W - 1 or y > W - 1:
        return 1
    cell = math.floor(y) * W + math.floor(x)
    if BUILD[cell] > 0 or abs(ELEV[cell] - z) > 0.7:
        return 1
    return 0


def ground_z(x, y):
    return ELEV[math.floor(y) * W + math.floor(x)]


def random_lane():
    """A random point on a city road lane; sets lane_x, lane_y, lane_h."""
    global lane_x, lane_y, lane_h
    road = CITY0 + random.randint(0, 5) * BLOCK
    along = CITY0 + 2 + random.randint(0, 44) + 0.5
    if random.randint(0, 1) == 0:
        if random.randint(0, 1) == 0:
            lane_x, lane_y, lane_h = along, road + 1.5, 0
        else:
            lane_x, lane_y, lane_h = along, road + 0.5, 180
    else:
        if random.randint(0, 1) == 0:
            lane_x, lane_y, lane_h = road + 0.5, along, 90
        else:
            lane_x, lane_y, lane_h = road + 1.5, along, 270


def random_sidewalk():
    """A random sidewalk point at least 10 units from the hero; sets walk_x, walk_y."""
    global walk_x, walk_y
    tries = 0
    while tries < 60:
        tries += 1
        walk_x = random.randint(CITY0, CITY1 - 1) + 0.5
        walk_y = random.randint(CITY0, CITY1 - 1) + 0.5
        if cell_kind(walk_x, walk_y) == WALK and abs(walk_x - hero_x) + abs(walk_y - hero_y) > 10:
            return


def spawn_ped():
    random_sidewalk()
    if random.randint(0, 1) == 0:
        i = spawn(K_PED, walk_x, walk_y, random.randint(0, 3) * 90, 9, 19, 12)
    else:
        i = spawn(K_PED, walk_x, walk_y, random.randint(0, 3) * 90, 10, 7, 13)
    obj_hp[i] = 3


def build_world():
    global hero, beacon
    hero = spawn(K_HERO, 49.5, 42.5, 0, 8, 7, 12)
    beacon = spawn(K_BEACON, 0, 0, 0, 0, 0, 0)
    # street lamps on block corners, trees in parks and on the meadows
    for j in range(6):
        for k in range(6):
            bx = CITY0 + k * BLOCK
            by = CITY0 + j * BLOCK
            spawn(K_LAMP, bx + 2.2, by + 2.2, 0, 0, 0, 0)
            spawn(K_LAMP, bx + 7.8, by + 7.8, 180, 0, 0, 0)
            if BUILD[(by + 4) * W + bx + 4] == 0:
                spawn(K_TREE, bx + 4.2, by + 4.3, 0, 0, 0, 0)
                spawn(K_TREE, bx + 5.6, by + 5.2, 0, 0, 0, 0)
    for k in range(40):
        tx = random.randint(4, W - 5) + 0.5
        ty = random.randint(4, W - 5) + 0.5
        if cell_kind(tx, ty) == GRASS and ground_z(tx, ty) < 6:
            spawn(K_TREE, tx, ty, 0, 0, 0, 0)
    for k in range(N_CARS):
        random_lane()
        i = spawn(K_CAR, lane_x, lane_y, lane_h, k % 3, 3, 3)
        obj_spd[i] = 0.08
    for k in range(N_PEDS):
        spawn_ped()


def new_job():
    global job_x, job_y, job_reward
    tries = 0
    d = 0
    while tries < 80:
        tries += 1
        random_lane()
        d = abs(lane_x - hero_x) + abs(lane_y - hero_y)
        if d > 14 and d < 40:
            break
    job_x = lane_x
    job_y = lane_y
    job_reward = 40 + round(d * 2)
    obj_x[beacon] = job_x
    obj_y[beacon] = job_y
    obj_z[beacon] = ground_z(job_x, job_y)


def kill_ped(i):
    """Knocked out: the pedestrian drops cash and a new one appears elsewhere."""
    global respawn_peds
    obj_k[i] = K_CASH
    obj_h[i] = random.randint(0, 359)
    obj_state[i] = 0
    respawn_peds += 1


# --- hero on foot ---------------------------------------------------------------------

def update_on_foot(dt):
    global hero_x, hero_y, hero_z, hero_angle, punch_t, walk_phase
    turn = 0
    if key_pressed("left arrow"):
        turn -= 1
    if key_pressed("right arrow"):
        turn += 1
    hero_angle += turn * 4.5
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
    speed = 0.14 if key_pressed("shift") else 0.08
    fx = cosd(hero_angle)
    fy = sind(hero_angle)
    mx = (fx * fwd - fy * side * 0.85) * speed
    my = (fy * fwd + fx * side * 0.85) * speed
    if fwd != 0 or side != 0:
        if blocked(hero_x + mx + 0.2 * (1 if mx > 0 else -1), hero_y, hero_z) == 0:
            hero_x += mx
        if blocked(hero_x, hero_y + my + 0.2 * (1 if my > 0 else -1), hero_z) == 0:
            hero_y += my
        walk_phase += 24 if speed > 0.1 else 16
    else:
        walk_phase = 0
    hero_z += (ground_z(hero_x, hero_y) - hero_z) * 0.4
    obj_x[hero] = hero_x
    obj_y[hero] = hero_y
    obj_z[hero] = hero_z
    obj_h[hero] = hero_angle
    obj_anim[hero] = sind(walk_phase)
    if punch_t > 0:
        punch_t -= dt
    elif key_pressed("space"):
        punch_t = 0.45
        obj_anim[hero] = 1.6
        for i in range(len(obj_x)):
            if obj_k[i] == K_PED:
                rx = obj_x[i] - hero_x
                ry = obj_y[i] - hero_y
                if rx * rx + ry * ry < 0.8 and rx * fx + ry * fy > 0.1:
                    obj_hp[i] -= 1
                    obj_state[i] = 1
                    obj_x[i] += fx * 0.25
                    obj_y[i] += fy * 0.25
                    if obj_hp[i] <= 0:
                        kill_ped(i)


def nearest_car(max_d):
    best = -1
    best_d = max_d * max_d
    for i in range(len(obj_x)):
        if obj_k[i] == K_CAR:
            rx = obj_x[i] - hero_x
            ry = obj_y[i] - hero_y
            if rx * rx + ry * ry < best_d:
                best_d = rx * rx + ry * ry
                best = i
    return best


def enter_or_exit():
    global driving, car, hero_x, hero_y, hero_angle
    if driving == 0:
        i = nearest_car(1.7)
        if i < 0:
            return
        if obj_state[i] == 0:
            # the driver gets pulled out, and isn't happy about it
            j = spawn(K_PED, obj_x[i] - sind(obj_h[i]) * 0.9, obj_y[i] + cosd(obj_h[i]) * 0.9, obj_h[i] + 90, 10, 7, 13)
            obj_state[j] = 1
        driving = 1
        car = i
        obj_state[i] = 2
        obj_spd[i] = 0
        obj_k[hero] = -1
        hero_angle = obj_h[i]
    else:
        side = 1
        if blocked(obj_x[car] - sind(obj_h[car]), obj_y[car] + cosd(obj_h[car]), obj_z[car]):
            side = -1
        hero_x = obj_x[car] - sind(obj_h[car]) * side
        hero_y = obj_y[car] + cosd(obj_h[car]) * side
        obj_state[car] = 1
        obj_spd[car] = 0
        obj_k[hero] = K_HERO
        driving = 0


# --- driving ----------------------------------------------------------------------------

def update_driving():
    global hero_x, hero_y, hero_z, hero_angle, flash
    i = car
    throttle = 0
    if key_pressed("w") or key_pressed("up arrow"):
        throttle += 1
    if key_pressed("s") or key_pressed("down arrow"):
        throttle -= 1
    steer = 0
    if key_pressed("a") or key_pressed("left arrow"):
        steer -= 1
    if key_pressed("d") or key_pressed("right arrow"):
        steer += 1
    spd = obj_spd[i]
    if throttle > 0:
        spd += 0.009 if spd >= 0 else 0.02
    elif throttle < 0:
        spd -= 0.016 if spd > 0 else 0.006
    else:
        spd *= 0.975
    spd = max(-0.14, min(0.55, spd))
    obj_h[i] += steer * spd * 13
    fx = cosd(obj_h[i])
    fy = sind(obj_h[i])
    nx = obj_x[i] + fx * spd
    ny = obj_y[i] + fy * spd
    reach = 0.95 if spd >= 0 else -0.95
    hit_wall = blocked(nx + fx * reach, ny + fy * reach, obj_z[i])
    hit_wall += blocked(nx + fx * reach - fy * 0.4, ny + fy * reach + fx * 0.4, obj_z[i])
    hit_wall += blocked(nx + fx * reach + fy * 0.4, ny + fy * reach - fx * 0.4, obj_z[i])
    if hit_wall > 0:
        if abs(spd) > 0.2:
            flash = -6
        spd = -spd * 0.3
    else:
        obj_x[i] = nx
        obj_y[i] = ny
    obj_z[i] += (ground_z(obj_x[i], obj_y[i]) - obj_z[i]) * 0.5
    obj_spd[i] = spd
    # people and other cars in the way
    for j in range(len(obj_x)):
        if j != i:
            rx = obj_x[j] - obj_x[i]
            ry = obj_y[j] - obj_y[i]
            dist = rx * rx + ry * ry
            if obj_k[j] == K_PED and dist < 0.6 and abs(spd) > 0.07:
                kill_ped(j)
                flash = -4
            elif obj_k[j] == K_CAR and dist < 1.3 and (rx * fx + ry * fy) * spd > 0:
                spd = -spd * 0.3
                obj_spd[i] = spd
                obj_spd[j] = 0
                flash = -6
    hero_x = obj_x[i]
    hero_y = obj_y[i]
    hero_z = obj_z[i]
    hero_angle = obj_h[i]


# --- traffic -------------------------------------------------------------------------------

def lane_turn(i, crossing, h):
    """At an intersection lane point, maybe turn onto the cross street."""
    if random.randint(1, 100) > 30:
        return
    x = obj_x[i]
    y = obj_y[i]
    if cell_kind(x + cosd(h) * 2.5, y + sind(h) * 2.5) != ROAD:
        return
    obj_h[i] = h
    if h == 0 or h == 180:
        obj_y[i] = y - (y - CITY0) % BLOCK + crossing
    else:
        obj_x[i] = x - (x - CITY0) % BLOCK + crossing


def update_traffic():
    for i in range(len(obj_x)):
        if obj_k[i] == K_CAR and obj_state[i] == 0:
            h = obj_h[i]
            fx = cosd(h)
            fy = sind(h)
            # brake for anyone or anything in our lane ahead
            go = 1
            for j in range(len(obj_x)):
                if j != i and obj_k[j] >= K_HERO and obj_k[j] <= K_CAR:
                    rx = obj_x[j] - obj_x[i]
                    ry = obj_y[j] - obj_y[i]
                    ahead = rx * fx + ry * fy
                    if ahead > 0 and ahead < 2.1 and abs(-rx * fy + ry * fx) < 0.7:
                        go = 0
            obj_spd[i] += ((0.075 if go == 1 else 0) - obj_spd[i]) * 0.3
            s = obj_spd[i]
            if h == 0 or h == 180:
                a0 = (obj_x[i] - CITY0) % BLOCK
            else:
                a0 = (obj_y[i] - CITY0) % BLOCK
            obj_x[i] += fx * s
            obj_y[i] += fy * s
            obj_z[i] += (ground_z(obj_x[i], obj_y[i]) - obj_z[i]) * 0.5
            if h == 0 or h == 180:
                a1 = (obj_x[i] - CITY0) % BLOCK
            else:
                a1 = (obj_y[i] - CITY0) % BLOCK
            # lane points inside an intersection sit 0.5 and 1.5 into the cross street
            if h == 0:
                if a0 < 0.5 and a1 >= 0.5:
                    lane_turn(i, 0.5, 90)
                elif a0 < 1.5 and a1 >= 1.5:
                    lane_turn(i, 1.5, 270)
            elif h == 180:
                if a0 > 1.5 and a1 <= 1.5:
                    lane_turn(i, 1.5, 270)
                elif a0 > 0.5 and a1 <= 0.5:
                    lane_turn(i, 0.5, 90)
            elif h == 90:
                if a0 < 0.5 and a1 >= 0.5:
                    lane_turn(i, 0.5, 180)
                elif a0 < 1.5 and a1 >= 1.5:
                    lane_turn(i, 1.5, 0)
            else:
                if a0 > 1.5 and a1 <= 1.5:
                    lane_turn(i, 1.5, 0)
                elif a0 > 0.5 and a1 <= 0.5:
                    lane_turn(i, 0.5, 180)
            # end of the road: U-turn into the other lane
            h = obj_h[i]
            if cell_kind(obj_x[i] + cosd(h) * 1.2, obj_y[i] + sind(h) * 1.2) != ROAD:
                obj_h[i] = (h + 180) % 360
                if h == 0:
                    obj_y[i] -= 1
                elif h == 180:
                    obj_y[i] += 1
                elif h == 90:
                    obj_x[i] += 1
                else:
                    obj_x[i] -= 1


# --- pedestrians -------------------------------------------------------------------------

def update_peds(dt):
    global hero_hp, flash
    for i in range(len(obj_x)):
        if obj_k[i] == K_PED:
            state = obj_state[i]
            rx = hero_x - obj_x[i]
            ry = hero_y - obj_y[i]
            dist = math.sqrt(rx * rx + ry * ry) + 0.0001
            if obj_t[i] > 0:
                obj_t[i] -= dt
            if state == 1 and driving == 0 and dist < 14:
                # fight back: run at the hero and swing
                obj_h[i] = atan2d(ry, rx)
                if dist > 0.55:
                    nx = obj_x[i] + rx / dist * 0.06
                    ny = obj_y[i] + ry / dist * 0.06
                    if blocked(nx, ny, obj_z[i]) == 0:
                        obj_x[i] = nx
                        obj_y[i] = ny
                    obj_anim[i] = sind(timer() * 900 + i * 40)
                elif obj_t[i] <= 0:
                    obj_t[i] = 0.9
                    obj_anim[i] = -1.6
                    hero_hp -= 7
                    flash = -6
            elif state == 1:
                obj_state[i] = 2
                obj_t[i] = 3
            elif state == 2:
                if obj_t[i] <= 0:
                    obj_state[i] = 0
                obj_h[i] = atan2d(-ry, -rx)
                nx = obj_x[i] - rx / dist * 0.07
                ny = obj_y[i] - ry / dist * 0.07
                if blocked(nx, ny, obj_z[i]) == 0:
                    obj_x[i] = nx
                    obj_y[i] = ny
                obj_anim[i] = sind(timer() * 1100 + i * 40)
            else:
                # stroll along the sidewalk, turning at corners
                h = obj_h[i]
                nx = obj_x[i] + cosd(h) * 0.022
                ny = obj_y[i] + sind(h) * 0.022
                if cell_kind(nx + cosd(h) * 0.3, ny + sind(h) * 0.3) != WALK:
                    obj_h[i] = (h + random.randint(1, 3) * 90) % 360
                else:
                    obj_x[i] = nx
                    obj_y[i] = ny
                obj_anim[i] = sind(timer() * 500 + i * 40)
            obj_z[i] += (ground_z(obj_x[i], obj_y[i]) - obj_z[i]) * 0.4


def collect_cash():
    global cash, respawn_peds
    for i in range(len(obj_x)):
        if obj_k[i] == K_CASH:
            rx = obj_x[i] - hero_x
            ry = obj_y[i] - hero_y
            if rx * rx + ry * ry < 0.9:
                cash += 25
                obj_k[i] = -2
    while respawn_peds > 0:
        respawn_peds -= 1
        spawn_ped()


def update_camera_rig():
    global cam_x, cam_y, cam_z, cam_angle, horizon
    cam_angle += ((hero_angle - cam_angle + 540) % 360 - 180) * 0.3
    back = 3.4 if driving == 1 else 2.2
    cam_z = hero_z + (1.45 if driving == 1 else 0.95)
    horizon = 26 if driving == 1 else 22
    # pull the camera in if a building is behind us
    for k in range(6):
        cx = hero_x - cosd(cam_angle) * back
        cy = hero_y - sind(cam_angle) * back
        if TOP[max(0, min(W - 1, math.floor(cy))) * W + max(0, min(W - 1, math.floor(cx)))] > cam_z - 0.15:
            back -= 0.35
    cam_x = hero_x - cosd(cam_angle) * back
    cam_y = hero_y - sind(cam_angle) * back


with stage():
    pass


with sprite("Camera", costumes=[("canvas", "assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global hero_x, hero_y, hero_z, hero_angle, hero_hp, cash, jobs, driving, car, flash, punch_t
        global walk_phase, respawn_peds, cam_angle, hud, frames, e_was_down
        obj_x = []
        obj_y = []
        obj_z = []
        obj_h = []
        obj_k = []
        obj_c1 = []
        obj_c2 = []
        obj_c3 = []
        obj_anim = []
        obj_spd = []
        obj_state = []
        obj_hp = []
        obj_t = []
        order = []
        depth = []
        hits = []
        hit_b = []
        hit_f = []
        hit_l = []
        zbuf = [0] * COLS
        ray_dx = [0] * COLS
        ray_dy = [0] * COLS
        hero_x = 49.5
        hero_y = 42.5
        hero_z = ground_z(hero_x, hero_y)
        hero_angle = 0
        cam_angle = 0
        hero_hp = 100
        cash = 0
        jobs = 0
        driving = 0
        car = -1
        flash = 0
        punch_t = 0
        walk_phase = 0
        respawn_peds = 0
        e_was_down = 0
        frames = 0
        build_world()
        new_job()
        hide()
        reset_timer()
        last = timer()
        fps = 30
        fps_last = last
        while True:
            now = timer()
            dt = min(0.1, now - last)
            last = now
            if hero_hp > 0:
                e_down = 1 if key_pressed("e") else 0
                if e_down == 1 and e_was_down == 0:
                    enter_or_exit()
                e_was_down = e_down
                if driving == 1:
                    update_driving()
                else:
                    update_on_foot(dt)
            elif key_pressed("r"):
                hero_hp = 100
                cash = cash // 2
                if driving == 1:
                    enter_or_exit()
                hero_x = 49.5
                hero_y = 42.5
                obj_x[hero] = hero_x
                obj_y[hero] = hero_y
            update_traffic()
            update_peds(dt)
            collect_cash()
            if abs(hero_x - job_x) < 1.6 and abs(hero_y - job_y) < 1.6:
                cash += job_reward
                jobs += 1
                flash = 8
                new_job()
            update_camera_rig()
            render_frame(job_x, job_y)
            if flash != 0:
                fill_rect(-240, -180, 240, -173, 0x2ED573 if flash > 0 else 0xFF4757)
                flash += -1 if flash > 0 else 1
            frames += 1
            if frames % 15 == 0:
                fps = round(15 / (now - fps_last))
                fps_last = now
            if hero_hp <= 0:
                hud = "You blacked out. Press R to get back up."
            else:
                hud = f"${cash}   HP {hero_hp}   Jobs {jobs}   {fps} fps"
                if driving == 1:
                    hud = hud + f"   {round(abs(obj_spd[car]) * 220)} km/h   [E] get out"
                elif nearest_car(1.7) >= 0:
                    hud = hud + "   [E] get in"


with sprite("HUD", x=-232, y=-176):
    @when_flag_clicked
    def show_hud():
        set_effect("ghost", 100)
        go_to_front()
        wait(0.1)
        while True:
            say(of("hud", "Camera"))
            wait(0.15)
