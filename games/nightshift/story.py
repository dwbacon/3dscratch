"""Director: clock, acts, events, endings (agent G). Stub."""

from world import *
from script_lines import *


def story_init():
    global clock, act, light_level, objective, ending_id
    clock = 180
    act = 1
    light_level = 0
    objective = "Clock in at the office"
    ending_id = 0


def story_update():
    global clock
    clock += dt / 2
