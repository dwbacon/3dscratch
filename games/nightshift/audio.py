"""Audio: sfx, music, ambience, narration (agent C).

API (call from any sprite; nothing here ever blocks the caller):
  sfx(name)                 one-shot from SFX_NAMES at full volume (unknown names are ignored;
                            "step_tile" picks step_tile1..3 at random)
  sfx_at(name, x, y)        one-shot attenuated by distance (m) from (px, py)
  play_line(line_id)        queue a script_lines line; sets subtitle / subtitle_t /
                            subtitle_speaker while it plays (ignored if already
                            playing or queued)
  stop_lines()              drop the queue, clear the subtitle, mute the current line
  line_busy()               1 while a line is playing or queued
  set_music(track)          "none", "menu", "shift", "tension", "night", "chase", "ending"
  ambience(name)            "none", "store" (+ a little rain), "rain", "blackout" (+ distant rain)
  audio_update()            no-op (the audio sprites run themselves); safe to call

Settings honoured: set_volume (master 0..100), set_music (0..100), set_subs (0/1).
Globals written here: subtitle, subtitle_t, subtitle_speaker, aud_line (current
line id or ""), aud_music, aud_amb, aud_q*, aud_lq, aud_cut.

The `sounds=[...]` lists between `# >>> sounds:` and `# <<< sounds` are rewritten
by make_audio.py; edit everything else by hand.
"""

import math
import random
from audio_index import *
from script_lines import LINES

# Subtitle data comes straight from script_lines (so new/edited lines show the
# right text even before make_audio.py is re-run); durations come from the
# generated index, else an estimate.
AUD_LINE_IDS = [l[0] for l in LINES]
AUD_LINE_SPK = [l[1] for l in LINES]
AUD_LINE_TEXT = [l[2] for l in LINES]
AUD_LINE_SECS = [LINE_SECONDS[LINE_IDS.index(l[0])] if l[0] in LINE_IDS else round(0.8 + len(l[2]) * 0.065, 2) for l in LINES]
AUD_SUB_MIN = 1.2          # a subtitle stays at least this long
AUD_LINE_GAP = 0.25        # silence between queued lines


with stage():
    declare(aud_q=[], aud_q2=[], aud_v2=[], aud_q3=[], aud_v3=[], aud_lq=[], aud_rr=0,
            aud_music="none", aud_amb="none", aud_line="", aud_cut=0,
            subtitle="", subtitle_t=0, subtitle_speaker="")


# ---------------------------------------------------------------------------
# API (compiled into the calling sprite)
# ---------------------------------------------------------------------------

def sfx(name):
    if name == "step_tile":
        name = "step_tile" + str(random.randint(1, 3))
    if len(aud_q) < 24 and name in SFX_NAMES:
        aud_q.append(name)
        broadcast("aud_sfx")


def sfx_at(name, x, y):
    global aud_rr
    if name == "step_tile":
        name = "step_tile" + str(random.randint(1, 3))
    d2 = (x - px) * (x - px) + (y - py) * (y - py)
    v = 100 / (1 + d2 / 9)
    if v < 3 or not (name in SFX_NAMES):
        return
    if aud_rr == 0:
        if len(aud_q2) < 24:
            aud_q2.append(name)
            aud_v2.append(v)
    else:
        if len(aud_q3) < 24:
            aud_q3.append(name)
            aud_v3.append(v)
    aud_rr = 1 - aud_rr
    broadcast("aud_sfx")


def play_line(line_id):
    if line_id == aud_line or line_id in aud_lq:
        return
    aud_lq.append(line_id)


def stop_lines():
    global aud_cut
    aud_lq.clear()
    aud_cut = 1


def line_busy():
    if aud_line != "" or len(aud_lq) > 0:
        return 1
    return 0


def set_music(track):
    global aud_music
    aud_music = track


def ambience(name):
    global aud_amb
    aud_amb = name


def audio_update():
    pass


# ---------------------------------------------------------------------------
# Looping beds (one sprite per music track / ambience; each owns its volume)
# ---------------------------------------------------------------------------

def aud_bed_target(name, kind):
    if kind == 0:
        if aud_music == name:
            return set_music * set_volume / 100 * 0.85
        return 0
    g = 0
    if name == "store":
        if aud_amb == "store":
            g = 55
    elif name == "rain":
        if aud_amb == "rain":
            g = 70
        elif aud_amb == "store":
            g = 18
        elif aud_amb == "blackout":
            g = 25
    elif name == "blackout":
        if aud_amb == "blackout":
            g = 75
    return g * set_volume / 100


@no_warp
def aud_bed(name, period, kind):
    """Forever: ramp this sprite's volume toward its target and keep the loop
    going by alternating the two sound entries (name, name_b) every `period`."""
    vol = 0
    playing = 0
    use_b = 0
    clk = 0
    next_t = 0
    up = 60
    if name == "chase":
        up = 250
    down = 45
    last = timer()
    set_volume(0)
    while True:
        now = timer()
        d = now - last
        last = now
        if d < 0 or d > 0.25:
            d = 0.03
        clk += d
        target = aud_bed_target(name, kind)
        if vol < target:
            vol = min(target, vol + d * up)
        elif vol > target:
            vol = max(target, vol - d * down)
        if target > 0 or vol > 0.5:
            if playing == 0 or clk >= next_t:
                if playing == 0:
                    use_b = 0
                if use_b == 1:
                    play_sound(name + "_b")
                else:
                    play_sound(name)
                use_b = 1 - use_b
                playing = 1
                next_t = clk + period - 0.017
        else:
            playing = 0
        set_volume(vol)


with sprite("Music_menu", visible=False, sounds=[
    # >>> sounds:music_menu
    ("menu", "assets/audio/music_menu.mp3"),
    ("menu_b", "assets/audio/music_menu.mp3"),
    # <<< sounds
]):
    @when_flag_clicked
    def aud_run_music_menu():
        aud_bed("menu", MUSIC_SECONDS[0], 0)


with sprite("Music_shift", visible=False, sounds=[
    # >>> sounds:music_shift
    ("shift", "assets/audio/music_shift.mp3"),
    ("shift_b", "assets/audio/music_shift.mp3"),
    # <<< sounds
]):
    @when_flag_clicked
    def aud_run_music_shift():
        aud_bed("shift", MUSIC_SECONDS[1], 0)


