#!/usr/bin/env python3
"""Generate the 3D-model texture atlas for LAST STOP (3D models agent).

Run once after editing (outputs are committed):
    python3 games/nightshift/make_model_tex.py

Writes
  assets/model_tex.png   16x16 tiles, 8 per row (tile k at column k % 8, row k // 8)
  models_tex.py          TX_* tile ids (= 100 + tile index, the authoring code used
                         in model tuples), TEX_BASE_RGB (base color per tile) and
                         TEX_PAL (every texel color used, 0xRRGGBB) -- compile-time data.

Style: matches walls.png / ART.md -- muted, slightly grimy colors, dark outlines,
no pure white; 1 texel ~ 1-6 cm depending on the part. Transparent texels show
the part's base color (used for faces/clothing so skin and clothes can vary).
Row 0 of a tile is the TOP of the face it is drawn on.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from compiler.assets import Image, encode_png  # noqa: E402

HERE = Path(__file__).resolve().parent
T = 16
GRID_W = 8

P = {
    "ink": (22, 20, 22), "dark": (42, 40, 42), "gray": (104, 102, 98), "lgray": (160, 156, 148),
    "white": (222, 218, 204), "red": (170, 42, 36), "dred": (104, 30, 28), "neon": (255, 84, 64),
    "neon_d": (150, 40, 34), "amber": (226, 158, 52), "yellow": (214, 180, 44), "yellow_d": (150, 124, 30),
    "green": (58, 116, 68), "lcd": (124, 204, 146), "lcd_d": (28, 64, 46), "blue": (52, 72, 124),
    "navy": (32, 38, 62), "card": (172, 130, 80), "card_d": (134, 100, 60), "tape": (196, 172, 118),
    "eye": (28, 22, 20), "eye_w": (196, 188, 176), "brow": (52, 38, 30), "lip": (132, 76, 66),
    "beard": (146, 142, 136), "beard_d": (102, 98, 94), "glass": (58, 78, 90), "glass_l": (98, 122, 132),
    "chrome": (168, 172, 176), "gold": (192, 158, 68), "brown": (98, 68, 44), "cream": (210, 202, 182),
    "sepia": (118, 88, 64), "sepia_l": (168, 142, 108), "cctv": (96, 128, 108), "cctv_d": (38, 54, 46),
    "orange": (196, 108, 40), "purple": (96, 58, 106), "sky": (70, 110, 150), "steel": (128, 132, 136),
    "rubber": (24, 24, 26), "wood": (128, 90, 54), "wood_d": (92, 62, 36), "dkgreen": (36, 72, 46),
    "pale": (196, 170, 150), "teal": (50, 110, 116), "pink": (180, 96, 110), "headl": (238, 232, 196),
    "taill": (200, 36, 34), "plate": (200, 196, 170),
}

# 3x5 font
F = {
    "A": ["###", "#.#", "###", "#.#", "#.#"], "B": ["##.", "#.#", "##.", "#.#", "##."],
    "C": ["###", "#..", "#..", "#..", "###"], "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"], "F": ["###", "#..", "##.", "#..", "#.."],
    "G": ["###", "#..", "#.#", "#.#", "###"], "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"], "J": ["..#", "..#", "..#", "#.#", "###"], "X": ["#.#", "#.#", ".#.", "#.#", "#.#"], "K": ["#.#", "#.#", "##.", "#.#", "#.#"],
    "L": ["#..", "#..", "#..", "#..", "###"], "M": ["#.#", "###", "###", "#.#", "#.#"],
    "N": ["##.", "#.#", "#.#", "#.#", "#.#"], "O": ["###", "#.#", "#.#", "#.#", "###"],
    "P": ["###", "#.#", "###", "#..", "#.."], "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "S": ["###", "#..", "###", "..#", "###"], "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"], "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
    "W": ["#.#", "#.#", "###", "###", "#.#"], "Y": ["#.#", "#.#", ".#.", ".#.", ".#."],
    "0": ["###", "#.#", "#.#", "#.#", "###"], "1": [".#.", "##.", ".#.", ".#.", "###"],
    "2": ["##.", "..#", ".#.", "#..", "###"], "3": ["##.", "..#", ".#.", "..#", "##."],
    "4": ["#.#", "#.#", "###", "..#", "..#"], "5": ["###", "#..", "##.", "..#", "##."],
    "6": [".##", "#..", "###", "#.#", "###"], "7": ["###", "..#", ".#.", ".#.", ".#."],
    "8": ["###", "#.#", "###", "#.#", "###"], "9": ["###", "#.#", "###", "..#", "##."],
    ".": ["...", "...", "...", "...", ".#."], "$": [".##", "##.", ".#.", ".##", "##."],
    " ": ["...", "...", "...", "...", "..."],
}


class Tile:
    def __init__(self, bg):
        self.px = [[bg] * T for _ in range(T)]

    def put(self, x, y, c):
        if 0 <= x < T and 0 <= y < T:
            self.px[y][x] = None if c is None else P[c] if isinstance(c, str) else c

    def rect(self, x0, y0, x1, y1, c):          # inclusive
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c)

    def frame(self, x0, y0, x1, y1, c):
        for x in range(x0, x1 + 1):
            self.put(x, y0, c)
            self.put(x, y1, c)
        for y in range(y0, y1 + 1):
            self.put(x0, y, c)
            self.put(x1, y, c)

    def text(self, s, x, y, c, gap=1):
        for ch in s:
            g = F[ch]
            for r in range(5):
                for k in range(3):
                    if g[r][k] == "#":
                        self.put(x + k, y + r, c)
            x += 3 + gap

    def noise(self, colors, seed, density):
        """Sparse grime specks (deterministic)."""
        s = seed
        for y in range(T):
            for x in range(T):
                s = (s * 1103515245 + 12345) & 0x7FFFFFFF
                if (s >> 8) % 100 < density and self.px[y][x] is not None:
                    self.put(x, y, colors[(s >> 4) % len(colors)])


TILES = []      # (name, base rgb, Tile)


def tile(name, base, bg=None):
    t = Tile(None if bg is None else P[bg] if isinstance(bg, str) else bg)
    TILES.append((name, P[base] if isinstance(base, str) else base, t))
    return t


# ---------------------------------------------------------------- people
# Faces: transparent background (skin = the part's base color). Head part is
# ~0.20 m tall, so 1 texel ~ 1.3 cm. Eyes at row 6-7, mouth row 11.
# Faces are seen through only ~5-8 screen columns at 2-3 m: features are 3-4
# texels wide and 2-3 rows tall, never single pixels.
t = tile("FACE_A", (214, 170, 132))
t.rect(2, 5, 6, 5, "brow"); t.rect(9, 5, 13, 5, "brow")
t.rect(3, 7, 5, 8, "eye_w"); t.rect(10, 7, 12, 8, "eye_w"); t.rect(4, 7, 5, 8, "eye"); t.rect(10, 7, 11, 8, "eye")
t.rect(7, 8, 8, 10, (170, 120, 96))
t.rect(5, 12, 10, 13, "lip")

t = tile("FACE_B", (214, 170, 132))       # glasses, stubble
t.rect(2, 5, 13, 5, "ink"); t.rect(2, 6, 6, 8, "glass"); t.rect(9, 6, 13, 8, "glass")
t.rect(4, 7, 5, 7, "eye"); t.rect(10, 7, 11, 7, "eye"); t.rect(2, 9, 6, 9, "ink"); t.rect(9, 9, 13, 9, "ink")
t.rect(5, 12, 10, 13, "brow"); t.rect(6, 12, 9, 12, "lip")
t.rect(3, 14, 12, 15, (150, 116, 92))

t = tile("FACE_RAY", (186, 160, 140))     # deep-set eyes, gray beard from the nose down
t.rect(2, 4, 13, 5, (110, 84, 72))
t.rect(2, 6, 6, 8, (70, 50, 44)); t.rect(9, 6, 13, 8, (70, 50, 44))
t.rect(4, 7, 5, 7, "eye_w"); t.rect(10, 7, 11, 7, "eye_w")
t.rect(7, 8, 8, 10, (150, 110, 96))
t.rect(1, 10, 14, 15, "beard"); t.rect(3, 9, 6, 9, "beard"); t.rect(9, 9, 12, 9, "beard")
t.rect(5, 12, 10, 13, (40, 34, 32))
t.noise(["beard_d"], 7, 10)

t = tile("FACE_COP", (200, 156, 120))     # mustache, stern brows
t.rect(2, 5, 6, 6, "brow"); t.rect(9, 5, 13, 6, "brow")
t.rect(3, 7, 6, 8, "eye"); t.rect(9, 7, 12, 8, "eye")
t.rect(7, 8, 8, 10, (160, 110, 90))
t.rect(4, 11, 11, 12, "brow"); t.rect(6, 13, 9, 13, "lip")

t = tile("JACKET", (60, 90, 160))          # zip jacket: collar, zipper, pocket flaps, waistband
t.rect(4, 0, 6, 2, "dark"); t.rect(9, 0, 11, 2, "dark")
t.rect(7, 0, 8, 15, "ink"); t.rect(7, 0, 8, 1, "chrome")
t.rect(1, 9, 5, 10, "ink"); t.rect(10, 9, 14, 10, "ink")
t.rect(0, 14, 15, 15, "dark")

t = tile("HOODIE", (110, 110, 112))        # drawstrings, kangaroo pocket
t.rect(5, 0, 10, 2, "dark")
t.rect(5, 2, 5, 6, "white"); t.rect(10, 2, 10, 6, "white")
t.rect(3, 9, 12, 9, "ink"); t.rect(3, 9, 3, 13, "ink"); t.rect(12, 9, 12, 13, "ink")
t.rect(0, 14, 15, 15, "dark")

t = tile("COP_SHIRT", (40, 46, 70))        # badge, name plate, buttons, belt buckle
t.rect(2, 3, 5, 6, "gold"); t.rect(3, 4, 4, 5, "amber")
t.rect(10, 4, 13, 5, "lgray")
t.rect(7, 0, 8, 13, "navy")
t.rect(0, 13, 15, 15, "ink"); t.rect(6, 13, 9, 15, "chrome")
t.rect(11, 0, 13, 2, "ink")                 # radio mic on the shoulder

t = tile("RAY_COAT", (34, 32, 30))         # long coat: wide lapels, buttons, torn pocket
t.rect(3, 0, 6, 4, "ink"); t.rect(9, 0, 12, 4, "ink")
t.rect(5, 5, 6, 6, "ink"); t.rect(9, 5, 10, 6, "ink")
t.rect(7, 0, 8, 15, "ink")
t.rect(5, 8, 6, 9, "brown"); t.rect(5, 12, 6, 13, "brown")
t.rect(10, 10, 14, 11, (22, 20, 20))
t.noise(["dark", (52, 48, 40)], 19, 12)

t = tile("JEANS", (52, 66, 96))            # leg front: seam + knee wear
t.rect(7, 0, 7, 15, "navy"); t.rect(2, 7, 12, 8, (78, 94, 124)); t.rect(0, 15, 15, 15, "navy")

# ---------------------------------------------------------------- store props
t = tile("REG_SCREEN", "lcd_d", "lcd_d")   # register display: total in green digits
t.frame(0, 0, 15, 15, "ink")
t.text("12.49", 1, 2, "lcd", 0)
t.rect(1, 9, 14, 9, (60, 120, 86)); t.rect(1, 11, 9, 11, (60, 120, 86)); t.rect(1, 13, 11, 13, (60, 120, 86))

t = tile("PUMP_FACE", "cream", "cream")    # pump door: display + price + buttons
t.rect(1, 0, 14, 6, "ink"); t.text("3.49", 2, 1, "amber", 0); t.put(14, 6, "ink")
t.rect(2, 8, 4, 9, "yellow"); t.rect(6, 8, 8, 9, "green"); t.rect(10, 8, 12, 9, "red")
t.rect(3, 11, 7, 14, "dark"); t.rect(4, 12, 6, 13, "lgray")       # keypad
t.rect(10, 11, 12, 11, "ink"); t.rect(9, 13, 13, 14, "gray")    # card slot, receipt
t.noise(["lgray", "gray"], 3, 4)

t = tile("PUMP_HEAD", "red", "red")        # brand header
t.rect(0, 0, 15, 0, "dred"); t.rect(0, 15, 15, 15, "dred")
t.text("LAST", 0, 2, "white", 1); t.text("STOP", 0, 9, "white", 1)

t = tile("CCTV", "cctv_d", "cctv_d")       # 4 camera quadrants, gray-green, noisy
for qx, qy in ((0, 0), (8, 0), (0, 8), (8, 8)):
    t.rect(qx + 1, qy + 1, qx + 6, qy + 6, "cctv")
t.rect(2, 4, 5, 6, "cctv_d"); t.rect(3, 2, 4, 3, "cctv_d")            # pump
t.rect(9, 3, 14, 3, "cctv_d"); t.rect(9, 5, 14, 5, "cctv_d")          # shelves
t.rect(1, 13, 6, 14, "cctv_d"); t.rect(2, 10, 3, 12, "cctv_d")        # back room
t.put(12, 11, "ink"); t.rect(11, 12, 13, 14, "ink")                   # figure in the alley
t.put(1, 1, "neon"); t.put(2, 1, "neon")
t.noise(["lcd_d", (130, 160, 140)], 23, 10)

t = tile("PHOTO", "sepia_l", "white")      # Danny: young man, short dark hair, smiling, cap
t.frame(0, 0, 15, 15, "wood_d")
t.rect(1, 1, 14, 14, "sky")
t.rect(1, 11, 14, 14, "dkgreen")
t.rect(5, 4, 10, 10, "pale"); t.rect(5, 2, 10, 4, "brow"); t.rect(4, 3, 4, 6, "brow")
t.put(6, 6, "eye"); t.put(9, 6, "eye"); t.rect(7, 8, 8, 8, "lip"); t.put(6, 8, "lip"); t.put(9, 8, "lip")
t.rect(3, 11, 12, 14, "red"); t.rect(7, 11, 8, 12, "pale")

t = tile("COFFEE", "ink", "ink")           # coffee machine front: label + buttons + drip
t.rect(1, 1, 14, 4, "dark"); t.text("JOE", 2, 0, "amber", 1)
t.rect(2, 6, 3, 7, "red"); t.rect(6, 6, 7, 7, "lcd"); t.rect(10, 6, 11, 7, "white")
t.rect(13, 6, 13, 7, "neon")
t.rect(3, 10, 12, 10, "steel"); t.rect(6, 11, 9, 11, "steel")
t.rect(0, 15, 15, 15, "dark")

t = tile("BOX", "card", "card")            # stock box side: tape, label, arrows
t.rect(0, 0, 15, 1, "tape"); t.rect(7, 0, 8, 6, "tape")
t.rect(2, 8, 8, 12, "white"); t.rect(3, 9, 7, 9, "ink"); t.rect(3, 11, 6, 11, "gray")
t.put(12, 8, "ink"); t.rect(11, 9, 13, 9, "ink"); t.rect(12, 10, 12, 12, "ink")
t.rect(0, 15, 15, 15, "card_d"); t.noise(["card_d"], 11, 8)

t = tile("TRASHCAN", (70, 74, 70), (70, 74, 70))   # swing flap + THANK YOU
t.rect(2, 1, 13, 6, "ink"); t.rect(3, 2, 12, 5, (52, 56, 52))
t.text("THX", 3, 9, "cream", 1)
t.rect(0, 15, 15, 15, "dark"); t.noise(["dark", "gray"], 5, 6)

t = tile("PHONE_KEYS", (200, 196, 180), (200, 196, 180))
for r in range(4):
    for k in range(3):
        t.rect(3 + k * 4, 3 + r * 3, 4 + k * 4, 4 + r * 3, "dark")
t.rect(2, 0, 13, 1, "lcd_d")

t = tile("PUNCH", (186, 180, 160), (186, 180, 160))   # clock face + card slot
t.rect(3, 1, 12, 9, "white"); t.frame(3, 1, 12, 9, "dark")
t.rect(7, 3, 7, 5, "ink"); t.rect(8, 5, 10, 5, "ink"); t.put(7, 1, "ink"); t.put(12, 5, "ink")
t.rect(3, 12, 12, 13, "ink")

t = tile("BREAKER", (140, 144, 146), (140, 144, 146))   # panel door
t.frame(0, 0, 15, 15, (100, 104, 106))
t.rect(3, 3, 12, 5, "yellow"); t.rect(4, 4, 11, 4, "ink")
t.rect(12, 8, 13, 10, "ink")
t.rect(3, 12, 10, 12, "gray")

t = tile("OPEN", (30, 20, 24), (30, 20, 24))   # neon OPEN
t.frame(0, 2, 15, 13, "amber")
t.text("OPEN", 0, 5, "neon", 1)

t = tile("CLOSED", (40, 70, 130), (40, 70, 130))
t.rect(0, 2, 15, 13, "white"); t.rect(1, 3, 14, 12, (40, 70, 130))
t.text("SHUT", 0, 5, "white", 1)

t = tile("CAR_FRONT", (60, 60, 64))         # grille + headlights (transparent body color)
t.rect(0, 4, 3, 7, "headl"); t.rect(12, 4, 15, 7, "headl")
t.rect(5, 5, 10, 9, "ink"); t.rect(5, 6, 10, 6, "gray"); t.rect(5, 8, 10, 8, "gray")
t.rect(6, 12, 9, 13, "plate")

t = tile("CAR_REAR", (60, 60, 64))
t.rect(0, 4, 3, 7, "taill"); t.rect(12, 4, 15, 7, "taill"); t.rect(1, 5, 2, 6, "neon")
t.rect(13, 5, 14, 6, "neon")
t.rect(5, 9, 10, 12, "plate"); t.rect(6, 10, 9, 10, "blue"); t.rect(6, 11, 8, 11, "ink")

t = tile("CAR_GLASS", "glass", "glass")    # cabin side: windows with black trim pillars, glint
t.rect(0, 0, 15, 1, "dark"); t.rect(0, 14, 15, 15, "dark")
t.rect(0, 2, 1, 13, "dark"); t.rect(7, 2, 8, 13, "dark"); t.rect(14, 2, 15, 13, "dark")
t.rect(2, 3, 3, 3, "glass_l"); t.rect(10, 3, 12, 3, "glass_l"); t.put(2, 4, "glass_l")

t = tile("DUMPSTER", "dkgreen", "dkgreen")
t.rect(0, 0, 15, 2, (30, 60, 38)); t.rect(4, 5, 11, 9, "white"); t.rect(5, 6, 10, 6, "red")
t.rect(5, 8, 9, 8, "ink")
t.noise([(30, 60, 38), "orange", "brown"], 13, 14)

t = tile("BAG", "rubber", "rubber")         # trash bag folds / sheen
t.rect(3, 2, 4, 6, (52, 52, 58)); t.rect(9, 4, 10, 10, (52, 52, 58)); t.rect(5, 11, 7, 12, (44, 44, 50))
t.put(11, 3, (80, 80, 88))

t = tile("CUP", "white", "white")           # paper cup band
t.rect(0, 5, 15, 9, "red"); t.rect(4, 6, 11, 8, "white")
t.rect(6, 7, 9, 7, "brown")

t = tile("MONITOR_OFF", "dark", "dark")     # unpowered CRT
t.rect(1, 1, 14, 14, (30, 34, 34)); t.rect(2, 2, 4, 3, (60, 66, 66))

# ---------------------------------------------------------------- environment
t = tile("LOTTERY", "navy", "navy")        # scratch-off ticket dispenser
for r in range(3):
    for k in range(4):
        c = ["gold", "teal", "pink", "amber"][(r + k) % 4]
        t.rect(k * 4, 2 + r * 5, k * 4 + 2, 5 + r * 5, c)
t.rect(0, 0, 15, 0, "red")

t = tile("GUM", (60, 60, 70), (60, 60, 70))    # gum/candy rack rows
for r in range(4):
    for k in range(5):
        t.rect(k * 3 + 1, r * 4 + 1, k * 3 + 2, r * 4 + 2, ["neon", "lcd", "yellow", "sky", "pink"][(k + r * 2) % 5])
    t.rect(0, r * 4 + 3, 15, r * 4 + 3, "chrome")

t = tile("CHIPS", "steel", "steel")         # chip bags on a wire rack
for r in range(3):
    for k in range(3):
        c = ["red", "yellow", "blue", "green", "orange", "purple"][(r * 3 + k) % 6]
        t.rect(k * 5 + 1, r * 5 + 1, k * 5 + 4, r * 5 + 4, c)
        t.put(k * 5 + 2, r * 5 + 2, "white")
    t.rect(0, r * 5 + 5, 15, r * 5 + 5, "dark")

t = tile("NEWS", "lgray", "lgray")          # newspapers in a rack
t.rect(1, 2, 14, 15, "white"); t.text("NEWS", 0, 3, "ink", 1)
t.rect(2, 9, 8, 13, "gray"); t.rect(10, 9, 13, 9, "gray"); t.rect(10, 11, 13, 11, "gray")
t.rect(10, 13, 13, 13, "gray"); t.rect(0, 0, 15, 1, "red")

t = tile("ATM", (70, 74, 82), (70, 74, 82))
t.text("ATM", 3, 0, "lcd", 1)
t.rect(2, 6, 13, 10, "blue"); t.rect(3, 7, 9, 7, "white"); t.rect(3, 9, 7, 9, (120, 150, 200))
t.rect(5, 12, 10, 15, "steel")
for y in (12, 14):
    for x in (6, 8):
        t.put(x, y, "dark")

t = tile("WET", "yellow", "yellow")         # CAUTION WET FLOOR
t.rect(0, 0, 15, 2, "ink"); t.text("WET", 2, 4, "ink", 1)
t.rect(6, 10, 7, 10, "ink"); t.rect(6, 11, 6, 13, "ink"); t.put(5, 14, "ink"); t.put(8, 13, "ink")
t.rect(9, 14, 13, 14, "ink"); t.put(4, 12, "ink"); t.put(8, 11, "ink")

t = tile("ICE", "white", "white")           # ice chest door
t.rect(0, 0, 15, 15, (196, 210, 220)); t.rect(0, 0, 15, 2, "blue")
t.text("ICE", 2, 5, "blue", 1); t.rect(1, 12, 14, 12, "steel"); t.rect(6, 13, 9, 14, "chrome")
t.noise(["lgray"], 17, 6)

t = tile("AIR", "red", "red")               # air/water pump face
t.text("AIR", 2, 1, "white", 1); t.rect(3, 8, 12, 11, "ink")
t.rect(4, 9, 6, 10, "amber"); t.rect(9, 9, 11, 10, "amber"); t.rect(6, 13, 9, 14, "steel")

t = tile("PRICE_SIGN", "ink", "ink")        # gas price board on the canopy pillar
t.rect(0, 0, 15, 3, "red"); t.text("GAS", 2, -1, "white", 1)
t.text("349", 0, 5, "amber", 1); t.text("369", 0, 11, "amber", 1)

t = tile("ENDCAP_CANS", "red", "dark")      # end cap: soda cases stacked
for r in range(4):
    for k in range(4):
        c = ["red", "blue", "lcd", "red"][(r + k) % 4]
        t.rect(k * 4, r * 4, k * 4 + 2, r * 4 + 2, c)
        t.put(k * 4, r * 4, "chrome")

t = tile("ENDCAP_OIL", "yellow", "lgray")   # motor oil + windshield fluid
for k in range(4):
    t.rect(k * 4, 1, k * 4 + 2, 6, "yellow"); t.rect(k * 4 + 1, 0, k * 4 + 1, 0, "ink")
    t.rect(k * 4, 9, k * 4 + 2, 15, "sky"); t.rect(k * 4 + 1, 8, k * 4 + 1, 8, "red")
    t.put(k * 4 + 1, 3, "ink")

t = tile("FILE_CAB", (110, 112, 104), (110, 112, 104))
for r in range(3):
    t.frame(1, r * 5 + 1, 14, r * 5 + 4, (80, 82, 76)); t.rect(6, r * 5 + 2, 9, r * 5 + 2, "chrome")
    t.rect(6, r * 5 + 3, 9, r * 5 + 3, "white")

t = tile("CRATE", (40, 90, 140), (40, 90, 140))   # plastic milk crate
for x in (0, 5, 10, 15):
    t.rect(x, 0, x, 15, (28, 64, 100))
t.rect(0, 0, 15, 1, (28, 64, 100)); t.rect(0, 14, 15, 15, (28, 64, 100))
for y in range(3, 13, 3):
    t.rect(1, y, 14, y, (28, 64, 100))

t = tile("TIPS", "glass_l", "glass_l")      # tip jar with coins / a dollar
t.rect(2, 3, 13, 6, "white"); t.text("TIP", 2, 2, "ink", 1)
t.rect(1, 10, 14, 15, "lcd_d"); t.rect(3, 11, 5, 12, "gold"); t.rect(9, 12, 11, 13, "chrome")
t.rect(6, 9, 10, 10, "green")

t = tile("TV_STATIC", "gray", "gray")       # (spare) static
t.noise(["white", "dark", "lgray", "ink"], 29, 70)

t = tile("SHOE", "rubber", "ink")
t.rect(0, 11, 15, 15, "lgray")

t = tile("FUSE_OPEN", (140, 144, 146), "dark")   # breaker panel with door open: switch rows
for r in range(6):
    t.rect(3, r * 2 + 2, 6, r * 2 + 2, "lgray"); t.rect(9, r * 2 + 2, 12, r * 2 + 2, "lgray")
t.rect(9, 6, 12, 6, "neon")                       # the tripped main

t = tile("MIRROR", "glass_l", "chrome")
t.rect(1, 1, 14, 14, "glass_l"); t.rect(3, 3, 5, 3, "white"); t.put(3, 4, "white")
t.rect(9, 9, 12, 14, "glass")

t = tile("BOARD", "cream", "cream")         # schedule / notices clipboard
t.rect(5, 0, 10, 1, "chrome")
for y in range(3, 15, 2):
    t.rect(2, y, 13 - (y % 5), y, "gray")

t = tile("STEEL_DOOR", "steel", "steel")    # cabinet / appliance door (spare)
t.frame(0, 0, 15, 15, "gray"); t.rect(12, 6, 13, 9, "chrome")

t = tile("EXIT", (150, 30, 28), "ink")      # lit EXIT sign
t.rect(0, 3, 15, 12, (60, 16, 16)); t.text("EXIT", 0, 5, "neon", 1)

t = tile("SALE", "red", "red")             # end-cap header: 2 FOR $3
t.rect(0, 0, 15, 1, "dred"); t.rect(0, 14, 15, 15, "dred")
t.text("SALE", 0, 2, "white", 1); t.text("2$3", 2, 9, "yellow", 1)

# ---------------------------------------------------------------- write
N = len(TILES)
rows = (N + GRID_W - 1) // GRID_W
W, H = GRID_W * T, rows * T
rgba = bytearray(W * H * 4)
pal = []
for k, (name, base, t) in enumerate(TILES):
    ox, oy = (k % GRID_W) * T, (k // GRID_W) * T
    for y in range(T):
        for x in range(T):
            c = t.px[y][x]
            i = ((oy + y) * W + ox + x) * 4
            if c is None:
                rgba[i:i + 4] = bytes((0, 0, 0, 0))
            else:
                rgba[i:i + 4] = bytes((c[0], c[1], c[2], 255))
                v = (c[0] << 16) | (c[1] << 8) | c[2]
                if v not in pal:
                    pal.append(v)
(HERE / "assets" / "model_tex.png").write_bytes(encode_png(Image(W, H, rgba)))

lines = [
    '"""GENERATED by make_model_tex.py -- do not edit. Model texture tile ids.',
    "",
    "TX_* = 100 + tile index (the code used for side/top colors in model tuples).",
    "TEX_BASE_RGB[tile] = the tile's base color (other faces, transparent texels).",
    "TEX_PAL = every opaque texel color in model_tex.png (0xRRGGBB).",
    '"""',
    "",
    f"N_MTEX_TILES = {N}",
    "MTEX_GRID_W = %d" % GRID_W,
]
for k, (name, base, t) in enumerate(TILES):
    lines.append(f"TX_{name} = {100 + k}")
lines.append("TEX_BASE_RGB = [" + ", ".join(f"({b[0]}, {b[1]}, {b[2]})" for _, b, _ in TILES) + "]")
lines.append("TEX_PAL = [" + ", ".join(str(v) for v in pal) + "]")
(HERE / "models_tex.py").write_text("\n".join(lines) + "\n")
print(f"{N} tiles, {len(pal)} texel colors -> assets/model_tex.png ({W}x{H}), models_tex.py")
