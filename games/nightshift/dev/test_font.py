from ..font import *

with sprite("T", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        pen_clear()
        pen_set_color(0x202830)
        pen_set_size(400)
        go_to_xy(0,0)
        pen_down()
        pen_up()
        draw_text("The quick brown fox jumps over the lazy dog.", -230, 170, 1, 0xFFFFFF)
        draw_text("THE QUICK BROWN FOX JUMPS OVER 0123456789", -230, 155, 1, 0xFFFFFF)
        draw_text("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~", -230, 140, 1, 0xFFFFFF)
        draw_text("Hello, Sam. 11:42 PM", -230, 120, 2, 0xFFD080)
        draw_text_shadow("[E] Pick up mop", -230, 90, 2, 0xFFFFFF, 0x000000)
        draw_text_outline("LAST STOP", -200, 50, 6, 0xC03030, 0x000000)
        n = wrap_text("Marla: If Ray comes around, don't give him anything. Just call me, okay? Eek eEe", 200, 1)
        draw_lines(-230, -40, 1, 0xA0E0FF, 0)
        draw_text("aAaA eEEe gjpqy", -230, -100, 3, 0xFFFFFF)