with sprite("Music_tension", visible=False, sounds=[
    # >>> sounds:music_tension
    ("tension", "assets/audio/music_tension.mp3"),
    ("tension_b", "assets/audio/music_tension.mp3"),
    # <<< sounds
]):
    @when_flag_clicked
    def aud_run_music_tension():
        aud_bed("tension", MUSIC_SECONDS[2], 0)


with sprite("Music_night", visible=False, sounds=[
    # >>> sounds:music_night
    ("night", "assets/audio/music_night.mp3"),
    ("night_b", "assets/audio/music_night.mp3"),
    # <<< sounds
]):
    @when_flag_clicked
    def aud_run_music_night():
        aud_bed("night", MUSIC_SECONDS[3], 0)


with sprite("Music_chase", visible=False, sounds=[
    # >>> sounds:music_chase
    ("chase", "assets/audio/music_chase.mp3"),
    ("chase_b", "assets/audio/music_chase.mp3"),
    # <<< sounds
]):
    @when_flag_clicked
    def aud_run_music_chase():
        aud_bed("chase", MUSIC_SECONDS[4], 0)


with sprite("Music_ending", visible=False, sounds=[
    # >>> sounds:music_ending
    ("ending", "assets/audio/music_ending.mp3"),
    ("ending_b", "assets/audio/music_ending.mp3"),
    # <<< sounds
]):
    @when_flag_clicked
    def aud_run_music_ending():
        aud_bed("ending", MUSIC_SECONDS[5], 0)


with sprite("Amb_store", visible=False, sounds=[
    # >>> sounds:amb_store
    ("store", "assets/audio/amb_store.wav"),
    ("store_b", "assets/audio/amb_store.wav"),
    # <<< sounds
]):
    @when_flag_clicked
    def aud_run_amb_store():
        aud_bed("store", AMB_SECONDS[0], 1)


with sprite("Amb_rain", visible=False, sounds=[
    # >>> sounds:amb_rain
    ("rain", "assets/audio/amb_rain.wav"),
    ("rain_b", "assets/audio/amb_rain.wav"),
    # <<< sounds
]):
    @when_flag_clicked
    def aud_run_amb_rain():
        aud_bed("rain", AMB_SECONDS[1], 1)


with sprite("Amb_blackout", visible=False, sounds=[
    # >>> sounds:amb_blackout
    ("blackout", "assets/audio/amb_blackout.wav"),
    ("blackout_b", "assets/audio/amb_blackout.wav"),
    # <<< sounds
]):
    @when_flag_clicked
    def aud_run_amb_blackout():
        aud_bed("blackout", AMB_SECONDS[2], 1)


# ---------------------------------------------------------------------------
# One-shots: Sfx plays sfx() at master volume; Sfx2/Sfx3 alternate sfx_at()
# requests so two positional sounds can have different volumes.
# ---------------------------------------------------------------------------

with sprite("Sfx", visible=False, sounds=[
    # >>> sounds:sfx
    ("step_tile1", "assets/audio/sfx_step_tile1.wav"),
    ("step_tile2", "assets/audio/sfx_step_tile2.wav"),
    ("step_tile3", "assets/audio/sfx_step_tile3.wav"),
    ("step_concrete", "assets/audio/sfx_step_concrete.wav"),
    ("step_carpet", "assets/audio/sfx_step_carpet.wav"),
    ("step_wet", "assets/audio/sfx_step_wet.wav"),
    ("door_chime", "assets/audio/sfx_door_chime.wav"),
    ("door_open", "assets/audio/sfx_door_open.wav"),
    ("door_close", "assets/audio/sfx_door_close.wav"),
    ("door_locked", "assets/audio/sfx_door_locked.wav"),
    ("register_beep", "assets/audio/sfx_register_beep.wav"),
    ("register_drawer", "assets/audio/sfx_register_drawer.wav"),
    ("scanner_beep", "assets/audio/sfx_scanner_beep.wav"),
    ("coffee_brew", "assets/audio/sfx_coffee_brew.wav"),
    ("pour", "assets/audio/sfx_pour.wav"),
    ("sip", "assets/audio/sfx_sip.wav"),
    ("mop_squish", "assets/audio/sfx_mop_squish.wav"),
    ("mop_slosh", "assets/audio/sfx_mop_slosh.wav"),
    ("bucket_fill", "assets/audio/sfx_bucket_fill.wav"),
    ("tap_water", "assets/audio/sfx_tap_water.wav"),
    ("box_pickup", "assets/audio/sfx_box_pickup.wav"),
    ("box_drop", "assets/audio/sfx_box_drop.wav"),
    ("shelf_place", "assets/audio/sfx_shelf_place.wav"),
    ("bag_rustle", "assets/audio/sfx_bag_rustle.wav"),
    ("dumpster_lid", "assets/audio/sfx_dumpster_lid.wav"),
    ("punch_hit", "assets/audio/sfx_punch_hit.wav"),
    ("hurt_grunt", "assets/audio/sfx_hurt_grunt.wav"),
    ("body_fall", "assets/audio/sfx_body_fall.wav"),
    ("phone_ring", "assets/audio/sfx_phone_ring.wav"),
    ("phone_pickup", "assets/audio/sfx_phone_pickup.wav"),
    ("breaker_clunk", "assets/audio/sfx_breaker_clunk.wav"),
    ("power_down", "assets/audio/sfx_power_down.wav"),
    ("power_up", "assets/audio/sfx_power_up.wav"),
    ("light_buzz_flicker", "assets/audio/sfx_light_buzz_flicker.wav"),
    ("glass_knock", "assets/audio/sfx_glass_knock.wav"),
    ("door_bang", "assets/audio/sfx_door_bang.wav"),
    ("heavy_step", "assets/audio/sfx_heavy_step.wav"),
    ("heartbeat", "assets/audio/sfx_heartbeat.wav"),
    ("breath_fast", "assets/audio/sfx_breath_fast.wav"),
    ("stinger_1", "assets/audio/sfx_stinger_1.wav"),
    ("stinger_2", "assets/audio/sfx_stinger_2.wav"),
    ("stinger_3", "assets/audio/sfx_stinger_3.wav"),
    ("car_arrive", "assets/audio/sfx_car_arrive.wav"),
    ("car_leave", "assets/audio/sfx_car_leave.wav"),
    ("pump_beep", "assets/audio/sfx_pump_beep.wav"),
    ("rain_hit_window", "assets/audio/sfx_rain_hit_window.wav"),
    ("ui_click", "assets/audio/sfx_ui_click.wav"),
    ("ui_hover", "assets/audio/sfx_ui_hover.wav"),
    ("notify", "assets/audio/sfx_notify.wav"),
    ("pickup", "assets/audio/sfx_pickup.wav"),
    ("drop", "assets/audio/sfx_drop.wav"),
    ("coffee_done", "assets/audio/sfx_coffee_done.wav"),
    ("mop_dip", "assets/audio/sfx_mop_dip.wav"),
    ("mop_stroke", "assets/audio/sfx_mop_stroke.wav"),
    ("door_lock", "assets/audio/sfx_door_lock.wav"),
    ("sign_flip", "assets/audio/sfx_sign_flip.wav"),
    ("punch_clock", "assets/audio/sfx_punch_clock.wav"),
    ("breaker", "assets/audio/sfx_breaker.wav"),
    ("flashlight_on", "assets/audio/sfx_flashlight_on.wav"),
    ("flashlight_off", "assets/audio/sfx_flashlight_off.wav"),
    ("cctv_on", "assets/audio/sfx_cctv_on.wav"),
    ("cctv_switch", "assets/audio/sfx_cctv_switch.wav"),
    ("swing", "assets/audio/sfx_swing.wav"),
    ("car_door", "assets/audio/sfx_car_door.wav"),
    ("clock_chime", "assets/audio/sfx_clock_chime.wav"),
    ("coins", "assets/audio/sfx_coins.wav"),
    ("counter_bang", "assets/audio/sfx_counter_bang.wav"),
    ("door_force", "assets/audio/sfx_door_force.wav"),
    ("door_rattle", "assets/audio/sfx_door_rattle.wav"),
    ("door_slam", "assets/audio/sfx_door_slam.wav"),
    ("flicker", "assets/audio/sfx_flicker.wav"),
    ("knock", "assets/audio/sfx_knock.wav"),
    ("phone_hangup", "assets/audio/sfx_phone_hangup.wav"),
    ("punch", "assets/audio/sfx_punch.wav"),
    ("radio_on", "assets/audio/sfx_radio_on.wav"),
    ("radio_off", "assets/audio/sfx_radio_off.wav"),
    ("spill", "assets/audio/sfx_spill.wav"),
    # <<< sounds
]):
    @when_receive("aud_sfx")
    def aud_sfx_main():
        set_volume(set_volume)
        while len(aud_q) > 0:
            play_sound(aud_q[0])
            del aud_q[0]


