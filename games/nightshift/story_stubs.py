"""Fallback stubs for the functions story.py calls in other agents' modules (STORY).

game.py imports this file FIRST (next to traffic_stubs), so the real definition in the
owner's module (imported later) always wins: the compiler keeps the last definition.
Never import it after anomaly.py / jobs.py. Safe to delete once every real one exists.
"""


def anomaly_set_rate(per_min):        # ANOMALY: spawns per minute (gated by director_can_anomaly)
    pass


def anomaly_spawn(kind):              # ANOMALY: scripted spawn ("tutorial", "subtle", or a type name)
    pass


def anomaly_clear_all():              # ANOMALY: retry / new game
    pass


def ui_show_inspect(title, body, art_id):   # ui.py (STORY adds it; stub for old ui builds)
    ui_show_note(title, body)
