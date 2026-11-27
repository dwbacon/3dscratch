"""Headless timeline test for the director (agent G).

  bin/scratchpy run games/nightshift/dev/test_story.py --frames 3000 --full

Runs story_update with dt = 0.6 s per frame (so 3000 frames = 30 real minutes),
story_auto = 1 (tasks complete themselves after a few seconds, calls are
answered), and a scripted 'player' that walks to the dumpster and back.
Prints every story event and the objective whenever it changes.
"""

import math
from ..story import *
from ..money import *


def sfx_at(name, x, y):
    story_log.append(f"   sfx_at {name}")


def ui_show_inspect(title, body, art_id):
    story_log.append(f"   ui_show_inspect {title} art {art_id}")


def anomaly_set_rate(per_min):
    story_log.append(f"   anomaly_set_rate {per_min}")


def anomaly_spawn(kind):
    story_log.append(f"   anomaly_spawn {kind}")


def anomaly_clear_all():
    story_log.append("   anomaly_clear_all")


# ---- stubs for the other modules (the real ones need art assets) ----
def sfx(name):
    story_log.append(f"   sfx {name}")


def play_line(line_id):
    story_log.append(f"   say {line_id}")


def set_music(track):
    story_log.append(f"   music {track}")


def ambience(name):
    story_log.append(f"   ambience {name}")


def npc_schedule(kind, at_clock):
    story_log.append(f"   npc_schedule {kind} at {round(at_clock)}")


def task_done(name):
    return 0


def ui_notify(text):
    story_log.append(f"   notify {text}")


def task_add_spot(x, y, z, label):
    story_log.append(f"   task_add_spot {label}")
    return 200 + len(story_spot_kind)


def ui_show_note(title, body):
    story_log.append(f"   ui_show_note {title}")


def ui_show_ending(title, body):
    story_log.append(f"   ui_show_ending {title}")


def task_spawn_spill(x, y):
    story_log.append("   task_spawn_spill")


def task_spawn_photo():
    story_log.append("   task_spawn_photo")


def npc_ray_glimpse(spot):
    story_log.append(f"   npc_ray_glimpse {spot}")


def npc_ray_customer():
    story_log.append("   npc_ray_customer")


def npc_spawn_gil():
    story_log.append("   npc_spawn_gil")


def npc_set_ray_mode(mode):
    story_log.append(f"   npc_set_ray_mode {mode}")


def npc_closing():
    story_log.append("   npc_closing")


def npc_clear():
    global npc_caught, npc_ray_calmed
    npc_caught = 0
    npc_ray_calmed = 0


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1,
            npc_queue_len=0, npc_count=0, flashlight_on=0)


with sprite("Test"):
    @when_flag_clicked
    def main():
        global dt, px, py, yaw, held, tiredness, pick_x, pick_y, pick_cell, frame, npc_caught, npc_ray_calmed, customers_hurt, story_skip_to_act
        global customers_hurt, customers_killed, obj_k, pick_obj, npc_gil_result, ui_retry_requested, dread
        obj_k = []
        customers_hurt = 0
        npc_caught = 0
        npc_ray_calmed = 0
        npc_gil_result = 0
        ui_retry_requested = 0
        customers_killed = 0
        held = ""
        tiredness = 20
        pick_obj = -1
        pick_cell = -1
        money_init()
        story_init()
        story_auto = 1
        dt = 0.6
        px = SPOT_START_X
        py = SPOT_START_Y
        yaw = 90
        shown = 0
        last_obj = ""
        frame = 0
        endings_seen = 0
        while True:
            frame += 1
            # scripted player
            if act == 2 and story_step == S_TRASH and story_t > 3:
                px = SPOT_DUMPSTER_X
                py = SPOT_DUMPSTER_Y - 0.4
            elif act == 2 and story_step == S_BACKIN:
                px = SPOT_EXIT_X
                py = SPOT_EXIT_Y - 1.5
            elif act == 3 and px > 10 and clock < 500:
                px = SPOT_CCTV_SEAT_X
                py = SPOT_CCTV_SEAT_Y
            if act == 3 and clock > 610:
                held = "photo"
            if frame == 30:
                # try to walk out the front door during the shift
                px = SPOT_FRONT_DOOR_X
                py = SPOT_FRONT_DOOR_Y - 2.0
            if frame == 40:
                # E on the front door cell
                pick_cell = math.floor(SPOT_FRONT_DOOR_Y / CELL) * MAP_W + math.floor(SPOT_FRONT_DOOR_X / CELL)
                print(f"interact front door -> {story_on_interact(-1, -1)}")
                pick_cell = -1
            if frame == 50:
                pick_x = NOTE_SPOT_X[0]
                pick_y = NOTE_SPOT_Y[0]
                px = NOTE_SPOT_X[0] - 1
                py = NOTE_SPOT_Y[0] + 0.5
                print(f"interact note (crosshair) -> {story_on_interact(-1, -1)}  spot 203 -> {story_on_interact(203, -1)}  radio 204 -> {story_on_interact(204, -1)}")
                pick_x = 0
                pick_y = 0
            if frame == 60:
                print(f"interact item 0 -> {story_on_interact(story_spot_kind[5], -1)}  radio -> {story_on_interact(story_spot_kind[4], -1)}")
                story_event("served", 150)
                story_event("drive_off", 2500)
                story_event("mess", 0)
                story_event("mess_clean", 0)
            story_update()
            wait(0)
            while shown < len(story_log):
                print(f"f{frame} {story_log[shown]}")
                shown += 1
            if objective != last_obj:
                last_obj = objective
                print(f"f{frame} {story_clock_text()} OBJECTIVE: {objective}")
            if frame % 200 == 0:
                print(f"f{frame} debug: {story_debug}")
            if act == 4 and story_t > 4:
                print(f"f{frame} done, ending {ending_id}")
                endings_seen += 1
                if endings_seen == 1:
                    story_retry()            # caught
                    print(f"retry -> {story_clock_text()} act {act}")
                    npc_caught = 1
                elif endings_seen == 2:
                    story_retry()            # Danny
                    npc_ray_calmed = 1
                elif endings_seen == 3:
                    story_retry()            # arrested
                    customers_hurt = 3
                    story_skip_to_act = 4
                elif endings_seen == 4:
                    story_retry()            # the last stop (dread 100)
                    customers_hurt = 0
                    dread = 100
                else:
                    stop_all()