with sprite("Sfx2", visible=False, sounds=[
    # >>> sounds:sfx
    ("step_tile1", "assets/audio/sfx_step_tile1.wav"),
    ("step_tile2", "assets/audio/sfx_step_tile2.wav"),
    ("step_tile3", "assets/audio/sfx_step_tile3.wav"),
    ("step_concrete", "assets/audio/sfx_step_concrete.wav"),
    ("step_carpet", "assets/audio/sfx_step_carpet.wav"),
    ("step_wet", "assets/audio/sfx_step_wet.wav"),
    ("door_chime", "assets/audio/sfx_door_chime.wav"),
    ("door_open", "assets/audio/sfx_door_open.wav"),
    ("door_close", "assets/audio/sfx_door_close.wav"),
    ("door_locked", "assets/audio/sfx_door_locked.wav"),
    ("register_beep", "assets/audio/sfx_register_beep.wav"),
    ("register_drawer", "assets/audio/sfx_register_drawer.wav"),
    ("scanner_beep", "assets/audio/sfx_scanner_beep.wav"),
    ("coffee_brew", "assets/audio/sfx_coffee_brew.wav"),
    ("pour", "assets/audio/sfx_pour.wav"),
    ("sip", "assets/audio/sfx_sip.wav"),
    ("mop_squish", "assets/audio/sfx_mop_squish.wav"),
    ("mop_slosh", "assets/audio/sfx_mop_slosh.wav"),
    ("bucket_fill", "assets/audio/sfx_bucket_fill.wav"),
    ("tap_water", "assets/audio/sfx_tap_water.wav"),
    ("box_pickup", "assets/audio/sfx_box_pickup.wav"),
    ("box_drop", "assets/audio/sfx_box_drop.wav"),
    ("shelf_place", "assets/audio/sfx_shelf_place.wav"),
    ("bag_rustle", "assets/audio/sfx_bag_rustle.wav"),
    ("dumpster_lid", "assets/audio/sfx_dumpster_lid.wav"),
    ("punch_hit", "assets/audio/sfx_punch_hit.wav"),
    ("hurt_grunt", "assets/audio/sfx_hurt_grunt.wav"),
    ("body_fall", "assets/audio/sfx_body_fall.wav"),
    ("phone_ring", "assets/audio/sfx_phone_ring.wav"),
    ("phone_pickup", "assets/audio/sfx_phone_pickup.wav"),
    ("breaker_clunk", "assets/audio/sfx_breaker_clunk.wav"),
    ("power_down", "assets/audio/sfx_power_down.wav"),
    ("power_up", "assets/audio/sfx_power_up.wav"),
    ("light_buzz_flicker", "assets/audio/sfx_light_buzz_flicker.wav"),
    ("glass_knock", "assets/audio/sfx_glass_knock.wav"),
    ("door_bang", "assets/audio/sfx_door_bang.wav"),
    ("heavy_step", "assets/audio/sfx_heavy_step.wav"),
    ("heartbeat", "assets/audio/sfx_heartbeat.wav"),
    ("breath_fast", "assets/audio/sfx_breath_fast.wav"),
    ("stinger_1", "assets/audio/sfx_stinger_1.wav"),
    ("stinger_2", "assets/audio/sfx_stinger_2.wav"),
    ("stinger_3", "assets/audio/sfx_stinger_3.wav"),
    ("car_arrive", "assets/audio/sfx_car_arrive.wav"),
    ("car_leave", "assets/audio/sfx_car_leave.wav"),
    ("pump_beep", "assets/audio/sfx_pump_beep.wav"),
    ("rain_hit_window", "assets/audio/sfx_rain_hit_window.wav"),
    ("ui_click", "assets/audio/sfx_ui_click.wav"),
    ("ui_hover", "assets/audio/sfx_ui_hover.wav"),
    ("notify", "assets/audio/sfx_notify.wav"),
    ("pickup", "assets/audio/sfx_pickup.wav"),
    ("drop", "assets/audio/sfx_drop.wav"),
    ("coffee_done", "assets/audio/sfx_coffee_done.wav"),
    ("mop_dip", "assets/audio/sfx_mop_dip.wav"),
    ("mop_stroke", "assets/audio/sfx_mop_stroke.wav"),
    ("door_lock", "assets/audio/sfx_door_lock.wav"),
    ("sign_flip", "assets/audio/sfx_sign_flip.wav"),
    ("punch_clock", "assets/audio/sfx_punch_clock.wav"),
    ("breaker", "assets/audio/sfx_breaker.wav"),
    ("flashlight_on", "assets/audio/sfx_flashlight_on.wav"),
    ("flashlight_off", "assets/audio/sfx_flashlight_off.wav"),
    ("cctv_on", "assets/audio/sfx_cctv_on.wav"),
    ("cctv_switch", "assets/audio/sfx_cctv_switch.wav"),
    ("swing", "assets/audio/sfx_swing.wav"),
    ("car_door", "assets/audio/sfx_car_door.wav"),
    ("clock_chime", "assets/audio/sfx_clock_chime.wav"),
    ("coins", "assets/audio/sfx_coins.wav"),
    ("counter_bang", "assets/audio/sfx_counter_bang.wav"),
    ("door_force", "assets/audio/sfx_door_force.wav"),
    ("door_rattle", "assets/audio/sfx_door_rattle.wav"),
    ("door_slam", "assets/audio/sfx_door_slam.wav"),
    ("flicker", "assets/audio/sfx_flicker.wav"),
    ("knock", "assets/audio/sfx_knock.wav"),
    ("phone_hangup", "assets/audio/sfx_phone_hangup.wav"),
    ("punch", "assets/audio/sfx_punch.wav"),
    ("radio_on", "assets/audio/sfx_radio_on.wav"),
    ("radio_off", "assets/audio/sfx_radio_off.wav"),
    ("spill", "assets/audio/sfx_spill.wav"),
    # <<< sounds
]):
    @when_receive("aud_sfx")
    def aud_sfx_pos2():
        while len(aud_q2) > 0:
            set_volume(set_volume * aud_v2[0] / 100)
            play_sound(aud_q2[0])
            del aud_q2[0]
            del aud_v2[0]


