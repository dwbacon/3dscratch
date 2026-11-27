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
  ambience(name)            "none", "store" (+ a little rain), "rain", "blackout" (+ distant rain),
                            "road" (outdoors by Route 9). The "whisper" dread bed fades in by
                            itself from aud_dread (story copies ANOMALY's `dread` into it).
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
            aud_music="none", aud_amb="none", aud_line="", aud_cut=0, aud_dread=0,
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
    elif name == "road":
        if aud_amb == "road":
            g = 70
    elif name == "whisper":
        g = max(0, min(70, (aud_dread - 25) * 0.95))     # story copies `dread` into aud_dread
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


with sprite("Amb_road", visible=False, sounds=[
    # >>> sounds:amb_road
    ("road", "assets/audio/amb_road.wav"),
    ("road_b", "assets/audio/amb_road.wav"),
    # <<< sounds
]):
    @when_flag_clicked
    def aud_run_amb_road():
        aud_bed("road", AMB_SECONDS[3], 1)


with sprite("Amb_whisper", visible=False, sounds=[
    # >>> sounds:amb_whisper
    ("whisper", "assets/audio/amb_whisper.wav"),
    ("whisper_b", "assets/audio/amb_whisper.wav"),
    # <<< sounds
]):
    @when_flag_clicked
    def aud_run_amb_whisper():
        aud_bed("whisper", AMB_SECONDS[4], 1)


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
    ("car_pass", "assets/audio/sfx_car_pass.wav"),
    ("truck_pass", "assets/audio/sfx_truck_pass.wav"),
    ("car_idle", "assets/audio/sfx_car_idle.wav"),
    ("car_start", "assets/audio/sfx_car_start.wav"),
    ("car_horn", "assets/audio/sfx_car_horn.wav"),
    ("car_brake", "assets/audio/sfx_car_brake.wav"),
    ("pump_handle", "assets/audio/sfx_pump_handle.wav"),
    ("pump_run", "assets/audio/sfx_pump_run.wav"),
    ("toilet_flush", "assets/audio/sfx_toilet_flush.wav"),
    ("plunger", "assets/audio/sfx_plunger.wav"),
    ("spray", "assets/audio/sfx_spray.wav"),
    ("wipe", "assets/audio/sfx_wipe.wav"),
    ("broom", "assets/audio/sfx_broom.wav"),
    ("squeegee", "assets/audio/sfx_squeegee.wav"),
    ("glass_break", "assets/audio/sfx_glass_break.wav"),
    ("splat", "assets/audio/sfx_splat.wav"),
    ("scratch_off", "assets/audio/sfx_scratch_off.wav"),
    ("ticket_tear", "assets/audio/sfx_ticket_tear.wav"),
    ("win_ding", "assets/audio/sfx_win_ding.wav"),
    ("receipt_print", "assets/audio/sfx_receipt_print.wav"),
    ("ice_bag", "assets/audio/sfx_ice_bag.wav"),
    ("ice_rattle", "assets/audio/sfx_ice_rattle.wav"),
    ("sizzle", "assets/audio/sfx_sizzle.wav"),
    ("trash_bin", "assets/audio/sfx_trash_bin.wav"),
    ("hand_truck", "assets/audio/sfx_hand_truck.wav"),
    ("clipboard", "assets/audio/sfx_clipboard.wav"),
    ("raccoon", "assets/audio/sfx_raccoon.wav"),
    ("raccoon_crash", "assets/audio/sfx_raccoon_crash.wav"),
    ("text_buzz", "assets/audio/sfx_text_buzz.wav"),
    ("truck_beep", "assets/audio/sfx_truck_beep.wav"),
    ("radio_oldies", "assets/audio/sfx_radio_oldies.wav"),
    ("radio_talk", "assets/audio/sfx_radio_talk.wav"),
    ("radio_static", "assets/audio/sfx_radio_static.wav"),
    ("radio_tune", "assets/audio/sfx_radio_tune.wav"),
    ("radio_lullaby", "assets/audio/sfx_radio_lullaby.wav"),
    ("music_box", "assets/audio/sfx_music_box.wav"),
    ("snap_back", "assets/audio/sfx_snap_back.wav"),
    ("anomaly_appear", "assets/audio/sfx_anomaly_appear.wav"),
    ("whisper", "assets/audio/sfx_whisper.wav"),
    ("kid_laugh", "assets/audio/sfx_kid_laugh.wav"),
    ("cam_reboot", "assets/audio/sfx_cam_reboot.wav"),
    ("static_burst", "assets/audio/sfx_static_burst.wav"),
    ("blink", "assets/audio/sfx_blink.wav"),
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
    ("car_pass", "assets/audio/sfx_car_pass.wav"),
    ("truck_pass", "assets/audio/sfx_truck_pass.wav"),
    ("car_idle", "assets/audio/sfx_car_idle.wav"),
    ("car_start", "assets/audio/sfx_car_start.wav"),
    ("car_horn", "assets/audio/sfx_car_horn.wav"),
    ("car_brake", "assets/audio/sfx_car_brake.wav"),
    ("pump_handle", "assets/audio/sfx_pump_handle.wav"),
    ("pump_run", "assets/audio/sfx_pump_run.wav"),
    ("toilet_flush", "assets/audio/sfx_toilet_flush.wav"),
    ("plunger", "assets/audio/sfx_plunger.wav"),
    ("spray", "assets/audio/sfx_spray.wav"),
    ("wipe", "assets/audio/sfx_wipe.wav"),
    ("broom", "assets/audio/sfx_broom.wav"),
    ("squeegee", "assets/audio/sfx_squeegee.wav"),
    ("glass_break", "assets/audio/sfx_glass_break.wav"),
    ("splat", "assets/audio/sfx_splat.wav"),
    ("scratch_off", "assets/audio/sfx_scratch_off.wav"),
    ("ticket_tear", "assets/audio/sfx_ticket_tear.wav"),
    ("win_ding", "assets/audio/sfx_win_ding.wav"),
    ("receipt_print", "assets/audio/sfx_receipt_print.wav"),
    ("ice_bag", "assets/audio/sfx_ice_bag.wav"),
    ("ice_rattle", "assets/audio/sfx_ice_rattle.wav"),
    ("sizzle", "assets/audio/sfx_sizzle.wav"),
    ("trash_bin", "assets/audio/sfx_trash_bin.wav"),
    ("hand_truck", "assets/audio/sfx_hand_truck.wav"),
    ("clipboard", "assets/audio/sfx_clipboard.wav"),
    ("raccoon", "assets/audio/sfx_raccoon.wav"),
    ("raccoon_crash", "assets/audio/sfx_raccoon_crash.wav"),
    ("text_buzz", "assets/audio/sfx_text_buzz.wav"),
    ("truck_beep", "assets/audio/sfx_truck_beep.wav"),
    ("radio_oldies", "assets/audio/sfx_radio_oldies.wav"),
    ("radio_talk", "assets/audio/sfx_radio_talk.wav"),
    ("radio_static", "assets/audio/sfx_radio_static.wav"),
    ("radio_tune", "assets/audio/sfx_radio_tune.wav"),
    ("radio_lullaby", "assets/audio/sfx_radio_lullaby.wav"),
    ("music_box", "assets/audio/sfx_music_box.wav"),
    ("snap_back", "assets/audio/sfx_snap_back.wav"),
    ("anomaly_appear", "assets/audio/sfx_anomaly_appear.wav"),
    ("whisper", "assets/audio/sfx_whisper.wav"),
    ("kid_laugh", "assets/audio/sfx_kid_laugh.wav"),
    ("cam_reboot", "assets/audio/sfx_cam_reboot.wav"),
    ("static_burst", "assets/audio/sfx_static_burst.wav"),
    ("blink", "assets/audio/sfx_blink.wav"),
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
    ("car_pass", "assets/audio/sfx_car_pass.wav"),
    ("truck_pass", "assets/audio/sfx_truck_pass.wav"),
    ("car_idle", "assets/audio/sfx_car_idle.wav"),
    ("car_start", "assets/audio/sfx_car_start.wav"),
    ("car_horn", "assets/audio/sfx_car_horn.wav"),
    ("car_brake", "assets/audio/sfx_car_brake.wav"),
    ("pump_handle", "assets/audio/sfx_pump_handle.wav"),
    ("pump_run", "assets/audio/sfx_pump_run.wav"),
    ("toilet_flush", "assets/audio/sfx_toilet_flush.wav"),
    ("plunger", "assets/audio/sfx_plunger.wav"),
    ("spray", "assets/audio/sfx_spray.wav"),
    ("wipe", "assets/audio/sfx_wipe.wav"),
    ("broom", "assets/audio/sfx_broom.wav"),
    ("squeegee", "assets/audio/sfx_squeegee.wav"),
    ("glass_break", "assets/audio/sfx_glass_break.wav"),
    ("splat", "assets/audio/sfx_splat.wav"),
    ("scratch_off", "assets/audio/sfx_scratch_off.wav"),
    ("ticket_tear", "assets/audio/sfx_ticket_tear.wav"),
    ("win_ding", "assets/audio/sfx_win_ding.wav"),
    ("receipt_print", "assets/audio/sfx_receipt_print.wav"),
    ("ice_bag", "assets/audio/sfx_ice_bag.wav"),
    ("ice_rattle", "assets/audio/sfx_ice_rattle.wav"),
    ("sizzle", "assets/audio/sfx_sizzle.wav"),
    ("trash_bin", "assets/audio/sfx_trash_bin.wav"),
    ("hand_truck", "assets/audio/sfx_hand_truck.wav"),
    ("clipboard", "assets/audio/sfx_clipboard.wav"),
    ("raccoon", "assets/audio/sfx_raccoon.wav"),
    ("raccoon_crash", "assets/audio/sfx_raccoon_crash.wav"),
    ("text_buzz", "assets/audio/sfx_text_buzz.wav"),
    ("truck_beep", "assets/audio/sfx_truck_beep.wav"),
    ("radio_oldies", "assets/audio/sfx_radio_oldies.wav"),
    ("radio_talk", "assets/audio/sfx_radio_talk.wav"),
    ("radio_static", "assets/audio/sfx_radio_static.wav"),
    ("radio_tune", "assets/audio/sfx_radio_tune.wav"),
    ("radio_lullaby", "assets/audio/sfx_radio_lullaby.wav"),
    ("music_box", "assets/audio/sfx_music_box.wav"),
    ("snap_back", "assets/audio/sfx_snap_back.wav"),
    ("anomaly_appear", "assets/audio/sfx_anomaly_appear.wav"),
    ("whisper", "assets/audio/sfx_whisper.wav"),
    ("kid_laugh", "assets/audio/sfx_kid_laugh.wav"),
    ("cam_reboot", "assets/audio/sfx_cam_reboot.wav"),
    ("static_burst", "assets/audio/sfx_static_burst.wav"),
    ("blink", "assets/audio/sfx_blink.wav"),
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
    ("line_sam_rent_1", "assets/audio/line_sam_rent_1.mp3"),
    ("line_sam_rent_2", "assets/audio/line_sam_rent_2.mp3"),
    ("line_sam_rent_made", "assets/audio/line_sam_rent_made.mp3"),
    ("line_sam_rent_short", "assets/audio/line_sam_rent_short.mp3"),
    ("line_sam_rent_docked", "assets/audio/line_sam_rent_docked.mp3"),
    ("line_marla_intro_8", "assets/audio/line_marla_intro_8.mp3"),
    ("line_end_rent_yes", "assets/audio/line_end_rent_yes.mp3"),
    ("line_end_rent_no", "assets/audio/line_end_rent_no.mp3"),
    ("line_call_breath_1", "assets/audio/line_call_breath_1.mp3"),
    ("line_call_breath_2", "assets/audio/line_call_breath_2.mp3"),
    ("line_call_breath_3", "assets/audio/line_call_breath_3.mp3"),
    ("line_call_breath_4", "assets/audio/line_call_breath_4.mp3"),
    ("line_sam_an_many", "assets/audio/line_sam_an_many.mp3"),
    ("line_sam_nurse", "assets/audio/line_sam_nurse.mp3"),
    ("line_sam_storm_out", "assets/audio/line_sam_storm_out.mp3"),
    ("line_sam_storm_back", "assets/audio/line_sam_storm_back.mp3"),
    ("line_sam_hunt_early", "assets/audio/line_sam_hunt_early.mp3"),
    ("line_sam_receipt_214", "assets/audio/line_sam_receipt_214.mp3"),
    ("line_sam_item_kid", "assets/audio/line_sam_item_kid.mp3"),
    ("line_sam_item_raincoat", "assets/audio/line_sam_item_raincoat.mp3"),
    ("line_sam_item_road", "assets/audio/line_sam_item_road.mp3"),
    ("line_sam_item_ray", "assets/audio/line_sam_item_ray.mp3"),
    ("line_sam_item_box", "assets/audio/line_sam_item_box.mp3"),
    ("line_sam_box_ray_1", "assets/audio/line_sam_box_ray_1.mp3"),
    ("line_sam_box_ray_2", "assets/audio/line_sam_box_ray_2.mp3"),
    ("line_radio_tune_oldies", "assets/audio/line_radio_tune_oldies.mp3"),
    ("line_radio_oldies_1", "assets/audio/line_radio_oldies_1.mp3"),
    ("line_radio_oldies_2", "assets/audio/line_radio_oldies_2.mp3"),
    ("line_radio_oldies_3", "assets/audio/line_radio_oldies_3.mp3"),
    ("line_radio_tune_talk", "assets/audio/line_radio_tune_talk.mp3"),
    ("line_radio_callin_1", "assets/audio/line_radio_callin_1.mp3"),
    ("line_radio_callin_2", "assets/audio/line_radio_callin_2.mp3"),
    ("line_radio_callin_3", "assets/audio/line_radio_callin_3.mp3"),
    ("line_radio_callin_4", "assets/audio/line_radio_callin_4.mp3"),
    ("line_radio_callin_5", "assets/audio/line_radio_callin_5.mp3"),
    ("line_radio_callin_6", "assets/audio/line_radio_callin_6.mp3"),
    ("line_radio_callin_7", "assets/audio/line_radio_callin_7.mp3"),
    ("line_radio_callin_8", "assets/audio/line_radio_callin_8.mp3"),
    ("line_sam_radio_callin", "assets/audio/line_sam_radio_callin.mp3"),
    ("line_radio_tune_weather", "assets/audio/line_radio_tune_weather.mp3"),
    ("line_radio_weather_4", "assets/audio/line_radio_weather_4.mp3"),
    ("line_radio_tune_a3", "assets/audio/line_radio_tune_a3.mp3"),
    ("line_radio_a3_1", "assets/audio/line_radio_a3_1.mp3"),
    ("line_radio_a3_2", "assets/audio/line_radio_a3_2.mp3"),
    ("line_radio_a3_3", "assets/audio/line_radio_a3_3.mp3"),
    ("line_radio_a3_4", "assets/audio/line_radio_a3_4.mp3"),
    ("line_sam_radio_kid", "assets/audio/line_sam_radio_kid.mp3"),
    ("line_sam_marla_text", "assets/audio/line_sam_marla_text.mp3"),
    ("line_sam_marla_fire", "assets/audio/line_sam_marla_fire.mp3"),
    ("line_sam_closing_list", "assets/audio/line_sam_closing_list.mp3"),
    ("line_sam_closing_done", "assets/audio/line_sam_closing_done.mp3"),
    ("line_end_last_1", "assets/audio/line_end_last_1.mp3"),
    ("line_end_last_2", "assets/audio/line_end_last_2.mp3"),
    ("line_end_last_3", "assets/audio/line_end_last_3.mp3"),
    ("line_end_dawn_kind_1", "assets/audio/line_end_dawn_kind_1.mp3"),
    ("line_end_dawn_kind_2", "assets/audio/line_end_dawn_kind_2.mp3"),
    ("line_car_pump_call", "assets/audio/line_car_pump_call.mp3"),
    ("line_car_driveoff_1", "assets/audio/line_car_driveoff_1.mp3"),
    ("line_car_driveoff_2", "assets/audio/line_car_driveoff_2.mp3"),
    ("line_car_honk_1", "assets/audio/line_car_honk_1.mp3"),
    ("line_car_truck_1", "assets/audio/line_car_truck_1.mp3"),
    ("line_car_slow_1", "assets/audio/line_car_slow_1.mp3"),
    ("line_car_ghost_1", "assets/audio/line_car_ghost_1.mp3"),
    ("line_job_first_soda", "assets/audio/line_job_first_soda.mp3"),
    ("line_job_first_coffee", "assets/audio/line_job_first_coffee.mp3"),
    ("line_job_first_mud", "assets/audio/line_job_first_mud.mp3"),
    ("line_job_first_vomit", "assets/audio/line_job_first_vomit.mp3"),
    ("line_job_first_jar", "assets/audio/line_job_first_jar.mp3"),
    ("line_job_first_piss", "assets/audio/line_job_first_piss.mp3"),
    ("line_job_first_boxes", "assets/audio/line_job_first_boxes.mp3"),
    ("line_job_first_misplaced", "assets/audio/line_job_first_misplaced.mp3"),
    ("line_job_first_toilet", "assets/audio/line_job_first_toilet.mp3"),
    ("line_job_first_clog", "assets/audio/line_job_first_clog.mp3"),
    ("line_job_first_mirror", "assets/audio/line_job_first_mirror.mp3"),
    ("line_job_first_graffiti", "assets/audio/line_job_first_graffiti.mp3"),
    ("line_job_first_pot", "assets/audio/line_job_first_pot.mp3"),
    ("line_job_first_hotdog", "assets/audio/line_job_first_hotdog.mp3"),
    ("line_job_first_cig", "assets/audio/line_job_first_cig.mp3"),
    ("line_job_first_ice", "assets/audio/line_job_first_ice.mp3"),
    ("line_job_first_windows", "assets/audio/line_job_first_windows.mp3"),
    ("line_job_first_flood", "assets/audio/line_job_first_flood.mp3"),
    ("line_job_first_window", "assets/audio/line_job_first_window.mp3"),
    ("line_job_first_raccoon", "assets/audio/line_job_first_raccoon.mp3"),
    ("line_job_raccoon_shoo", "assets/audio/line_job_raccoon_shoo.mp3"),
    ("line_job_window_done", "assets/audio/line_job_window_done.mp3"),
    ("line_job_flood_trip", "assets/audio/line_job_flood_trip.mp3"),
    ("line_job_rr_clean", "assets/audio/line_job_rr_clean.mp3"),
    ("line_job_missed_call", "assets/audio/line_job_missed_call.mp3"),
    ("line_job_lotto_request", "assets/audio/line_job_lotto_request.mp3"),
    ("line_job_first_winner", "assets/audio/line_job_first_winner.mp3"),
    ("line_job_ticket_refuse", "assets/audio/line_job_ticket_refuse.mp3"),
    ("line_job_scratch_lose", "assets/audio/line_job_scratch_lose.mp3"),
    ("line_job_breaker_wrong", "assets/audio/line_job_breaker_wrong.mp3"),
    ("line_job_drawer_wrong", "assets/audio/line_job_drawer_wrong.mp3"),
    ("line_job_delivery_driver", "assets/audio/line_job_delivery_driver.mp3"),
    ("line_job_delivery_sorted", "assets/audio/line_job_delivery_sorted.mp3"),
    ("line_job_delivery_done", "assets/audio/line_job_delivery_done.mp3"),
    ("line_job_box_ray", "assets/audio/line_job_box_ray.mp3"),
    ("line_job_call_warranty_1", "assets/audio/line_job_call_warranty_1.mp3"),
    ("line_job_call_warranty_2", "assets/audio/line_job_call_warranty_2.mp3"),
    ("line_job_call_warranty_3", "assets/audio/line_job_call_warranty_3.mp3"),
    ("line_job_call_prank_1", "assets/audio/line_job_call_prank_1.mp3"),
    ("line_job_call_prank_2", "assets/audio/line_job_call_prank_2.mp3"),
    ("line_job_call_prank_3", "assets/audio/line_job_call_prank_3.mp3"),
    ("line_job_call_wrong_1", "assets/audio/line_job_call_wrong_1.mp3"),
    ("line_job_call_wrong_2", "assets/audio/line_job_call_wrong_2.mp3"),
    ("line_job_call_wrong_3", "assets/audio/line_job_call_wrong_3.mp3"),
    ("line_job_call_survey_1", "assets/audio/line_job_call_survey_1.mp3"),
    ("line_job_call_survey_2", "assets/audio/line_job_call_survey_2.mp3"),
    ("line_job_call_survey_3", "assets/audio/line_job_call_survey_3.mp3"),
    ("line_job_call_oldman_1", "assets/audio/line_job_call_oldman_1.mp3"),
    ("line_job_call_oldman_2", "assets/audio/line_job_call_oldman_2.mp3"),
    ("line_job_call_oldman_3", "assets/audio/line_job_call_oldman_3.mp3"),
    ("line_job_call_oldman_4", "assets/audio/line_job_call_oldman_4.mp3"),
    ("line_cust3_hurry_1", "assets/audio/line_cust3_hurry_1.mp3"),
    ("line_cust3_tired_1", "assets/audio/line_cust3_tired_1.mp3"),
    ("line_cust3_card_1", "assets/audio/line_cust3_card_1.mp3"),
    ("line_cust3_cash_1", "assets/audio/line_cust3_cash_1.mp3"),
    ("line_cust3_tip", "assets/audio/line_cust3_tip.mp3"),
    ("line_cust3_short", "assets/audio/line_cust3_short.mp3"),
    ("line_cust3_over", "assets/audio/line_cust3_over.mp3"),
    ("line_cust3_overcharge", "assets/audio/line_cust3_overcharge.mp3"),
    ("line_cust3_remind_1", "assets/audio/line_cust3_remind_1.mp3"),
    ("line_cust3_wrongpick_1", "assets/audio/line_cust3_wrongpick_1.mp3"),
    ("line_cust3_wrongpick_2", "assets/audio/line_cust3_wrongpick_2.mp3"),
    ("line_cust3_req_1", "assets/audio/line_cust3_req_1.mp3"),
    ("line_cust3_req_2", "assets/audio/line_cust3_req_2.mp3"),
    ("line_cust3_req_3", "assets/audio/line_cust3_req_3.mp3"),
    ("line_cust3_req_4", "assets/audio/line_cust3_req_4.mp3"),
    ("line_cust3_req_5", "assets/audio/line_cust3_req_5.mp3"),
    ("line_cust3_req_6", "assets/audio/line_cust3_req_6.mp3"),
    ("line_cust3_req_7", "assets/audio/line_cust3_req_7.mp3"),
    ("line_cust3_req_8", "assets/audio/line_cust3_req_8.mp3"),
    ("line_cust3_prepay_1", "assets/audio/line_cust3_prepay_1.mp3"),
    ("line_cust3_prepay_2", "assets/audio/line_cust3_prepay_2.mp3"),
    ("line_cust3_prepay_3", "assets/audio/line_cust3_prepay_3.mp3"),
    ("line_cust3_prepay_4", "assets/audio/line_cust3_prepay_4.mp3"),
    ("line_cust3_karen_hi", "assets/audio/line_cust3_karen_hi.mp3"),
    ("line_cust3_karen_coupon", "assets/audio/line_cust3_karen_coupon.mp3"),
    ("line_cust3_karen_advert", "assets/audio/line_cust3_karen_advert.mp3"),
    ("line_cust3_karen_scratch", "assets/audio/line_cust3_karen_scratch.mp3"),
    ("line_cust3_karen_comply", "assets/audio/line_cust3_karen_comply.mp3"),
    ("line_cust3_karen_firm", "assets/audio/line_cust3_karen_firm.mp3"),
    ("line_cust3_karen_marla", "assets/audio/line_cust3_karen_marla.mp3"),
    ("line_cust3_karen_marla2", "assets/audio/line_cust3_karen_marla2.mp3"),
    ("line_cust3_karen_leave", "assets/audio/line_cust3_karen_leave.mp3"),
    ("line_cust3_idiot_100", "assets/audio/line_cust3_idiot_100.mp3"),
    ("line_cust3_idiot_pump7", "assets/audio/line_cust3_idiot_pump7.mp3"),
    ("line_cust3_sam_pump7", "assets/audio/line_cust3_sam_pump7.mp3"),
    ("line_cust3_idiot_pump7b", "assets/audio/line_cust3_idiot_pump7b.mp3"),
    ("line_cust3_idiot_gascan", "assets/audio/line_cust3_idiot_gascan.mp3"),
    ("line_cust3_sam_gascan", "assets/audio/line_cust3_sam_gascan.mp3"),
    ("line_cust3_idiot_key_1", "assets/audio/line_cust3_idiot_key_1.mp3"),
    ("line_cust3_idiot_key_2", "assets/audio/line_cust3_idiot_key_2.mp3"),
    ("line_cust3_idiot_key_3", "assets/audio/line_cust3_idiot_key_3.mp3"),
    ("line_cust3_sam_key", "assets/audio/line_cust3_sam_key.mp3"),
    ("line_cust3_idiot_shelf", "assets/audio/line_cust3_idiot_shelf.mp3"),
    ("line_cust3_idiot_door_1", "assets/audio/line_cust3_idiot_door_1.mp3"),
    ("line_cust3_idiot_door_2", "assets/audio/line_cust3_idiot_door_2.mp3"),
    ("line_cust3_sam_door", "assets/audio/line_cust3_sam_door.mp3"),
    ("line_cust3_id_beer", "assets/audio/line_cust3_id_beer.mp3"),
    ("line_cust3_id_show", "assets/audio/line_cust3_id_show.mp3"),
    ("line_cust3_id_noid", "assets/audio/line_cust3_id_noid.mp3"),
    ("line_cust3_id_ok", "assets/audio/line_cust3_id_ok.mp3"),
    ("line_cust3_id_refused_minor", "assets/audio/line_cust3_id_refused_minor.mp3"),
    ("line_cust3_id_refused_adult", "assets/audio/line_cust3_id_refused_adult.mp3"),
    ("line_cust3_trooper_1", "assets/audio/line_cust3_trooper_1.mp3"),
    ("line_cust3_trooper_2", "assets/audio/line_cust3_trooper_2.mp3"),
    ("line_cust3_trucker_1", "assets/audio/line_cust3_trucker_1.mp3"),
    ("line_cust3_trucker_2", "assets/audio/line_cust3_trucker_2.mp3"),
    ("line_cust3_trucker_tip", "assets/audio/line_cust3_trucker_tip.mp3"),
    ("line_cust3_nurse_1", "assets/audio/line_cust3_nurse_1.mp3"),
    ("line_cust3_nurse_2", "assets/audio/line_cust3_nurse_2.mp3"),
    ("line_cust3_nurse_3", "assets/audio/line_cust3_nurse_3.mp3"),
    ("line_cust3_nurse_4", "assets/audio/line_cust3_nurse_4.mp3"),
    ("line_cust3_nurse_5", "assets/audio/line_cust3_nurse_5.mp3"),
    ("line_cust3_old_1", "assets/audio/line_cust3_old_1.mp3"),
    ("line_cust3_old_2", "assets/audio/line_cust3_old_2.mp3"),
    ("line_cust3_drunk_1", "assets/audio/line_cust3_drunk_1.mp3"),
    ("line_cust3_drunk_knock", "assets/audio/line_cust3_drunk_knock.mp3"),
    ("line_cust3_drunk_sick", "assets/audio/line_cust3_drunk_sick.mp3"),
    ("line_cust3_drunk_2", "assets/audio/line_cust3_drunk_2.mp3"),
    ("line_cust3_drunk_refused", "assets/audio/line_cust3_drunk_refused.mp3"),
    ("line_cust3_drunk_throw", "assets/audio/line_cust3_drunk_throw.mp3"),
    ("line_cust3_sam_cab", "assets/audio/line_cust3_sam_cab.mp3"),
    ("line_cust3_thief_caught", "assets/audio/line_cust3_thief_caught.mp3"),
    ("line_cust3_thief_run", "assets/audio/line_cust3_thief_run.mp3"),
    ("line_cust3_scam_qc_1", "assets/audio/line_cust3_scam_qc_1.mp3"),
    ("line_cust3_scam_qc_ok", "assets/audio/line_cust3_scam_qc_ok.mp3"),
    ("line_cust3_scam_qc_no", "assets/audio/line_cust3_scam_qc_no.mp3"),
    ("line_cust3_scam_fake", "assets/audio/line_cust3_scam_fake.mp3"),
    ("line_cust3_sam_fake", "assets/audio/line_cust3_sam_fake.mp3"),
    ("line_cust3_scam_fake_caught", "assets/audio/line_cust3_scam_fake_caught.mp3"),
    ("line_cust3_scam_paid", "assets/audio/line_cust3_scam_paid.mp3"),
    ("line_cust3_scam_paid_tape", "assets/audio/line_cust3_scam_paid_tape.mp3"),
    ("line_cust3_scam_return", "assets/audio/line_cust3_scam_return.mp3"),
    ("line_cust3_scam_coupon", "assets/audio/line_cust3_scam_coupon.mp3"),
    ("line_cust3_scam_tag", "assets/audio/line_cust3_scam_tag.mp3"),
    ("line_cust3_sam_tag", "assets/audio/line_cust3_sam_tag.mp3"),
    ("line_cust3_scam_win", "assets/audio/line_cust3_scam_win.mp3"),
    ("line_cust3_scam_lose", "assets/audio/line_cust3_scam_lose.mp3"),
    ("line_cust3_kid_hi", "assets/audio/line_cust3_kid_hi.mp3"),
    ("line_cust3_kid_1", "assets/audio/line_cust3_kid_1.mp3"),
    ("line_cust3_kid_thanks", "assets/audio/line_cust3_kid_thanks.mp3"),
    ("line_cust3_kid_sad", "assets/audio/line_cust3_kid_sad.mp3"),
    ("line_cust3_rude_1", "assets/audio/line_cust3_rude_1.mp3"),
    ("line_cust3_rude_2", "assets/audio/line_cust3_rude_2.mp3"),
    ("line_cust3_rude_polite", "assets/audio/line_cust3_rude_polite.mp3"),
    ("line_cust3_rude_back", "assets/audio/line_cust3_rude_back.mp3"),
    ("line_cust3_rude_out", "assets/audio/line_cust3_rude_out.mp3"),
    ("line_cust3_lost_1", "assets/audio/line_cust3_lost_1.mp3"),
    ("line_cust3_lost_tip", "assets/audio/line_cust3_lost_tip.mp3"),
    ("line_cust3_lost_no", "assets/audio/line_cust3_lost_no.mp3"),
    ("line_cust3_delivery_1", "assets/audio/line_cust3_delivery_1.mp3"),
    ("line_cust3_delivery_2", "assets/audio/line_cust3_delivery_2.mp3"),
    ("line_cust3_wrong_1", "assets/audio/line_cust3_wrong_1.mp3"),
    ("line_an_raincoat_seen", "assets/audio/line_an_raincoat_seen.mp3"),
    ("line_an_hint_lf", "assets/audio/line_an_hint_lf.mp3"),
    ("line_an_fix_first", "assets/audio/line_an_fix_first.mp3"),
    ("line_an_fix_1", "assets/audio/line_an_fix_1.mp3"),
    ("line_an_fix_2", "assets/audio/line_an_fix_2.mp3"),
    ("line_an_fix_3", "assets/audio/line_an_fix_3.mp3"),
    ("line_an_fix_4", "assets/audio/line_an_fix_4.mp3"),
    ("line_an_take_1", "assets/audio/line_an_take_1.mp3"),
    ("line_an_take_2", "assets/audio/line_an_take_2.mp3"),
    ("line_an_seen_cam", "assets/audio/line_an_seen_cam.mp3"),
    ("line_an_cam_hint", "assets/audio/line_an_cam_hint.mp3"),
    ("line_an_figure_cam", "assets/audio/line_an_figure_cam.mp3"),
    ("line_an_figure_moved", "assets/audio/line_an_figure_moved.mp3"),
    ("line_an_figure_gone", "assets/audio/line_an_figure_gone.mp3"),
    ("line_an_block_register", "assets/audio/line_an_block_register.mp3"),
    ("line_an_block_coffee", "assets/audio/line_an_block_coffee.mp3"),
    ("line_an_block_phone", "assets/audio/line_an_block_phone.mp3"),
    ("line_an_shaking", "assets/audio/line_an_shaking.mp3"),
    ("line_an_shelf", "assets/audio/line_an_shelf.mp3"),
    ("line_an_sealed", "assets/audio/line_an_sealed.mp3"),
    ("line_an_loop", "assets/audio/line_an_loop.mp3"),
    ("line_an_clock", "assets/audio/line_an_clock.mp3"),
    ("line_an_door", "assets/audio/line_an_door.mp3"),
    ("line_an_dark", "assets/audio/line_an_dark.mp3"),
    ("line_an_faces", "assets/audio/line_an_faces.mp3"),
    ("line_an_double", "assets/audio/line_an_double.mp3"),
    ("line_an_chair", "assets/audio/line_an_chair.mp3"),
    ("line_an_handprint", "assets/audio/line_an_handprint.mp3"),
    ("line_an_stranger_1", "assets/audio/line_an_stranger_1.mp3"),
    ("line_an_stranger_2", "assets/audio/line_an_stranger_2.mp3"),
    ("line_an_dread_30", "assets/audio/line_an_dread_30.mp3"),
    ("line_an_dread_50", "assets/audio/line_an_dread_50.mp3"),
    ("line_an_dread_75", "assets/audio/line_an_dread_75.mp3"),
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
