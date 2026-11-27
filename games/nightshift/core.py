"""Engine backend (integrator): game flow, contextual labels, NPC talk.

* Game flow: New Game / Retry / Quit requests from the UI reset every module in
  the right order (core_new_game, core_retry).
* Labels: look at an interactive object within LABEL_RANGE and its name floats
  above it ("PUNCH CLOCK"); closer = bigger; amber once it's in reach (the
  tasks module then shows the "[E] ..." action prompt as usual).
* Talking: Gil can be talked down ([E]) or told to leave ([Q]) during his
  episode; other NPCs get a look-at label.
"""

from world import *
from models import MODEL_TOP
from models_env import K_KEY_HOOK
from kinds3 import *

LABEL_RANGE = 4.5
LABEL_CONE = 0.94               # cos(~20 deg) from the view direction
REACH = 1.6

# Display names by object kind (DESIGN.md section 5); "" = no label.
KIND_LABEL = ["", "", "", "",
              "MOP", "MOP BUCKET", "COFFEE MACHINE", "COFFEE", "REGISTER", "STOCK BOX",
              "TRASH CAN", "PUMP", "CCTV MONITOR", "PHONE", "", "TRASH BAG", "DUMPSTER",
              "OLD PHOTO", "PUNCH CLOCK", "BREAKER PANEL", "OPEN SIGN"]


def core_kind_label(k):
    if k <= 20:
        return KIND_LABEL[k]
    if k >= K3_FIRST:
        return KIND3_LABEL[k - K3_FIRST]
    return KIND_USE_LABEL_LO[k]


def core_init():
    global core_label, core_label_x, core_label_y, core_label_size, core_label_near, core_act_was
    core_act_was = -1
    core_label = ""
    core_label_x = 0
    core_label_y = 0
    core_label_size = 1
    core_label_near = 0
    core_hook_pose_set()


def core_hook_pose_set():
    """Store keys hang on the hook until Sam locks you in (act 3): pose 1 = keys gone."""
    pose = 1 if act >= 3 else 0
    for i in range(len(obj_k)):
        if obj_k[i] == K_KEY_HOOK:
            obj_pose[i] = pose


def core_new_game():
    """Fresh night: every module back to its start state."""
    engine_init()
    player_init()
    story_init()
    npc_init()
    tasks_init()
    anomaly_init()
    ui_new_game()
    money_init()
    core_init()


def core_retry():
    story_retry()
    core_hook_pose_set()


def core_flow():
    """Handle requests the UI raises (called every frame, before anything else)."""
    global ui_new_game_requested, ui_retry_requested, ui_quit_requested, game_state
    if ui_new_game_requested == 1:
        ui_new_game_requested = 0
        core_new_game()
        game_state = "playing"
    if ui_retry_requested == 1:
        core_retry()
        ui_retry_requested = 0
        game_state = "playing"
    if ui_quit_requested == 1:
        ui_quit_requested = 0
        set_music("menu")
        ambience("none")
        game_state = "menu"


def line_of_sight(x, y, z):
    """1 if nothing taller than z stands between the camera and (x, y)."""
    dx = x - cam_x
    dy = y - cam_y
    d = math.sqrt(dx * dx + dy * dy)
    steps = math.ceil(d / (CELL * 0.5))
    for k in range(1, steps):
        t = k / steps
        cx = math.floor((cam_x + dx * t) / CELL)
        cy = math.floor((cam_y + dy * t) / CELL)
        if cx >= 0 and cy >= 0 and cx < MAP_W and cy < MAP_H:
            if map_lo(cy * MAP_W + cx) > z - 0.05:
                return 0
    return 1