with sprite("Sfx3", visible=False, sounds=[
    # >>> sounds:sfx
    ("step_tile1", "assets/audio/sfx_step_tile1.wav"),
    ("step_tile2", "assets/audio/sfx_step_tile2.wav"),
    ("step_tile3", "assets/audio/sfx_step_tile3.wav"),
    ("step_concrete", "assets/audio/sfx_step_concrete.wav"),
    ("step_carpet", "assets/audio/sfx_step_carpet.wav"),
    ("step_wet", "assets/audio/sfx_step_wet.wav"),
    ("door_chime", "assets/audio/sfx_door_chime.wav"),
    ("door_open", "assets/audio/sfx_door_open.wav"),
    ("door_close", "assets/audio/sfx_door_close.wav"),
    ("door_locked", "assets/audio/sfx_door_locked.wav"),
    ("register_beep", "assets/audio/sfx_register_beep.wav"),
    ("register_drawer", "assets/audio/sfx_register_drawer.wav"),
    ("scanner_beep", "assets/audio/sfx_scanner_beep.wav"),
    ("coffee_brew", "assets/audio/sfx_coffee_brew.wav"),
    ("pour", "assets/audio/sfx_pour.wav"),
    ("sip", "assets/audio/sfx_sip.wav"),
    ("mop_squish", "assets/audio/sfx_mop_squish.wav"),
    ("mop_slosh", "assets/audio/sfx_mop_slosh.wav"),
    ("bucket_fill", "assets/audio/sfx_bucket_fill.wav"),
    ("tap_water", "assets/audio/sfx_tap_water.wav"),
    ("box_pickup", "assets/audio/sfx_box_pickup.wav"),
    ("box_drop", "assets/audio/sfx_box_drop.wav"),
    ("shelf_place", "assets/audio/sfx_shelf_place.wav"),
    ("bag_rustle", "assets/audio/sfx_bag_rustle.wav"),
    ("dumpster_lid", "assets/audio/sfx_dumpster_lid.wav"),
    ("punch_hit", "assets/audio/sfx_punch_hit.wav"),
    ("hurt_grunt", "assets/audio/sfx_hurt_grunt.wav"),
    ("body_fall", "assets/audio/sfx_body_fall.wav"),
    ("phone_ring", "assets/audio/sfx_phone_ring.wav"),
    ("phone_pickup", "assets/audio/sfx_phone_pickup.wav"),
    ("breaker_clunk", "assets/audio/sfx_breaker_clunk.wav"),
    ("power_down", "assets/audio/sfx_power_down.wav"),
    ("power_up", "assets/audio/sfx_power_up.wav"),
    ("light_buzz_flicker", "assets/audio/sfx_light_buzz_flicker.wav"),
    ("glass_knock", "assets/audio/sfx_glass_knock.wav"),
    ("door_bang", "assets/audio/sfx_door_bang.wav"),
    ("heavy_step", "assets/audio/sfx_heavy_step.wav"),
    ("heartbeat", "assets/audio/sfx_heartbeat.wav"),
    ("breath_fast", "assets/audio/sfx_breath_fast.wav"),
    ("stinger_1", "assets/audio/sfx_stinger_1.wav"),
    ("stinger_2", "assets/audio/sfx_stinger_2.wav"),
    ("stinger_3", "assets/audio/sfx_stinger_3.wav"),
    ("car_arrive", "assets/audio/sfx_car_arrive.wav"),
    ("car_leave", "assets/audio/sfx_car_leave.wav"),
    ("pump_beep", "assets/audio/sfx_pump_beep.wav"),
    ("rain_hit_window", "assets/audio/sfx_rain_hit_window.wav"),
    ("ui_click", "assets/audio/sfx_ui_click.wav"),
    ("ui_hover", "assets/audio/sfx_ui_hover.wav"),
    ("notify", "assets/audio/sfx_notify.wav"),
    ("pickup", "assets/audio/sfx_pickup.wav"),
    ("drop", "assets/audio/sfx_drop.wav"),
    ("coffee_done", "assets/audio/sfx_coffee_done.wav"),
    ("mop_dip", "assets/audio/sfx_mop_dip.wav"),
    ("mop_stroke", "assets/audio/sfx_mop_stroke.wav"),
    ("door_lock", "assets/audio/sfx_door_lock.wav"),
    ("sign_flip", "assets/audio/sfx_sign_flip.wav"),
    ("punch_clock", "assets/audio/sfx_punch_clock.wav"),
    ("breaker", "assets/audio/sfx_breaker.wav"),
    ("flashlight_on", "assets/audio/sfx_flashlight_on.wav"),
    ("flashlight_off", "assets/audio/sfx_flashlight_off.wav"),
    ("cctv_on", "assets/audio/sfx_cctv_on.wav"),
    ("cctv_switch", "assets/audio/sfx_cctv_switch.wav"),
    ("swing", "assets/audio/sfx_swing.wav"),
    ("car_door", "assets/audio/sfx_car_door.wav"),
    ("clock_chime", "assets/audio/sfx_clock_chime.wav"),
    ("coins", "assets/audio/sfx_coins.wav"),
    ("counter_bang", "assets/audio/sfx_counter_bang.wav"),
    ("door_force", "assets/audio/sfx_door_force.wav"),
    ("door_rattle", "assets/audio/sfx_door_rattle.wav"),
    ("door_slam", "assets/audio/sfx_door_slam.wav"),
    ("flicker", "assets/audio/sfx_flicker.wav"),
    ("knock", "assets/audio/sfx_knock.wav"),
    ("phone_hangup", "assets/audio/sfx_phone_hangup.wav"),
    ("punch", "assets/audio/sfx_punch.wav"),
    ("radio_on", "assets/audio/sfx_radio_on.wav"),
    ("radio_off", "assets/audio/sfx_radio_off.wav"),
    ("spill", "assets/audio/sfx_spill.wav"),
    # <<< sounds
]):
    @when_receive("aud_sfx")
    def aud_sfx_pos3():
        while len(aud_q3) > 0:
            set_volume(set_volume * aud_v3[0] / 100)
            play_sound(aud_q3[0])
            del aud_q3[0]
            del aud_v3[0]


