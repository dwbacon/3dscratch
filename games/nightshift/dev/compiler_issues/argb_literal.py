"""Compiler issue: a literal 0xAARRGGBB passed to pen_set_color loses its alpha.

COMPILER_GUIDE.md says `pen_set_color` takes "0xAARRGGBB for transparency", but
sb3_compiler.py (COLOR input, ~line 1909) formats any literal number as
"#%06x" % (value & 0xFFFFFF), i.e. an opaque color-picker shadow.

    bin/scratchpy build games/nightshift/dev/compiler_issues/argb_literal.py
    -> pen_setPenColorToColor COLOR = [1, [9, "#000000"]]   (expected the number 1610612736)

Expected: literals above 0xFFFFFF should be emitted as a number input
([1, [4, "1610612736"]]) so Scratch's Cast.toRgbColorObject keeps the alpha byte.
Workaround in ui.py: keep translucent colors in variables (declare(...)) or pass
them through a function parameter.
"""

with sprite("A"):
    @when_flag_clicked
    def main():
        pen_set_color(0x60000000)      # becomes opaque black
        pen_set_size(400)
        pen_down()
        pen_up()
