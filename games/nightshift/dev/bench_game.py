"""Whole-game frame cost in the playing state (renderer agent).

  bin/scratchpy bench games/nightshift/dev/bench_game.py --frames 90

Same frame loop as game.py, but it skips the menu and slowly turns the player around at
a few spots (store, counter, back room, alley) so the bench sees the real renderer load.
"""

from ..traffic_stubs import *
from ..anomaly_stubs import *
from ..jobs_stubs import *
from ..story_stubs import *
from ..world import *
from ..engine import *
from ..player import *
from ..font import *
from ..ui import *
from ..audio import *
from ..npc import *
from ..customers import *
from ..traffic import *
from ..tasks import *
from ..story import *
from ..money import *
from ..core import *
from ..anomaly import *

BG_X = [23.0, 38.5, 15.0, 12.0, 30.0]
BG_Y = [16.0, 23.0, 36.0, 44.0, 9.5]


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


with sprite("Game", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global dt, game_state, px, py, yaw
        ui_init()
        core_new_game()
        game_state = "playing"
        hide()
        f = 0
        while True:
            dt = 1 / 30
            s = (f // 18) % len(BG_X)
            px = BG_X[s] * CELL
            py = BG_Y[s] * CELL
            yaw = f * 20
            core_flow()
            ui_update()
            if game_state == "playing":
                player_update()
                story_update()
                npc_update()
                traffic_update()
                tasks_update()
                cust_update()
                anomaly_update()
                money_update()
                core_update()
            if game_state == "playing" or game_state == "paused":
                render_world()
                core_draw()
                money_draw()
                jobs_draw()
                anomaly_draw()
            ui_draw()
            f += 1
