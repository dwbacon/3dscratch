from ..font import *

with sprite("T", costumes=[("canvas", "../assets/canvas.svg", 800, 600)], visible=False):
    @when_flag_clicked
    def main():
        while True:
            frame()

def frame():
    pen_clear()
    for i in range(10):
        draw_text("Marla: If Ray comes around, don't give him anything. Just ca", -230, 100, 2, 0xFFFFFF)
