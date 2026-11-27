"""CUSTOMERS test scene: the real game modules, a scripted clerk behind the counter.

  bin/scratchpy run games/nightshift/dev/test_customers.py --frames 4000 --png /tmp/cu.png --png-every 200

Spawns one customer of each personality in turn (walk-ins), the clerk rings each one up through
the checkout POV with cust_bot = 1 (E always progresses: slide, price, ID verdict, wall pick,
exact change), prints a line per visit and the stats at the end. TEST_SHOW = 0 renders the 3D
view + HUD every frame (for --png); 0 is headless-fast.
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

TEST_SHOW = 0
TEST_PRESS = 0.35
TEST_ORDER = [P_KAREN, P_ID, P_NORMAL, P_SCAM, P_KID, P_TRUCKER, P_NURSE, P_IDIOT, P_RUDE, P_OLD, P_DRUNK, P_THIEF]


with stage():
    declare(game_state="playing", set_sens=50, set_volume=80, set_music=70, set_subs=1, set_quality=1)


with sprite("Game", costumes=[("canvas", "assets/canvas.svg", 800, 600)], visible=False):
    def test_scenario():
        global t_sim, t_next, t_i, px, py, yaw, pitch, task_sim, clock, cust_bot, cust_auto, t_press, t_served
        cust_bot = 1
        cust_auto = 0
        clock = 330
        px = SPOT_CLERK_X
        py = SPOT_CLERK_Y
        yaw = 90
        pitch = -8
        t_sim += dt
        if t_sim > t_next and t_i < len(TEST_ORDER) and npc_count < 3:
            npc_spawn_pers(TEST_ORDER[t_i])
            print(f"[{round(t_sim)}s] spawn pers {TEST_ORDER[t_i]}")
            t_i += 1
            t_next = t_sim + 14
        task_sim = ""
        t_press -= dt
        if t_press <= 0:
            t_press = TEST_PRESS
            if cust_pov_on == 1 or cust_armed == 1:
                task_sim = "e"
                if cust_co_ph == CO_SCAN and cust_co_req >= 0 and cust_co_req_ok == 0 and cust_item_left() == 0:
                    if cust_co_view == 0:
                        task_sim = "space"
        if TEST_SHOW == 0 and math.floor(t_sim * 2) != math.floor((t_sim - dt) * 2):
            print(f"[{round(t_sim, 1)}s] pov {cust_pov_on} arm {cust_armed} ph {cust_co_ph} view {cust_co_view} items {len(co_it)} left {cust_item_left()} req {cust_co_req}/{cust_co_req_ok} msg {cust_co_msg} front {npc_front()} sim {task_sim} | {npc_debug}")
        if cust_stat_served != t_served:
            t_served = cust_stat_served
            print(f"[{round(t_sim)}s] served {cust_stat_served} cash {money_fmt(cash)} | {npc_debug}")

    @when_flag_clicked
    def main():
        global dt, t_sim, t_next, t_i, t_press, t_served, game_state
        ui_init()
        core_new_game()
        game_state = "playing"
        hide()
        t_sim = 0
        t_next = 1
        t_i = 0
        t_press = 0
        t_served = 0
        dt = 0.05
        while t_sim < 400:
            dt = 0.05
            test_scenario()
            player_update()
            npc_update()
            traffic_update()
            tasks_update()
            cust_update()
            money_update()
            if TEST_SHOW == 1:
                render_world()
                money_draw()
                ui_draw()
            if t_i >= len(TEST_ORDER) and npc_count == 0:
                break
        print("STATS " + cust_stats_line() + " cash " + money_fmt(cash))
        print(npc_debug)
