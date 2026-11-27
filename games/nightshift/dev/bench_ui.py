"""UI test bench: menus + HUD with fake values.
bin/scratchpy run games/nightshift/dev/test_ui.py --answer hud --frames 30 --full --png /tmp/ui.png
modes (--answer): menu, hud, note, checkout, ending, caught, tired, pause, settings, controls
"""
from ..font import *
from ..ui import *
from ..audio import *

BENCH_MODE = "menu"
BENCH_DRAW = 1


def fake_world():
    # stand-in for render_world: sky, wall, floor bands
    pen_clear()
    pen_set_size(200)
    pen_set_color(0x1A2230)
    go_to_xy(-340, 100)
    pen_down()
    set_x(340)
    pen_up()
    pen_set_color(0x3A3A34)
    go_to_xy(-340, -100)
    pen_down()
    set_x(340)
    pen_up()
    pen_set_color(0x7A6A50)
    pen_set_size(60)
    go_to_xy(-60, 10)
    pen_down()
    set_x(80)
    pen_up()


with stage():
    declare(game_state="menu", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


with sprite("Game", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global dt, game_state, prompt, objective, clock, subtitle, subtitle_t, subtitle_speaker
        global tiredness, health, ending_id, ui_debug_text
        hide()
        mode = BENCH_MODE
        dt = 1 / 30
        clock = 342
        health = 100
        tiredness = 10
        prompt = ""
        objective = ""
        subtitle = ""
        subtitle_t = 0
        ending_id = 1
        ui_init()
        if mode != "menu":
            game_state = "playing"
            objective = "Restock aisle two. The boxes are in the back room."
            prompt = "[E] Pick up mop"
            subtitle_speaker = "marla"
            subtitle = "If Ray comes around, don't give him anything. Just call me, okay?"
            subtitle_t = 5
            ui_debug_text = "30 fps  x 12.5 y 7.25"
            ui_notify("Done: clock_in")
            ui_notify("The mop is dry.")
        if mode == "note":
            ui_show_note("SCHEDULE - OCT", "Week of the 14th.\nMON  D. - CLOSE\nTUE  D. - CLOSE\nWED  Ray - OPEN, D. - CLOSE\nSomebody has circled Wednesday in red pen, over and over, until the paper tore.")
        if mode == "checkout":
            prompt = "[E] Scan item   [Q] Cancel"
            ui_show_checkout("Coffee, large   1.89\nBeef jerky   4.49\nPump 3 gas   20.00\nWiper fluid   5.99", "$32.37")
        if mode == "tired":
            tiredness = 95
            health = 20
        if mode == "ending":
            ui_show_ending("DAWN", "At six the rain stopped and the sky went gray over the pines.\nThe police found Ray asleep in the storm shed, holding an empty coffee cup.\nHe was taken to County. Marla closed the station for a week.\nYou never went back. Some nights you still check the locks twice.")
        if mode == "caught":
            ending_id = 3
            ui_show_ending("CAUGHT", "He didn't see you.\nHe saw the man who took his son, ten years ago, on a night just like this.\nRetry from 1:00 AM?")
        if mode == "pause":
            game_state = "paused"
        if mode == "settings":
            game_state = "settings"
        if mode == "controls":
            game_state = "menu"
            ui_page = "controls"
        while True:
            ui_update()
            if game_state == "playing" or game_state == "paused":
                fake_world()
            if BENCH_DRAW:
                ui_draw()
            if mode == "hurt" and ui_time > 0.5 and ui_time < 0.6:
                health = 60
