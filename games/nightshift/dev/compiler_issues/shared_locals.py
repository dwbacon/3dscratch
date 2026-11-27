"""Compiler note (documented, but a Python-semantics trap): a non-loop local
name used in two functions of the same sprite becomes ONE shared sprite
variable, so a callee clobbers its caller's local.

Python prints 5; Scratch prints 25.
Workaround in font.py/ui.py: every local name is unique per function
(prefixed with the function's initials, e.g. `dt_g` in draw_text).
"""


def callee():
    y = 0
    for i in range(5):
        y += 5
    return y


def caller():
    y = 5
    callee()
    print(y)


with sprite("A"):
    @when_flag_clicked
    def main():
        caller()
