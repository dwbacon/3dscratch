"""Interaction and jobs (agent F). Stub."""

from world import *


def tasks_init():
    global held, prompt, tiredness, health, flashlight_on
    held = ""
    prompt = ""
    tiredness = 20
    health = 100
    flashlight_on = 0


def tasks_update():
    pass


def task_done(name):
    return 0
