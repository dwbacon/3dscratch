#!/usr/bin/env python3
"""Generate the LAST STOP pixel art (agent B).

Run once (outputs are committed):  python3 games/nightshift/make_textures.py

walls.png         32x32 wall tiles in one strip (ids in art.py); 1 tile = 1 m x 1 m
title.png         480x360 title/menu background
ending_bg.png     480x360 ending background

Pure Python (no Pillow): compiler/assets.py encodes the PNGs.
Tall surfaces (doors, shelves, coolers, walls) are painted as one 32 x (32*n)
image and sliced into 1 m height bands, so a door's kick plate, push bar and
header line up across tiles (see TILE_BANDS in art.py).
"""

import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
from compiler.assets import Image, encode_png  # noqa: E402

T = 32
OUT = HERE / "assets"


# ----------------------------------------------------------------------------------
# canvas
# ----------------------------------------------------------------------------------

def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def mix(a, b, t):
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, k):
    return tuple(clamp(v * k) for v in c[:3])


def jit(c, rng, a=6):
    d = rng.randint(-a, a)
    return tuple(clamp(v + d) for v in c[:3])


class Canvas:
    def __init__(self, w, h, color=None):
        self.w, self.h = w, h
        fill = (0, 0, 0, 0) if color is None else tuple(color[:3]) + (255,)
        self.px = [list(fill) for _ in range(w * h)]

    def get(self, x, y):
        return tuple(self.px[y * self.w + x])

    def set(self, x, y, c, a=1.0):
        x, y = int(x), int(y)
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        p = self.px[y * self.w + x]
        if len(c) == 4:
            a = a * c[3] / 255
        if a >= 1 or p[3] == 0 and a > 0.5:
            p[0], p[1], p[2], p[3] = c[0], c[1], c[2], 255
        elif a > 0:
            if p[3] == 0:
                p[0], p[1], p[2], p[3] = c[0], c[1], c[2], clamp(255 * a)
            else:
                for i in range(3):
                    p[i] = clamp(p[i] + (c[i] - p[i]) * a)
                p[3] = max(p[3], clamp(255 * a))

    def rect(self, x0, y0, x1, y1, c, a=1.0):
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                self.set(x, y, c, a)

    def hline(self, x0, x1, y, c, a=1.0):
        self.rect(x0, y, x1, y + 1, c, a)

    def vline(self, x, y0, y1, c, a=1.0):
        self.rect(x, y0, x + 1, y1, c, a)

    def mul(self, x0, y0, x1, y1, k):
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                p = self.px[y * self.w + x]
                for i in range(3):
                    p[i] = clamp(p[i] * k)

    def frame(self, x0, y0, x1, y1, hi, lo):
        """1px bevel: hi on top/left, lo on bottom/right."""
        self.hline(x0, x1, y0, hi)
        self.vline(x0, y0, y1, hi)
        self.hline(x0, x1, y1 - 1, lo)
        self.vline(x1 - 1, y0, y1, lo)

    def blit(self, other, ox, oy):
        for y in range(other.h):
            for x in range(other.w):
                p = other.px[y * other.w + x]
                if p[3]:
                    self.set(ox + x, oy + y, p, 1.0 if p[3] == 255 else p[3] / 255)

    def crop(self, x, y, w, h):
        c = Canvas(w, h)
        for yy in range(h):
            for xx in range(w):
                c.px[yy * w + xx] = list(self.px[(y + yy) * self.w + x + xx])
        return c

    def scaled(self, k):
        c = Canvas(self.w * k, self.h * k)
        for y in range(c.h):
            for x in range(c.w):
                c.px[y * c.w + x] = list(self.px[(y // k) * self.w + x // k])
        return c

    def image(self):
        data = bytearray(self.w * self.h * 4)
        for i, p in enumerate(self.px):
            data[i * 4:i * 4 + 4] = bytes(p)
        return Image(self.w, self.h, data)


# ----------------------------------------------------------------------------------
# tiny 3x5 variable-width font (signs, labels)
# ----------------------------------------------------------------------------------

FONT = {
    "A": ["010", "101", "111", "101", "101"], "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"], "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"], "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"], "H": ["101", "101", "111", "101", "101"],
    "I": ["1", "1", "1", "1", "1"], "J": ["001", "001", "001", "101", "010"],
    "K": ["101", "101", "110", "101", "101"], "L": ["100", "100", "100", "100", "111"],
    "M": ["10001", "11011", "10101", "10001", "10001"], "N": ["1001", "1101", "1011", "1001", "1001"], "n": ["110", "101", "101", "101", "101"],
    "O": ["010", "101", "101", "101", "010"], "P": ["110", "101", "110", "100", "100"],
    "Q": ["010", "101", "101", "110", "011"], "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"], "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"], "V": ["101", "101", "101", "101", "010"],
    "W": ["10001", "10001", "10101", "11011", "10001"], "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"], "Z": ["111", "001", "010", "100", "111"],
    "0": ["111", "101", "101", "101", "111"], "1": ["01", "11", "01", "01", "01"],
    "2": ["110", "001", "010", "100", "111"], "3": ["110", "001", "010", "001", "110"],
    "4": ["101", "101", "111", "001", "001"], "5": ["111", "100", "110", "001", "110"],
    "6": ["011", "100", "111", "101", "111"], "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"], "9": ["111", "101", "111", "001", "110"],
    ".": ["0", "0", "0", "0", "1"], "/": ["001", "001", "010", "100", "100"],
    "$": ["011", "110", "010", "011", "110"], "-": ["00", "00", "11", "00", "00"],
    " ": ["00", "00", "00", "00", "00"], "!": ["1", "1", "1", "0", "1"],
    "'": ["1", "1", "0", "0", "0"], "?": ["110", "001", "010", "000", "010"],
}


def text_w(s, k=1):
    return sum((len(FONT[ch][0]) + 1) * k for ch in s) - k


def text(cv, s, x, y, c, k=1, a=1.0):
    for ch in s:
        g = FONT[ch]
        for gy, row in enumerate(g):
            for gx, bit in enumerate(row):
                if bit == "1":
                    cv.rect(x + gx * k, y + gy * k, x + gx * k + k, y + gy * k + k, c, a)
        x += (len(g[0]) + 1) * k