# ---------------------------------------------------------------------------
# Voice: plays queued lines one at a time and drives the subtitle globals.
# ---------------------------------------------------------------------------

with sprite("Voice", visible=False, sounds=[
    # >>> sounds:voice
    ("line_sam_intro_1", "assets/audio/line_sam_intro_1.mp3"),
    ("line_sam_intro_2", "assets/audio/line_sam_intro_2.mp3"),
    ("line_sam_intro_3", "assets/audio/line_sam_intro_3.mp3"),
    ("line_tut_clock_in", "assets/audio/line_tut_clock_in.mp3"),
    ("line_tut_clock_in_2", "assets/audio/line_tut_clock_in_2.mp3"),
    ("line_tut_phone", "assets/audio/line_tut_phone.mp3"),
    ("line_tut_coffee", "assets/audio/line_tut_coffee.mp3"),
    ("line_tut_coffee_2", "assets/audio/line_tut_coffee_2.mp3"),
    ("line_tut_register", "assets/audio/line_tut_register.mp3"),
    ("line_tut_register_2", "assets/audio/line_tut_register_2.mp3"),
    ("line_tut_restock", "assets/audio/line_tut_restock.mp3"),
    ("line_tut_restock_2", "assets/audio/line_tut_restock_2.mp3"),
    ("line_tut_mop", "assets/audio/line_tut_mop.mp3"),
    ("line_tut_mop_2", "assets/audio/line_tut_mop_2.mp3"),
    ("line_tut_lock", "assets/audio/line_tut_lock.mp3"),
    ("line_tut_trash", "assets/audio/line_tut_trash.mp3"),
    ("line_tut_trash_2", "assets/audio/line_tut_trash_2.mp3"),
    ("line_tut_breaker", "assets/audio/line_tut_breaker.mp3"),
    ("line_tut_flashlight", "assets/audio/line_tut_flashlight.mp3"),
    ("line_tut_cctv", "assets/audio/line_tut_cctv.mp3"),
    ("line_sam_clocked_in", "assets/audio/line_sam_clocked_in.mp3"),
    ("line_sam_coffee_1", "assets/audio/line_sam_coffee_1.mp3"),
    ("line_sam_coffee_2", "assets/audio/line_sam_coffee_2.mp3"),
    ("line_sam_coffee_3", "assets/audio/line_sam_coffee_3.mp3"),
    ("line_sam_checkout_1", "assets/audio/line_sam_checkout_1.mp3"),
    ("line_sam_checkout_2", "assets/audio/line_sam_checkout_2.mp3"),
    ("line_sam_checkout_done", "assets/audio/line_sam_checkout_done.mp3"),
    ("line_sam_restock_done", "assets/audio/line_sam_restock_done.mp3"),
    ("line_sam_spill", "assets/audio/line_sam_spill.mp3"),
    ("line_sam_mop_done", "assets/audio/line_sam_mop_done.mp3"),
    ("line_sam_locked", "assets/audio/line_sam_locked.mp3"),
    ("line_sam_drawer", "assets/audio/line_sam_drawer.mp3"),
    ("line_sam_trash_out", "assets/audio/line_sam_trash_out.mp3"),
    ("line_sam_dumpster_1", "assets/audio/line_sam_dumpster_1.mp3"),
    ("line_sam_dumpster_2", "assets/audio/line_sam_dumpster_2.mp3"),
    ("line_sam_dumpster_3", "assets/audio/line_sam_dumpster_3.mp3"),
    ("line_sam_trash_done", "assets/audio/line_sam_trash_done.mp3"),
    ("line_sam_act2_end", "assets/audio/line_sam_act2_end.mp3"),
    ("line_sam_tired_1", "assets/audio/line_sam_tired_1.mp3"),
    ("line_sam_tired_2", "assets/audio/line_sam_tired_2.mp3"),
    ("line_sam_tired_3", "assets/audio/line_sam_tired_3.mp3"),
    ("line_shift_not_over", "assets/audio/line_shift_not_over.mp3"),
    ("line_shift_not_over_2", "assets/audio/line_shift_not_over_2.mp3"),
    ("line_shift_not_over_3", "assets/audio/line_shift_not_over_3.mp3"),
    ("line_shift_not_over_4", "assets/audio/line_shift_not_over_4.mp3"),
    ("line_shift_not_over_5", "assets/audio/line_shift_not_over_5.mp3"),
    ("line_sam_not_alley", "assets/audio/line_sam_not_alley.mp3"),
    ("line_sam_door_locked_1", "assets/audio/line_sam_door_locked_1.mp3"),
    ("line_sam_door_locked_2", "assets/audio/line_sam_door_locked_2.mp3"),
    ("line_sam_door_locked_3", "assets/audio/line_sam_door_locked_3.mp3"),
    ("line_sam_glimpse_pump", "assets/audio/line_sam_glimpse_pump.mp3"),
    ("line_sam_glimpse_pump_2", "assets/audio/line_sam_glimpse_pump_2.mp3"),
    ("line_sam_glimpse_window", "assets/audio/line_sam_glimpse_window.mp3"),
    ("line_sam_glimpse_cctv", "assets/audio/line_sam_glimpse_cctv.mp3"),
    ("line_sam_restroom_1", "assets/audio/line_sam_restroom_1.mp3"),
    ("line_sam_restroom_2", "assets/audio/line_sam_restroom_2.mp3"),
    ("line_sam_restroom_3", "assets/audio/line_sam_restroom_3.mp3"),
    ("line_sam_knock", "assets/audio/line_sam_knock.mp3"),
    ("line_sam_flicker", "assets/audio/line_sam_flicker.mp3"),
    ("line_sam_after_ray", "assets/audio/line_sam_after_ray.mp3"),
    ("line_sam_after_ray_2", "assets/audio/line_sam_after_ray_2.mp3"),
    ("line_sam_note_read", "assets/audio/line_sam_note_read.mp3"),
    ("line_sam_after_gil", "assets/audio/line_sam_after_gil.mp3"),
    ("line_sam_after_gil_bad", "assets/audio/line_sam_after_gil_bad.mp3"),
    ("line_sam_idle_1", "assets/audio/line_sam_idle_1.mp3"),
    ("line_sam_idle_2", "assets/audio/line_sam_idle_2.mp3"),
    ("line_sam_idle_3", "assets/audio/line_sam_idle_3.mp3"),
    ("line_sam_idle_4", "assets/audio/line_sam_idle_4.mp3"),
    ("line_sam_idle_5", "assets/audio/line_sam_idle_5.mp3"),
    ("line_sam_idle_6", "assets/audio/line_sam_idle_6.mp3"),
    ("line_sam_power_out", "assets/audio/line_sam_power_out.mp3"),
    ("line_sam_power_out_2", "assets/audio/line_sam_power_out_2.mp3"),
    ("line_sam_power_back", "assets/audio/line_sam_power_back.mp3"),
    ("line_sam_power_again", "assets/audio/line_sam_power_again.mp3"),
    ("line_sam_someone_inside", "assets/audio/line_sam_someone_inside.mp3"),
    ("line_sam_hide", "assets/audio/line_sam_hide.mp3"),
    ("line_sam_hide_2", "assets/audio/line_sam_hide_2.mp3"),
    ("line_sam_photo_find", "assets/audio/line_sam_photo_find.mp3"),
    ("line_sam_photo_name", "assets/audio/line_sam_photo_name.mp3"),
    ("line_sam_photo_think", "assets/audio/line_sam_photo_think.mp3"),
    ("line_sam_three", "assets/audio/line_sam_three.mp3"),
    ("line_sam_four", "assets/audio/line_sam_four.mp3"),
    ("line_sam_five", "assets/audio/line_sam_five.mp3"),
    ("line_sam_dawn", "assets/audio/line_sam_dawn.mp3"),
    ("line_sam_night_1", "assets/audio/line_sam_night_1.mp3"),
    ("line_sam_night_2", "assets/audio/line_sam_night_2.mp3"),
    ("line_sam_night_3", "assets/audio/line_sam_night_3.mp3"),
    ("line_sam_night_4", "assets/audio/line_sam_night_4.mp3"),
    ("line_marla_intro_1", "assets/audio/line_marla_intro_1.mp3"),
    ("line_marla_intro_2", "assets/audio/line_marla_intro_2.mp3"),
    ("line_marla_intro_3", "assets/audio/line_marla_intro_3.mp3"),
    ("line_marla_intro_4", "assets/audio/line_marla_intro_4.mp3"),
    ("line_marla_intro_5", "assets/audio/line_marla_intro_5.mp3"),
    ("line_marla_intro_6", "assets/audio/line_marla_intro_6.mp3"),
    ("line_marla_intro_7", "assets/audio/line_marla_intro_7.mp3"),
    ("line_marla_mid_1", "assets/audio/line_marla_mid_1.mp3"),
    ("line_marla_mid_2", "assets/audio/line_marla_mid_2.mp3"),
    ("line_marla_mid_3", "assets/audio/line_marla_mid_3.mp3"),
    ("line_marla_mid_4", "assets/audio/line_marla_mid_4.mp3"),
    ("line_marla_mid_5", "assets/audio/line_marla_mid_5.mp3"),
    ("line_marla_mid_6", "assets/audio/line_marla_mid_6.mp3"),
    ("line_marla_mid_7", "assets/audio/line_marla_mid_7.mp3"),
    ("line_marla_mid_8", "assets/audio/line_marla_mid_8.mp3"),
    ("line_marla_late_1", "assets/audio/line_marla_late_1.mp3"),
    ("line_marla_late_2", "assets/audio/line_marla_late_2.mp3"),
    ("line_marla_late_3", "assets/audio/line_marla_late_3.mp3"),
    ("line_marla_late_4", "assets/audio/line_marla_late_4.mp3"),
    ("line_marla_late_5", "assets/audio/line_marla_late_5.mp3"),
    ("line_marla_late_6", "assets/audio/line_marla_late_6.mp3"),
    ("line_marla_late_7", "assets/audio/line_marla_late_7.mp3"),
    ("line_marla_late_8", "assets/audio/line_marla_late_8.mp3"),
    ("line_marla_vm_1", "assets/audio/line_marla_vm_1.mp3"),
    ("line_marla_vm_2", "assets/audio/line_marla_vm_2.mp3"),
    ("line_marla_vm_3", "assets/audio/line_marla_vm_3.mp3"),
    ("line_marla_vm_4", "assets/audio/line_marla_vm_4.mp3"),
    ("line_marla_vm_5", "assets/audio/line_marla_vm_5.mp3"),
    ("line_marla_vm_6", "assets/audio/line_marla_vm_6.mp3"),
    ("line_marla_vm_7", "assets/audio/line_marla_vm_7.mp3"),
    ("line_ray_coins", "assets/audio/line_ray_coins.mp3"),
    ("line_ray_counting", "assets/audio/line_ray_counting.mp3"),
    ("line_ray_not_danny", "assets/audio/line_ray_not_danny.mp3"),
    ("line_ray_act1_2", "assets/audio/line_ray_act1_2.mp3"),
    ("line_ray_act1_3", "assets/audio/line_ray_act1_3.mp3"),
    ("line_ray_glimpse_1", "assets/audio/line_ray_glimpse_1.mp3"),
    ("line_ray_stalk_1", "assets/audio/line_ray_stalk_1.mp3"),
    ("line_ray_stalk_2", "assets/audio/line_ray_stalk_2.mp3"),
    ("line_ray_stalk_3", "assets/audio/line_ray_stalk_3.mp3"),
    ("line_ray_stalk_4", "assets/audio/line_ray_stalk_4.mp3"),
    ("line_ray_stalk_5", "assets/audio/line_ray_stalk_5.mp3"),
    ("line_ray_stalk_6", "assets/audio/line_ray_stalk_6.mp3"),
    ("line_ray_hunt_1", "assets/audio/line_ray_hunt_1.mp3"),
    ("line_ray_hunt_2", "assets/audio/line_ray_hunt_2.mp3"),
    ("line_ray_hunt_3", "assets/audio/line_ray_hunt_3.mp3"),
    ("line_ray_hunt_4", "assets/audio/line_ray_hunt_4.mp3"),
    ("line_ray_hunt_5", "assets/audio/line_ray_hunt_5.mp3"),
    ("line_ray_hunt_6", "assets/audio/line_ray_hunt_6.mp3"),
    ("line_ray_search_1", "assets/audio/line_ray_search_1.mp3"),
    ("line_ray_search_2", "assets/audio/line_ray_search_2.mp3"),
    ("line_ray_search_3", "assets/audio/line_ray_search_3.mp3"),
    ("line_ray_search_4", "assets/audio/line_ray_search_4.mp3"),
    ("line_ray_door", "assets/audio/line_ray_door.mp3"),
    ("line_ray_breaker", "assets/audio/line_ray_breaker.mp3"),
    ("line_ray_photo_1", "assets/audio/line_ray_photo_1.mp3"),
    ("line_ray_photo_2", "assets/audio/line_ray_photo_2.mp3"),
    ("line_ray_photo_3", "assets/audio/line_ray_photo_3.mp3"),
    ("line_ray_photo_4", "assets/audio/line_ray_photo_4.mp3"),
    ("line_ray_photo_5", "assets/audio/line_ray_photo_5.mp3"),
    ("line_ray_photo_6", "assets/audio/line_ray_photo_6.mp3"),
    ("line_ray_photo_7", "assets/audio/line_ray_photo_7.mp3"),
    ("line_ray_caught_1", "assets/audio/line_ray_caught_1.mp3"),
    ("line_ray_caught_2", "assets/audio/line_ray_caught_2.mp3"),
    ("line_cust_greet_1", "assets/audio/line_cust_greet_1.mp3"),
    ("line_cust_greet_2", "assets/audio/line_cust_greet_2.mp3"),
    ("line_cust_greet_3", "assets/audio/line_cust_greet_3.mp3"),
    ("line_cust_greet_4", "assets/audio/line_cust_greet_4.mp3"),
    ("line_cust_greet_5", "assets/audio/line_cust_greet_5.mp3"),
    ("line_cust_greet_6", "assets/audio/line_cust_greet_6.mp3"),
    ("line_cust_wait_1", "assets/audio/line_cust_wait_1.mp3"),
    ("line_cust_wait_2", "assets/audio/line_cust_wait_2.mp3"),
    ("line_cust_wait_3", "assets/audio/line_cust_wait_3.mp3"),
    ("line_cust_wait_4", "assets/audio/line_cust_wait_4.mp3"),
    ("line_cust_wait_5", "assets/audio/line_cust_wait_5.mp3"),
    ("line_cust_wait_6", "assets/audio/line_cust_wait_6.mp3"),
    ("line_cust_bye_1", "assets/audio/line_cust_bye_1.mp3"),
    ("line_cust_bye_2", "assets/audio/line_cust_bye_2.mp3"),
    ("line_cust_bye_3", "assets/audio/line_cust_bye_3.mp3"),
    ("line_cust_bye_4", "assets/audio/line_cust_bye_4.mp3"),
    ("line_cust_scared_1", "assets/audio/line_cust_scared_1.mp3"),
    ("line_cust_scared_2", "assets/audio/line_cust_scared_2.mp3"),
    ("line_cust_scared_3", "assets/audio/line_cust_scared_3.mp3"),
    ("line_cust_scared_4", "assets/audio/line_cust_scared_4.mp3"),
    ("line_cust_scared_5", "assets/audio/line_cust_scared_5.mp3"),
    ("line_cust_hit_1", "assets/audio/line_cust_hit_1.mp3"),
    ("line_cust_hit_2", "assets/audio/line_cust_hit_2.mp3"),
    ("line_cust_hit_3", "assets/audio/line_cust_hit_3.mp3"),
    ("line_cust_hit_4", "assets/audio/line_cust_hit_4.mp3"),
    ("line_cust_hit_5", "assets/audio/line_cust_hit_5.mp3"),
    ("line_cust_spill", "assets/audio/line_cust_spill.mp3"),
    ("line_cust_creek", "assets/audio/line_cust_creek.mp3"),
    ("line_cust_old_man", "assets/audio/line_cust_old_man.mp3"),
    ("line_cust_restroom", "assets/audio/line_cust_restroom.mp3"),
    ("line_gil_order", "assets/audio/line_gil_order.mp3"),
    ("line_gil_panic_1", "assets/audio/line_gil_panic_1.mp3"),
    ("line_gil_panic_2", "assets/audio/line_gil_panic_2.mp3"),
    ("line_gil_panic_3", "assets/audio/line_gil_panic_3.mp3"),
    ("line_gil_panic_4", "assets/audio/line_gil_panic_4.mp3"),
    ("line_gil_panic_5", "assets/audio/line_gil_panic_5.mp3"),
    ("line_gil_panic_6", "assets/audio/line_gil_panic_6.mp3"),
    ("line_gil_sam_calm_1", "assets/audio/line_gil_sam_calm_1.mp3"),
    ("line_gil_sam_calm_2", "assets/audio/line_gil_sam_calm_2.mp3"),
    ("line_gil_sam_calm_3", "assets/audio/line_gil_sam_calm_3.mp3"),
    ("line_gil_calm_1", "assets/audio/line_gil_calm_1.mp3"),
    ("line_gil_calm_2", "assets/audio/line_gil_calm_2.mp3"),
    ("line_gil_calm_3", "assets/audio/line_gil_calm_3.mp3"),
    ("line_gil_calm_4", "assets/audio/line_gil_calm_4.mp3"),
    ("line_gil_thanks", "assets/audio/line_gil_thanks.mp3"),
    ("line_gil_sam_out", "assets/audio/line_gil_sam_out.mp3"),
    ("line_gil_out_1", "assets/audio/line_gil_out_1.mp3"),
    ("line_gil_out_2", "assets/audio/line_gil_out_2.mp3"),
    ("line_gil_hit", "assets/audio/line_gil_hit.mp3"),
    ("line_cop_coffee_1", "assets/audio/line_cop_coffee_1.mp3"),
    ("line_cop_coffee_2", "assets/audio/line_cop_coffee_2.mp3"),
    ("line_cop_coffee_3", "assets/audio/line_cop_coffee_3.mp3"),
    ("line_cop_dawn_1", "assets/audio/line_cop_dawn_1.mp3"),
    ("line_cop_dawn_2", "assets/audio/line_cop_dawn_2.mp3"),
    ("line_cop_arrest_1", "assets/audio/line_cop_arrest_1.mp3"),
    ("line_cop_arrest_2", "assets/audio/line_cop_arrest_2.mp3"),
    ("line_radio_weather_1", "assets/audio/line_radio_weather_1.mp3"),
    ("line_radio_weather_2", "assets/audio/line_radio_weather_2.mp3"),
    ("line_radio_weather_3", "assets/audio/line_radio_weather_3.mp3"),
    ("line_radio_song_1", "assets/audio/line_radio_song_1.mp3"),
    ("line_radio_song_2", "assets/audio/line_radio_song_2.mp3"),
    ("line_radio_news_1", "assets/audio/line_radio_news_1.mp3"),
    ("line_radio_news_2", "assets/audio/line_radio_news_2.mp3"),
    ("line_radio_late_1", "assets/audio/line_radio_late_1.mp3"),
    ("line_radio_late_2", "assets/audio/line_radio_late_2.mp3"),
    ("line_radio_static", "assets/audio/line_radio_static.mp3"),
    ("line_end_dawn_1", "assets/audio/line_end_dawn_1.mp3"),
    ("line_end_dawn_2", "assets/audio/line_end_dawn_2.mp3"),
    ("line_end_dawn_3", "assets/audio/line_end_dawn_3.mp3"),
    ("line_end_danny_1", "assets/audio/line_end_danny_1.mp3"),
    ("line_end_danny_2", "assets/audio/line_end_danny_2.mp3"),
    ("line_end_danny_3", "assets/audio/line_end_danny_3.mp3"),
    ("line_end_caught_1", "assets/audio/line_end_caught_1.mp3"),
    ("line_end_arrest_1", "assets/audio/line_end_arrest_1.mp3"),
    ("line_end_arrest_2", "assets/audio/line_end_arrest_2.mp3"),
    # <<< sounds
]):
    @when_flag_clicked
    def aud_voice_main():
        global subtitle, subtitle_t, subtitle_speaker, aud_line, aud_cut
        subtitle = ""
        subtitle_t = 0
        subtitle_speaker = ""
        aud_line = ""
        aud_cut = 0
        mute_t = 0
        gap = 0
        last = timer()
        while True:
            now = timer()
            d = now - last
            last = now
            if d < 0 or d > 0.25:
                d = 0.03
            if aud_cut == 1:
                aud_cut = 0
                if aud_line != "":
                    mute_t = subtitle_t
                    set_volume(0)
                subtitle = ""
                subtitle_t = 0
                subtitle_speaker = ""
                aud_line = ""
            if mute_t > 0:
                mute_t -= d
            elif subtitle_t > 0:
                subtitle_t -= d
                if subtitle_t <= 0:
                    subtitle_t = 0
                    subtitle = ""
                    subtitle_speaker = ""
                    aud_line = ""
                    gap = AUD_LINE_GAP
            elif gap > 0:
                gap -= d
            elif len(aud_lq) > 0:
                lid = aud_lq[0]
                del aud_lq[0]
                if lid in AUD_LINE_IDS:
                    i = AUD_LINE_IDS.index(lid)
                    set_volume(set_volume)
                    play_sound("line_" + lid)
                    aud_line = lid
                    subtitle_speaker = AUD_LINE_SPK[i]
                    subtitle_t = max(AUD_SUB_MIN, AUD_LINE_SECS[i])
                    if set_subs:
                        subtitle = AUD_LINE_TEXT[i]
                    else:
                        subtitle = ""
