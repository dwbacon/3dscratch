"""Audio API smoke test (agent C): bin/scratchpy run games/nightshift/dev/test_audio.py --frames 300"""
from ..audio import *

with stage():
    declare(set_volume=80, set_music=70, set_subs=1, px=0, py=0)


with sprite("Tester"):
    @when_flag_clicked
    def main():
        frame = 0
        while True:
            if frame == 2:
                set_music("shift")
                ambience("store")
                sfx("door_chime")
                sfx("not_a_sound")
                sfx_at("heavy_step", 3, 4)
                play_line("ray_not_danny")
                play_line("ray_not_danny")
                play_line("shift_not_over")
                play_line("no_such_line")
            if frame == 120:
                set_music("chase")
                ambience("blackout")
            if frame == 200:
                stop_lines()
            if frame % 15 == 0:
                print(frame, "sub:", subtitle_speaker, subtitle, round(subtitle_t, 2), "line:", aud_line,
                      "q:", len(aud_lq), "busy:", line_busy(), "sfxq:", len(aud_q), len(aud_q2), len(aud_q3),
                      "vol shift/chase/store/rain/black:",
                      round(of("volume", "Music_shift")), round(of("volume", "Music_chase")),
                      round(of("volume", "Amb_store")), round(of("volume", "Amb_rain")), round(of("volume", "Amb_blackout")))
            frame += 1
            wait(0.033)
