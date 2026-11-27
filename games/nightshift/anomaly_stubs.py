"""Fallback stubs for functions ANOMALY calls in other agents' modules.

game.py imports this file FIRST, so the real definition in the owner's module (imported
later) always wins (the compiler keeps the last definition). Never import it late.
"""


def story_event(name, value):          # STORY
    pass


def director_can_spawn(cost):          # STORY
    return 1


def story_dread_death():               # STORY: ending 5
    pass


def cust_wrong_faces(variant):         # CUSTOMERS
    pass


def npc_spawn_double(obj):             # CUSTOMERS
    return -1
