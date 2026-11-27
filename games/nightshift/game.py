"""LAST STOP: a night shift at a gas station on Route 9.

Build:  scratchpy build games/nightshift/game.py
Play:   scratchpy preview games/nightshift/game.py

Integration entry point (see DESIGN.md). Frame order:
core_flow -> ui_update -> (playing) player -> story -> npc -> tasks -> core_update
-> render -> core_draw (labels) -> ui_draw
"""

from traffic_stubs import *       # round3: TRAFFIC (fallback stubs: must stay the first import)
from anomaly_stubs import *       # round3: ANOMALY (fallback stubs: must stay before world)
from jobs_stubs import *          # round3: JOBS (fallback stubs: keep before world)
from story_stubs import *         # round3: STORY (fallback stubs: keep before world)
from world import *
from engine import *
from player import *
from font import *
from ui import *
from audio import *
from npc import *
from customers import *         # round3: CUSTOMERS
from traffic import *             # round3: TRAFFIC
from tasks import *
from story import *
from money import *
from core import *
from anomaly import *             # round3: ANOMALY (keep last)


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


with sprite("Game", costumes=[("canvas", "assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global dt, fps
        hide()
        reset_timer()
        while load_done == 0:   # packed data decodes in the background (compiler loader)
            core_draw_loading(load_progress, timer())
            wait(0)
        ui_init()               # starts on the title menu
        core_new_game()         # build the world so the menu and the first frame are ready
        game_state = "menu"
        hide()
        reset_timer()
        last = timer()
        frames = 0
        fps_t = last
        while True:
            now = timer()
            dt = min(0.1, now - last)
            last = now
            core_flow()
            ui_update()
            if game_state == "playing":
                player_update()
                story_update()
                npc_update()
                traffic_update()        # round3: TRAFFIC
                tasks_update()
                cust_update()           # round3: CUSTOMERS (checkout POV prompts; after tasks)
                anomaly_update()        # round3: ANOMALY
                money_update()
                core_update()
            if game_state == "playing" or game_state == "paused":
                if cust_pov_on == 0:        # the checkout POV covers the whole screen
                    render_world()
                core_draw()
                money_draw()
                jobs_draw()             # round3: JOBS (task list, scratch card / breaker / drawer POVs)
                anomaly_draw()          # round3: ANOMALY (CCTV overlay, dread, blink)
            ui_draw()               # menus/settings/ending clear the pen layer themselves
            frames += 1
            if frames % 15 == 0:
                fps = round(15 / (now - fps_t))
                fps_t = now
                ui_debug_text = f"{fps} fps  x {round(px, 1)} y {round(py, 1)}" if game_state == "playing" else ""