def text_c(cv, s, cx, y, c, k=1, a=1.0):
    text(cv, s, cx - text_w(s, k) // 2, y, c, k, a)


# ----------------------------------------------------------------------------------
# wall surfaces. Every painter fills a 32 x h canvas, row 0 = top, bottom = floor.
# ----------------------------------------------------------------------------------

def speckle(cv, rng, n, c, a=0.35, y0=0, y1=None):
    y1 = cv.h if y1 is None else y1
    for _ in range(n):
        cv.set(rng.randrange(cv.w), rng.randrange(y0, y1), c, a)


def grime_bottom(cv, rows, k=0.55):
    """Darken toward the floor over the last `rows` rows (dirt, mop water)."""
    for i in range(rows):
        y = cv.h - rows + i
        cv.mul(0, y, cv.w, y + 1, 1 - (1 - k) * (i + 1) / rows)


SIDING_C = (184, 182, 170)


def siding(cv, rng, y0=0, y1=None):
    y1 = cv.h if y1 is None else y1
    for y in range(y0, y1):
        r = y % 8
        base = SIDING_C if r not in (0, 7) else ((206, 204, 192) if r == 0 else (120, 118, 110))
        if r in (1, 2):
            base = mix(base, (200, 198, 186), 0.5)
        for x in range(cv.w):
            cv.set(x, y, jit(base, rng, 3))
    # dirt streaks running down the boards
    for sx in (rng.randrange(32), rng.randrange(32)):
        for y in range(y0, y1):
            cv.set(sx, y, (96, 92, 80), 0.12)
    speckle(cv, rng, 30, (90, 86, 76), 0.3, y0, y1)


def bricks(cv, rng, y0, y1, dirt=True):
    for y in range(y0, y1):
        row = (y - y0) // 4
        for x in range(cv.w):
            mortar = (y - y0) % 4 == 3 or (x + (4 if row % 2 else 0)) % 8 == 7
            if mortar:
                c = (112, 106, 98)
            else:
                rng2 = random.Random((row * 7 + (x + (4 if row % 2 else 0)) // 8) * 31)
                c = jit(rng2.choice([(118, 52, 40), (104, 46, 38), (128, 60, 44), (96, 44, 36)]), rng, 5)
                if (y - y0) % 4 == 0:
                    c = shade(c, 1.12)
            cv.set(x, y, c)
    if dirt:
        for i in range(4):
            cv.mul(0, y1 - 4 + i, cv.w, y1 - 3 + i, 0.9 - i * 0.07)


def brick_cap(cv, y):
    cv.hline(0, cv.w, y, (178, 176, 168))
    cv.hline(0, cv.w, y + 1, (150, 148, 140))
    cv.hline(0, cv.w, y + 2, (40, 36, 34))


def fascia(cv, y0):
    """Brand stripe at the top of the facade (rows y0..y0+12)."""
    cv.rect(0, y0, 32, y0 + 2, (210, 210, 204))
    cv.hline(0, 32, y0 + 2, (120, 120, 116))
    cv.rect(0, y0 + 3, 32, y0 + 10, (150, 30, 28))
    cv.hline(0, 32, y0 + 3, (178, 44, 38))
    cv.hline(0, 32, y0 + 9, (110, 22, 22))
    cv.rect(0, y0 + 10, 32, y0 + 13, (196, 196, 190))
    cv.hline(0, 32, y0 + 12, (90, 90, 88))


def aluminum_h(cv, y0, y1, x0=0, x1=32):
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0 - 1)
        cv.hline(x0, x1, y, mix((176, 180, 184), (92, 96, 102), t))


def aluminum_v(cv, x0, x1, y0, y1):
    for x in range(x0, x1):
        t = (x - x0) / max(1, x1 - x0 - 1)
        cv.vline(x, y0, y1, mix((168, 172, 176), (88, 92, 98), t))


def night_glass(cv, x0, y0, x1, y1, rng, seed=0):
    """Dark exterior glass seen at night: deep blue-black with faint reflections."""
    for y in range(y0, y1):
        for x in range(x0, x1):
            k = ((x * 3 + y * 2 + seed) % 23) / 23
            c = mix((14, 18, 26), (30, 38, 52), k * 0.5)
            cv.set(x, y, c)
    # diagonal reflection streaks
    for s in range(2):
        off = (seed * 7 + s * 13) % 40
        for y in range(y0, y1):
            x = x0 + (off - (y - y0) // 2) % max(1, (x1 - x0) + 12)
            for d in range(2 + s):
                if x0 <= x + d < x1:
                    cv.set(x + d, y, (70, 84, 104), 0.35)


STORE_C = (190, 188, 166)


def store_wall(cv, rng, y0=0, y1=None):
    y1 = cv.h if y1 is None else y1
    for y in range(y0, y1):
        for x in range(cv.w):
            c = jit(STORE_C, rng, 3)
            if x % 11 == 3:
                c = shade(c, 0.985)
            cv.set(x, y, c)
    speckle(cv, rng, 10, (120, 116, 100), 0.25, y0, y1)


def cove_base(cv, y0, c=(56, 50, 46)):
    cv.hline(0, 32, y0, shade(c, 1.4))
    cv.rect(0, y0 + 1, 32, cv.h, c)
    cv.hline(0, 32, cv.h - 1, shade(c, 0.7))


def scuffs(cv, rng, y0, y1, n=6):
    for _ in range(n):
        x, y = rng.randrange(32), rng.randrange(y0, y1)
        ln = rng.randint(1, 4)
        cv.hline(x, x + ln, y, (60, 56, 52), 0.5)


CINDER_C = (150, 150, 140)


def cinder(cv, rng, y0=0, y1=None):
    y1 = cv.h if y1 is None else y1
    for y in range(y0, y1):
        row = y // 8
        for x in range(cv.w):
            xx = (x + (8 if row % 2 else 0)) % 16
            if y % 8 == 7 or xx == 15:
                c = (112, 112, 104)
            else:
                c = jit(CINDER_C, rng, 7)
                if y % 8 == 0 or xx == 0:
                    c = shade(c, 1.08)
                if y % 8 == 6 or xx == 14:
                    c = shade(c, 0.93)
            cv.set(x, y, c)
    speckle(cv, rng, 40, (96, 96, 88), 0.4, y0, y1)


WOOD_C = (96, 64, 40)


def wood_panel(cv, rng, y0=0, y1=None):
    y1 = cv.h if y1 is None else y1
    streaks = [rng.choice([0.88, 0.94, 1.0, 1.06]) for _ in range(32)]
    for y in range(y0, y1):
        for x in range(cv.w):
            if x % 8 == 0:
                c = (46, 30, 20)
            else:
                k = streaks[x] * (1 + 0.05 * math.sin((y + x * 5) * 0.7))
                c = jit(shade(WOOD_C, k), rng, 3)
                if x % 8 == 1:
                    c = shade(c, 1.15)
            cv.set(x, y, c)


TILE_C = (150, 178, 168)


def wall_tiles(cv, rng, y0=0, y1=None, grout=(120, 128, 118)):
    y1 = cv.h if y1 is None else y1
    for y in range(y0, y1):
        for x in range(cv.w):
            if x % 8 == 7 or y % 8 == 7:
                c = jit(grout, rng, 4)
            else:
                tile_rng = random.Random((x // 8) * 17 + (y // 8) * 131)
                c = jit(shade(TILE_C, tile_rng.uniform(0.95, 1.04)), rng, 2)
                if x % 8 == 0 or y % 8 == 0:
                    c = shade(c, 1.08)
                if (x % 8) + (y % 8) == 3:
                    c = shade(c, 1.12)  # glaze glint
            cv.set(x, y, c)


# --- products ------------------------------------------------------------------

BAG_COLORS = [(196, 40, 36), (222, 178, 40), (40, 90, 170), (46, 140, 70), (220, 110, 30),
              (120, 50, 140), (30, 30, 34), (200, 200, 190)]
BOX_COLORS = [(200, 40, 50), (240, 200, 60), (60, 120, 200), (230, 120, 40), (90, 170, 80),
              (160, 60, 150), (240, 240, 230), (110, 70, 40)]


def chip_bag(cv, x, base, rng):
    w, h = rng.randint(6, 8), rng.randint(9, 10)
    c = rng.choice(BAG_COLORS)
    for y in range(h):
        for xx in range(w):
            k = 1.12 if xx == 0 else 0.8 if xx == w - 1 else 1.0
            if y == 0 or y == h - 1:
                k *= 0.85
            cv.set(x + xx, base - h + y, shade(c, k))
    cv.hline(x, x + w, base - h, (220, 220, 214))          # crimp
    lc = rng.choice([(250, 240, 200), (250, 220, 60), (240, 60, 40)])
    cv.rect(x + 2, base - h + 3, x + w - 2, base - h + 6, lc)  # logo
    return w


def candy(cv, x, base, rng):
    w, h = rng.randint(2, 4), rng.randint(4, 6)
    c = rng.choice(BOX_COLORS)
    cv.rect(x, base - h, x + w, base, c)
    cv.vline(x + w - 1, base - h, base, shade(c, 0.75))
    cv.hline(x, x + w, base - h + 1, mix(c, (255, 255, 255), 0.5))
    return w


def can_stack(cv, x, base, rng):
    c = rng.choice([(180, 30, 30), (220, 200, 160), (40, 100, 60), (200, 120, 40), (230, 230, 220)])
    for i in range(2):
        cv.rect(x, base - 4 - i * 4, x + 3, base - i * 4, c)
        cv.hline(x, x + 3, base - 4 - i * 4, (170, 170, 168))
        cv.set(x + 2, base - 2 - i * 4, shade(c, 0.7))
        cv.set(x, base - 3 - i * 4, shade(c, 1.2))
    return 3


def cereal_box(cv, x, base, rng):
    w, h = rng.randint(5, 6), rng.randint(9, 10)
    c = rng.choice(BOX_COLORS)
    cv.rect(x, base - h, x + w, base, c)
    cv.vline(x + w - 1, base - h, base, shade(c, 0.72))
    cv.rect(x + 1, base - h + 2, x + w - 2, base - h + 4, (250, 250, 240))
    cv.rect(x + 1, base - 4, x + w - 2, base - 2, mix(c, (40, 30, 20), 0.4))
    return w


def oil_bottle(cv, x, base, rng):
    c = rng.choice([(30, 30, 34), (220, 180, 30), (30, 60, 150), (180, 30, 30)])
    cv.rect(x, base - 6, x + 3, base, c)
    cv.set(x + 1, base - 7, (200, 200, 200))
    cv.rect(x, base - 4, x + 3, base - 2, (230, 230, 220) if c[0] < 100 else (30, 30, 30))
    return 3


def jug(cv, x, base, rng):
    c = rng.choice([(60, 140, 220), (240, 240, 236), (60, 160, 80)])
    cv.rect(x, base - 8, x + 6, base, c)
    cv.rect(x + 4, base - 10, x + 6, base - 8, c)
    cv.vline(x + 5, base - 8, base, shade(c, 0.75))
    cv.rect(x + 1, base - 5, x + 4, base - 2, (240, 240, 240) if c[2] < 200 else (200, 40, 40))
    return 6


def towels(cv, x, base, rng):
    cv.rect(x, base - 9, x + 5, base, (232, 232, 226))
    cv.vline(x + 4, base - 9, base, (190, 190, 186))
    cv.rect(x, base - 6, x + 5, base - 4, (60, 120, 200))
    return 5


def water_case(cv, x, base, rng):
    w = 10
    cv.rect(x, base - 8, x + w, base, (150, 190, 220))
    for xx in range(x + 1, x + w, 2):
        cv.vline(xx, base - 7, base, (110, 160, 200))
    cv.rect(x, base - 5, x + w, base - 3, (30, 80, 170))
    cv.hline(x, x + w, base - 8, (210, 230, 240))
    return w


def big_bag(cv, x, base, rng):
    c = rng.choice([(40, 40, 44), (190, 160, 90), (170, 50, 40)])
    w = 9
    cv.rect(x, base - 9, x + w, base, c)
    cv.vline(x, base - 9, base, shade(c, 1.2))
    cv.vline(x + w - 1, base - 9, base, shade(c, 0.7))
    cv.rect(x + 2, base - 7, x + w - 2, base - 4, (230, 120, 30) if c[0] < 100 else (250, 240, 220))
    return w


def twelve_pack(cv, x, base, rng):
    c = rng.choice([(200, 30, 30), (30, 60, 160), (40, 130, 60)])
    w = 10
    cv.rect(x, base - 6, x + w, base, c)
    cv.hline(x, x + w, base - 6, shade(c, 1.3))
    cv.rect(x + 3, base - 4, x + 7, base - 2, (240, 240, 240))
    return w


PEG = (150, 136, 108)


def shelf_section(cv, rng, top, base, makers, fill=0.9):
    """Pegboard back from row top to base-1, products standing on row `base`."""
    for y in range(top, base):
        for x in range(32):
            c = PEG if (x % 3 or y % 3) else (92, 82, 64)
            k = 0.55 + 0.45 * min(1, (y - top) / 4)        # shadow under the shelf above
            cv.set(x, y, shade(c, k))
    x = rng.randint(0, 1)
    while x < 32:
        if rng.random() < fill:
            w = rng.choice(makers)(cv, x, base, rng)
            # repeat the same product 1-2 times (facings)
            x += w
        else:
            x += rng.randint(3, 6)
    # re-darken the very top row (shadow)
    cv.mul(0, top, 32, top + 1, 0.6)


def shelf_edge(cv, y, rng):
    cv.hline(0, 32, y, (200, 200, 196))
    cv.hline(0, 32, y + 1, (236, 236, 228))
    for x in range(rng.randint(0, 3), 32, rng.randint(6, 9)):
        cv.rect(x, y + 1, x + 3, y + 2, (240, 200, 50))
        cv.set(x + 1, y + 1, (40, 40, 40))
    cv.hline(0, 32, y + 2, (70, 68, 64))


def gondola(rng, makers_hi, makers_lo, fill=0.9):
    """Aisle shelf face, 1.8 m: returns a 32x64 canvas (rows 0-31 = 1-2 m band)."""
    cv = Canvas(32, 64, (40, 40, 40))
    # band 1 (rows 0..31): cap at 6-8 (1.8 m), products 9-18, edge 19-21, products 22-29, edge 30-32
    shelf_section(cv, rng, 0, 4, makers_hi, 0.0)                # (only seen without bands)
    shelf_edge(cv, 3, rng)
    cv.rect(0, 6, 32, 9, (210, 210, 206))                         # top cap
    cv.hline(0, 32, 6, (240, 240, 236))
    cv.hline(0, 32, 8, (120, 120, 118))
    shelf_section(cv, rng, 9, 19, makers_hi, fill)
    shelf_edge(cv, 19, rng)
    shelf_section(cv, rng, 22, 30, makers_hi, fill)
    shelf_edge(cv, 30, rng)                                       # 30,31,32
    shelf_section(cv, rng, 33, 43, makers_hi, fill)
    shelf_edge(cv, 43, rng)
    shelf_section(cv, rng, 46, 56, makers_lo, min(0.95, fill + 0.05))
    cv.hline(0, 32, 56, (200, 200, 196))
    cv.rect(0, 57, 32, 64, (196, 196, 192))                       # kick plate
    cv.hline(0, 32, 57, (226, 226, 222))
    cv.hline(0, 32, 63, (90, 90, 88))
    scuffs(cv, rng, 58, 63, 5)
    return cv


# --- tiles -------------------------------------------------------------------------

def t_siding(rng):
    cv = Canvas(32, 32)
    siding(cv, rng)
    return cv


def t_siding_b(rng):
    cv = t_siding(rng)
    cv.rect(10, 2, 22, 10, (150, 150, 146))
    for y in range(3, 10, 2):
        cv.hline(11, 21, y, (70, 70, 70))
    cv.frame(10, 2, 22, 10, (190, 190, 186), (90, 90, 88))
    for y in range(10, 32):
        for x in range(13, 19):
            a = 0.5 * (1 - (y - 10) / 24) * (1 - abs(x - 15.5) / 3.5)
            cv.set(x, y, (120, 70, 36), a)
    return cv


def t_siding_low(rng):
    cv = Canvas(32, 32)
    siding(cv, rng, 0, 4)
    brick_cap(cv, 4)
    bricks(cv, rng, 7, 32)
    return cv


def t_brick(rng):
    cv = Canvas(32, 32)
    bricks(cv, rng, 0, 32, dirt=False)
    return cv


def t_fascia(rng):
    cv = Canvas(32, 32)
    siding(cv, rng, 0, 19)
    fascia(cv, 19)
    return cv


def t_no_loiter(rng):
    cv = t_siding(rng)
    cv.rect(0, 4, 32, 22, (232, 232, 224))
    cv.rect(0, 4, 32, 6, (190, 36, 32))
    cv.rect(0, 20, 32, 22, (190, 36, 32))
    text_c(cv, "NO", 16, 7, (180, 30, 28))
    text(cv, "LOITERInG", 0, 13, (30, 30, 30))
    cv.set(2, 5, (240, 240, 240))
    cv.set(29, 5, (240, 240, 240))
    cv.mul(0, 22, 32, 23, 0.7)
    for y in range(22, 28):  # rust drip from the screws
        cv.set(2, y, (130, 70, 40), 0.4)
    return cv


def t_ice(rng):
    cv = Canvas(32, 32)
    siding(cv, rng, 0, 4)
    cv.rect(0, 4, 32, 30, (226, 232, 236))
    cv.hline(0, 32, 4, (190, 196, 200))
    cv.rect(0, 5, 32, 8, (206, 212, 218))       # lid
    cv.hline(0, 32, 8, (120, 126, 132))
    text_c(cv, "ICE", 16, 12, (40, 110, 200), 2)
    cv.hline(3, 29, 23, (40, 110, 200))
    for _ in range(30):
        cv.set(rng.randrange(32), rng.randrange(9, 28), (250, 252, 255), 0.6)
    cv.rect(0, 28, 32, 32, (60, 62, 66))          # feet / shadow
    cv.rect(2, 28, 5, 32, (100, 100, 104))
    cv.rect(27, 28, 30, 32, (100, 100, 104))
    return cv


def window_band(rng):
    """G cell: 0..3.4 m as 32x128 (rows 0..31 = band 3)."""
    cv = Canvas(32, 128)
    siding(cv, rng, 0, 19)
    fascia(cv, 19)                         # band 3: 3.0-3.4 m
    cv.rect(0, 32, 32, 64, (178, 176, 166))  # band 2: smooth header panel 2.0-3.0
    for y in range(32, 50):
        for x in range(32):
            cv.set(x, y, jit((180, 178, 168), rng, 3))
    aluminum_h(cv, 50, 55)                 # frame bottom ~2.3 m (row 54 + .. )
    night_glass(cv, 0, 55, 32, 99, rng, 3)  # glass (never drawn as wall)
    aluminum_h(cv, 99, 102)                # bottom frame at 0.9 m (row 99.2)
    cv.rect(0, 102, 32, 104, (196, 196, 190))  # sill ledge
    cv.hline(0, 32, 104, (40, 36, 34))
    bricks(cv, rng, 105, 128)
    return cv


def glass_door(rng):
    """Front glass door leaf (1 m), 0..3 m as 32x96 (rows 0..31 = band 2)."""
    cv = Canvas(32, 96)
    # band 2 header 2.1-3.0 m
    for y in range(0, 25):
        for x in range(32):
            cv.set(x, y, jit((180, 178, 168), rng, 3))
    aluminum_h(cv, 25, 29)
    cv.rect(3, 22, 12, 25, (60, 60, 62))         # door closer
    cv.hline(3, 12, 22, (110, 110, 112))
    # door leaf from row 29 (2.1 m) to 96
    aluminum_h(cv, 29, 33)                        # top rail
    aluminum_v(cv, 0, 3, 29, 96)
    aluminum_v(cv, 29, 32, 29, 96)
    night_glass(cv, 3, 33, 29, 84, rng, 5)
    text_c(cv, "OPEN", 16, 42, (230, 230, 220), 1, 0.9)
    text_c(cv, "24 HRS", 16, 48, (230, 230, 220), 1, 0.9)
    # push bar ~1.05 m (row 62)
    cv.rect(3, 60, 29, 63, (190, 194, 198))
    cv.hline(3, 29, 60, (230, 232, 236))
    cv.hline(3, 29, 63, (40, 44, 50))
    text_c(cv, "PUSH", 16, 54, (200, 40, 36))
    aluminum_h(cv, 84, 96)                         # kick rail
    cv.hline(3, 29, 84, (200, 204, 208))
    scuffs(cv, rng, 88, 95, 6)
    cv.hline(0, 32, 95, (40, 40, 42))
    return cv


def wood_door(rng):
    cv = Canvas(32, 96)
    store_wall(cv, rng, 0, 26)
    cv.rect(0, 26, 32, 29, (232, 230, 220))       # painted trim header
    cv.hline(0, 32, 28, (150, 148, 140))
    cv.vline(0, 29, 96, (232, 230, 220))
    cv.vline(31, 29, 96, (150, 148, 140))
    for y in range(29, 96):
        for x in range(1, 31):
            g = 1 + 0.07 * math.sin(x * 1.3 + math.sin(y * 0.13 + x) * 2)
            cv.set(x, y, jit(shade((148, 106, 66), g), rng, 3))
    cv.hline(1, 31, 29, (180, 140, 96))
    cv.vline(1, 29, 96, (176, 136, 92))
    cv.vline(30, 29, 96, (100, 70, 44))
    # lever handle at ~0.95 m (row 65)
    cv.rect(24, 63, 27, 69, (170, 170, 168))
    cv.rect(21, 64, 27, 66, (210, 210, 206))
    cv.hline(21, 27, 66, (90, 90, 90))
    cv.set(25, 67, (60, 60, 60))
    # steel kick plate
    cv.rect(1, 86, 31, 96, (150, 150, 148))
    cv.hline(1, 31, 86, (200, 200, 196))
    scuffs(cv, rng, 88, 95, 7)
    cv.hline(0, 32, 95, (40, 36, 34))
    return cv


def exit_door(rng):
    cv = Canvas(32, 96)
    cinder(cv, rng, 0, 26)
    # lit EXIT sign
    cv.rect(8, 6, 24, 15, (230, 228, 220))
    cv.frame(8, 6, 24, 15, (250, 250, 244), (150, 150, 146))
    text_c(cv, "EXIT", 16, 8, (220, 30, 26))
    cv.rect(13, 15, 19, 16, (60, 60, 60))
    for y in range(16, 22):
        for x in range(6, 26):
            cv.set(x, y, (255, 120, 110), 0.10 * (1 - (y - 16) / 6))
    cv.rect(0, 26, 32, 29, (70, 76, 74))          # steel frame header
    cv.hline(0, 32, 26, (120, 128, 124))
    cv.vline(0, 29, 96, (70, 76, 74))
    cv.vline(31, 29, 96, (50, 54, 52))
    for y in range(29, 96):
        for x in range(1, 31):
            cv.set(x, y, jit((104, 116, 110), rng, 3))
    cv.hline(1, 31, 29, (140, 150, 144))
    # dents and rust
    for _ in range(4):
        x, y = rng.randrange(3, 28), rng.randrange(36, 90)
        cv.set(x, y, (80, 90, 86))
        cv.set(x + 1, y, (130, 140, 136))
    for y in range(80, 96):
        for x in range(1, 31):
            if rng.random() < (y - 80) / 30:
                cv.set(x, y, (120, 74, 44), 0.5)
    # STAFF ONLY plate ~1.4 m
    cv.rect(6, 44, 26, 57, (190, 30, 28))
    cv.frame(6, 44, 26, 57, (220, 60, 50), (120, 20, 20))
    text_c(cv, "STAFF", 16, 45, (245, 245, 240))
    text_c(cv, "ONLY", 16, 51, (245, 245, 240))
    # crash bar ~0.95 m (rows 64-68)
    cv.rect(3, 64, 29, 68, (176, 180, 182))
    cv.hline(3, 29, 64, (220, 224, 226))
    cv.hline(3, 29, 67, (60, 62, 64))
    cv.rect(3, 63, 7, 69, (60, 62, 64))
    cv.rect(25, 63, 29, 69, (60, 62, 64))
    cv.rect(3, 86, 31, 96, (88, 96, 92))
    cv.hline(0, 32, 95, (30, 30, 30))
    return cv


def cooler(rng, kind):
    """Cooler door, 0..2.1 m as 32x96 (rows 0..31 = band 2: only rows 29-31 seen)."""
    cv = Canvas(32, 96, (20, 22, 26))
    cv.rect(0, 26, 32, 32, (34, 36, 40))
    cv.rect(2, 29, 30, 31, (240, 246, 250))    # lit brand strip
    cv.hline(2, 30, 28, (120, 130, 140))
    # door frame
    cv.rect(0, 32, 32, 34, (28, 30, 34))
    cv.vline(0, 32, 96, (36, 38, 42))
    cv.vline(1, 32, 96, (60, 62, 68))
    cv.vline(30, 32, 96, (24, 26, 28))
    cv.vline(31, 32, 96, (36, 38, 42))
    # lit interior
    for y in range(34, 88):
        for x in range(2, 30):
            k = 1 - abs(x - 16) / 40
            cv.set(x, y, shade((170, 196, 210), k))
    shelves = [44, 56, 68, 80, 88]
    prev = 34
    for s in shelves:
        x = 3
        while x < 29:
            if kind == "soda":
                w = drink_bottle(cv, x, s, rng)
            elif kind == "cans":
                w = drink_can(cv, x, s, rng) if s < 80 else milk(cv, x, s, rng)
            else:
                w = water_bottle(cv, x, s, rng)
            x += w + (1 if rng.random() < 0.8 else 3)
        cv.hline(2, 30, s, (200, 210, 214))
        cv.hline(2, 30, s + 1, (110, 120, 126))
        prev = s
    # glass reflections
    for y in range(34, 88):
        x = 4 + (y - 34) // 3
        for d in range(2):
            if 2 <= x + d < 30:
                cv.set(x + d, y, (255, 255, 255), 0.18)
        x2 = 18 + (y - 34) // 3
        if x2 < 30:
            cv.set(x2, y, (255, 255, 255), 0.12)
    # handle
    cv.rect(25, 46, 27, 78, (200, 204, 208))
    cv.vline(25, 46, 78, (240, 242, 244))
    cv.vline(27, 46, 78, (60, 64, 70))
    # bottom rail + grille
    cv.rect(0, 88, 32, 90, (30, 32, 36))
    cv.rect(0, 90, 32, 96, (16, 16, 18))
    for x in range(1, 32, 3):
        cv.rect(x, 91, x + 2, 95, (40, 42, 46))
    return cv


def drink_bottle(cv, x, base, rng):
    c, lab = rng.choice([((60, 30, 20), (200, 30, 30)), ((90, 180, 90), (240, 240, 240)),
                         ((230, 120, 30), (240, 220, 60)), ((60, 40, 26), (40, 90, 200)),
                         ((200, 220, 230), (60, 160, 60))])
    cv.rect(x, base - 7, x + 3, base, c)
    cv.set(x + 1, base - 9, c)
    cv.set(x + 1, base - 8, c)
    cv.set(x + 1, base - 10, (220, 220, 220))
    cv.rect(x, base - 5, x + 3, base - 3, lab)
    cv.set(x, base - 6, mix(c, (255, 255, 255), 0.5))
    return 3


def drink_can(cv, x, base, rng):
    c = rng.choice([(200, 30, 30), (30, 30, 34), (30, 80, 200), (90, 200, 60), (240, 240, 240)])
    for i in range(2):
        cv.rect(x, base - 4 - i * 4, x + 2, base - i * 4, c)
        cv.hline(x, x + 2, base - 4 - i * 4, (190, 190, 196))
    return 2


def milk(cv, x, base, rng):
    cap = rng.choice([(200, 30, 30), (30, 80, 200), (240, 200, 40)])
    cv.rect(x, base - 7, x + 5, base, (240, 240, 236))
    cv.rect(x + 3, base - 9, x + 5, base - 7, cap)
    cv.vline(x + 4, base - 7, base, (200, 200, 196))
    cv.rect(x + 1, base - 4, x + 3, base - 2, cap)
    return 5


def water_bottle(cv, x, base, rng):
    lab = rng.choice([(40, 110, 200), (230, 120, 30), (60, 160, 60), (240, 240, 240)])
    cv.rect(x, base - 7, x + 3, base, (180, 210, 230))
    cv.set(x + 1, base - 8, (180, 210, 230))
    cv.set(x + 1, base - 9, (240, 240, 240))
    cv.rect(x, base - 5, x + 3, base - 3, lab)
    return 3


def t_coffee(rng):
    cv = Canvas(32, 32)
    for y in range(32):
        for x in range(32):
            cv.set(x, y, jit((104, 74, 52), rng, 3))
    cv.rect(0, 0, 32, 2, (40, 34, 30))             # counter top above 0.95 m
    cv.rect(0, 2, 32, 4, (70, 58, 50))             # top edge
    cv.hline(0, 32, 2, (120, 104, 92))
    for x0 in (1, 17):
        cv.frame(x0, 6, x0 + 14, 26, (130, 96, 68), (70, 50, 34))
        cv.rect(x0 + 2, 8, x0 + 12, 24, (96, 68, 46))
    cv.rect(13, 14, 15, 18, (200, 200, 196))
    cv.rect(17, 14, 19, 18, (200, 200, 196))
    cv.rect(0, 27, 32, 32, (34, 30, 28))
    scuffs(cv, rng, 22, 27, 4)
    # coffee drip stain
    for y in range(4, 12):
        cv.set(23, y, (50, 30, 20), 0.5 * (1 - (y - 4) / 8))
    return cv


def t_counter(rng):
    cv = Canvas(32, 32)
    for y in range(32):
        for x in range(32):
            g = 1 + 0.04 * math.sin(x * 0.9 + math.sin(y * 0.3) * 3)
            cv.set(x, y, jit(shade((168, 138, 104), g), rng, 2))
    cv.rect(0, 0, 32, 3, (190, 194, 198))          # aluminum edge trim
    cv.hline(0, 32, 0, (230, 232, 234))
    cv.hline(0, 32, 2, (90, 92, 96))
    cv.rect(0, 6, 32, 9, (150, 30, 28))            # brand stripe
    cv.hline(0, 32, 6, (184, 50, 40))
    cv.vline(0, 3, 27, (120, 96, 72))              # panel seam
    cv.rect(5, 13, 10, 17, (240, 240, 236))        # "we card" sticker
    cv.rect(6, 14, 9, 16, (200, 30, 30))
    cv.rect(13, 14, 20, 17, (210, 206, 192))       # faded card-logo decal (content pass 2)
    cv.rect(14, 15, 16, 16, (60, 80, 140))
    cv.rect(17, 15, 19, 16, (200, 150, 40))
    cv.hline(13, 21, 18, (120, 96, 72))
    for x in range(1, 31, 4):                      # shoe scuffs + dried drips over the kick base
        if (x * 7) % 3 == 0:
            cv.vline(x, 22, 26, (140, 112, 84))
    cv.rect(0, 27, 32, 32, (30, 28, 28))           # rubber kick base
    cv.hline(0, 32, 27, (60, 56, 54))
    scuffs(cv, rng, 20, 27, 8)
    return cv


def t_desk(rng):
    cv = Canvas(32, 32)
    for y in range(32):
        for x in range(32):
            cv.set(x, y, jit((112, 80, 52), rng, 3))
    cv.rect(0, 0, 32, 3, (80, 56, 36))
    cv.hline(0, 32, 0, (150, 112, 76))
    for i, y0 in enumerate((4, 13, 22)):
        cv.frame(17, y0, 31, y0 + 8, (140, 102, 70), (70, 48, 30))
        cv.rect(22, y0 + 3, 26, y0 + 5, (200, 180, 120))
    cv.frame(1, 4, 16, 30, (140, 102, 70), (70, 48, 30))
    cv.rect(0, 30, 32, 32, (40, 30, 24))
    return cv


def cig_rack(rng):
    """Cigarette rack 0..1.9 m on a cabinet: 32x64 (rows 0..31 = band 1)."""
    cv = Canvas(32, 64, (30, 30, 34))
    cv.rect(0, 2, 32, 9, (24, 24, 28))
    text_c(cv, "TOBACCO", 16, 3, (230, 200, 90))
    brands = [((220, 220, 216), (200, 30, 30)), ((220, 220, 216), (40, 70, 160)), ((40, 90, 50), (230, 230, 220)),
              ((210, 180, 90), (60, 40, 20)), ((30, 30, 30), (200, 170, 60)), ((200, 40, 40), (240, 240, 240))]
    for y0 in (10, 15, 20):
        x = 0
        while x < 32:
            a, b = rng.choice(brands)
            for k in range(rng.randint(2, 4)):
                if x + 2 > 32:
                    break
                cv.rect(x, y0, x + 2, y0 + 4, a)
                cv.hline(x, x + 2, y0, b)
                cv.set(x, y0 + 2, b)
                x += 2
            cv.vline(min(31, x), y0, y0 + 4, (14, 14, 16))
            x += 1
        cv.hline(0, 32, y0 + 4, (120, 120, 126))
    # lottery dispenser
    cv.rect(0, 25, 32, 32, (60, 64, 70))
    for i, x0 in enumerate(range(1, 31, 5)):
        c = [(240, 200, 40), (60, 180, 90), (220, 60, 120), (60, 140, 230), (250, 130, 40), (180, 80, 220)][i]
        cv.rect(x0, 26, x0 + 4, 31, c)
        cv.hline(x0, x0 + 4, 28, shade(c, 0.7))
        cv.hline(x0, x0 + 4, 26, (230, 236, 240))
    cv.hline(0, 32, 31, (20, 20, 22))
    # cabinet 0..1 m (band 0)
    for y in range(32, 64):
        for x in range(32):
            cv.set(x, y, jit((70, 66, 64), rng, 2))
    cv.rect(0, 32, 32, 35, (40, 38, 38))
    for x0 in (1, 17):
        cv.frame(x0, 37, x0 + 14, 58, (100, 96, 92), (40, 38, 36))
    cv.rect(13, 45, 15, 49, (190, 190, 186))
    cv.rect(17, 45, 19, 49, (190, 190, 186))
    cv.set(8, 40, (220, 200, 100))
    cv.rect(0, 59, 32, 64, (24, 22, 22))
    return cv


def cardboard(cv, x0, y0, x1, y1, rng, c=None):
    c = c or jit(rng.choice([(176, 136, 88), (164, 124, 78), (190, 150, 100), (150, 112, 70)]), rng, 6)
    cv.rect(x0, y0, x1, y1, c)
    cv.hline(x0, x1, y0, shade(c, 1.15))
    cv.vline(x1 - 1, y0, y1, shade(c, 0.75))
    cv.hline(x0, x1, y1 - 1, shade(c, 0.7))
    mid = (x0 + x1) // 2
    if y1 - y0 > 5:
        cv.vline(mid, y0, y0 + 3, (200, 180, 140))     # tape
        cv.vline(mid, y0, y0 + 3, (210, 190, 150))
    if x1 - x0 > 8 and rng.random() < 0.6:
        cv.rect(x0 + 2, y1 - 5, x0 + 6, y1 - 2, (236, 232, 220))  # label
        cv.hline(x0 + 2, x0 + 6, y1 - 4, (60, 60, 60))
    if rng.random() < 0.4:
        cv.rect(x1 - 5, y0 + 2, x1 - 2, y0 + 4, (40, 40, 40))     # printed arrows


def t_stock_shelf(rng):
    cv = Canvas(32, 32, (32, 32, 34))
    for level in (0, 16):
        top = level + 2
        x = 2
        while x < 31:
            w = rng.randint(7, 13)
            h = rng.randint(8, 13)
            if rng.random() < 0.85:
                cardboard(cv, x, top + 14 - h, min(31, x + w), top + 14, rng)
            x += w + rng.randint(0, 2)
        for y in range(top, top + 3):
            cv.mul(0, y, 32, y + 1, 0.7)
        cv.rect(0, level, 32, level + 2, (60, 90, 150))      # blue beam
        cv.hline(0, 32, level, (100, 130, 190))
    cv.rect(0, 0, 2, 32, (210, 110, 30))                       # orange upright
    cv.vline(0, 0, 32, (240, 150, 60))
    for y in range(2, 32, 4):
        cv.set(1, y, (60, 30, 10))
    return cv


def box_stack(cv, rng, y0, y1):
    y = y1
    row = 0
    while y > y0:
        h = rng.randint(9, 11)
        x = -rng.randint(0, 8) if row % 2 else 0
        while x < 32:
            w = rng.randint(10, 14)
            cardboard(cv, x, max(y0, y - h), x + w, y, rng)
            x += w
        y -= h
        row += 1
    for y in range(y0, y1):          # shrink-wrap sheen
        x = (y * 2) % 40 - 4
        for d in range(2):
            if 0 <= x + d < 32:
                cv.set(x + d, y, (255, 255, 255), 0.18)


def t_pallet(rng):
    cv = Canvas(32, 32, (30, 28, 26))
    box_stack(cv, rng, 0, 26)
    cv.rect(0, 26, 32, 28, (150, 120, 80))
    cv.hline(0, 32, 26, (180, 150, 104))
    cv.rect(0, 28, 32, 31, (20, 18, 16))
    for x0 in (0, 13, 26):
        cv.rect(x0, 28, x0 + 6, 31, (130, 102, 66))
    cv.rect(0, 31, 32, 32, (120, 96, 62))
    return cv


def t_boxes(rng):
    cv = Canvas(32, 32, (30, 28, 26))
    box_stack(cv, rng, 0, 32)
    return cv


def t_store_wall(rng):
    cv = Canvas(32, 32)
    store_wall(cv, rng)
    return cv


def t_store_low(rng):
    cv = t_store_wall(rng)
    scuffs(cv, rng, 18, 27, 8)
    cove_base(cv, 27)
    grime_bottom(cv, 4, 0.85)
    return cv


def t_store_b(rng):
    cv = t_store_wall(rng)
    cv.rect(4, 22, 9, 30, (226, 224, 214))           # light switch ~1.1-1.3 m
    cv.frame(4, 22, 9, 30, (240, 238, 230), (150, 148, 140))
    cv.rect(6, 24, 7, 28, (200, 198, 190))
    for y in range(0, 32):                            # old water stain
        for x in range(18, 30):
            d = math.hypot((x - 24) / 6, (y - 8) / 9)
            if 0.8 < d < 1.0:
                cv.set(x, y, (150, 130, 90), 0.35)
            elif d <= 0.8:
                cv.set(x, y, (170, 150, 110), 0.12)
    return cv


def t_community(rng):
    cv = t_store_wall(rng)
    cv.rect(1, 3, 31, 28, (176, 132, 84))
    cv.frame(1, 3, 31, 28, (140, 100, 60), (90, 62, 36))
    for _ in range(80):
        cv.set(rng.randrange(2, 30), rng.randrange(4, 27), (150, 108, 64), 0.6)
    flyers = [(3, 5, 10, 13, (238, 236, 226)), (12, 4, 19, 12, (240, 220, 120)), (20, 6, 29, 14, (236, 236, 230)),
              (4, 15, 11, 25, (230, 170, 190)), (13, 14, 21, 22, (238, 236, 226)), (22, 16, 29, 26, (190, 220, 240))]
    for x0, y0, x1, y1, c in flyers:
        cv.rect(x0, y0, x1, y1, c)
        cv.vline(x1, y0 + 1, y1 + 1, (90, 62, 36))
        cv.hline(x0 + 1, x1 + 1, y1, (90, 62, 36))
        for yy in range(y0 + 2, y1 - 1, 2):
            cv.hline(x0 + 1, x1 - 1 - (yy % 3), yy, (90, 90, 96), 0.7)
        cv.set((x0 + x1) // 2, y0, rng.choice([(220, 30, 30), (30, 90, 220), (240, 200, 30)]))
    for x in range(14, 21, 2):                       # tear-off tabs
        cv.vline(x, 22, 26, (238, 236, 226))
    cv.rect(23, 8, 27, 12, (120, 110, 100))           # tiny photo on a flyer
    return cv


def t_price_board(rng):
    cv = t_store_wall(rng)
    cv.rect(1, 2, 31, 28, (24, 24, 26))
    cv.frame(1, 2, 31, 28, (90, 90, 92), (10, 10, 12))
    text(cv, "COFFEE", 3, 4, (240, 200, 90))
    text(cv, "SM 1.29", 3, 11, (230, 230, 226))
    text(cv, "LG 1.79", 3, 17, (230, 230, 226))
    text(cv, "REFILL", 3, 23, (120, 200, 230))
    return cv


def t_cinder(rng):
    cv = Canvas(32, 32)
    cinder(cv, rng)
    return cv


def t_cinder_low(rng):
    cv = t_cinder(rng)
    cv.rect(0, 28, 32, 32, (70, 70, 66))
    cv.hline(0, 32, 28, (100, 100, 96))
    grime_bottom(cv, 10, 0.7)
    for x in range(0, 32, 5):
        for y in range(18, 28):
            if rng.random() < 0.3:
                cv.set(x + rng.randint(0, 3), y, (60, 58, 50), 0.4)
    return cv


def t_cinder_b(rng):
    cv = t_cinder(rng)
    cv.rect(22, 0, 26, 32, (130, 134, 136))          # conduit
    cv.vline(22, 0, 32, (180, 184, 188))
    cv.vline(25, 0, 32, (80, 84, 88))
    cv.rect(21, 12, 27, 14, (100, 104, 108))          # strap
    for y in range(14, 32):
        cv.set(24, y, (130, 80, 40), 0.3 * (1 - (y - 14) / 18))
    return cv


def t_office(rng):
    cv = Canvas(32, 32)
    wood_panel(cv, rng)
    return cv


def t_office_low(rng):
    cv = t_office(rng)
    cv.rect(0, 27, 32, 32, (58, 38, 24))
    cv.hline(0, 32, 27, (120, 84, 54))
    scuffs(cv, rng, 22, 27, 4)
    return cv


def t_plaque(rng):
    cv = t_office(rng)
    cv.rect(9, 5, 23, 23, (60, 36, 22))
    cv.frame(9, 5, 23, 23, (110, 72, 44), (34, 20, 12))
    cv.rect(12, 7, 20, 14, (150, 140, 120))           # faded photo
    cv.rect(15, 8, 17, 10, (110, 96, 80))
    cv.rect(14, 10, 18, 14, (90, 84, 90))
    cv.rect(11, 16, 21, 21, (176, 150, 80))           # brass plate
    cv.hline(11, 21, 16, (220, 196, 120))
    cv.hline(12, 20, 18, (110, 90, 40))
    cv.hline(13, 19, 20, (110, 90, 40))
    cv.hline(9, 23, 5, (170, 166, 156))               # dust on top
    cv.rect(9, 5, 23, 23, (180, 176, 166), 0.12)
    return cv


def t_restroom(rng):
    cv = Canvas(32, 32)
    wall_tiles(cv, rng)
    return cv


def t_restroom_low(rng):
    cv = t_restroom(rng)
    cv.rect(0, 28, 32, 32, (96, 112, 106))
    cv.hline(0, 32, 28, (130, 150, 142))
    grime_bottom(cv, 8, 0.75)
    return cv


def t_restroom_b(rng):
    cv = t_restroom(rng)
    cv.rect(8, 8, 24, 22, (180, 184, 188))            # hand dryer
    cv.frame(8, 8, 24, 22, (230, 232, 236), (90, 94, 98))
    cv.rect(12, 21, 20, 24, (70, 74, 78))
    cv.rect(13, 12, 19, 14, (40, 44, 48))
    for i in range(6):                                 # crack
        cv.set(2 + i, 26 + (i % 3), (70, 76, 72))
    return cv


def t_mirror(rng):
    cv = t_restroom(rng)
    cv.rect(3, 1, 29, 30, (170, 174, 178))
    for y in range(2, 29):
        for x in range(4, 28):
            k = (y - 2) / 27
            c = mix((120, 136, 144), (60, 70, 78), k)
            if (x + y) % 17 in (0, 1) and x < 20:
                c = mix(c, (210, 220, 226), 0.5)
            cv.set(x, y, c)
    for _ in range(14):
        cv.set(rng.randrange(5, 27), rng.randrange(3, 28), (190, 196, 200), 0.4)
    cv.rect(18, 20, 26, 27, (60, 62, 60), 0.25)        # dark silvering spot
    cv.frame(3, 1, 29, 30, (220, 222, 226), (90, 94, 98))
    return cv


def t_sink(rng):
    cv = t_restroom_low(rng)
    cv.rect(14, 0, 18, 3, (200, 204, 208))            # faucet
    cv.hline(14, 18, 0, (240, 242, 244))
    cv.rect(5, 3, 27, 12, (226, 226, 220))            # basin
    cv.hline(5, 27, 3, (246, 246, 240))
    cv.hline(6, 26, 11, (160, 160, 154))
    cv.rect(7, 12, 25, 13, (130, 130, 126))
    cv.rect(10, 6, 22, 8, (180, 170, 140))            # rust stain under the tap
    cv.rect(15, 13, 17, 22, (190, 192, 196))          # trap
    cv.rect(15, 20, 24, 22, (190, 192, 196))
    cv.rect(22, 18, 24, 22, (190, 192, 196))
    cv.vline(17, 13, 20, (120, 122, 126))
    return cv


SHELF_SETS = {
    "A": ([chip_bag], [big_bag]),
    "B": ([candy, candy, cereal_box], [twelve_pack]),
    "C": ([can_stack, can_stack, cereal_box], [water_case]),
    "D": ([oil_bottle, oil_bottle, jug, towels], [jug, big_bag]),
}


def build_tiles():
    """Returns {tile_name: Canvas(32,32)} keyed by art.py T_* names."""
    rng = random.Random(1979)
    t = {}
    t["T_SIDING"] = t_siding(rng)
    t["T_SIDING_B"] = t_siding_b(rng)
    t["T_SIDING_LOW"] = t_siding_low(rng)
    t["T_BRICK"] = t_brick(rng)
    t["T_FASCIA"] = t_fascia(rng)
    t["T_NO_LOITER"] = t_no_loiter(rng)
    t["T_ICE"] = t_ice(rng)
    win = window_band(rng)
    t["T_HEADER"] = win.crop(0, 32, 32, 32)
    t["T_SILL"] = win.crop(0, 96, 32, 32)
    for name, painter in (("GLASS_DOOR", glass_door), ("WOOD_DOOR", wood_door), ("EXIT_DOOR", exit_door)):
        cv = painter(rng)
        t["T_" + name + "_TOP"] = cv.crop(0, 0, 32, 32)
        t["T_" + name] = cv.crop(0, 32, 32, 32)
        t["T_" + name + "_LOW"] = cv.crop(0, 64, 32, 32)
    for k, (hi, lo) in SHELF_SETS.items():
        g = gondola(rng, hi, lo)
        t["T_SHELF_" + k] = g.crop(0, 0, 32, 32)
        if k in ("A", "B"):
            t["T_SHELF_LOW_" + k] = g.crop(0, 32, 32, 32)
    ca = cooler(rng, "soda")
    cb = cooler(rng, "cans")
    cw = cooler(rng, "water")
    t["T_COOLER_A"] = ca.crop(0, 32, 32, 32)
    t["T_COOLER_B"] = cb.crop(0, 32, 32, 32)
    t["T_COOLER_LOW"] = cw.crop(0, 64, 32, 32)
    t["T_COOLER_TOP"] = ca.crop(0, 0, 32, 32)
    t["T_COFFEE"] = t_coffee(rng)
    t["T_COUNTER"] = t_counter(rng)
    t["T_DESK"] = t_desk(rng)
    cig = cig_rack(rng)
    t["T_CIG_RACK"] = cig.crop(0, 0, 32, 32)
    t["T_CIG_LOW"] = cig.crop(0, 32, 32, 32)
    t["T_STOCK_SHELF"] = t_stock_shelf(rng)
    t["T_PALLET"] = t_pallet(rng)
    t["T_BOXES"] = t_boxes(rng)
    t["T_STORE_WALL"] = t_store_wall(rng)
    t["T_STORE_LOW"] = t_store_low(rng)
    t["T_STORE_WALL_B"] = t_store_b(rng)
    t["T_COMMUNITY"] = t_community(rng)
    t["T_PRICE_BOARD"] = t_price_board(rng)
    t["T_CINDER"] = t_cinder(rng)
    t["T_CINDER_LOW"] = t_cinder_low(rng)
    t["T_CINDER_B"] = t_cinder_b(rng)
    t["T_OFFICE"] = t_office(rng)
    t["T_OFFICE_LOW"] = t_office_low(rng)
    t["T_PLAQUE"] = t_plaque(rng)
    t["T_RESTROOM"] = t_restroom(rng)
    t["T_RESTROOM_LOW"] = t_restroom_low(rng)
    t["T_RESTROOM_B"] = t_restroom_b(rng)
    t["T_MIRROR_SINK"] = t_mirror(rng)
    t["T_SINK"] = t_sink(rng)
    return t


# ----------------------------------------------------------------------------------
# batch 2: back rooms, outside, store extras, act 3 variants
# ----------------------------------------------------------------------------------

def cylinder(cv, x0, x1, y0, y1, base, light=0.35):
    """Vertical cylinder shaded left-lit."""
    w = x1 - x0
    for x in range(x0, x1):
        t = (x - x0 + 0.5) / w * 2 - 1           # -1..1
        k = 0.55 + 0.6 * max(0.0, math.cos((t + light) * 1.3))
        if x == x0 or x == x1 - 1:
            k *= 0.6
        cv.vline(x, y0, y1, shade(base, k))


def plate(cv, x0, y0, x1, y1, bg, border=None):
    cv.rect(x0, y0, x1, y1, bg)
    if border:
        cv.frame(x0, y0, x1, y1, border, shade(border, 0.7))
    cv.mul(x0 + 1, y1, x1 + 1, y1 + 1, 0.7)


def stain_drip(cv, x0, x1, y0, y1, c=(150, 120, 70), a=0.3):
    for y in range(y0, y1):
        for x in range(x0, x1):
            f = 1 - (y - y0) / max(1, y1 - y0)
            if (x * 7 + y * 3) % 5:
                cv.set(x, y, c, a * f * (1 - abs(x - (x0 + x1) / 2) / ((x1 - x0) / 2 + 1)))


def tall(painter_bg, h, rng):
    cv = Canvas(32, h)
    painter_bg(cv, rng)
    return cv


def wire_shelf(cv, y):
    cv.hline(0, 32, y, (200, 204, 206))
    cv.hline(0, 32, y + 1, (110, 114, 118))
    for x in range(0, 32, 3):
        cv.set(x, y + 1, (170, 174, 176))


def bleach(cv, x, base, rng):
    cv.rect(x, base - 9, x + 5, base, (236, 236, 230))
    cv.rect(x + 1, base - 11, x + 3, base - 9, rng.choice([(30, 80, 200), (230, 200, 40), (200, 40, 40)]))
    cv.rect(x, base - 6, x + 5, base - 3, (40, 100, 200))
    cv.vline(x + 4, base - 9, base, (190, 190, 186))
    return 5


def roll(cv, x, base, rng):
    cv.rect(x, base - 7, x + 6, base, (236, 234, 226))
    cv.vline(x + 5, base - 7, base, (196, 194, 186))
    cv.rect(x + 2, base - 7, x + 4, base - 6, (150, 140, 120))
    return 6


def spray(cv, x, base, rng):
    c = rng.choice([(40, 160, 220), (240, 220, 60), (120, 200, 90)])
    cv.rect(x, base - 6, x + 3, base, c)
    cv.rect(x, base - 8, x + 2, base - 6, (240, 240, 240))
    cv.set(x - 1, base - 8, (240, 240, 240))
    return 3


def bucket_side(cv, x, base, rng):
    c = rng.choice([(220, 180, 30), (60, 120, 200), (200, 60, 50)])
    cv.rect(x, base - 8, x + 9, base, c)
    cv.hline(x, x + 9, base - 8, shade(c, 1.25))
    cv.vline(x + 8, base - 8, base, shade(c, 0.7))
    return 9


def products_row(cv, rng, base, makers, x0=1, x1=31, gap=1):
    x = x0
    while x < x1 - 2:
        w = rng.choice(makers)(cv, x, base, rng)
        x += w + gap + (rng.randint(0, 3) if rng.random() < 0.25 else 0)


def water_heater(rng):
    cv = Canvas(32, 64)
    cinder(cv, rng)
    for y in range(52, 64):
        cv.mul(0, y, 32, y + 1, 0.9 - (y - 52) * 0.02)
    cylinder(cv, 6, 26, 14, 62, (196, 196, 186))
    cv.rect(6, 12, 26, 14, (150, 150, 144))              # top cap
    cv.hline(6, 26, 12, (220, 220, 214))
    for x in (11, 21):                                   # copper pipes up
        cv.rect(x, 0, x + 2, 12, (180, 110, 60))
        cv.vline(x, 0, 12, (220, 150, 90))
    cv.rect(23, 18, 29, 20, (180, 110, 60))              # T&P valve + drain pipe
    cv.rect(27, 20, 29, 50, (180, 110, 60))
    plate(cv, 9, 22, 18, 30, (240, 238, 226))            # rating label
    cv.hline(10, 17, 24, (80, 80, 80))
    cv.hline(10, 16, 26, (80, 80, 80))
    cv.rect(11, 48, 21, 55, (60, 60, 60))                # burner door
    cv.frame(11, 48, 21, 55, (120, 120, 120), (30, 30, 30))
    cv.rect(2, 44, 11, 46, (200, 170, 30))               # gas line + red valve
    cv.rect(4, 42, 7, 44, (200, 40, 30))
    for x in range(7, 25):                               # rust ring at the bottom
        if rng.random() < 0.7:
            cv.set(x, 60 + rng.randint(0, 1), (130, 80, 40))
    cv.rect(7, 62, 25, 64, (40, 40, 40))
    return cv


def t_mop_sink(rng):
    cv = Canvas(32, 32)
    cinder(cv, rng)
    grime_bottom(cv, 10, 0.7)
    cv.rect(12, 6, 20, 8, (200, 204, 208))               # faucet bar
    cv.rect(11, 4, 13, 8, (200, 40, 40))
    cv.rect(19, 4, 21, 8, (40, 80, 200))
    cv.rect(15, 8, 17, 13, (190, 194, 198))
    for y in range(13, 24):                              # hose hanging into the basin
        cv.set(16 + int(math.sin(y * 0.5) * 2), y, (40, 40, 44))
    cv.rect(3, 20, 29, 32, (196, 194, 184))              # floor basin
    cv.hline(3, 29, 20, (226, 224, 214))
    cv.rect(5, 22, 27, 25, (90, 86, 78))
    cv.hline(5, 27, 22, (60, 56, 50))
    stain_drip(cv, 8, 24, 25, 32, (120, 100, 70), 0.4)
    return cv


def t_supply_shelf(rng):
    cv = Canvas(32, 32, (40, 40, 42))
    for y in range(32):
        cv.mul(0, y, 32, y + 1, 0.8 + 0.2 * (y % 15) / 15)
    products_row(cv, rng, 14, [bleach, bleach, spray])
    wire_shelf(cv, 14)
    products_row(cv, rng, 30, [roll, roll, bleach])
    wire_shelf(cv, 30)
    cv.vline(0, 0, 32, (200, 204, 206))
    return cv


def t_supply_low(rng):
    cv = Canvas(32, 32, (36, 36, 38))
    products_row(cv, rng, 14, [roll, bleach])
    wire_shelf(cv, 14)
    products_row(cv, rng, 29, [bucket_side, roll], gap=2)
    wire_shelf(cv, 29)
    cv.rect(0, 31, 32, 32, (60, 58, 56))
    cv.vline(0, 0, 32, (200, 204, 206))
    return cv


def lockers(rng):
    cv = Canvas(32, 64)
    cinder(cv, rng, 0, 8)
    base = (92, 108, 124)
    for i, (x0, x1) in enumerate(((0, 10), (10, 21), (21, 32))):
        for y in range(6, 62):
            for x in range(x0, x1):
                cv.set(x, y, jit(base, rng, 2))
        cv.vline(x0, 6, 62, (60, 72, 84))
        cv.vline(x0 + 1, 6, 62, (130, 146, 160))
        for y in range(9, 17, 2):                        # vents
            cv.hline(x0 + 3, x1 - 2, y, (50, 60, 70))
        cv.rect(x1 - 4, 30, x1 - 2, 37, (170, 176, 180))  # handle
        cv.set(x1 - 3, 34, (40, 40, 40))
        plate(cv, x0 + 3, 20, x0 + 7, 23, (200, 200, 190))
        for _ in range(3):
            cv.set(rng.randrange(x0 + 2, x1 - 1), rng.randrange(24, 60), (70, 82, 94))
    cv.rect(11, 19, 21, 26, (230, 230, 220))              # name tape
    text_c(cv, "SAM", 16, 20, (30, 30, 30))
    cv.rect(0, 6, 32, 7, (130, 146, 160))
    cv.rect(0, 62, 32, 64, (40, 44, 48))
    return cv


def t_breaker_wall(rng):
    cv = Canvas(32, 32)
    cinder(cv, rng)
    for x in (10, 15, 20):
        cv.rect(x, 0, x + 2, 5, (140, 144, 146))
        cv.vline(x, 0, 5, (190, 194, 196))
    cv.rect(6, 5, 26, 30, (150, 154, 152))               # panel box
    cv.frame(6, 5, 26, 30, (200, 204, 200), (80, 84, 82))
    cv.rect(8, 8, 24, 27, (136, 140, 138))
    cv.vline(16, 8, 27, (90, 94, 92))
    cv.rect(21, 15, 23, 19, (60, 60, 60))                # latch
    plate(cv, 9, 9, 15, 13, (240, 210, 40))
    cv.hline(10, 14, 11, (20, 20, 20))
    cv.rect(26, 12, 31, 20, (130, 134, 132))             # disconnect box
    cv.frame(26, 12, 31, 20, (180, 184, 180), (70, 74, 72))
    cv.rect(28, 14, 29, 18, (200, 40, 30))
    return cv


def t_time_clock(rng):
    cv = Canvas(32, 32)
    cinder(cv, rng)
    cv.rect(2, 6, 13, 20, (196, 186, 160))                # time clock body
    cv.frame(2, 6, 13, 20, (226, 218, 196), (120, 110, 90))
    cv.rect(4, 8, 11, 13, (230, 230, 220))
    cv.set(7, 10, (20, 20, 20))
    cv.set(8, 10, (20, 20, 20))
    cv.set(7, 9, (20, 20, 20))
    cv.rect(5, 15, 10, 17, (40, 40, 40))                  # card slot
    cv.rect(15, 4, 30, 28, (110, 100, 86))                # card rack
    cv.frame(15, 4, 30, 28, (150, 140, 120), (70, 60, 50))
    for row, y in enumerate(range(6, 27, 5)):
        cv.hline(16, 29, y + 4, (60, 52, 44))
        for x in range(17, 29, 4):
            if rng.random() < 0.8:
                cv.rect(x, y, x + 3, y + 4, (236, 232, 218))
                cv.hline(x, x + 3, y, rng.choice([(200, 60, 50), (60, 100, 190), (236, 232, 218)]))
    return cv


def t_chem_cage(rng):
    cv = Canvas(32, 32, (26, 26, 28))
    cylinder(cv, 3, 15, 12, 31, (40, 80, 160))            # drum
    cv.hline(3, 15, 16, (30, 60, 120))
    cv.hline(3, 15, 26, (30, 60, 120))
    plate(cv, 6, 19, 12, 23, (240, 240, 230))
    cv.set(9, 21, (220, 40, 30))
    for x in (18, 24):
        bleach(cv, x, 31, rng)
    for x in (18, 23):
        jug(cv, x, 18, rng)
    cv.hline(16, 32, 18, (120, 120, 120))
    for y in range(32):                                   # diamond mesh
        for x in range(32):
            if (x + y) % 6 == 0 or (x - y) % 6 == 0:
                cv.set(x, y, (170, 172, 168), 0.75)
    cv.rect(0, 0, 2, 32, (130, 132, 128))
    cv.vline(0, 0, 32, (180, 182, 178))
    plate(cv, 4, 3, 29, 10, (240, 200, 30))
    text_c(cv, "CAUTION", 16, 4, (20, 20, 20))
    return cv


def t_wash_sign(rng):
    cv = t_cinder(rng)
    plate(cv, 5, 4, 27, 29, (234, 232, 220), (180, 176, 164))
    for i, w in enumerate(("STAFF", "MUST", "WASH", "HANDS")):
        text_c(cv, w, 16, 6 + i * 6, (40, 70, 150) if i != 2 else (190, 40, 36))
    stain_drip(cv, 14, 26, 4, 30, (160, 130, 70), 0.45)
    cv.set(6, 5, (120, 120, 120))
    cv.set(25, 5, (120, 120, 120))
    return cv


def exit_door2(rng, face):
    """Back exit door variants (32x96, same layout as exit_door). face: in / out / danny."""
    cv = Canvas(32, 96)
    if face == "out":
        bricks(cv, rng, 0, 26, dirt=False)
        # caged wall-pack light above the door
        glow(cv, 16, 12, 14, (255, 190, 110), 0.5)
        cv.rect(11, 6, 21, 15, (60, 56, 50))
        cv.rect(12, 7, 20, 14, (255, 214, 150))
        for x in range(12, 20, 2):
            cv.vline(x, 7, 14, (50, 46, 40))
        cv.hline(11, 21, 10, (50, 46, 40))
    else:
        cinder(cv, rng, 0, 26)
        cv.rect(8, 6, 24, 15, (230, 228, 220))
        cv.frame(8, 6, 24, 15, (250, 250, 244), (150, 150, 146))
        text_c(cv, "EXIT", 16, 8, (220, 30, 26))
    cv.rect(0, 26, 32, 29, (70, 76, 74))
    cv.hline(0, 32, 26, (120, 128, 124))
    cv.vline(0, 29, 96, (70, 76, 74))
    cv.vline(31, 29, 96, (50, 54, 52))
    for y in range(29, 96):
        for x in range(1, 31):
            cv.set(x, y, jit((104, 116, 110) if face != "out" else (92, 102, 98), rng, 3))
    cv.hline(1, 31, 29, (140, 150, 144))
    if face == "out":
        for y in range(29, 96):                           # weathering streaks
            for x in range(1, 31):
                if rng.random() < 0.08 + 0.3 * (y - 29) / 67:
                    cv.set(x, y, (120, 74, 44), 0.45)
        cv.rect(24, 62, 27, 70, (150, 150, 146))          # keyed lever
        cv.rect(20, 63, 27, 65, (190, 190, 186))
        cv.set(25, 68, (30, 30, 30))
        cv.rect(1, 84, 31, 96, (80, 86, 82))
    elif face == "in":
        cv.rect(5, 40, 27, 61, (234, 232, 224))
        cv.frame(5, 40, 27, 61, (250, 250, 246), (150, 150, 146))
        text_c(cv, "ALARM", 16, 42, (200, 30, 28))
        text_c(cv, "WILL", 16, 48, (200, 30, 28))
        text_c(cv, "SOUND", 16, 54, (200, 30, 28))
    if face != "out":
        cv.rect(3, 64, 29, 68, (176, 180, 182))
        cv.hline(3, 29, 64, (220, 224, 226))
        cv.hline(3, 29, 67, (60, 62, 64))
        cv.rect(3, 63, 7, 69, (60, 62, 64))
        cv.rect(25, 63, 29, 69, (60, 62, 64))
        cv.rect(3, 86, 31, 96, (88, 96, 92))
    if face == "danny":
        # D A N N Y gouged into the paint, crooked, gone over many times
        x = 5
        for i, ch in enumerate("DANNY"):
            g = FONT[ch]
            oy = 40 + (i % 2) + i // 3
            for gy, row in enumerate(g):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        for d in range(3):
                            px, py = x + gx * 1, oy + gy * 3 + d
                            cv.set(px, py, (196, 204, 200))
                            cv.set(px + 1, py, (60, 66, 62))
            x += len(g[0]) + 1
        for k in range(5):                                # tally gouges
            cv.vline(6 + k * 2, 72, 80 + (k % 2), (190, 198, 194))
        cv.hline(5, 15, 77, (190, 198, 194))
    cv.hline(0, 32, 95, (30, 30, 30))
    return cv


def t_schedule(rng):
    cv = t_cinder(rng)
    cv.rect(2, 3, 30, 28, (170, 128, 80))
    cv.frame(2, 3, 30, 28, (130, 92, 56), (90, 62, 36))
    for _ in range(50):
        cv.set(rng.randrange(3, 29), rng.randrange(4, 27), (146, 104, 62), 0.6)
    cv.rect(4, 5, 21, 26, (240, 238, 228))                # schedule grid
    for x in range(4, 22, 3):
        cv.vline(x, 8, 26, (150, 150, 150))
    for y in range(8, 26, 3):
        cv.hline(4, 21, y, (150, 150, 150))
    cv.rect(4, 5, 21, 8, (60, 60, 64))
    for _ in range(9):
        x, y = rng.randrange(5, 20), rng.randrange(9, 25)
        cv.set(x, y, (40, 50, 140))
        cv.set(x + 1, y, (40, 50, 140))
    cv.set(12, 4, (220, 30, 30))
    cv.rect(23, 6, 29, 12, (250, 230, 110))               # sticky notes
    cv.hline(24, 28, 8, (90, 80, 60))
    cv.rect(23, 15, 29, 22, (240, 238, 228))
    cv.hline(24, 28, 17, (90, 90, 90))
    cv.hline(24, 27, 19, (90, 90, 90))
    cv.set(26, 15, (30, 90, 220))
    return cv


def t_cinder_c(rng):
    cv = t_cinder(rng)
    cv.rect(3, 6, 20, 22, (162, 162, 152))                # patch of fresher paint (over graffiti)
    for _ in range(25):
        cv.set(rng.randrange(3, 20), rng.randrange(6, 22), (120, 120, 112), 0.25)
    x, y = 24, 0                                          # crack
    while y < 32:
        cv.set(x, y, (80, 80, 74))
        y += 1
        x += rng.choice((-1, 0, 0, 1))
    return cv


def t_cinder_d(rng):
    cv = t_cinder(rng)
    cv.rect(0, 4, 32, 6, (100, 80, 56))                   # hook rail
    cv.hline(0, 32, 4, (140, 112, 80))
    for x in (5, 16, 26):
        cv.rect(x, 6, x + 1, 8, (60, 60, 60))
    cv.rect(3, 8, 9, 14, (60, 120, 70))                   # dustpan
    cv.rect(5, 6, 7, 8, (60, 120, 70))
    for y in range(8, 22):                                # coiled hose
        r = 5
        cv.set(16 + int(math.cos(y * 1.1) * r), y, (50, 120, 60))
        cv.set(16 + int(math.cos(y * 1.1) * r) + 1, y, (40, 90, 50))
    cv.rect(25, 8, 28, 30, (170, 130, 80))                # squeegee handle
    cv.rect(22, 28, 31, 30, (40, 40, 40))
    return cv


def t_calendar(rng):
    cv = t_office(rng)
    cv.rect(9, 3, 23, 28, (238, 234, 222))
    cv.rect(10, 4, 22, 12, (110, 130, 120))               # faded picture (a pickup by a lake)
    cv.rect(10, 9, 22, 12, (80, 96, 90))
    cv.rect(13, 8, 19, 10, (150, 60, 50))
    text_c(cv, "OCT", 16, 13, (40, 40, 40))
    for y in range(19, 27, 2):
        for x in range(10, 22, 2):
            cv.set(x, y, (120, 120, 120))
    cv.set(17, 23, (210, 30, 30))
    cv.set(18, 22, (210, 30, 30))
    cv.set(16, 22, (210, 30, 30))
    cv.set(17, 21, (210, 30, 30))
    cv.set(16, 2, (180, 180, 180))
    cv.rect(9, 3, 23, 28, (230, 210, 150), 0.12)          # yellowed
    return cv


def filing(rng):
    cv = Canvas(32, 64)
    wood_panel(cv, rng)
    cv.rect(0, 59, 32, 64, (58, 38, 24))
    for x0 in (1, 16):
        for y in range(22, 63):
            for x in range(x0, x0 + 15):
                cv.set(x, y, jit((150, 146, 120), rng, 2))
        for k in range(4):
            y0 = 23 + k * 10
            cv.frame(x0 + 1, y0, x0 + 14, y0 + 9, (180, 176, 150), (100, 96, 76))
            cv.rect(x0 + 5, y0 + 2, x0 + 10, y0 + 4, (210, 210, 200))
            cv.rect(x0 + 6, y0 + 5, x0 + 9, y0 + 6, (90, 90, 90))
    cv.rect(2, 16, 12, 22, (176, 136, 88))                # file box on top
    cv.hline(2, 12, 16, (200, 160, 110))
    cv.rect(21, 12, 26, 22, (150, 80, 50))                # dead plant
    for i in range(6):
        cv.set(22 + i % 4, 8 + i, (110, 100, 50))
    return cv


def t_safe(rng):
    cv = t_office_low(rng)
    cv.rect(5, 9, 27, 31, (34, 36, 38))
    cv.frame(5, 9, 27, 31, (80, 84, 88), (14, 14, 16))
    cv.frame(7, 11, 25, 29, (60, 64, 68), (20, 20, 22))
    cv.rect(13, 16, 18, 21, (170, 170, 160))              # dial
    cv.set(15, 16, (30, 30, 30))
    cv.rect(20, 18, 23, 20, (180, 160, 90))               # handle
    plate(cv, 9, 25, 16, 27, (180, 150, 70))
    return cv


def t_photo_outline(rng):
    cv = t_office(rng)
    cv.rect(10, 7, 22, 22, (120, 84, 56))                 # unfaded patch where a frame hung
    cv.frame(10, 7, 22, 22, (130, 92, 62), (110, 76, 50))
    cv.set(16, 5, (180, 180, 170))                        # nail
    cv.set(16, 6, (90, 90, 90))
    return cv


def t_cctv_rack(rng):
    cv = t_office(rng)
    for x in (12, 14, 15, 19):                            # cables
        cv.vline(x, 0, 32, (20, 20, 22))
    cv.rect(5, 6, 27, 26, (40, 42, 46))                   # small wall rack
    cv.frame(5, 6, 27, 26, (80, 84, 90), (20, 20, 22))
    for y0 in (8, 14, 20):
        cv.rect(7, y0, 25, y0 + 4, (26, 28, 30))
        cv.hline(7, 25, y0, (70, 72, 76))
        for x in range(9, 15, 2):
            cv.set(x, y0 + 2, rng.choice([(60, 240, 120), (60, 240, 120), (250, 180, 40)]))
    cv.rect(21, 8, 24, 12, (90, 140, 230))                # "REC" display
    cv.set(22, 21, (240, 40, 30))
    return cv


def t_office_b(rng):
    cv = t_office(rng)
    for y in range(4, 20):                                # water bubble / warped panel
        for x in range(18, 28):
            d = math.hypot((x - 23) / 5, (y - 12) / 8)
            if d < 1:
                cv.set(x, y, (150, 120, 80), 0.25 * (1 - d))
    stain_drip(cv, 20, 26, 12, 32, (40, 30, 20), 0.3)
    cv.rect(4, 22, 9, 30, (220, 210, 190))                # outlet
    cv.frame(4, 22, 9, 30, (240, 232, 214), (150, 140, 120))
    cv.set(6, 24, (40, 40, 40))
    cv.set(6, 27, (40, 40, 40))
    return cv


def t_office_c(rng):
    cv = t_office(rng)
    cv.rect(6, 5, 26, 24, (236, 234, 226))                # evacuation map
    cv.frame(6, 5, 26, 24, (200, 200, 196), (120, 120, 116))
    text(cv, "EXIT", 8, 6, (200, 30, 30))
    for x0, y0, x1, y1 in ((8, 13, 24, 22), (8, 13, 15, 18), (18, 16, 24, 22)):
        cv.frame(x0, y0, x1, y1, (60, 60, 60), (60, 60, 60))
    for x in range(10, 22):
        cv.set(x, 20, (210, 40, 40))
    cv.set(14, 15, (210, 40, 40))
    cv.vline(14, 15, 20, (210, 40, 40))
    cv.set(21, 19, (210, 40, 40))
    return cv


def stall(rng, sign=False):
    cv = Canvas(32, 64)
    wall_tiles(cv, rng)
    for y in range(54, 64):                               # gap under the partition: shadow
        cv.mul(0, y, 32, y + 1, 0.55)
    cv.rect(0, 10, 32, 54, (176, 166, 140))
    for y in range(10, 54):
        for x in range(3, 32):
            cv.set(x, y, jit((176, 166, 140), rng, 2))
    cv.hline(0, 32, 10, (206, 196, 170))
    cv.hline(0, 32, 53, (120, 110, 90))
    cv.rect(0, 0, 3, 64, (190, 194, 198))                 # chrome pilaster
    cv.vline(0, 0, 64, (230, 232, 236))
    cv.frame(5, 12, 30, 52, (196, 186, 160), (130, 120, 100))  # door
    cv.rect(25, 30, 28, 33, (200, 204, 208))              # latch
    cv.rect(26, 31, 27, 32, (200, 40, 40) if sign else (40, 160, 60))
    for _ in range(10):                                   # scratches
        x, y = rng.randrange(6, 28), rng.randrange(14, 50)
        cv.hline(x, x + rng.randint(2, 5), y, (206, 198, 178))
    if sign:
        cv.rect(9, 20, 24, 31, (244, 244, 238))
        cv.rect(14, 19, 19, 21, (220, 220, 190), 0.8)     # tape
        text_c(cv, "OUT OF", 16, 21, (30, 30, 30))
        text_c(cv, "ORDER", 16, 27, (200, 30, 30))
    return cv


def t_restroom_graffiti(rng):
    cv = t_restroom(rng)
    for _ in range(6):                                    # scratched marks
        x, y = rng.randrange(2, 28), rng.randrange(2, 28)
        for i in range(rng.randint(3, 7)):
            cv.set(x + i, y + rng.randint(-1, 1), (220, 236, 230))
    text(cv, "J.R", 4, 6, (230, 240, 236))
    for k in range(5):
        cv.vline(18 + k * 2, 18, 24, (226, 238, 232))
    cv.hline(17, 27, 21, (226, 238, 232))
    for i in range(10):                                   # marker scribble
        cv.set(6 + i, 24 + int(math.sin(i) * 2), (30, 30, 60))
    return cv


def t_restroom_stain(rng):
    cv = t_restroom(rng)
    for y in range(32):
        for x in range(32):
            d = math.hypot((x - 16) / 14, (y - 2) / 22)
            if d < 1:
                cv.set(x, y, (120, 96, 50), 0.4 * (1 - d))
            if 0.9 < d < 1.0:
                cv.set(x, y, (100, 76, 40), 0.35)
    return cv


def t_alley_brick(rng):
    cv = Canvas(32, 32)
    bricks(cv, rng, 0, 32, dirt=False)
    cv.mul(0, 0, 32, 32, 0.75)
    for sx in (rng.randrange(32), rng.randrange(32), rng.randrange(32)):
        for y in range(32):
            cv.set(sx, y, (20, 18, 16), 0.3)
            cv.set(sx + 1, y, (20, 18, 16), 0.15)
    speckle(cv, rng, 40, (20, 20, 18), 0.5)
    return cv


def t_alley_low(rng):
    cv = t_alley_brick(rng)
    grime_bottom(cv, 12, 0.5)
    for _ in range(30):
        cv.set(rng.randrange(32), rng.randrange(24, 32), (110, 120, 110), 0.4)  # moss / splash
    return cv


def t_alley_light(rng):
    cv = t_alley_brick(rng)
    glow(cv, 16, 14, 18, (255, 180, 100), 0.55)
    cv.rect(10, 8, 22, 19, (60, 56, 50))
    cv.rect(11, 9, 21, 18, (255, 210, 140))
    cv.rect(12, 10, 20, 13, (255, 240, 200))
    for x in range(11, 21, 2):
        cv.vline(x, 9, 18, (50, 46, 40))
    cv.hline(10, 22, 13, (50, 46, 40))
    cv.rect(15, 19, 17, 32, (60, 60, 64))                 # conduit down
    for p in ((7, 6), (24, 9), (20, 4)):
        cv.set(p[0], p[1], (30, 30, 30))                  # moths
    return cv


def t_alley_pipes(rng):
    cv = t_alley_brick(rng)
    cv.rect(5, 0, 9, 32, (110, 116, 112))                 # downspout
    cv.vline(5, 0, 32, (150, 156, 150))
    cv.vline(8, 0, 32, (60, 64, 62))
    for y in (6, 22):
        cv.rect(4, y, 10, y + 2, (80, 84, 82))
    for x in (20, 23):
        cv.rect(x, 0, x + 2, 32, (90, 94, 98))
        cv.vline(x, 0, 32, (140, 144, 148))
    stain_drip(cv, 3, 12, 0, 32, (40, 60, 50), 0.25)
    return cv


def t_ac_unit(rng):
    cv = t_alley_low(rng)
    cv.rect(2, 8, 30, 29, (176, 170, 150))
    cv.frame(2, 8, 30, 29, (210, 204, 184), (100, 96, 84))
    for y in range(10, 27):
        for x in range(4, 28):
            d = math.hypot(x - 16, (y - 18.5) * 1.1)
            if d < 9:
                cv.set(x, y, (50, 50, 50) if (int(d) % 2 or (x + y) % 3 == 0) else (110, 106, 96))
    cv.rect(15, 17, 18, 20, (80, 80, 80))
    cv.rect(0, 29, 32, 32, (120, 118, 112))               # pad
    cv.rect(29, 12, 32, 14, (40, 40, 40))                 # line set into the wall
    for x in range(4, 28):
        if rng.random() < 0.3:
            cv.set(x, 28, (130, 80, 40))
    return cv


SHED_C = (118, 112, 100)


def shed_planks(cv, rng, y0=0, y1=None):
    y1 = cv.h if y1 is None else y1
    for x in range(32):
        board = x // 6 if x < 30 else 5
        brng = random.Random(board * 13 + 5)
        base = shade(SHED_C, brng.uniform(0.82, 1.05))
        for y in range(y0, y1):
            if x % 6 == 5 or x == 31:
                c = (30, 28, 24)
            else:
                g = 1 + 0.08 * math.sin(y * 0.4 + x * 2.1 + brng.random() * 6)
                c = jit(shade(base, g), rng, 4)
            cv.set(x, y, c)
    for _ in range(4):
        cv.set(rng.randrange(32), rng.randrange(y0, y1), (40, 36, 30))
    for x in range(2, 30, 6):
        cv.set(x, y0 + 3, (70, 50, 40))


def t_shed_plank(rng):
    cv = Canvas(32, 32)
    shed_planks(cv, rng)
    for _ in range(40):
        cv.set(rng.randrange(32), rng.randrange(24, 32), (70, 90, 50), 0.5)  # moss
    return cv


def shed_door(rng):
    cv = Canvas(32, 64)
    shed_planks(cv, rng)
    cv.mul(0, 0, 32, 64, 0.9)
    for y in (8, 56):                                     # Z brace
        cv.rect(0, y, 32, y + 4, (100, 92, 80))
        cv.hline(0, 32, y, (140, 132, 116))
    for i in range(48):
        x = int(2 + i * 28 / 48)
        cv.rect(x, 56 - i, x + 4, 57 - i, (100, 92, 80))
    for y in (9, 57):                                     # strap hinges
        cv.rect(0, y + 1, 9, y + 3, (50, 46, 44))
    cv.rect(22, 27, 30, 30, (90, 90, 88))                 # hasp + padlock ~1.1 m
    cv.rect(24, 30, 29, 36, (160, 140, 60))
    cv.rect(25, 28, 28, 30, (180, 180, 176))
    cv.set(26, 33, (40, 30, 10))
    stain_drip(cv, 22, 30, 36, 50, (110, 60, 30), 0.4)
    return cv


def woods_bg(cv, rng, undergrowth=False, tops=False):
    for y in range(cv.h):
        for x in range(cv.w):
            cv.set(x, y, jit((10, 12, 14), rng, 2))
    trng = random.Random(55)
    if tops:
        for _ in range(40):
            x, y = trng.randrange(32), trng.randrange(32)
            for dy in range(6):
                w = dy
                cv.rect(x - w, y + dy, x + w + 1, y + dy + 1, (16, 24, 20))
        speckle(cv, rng, 30, (28, 36, 40), 0.6)
        return
    for x in (2, 11, 19, 27):
        w = trng.randint(2, 4)
        for y in range(cv.h):
            for d in range(w):
                cv.set(x + d, y, (26 + d * 4, 24 + d * 3, 22 + d * 2))
    for _ in range(14):                                   # branches
        x, y = trng.randrange(32), trng.randrange(32)
        cv.hline(x, x + trng.randint(3, 8), y, (18, 22, 18))
    if undergrowth:
        for x in range(32):
            h = 6 + int(4 * math.sin(x * 0.9) + trng.randint(0, 4))
            for y in range(32 - h, 32):
                cv.set(x, y, (18 + (y % 3) * 3, 30 + (x % 4) * 2, 20))


def t_woods_low(rng):
    cv = Canvas(32, 32)
    woods_bg(cv, rng, undergrowth=True)
    return cv


def t_woods(rng):
    cv = Canvas(32, 32)
    woods_bg(cv, rng)
    return cv


def t_woods_top(rng):
    cv = Canvas(32, 32)
    woods_bg(cv, rng, tops=True)
    return cv


def t_fence(rng):
    cv = Canvas(32, 32)
    woods_bg(cv, rng, undergrowth=True)
    for y in range(32):
        for x in range(32):
            if (x + y) % 5 == 0 or (x - y) % 5 == 0:
                cv.set(x, y, (140, 144, 146), 0.8)
    cv.rect(0, 0, 2, 32, (130, 134, 136))
    cv.vline(0, 0, 32, (180, 184, 186))
    return cv


def logo_strip(rng):
    """Front header sign over 5 tiles (band 2 of window cells, 2.0-3.0 m)."""
    cv = Canvas(160, 32)
    for y in range(32):
        for x in range(160):
            cv.set(x, y, jit((180, 178, 168), rng, 3))
    cv.rect(2, 1, 158, 22, (24, 20, 20))
    cv.rect(4, 3, 156, 20, (150, 26, 24))
    for y in range(3, 20):
        cv.mul(4, y, 156, y + 1, 1.15 - abs(y - 11) * 0.025)
    tw = text_w("LAST STOP", 3)
    bw = text_w("24/7", 2) + 6
    x0 = (160 - (tw + 8 + bw)) // 2
    for dx, dy in ((1, 1), (-1, 0), (1, 0), (0, 1), (0, -1)):  # soft glow
        text(cv, "LAST STOP", x0 + dx, 4 + dy, (255, 140, 120), 3, 0.35)
    text(cv, "LAST STOP", x0, 4, (255, 248, 236), 3)
    bx = x0 + tw + 8
    cv.rect(bx, 5, bx + bw, 18, (236, 210, 90))
    cv.frame(bx, 5, bx + bw, 18, (255, 236, 140), (160, 130, 40))
    text(cv, "24/7", bx + 3, 7, (40, 26, 16), 2)
    aluminum_h(cv, 22, 27, 0, 160)
    night_glass(cv, 0, 27, 160, 32, rng, 2)
    return cv


def t_canopy_fascia(rng):
    cv = Canvas(32, 32)
    for y0 in (0, 16):
        cv.rect(0, y0, 32, y0 + 3, (236, 236, 230))
        cv.rect(0, y0 + 3, 32, y0 + 10, (160, 30, 28))
        cv.hline(0, 32, y0 + 3, (190, 50, 40))
        cv.rect(0, y0 + 10, 32, y0 + 13, (230, 230, 224))
        cv.rect(0, y0 + 13, 32, y0 + 16, (120, 120, 118))
    for _ in range(12):
        cv.set(rng.randrange(32), rng.randrange(32), (90, 90, 86), 0.4)
    return cv


def t_curb(rng, island=False):
    cv = Canvas(32, 32)
    base = (206, 170, 40) if island else (130, 128, 122)
    for y in range(32):
        for x in range(32):
            cv.set(x, y, jit(base, rng, 6))
    if island:
        for _ in range(60):                               # chipped paint
            x, y = rng.randrange(32), rng.randrange(32)
            cv.set(x, y, (130, 128, 122))
        for _ in range(5):                                # tire scuffs
            x, y = rng.randrange(32), rng.randrange(8, 32)
            cv.hline(x, x + rng.randint(4, 10), y, (30, 30, 30), 0.6)
    cv.hline(0, 32, 0, shade(base, 1.2))
    cv.vline(0, 0, 32, shade(base, 0.8))
    speckle(cv, rng, 30, (60, 60, 56), 0.4)
    return cv


def propane(rng):
    cv = Canvas(32, 64)
    siding(cv, rng, 0, 20)
    cv.rect(0, 19, 32, 64, (30, 32, 36))
    for i, x0 in enumerate((3, 12, 21)):                  # tanks
        for row, yb in ((0, 42), (1, 63)):
            cylinder(cv, x0, x0 + 8, yb - 16, yb - 1, (220, 222, 220))
            cv.rect(x0 + 1, yb - 19, x0 + 7, yb - 16, (150, 150, 150))
            cv.hline(x0, x0 + 8, yb - 10, (40, 90, 170))
    cv.hline(0, 32, 42, (220, 224, 226))
    for y in range(19, 64):                               # mesh
        for x in range(32):
            if (x + y) % 4 == 0 or (x - y) % 4 == 0:
                cv.set(x, y, (210, 214, 216), 0.5)
    cv.rect(0, 19, 32, 21, (236, 236, 236))
    cv.rect(0, 19, 2, 64, (236, 236, 236))
    cv.rect(30, 19, 32, 64, (200, 200, 200))
    plate(cv, 1, 22, 31, 29, (30, 80, 170))
    text_c(cv, "PROPANE", 16, 23, (250, 250, 250))
    cv.rect(14, 48, 18, 52, (200, 170, 40))               # padlock
    return cv


def air_water(rng):
    cv = Canvas(32, 64)
    siding(cv, rng, 0, 20)
    cv.rect(4, 19, 28, 64, (180, 36, 32))
    for y in range(19, 64):
        cv.set(4, y, (210, 60, 50))
        cv.set(27, y, (120, 24, 22))
    cv.hline(4, 28, 19, (220, 70, 60))
    text_c(cv, "AIR", 16, 22, (250, 250, 244), 2)
    cv.rect(8, 34, 24, 40, (230, 230, 220))               # gauge / instructions
    cv.rect(10, 35, 14, 39, (40, 40, 40))
    cv.rect(18, 35, 22, 37, (40, 40, 40))
    cv.rect(20, 42, 23, 46, (60, 60, 60))                 # coin slot
    cv.rect(21, 43, 22, 45, (20, 20, 20))
    for t in range(60):                                   # coiled hose
        a = t / 60 * math.pi * 4
        cv.set(14 + math.cos(a) * 6, 52 + math.sin(a) * 4, (20, 20, 20))
    cv.rect(4, 60, 28, 64, (60, 20, 18))
    return cv


def endcap(rng):
    cv = Canvas(32, 64, (40, 40, 40))
    cv.rect(0, 0, 32, 6, (40, 40, 40))
    cv.rect(0, 0, 32, 9, (190, 30, 28))                   # promo header (to 1.8 m)
    cv.hline(0, 32, 0, (220, 60, 50))
    text_c(cv, "2 FOR 5", 16, 2, (255, 240, 120))
    cv.rect(0, 9, 32, 10, (120, 20, 18))
    shelf_section(cv, rng, 10, 30, [chip_bag], 1.0)
    shelf_edge(cv, 30, rng)
    y = 63
    while y > 34:                                         # stacked 12-packs
        x = -rng.randint(0, 5)
        while x < 32:
            twelve_pack(cv, x, y, rng)
            x += 10
        y -= 6
    cv.rect(0, 62, 32, 64, (90, 90, 88))
    return cv


def magazines(rng):
    cv = Canvas(32, 64, (60, 52, 44))
    covers = [(200, 40, 40), (40, 40, 44), (230, 200, 60), (60, 120, 200), (240, 240, 236), (180, 60, 140)]
    for y0 in (8, 20, 32):                                # tilted rows of magazines
        x = 1
        while x < 30:
            c = rng.choice(covers)
            cv.rect(x, y0, x + 6, y0 + 9, c)
            cv.rect(x + 1, y0 + 1, x + 5, y0 + 3, (250, 250, 250) if c[0] < 200 else (30, 30, 30))
            cv.rect(x + 1, y0 + 4, x + 5, y0 + 8, mix(c, (200, 160, 130), 0.5))
            x += 7
        cv.rect(0, y0 + 9, 32, y0 + 11, (150, 130, 100))
        cv.hline(0, 32, y0 + 9, (190, 170, 130))
    for y0 in (44, 52):                                   # newspapers
        cv.rect(1, y0, 31, y0 + 6, (214, 212, 200))
        for yy in range(y0 + 2, y0 + 6, 2):
            cv.hline(2, 30, yy, (120, 120, 116))
        cv.rect(2, y0, 14, y0 + 2, (40, 40, 40))
    cv.rect(0, 59, 32, 64, (40, 34, 30))
    return cv


def atm(rng):
    cv = Canvas(32, 64)
    store_wall(cv, rng)
    cv.rect(3, 4, 29, 64, (150, 156, 162))
    cv.frame(3, 4, 29, 64, (196, 200, 206), (80, 84, 90))
    cv.rect(3, 4, 29, 9, (30, 70, 140))
    text_c(cv, "ATM", 16, 5, (250, 250, 250))
    cv.rect(7, 11, 25, 21, (20, 24, 30))                  # screen
    cv.rect(8, 12, 24, 20, (40, 110, 190))
    cv.hline(10, 22, 14, (200, 230, 250))
    cv.hline(10, 18, 17, (200, 230, 250))
    for y in range(24, 31, 2):                            # keypad
        for x in range(10, 19, 3):
            cv.rect(x, y, x + 2, y + 1, (220, 220, 214))
    cv.rect(20, 24, 24, 26, (40, 180, 70))
    cv.rect(20, 28, 24, 30, (200, 40, 40))
    cv.rect(20, 33, 26, 35, (30, 30, 30))                 # card slot (~1.0 m)
    cv.set(21, 33, (60, 240, 120))
    cv.rect(8, 38, 24, 41, (40, 40, 44))                  # cash slot
    cv.rect(5, 44, 27, 60, (130, 136, 142))
    cv.frame(5, 44, 27, 60, (170, 176, 180), (90, 96, 100))
    cv.rect(3, 60, 29, 64, (40, 40, 44))
    return cv


def t_lottery(rng):
    cv = t_store_wall(rng)
    cv.rect(2, 3, 30, 27, (20, 18, 30))
    cv.frame(2, 3, 30, 27, (200, 170, 60), (120, 100, 30))
    text_c(cv, "JACKPOT", 16, 5, (250, 210, 60))
    cv.rect(4, 12, 28, 20, (10, 8, 8))
    text_c(cv, "$41M", 16, 14, (255, 60, 40))
    cv.rect(4, 21, 28, 27, (60, 30, 120))
    text_c(cv, "LOTTO", 16, 21, (240, 240, 250))
    return cv


def t_fountain(rng):
    cv = t_store_wall(rng)
    cv.rect(1, 2, 31, 29, (176, 180, 184))
    cv.frame(1, 2, 31, 29, (220, 224, 228), (100, 104, 108))
    for i, x0 in enumerate(range(3, 29, 5)):              # lit brand panels
        c = [(200, 30, 30), (40, 40, 44), (60, 160, 70), (230, 120, 30), (40, 90, 200)][i % 5]
        cv.rect(x0, 5, x0 + 4, 13, c)
        cv.rect(x0 + 1, 7, x0 + 3, 9, (250, 250, 250))
        cv.rect(x0 + 1, 14, x0 + 3, 18, (60, 60, 64))     # nozzle + lever
        cv.rect(x0 + 1, 18, x0 + 3, 19, (220, 220, 220))
    cv.rect(2, 26, 30, 29, (60, 64, 68))                  # drip tray
    for x in range(3, 29, 2):
        cv.set(x, 27, (30, 30, 30))
    return cv


def t_slushie(rng):
    cv = t_store_wall(rng)
    cv.rect(1, 22, 31, 30, (170, 174, 178))               # base
    cv.hline(1, 31, 22, (210, 214, 218))
    text_c(cv, "FROZEN", 16, 24, (40, 80, 180))
    for x0, c in ((2, (220, 40, 60)), (17, (40, 110, 230))):
        cv.rect(x0, 3, x0 + 13, 22, shade(c, 0.9))
        for y in range(3, 22):
            cv.set(x0, y, (230, 236, 240), 0.5)
            cv.set(x0 + 12, y, (120, 130, 140), 0.5)
        for y in range(3, 9):
            cv.hline(x0 + 1, x0 + 12, y, (220, 230, 236), 0.6)  # empty top of the bowl
        for y in range(10, 21, 3):                         # auger
            cv.hline(x0 + 4, x0 + 9, y, mix(c, (255, 255, 255), 0.4))
        cv.rect(x0 + 2, 1, x0 + 11, 3, (60, 64, 70))
    return cv


def t_hotdog(rng):
    cv = t_store_wall(rng)
    cv.rect(1, 10, 31, 30, (70, 60, 50))
    cv.frame(1, 10, 31, 30, (200, 204, 208), (90, 94, 98))
    for y in range(11, 29):
        cv.hline(2, 30, y, (255, 210, 140), 0.25)
    for y0 in (16, 20, 24):
        cv.rect(2, y0 + 2, 30, y0 + 3, (190, 194, 198))  # rollers
        x = 3
        while x < 27:
            cv.rect(x, y0, x + 6, y0 + 2, (170, 70, 50))
            cv.hline(x, x + 6, y0, (210, 110, 80))
            x += 8
    for y in range(11, 29):                               # glass sheen
        cv.set(4 + (y - 11) // 2, y, (255, 255, 255), 0.25)
    plate(cv, 9, 4, 23, 9, (250, 200, 40))
    text_c(cv, "HOT", 16, 4, (180, 30, 20))
    return cv


def t_poster_energy(rng):
    cv = t_store_wall(rng)
    cv.rect(6, 2, 26, 30, (16, 16, 18))
    for i in range(3):                                    # claw marks
        for y in range(5, 18):
            cv.set(10 + i * 3 + (y - 5) // 4, y, (90, 230, 60))
    cv.rect(13, 18, 19, 28, (30, 30, 34))                 # can
    cv.rect(13, 21, 19, 25, (90, 230, 60))
    cv.hline(13, 19, 18, (170, 170, 176))
    cv.rect(6, 2, 26, 30, (255, 255, 255), 0.05)
    return cv


def t_poster_hiring(rng):
    cv = t_store_wall(rng)
    cv.rect(5, 3, 27, 29, (246, 236, 140))
    cv.frame(5, 3, 27, 29, (220, 200, 90), (180, 160, 60))
    text_c(cv, "NOW", 16, 6, (200, 30, 30))
    text_c(cv, "HIRING", 16, 12, (200, 30, 30))
    cv.hline(8, 24, 19, (90, 80, 60))
    cv.hline(8, 22, 21, (90, 80, 60))
    for x in range(7, 26, 3):
        cv.vline(x, 24, 29, (240, 236, 220))
    cv.vline(13, 24, 29, (190, 180, 150))                  # one tab torn off
    cv.vline(14, 24, 29, (190, 180, 150))
    return cv


def t_poster_jackpot(rng):
    cv = t_store_wall(rng)
    cv.rect(5, 2, 27, 30, (80, 30, 130))
    for i in range(8):
        a = i / 8 * math.pi * 2
        for r in range(4, 12):
            cv.set(16 + math.cos(a) * r, 13 + math.sin(a) * r, (140, 70, 190))
    text_c(cv, "WIN", 16, 9, (255, 220, 60), 2)
    text_c(cv, "$$$", 16, 22, (255, 220, 60))
    return cv


def t_glass(rng, decal=None, hands=False):
    cv = Canvas(32, 32)
    night_glass(cv, 0, 0, 32, 32, rng, 9)
    aluminum_v(cv, 0, 2, 0, 32)
    if decal == "decal":
        plate(cv, 5, 4, 27, 12, (220, 40, 40))
        text_c(cv, "LOTTO", 16, 6, (250, 250, 250))
        text_c(cv, "ICE COLD", 16, 18, (230, 230, 220), 1, 0.85)
        text_c(cv, "BEER", 16, 24, (240, 200, 60), 1, 0.85)
    if hands:
        handprints(cv, rng)
    return cv


def handprints(cv, rng, n=3, y_range=(6, 24)):
    """Greasy palm + finger smears on glass, seen from inside (pale, low contrast)."""
    for k in range(n):
        cx = 6 + k * 9 + rng.randint(-2, 2)
        cy = rng.randint(*y_range)
        for y in range(cy - 3, cy + 4):
            for x in range(cx - 3, cx + 3):
                if math.hypot(x - cx + 0.5, (y - cy) * 0.9) < 3.2:
                    cv.set(x, y, (180, 190, 200), 0.32)
        for f in range(4):
            fx = cx - 3 + f * 2
            for y in range(cy - 8 + (1 if f in (0, 3) else 0), cy - 3):
                cv.set(fx, y, (180, 190, 200), 0.3)
        for y in range(cy - 1, cy + 2):
            cv.set(cx + 4, y - 2, (180, 190, 200), 0.28)
        for y in range(cy + 4, cy + 4 + rng.randint(3, 8)):   # dragged smear
            cv.set(cx - 1, y, (170, 180, 190), 0.2)
            cv.set(cx, y, (170, 180, 190), 0.2)


def t_clippings(rng):
    cv = Canvas(32, 32)
    shed_planks(cv, rng)
    cv.mul(0, 0, 32, 32, 0.85)
    for x0, y0, w, h in ((2, 3, 12, 14), (16, 2, 13, 10), (15, 14, 9, 14), (3, 19, 10, 10), (25, 15, 6, 9)):
        c = (206, 196, 160)
        cv.rect(x0, y0, x0 + w, y0 + h, c)
        cv.rect(x0 + 1, y0 + 1, x0 + w - 1, y0 + 3, (40, 40, 40))  # headline
        for yy in range(y0 + 4, y0 + h - 1, 2):
            cv.hline(x0 + 1, x0 + w - 1 - (yy % 3), yy, (110, 104, 90))
        if w > 10:
            cv.rect(x0 + w - 5, y0 + 4, x0 + w - 1, y0 + 9, (90, 86, 80))  # photo
        cv.rect(x0 + w // 2 - 1, y0 - 1, x0 + w // 2 + 2, y0 + 1, (230, 224, 190), 0.8)  # tape
    for x in range(8, 22):                                # red string between two
        cv.set(x, 10 + (x - 8) // 3, (190, 30, 30))
    return cv


def t_mirror_smear(rng):
    cv = t_mirror(rng)
    for k in range(4):                                    # long finger drags down the mirror
        x = 8 + k * 3
        for y in range(4, 26 - k * 2):
            cv.set(x + (y // 9), y, (40, 44, 48), 0.45)
    handprints(cv, random.Random(3), 1, (8, 10))
    for y in range(15, 28):                               # wiped arc
        x = int(18 + 6 * math.cos((y - 15) / 13 * math.pi))
        cv.hline(x, x + 5, y, (150, 160, 166), 0.35)
    return cv


def build_tiles2():
    rng = random.Random(2024)
    t = {}
    wh = water_heater(rng)
    t["T_WATER_HEATER"], t["T_WATER_HEATER_LOW"] = wh.crop(0, 0, 32, 32), wh.crop(0, 32, 32, 32)
    t["T_MOP_SINK"] = t_mop_sink(rng)
    t["T_SUPPLY_SHELF"] = t_supply_shelf(rng)
    t["T_SUPPLY_LOW"] = t_supply_low(rng)
    lk = lockers(rng)
    t["T_LOCKERS"], t["T_LOCKERS_LOW"] = lk.crop(0, 0, 32, 32), lk.crop(0, 32, 32, 32)
    t["T_BREAKER_WALL"] = t_breaker_wall(rng)
    t["T_TIME_CLOCK"] = t_time_clock(rng)
    t["T_CHEM_CAGE"] = t_chem_cage(rng)
    t["T_WASH_SIGN"] = t_wash_sign(rng)
    t["T_EXIT_IN"] = exit_door2(rng, "in").crop(0, 32, 32, 32)
    out = exit_door2(rng, "out")
    t["T_EXIT_OUT_TOP"], t["T_EXIT_OUT_LOW"] = out.crop(0, 0, 32, 32), out.crop(0, 64, 32, 32)
    t["T_EXIT_DANNY"] = exit_door2(rng, "danny").crop(0, 32, 32, 32)
    t["T_SCHEDULE"] = t_schedule(rng)
    t["T_CINDER_C"] = t_cinder_c(rng)
    t["T_CINDER_D"] = t_cinder_d(rng)
    t["T_CALENDAR"] = t_calendar(rng)
    fl = filing(rng)
    t["T_FILING"], t["T_FILING_LOW"] = fl.crop(0, 0, 32, 32), fl.crop(0, 32, 32, 32)
    t["T_SAFE"] = t_safe(rng)
    t["T_PHOTO_OUTLINE"] = t_photo_outline(rng)
    t["T_CCTV_RACK"] = t_cctv_rack(rng)
    t["T_OFFICE_B"] = t_office_b(rng)
    t["T_OFFICE_C"] = t_office_c(rng)
    st = stall(rng)
    t["T_STALL"], t["T_STALL_LOW"] = st.crop(0, 0, 32, 32), st.crop(0, 32, 32, 32)
    t["T_OUT_OF_ORDER"] = stall(rng, sign=True).crop(0, 0, 32, 32)
    t["T_RESTROOM_GRAFFITI"] = t_restroom_graffiti(rng)
    t["T_RESTROOM_STAIN"] = t_restroom_stain(rng)
    t["T_ALLEY_BRICK"] = t_alley_brick(rng)
    t["T_ALLEY_LOW"] = t_alley_low(rng)
    t["T_ALLEY_LIGHT"] = t_alley_light(rng)
    t["T_ALLEY_PIPES"] = t_alley_pipes(rng)
    t["T_AC_UNIT"] = t_ac_unit(rng)
    t["T_SHED_PLANK"] = t_shed_plank(rng)
    sd = shed_door(rng)
    t["T_SHED_DOOR"], t["T_SHED_DOOR_LOW"] = sd.crop(0, 0, 32, 32), sd.crop(0, 32, 32, 32)
    t["T_FENCE"] = t_fence(rng)
    t["T_WOODS_LOW"] = t_woods_low(rng)
    t["T_WOODS"] = t_woods(rng)
    t["T_WOODS_TOP"] = t_woods_top(rng)
    lg = logo_strip(rng)
    for i in range(5):
        t["T_LOGO_%d" % i] = lg.crop(i * 32, 0, 32, 32)
    t["T_CANOPY_FASCIA"] = t_canopy_fascia(rng)
    t["T_CURB_FACE"] = t_curb(rng)
    t["T_CURB_ISLAND"] = t_curb(rng, island=True)
    pr = propane(rng)
    t["T_PROPANE"], t["T_PROPANE_LOW"] = pr.crop(0, 0, 32, 32), pr.crop(0, 32, 32, 32)
    aw = air_water(rng)
    t["T_AIR_WATER"], t["T_AIR_WATER_LOW"] = aw.crop(0, 0, 32, 32), aw.crop(0, 32, 32, 32)
    ec = endcap(rng)
    t["T_ENDCAP"], t["T_ENDCAP_LOW"] = ec.crop(0, 0, 32, 32), ec.crop(0, 32, 32, 32)
    mg = magazines(rng)
    t["T_MAGAZINES"], t["T_MAGAZINES_LOW"] = mg.crop(0, 0, 32, 32), mg.crop(0, 32, 32, 32)
    am = atm(rng)
    t["T_ATM"], t["T_ATM_LOW"] = am.crop(0, 0, 32, 32), am.crop(0, 32, 32, 32)
    t["T_LOTTERY"] = t_lottery(rng)
    t["T_FOUNTAIN"] = t_fountain(rng)
    t["T_SLUSHIE"] = t_slushie(rng)
    t["T_HOTDOG"] = t_hotdog(rng)
    t["T_POSTER_ENERGY"] = t_poster_energy(rng)
    t["T_POSTER_HIRING"] = t_poster_hiring(rng)
    t["T_POSTER_JACKPOT"] = t_poster_jackpot(rng)
    t["T_GLASS"] = t_glass(rng)
    t["T_GLASS_DECAL"] = t_glass(rng, "decal")
    t["T_GLASS_HANDS"] = t_glass(rng, hands=True)
    gd = glass_door(random.Random(5)).crop(0, 32, 32, 32)
    handprints(gd, rng, 3, (8, 20))
    t["T_GLASS_DOOR_HANDS"] = gd
    sg = gondola(rng, [chip_bag, candy], [big_bag], fill=0.18)
    for x in range(4, 14):                                # price strip hanging loose
        sg.set(x, 21 + (x - 4) // 2, (236, 236, 228))
    t["T_SHELF_STRIPPED"], t["T_SHELF_STRIPPED_LOW"] = sg.crop(0, 0, 32, 32), sg.crop(0, 32, 32, 32)
    t["T_CLIPPINGS"] = t_clippings(rng)
    t["T_MIRROR_SMEAR"] = t_mirror_smear(rng)
    return t


# ----------------------------------------------------------------------------------
# floors + ceilings (floors.png) and decals (decals.png)
# Floor tiles are 1 m x 1 m seen from above; x = east, y = south.
# Each reads as base color + one line pattern (art.F_BASE_RGB / F_LINE_RGB / F_GRID_M)
# so a cheap renderer can draw just a flat color and grid lines.
# ----------------------------------------------------------------------------------

def floor_tile(name, rng):
    import art
    i = getattr(art, name)
    base, line, grid = art.F_BASE_RGB[i], art.F_LINE_RGB[i], art.F_GRID_M[i]
    cv = Canvas(32, 32)
    for y in range(32):
        for x in range(32):
            cv.set(x, y, jit(base, rng, 4))
    step = int(round(grid * 32)) if grid > 0 else 0

    def gridlines(c=line):
        if step:
            for k in range(0, 32, step):
                cv.hline(0, 32, k, c)
                cv.vline(k, 0, 32, c)

    if name in ("F_LINOLEUM", "F_LINOLEUM_B"):
        for ty in range(0, 32, step):
            for tx in range(0, 32, step):
                k = random.Random(tx * 3 + ty * 7 + (5 if name.endswith("B") else 0)).uniform(0.95, 1.04)
                cv.mul(tx, ty, tx + step, ty + step, k)
        speckle(cv, rng, 60, shade(base, 0.8), 0.5)
        if name == "F_LINOLEUM_B":
            cv.rect(step, 0, 2 * step, step, (150, 160, 170))   # accent tile
            for _ in range(5):
                x, y = rng.randrange(32), rng.randrange(32)
                cv.hline(x, x + rng.randint(2, 5), y, (60, 56, 52), 0.5)
        gridlines()
    elif name in ("F_CONCRETE", "F_CONCRETE_STAIN", "F_PAD", "F_CURB"):
        speckle(cv, rng, 120, shade(base, 0.8), 0.5)
        speckle(cv, rng, 60, shade(base, 1.15), 0.5)
        if name == "F_CONCRETE_STAIN":
            for y in range(32):
                for x in range(32):
                    d = math.hypot((x - 18) / 11, (y - 14) / 8)
                    if d < 1:
                        cv.set(x, y, (60, 56, 50), 0.45 * (1 - d * d))
        gridlines()
    elif name == "F_CARPET":
        for y in range(32):
            for x in range(32):
                if (x + y * 2) % 4 == 0:
                    cv.set(x, y, shade(base, 0.85))
                elif (x * 3 + y) % 7 == 0:
                    cv.set(x, y, shade(base, 1.12))
        for _ in range(3):
            cv.rect(rng.randrange(28), rng.randrange(28), 0, 0, base)
        cv.rect(20, 18, 27, 23, shade(base, 0.85), 0.5)          # worn chair spot
    elif name == "F_TILE":
        for y in range(32):
            for x in range(32):
                if x % 4 == 0 or y % 4 == 0:
                    cv.set(x, y, line)
                elif random.Random((x // 4) * 9 + (y // 4) * 31).random() < 0.12:
                    cv.set(x, y, (92, 110, 120))
    elif name in ("F_ASPHALT", "F_ASPHALT_OIL", "F_WET", "F_ROAD_LINE"):
        speckle(cv, rng, 160, shade(base, 1.35), 0.6)
        speckle(cv, rng, 80, shade(base, 0.7), 0.6)
        if name == "F_ASPHALT_OIL":
            for y in range(32):
                for x in range(32):
                    d = math.hypot((x - 14) / 10, (y - 17) / 7)
                    if d < 1:
                        cv.set(x, y, (16, 16, 18), 0.6 * (1 - d))
                    if 0.7 < d < 0.85:
                        cv.set(x, y, (80, 60, 100), 0.25)
        if name == "F_WET":
            for _ in range(10):
                x, y = rng.randrange(32), rng.randrange(32)
                cv.hline(x, x + rng.randint(3, 9), y, (90, 100, 120), 0.5)
        if name == "F_ROAD_LINE":
            cv.rect(0, 15, 16, 17, (200, 170, 60))               # dashed center line (runs east-west)
    elif name == "F_ISLAND":
        speckle(cv, rng, 80, shade(base, 0.8), 0.5)
        cv.rect(0, 0, 32, 3, (206, 170, 40))
        cv.rect(0, 29, 32, 32, (206, 170, 40))
    elif name == "F_GRAVEL":
        for _ in range(260):
            x, y = rng.randrange(32), rng.randrange(32)
            cv.set(x, y, jit(rng.choice([(70, 66, 58), (40, 38, 34), (96, 90, 80)]), rng, 6))
        for _ in range(6):
            cv.set(rng.randrange(32), rng.randrange(32), (40, 60, 30))
    elif name == "F_PLANK":
        for y in range(32):
            for x in range(32):
                if y % 8 == 7:
                    cv.set(x, y, line)
                elif (x + (y // 8) * 11) % 32 == 0:
                    cv.set(x, y, line)
    elif name in ("F_ROAD", "F_ROAD_CENTER", "F_ROAD_EDGE_N", "F_ROAD_EDGE_S"):
        speckle(cv, rng, 150, shade(base, 1.3), 0.5)
        speckle(cv, rng, 90, shade(base, 0.72), 0.6)
        for _ in range(2):                                   # tar-sealed cracks (glossy black)
            x, y = rng.randrange(32), rng.randrange(32)
            for k in range(rng.randint(6, 14)):
                cv.set(x, y, (22, 22, 24), 0.8)
                x += rng.choice((1, 1, 0)); y += rng.choice((-1, 0, 1))
        if name == "F_ROAD_CENTER":
            for y0 in (13, 17):
                cv.rect(0, y0, 32, y0 + 2, (196, 166, 56), 0.9)
                speckle(cv, rng, 10, base, 0.5, y0, y0 + 2)       # worn paint
        if name == "F_ROAD_EDGE_N":
            cv.rect(0, 2, 32, 5, (200, 200, 190), 0.85)
        if name == "F_ROAD_EDGE_S":
            cv.rect(0, 27, 32, 30, (200, 200, 190), 0.85)
    elif name == "F_VERGE":
        for _ in range(300):
            x, y = rng.randrange(32), rng.randrange(32)
            cv.set(x, y, jit(rng.choice([(96, 90, 78), (58, 54, 46), (120, 112, 96)]), rng, 6))
        for _ in range(26):                                  # weed tufts
            x, y = rng.randrange(32), rng.randrange(32)
            cv.rect(x, y, x + 2, y + 1, jit((52, 72, 38), rng, 8))
    elif name == "F_DITCH":
        for y in range(32):
            for x in range(32):
                if (x * 7 + y * 3) % 5 == 0:
                    cv.set(x, y, jit((50, 70, 40), rng, 8))
        for y in range(32):
            for x in range(32):
                d = math.hypot((x - 16) / 14, (y - 17) / 6)
                if d < 1:
                    cv.set(x, y, (34, 42, 50), 0.85)
                    if rng.random() < 0.04:
                        cv.set(x, y, (90, 100, 120), 0.5)       # glints
    elif name.startswith("C_"):
        # drop ceiling: 2x2 ft panels (16 px) with T-bar grid
        for y in range(32):
            for x in range(32):
                if (x * 5 + y * 3) % 7 == 0 or (x * 3 + y * 11) % 13 == 0:
                    cv.set(x, y, shade(base, 0.9))               # fissures
        if name == "C_DECK":
            for y in range(32):
                cv.hline(0, 32, y, shade(base, 0.85 if y % 8 < 4 else 1.0))
            cv.rect(0, 20, 32, 23, (140, 144, 148))             # pipe
            cv.hline(0, 32, 20, (190, 194, 198))
        elif name == "C_CANOPY":
            for x in range(0, 32, 4):
                cv.vline(x, 0, 32, line)
            cv.rect(10, 10, 22, 22, (180, 182, 186))
            cv.rect(12, 12, 20, 20, (250, 252, 255))
        else:
            gridlines()
        if name == "C_VENT":
            cv.rect(1, 1, 16, 16, (196, 198, 196))
            for k in range(2, 8, 2):
                cv.frame(1 + k, 1 + k, 16 - k, 16 - k, (150, 152, 150), (150, 152, 150))
            cv.rect(7, 7, 10, 10, (60, 62, 64))
        if name == "C_TROFFER":
            cv.rect(1, 1, 16, 32, (226, 228, 230))
            cv.rect(2, 2, 15, 31, (250, 252, 255))
            for y in range(2, 31, 3):
                cv.hline(2, 15, y, (220, 228, 236))
            cv.vline(16, 0, 32, line)
        if name == "C_TROFFER_OFF":
            cv.rect(1, 1, 16, 32, (150, 152, 154))
            cv.rect(2, 2, 15, 31, (100, 104, 110))
            for y in range(2, 31, 3):
                cv.hline(2, 15, y, (120, 124, 130))
        if name == "C_WATER_STAIN":
            for y in range(32):
                for x in range(32):
                    d = math.hypot(x - 21, y - 11) / 9
                    if d < 1:
                        cv.set(x, y, (150, 120, 70), 0.3 * (1 - d) + (0.3 if 0.85 < d else 0))
            cv.rect(2, 18, 15, 30, shade(base, 0.85))            # sagging panel
    return cv


DECAL_NAMES = ["D_SODA", "D_WATER", "D_MOP", "D_FOOTPRINTS", "D_BLOOD", "D_GLASS", "D_MUD", "D_OIL"]


def blob(cv, cx, cy, r, c, a, rng, lobes=3, wobble=0.12):
    ph = [rng.uniform(0, 6) for _ in range(3)]
    for y in range(32):
        for x in range(32):
            ang = math.atan2(y - cy, x - cx)
            rr = r * (1 + wobble * math.sin(ang * lobes + ph[0]) + wobble * 0.6 * math.sin(ang * (lobes + 2) + ph[1])
                      + wobble * 0.4 * math.sin(ang * 7 + ph[2]))
            d = math.hypot(x - cx, y - cy)
            if d < rr:
                cv.set(x, y, c, a * min(1.0, (rr - d) / 1.5 + 0.5))


def decal(name, rng):
    cv = Canvas(32, 32)
    if name == "D_SODA":
        blob(cv, 15, 16, 10, (70, 34, 20), 0.75, rng)
        blob(cv, 22, 20, 5, (70, 34, 20), 0.75, rng)
        blob(cv, 14, 15, 6, (110, 52, 28), 0.5, rng)
        for _ in range(7):
            blob(cv, rng.randrange(3, 29), rng.randrange(3, 29), 1.2, (80, 40, 22), 0.75, rng)
        for x, y in ((11, 11), (12, 11), (20, 18)):
            cv.set(x, y, (230, 200, 180), 0.8)
    elif name == "D_WATER":
        blob(cv, 15, 16, 12, (120, 140, 166), 0.45, rng)
        blob(cv, 23, 22, 5, (120, 140, 166), 0.45, rng)
        blob(cv, 13, 14, 6, (170, 190, 210), 0.3, rng)
        for x in range(9, 16):
            cv.set(x, 10, (240, 246, 255), 0.75)
        for x in range(18, 21):
            cv.set(x, 21, (240, 246, 255), 0.6)
    elif name == "D_MOP":
        for k in range(6):
            for t in range(90):
                a = t / 90 * math.pi
                x = 16 + math.cos(a) * (13 - k * 1.4)
                y = 24 - math.sin(a) * (11 - k)
                cv.set(x, y, (130, 150, 175), 0.4)
                cv.set(x, y + 1, (130, 150, 175), 0.2)
    elif name == "D_FOOTPRINTS":
        for x, y in ((10, 28), (20, 20), (10, 12), (20, 4)):
            for yy in range(-6, 1):                              # sole
                for xx in range(-2, 3):
                    if (xx * xx) / 6.5 + ((yy + 3) ** 2) / 12 < 1:
                        cv.set(x + xx, y + yy, (66, 50, 36), 0.65)
            for yy in range(2, 5):                               # heel
                for xx in range(-2, 2):
                    cv.set(x + xx, y + yy, (66, 50, 36), 0.6)
            for yy in (-5, -3, -1, 3):                           # tread lines
                cv.hline(x - 1, x + 2, y + yy, (40, 30, 22), 0.4)
    elif name == "D_BLOOD":
        blob(cv, 15, 17, 4, (96, 12, 14), 0.8, rng)
        for _ in range(9):
            x, y = 15 + rng.uniform(-10, 10), 17 + rng.uniform(-10, 10)
            blob(cv, x, y, rng.uniform(0.7, 1.6), (110, 14, 16), 0.85, rng)
        for t in range(10):                                     # short smear
            cv.set(18 + t, 18 + t // 3, (90, 12, 14), 0.5 - t * 0.04)
    elif name == "D_GLASS":
        for _ in range(18):
            x, y = rng.randrange(3, 29), rng.randrange(3, 29)
            pts = [(x + rng.randint(-3, 3), y + rng.randint(-3, 3)) for _ in range(3)]
            for k in range(3):
                (x0, y0), (x1, y1) = pts[k], pts[(k + 1) % 3]
                for s in range(8):
                    cv.set(x0 + (x1 - x0) * s / 8, y0 + (y1 - y0) * s / 8, (200, 220, 230), 0.5)
            cv.set(x, y, (255, 255, 255), 0.9)
    elif name == "D_MUD":
        blob(cv, 16, 18, 10, (70, 56, 40), 0.6, rng, 4, 0.2)
        speckle(cv, rng, 30, (50, 40, 30), 0.6, 6, 28)
    elif name == "D_OIL":
        blob(cv, 16, 16, 10, (14, 14, 16), 0.7, rng, 3, 0.2)
        for y in range(32):
            for x in range(32):
                d = math.hypot(x - 16, y - 16)
                if 6 < d < 7.5 and cv.get(x, y)[3]:
                    cv.set(x, y, (90, 70, 120), 0.3)
    return cv


def floors_sheet():
    import art
    rng = random.Random(31)
    names = sorted((getattr(art, n), n) for n in dir(art) if n.startswith(("F_", "C_")) and isinstance(getattr(art, n), int))
    assert [i for i, _ in names] == list(range(art.N_FLOOR_TILES)), names
    sheet = Canvas(32 * art.N_FLOOR_TILES, 32)
    for i, n in names:
        sheet.blit(floor_tile(n, rng), i * 32, 0)
    for p in sheet.px:
        p[3] = 255
    return sheet


def decals_sheet():
    import art
    rng = random.Random(41)
    sheet = Canvas(32 * len(DECAL_NAMES), 32)
    for n in DECAL_NAMES:
        sheet.blit(decal(n, rng), getattr(art, n) * 32, 0)
    return sheet


def wall_sheet():
    import art
    tiles = build_tiles()
    tiles.update(build_tiles2())
    ids = {name: getattr(art, name) for name in dir(art) if name.startswith("T_")}
    assert sorted(ids.values()) == list(range(art.N_WALL_TILES)), "art.py tile ids must be 0..N-1"
    missing = set(ids) - set(tiles)
    assert not missing, f"no painter for {sorted(missing)}"
    sheet = Canvas(T * art.N_WALL_TILES, T)
    for name, cv in tiles.items():
        sheet.blit(cv, ids[name] * T, 0)
    for p in sheet.px:      # fully opaque
        p[3] = 255
    return sheet


# ----------------------------------------------------------------------------------
# shared palettes (documented in ART.md; the 3D models agent matches these).
# Ramps are [outline, shadow, mid, light, highlight].
# ----------------------------------------------------------------------------------

W2, H2 = 240, 180

SKIN = [(70, 40, 30), (138, 86, 62), (182, 122, 90), (212, 156, 120), (232, 186, 150)]
NAVY = [(10, 12, 20), (24, 30, 50), (36, 46, 74), (52, 64, 98), (70, 84, 122)]
STEEL = [(20, 22, 26), (70, 74, 80), (120, 126, 132), (170, 176, 182), (220, 224, 228)]
BLACKM = [(6, 6, 8), (24, 24, 28), (40, 40, 46), (62, 62, 70), (96, 96, 106)]
WHITEP = [(80, 76, 70), (170, 166, 156), (210, 206, 196), (232, 230, 222), (248, 248, 244)]
YELLOW = [(70, 50, 10), (170, 120, 20), (214, 162, 30), (240, 196, 50), (252, 228, 110)]
BAGK = [(4, 4, 6), (16, 16, 20), (28, 28, 34), (44, 46, 54), (80, 84, 96)]
CARD = [(60, 40, 20), (130, 94, 56), (170, 128, 80), (196, 154, 102), (220, 184, 130)]
WOODH = [(40, 26, 14), (100, 70, 40), (140, 100, 62), (170, 130, 86), (200, 164, 116)]
GREYM = [(40, 42, 44), (110, 112, 112), (160, 160, 156), (196, 196, 190), (228, 228, 222)]


# ----------------------------------------------------------------------------------
# title / ending backgrounds (painted at 240x180, upscaled 2x)
# ----------------------------------------------------------------------------------

def pines(cv, rng, base_y, color, height, density=6):
    x = -5
    while x < cv.w + 5:
        h = rng.randint(int(height * 0.6), height)
        w = h * 0.38
        for y in range(base_y - h, base_y + 1):
            t = (y - (base_y - h)) / h
            half = w * t * (0.75 + 0.25 * math.sin(y * 1.7 + x))
            cv.rect(int(x - half), y, int(x + half) + 1, y + 1, color)
        x += rng.randint(density, density * 2)


def sky(cv, top, bot, y0, y1):
    for y in range(y0, y1):
        c = mix(top, bot, (y - y0) / max(1, y1 - y0))
        cv.hline(0, cv.w, y, c)


def glow(cv, cx, cy, r, c, a):
    for y in range(int(cy - r), int(cy + r) + 1):
        for x in range(int(cx - r), int(cx + r) + 1):
            d = math.hypot(x - cx, y - cy) / r
            if d < 1:
                cv.set(x, y, c, a * (1 - d) ** 2)


def title_image():
    rng = random.Random(24)
    cv = Canvas(W2, H2, (0, 0, 0))
    sky(cv, (6, 8, 14), (24, 28, 40), 0, 110)
    for _ in range(18):  # low clouds lit from below
        glow(cv, rng.randrange(240), rng.randrange(10, 70), rng.randint(18, 40), (40, 44, 58), 0.35)
    pines(cv, rng, 108, (12, 16, 18), 46, 5)
    pines(cv, random.Random(3), 112, (8, 10, 12), 30, 7)
    # ground
    sky(cv, (20, 22, 26), (10, 10, 12), 110, 180)
    # store building (right side)
    bx0, bx1, by0, by1 = 150, 252, 80, 116
    cv.rect(bx0, by0, bx1, by1, (60, 58, 54))
    cv.rect(bx0, by0, bx1, by0 + 4, (110, 26, 24))       # fascia stripe
    cv.hline(bx0, bx1, by0, (150, 40, 34))
    for wx in range(bx0 + 6, bx1 - 6, 14):
        cv.rect(wx, by0 + 9, wx + 11, by1 - 7, (230, 226, 190))
        cv.rect(wx, by0 + 9, wx + 11, by0 + 11, (250, 248, 220))
        for k in range(3):   # shelves inside
            cv.hline(wx + 1, wx + 10, by0 + 15 + k * 5, (150, 120, 90))
        glow(cv, wx + 5, by1 + 4, 12, (240, 230, 180), 0.25)
    cv.rect(bx0 + 34, by0 + 9, bx0 + 44, by1, (200, 210, 190))  # door
    cv.rect(bx0, by1 - 7, bx1, by1, (80, 50, 44))                # brick wainscot
    # canopy (closer, left-center over the pumps)
    cx0, cx1, cy0 = 140, 262, 62
    for x in range(cx0 + 6, cx1 - 6, 50):
        cv.rect(x, cy0 + 7, x + 3, 132, (150, 150, 150))
        cv.vline(x, cy0 + 7, 132, (190, 190, 190))
    cv.rect(cx0, cy0, cx1, cy0 + 7, (196, 196, 190))
    cv.rect(cx0, cy0 + 2, cx1, cy0 + 5, (160, 30, 28))
    cv.hline(cx0, cx1, cy0 + 7, (250, 250, 236))
    for x in range(cx0 + 12, cx1 - 8, 22):    # canopy lights
        glow(cv, x, cy0 + 9, 26, (230, 236, 255), 0.35)
        cv.rect(x - 3, cy0 + 7, x + 3, cy0 + 8, (255, 255, 250))
    # light pool on the wet pavement under the canopy
    for y in range(cy0 + 8, 150):
        for x in range(cx0, cx1):
            t = (y - cy0 - 8) / (150 - cy0 - 8)
            cv.set(x, y, (180, 190, 210), 0.22 * (1 - t) * (1 - abs((x - (cx0 + cx1) / 2) / ((cx1 - cx0) / 2 + 30 * t))))
    # pumps
    for x in (164, 214):
        cv.rect(x - 2, 126, x + 10, 134, (100, 100, 96))
        cv.rect(x, 104, x + 8, 128, (200, 196, 186))
        cv.rect(x, 104, x + 8, 108, (160, 30, 28))
        cv.rect(x + 2, 110, x + 6, 114, (40, 60, 50))
        cv.set(x + 3, 112, (120, 240, 160))
    # a lone figure at the last pump, barely visible
    cv.rect(229, 112, 233, 131, (14, 14, 16))
    cv.rect(229, 107, 233, 112, (20, 20, 22))
    # pole sign
    sx = 112
    cv.rect(sx - 2, 40, sx + 2, 150, (50, 50, 54))
    cv.rect(sx - 26, 20, sx + 26, 52, (20, 18, 20))
    glow(cv, sx, 36, 60, (255, 60, 50), 0.35)
    cv.rect(sx - 24, 22, sx + 24, 50, (200, 30, 28))
    cv.rect(sx - 22, 24, sx + 22, 48, (240, 60, 48))
    text_c(cv, "LAST", sx, 26, (255, 246, 230), 2)
    text_c(cv, "STOP", sx, 38, (255, 246, 230), 2)
    cv.rect(sx - 16, 54, sx + 16, 66, (20, 20, 24))
    cv.rect(sx - 15, 55, sx + 15, 65, (236, 220, 120))
    text_c(cv, "24/7", sx, 57, (40, 30, 20))
    glow(cv, sx, 60, 24, (255, 230, 120), 0.2)
    # one letter flickering dim: the "S" in STOP is weaker
    # road in front with wet reflections
    cv.rect(0, 150, W2, 180, (14, 15, 18))
    for x in range(0, W2, 26):
        cv.rect(x, 164, x + 13, 165, (120, 110, 70))
    for x in range(sx - 22, sx + 22):            # sign reflection
        for y in range(152, 180):
            if (y + x // 3) % 3:
                cv.set(x + int(math.sin(y * 0.8) * 2), y, (220, 50, 40), 0.25 * (1 - (y - 152) / 28))
    for x in range(cx0, cx1):
        for y in range(150, 172):
            if (y * 7 + x) % 5 == 0:
                cv.set(x, y, (200, 210, 230), 0.12)
    # rain streaks
    for _ in range(420):
        x, y = rng.randrange(W2 + 30), rng.randrange(-10, H2)
        ln = rng.randint(4, 8)
        for i in range(ln):
            cv.set(x - i * 0.35, y + i, (150, 160, 180), 0.25)
    # darken the left side for the menu
    for x in range(0, 96):
        k = 0.3 + 0.7 * (x / 96) ** 1.3
        cv.mul(x, 0, x + 1, H2, k)
    # vignette
    for y in range(H2):
        for x in range(W2):
            d = math.hypot((x - 140) / 170, (y - 90) / 120)
            if d > 0.75:
                cv.mul(x, y, x + 1, y + 1, max(0.4, 1 - (d - 0.75) * 1.4))
    return cv


def ending_image():
    rng = random.Random(77)
    cv = Canvas(W2, H2, (0, 0, 0))
    sky(cv, (8, 10, 22), (46, 36, 62), 0, 60)
    sky(cv, (46, 36, 62), (196, 112, 78), 60, 112)
    glow(cv, 170, 112, 80, (255, 170, 100), 0.55)
    for _ in range(10):
        x, y = rng.randrange(240), rng.randrange(20, 80)
        glow(cv, x, y, rng.randint(20, 40), (70, 56, 76), 0.3)
    pines(cv, rng, 112, (16, 12, 18), 30, 5)
    sky(cv, (14, 12, 16), (4, 4, 6), 112, 180)
    # station silhouette with dead windows
    cv.rect(30, 86, 120, 114, (10, 10, 12))
    cv.rect(20, 76, 140, 80, (16, 14, 16))
    for x in (40, 70, 100):
        cv.rect(x, 80, x + 2, 114, (14, 12, 14))
    cv.rect(52, 96, 58, 114, (60, 50, 40))   # one light left on
    # drizzle
    for _ in range(140):
        x, y = rng.randrange(W2 + 20), rng.randrange(H2)
        for i in range(4):
            cv.set(x - i * 0.3, y + i, (170, 150, 150), 0.15)
    for y in range(H2):
        for x in range(W2):
            d = math.hypot((x - 120) / 160, (y - 100) / 110)
            if d > 0.6:
                cv.mul(x, y, x + 1, y + 1, max(0.3, 1 - (d - 0.6) * 1.2))
    return cv


# ----------------------------------------------------------------------------------

def write(name, cv):
    (OUT / name).write_bytes(encode_png(cv.image()))


def main(only=None):
    OUT.mkdir(exist_ok=True)
    if only in (None, "walls"):
        write("walls.png", wall_sheet())
    if only in (None, "floors"):
        write("floors.png", floors_sheet())
        write("decals.png", decals_sheet())
    if only in (None, "screens"):
        write("title.png", title_image().scaled(2))
        write("ending_bg.png", ending_image().scaled(2))
    print("wrote art to", OUT)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
