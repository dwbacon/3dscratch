"""LAST STOP: a night shift at a gas station on Route 9.

Build:  scratchpy build games/nightshift/game.py
Play:   scratchpy preview games/nightshift/game.py

Integration entry point (see DESIGN.md). Frame order:
ui_update -> player -> story -> npc -> tasks -> render -> ui_draw
"""

from world import *
from engine import *
from player import *
from font import *
from ui import *
from audio import *
from npc import *
from tasks import *
from story import *


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


with sprite("Game", costumes=[("canvas", "assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global dt, fps, hud
        engine_init()
        player_init()
        ui_init()
        story_init()
        npc_init()
        tasks_init()
        hide()
        reset_timer()
        last = timer()
        frames = 0
        fps_t = last
        while True:
            now = timer()
            dt = min(0.1, now - last)
            last = now
            ui_update()
            if game_state == "playing":
                player_update()
                story_update()
                npc_update()
                tasks_update()
            render_world()
            ui_draw()
            frames += 1
            if frames % 15 == 0:
                fps = round(15 / (now - fps_t))
                fps_t = now
                hud = f"{fps} fps   x {round(px, 1)}  y {round(py, 1)}   mouse to look, WASD to move"


with sprite("HUD", x=-232, y=-176):
    @when_flag_clicked
    def show_hud():
        # stand-in until the pen font UI lands (then this sprite is removed)
        set_effect("ghost", 100)
        go_to_front()
        wait(0.2)
        while True:
            say(of("hud", "Game"))
            wait(0.25)
