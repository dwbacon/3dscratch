"""Fallback stubs for functions jobs.py calls in other agents' modules (JOBS).
game.py imports this FIRST, so the owner's real definition (imported later) wins: the compiler
keeps the last definition. jobs.py imports it too, for dev entry files that skip game.py.
Safe to delete once every real one exists everywhere.
"""


def director_can_spawn(cost):          # STORY: load budget
    return 1


def pump_shutoff_all():                # TRAFFIC
    pass


def cust_lotto_result(obj, ok):        # CUSTOMERS: scratch cards handed over
    pass
