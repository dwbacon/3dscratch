"""Customers and Ray (agent E). Stub."""

from world import *


def npc_init():
    global customers_hurt, customers_killed
    customers_hurt = 0
    customers_killed = 0


def npc_update():
    pass


def npc_hit(i, damage):
    pass


def npc_waiting_at_register():
    return -1


def npc_checkout_done(i):
    pass


def npc_schedule(kind, at_clock):
    pass
