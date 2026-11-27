"""CUSTOMERS: regression in the working-tree compiler (HEAD is fine).
The second call of rk() starts its `for i in range(3)` at i = 3 (prints i 3/4/5):
the loop counter isn't reset. Expected output (HEAD compiler): i 0 / 1 1 / i 0, i 1, i 2 / 1 1.
Run: bin/scratchpy run games/nightshift/dev/compiler_issues/for_counter_not_reset.py
"""
KEYS = ["e", "q", "space"]
CK_E = 0


def rk(all_keys):
    for i in range(3):
        if all_keys == 1 or i == CK_E:
            rk_k = 1 if key_pressed(KEYS[i]) or sim == KEYS[i] else 0
            kedge[i] = 1 if rk_k == 1 and kprev[i] == 0 else 0
            kprev[i] = rk_k
            print(f"i {i} k {rk_k} sim {sim}")


with sprite("S"):
    @when_flag_clicked
    def main():
        global sim, kedge, kprev
        kedge = [0, 0, 0]
        kprev = [0, 0, 0]
        sim = "e"
        rk(0)
        print(f"{kedge[0]} {kprev[0]}")
        sim = "space"
        rk(1)
        print(f"{kedge[2]} {kprev[2]}")
