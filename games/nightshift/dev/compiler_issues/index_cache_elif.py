"""Compiler regression (Nov 27, working tree): expected "b 1" then "c 2", prints "a 0" twice.
A local assigned inside an elif and then used as a list index gets a cached "t+1" index variable
(setup_step.sa_t+1 in project.json) that is set before/independently of t; t itself also reads 0.
Run: bin/scratchpy run games/nightshift/dev/compiler_issues/index_cache_elif.py --frames 3
"""

NAMES = ["a", "b", "c", "d"]

def f(s):
    if s < 1:
        print("x")
    elif s < 9:
        t = s - 1
        vals[t] = 0
        vals[t] = 5
        print(NAMES[t] + " " + str(t))

with sprite("S"):
    @when_flag_clicked
    def main():
        global vals
        vals = [0, 0, 0, 0]
        f(2)
        f(3)
