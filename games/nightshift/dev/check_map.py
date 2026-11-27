"""Map sanity check (renderer/level agent): evaluates world.py in CPython and reports every
SPOT_* / PUMP / RAY_GLIMPSE / CCTV position (walkable or on furniture), and walkable cells not
reachable from SPOT_START.   python3 games/nightshift/dev/check_map.py
"""
import os, sys, time, math
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, ROOT)
from compiler.assets import decode_png, image_to_colors
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..") + "/"
def sprite_sheet(path, w, h):
    im = decode_png(open(G + path, "rb").read())
    out = []
    for ty in range(im.height // h):
        for tx in range(im.width // w):
            out += image_to_colors(im.crop(tx * w, ty * h, w, h))
    return out
def rgb(r, g, b): return (int(r) << 16) | (int(g) << 8) | int(b)
def texture(path, size=None): 
    im = decode_png(open(G + path, "rb").read()); return image_to_colors(im)
def load():
    ns = {"sprite_sheet": sprite_sheet, "rgb": rgb, "texture": texture, "math": math}
    exec(open(G + "art.py").read(), ns)
    t = time.time()
    exec(compile(open(G + "world.py").read().replace("from art import *", ""), "world.py", "exec"), ns)
    print("world eval %.2fs" % (time.time() - t), file=sys.stderr)
    return ns

import sys
w = load()
MAP, MW, MH, CELL = w["MAP"], w["MAP_W"], w["MAP_H"], w["CELL"]
SOLID = w["SOLID"]
def cell(x, y): return int(y // CELL) * MW + int(x // CELL)
names = sorted(k[:-2] for k in w if k.startswith("SPOT_") and k.endswith("_X"))
bad = 0
def free(x, y, r=0.25):
    for dx in (-r, r):
        for dy in (-r, r):
            c = cell(x + dx, y + dy)
            if SOLID[c]: return False
    return True
for n in names:
    x, y = w[n + "_X"], w[n + "_Y"]
    c = cell(x, y)
    ch = MAP[c // MW][c % MW]
    ok = not SOLID[c]
    adj = any(not SOLID[c + d] for d in (1, -1, MW, -MW))
    print(f"{n:22s} cell ({c % MW:2d},{c // MW:2d}) '{ch}' {'walk' if ok else 'SOLID'}{'' if ok or adj else ' NO-ADJ'} {'fits' if free(x, y) else ''}")
for arr in ("PUMP", "RAY_GLIMPSE", "CCTV"):
    for i in range(len(w[arr + "_X"])):
        c = cell(w[arr + "_X"][i], w[arr + "_Y"][i])
        print(f"{arr}[{i}] ({c % MW},{c // MW}) '{MAP[c // MW][c % MW]}' solid={SOLID[c]}")
# reachability from start over walkable cells (doors open)
start = cell(w["SPOT_START_X"], w["SPOT_START_Y"])
seen = {start}; st = [start]
while st:
    c = st.pop()
    for d in (1, -1, MW, -MW):
        n = c + d
        if 0 <= n < MW * MH and not SOLID[n] and n not in seen:
            seen.add(n); st.append(n)
unreach = [(c % MW, c // MW) for c in range(MW * MH) if not SOLID[c] and c not in seen]
print("walkable", sum(1 for c in range(MW * MH) if not SOLID[c]), "unreachable:", unreach[:40], len(unreach))
for n in names:
    c = cell(w[n + "_X"], w[n + "_Y"])
    if not SOLID[c] and c not in seen: print("SPOT UNREACHABLE", n)