def core_update():
    """After tasks_update: choose the label to show and handle talking to Gil."""
    global core_label, core_label_x, core_label_y, core_label_size, core_label_near
    global prompt, core_act_was, health, px, py, yaw
    if act != core_act_was:
        core_act_was = act
        core_hook_pose_set()
    core_label = ""
    fx = cosd(yaw)
    fy = sind(yaw)
    best = -1
    best_score = 0
    for i in range(len(obj_k)):
        k = obj_k[i]
        if k >= 4 and k <= K3_LAST and obj_hide[i] == 0:
            if core_kind_label(k) != "":
                rx = obj_x[i] - px
                ry = obj_y[i] - py
                d = math.sqrt(rx * rx + ry * ry) + 0.001
                if d < LABEL_RANGE:
                    facing = (rx * fx + ry * fy) / d
                    if facing > LABEL_CONE:
                        score = facing * (1 - d / (LABEL_RANGE * 2))
                        if score > best_score:
                            best_score = score
                            best = i
    if best >= 0:
        top = obj_z[best] + MODEL_TOP[obj_k[best]] + 0.12
        if line_of_sight(obj_x[best], obj_y[best], top):
            screen_point(obj_x[best], obj_y[best], top)
            if sp_d > 0:
                d = math.sqrt((obj_x[best] - px) ** 2 + (obj_y[best] - py) ** 2)
                core_label = core_kind_label(obj_k[best])
                core_label_x = max(-200, min(200, sp_x))
                core_label_y = max(-120, min(150, sp_y + 14))
                core_label_size = 2 if d < 2.6 else 1
                core_label_near = 1 if d < REACH else 0
                # keep the crosshair (screen center) readable
                if core_label_y > -6 and core_label_y < 12 * core_label_size + 6:
                    core_label_y = 12 * core_label_size + 8
    # --- Gil: talk him down or send him away ---
    # --- knocked down (a customer or the trooper hit back): come to behind the counter ---
    if health <= 0 and act < 3:
        health = 40
        px = SPOT_CLERK_X
        py = SPOT_CLERK_Y
        yaw = 90
        ui_fade(100, 0)
        ui_fade(0, 3)
        ui_notify("You come to behind the counter. Your head is pounding.")
        story_log_add("KNOCKED OUT -> woke behind the counter")
    if npc_gil >= 0 and npc_gil_result == 0 and obj_k[npc_gil] >= 0:
        rx = obj_x[npc_gil] - px
        ry = obj_y[npc_gil] - py
        d = math.sqrt(rx * rx + ry * ry) + 0.001
        if d < 2.0 and (rx * fx + ry * fy) / d > 0.85:
            prompt = "[E] Talk him down   [Q] Tell him to leave"
            core_label = "GIL"
            screen_point(obj_x[npc_gil], obj_y[npc_gil], obj_z[npc_gil] + 1.95)
            if sp_d > 0:
                core_label_x = max(-200, min(200, sp_x))
                core_label_y = max(-120, min(150, sp_y + 14))
                core_label_size = 2
                core_label_near = 1
            # tasks' edge-detected keys (they also carry the playtest bot's simulated presses)
            if task_pe == 1:
                npc_calm(npc_gil)
            elif task_pq == 1:
                npc_send_away(npc_gil)


def core_draw():
    """World-space label, drawn after the 3D view and before the HUD."""
    if core_label != "" and game_state == "playing":
        color = 0xFFC861 if core_label_near == 1 else 0xE8E8E0
        draw_text_shadow(core_label, core_label_x - text_width(core_label, core_label_size) / 2,
                         core_label_y, core_label_size, color, 0x101014)


# ---------------------------------------------------------------- loading page
LOAD_LINES = ["Counting the drawer...", "Mopping aisle two...", "Brewing a fresh pot...",
              "Restocking the cooler...", "Checking the pumps...", "Ray is waiting by pump 4.",
              "It's still raining.", "Clocking in..."]


def core_draw_loading(progress, t):
    """Shown while the compiler's packed data decodes (load_done == 0). Uses only the font
    and plain pen strokes, nothing that reads packed lists."""
    pen_clear()
    pen_set_color(0x0B0C10)
    pen_set_size(600)
    go_to_xy(0, 0)
    pen_down()
    pen_up()
    # rain
    pen_set_color(0x2A3140)
    pen_set_size(1)
    for i in range(40):
        lx = (i * 97.31) % 500 - 250
        ly = 200 - (t * (330 + (i % 5) * 40) + i * 53) % 420
        go_to_xy(lx, ly)
        pen_down()
        go_to_xy(lx - 3, ly - 14)
        pen_up()
    # title + sign glow
    draw_text_center("LAST STOP", 0, 70, 4, 0xE8433A)
    draw_text_center("a night shift on Route 9", 0, 30, 1, 0x9A9AA6)
    # progress bar
    pen_set_size(10)
    pen_set_color(0x23252E)
    go_to_xy(-150, -40)
    pen_down()
    go_to_xy(150, -40)
    pen_up()
    pen_set_size(6)
    pen_set_color(0xFFC861)
    go_to_xy(-148, -40)
    pen_down()
    go_to_xy(-148 + 296 * max(0, min(1, progress)), -40)
    pen_up()
    draw_text_center(LOAD_LINES[math.floor(t / 1.6) % len(LOAD_LINES)], 0, -66, 1, 0xC8C8C0)
    draw_text_center(str(round(progress * 100)) + "%", 0, -92, 1, 0x6A6A74)
