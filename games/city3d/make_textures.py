#!/usr/bin/env python3
"""Generate the pixel-art sprite sheets used by the 3D city.

Run once (outputs are committed):  python3 games/city3d/make_textures.py

walls.png   : 32x32 facade tiles side by side; one tile = one story of one style
sprites.png : 32x32 billboard tiles (transparent background)
"""

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from compiler.assets import Image, encode_png  # noqa: E402

T = 32
OUT = Path(__file__).resolve().parent / "assets"
CLEAR = (0, 0, 0, 0)


class Tile:
    def __init__(self, color=None):
        self.px = [[CLEAR if color is None else color + (255,) for _ in range(T)] for _ in range(T)]

    def set(self, x, y, color):
        if 0 <= x < T and 0 <= y < T:
            self.px[y][x] = color + (255,) if len(color) == 3 else color

    def rect(self, x0, y0, x1, y1, color):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.set(x, y, color)


def jit(c, rng, a=8):
    return tuple(max(0, min(255, v + rng.randint(-a, a))) for v in c)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def window(t, x0, y0, w, h, rng, lit_chance=0.35, frame=(210, 205, 195), glass=(38, 48, 66)):
    t.rect(x0 - 1, y0 - 1, x0 + w + 1, y0 + h + 1, frame)
    lit = rng.random() < lit_chance
    for y in range(h):
        for x in range(w):
            base = (250, 214, 130) if lit else glass
            # sky reflection gradient on unlit glass
            c = base if lit else mix(glass, (92, 120, 160), (h - y) / h * 0.6 + (0.15 if x < w // 3 else 0))
            t.set(x0 + x, y0 + y, c)
    t.rect(x0 + w // 2, y0, x0 + w // 2 + 1, y0 + h, frame)      # mullion
    t.rect(x0 - 2, y0 + h + 1, x0 + w + 2, y0 + h + 2, (150, 145, 138))  # sill


def brick(rng):
    t = Tile()
    for y in range(T):
        for x in range(T):
            row = y // 4
            mortar = y % 4 == 3 or (x + (4 if row % 2 else 0)) % 8 == 7
            t.set(x, y, (156, 146, 134) if mortar else jit((146, 62, 46), rng, 16))
    for wx in (4, 20):
        window(t, wx, 8, 8, 13, rng)
    t.rect(0, 0, T, 2, (110, 50, 40))
    return t


def glass(rng):
    t = Tile()
    for y in range(T):
        for x in range(T):
            if x % 8 == 0 or y % 16 == 0:
                t.set(x, y, (64, 74, 90) if y % 16 else (88, 96, 110))
            else:
                k = ((x % 8) * 4 + (31 - y) * 2 + (x // 8) * 9) % 60
                t.set(x, y, (36 + k // 3, 88 + k, 150 + k))
    for x in range(0, T, 8):
        if rng.random() < 0.3:
            t.rect(x + 1, 2, x + 8, 15, (240, 220, 150))
    return t


def concrete(rng):
    t = Tile()
    for y in range(T):
        for x in range(T):
            t.set(x, y, jit((172, 166, 156), rng, 7))
    t.rect(0, 0, T, 2, (128, 124, 118))
    t.rect(0, 30, T, 32, (150, 146, 138))
    for wx in (2, 12, 22):
        window(t, wx, 7, 7, 15, rng, 0.3)
    return t


def tower(rng):
    t = Tile((16, 18, 26))
    for y in range(2, T, 6):
        for x in range(2, T, 6):
            lit = rng.random() < 0.35
            c = rng.choice([(250, 226, 150), (255, 240, 200), (200, 220, 255)]) if lit else (30, 40, 62)
            t.rect(x, y, x + 4, y + 4, c)
    t.rect(0, 0, T, 1, (60, 66, 80))
    return t


def apartment(rng):
    t = Tile()
    for y in range(T):
        for x in range(T):
            t.set(x, y, jit((222, 192, 120), rng, 6))
    for wx in (4, 19):
        window(t, wx, 6, 9, 14, rng, 0.4, frame=(236, 230, 214))
        # balcony with railing
        t.rect(wx - 2, 21, wx + 11, 23, (120, 92, 64))
        for rx in range(wx - 2, wx + 11, 2):
            t.rect(rx, 17, rx + 1, 21, (90, 70, 52))
        t.rect(wx - 2, 17, wx + 11, 18, (90, 70, 52))
    t.rect(0, 28, T, 32, (190, 160, 100))
    return t


def shop(rng):
    t = Tile((64, 66, 74))
    for x in range(T):
        t.rect(x, 2, x + 1, 9, (210, 46, 56) if (x // 4) % 2 else (244, 244, 240))
    t.rect(0, 9, T, 10, (150, 40, 48))
    t.rect(2, 11, 30, 30, (120, 170, 196))
    for y in range(11, 30):
        for x in range(2, 30):
            if (x + y) % 9 < 2:
                t.set(x, y, (170, 210, 228))
    t.rect(13, 13, 19, 30, (60, 60, 70))
    t.rect(2, 11, 30, 12, (230, 230, 230))
    t.rect(4, 22, 11, 29, (240, 200, 90))   # goods in the window
    t.rect(22, 20, 28, 29, (90, 180, 120))
    return t


def tree():
    t = Tile()
    t.rect(14, 18, 18, 32, (92, 62, 36))
    t.rect(15, 18, 16, 32, (120, 84, 50))
    rng = random.Random(3)
    for y in range(0, 22):
        half = 11 - abs(y - 10)
        for x in range(16 - half - 1, 16 + half + 1):
            if rng.random() < 0.93:
                light = 1 - (x - 4) / 28 * 0.5 - y / 40
                t.set(x, y, (int(30 * light), int((80 + rng.randint(0, 70)) * light), int(42 * light)))
    return t


def lamp():
    t = Tile()
    t.rect(15, 5, 17, 32, (64, 70, 76))
    t.rect(16, 5, 17, 32, (96, 102, 110))
    t.rect(9, 2, 23, 5, (84, 90, 98))
    t.rect(11, 5, 21, 7, (255, 244, 180))
    t.rect(13, 29, 19, 32, (50, 54, 60))
    return t


def _wheels(t, xs, y0=26):
    for wx in xs:
        t.rect(wx, y0, wx + 6, 32, (22, 22, 24))
        t.rect(wx + 2, y0 + 2, wx + 4, y0 + 4, (150, 150, 156))


def car_side(color, facing_right=True):
    t = Tile()
    dark = tuple(v * 2 // 3 for v in color)
    light = tuple(min(255, v + 50) for v in color)
    t.rect(1, 16, 31, 27, color)
    t.rect(1, 16, 31, 17, light)
    t.rect(7, 8, 24, 16, dark)
    t.rect(9, 9, 15, 15, (160, 206, 236))
    t.rect(17, 9, 22, 15, (140, 190, 226))
    t.rect(1, 25, 31, 27, (40, 40, 44))
    front, back = (29, 1) if facing_right else (1, 29)
    t.rect(front, 18, front + 2, 21, (255, 236, 160))
    t.rect(back, 18, back + 2, 21, (230, 40, 40))
    _wheels(t, (4, 22))
    return t


def car_back(color):
    t = Tile()
    dark = tuple(v * 2 // 3 for v in color)
    t.rect(3, 14, 29, 28, color)
    t.rect(6, 6, 26, 14, dark)
    t.rect(8, 7, 24, 13, (120, 160, 190))     # rear window
    t.rect(4, 17, 9, 21, (235, 40, 40))       # tail lights
    t.rect(23, 17, 28, 21, (235, 40, 40))
    t.rect(12, 22, 20, 25, (230, 230, 220))   # plate
    t.rect(3, 26, 29, 28, (40, 40, 44))
    _wheels(t, (3, 23), 27)
    return t


def car_front(color):
    t = Tile()
    dark = tuple(v * 2 // 3 for v in color)
    t.rect(3, 14, 29, 28, color)
    t.rect(6, 6, 26, 14, dark)
    t.rect(8, 7, 24, 13, (170, 214, 240))     # windshield
    t.rect(4, 17, 9, 21, (255, 244, 190))     # headlights
    t.rect(23, 17, 28, 21, (255, 244, 190))
    t.rect(11, 18, 21, 23, (60, 60, 66))      # grille
    t.rect(3, 26, 29, 28, (40, 40, 44))
    _wheels(t, (3, 23), 27)
    return t


def person(shirt, view, frame, hair=(60, 40, 30), pants=(42, 48, 86), skin=(226, 182, 142)):
    """view: 0 back, 1 front, 2 right, 3 left; frame 0/1 = walk cycle"""
    t = Tile()
    t.rect(13, 2, 19, 9, hair if view == 0 else skin)
    t.rect(13, 2, 19, 4, hair)
    if view == 1:
        t.rect(14, 5, 15, 6, (40, 30, 30))
        t.rect(17, 5, 18, 6, (40, 30, 30))
    if view == 2:
        t.rect(13, 2, 15, 9, hair)
    if view == 3:
        t.rect(17, 2, 19, 9, hair)
    t.rect(11, 9, 21, 20, shirt)
    swing = 2 if frame else -2
    if view in (0, 1):
        t.rect(9, 10 + (1 if frame else 0), 11, 19, shirt)
        t.rect(21, 10 + (0 if frame else 1), 23, 19, shirt)
        t.rect(12, 20, 16, 32 - (1 if frame else 0), pants)
        t.rect(16, 20, 20, 32 - (0 if frame else 1), pants)
    else:
        t.rect(15 + swing, 10, 17 + swing, 19, shirt)
        t.rect(13 + swing, 20, 17 + swing, 32, pants)
        t.rect(15 - swing, 20, 19 - swing, 32, tuple(v * 4 // 5 for v in pants))
    return t


def cash():
    t = Tile()
    t.rect(8, 18, 24, 30, (46, 160, 70))
    t.rect(9, 19, 23, 29, (90, 200, 110))
    t.rect(14, 21, 18, 27, (30, 110, 50))
    return t


def sheet(tiles):
    w = T * len(tiles)
    data = bytearray(w * T * 4)
    for i, t in enumerate(tiles):
        for y in range(T):
            for x in range(T):
                o = (y * w + i * T + x) * 4
                data[o:o + 4] = bytes(t.px[y][x])
    return Image(w, T, data)


def canvas_svg(path):
    """A large transparent costume: Scratch fences sprites by costume size, so a
    big empty costume lets the pen sprite move anywhere without being clamped."""
    path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1200" viewBox="0 0 1600 1200">'
                    '<rect width="1600" height="1200" fill="none"/></svg>')


def main():
    rng = random.Random(7)
    OUT.mkdir(exist_ok=True)
    walls = [brick(rng), glass(rng), concrete(rng), tower(rng), apartment(rng), shop(rng)]
    hero = (44, 120, 196)
    sprites = [tree(), lamp(), cash()]
    for shirt, hair, pants in ((hero, (40, 26, 20), (60, 64, 72)),
                               ((40, 160, 90), (60, 40, 30), (42, 48, 86)),
                               ((200, 60, 60), (200, 170, 90), (40, 40, 44))):
        for view in range(4):
            for frame in range(2):
                sprites.append(person(shirt, view, frame, hair, pants))
    for color in ((200, 40, 40), (40, 90, 200), (230, 200, 40)):
        sprites += [car_back(color), car_front(color), car_side(color, True), car_side(color, False)]
    (OUT / "walls.png").write_bytes(encode_png(sheet(walls)))
    (OUT / "sprites.png").write_bytes(encode_png(sheet(sprites)))
    canvas_svg(OUT / "canvas.svg")
    print(f"wrote {len(walls)} wall tiles and {len(sprites)} sprite tiles to {OUT}")


if __name__ == "__main__":
    main()
