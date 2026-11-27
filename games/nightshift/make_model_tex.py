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
    "/": ["..#", "..#", ".#.", "#..", "#.."], "-": ["...", "...", "###", "...", "..."],
    "Q": ["###", "#.#", "#.#", "###", "..#"], "Z": ["###", "..#", ".#.", "#..", "###"],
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


# ---------------------------------------------------------------- story props + room fill (content pass 2)
# Appended only (tile ids above are stable). Scale notes per tile.
P.update({
    "note_y": (226, 204, 92), "note_yd": (186, 162, 64), "ink_b": (40, 52, 110), "paper": (214, 210, 196),
    "paper_d": (176, 172, 158), "news": (196, 186, 156), "news_d": (150, 140, 112), "rx_or": (204, 112, 36),
    "rx_ord": (150, 74, 24), "plaid_r": (120, 40, 36), "plaid_d": (66, 28, 26), "plaid_g": (58, 70, 48),
    "brass": (176, 146, 72), "brass_d": (120, 96, 44), "copred": (40, 60, 150), "neon_b": (90, 150, 255),
})

t = tile("RADIO", (58, 50, 42), (58, 50, 42))     # counter radio front, ~32 x 16 cm (u: 2 cm, v: 1 cm)
t.frame(0, 0, 15, 15, (36, 30, 26))
for y in range(3, 13, 2):
    t.rect(1, y, 7, y, (30, 26, 22))            # speaker grille slots
t.rect(9, 2, 14, 7, (40, 34, 26)); t.rect(10, 3, 13, 6, "amber"); t.rect(11, 3, 11, 6, "dred")   # dial window + needle
t.rect(9, 9, 10, 10, "lgray"); t.rect(12, 9, 13, 10, "lgray")      # preset buttons
t.rect(9, 12, 10, 14, "chrome"); t.rect(12, 12, 14, 14, "chrome")   # knobs
t.noise([(70, 62, 52)], 41, 6)

t = tile("STICKY", "note_y", "note_y")         # Marla's sticky note, 7.6 cm square, ballpoint
t.rect(0, 0, 15, 2, "note_yd")
t.text("SAM", 1, 3, "ink_b", 1)
for y, x1 in ((10, 13), (12, 11), (14, 12)):
    t.rect(1, y, x1, y, "ink_b")
t.put(12, 4, "ink_b"); t.put(13, 5, "ink_b")
t.put(15, 15, "note_yd"); t.put(14, 15, "note_yd")

t = tile("NOTE_LINED", "paper", "paper")       # Kev's note: lined paper, handwriting, tape at the top
t.rect(5, 0, 10, 1, (200, 196, 160))
for y in range(3, 16, 2):
    t.rect(0, y, 15, y, (176, 186, 200))
t.rect(2, 2, 2, 15, (196, 120, 120))           # margin
for y, x0, x1 in ((4, 3, 12), (6, 3, 14), (8, 3, 9), (10, 3, 13), (12, 3, 11), (14, 8, 12)):
    t.rect(x0, y, x1, y, "ink_b")
    t.put(x0 + 3, y - 1, "ink_b")

t = tile("CLIPPING", "news", "news")           # yellowed newspaper clipping, ~20 x 26 cm
t.rect(0, 0, 15, 2, "news")
t.rect(1, 0, 14, 1, (60, 56, 50))              # masthead
t.rect(1, 3, 14, 4, (30, 28, 26)); t.rect(1, 5, 10, 5, (30, 28, 26))   # headline
t.rect(1, 7, 7, 12, (90, 84, 72)); t.rect(3, 8, 5, 10, (150, 140, 116)); t.rect(2, 11, 6, 12, (70, 64, 56))   # photo
for y in range(7, 16):
    if y % 2 == 1:
        t.rect(9, y, 14, y, "news_d")
for y in (14, 15):
    t.rect(1, y, 7, y, "news_d")
t.put(0, 0, None); t.put(15, 15, None); t.put(15, 0, (200, 196, 160)); t.put(0, 15, (200, 196, 160))
t.noise([(170, 158, 120)], 47, 8)

t = tile("PILL", "rx_or", "rx_or")             # amber pill bottle label (all round), 4 x 7 cm
t.rect(0, 0, 15, 2, "rx_ord")
t.rect(0, 4, 15, 12, "white"); t.rect(1, 5, 9, 5, "ink"); t.rect(1, 7, 13, 7, "gray")
t.rect(1, 9, 11, 9, "gray"); t.rect(1, 11, 6, 11, "red")
t.rect(0, 14, 15, 15, "rx_ord")
t.noise([(120, 100, 60)], 53, 10)              # rain stains

t = tile("RX_BAG", "paper", "paper")           # crumpled pharmacy bag, ~20 cm
t.rect(0, 0, 15, 1, "paper_d")
t.text("RX", 4, 4, "green", 1)
t.rect(3, 11, 12, 11, "paper_d"); t.rect(2, 13, 9, 13, "paper_d")
t.rect(11, 2, 14, 7, "white"); t.rect(12, 3, 13, 3, "gray"); t.rect(12, 5, 13, 5, "gray")   # stapled receipt
t.put(1, 6, "paper_d"); t.put(6, 9, "paper_d"); t.put(13, 12, "paper_d")
t.noise([(150, 140, 120)], 59, 5)

t = tile("SODA_CUP", "white", "white")         # 32 oz fountain cup (all round)
t.rect(0, 3, 15, 4, "red"); t.rect(0, 5, 15, 5, "dred")
for x in range(0, 16, 4):
    t.rect(x, 6, x + 1, 7, "red")
t.rect(3, 9, 12, 11, "red"); t.text("XL", 5, 10, "white", 1)
t.rect(0, 15, 15, 15, "lgray")

t = tile("MAT", (34, 34, 36), (34, 34, 36))    # entrance mat seen at a grazing angle: ribs + border
t.frame(0, 0, 15, 15, (22, 22, 24))
for y in range(2, 14, 2):
    t.rect(2, y, 13, y, (52, 52, 56))
t.noise([(60, 54, 44)], 61, 10)                # tracked-in grit

t = tile("CANDY", (60, 60, 70), (60, 60, 70))  # floor impulse rack: candy bars, 3 shelves
for r in range(3):
    y = r * 5
    for k in range(4):
        c = ["red", "brown", "yellow", "blue", "orange", "purple", "green", "red"][(r * 3 + k) % 8]
        t.rect(k * 4, y + 1, k * 4 + 2, y + 3, c)
        t.put(k * 4 + 1, y + 2, "white")
    t.rect(0, y + 4, 15, y + 4, "chrome")
