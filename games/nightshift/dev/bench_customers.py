"""CUSTOMERS: frame cost of the checkout POV (whole frame, with or without the 3D view under it).

  bin/scratchpy bench games/nightshift/dev/bench_customers.py --frames 90
BENCH_RENDER = 1 also renders the 3D view below the POV (what game.py does unless it skips
render_world while cust_pov_on == 1).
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

BENCH_RENDER = 1


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


with sprite("Game", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        global dt, game_state, px, py, yaw, cust_bot
        ui_init()
        core_new_game()
        game_state = "playing"
        hide()
        px = SPOT_CLERK_X
        py = SPOT_CLERK_Y
        yaw = 90
        bc_o = npc_spawn_pers(P_TRUCKER)
        bc_n = npc_find(bc_o)
        obj_x[bc_o] = SPOT_QUEUE_X
        obj_y[bc_o] = SPOT_QUEUE_Y
        obj_hide[bc_o] = 0
        npc_join_queue(bc_n)
        npc_st[bc_n] = ST_QUEUE_WAIT
        cust_pov_open()
        dt = 0.033
        while True:
            npc_update()
            traffic_update()
            tasks_update()
            cust_update()
            if BENCH_RENDER == 1:
                render_world()
            ui_draw()
