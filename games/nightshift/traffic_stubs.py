"""Fallback stubs for the functions traffic.py calls in other agents' modules (TRAFFIC).

game.py imports this file FIRST, so the real definition in any later module wins
(the compiler keeps the last definition of a function, with a warning). A -1 from
the cust_* hand-offs makes traffic run the car itself (self-serve driver), so the
game never waits on a missing module. Safe to delete once every real one exists.
"""


def cust_arrive_from_car(car_id, x, y):
    return -1


def cust_lost_driver(car_id, x, y):
    return -1


def cust_delivery_driver(x, y):
    return -1


def job_delivery_arrived():
    pass


def story_event(name, value):
    pass