t.rect(0, 15, 15, 15, "dark")

t = tile("JERKY", (150, 30, 28), (150, 30, 28))   # jerky clip strip / meat-stick tub display
t.rect(0, 0, 15, 2, "dred"); t.text("BEEF", 0, 0, "yellow", 1)
for r in range(3):
    for k in range(3):
        t.rect(k * 5 + 1, 4 + r * 4, k * 5 + 4, 6 + r * 4, ["brown", (120, 72, 40), "card_d"][(r + k) % 3])
        t.put(k * 5 + 2, 5 + r * 4, "white")

t = tile("TOWEL", "steel", "steel")            # paper towel dispenser front
t.frame(0, 0, 15, 15, (96, 100, 106))
t.rect(5, 3, 10, 7, "white"); t.frame(5, 3, 10, 7, "gray")   # window, towels inside
t.rect(3, 11, 12, 12, "dark"); t.rect(6, 13, 9, 15, "white")  # slot + a towel hanging out
t.rect(13, 4, 14, 8, "dark")                    # key lock

t = tile("BEDROLL", "plaid_r", "plaid_r")      # wool plaid blanket / sleeping bag
for k in range(0, 16, 5):
    t.rect(k, 0, k + 1, 15, "plaid_d"); t.rect(0, k, 15, k + 1, "plaid_d")
for k in range(3, 16, 5):
    t.rect(k, 0, k, 15, "plaid_g"); t.rect(0, k, 15, k, "plaid_g")
t.noise([(90, 36, 32), (48, 44, 40)], 67, 14)

t = tile("NEWS_BOX", (40, 70, 130), (40, 70, 130))   # coin-op newspaper box, window with today's paper
t.rect(0, 0, 15, 2, (28, 50, 96)); t.text("NEWS", 0, 0, "white", 1)
t.rect(1, 4, 14, 12, "chrome"); t.rect(2, 5, 13, 11, "news")
t.rect(3, 5, 12, 5, (40, 36, 32)); t.rect(3, 7, 12, 7, (30, 28, 26)); t.rect(3, 9, 7, 11, (110, 104, 90))
t.rect(9, 9, 12, 9, "news_d"); t.rect(9, 11, 12, 11, "news_d")
t.rect(10, 13, 13, 14, "steel"); t.put(11, 14, "ink")   # coin slot

t = tile("STAFF_PHOTO", "sepia_l", "wood_d")   # framed staff photo: station front, three people in red
t.rect(1, 1, 14, 14, (110, 130, 150))           # sky
t.rect(1, 2, 14, 4, "red"); t.rect(1, 5, 14, 6, "cream")   # canopy + fascia
t.rect(1, 11, 14, 14, (90, 88, 84))             # pavement
for k, x in enumerate((3, 7, 11)):
    t.rect(x, 8, x + 1, 12, "red"); t.rect(x, 7, x + 1, 7, "pale")
t.put(4, 6, "brow"); t.put(11, 6, (150, 148, 144))   # the tall one (Ray) gray, the young one dark
t.rect(7, 13, 8, 13, (60, 50, 40))
t.noise([(150, 128, 96)], 71, 8)               # faded

t = tile("CERT", "brass", "wood_d")            # service plaque: 20 YRS on brass
t.rect(1, 1, 14, 14, "brass")
t.frame(2, 2, 13, 13, "brass_d")
t.text("20", 4, 3, "ink", 1); t.text("YRS", 2, 9, "brass_d", 1)
t.put(3, 3, "white")

t = tile("KEY_BOARD", "wood", "wood")          # key hook board (keys are separate parts)
t.rect(0, 0, 15, 0, "wood_d"); t.rect(0, 15, 15, 15, "wood_d")
t.text("KEYS", 0, 1, "cream", 1)
for x in (2, 7, 12):
    t.rect(x, 8, x + 1, 9, "chrome")
t.noise(["wood_d"], 73, 8)

t = tile("FIRE_EXT", "red", "red")             # extinguisher body label (all round), 15 cm wide
t.rect(0, 0, 15, 1, "dred")
t.rect(2, 4, 13, 11, "white"); t.rect(3, 5, 12, 6, "red"); t.rect(3, 8, 10, 8, "ink"); t.rect(3, 10, 8, 10, "gray")
t.rect(0, 14, 15, 15, "dred")

t = tile("EMERG", "white", "white")            # emergency light battery box front
t.frame(0, 0, 15, 15, "lgray")
t.rect(2, 3, 13, 5, "red")
t.rect(2, 8, 13, 9, "lgray")
t.rect(3, 12, 4, 13, "neon"); t.rect(7, 12, 9, 13, "gray")    # charge LED + test button

t = tile("COP_DOOR", "white", "white")         # trooper car door: star + STATE
t.rect(0, 0, 15, 1, "navy")
t.rect(6, 3, 9, 8, "gold"); t.rect(5, 5, 10, 6, "gold"); t.put(7, 4, "amber"); t.put(8, 7, "amber")
t.text("STATE", -1, 10, "navy", 0)
t.rect(0, 15, 15, 15, "navy")

t = tile("POLE_SIGN", "red", "red")            # tall road sign box: LAST STOP 24/7 (lit)
t.rect(0, 0, 15, 15, "red"); t.rect(0, 0, 15, 0, "dred"); t.rect(0, 15, 15, 15, "dred")
t.rect(1, 1, 14, 6, "white")
t.text("LAST", 0, 1, "dred", 1)
t.text("STOP", 0, 8, "white", 1)
t.rect(0, 14, 15, 14, "yellow")

t = tile("POLE_PRICE", "ink", "ink")           # price panel under the pole sign
t.rect(0, 0, 15, 0, "white")
t.rect(0, 7, 15, 7, "white")
t.text("349", 4, 1, "amber", 1); t.text("369", 4, 9, "amber", 1)
t.rect(0, 1, 2, 5, "green"); t.rect(0, 9, 2, 13, "blue")

for n in range(1, 5):                           # pump number plates (all sides), ~30 cm square
    t = tile("PUMP_N%d" % n, "white", "white")
    t.frame(0, 0, 15, 15, "red"); t.frame(1, 1, 14, 14, "dred")
    g = F[str(n)]
    for r in range(5):
        for k in range(3):
            if g[r][k] == "#":
                t.rect(3 + k * 3, 3 + r * 2, 5 + k * 3, 4 + r * 2, "ink")

t = tile("ROUTE9", "white", (24, 70, 40))      # state route shield on a green backing
t.rect(2, 1, 13, 14, "white"); t.frame(2, 1, 13, 14, "ink")
t.put(2, 1, (24, 70, 40)); t.put(13, 1, (24, 70, 40)); t.put(2, 14, (24, 70, 40)); t.put(13, 14, (24, 70, 40))
t.text("RT", 4, 2, "ink", 1)
g = F["9"]
for r in range(5):
    for k in range(3):
        if g[r][k] == "#":
            t.rect(5 + k * 2, 8 + r, 6 + k * 2, 8 + r, "ink")

t = tile("SHRINK", (150, 112, 66), "card")     # shrink-wrapped cases on a pallet
for x in (0, 8):
    for y in (0, 8):
        t.frame(x, y, x + 7, y + 7, "card_d")
        t.rect(x + 2, y + 3, x + 5, y + 4, ["red", "blue", "white", "green"][(x + y) // 8 % 4])
for k in range(0, 16, 3):
    t.put(k, (k * 5) % 16, (214, 210, 200)); t.put((k * 7) % 16, k, (200, 196, 186))   # wrap glints

t = tile("CANS", (150, 140, 120), (150, 140, 120))   # canned food / beans labels (shed shelf)
for k in range(4):
    t.rect(k * 4, 2, k * 4 + 2, 13, ["red", "green", "orange", "blue"][k])
    t.rect(k * 4, 1, k * 4 + 2, 1, "chrome"); t.rect(k * 4, 14, k * 4 + 2, 14, "chrome")
    t.rect(k * 4, 6, k * 4 + 2, 8, "cream")

t = tile("CALENDAR_SM", "white", "white")      # small desk calendar / planner page
t.rect(0, 0, 15, 3, "red"); t.text("OCT", 2, -1, "white", 1)
for y in range(5, 15, 3):
    for x in range(1, 15, 3):
        t.rect(x, y, x + 1, y + 1, "lgray")
t.frame(9, 11, 12, 14, "ink_b")                # a day circled

t = tile("OLD_SCHED", (196, 184, 140), (196, 184, 140))   # yellowed old schedule, Friday circled over and over
t.rect(0, 0, 15, 2, (150, 140, 104)); t.rect(1, 1, 12, 1, (60, 56, 48))
for r in range(5):
    y = 4 + r * 2
    t.rect(1, y, 2, y, (60, 56, 48)); t.rect(5, y, 6, y, (90, 84, 70)); t.rect(10, y, 11, y, (60, 56, 48))
t.rect(0, 3, 15, 3, (170, 160, 120))
t.frame(8, 11, 14, 13, (150, 30, 28)); t.frame(9, 10, 13, 14, (150, 30, 28)); t.put(14, 10, (150, 30, 28))
t.noise([(176, 160, 110), (150, 136, 96)], 79, 9)
t.put(0, 15, None); t.put(15, 0, None)

# =========================================================================================
# ROUND 3 tiles (MODELS agent): people, jobs, road, anomalies, story items, checkout POV art.
# Checkout/inspect POV art (ITEM_*, PACK_*, BILL_*, COINS, SCANNER) is drawn front-on and
# centered so ui can stamp a tile scaled up (MTEX rows: v = 0 top).
# =========================================================================================
P.update({
    "crayon_r": (200, 50, 40), "crayon_b": (50, 90, 190), "crayon_y": (230, 190, 40), "crayon_g": (60, 150, 60),
    "rain_y": (238, 196, 30), "silver": (176, 178, 182), "silver_d": (130, 132, 138), "bill": (150, 170, 130),
    "bill_d": (70, 100, 70), "beer": (196, 150, 50), "energy": (60, 200, 90), "menthol": (40, 130, 80),
    "sunglass": (16, 14, 18), "lipstick": (170, 40, 60), "flush": (206, 120, 100), "skin_kid": (230, 186, 150),
    "pencil": (80, 78, 76), "ply": (190, 160, 110), "ply_d": (150, 120, 80), "bluesky": (110, 150, 196),
})

# --- faces (transparent = skin of the head part) ---
t = tile("FACE_KAREN", (214, 170, 132))     # big black sunglasses pushed up? no: on, red lips, blush
t.rect(1, 5, 14, 5, "ink"); t.rect(1, 6, 6, 9, "sunglass"); t.rect(9, 6, 14, 9, "sunglass"); t.rect(7, 6, 8, 6, "ink")
t.put(2, 6, (90, 90, 100)); t.put(10, 6, (90, 90, 100))
t.rect(7, 9, 8, 10, (170, 120, 96)); t.rect(5, 12, 10, 13, "lipstick"); t.rect(6, 12, 9, 12, (200, 70, 90))
t = tile("FACE_TRUCKER", (198, 150, 110))   # heavy brows, brown mustache + chin beard
t.rect(2, 5, 6, 6, "brow"); t.rect(9, 5, 13, 6, "brow")
t.rect(3, 7, 5, 8, "eye"); t.rect(10, 7, 12, 8, "eye"); t.rect(7, 8, 8, 10, (160, 110, 84))
t.rect(3, 11, 12, 12, (88, 60, 40)); t.rect(2, 12, 13, 15, (100, 70, 46)); t.rect(6, 13, 9, 13, "lip")
t.noise([(70, 48, 32)], 41, 15)
t = tile("FACE_KID", (230, 186, 150))       # big eyes, freckles, gap smile
t.rect(2, 6, 6, 9, "eye_w"); t.rect(9, 6, 13, 9, "eye_w"); t.rect(3, 7, 5, 9, "eye"); t.rect(10, 7, 12, 9, "eye")
t.put(3, 7, "white"); t.put(10, 7, "white")
for x, y in ((2, 11), (4, 10), (11, 10), (13, 11)):
    t.put(x, y, (176, 110, 80))
t.rect(5, 12, 10, 13, "lip"); t.put(7, 12, (60, 30, 30))
t = tile("FACE_OLD", (226, 182, 142))       # white brows, glasses, wrinkles, thin mouth
t.rect(2, 4, 6, 4, "lgray"); t.rect(9, 4, 13, 4, "lgray")
t.frame(2, 6, 6, 9, "ink"); t.frame(9, 6, 13, 9, "ink"); t.rect(7, 7, 8, 7, "ink")
t.rect(4, 7, 4, 8, "eye"); t.rect(11, 7, 11, 8, "eye")
t.rect(7, 9, 8, 11, (176, 128, 100)); t.rect(4, 13, 11, 13, (150, 96, 80))
t.rect(2, 11, 3, 11, (180, 136, 106)); t.rect(12, 11, 13, 11, (180, 136, 106)); t.rect(3, 2, 12, 2, (196, 154, 120))
t = tile("FACE_DRUNK", (214, 170, 132))     # half-closed eyes, flushed cheeks, red nose, lopsided grin
t.rect(2, 6, 6, 6, "brow"); t.rect(9, 5, 13, 5, "brow")
t.rect(3, 7, 6, 7, "eye"); t.rect(9, 7, 12, 8, "eye"); t.rect(9, 7, 12, 7, (150, 100, 80))
t.rect(1, 9, 4, 11, "flush"); t.rect(11, 9, 14, 11, "flush"); t.rect(6, 8, 9, 11, (200, 90, 80))
t.rect(5, 13, 11, 13, "lip"); t.put(11, 12, "lip")
t = tile("FACE_BLANK", (214, 170, 132))     # nothing: smooth skin, a faint shadow where eyes should be
t.rect(3, 7, 5, 7, None); t.put(7, 10, None)
t.rect(2, 6, 13, 6, None)
t.px[7][3] = None
t = tile("FACE_STRETCH", (214, 170, 132))   # features pulled down: black eye pits, long open mouth
t.rect(3, 3, 5, 8, "ink"); t.rect(10, 3, 12, 8, "ink"); t.rect(3, 9, 4, 10, (90, 60, 50)); t.rect(11, 9, 12, 10, (90, 60, 50))
t.rect(7, 6, 8, 9, (170, 120, 96))
t.rect(6, 10, 9, 15, (30, 14, 14)); t.rect(5, 11, 5, 14, "lip"); t.rect(10, 11, 10, 14, "lip")
t = tile("FACE_GRIN", (214, 170, 132))      # wide staring eyes, a smile ear to ear, too many teeth
t.rect(2, 5, 6, 8, "eye_w"); t.rect(9, 5, 13, 8, "eye_w"); t.rect(4, 6, 4, 7, "eye"); t.rect(11, 6, 11, 7, "eye")
t.rect(0, 11, 15, 13, (40, 16, 16)); t.rect(1, 11, 14, 12, "white")
for x in range(1, 15, 2):
    t.put(x, 12, (150, 140, 120))
t.put(0, 10, "lip"); t.put(15, 10, "lip")
t = tile("FLANNEL", "plaid_r", "plaid_r")   # trucker shirt: red/black check, buttons, pocket
for k in range(0, 16, 4):
    t.rect(k, 0, k + 1, 15, "plaid_d"); t.rect(0, k, 15, k + 1, "plaid_d")
t.rect(7, 0, 8, 15, (30, 20, 20)); t.rect(2, 3, 5, 5, (140, 50, 44)); t.rect(0, 14, 15, 15, "ink")
t = tile("CARDIGAN", (150, 120, 130))       # Karen's cardigan over a blouse: open front, buttons, a brooch
t.rect(5, 0, 10, 15, (226, 216, 200)); t.rect(5, 0, 5, 15, (110, 84, 94)); t.rect(10, 0, 10, 15, (110, 84, 94))
t.put(3, 4, "gold"); t.rect(0, 14, 15, 15, (110, 84, 94)); t.put(7, 1, "gold"); t.put(8, 1, "gold")
t = tile("SCRUBS", (80, 130, 140))          # nurse scrub top: V neck, chest pocket with pens, badge
t.rect(5, 0, 10, 0, None); t.rect(6, 1, 9, 1, None); t.rect(7, 2, 8, 2, None)
t.rect(10, 4, 13, 7, (60, 104, 112)); t.rect(11, 2, 11, 5, "ink"); t.rect(12, 2, 12, 5, "red")
t.rect(2, 4, 5, 6, "white"); t.rect(3, 5, 4, 5, "blue")
t = tile("FACE_SHADOW", "ink", "ink")       # the tall figure: no face, just a darker oval
t.rect(3, 3, 12, 14, (8, 8, 10))

# --- jobs / store ---
t = tile("SCRATCH", "rain_y", "rain_y")     # scratch card: LUCKY 7, red 7s, silver scratch panel
t.rect(0, 0, 15, 3, "red"); t.text("777", 2, -1, "rain_y", 2)
t.rect(1, 5, 14, 13, "silver"); t.noise(["silver_d"], 61, 25)
t.rect(0, 15, 15, 15, "red"); t.put(1, 14, "ink"); t.put(14, 14, "ink")
t = tile("SCRATCHED", "rain_y", "rain_y")   # scratched: $ amounts revealed, silver flakes left
t.rect(0, 0, 15, 3, "red"); t.text("777", 2, -1, "rain_y", 2)
t.rect(1, 5, 14, 13, (238, 232, 210)); t.text("$5", 1, 6, "red", 1); t.text("$5", 9, 6, "red", 1)
t.noise(["silver"], 63, 8); t.rect(0, 15, 15, 15, "red")
t = tile("LOTTO_CASE", "navy", "navy")      # dispenser front: header + 4 bins of fanned tickets
t.rect(0, 0, 15, 3, "red"); t.text("LOTO", 0, -1, "white", 1)
for k, c in enumerate(("rain_y", "crayon_g", "crayon_b", "pink")):
    x = k * 4
    t.rect(x, 5, x + 2, 13, c); t.rect(x, 9, x + 2, 9, "ink"); t.put(x + 1, 6, "red")
    t.rect(x, 14, x + 2, 14, "chrome")
t = tile("LOTTO_EMPTY", "navy", "navy")
t.rect(0, 0, 15, 3, "red"); t.text("LOTO", 0, -1, "white", 1)
for k in range(4):
    t.rect(k * 4, 5, k * 4 + 2, 13, "ink"); t.rect(k * 4, 14, k * 4 + 2, 14, "chrome")
t.rect(4, 12, 6, 13, "rain_y")
t = tile("CIGS", (60, 52, 46), (60, 52, 46))   # cigarette wall: 4 rows x 4 packs (REDS, GOLDS, MENTHOL, SAVER)
for r, (c, band) in enumerate((("red", "white"), ("gold", "white"), ("menthol", "white"), ("lgray", "blue"))):
    for k in range(4):
        x, y = k * 4, r * 4
        t.rect(x, y, x + 2, y + 2, band); t.rect(x, y, x + 2, y, c); t.rect(x, y + 2, x + 2, y + 2, c)
    t.rect(0, r * 4 + 3, 15, r * 4 + 3, "ink")
t = tile("CIGS_EMPTY", (60, 52, 46), (60, 52, 46))
for r in range(4):
    t.rect(0, r * 4 + 3, 15, r * 4 + 3, "ink")
    t.rect(0, r * 4, 15, r * 4 + 2, (36, 32, 30))
t.rect(4, 4, 6, 6, "white"); t.rect(4, 4, 6, 4, "gold"); t.rect(12, 12, 14, 14, "blue")
t = tile("PUMP_CONSOLE", (40, 44, 48), (40, 44, 48))   # pump console screen: 4 pumps, status lights, keys
t.rect(0, 0, 15, 8, "lcd_d")
for k in range(4):
    t.text(str(k + 1), k * 4, 0, "lcd", 0); t.rect(k * 4, 6, k * 4 + 2, 7, "lcd" if k != 3 else "amber")
for k in range(4):
    t.rect(k * 4, 10, k * 4 + 2, 11, "lgray"); t.rect(k * 4, 13, k * 4 + 2, 14, ("green", "red", "yellow", "lgray")[k])
t = tile("PUMP_CONSOLE_OFF", (40, 44, 48), (40, 44, 48))
t.rect(0, 0, 15, 8, "lcd_d")
for k in range(4):
    t.text(str(k + 1), k * 4, 0, (60, 120, 86), 0); t.rect(k * 4, 6, k * 4 + 2, 7, "red")
for k in range(4):
    t.rect(k * 4, 10, k * 4 + 2, 11, "lgray"); t.rect(k * 4, 13, k * 4 + 2, 14, ("green", "red", "yellow", "lgray")[k])
t = tile("HOTDOG_SIGN", "red", "red")       # roller grill header: HOT DOGS 2/$3
t.text("HOT", 2, 1, "rain_y", 1); t.text("DOGS", 0, 8, "white", 1); t.rect(0, 14, 15, 15, "dred")
t = tile("CLOCK_214", "white", None)        # wall clock face (round on a square tile), hands at 2:14
for y in range(16):
    for x in range(16):
        d = (x - 7.5) ** 2 + (y - 7.5) ** 2
        if d <= 60:
            t.put(x, y, "white" if d < 44 else "ink")
for x, y in ((7, 1), (8, 1), (14, 7), (14, 8), (7, 14), (8, 14), (1, 7), (1, 8)):
    t.put(x, y, "ink")
t.rect(8, 7, 11, 7, "ink"); t.put(11, 6, "ink")      # hour hand -> 2
t.rect(8, 8, 13, 8, "ink"); t.put(12, 9, "ink")      # minute hand -> 14 min (just past the 3)
t.put(7, 7, "red"); t.put(8, 8, "red")
t = tile("CLOCK_OK", "white", None)         # normal clock (10:50-ish) for the store wall
for y in range(16):
    for x in range(16):
        d = (x - 7.5) ** 2 + (y - 7.5) ** 2
        if d <= 60:
            t.put(x, y, "white" if d < 44 else "ink")
t.rect(4, 5, 7, 7, "ink"); t.rect(8, 2, 8, 7, "ink"); t.put(7, 7, "red")
t = tile("GRAFFITI", (150, 150, 140))       # marker on the stall (transparent = stall color)
for y in range(16):
    for x in range(16):
        t.put(x, y, None)
t.text("RAY", 1, 1, "ink", 1); t.text("WAS", 2, 8, (40, 52, 110), 1)
t.rect(0, 14, 9, 14, "red"); t.put(13, 2, "ink"); t.put(14, 3, "ink"); t.put(13, 4, "ink")
t = tile("MIRROR_GRIME", "glass_l", "chrome")   # smeared, spotted mirror: "WIPE ME" finger-written
t.rect(1, 1, 14, 14, "glass_l"); t.noise([(140, 150, 140), (120, 124, 110)], 71, 30)
t.text("WIPE", 0, 4, (176, 186, 190), 1); t.rect(2, 11, 12, 12, (130, 136, 124))
t = tile("HANDPRINT", "glass", None)        # wet small handprint (transparent = whatever is behind)
t.rect(5, 8, 10, 13, (150, 170, 186)); t.rect(4, 9, 4, 12, (150, 170, 186))
for k, (x, h) in enumerate(((4, 5), (6, 3), (8, 3), (10, 4))):
    t.rect(x, h, x, 7, (150, 170, 186))
t.rect(11, 9, 12, 10, (150, 170, 186)); t.put(7, 14, (120, 140, 160)); t.put(8, 15, (120, 140, 160))
t = tile("DOOR_OAK", (148, 106, 66), (148, 106, 66))   # interior door: two panels, knob, kick plate
t.frame(2, 1, 13, 6, (110, 76, 46)); t.frame(2, 8, 13, 13, (110, 76, 46))
t.rect(12, 7, 13, 8, "chrome"); t.rect(0, 15, 15, 15, (90, 90, 92)); t.noise([(130, 92, 56)], 73, 10)
t = tile("LOST_FOUND", "card", "card")      # LOST / FOUND marker label on a box
t.rect(0, 0, 15, 15, "card"); t.rect(1, 2, 14, 13, "white")
t.text("LOST", 1, 2, "ink", 0); t.text("FOUND", 0, 8, "ink", 0)
t = tile("ID_CARD", (150, 180, 200), (150, 180, 200))   # driver license: photo, name lines, DOB in red
t.rect(0, 0, 15, 2, "blue"); t.rect(1, 4, 5, 10, "pale"); t.rect(2, 4, 4, 5, "brow"); t.put(2, 7, "eye"); t.put(4, 7, "eye")
t.rect(7, 4, 14, 4, "ink"); t.rect(7, 6, 12, 6, "ink"); t.text("09", 7, 9, "red", 0); t.rect(1, 13, 14, 13, "ink")
t = tile("DRAWING", "white", "white")       # crayon: house, sun, a man and a small boy holding hands
t.rect(0, 0, 15, 15, (234, 230, 218))
t.rect(12, 1, 14, 3, "crayon_y"); t.put(11, 1, "crayon_y"); t.put(15, 3, "crayon_y")
t.rect(1, 6, 6, 11, "crayon_r"); t.put(2, 5, "crayon_r"); t.rect(3, 4, 4, 4, "crayon_r"); t.put(5, 5, "crayon_r"); t.rect(3, 9, 4, 11, "crayon_b")
t.rect(9, 6, 9, 12, "ink"); t.rect(8, 4, 10, 5, "ink"); t.rect(8, 8, 12, 8, "ink")   # dad
t.rect(13, 9, 13, 12, "crayon_b"); t.put(13, 8, "crayon_y"); t.rect(12, 9, 12, 9, "rain_y")   # boy in yellow
t.rect(0, 13, 15, 14, "crayon_g"); t.text("DAD", 1, 0, "crayon_b", 1)
t = tile("MISSING", "white", "white")       # MISSING poster: red header, kid photo, text lines
t.rect(0, 0, 15, 15, (226, 222, 210)); t.rect(0, 0, 15, 4, "red"); t.text("LOST", 1, 0, "white", 0)
t.rect(4, 6, 11, 11, "sepia_l"); t.rect(6, 6, 9, 7, "brow"); t.rect(6, 8, 9, 10, "skin_kid"); t.rect(5, 10, 10, 11, "rain_y")
t.rect(2, 13, 13, 13, "ink"); t.rect(4, 15, 11, 15, "gray")
t = tile("ROAD_SIGN", "white", "white")     # SPEED LIMIT 45
t.frame(0, 0, 15, 15, "ink"); t.rect(1, 1, 14, 14, "white")
t.text("SPD", 2, 1, "ink", 1); t.text("45", 3, 8, "ink", 2)
t = tile("RTE_ARROW", (24, 70, 40), (24, 70, 40))   # green guide sign: arrow + 9 + miles
t.frame(0, 0, 15, 15, "white"); t.text("9", 2, 2, "white"); t.rect(7, 4, 13, 4, "white"); t.put(12, 3, "white"); t.put(12, 5, "white")
t.text("MI", 2, 9, "white", 1); t.text("2", 11, 9, "white")
t = tile("TRUCK_SIDE", "white", "white")    # box truck / trailer side: PINE  DIST stripe
t.rect(0, 0, 15, 15, (210, 208, 200)); t.rect(0, 10, 15, 12, (40, 110, 60))
t.text("PINE", 0, 3, (40, 110, 60), 1); t.rect(0, 14, 15, 15, (150, 150, 146))
t = tile("ROLL_DOOR", "steel", "steel")     # truck roll-up door: slats + handle
for y in range(0, 16, 2):
    t.rect(0, y, 15, y, (110, 114, 118))
t.rect(6, 13, 9, 13, "ink")
t = tile("SPRAY_LABEL", (60, 150, 200), (60, 150, 200))   # spray bottle label
t.rect(0, 4, 15, 11, "white"); t.text("CLN", 2, 5, "blue", 1)

# --- delivery + back-room shelf labels ---
for name, word, c in (("SNACKS", "SNAX", "orange"), ("DRINKS", "SODA", "blue"), ("CIGS", "CIGS", "red"),
                      ("PAPER", "PAPR", "gray"), ("CLEAN", "CLNG", "teal")):
    t = tile("LBL_" + name, "white", "white")       # shelf sign / box label: colored band + word
    t.rect(0, 0, 15, 15, (226, 222, 210)); t.rect(0, 0, 15, 3, c); t.rect(0, 12, 15, 15, c)
    t.text(word, 0, 5, "ink", 1)
t = tile("BOX_RAY", "card", "card")         # box addressed in a child's crayon: RAY
t.rect(0, 0, 15, 1, "tape"); t.text("RAY", 2, 5, "crayon_r", 1); t.rect(2, 12, 6, 12, "crayon_b"); t.put(9, 11, "crayon_y")
t.noise(["card_d"], 83, 8)
t = tile("DANNY_BOX", "card", "card")       # box of Danny's things: DANNY in marker, cap peeking
t.rect(0, 0, 15, 1, "tape"); t.text("DAN", 0, 4, "ink", 1); t.text("NY", 4, 10, "ink", 1); t.noise(["card_d"], 85, 8)
t = tile("PLYWOOD", "ply", "ply")             # sheet of plywood: soft wavy grain, a knot, stamped edge
for x0, y in ((0, 3), (5, 4), (10, 3), (2, 9), (8, 10), (12, 9), (1, 13), (9, 14)):
    t.rect(x0, y, x0 + 4, y, (184, 155, 106))
t.rect(6, 6, 7, 7, (140, 110, 70)); t.rect(0, 0, 15, 0, (206, 178, 128)); t.rect(0, 15, 15, 15, (160, 130, 86))

# --- story items (inspect POV art too) ---
t = tile("STAFF_1986", "sepia_l", "wood_d")   # 1986: young Ray in a red shirt, a woman, baby in arms, store behind
t.frame(0, 0, 15, 15, "wood_d"); t.rect(1, 1, 14, 6, "sepia"); t.rect(1, 2, 14, 3, "red")
t.rect(3, 7, 5, 9, "pale"); t.rect(3, 6, 5, 6, "brow"); t.rect(2, 10, 6, 14, "red")
t.rect(9, 7, 11, 9, "pale"); t.rect(9, 6, 11, 6, (150, 110, 60)); t.rect(8, 10, 12, 14, (90, 120, 150)); t.rect(9, 11, 10, 12, "white")
t.text("86", 11, 1, "white", 0)
t = tile("DANNY_KID", "sky", "wood_d")      # Danny at 6 in a yellow raincoat at the pumps
t.frame(0, 0, 15, 15, "wood_d"); t.rect(1, 1, 14, 14, (70, 80, 96)); t.rect(1, 11, 14, 14, (60, 60, 64))
t.rect(11, 3, 13, 12, "red"); t.rect(11, 4, 13, 6, "cream")
t.rect(5, 4, 8, 6, "skin_kid"); t.rect(4, 3, 9, 3, "rain_y"); t.rect(4, 4, 4, 6, "rain_y"); t.rect(9, 4, 9, 6, "rain_y")
t.rect(4, 7, 9, 12, "rain_y"); t.rect(5, 13, 5, 14, "ink"); t.rect(8, 13, 8, 14, "ink"); t.put(6, 5, "eye"); t.put(7, 5, "eye")
t = tile("DANNY_TEEN", "sepia_l", "wood_d")   # Danny at 18 behind the counter, store shirt, name tag
t.frame(0, 0, 15, 15, "wood_d"); t.rect(1, 1, 14, 9, (100, 90, 70)); t.rect(1, 10, 14, 14, (120, 100, 80))
t.rect(5, 3, 9, 7, "pale"); t.rect(5, 2, 9, 3, "brow"); t.put(6, 5, "eye"); t.put(8, 5, "eye")
t.rect(3, 8, 11, 14, "red"); t.rect(8, 10, 10, 10, "white"); t.rect(1, 12, 14, 14, (150, 120, 90))
t.text("97", 11, 1, "white", 0)
t = tile("HITRUN", "white", "white")        # 1998 hit-and-run flyer: DID YOU SEE, car sketch, phone tabs
t.rect(0, 0, 15, 15, (232, 226, 200)); t.text("SEE", 2, 0, "red", 1)
t.rect(2, 7, 13, 9, "ink"); t.rect(4, 6, 10, 6, "ink"); t.put(4, 10, "ink"); t.put(11, 10, "ink")
t.rect(1, 12, 14, 12, "gray")
for x in range(0, 16, 3):
    t.rect(x, 14, x + 1, 15, "ink_b")
t = tile("EMP_MONTH", "white", "wood_d")    # EMPLOYEE OF THE MONTH: Ray, 1979, red shirt, mustache
t.frame(0, 0, 15, 15, "gold"); t.rect(1, 1, 14, 3, "red"); t.text("EMP", 2, -1, "white", 1)
t.rect(5, 5, 10, 10, "pale"); t.rect(5, 4, 10, 5, "brow"); t.put(6, 7, "eye"); t.put(9, 7, "eye"); t.rect(6, 9, 9, 9, "brow")
t.rect(3, 11, 12, 14, "red"); t.text("R", 7, 10, "white")
t = tile("BIRTHDAY", (180, 210, 230), (180, 210, 230))   # card: balloons + HAPPY 7, crayon signature
t.rect(1, 1, 14, 14, (200, 226, 240)); t.rect(2, 2, 4, 5, "red"); t.rect(6, 1, 8, 4, "rain_y"); t.rect(10, 2, 12, 5, "crayon_g")
t.rect(3, 6, 3, 8, "ink"); t.rect(7, 5, 7, 8, "ink"); t.rect(11, 6, 11, 8, "ink"); t.text("7", 6, 9, "red"); t.rect(2, 14, 12, 14, "crayon_b")
t = tile("BADGE", "white", "white")         # Ray's old employee badge: LAST STOP, photo, MGR
t.rect(0, 0, 15, 15, (210, 206, 192)); t.rect(0, 0, 15, 3, "red"); t.text("MGR", 2, -1, "white", 1)
t.rect(2, 5, 7, 11, "pale"); t.rect(2, 5, 7, 6, "brow"); t.put(3, 8, "eye"); t.put(6, 8, "eye"); t.rect(3, 10, 6, 10, "brow")
t.text("RAY", 0, 10, "ink", 1) if False else None
t.rect(9, 6, 14, 6, "ink"); t.rect(9, 8, 13, 8, "ink"); t.rect(9, 10, 14, 10, "ink"); t.rect(1, 13, 14, 14, "gold")
t = tile("RECEIPT", "white", "white")       # receipt: every line says 2:14
t.rect(0, 0, 15, 15, (236, 234, 226)); t.rect(2, 0, 13, 0, "gray")
for y in (2, 8):
    t.text("2", 1, y, "ink"); t.put(5, y + 1, "ink"); t.put(5, y + 3, "ink"); t.text("14", 7, y, "ink", 1)
t.rect(1, 14, 14, 14, "gray")
t = tile("WITNESS", "white", "white")       # sheriff poster: WITNESS WANTED, star, date, phone
t.rect(0, 0, 15, 15, (230, 226, 214)); t.rect(0, 0, 15, 5, "navy"); t.text("WIT", 2, 0, "white", 1)
t.rect(6, 6, 9, 9, "gold"); t.put(7, 5, "gold"); t.put(5, 7, "gold"); t.put(10, 7, "gold")
t.rect(1, 11, 14, 11, "ink"); t.rect(1, 13, 10, 13, "ink"); t.rect(1, 15, 12, 15, "red")
t = tile("LOGBOOK", (40, 52, 70), (40, 52, 70))   # night log, open: dates + a line scrawled hard
t.rect(0, 0, 7, 15, "paper"); t.rect(8, 0, 15, 15, "paper"); t.rect(7, 0, 8, 15, "paper_d")
for y in range(1, 15, 2):
    t.rect(1, y, 6, y, "ink_b"); t.rect(9, y, 13 if y < 11 else 10, y, "ink_b")
t.rect(9, 11, 14, 12, "red")
t = tile("LETTER", "paper", "paper")        # sheriff's letter: star letterhead, CASE CLOSED stamp
t.rect(6, 0, 9, 3, "gold"); t.rect(1, 5, 14, 5, "ink"); t.rect(1, 7, 12, 7, "ink"); t.rect(1, 9, 13, 9, "ink")
t.frame(2, 11, 13, 14, "red"); t.rect(4, 12, 11, 13, "red")
t = tile("HEIGHT_MARKS", (200, 196, 184), (200, 196, 184))   # door frame paint with pencil height lines + ages
for y, a in ((2, "9"), (6, "7"), (10, "5"), (13, "3")):
    t.rect(0, y, 7, y, "pencil"); t.text(a, 9, y - 2, "pencil")
t.noise([(176, 172, 160)], 89, 6)
t = tile("POLAROID", "white", "white")      # polaroid: Ray and Danny at pump 4, yellow raincoat, thumbs up
t.rect(0, 0, 15, 15, (232, 230, 222)); t.rect(1, 1, 14, 11, (60, 70, 90))
t.rect(2, 3, 4, 10, "red"); t.rect(2, 4, 4, 5, "cream")
t.rect(6, 3, 8, 5, "pale"); t.rect(6, 6, 9, 10, (60, 60, 64))
t.rect(11, 6, 12, 7, "skin_kid"); t.rect(10, 8, 13, 10, "rain_y"); t.rect(10, 5, 13, 5, "rain_y")
t.text("94", 5, 12, "ink_b", 0)

# --- checkout POV art (front-on, centered) ---
t = tile("SCANNER", (30, 30, 34), None)     # counter scanner window: glass with red laser lines
t.rect(1, 3, 14, 12, (40, 40, 44)); t.rect(3, 5, 12, 10, (70, 30, 30)); t.rect(3, 7, 12, 7, (255, 60, 50)); t.rect(7, 5, 8, 10, (230, 60, 50))
t.rect(1, 13, 14, 14, "ink")
t = tile("ITEM_SODA", "red", None)          # 20 oz soda bottle
t.rect(7, 0, 8, 1, "red"); t.rect(6, 2, 9, 4, (60, 30, 20)); t.rect(5, 5, 10, 15, (70, 34, 22))
t.rect(5, 7, 10, 11, "red"); t.text("C", 6, 7, "white"); t.put(9, 9, "white")
t = tile("ITEM_CHIPS", "orange", None)      # chips bag
t.rect(3, 1, 12, 14, "orange"); t.rect(3, 1, 12, 1, "silver"); t.rect(3, 14, 12, 14, "silver")
t.rect(5, 4, 10, 8, "rain_y"); t.rect(6, 5, 9, 7, "red"); t.rect(5, 10, 10, 11, "dred")
t = tile("ITEM_CANDY", "dred", None)        # candy bar
t.rect(0, 5, 15, 10, (110, 50, 30)); t.rect(0, 5, 0, 10, "silver"); t.rect(15, 5, 15, 10, "silver")
t.text("YUM", 2, 5, "rain_y", 1)
t = tile("ITEM_BEER", "beer", None)         # beer can, tall boy
t.rect(4, 0, 11, 1, "silver"); t.rect(4, 2, 11, 15, "blue"); t.rect(4, 5, 11, 9, "white"); t.text("ALE", 4, 5, "red", 0)
t.rect(4, 13, 11, 13, "beer")
t = tile("ITEM_ENERGY", "energy", None)     # energy drink can, black with green claw
t.rect(4, 0, 11, 1, "silver"); t.rect(4, 2, 11, 15, "ink"); t.rect(6, 4, 6, 11, "energy"); t.rect(8, 3, 8, 12, "energy"); t.rect(10, 4, 10, 11, "energy")
for name, c, band, word in (("PACK_REDS", "red", "white", "RED"), ("PACK_GOLDS", "gold", "white", "GLD"),
                            ("PACK_MENTHOL", "menthol", "white", "MNT"), ("PACK_SAVER", "blue", "lgray", "SVR")):
    t = tile(name, c, None)                 # cigarette pack, front, 6 x 9 cm
    t.rect(3, 0, 12, 15, band); t.rect(3, 0, 12, 4, c); t.rect(3, 11, 12, 15, c)
    t.text(word, 3, 5, "ink" if band != "lgray" else "blue", 0); t.rect(3, 15, 12, 15, "ink")
for name, num, c in (("BILL_1", "1", "bill"), ("BILL_5", "5", (170, 160, 170)), ("BILL_10", "10", (190, 170, 130)), ("BILL_20", "20", (150, 176, 140))):
    t = tile(name, c, None)                 # banknote, 2.3:1, rows 4-11
    t.rect(0, 4, 15, 11, c); t.frame(0, 4, 15, 11, "bill_d"); t.rect(6, 6, 9, 9, "bill_d")
    t.text(num, 1, 5, "bill_d", 0); t.text(num, 15 - 3 * len(num), 5, "bill_d", 0)
t = tile("COINS", "silver", None)           # quarter, dime, nickel, penny
for cx, cy, r, c in ((4, 4, 3.6, "silver"), (11, 4, 2.8, "silver"), (4, 11, 3.2, "silver_d"), (11, 11, 2.9, (170, 100, 60))):
    for y in range(16):
        for x in range(16):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                t.put(x, y, c)
    t.put(int(cx), int(cy), "lgray")

t = tile("OUT_SIGN", "white", "white")       # hand-lettered OUT card (ice chest empty)
t.rect(0, 0, 15, 15, (226, 222, 210)); t.frame(0, 0, 15, 15, "red"); t.text("OUT", 2, 5, "red", 1)

t = tile("CART_WIRE", (60, 62, 66), (60, 62, 66))   # shopping cart wire mesh (dark gaps, chrome wires)
for k in range(0, 16, 3):
    t.rect(k, 0, k, 15, "chrome"); t.rect(0, k, 15, k, (130, 134, 138))
t.rect(0, 0, 15, 0, "chrome")

# --- round 3c story items (STORY's inspect spots) ---
t = tile("STAFF_2001", "sepia_l", "wood_d")   # 2001 staff photo: Marla + two kids in red; a gap where someone stood
t.frame(0, 0, 15, 15, "wood_d"); t.rect(1, 1, 14, 7, (150, 140, 120)); t.rect(1, 2, 14, 3, "red")
for x, hair in ((2, "brow"), (10, (150, 110, 60))):
    t.rect(x, 7, x + 2, 9, "pale"); t.rect(x, 6, x + 2, 6, hair); t.rect(x - 1, 10, x + 3, 14, "red")
t.rect(6, 6, 8, 14, (176, 160, 130)); t.text("01", 11, 1, "white", 0)
t = tile("POLICE_CARD", "white", "white")     # sheriff's deputy business card, a phone number circled
t.rect(0, 3, 15, 12, (230, 228, 220)); t.rect(1, 4, 4, 7, "gold"); t.rect(6, 4, 14, 4, "ink"); t.rect(6, 6, 12, 6, "ink")
t.frame(5, 8, 14, 11, "red"); t.rect(6, 9, 13, 10, "ink_b")
for y in (0, 1, 2, 13, 14, 15):
    t.rect(0, y, 15, y, None)
t = tile("PUNCH_CARD", (200, 170, 120), (200, 170, 120))   # coffee punch card, 9 of 10 punched, "D." on the back
t.rect(0, 4, 15, 11, (206, 176, 124)); t.text("JOE", 1, 4, "brown", 1)
for k in range(5):
    t.rect(1 + k * 3, 10, 2 + k * 3, 10, "ink" if k < 4 else "red")
for y in (0, 1, 2, 3, 12, 13, 14, 15):
    t.rect(0, y, 15, y, None)
t = tile("MEMORIAL_CARD", "white", "white")    # laminated memorial card: photo oval, IN LOVING MEMORY, dates
t.rect(1, 0, 14, 15, (226, 226, 230)); t.rect(4, 1, 11, 7, "sky"); t.rect(6, 2, 9, 6, "pale"); t.rect(6, 2, 9, 2, "brow")
t.rect(2, 9, 13, 9, "ink"); t.text("98", 4, 10, "ink", 1); t.rect(1, 0, 1, 15, (180, 190, 200)); t.rect(14, 0, 14, 15, (180, 190, 200))
t = tile("STICKER", "red", None)               # race-car sticker, child height on the cooler glass
t.rect(2, 6, 13, 10, "red"); t.rect(5, 4, 10, 6, "red"); t.rect(6, 4, 9, 5, "sky"); t.text("9", 7, 6, "white")
t.rect(3, 10, 5, 12, "ink"); t.rect(10, 10, 12, 12, "ink"); t.rect(0, 13, 15, 13, "rain_y")
t = tile("FILES_BOX", "white", "white")        # banker's box: FILES, handwritten MARLA - PERSONAL
t.rect(0, 0, 15, 15, (206, 200, 186)); t.rect(4, 2, 11, 3, "ink"); t.text("MRL", 2, 6, "red", 1); t.rect(2, 13, 13, 13, "ink")
t = tile("NAME_PATCH", (90, 70, 50), (90, 70, 50))   # Ray's old work jacket: LAST STOP patch + RAY name tag
t.rect(2, 2, 7, 6, "red"); t.rect(3, 3, 6, 5, "white"); t.rect(9, 3, 13, 5, "white"); t.rect(10, 4, 12, 4, "red")
t.rect(7, 0, 8, 15, (60, 46, 34)); t.rect(0, 15, 15, 15, (60, 46, 34))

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
