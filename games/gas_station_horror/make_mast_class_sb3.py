#!/usr/bin/env python3
"""Build a Mast-class Scratch 3D renderer project for the gas station game.

This script uses the local Mast SB3 as the renderer/VM architecture base and
replaces its active region data with a generated gas-station world. The output
stays a normal Scratch project: lists, blocks, costumes, pen renderer, texture
data, tags, floor/collision data, and all engine targets live inside the SB3.
"""

from __future__ import annotations

import json
import math
import hashlib
import io
import shutil
import tempfile
import zipfile
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFilter


ROOT = Path(__file__).resolve().parents[2]
BASE_SB3 = Path("/Users/derek/Downloads/The Mast [3D].sb3")
PROJECT_NAME = "Midnight Gas Mast Ultra"
OUT_SB3 = ROOT / "dist" / "midnight_gas_mast_ultra.sb3"
VIEW_LANES = 5
VIEW_DEPTHS = 6
VIEW_YAWS = 16
VIEW_FIRST_COSTUME = 3


def normal(a, b, c):
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    mag = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
    return [round(nx / mag, 4), round(ny / mag, 4), round(nz / mag, 4)]


class Mesh:
    def __init__(self):
        self.verts: list[float] = []
        self.tris: list[object] = []
        self.floor_tris: list[object] = []
        self.boundaries: list[object] = []
        self.tags: list[object] = []

    def vertex(self, x, y, z):
        idx = len(self.verts) // 3
        self.verts.extend([round(x, 4), round(y, 4), round(z, 4)])
        return idx

    def tri(self, mat, a, b, c, uv=(0, 1, 1, 1, 1, 0)):
        va = self.verts[a * 3 : a * 3 + 3]
        vb = self.verts[b * 3 : b * 3 + 3]
        vc = self.verts[c * 3 : c * 3 + 3]
        n = normal(va, vb, vc)
        self.tris.extend(["VZ ###", mat, a, b, c, *n, *uv])

    def quad(self, mat, p1, p2, p3, p4, uvscale=1):
        a = self.vertex(*p1)
        b = self.vertex(*p2)
        c = self.vertex(*p3)
        d = self.vertex(*p4)
        self.tri(mat, a, b, c, (0, uvscale, uvscale, uvscale, uvscale, 0))
        self.tri(mat, a, c, d, (0, uvscale, uvscale, 0, 0, 0))

    def wall(self, mat, x1, z1, x2, z2, h0=0, h1=2.4):
        self.quad(mat, (x1, z1, h0), (x2, z2, h0), (x2, z2, h1), (x1, z1, h1))
        self.boundary(x1, z1, x2, z2)

    def floor(self, x1, z1, x2, z2, y, mat="region_pod"):
        pts = [(x1, z1, y), (x2, z1, y), (x2, z2, y), (x1, z2, y)]
        n1 = normal(pts[0], pts[1], pts[2])
        n2 = normal(pts[0], pts[2], pts[3])
        self.floor_tris.extend(["FL ###", mat, *pts[0], *pts[1], *pts[2], *n1])
        self.floor_tris.extend(["FL ###", mat, *pts[0], *pts[2], *pts[3], *n2])

    def floor_grid(self, x1, z1, x2, z2, y, mat, nx, nz):
        step_x = (x2 - x1) / nx
        step_z = (z2 - z1) / nz
        for iz in range(nz):
            for ix in range(nx):
                ax = x1 + ix * step_x
                az = z1 + iz * step_z
                self.floor(ax, az, ax + step_x, az + step_z, y, mat)

    def wall_grid(self, mat, x1, z1, x2, z2, h0, h1, parts):
        for i in range(parts):
            a = i / parts
            b = (i + 1) / parts
            ax = x1 + (x2 - x1) * a
            az = z1 + (z2 - z1) * a
            bx = x1 + (x2 - x1) * b
            bz = z1 + (z2 - z1) * b
            self.wall(mat, ax, az, bx, bz, h0, h1)

    def box(self, mat, x1, z1, x2, z2, h):
        self.wall(mat, x1, z1, x2, z1, 0, h)
        self.wall(mat, x2, z1, x2, z2, 0, h)
        self.wall(mat, x2, z2, x1, z2, 0, h)
        self.wall(mat, x1, z2, x1, z1, 0, h)
        self.floor(x1, z1, x2, z2, h, mat)

    def boundary(self, x1, z1, x2, z2):
        key = f"{x1}{z1}{x2}{z2}"
        mx = (x1 + x2) / 2
        mz = (z1 + z2) / 2
        length = math.hypot(x2 - x1, z2 - z1)
        self.boundaries.extend([key, 1, x1, z1, 0, x2, z2, 0, mx, mz, 0, length])

    def tag(self, kind, x, y, z, text):
        self.tags.extend([kind, x, y, z, 0, -1, 0, 1.8, kind, text, ""])


def make_texture():
    data = []
    for y in range(256):
        for x in range(256):
            lane = (x // 16) % 4
            band = (y // 16) % 4
            r = 58 + lane * 12
            g = 62 + band * 10
            b = 68 + ((x + y) % 15)
            if x % 32 < 2 or y % 32 < 2:
                r, g, b = 154, 160, 168
            if 72 < x < 184 and 90 < y < 108:
                r, g, b = 240, 32 + (x % 20), 44
            if 96 < x < 160 and 112 < y < 126:
                r, g, b = 246, 210, 74
            if 10 < x < 50 and 180 < y < 240:
                r, g, b = 42, 135 + (y % 35), 170 + (x % 45)
            data.append(r * 65536 + g * 256 + b)
    return data


def texture_channels(texture):
    rr, gg, bb, aa = [], [], [], []
    for color in texture:
        rr.append((color // 65536) % 256)
        gg.append((color // 256) % 256)
        bb.append(color % 256)
        aa.append(255)
    return rr, gg, bb, aa


def png_bytes(image: Image.Image) -> bytes:
    out = io.BytesIO()
    image.save(out, format="PNG", optimize=True)
    return out.getvalue()


def interior_view_png(width=960, height=720, variant=0):
    img = Image.new("RGB", (width, height), (4, 5, 6))
    px = img.load()
    horizon = int(height * 0.54)
    for y in range(height):
        t = y / max(height - 1, 1)
        for x in range(width):
            if y < int(height * 0.44):
                band = 1 - y / (height * 0.44)
                r = int(16 + 22 * band)
                g = int(18 + 26 * band)
                b = int(19 + 28 * band)
            elif y < horizon:
                wall = (y - height * 0.44) / max(height * 0.1, 1)
                r = int(25 - 8 * wall)
                g = int(29 - 9 * wall)
                b = int(28 - 9 * wall)
            else:
                ground = (y - horizon) / max(height - horizon, 1)
                r = int(13 - 7 * ground)
                g = int(16 - 9 * ground)
                b = int(15 - 8 * ground)
            px[x, y] = (r, g, b)

    draw = ImageDraw.Draw(img, "RGBA")
    # Interior first view: fluorescent-lit ceiling, aisles, coolers, counter, and glass door.
    draw.polygon([(0, 0), (width, 0), (690, 280), (270, 280)], fill=(20, 23, 25, 245))
    for x in (260, 480, 700):
        draw.polygon([(x - 92, 74), (x + 92, 74), (x + 55, 98), (x - 55, 98)], fill=(183, 255, 230, 86))
        draw.rectangle((x - 72, 82, x + 72, 88), fill=(215, 255, 238, 110))
    draw.rectangle((0, 282, width, 309), fill=(9, 11, 12, 210))
    draw.rectangle((0, 309, width, horizon + 12), fill=(18, 21, 20, 230))
    draw.rectangle((680, 300, 900, 548), fill=(9, 12, 14, 230))
    for i in range(4):
        x = 700 + i * 46
        draw.rectangle((x, 324, x + 30, 520), fill=(25, 35, 37, 210))
        draw.rectangle((x + 3, 334, x + 27, 514), fill=(155, 230, 218, 52))
    draw.rectangle((66, 352, 270, 585), fill=(11, 13, 14, 232))
    for y in (378, 438, 498, 558):
        draw.rectangle((78, y, 258, y + 12), fill=(95, 119, 108, 145))
    for i in range(18):
        x = 86 + (i % 6) * 28
        y = 392 + (i // 6) * 60
        draw.rectangle((x, y, x + 14, y + 28), fill=(45 + i * 3, 28, 32 + i * 2, 170))
    draw.rectangle((336, 505, 622, 612), fill=(13, 14, 15, 235))
    draw.rectangle((358, 526, 600, 548), fill=(104, 122, 121, 140))
    draw.rectangle((424, 330, 538, 625), fill=(3, 4, 5, 235))
    draw.line((424, 330, 538, 625), fill=(255, 38, 58, 92), width=4)
    draw.rectangle((390, 255, 575, 291), fill=(18, 2, 5, 220))
    draw.rectangle((396, 262, 569, 284), outline=(255, 34, 58, 135), width=3)
    draw.text((430, 262), "MIDNIGHT GAS", fill=(255, 45, 64, 180))
    draw.polygon([(0, height), (width, height), (width, horizon + 130), (0, horizon + 96)], fill=(3, 3, 4, 190))
    draw.point((variant % width, height - 1), fill=(variant % 23, variant % 17, variant % 11, 255))

    vignette = Image.new("L", (width, height), 0)
    vdraw = ImageDraw.Draw(vignette)
    vdraw.rectangle((0, 0, width, height), fill=0)
    for i in range(90):
        a = int(255 * (i / 90) ** 2)
        vdraw.rectangle((i, i, width - i, height - i), outline=a)
    vignette = vignette.filter(ImageFilter.GaussianBlur(18))
    dark = Image.new("RGB", (width, height), (0, 0, 0))
    img = Image.composite(img, dark, Image.eval(vignette, lambda v: max(0, 185 - v)))
    return png_bytes(img)


def start_menu_png(width=960, height=720, variant=0):
    img = Image.new("RGB", (width, height), (1, 2, 5))
    px = img.load()
    horizon = int(height * 0.55)
    for y in range(height):
        for x in range(width):
            if y < horizon:
                glow = max(0, 1 - abs(y - horizon) / (height * 0.34))
                r = int(3 + 10 * glow)
                g = int(5 + 18 * glow)
                b = int(12 + 32 * glow)
            else:
                ground = (y - horizon) / max(height - horizon, 1)
                r = int(5 + 10 * (1 - ground))
                g = int(7 + 12 * (1 - ground))
                b = int(8 + 14 * (1 - ground))
            px[x, y] = (r, g, b)
    draw = ImageDraw.Draw(img, "RGBA")
    for i in range(48):
        x = (i * 173 + 91) % width
        y = (i * 67 + 43) % int(height * 0.48)
        a = 35 + (i % 3) * 22
        draw.point((x, y), fill=(210, 226, 255, a))
    for band in range(9):
        y = horizon - 36 + band * 10
        alpha = max(8, 54 - band * 5)
        draw.rectangle((0, y, width, y + 16), fill=(80, 100, 110, alpha))
    canopy_y = horizon + 42
    for x in (235, 480, 725):
        draw.ellipse((x - 150, canopy_y - 92, x + 150, canopy_y + 90), fill=(190, 245, 220, 18))
    draw.rectangle((110, canopy_y - 44, 850, canopy_y - 15), fill=(30, 50, 54, 205))
    draw.rectangle((122, canopy_y - 37, 838, canopy_y - 29), fill=(168, 255, 225, 70))
    draw.rectangle((185, canopy_y - 14, 210, canopy_y + 155), fill=(23, 29, 30, 230))
    draw.rectangle((750, canopy_y - 14, 775, canopy_y + 155), fill=(23, 29, 30, 230))
    store_top = canopy_y + 34
    draw.rectangle((265, store_top, 695, store_top + 158), fill=(12, 15, 17, 235))
    draw.rectangle((282, store_top + 17, 678, store_top + 34), fill=(92, 105, 112, 145))
    draw.rectangle((312, store_top + 52, 404, store_top + 125), fill=(185, 236, 218, 62))
    draw.rectangle((420, store_top + 52, 520, store_top + 140), fill=(7, 8, 10, 220))
    draw.line((421, store_top + 53, 519, store_top + 140), fill=(255, 42, 62, 58), width=3)
    draw.rectangle((318, canopy_y - 102, 642, canopy_y - 55), fill=(18, 2, 5, 230))
    draw.rectangle((325, canopy_y - 94, 635, canopy_y - 63), outline=(255, 32, 58, 155), width=4)
    draw.text((393, canopy_y - 91), "MIDNIGHT GAS", fill=(255, 45, 64, 190))
    draw.text((378, store_top + 180), "PRESS E TO ENTER", fill=(220, 230, 224, 190))
    draw.text((314, store_top + 212), "WASD MOVE   ARROWS LOOK   E INTERACT", fill=(160, 178, 170, 150))
    draw.rectangle((0, store_top + 156, width, store_top + 206), fill=(3, 4, 6, 150))
    draw.polygon([(0, height), (width, height), (width, store_top + 208), (0, store_top + 248)], fill=(1, 1, 2, 180))
    draw.point((variant % width, height - 1), fill=(variant % 23, variant % 17, variant % 11, 255))
    return png_bytes(img)


def gameplay_dark_png(width=960, height=720, variant=0):
    img = Image.new("RGB", (width, height), (0, 0, 0))
    px = img.load()
    for y in range(height):
        t = y / max(height - 1, 1)
        for x in range(width):
            glow = max(0, 1 - abs(t - 0.46) * 3)
            px[x, y] = (int(1 + glow * 5), int(2 + glow * 7), int(4 + glow * 9))
    draw = ImageDraw.Draw(img, "RGBA")
    for i in range(28):
        x = (i * 211 + 37) % width
        y = (i * 89 + 51) % int(height * 0.42)
        draw.point((x, y), fill=(150, 180, 210, 28))
    draw.point((variant % width, height - 1), fill=(variant % 19, variant % 13, variant % 7, 255))
    return png_bytes(img)


def polygon_shade(base, depth, boost=1.0):
    fog = max(0.18, min(1.0, 1.18 - depth * 0.052)) * boost
    return tuple(max(0, min(255, int(c * fog))) for c in base)


def material_color(mat_name, normal_z, height, depth):
    # One texture source, several material-ish zones. The colors are still
    # generated, but they respond to depth/normal/height like a 3D frame.
    if height > 2.35:
        base = (36, 46, 44)
    elif normal_z > 0.65:
        base = (18, 22, 23)
    elif height < 0.08:
        base = (16, 17, 17)
    else:
        base = (42, 55, 53)
    if mat_name == "region_pod":
        return polygon_shade(base, depth)
    return polygon_shade((58, 61, 66), depth)


def project_vertex(point, cam_x, cam_z, cam_h, yaw_deg, width, height):
    x, z, h = point
    dx = x - cam_x
    dz = z - cam_z
    yaw = math.radians(yaw_deg)
    side = dx * math.cos(yaw) - dz * math.sin(yaw)
    forward = dx * math.sin(yaw) + dz * math.cos(yaw)
    if forward <= 0.35:
        return None
    f = 318
    sx = width / 2 + side / forward * f
    sy = height * 0.55 - (h - cam_h) / forward * f
    return sx, sy, forward


def camera_pose(lane: int, depth: int, yaw_index: int):
    lane_x = -1.85 + lane * (3.7 / max(VIEW_LANES - 1, 1))
    cam_z = -10.15 + depth * 1.48
    yaw = yaw_index * (360 / VIEW_YAWS)
    return lane_x, cam_z, yaw


def projected_poly(points, cam_x, cam_z, cam_h, yaw, width, height):
    projected = [project_vertex(p, cam_x, cam_z, cam_h, yaw, width, height) for p in points]
    if not all(projected):
        return None
    pts = [(p[0], p[1]) for p in projected]
    depths = [p[2] for p in projected]
    return pts, sum(depths) / len(depths), min(depths)


def add_scene_quad(queue, points, color, cam_x, cam_z, cam_h, yaw, width, height, alpha=210, outline=None):
    projected = projected_poly(points, cam_x, cam_z, cam_h, yaw, width, height)
    if not projected:
        return
    pts, avg_depth, min_depth = projected
    if min_depth < 0.5:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if max(xs) < -160 or min(xs) > width + 160 or max(ys) < -160 or min(ys) > height + 160:
        return
    queue.append((avg_depth, "quad", pts, color, alpha, outline))


def add_scene_line(queue, a, b, color, cam_x, cam_z, cam_h, yaw, width, height, line_width=2, alpha=160):
    projected = projected_poly([a, b], cam_x, cam_z, cam_h, yaw, width, height)
    if not projected:
        return
    pts, avg_depth, min_depth = projected
    if min_depth < 0.5:
        return
    queue.append((avg_depth, "line", pts, color, alpha, line_width))


def render_interactive_frame(mesh: Mesh, lane: int, depth: int, yaw_index: int, width=960, height=720):
    lane_x, cam_z, yaw = camera_pose(lane, depth, yaw_index)
    cam_h = 1.42

    img = Image.new("RGB", (width, height), (2, 4, 6))
    draw = ImageDraw.Draw(img, "RGBA")
    horizon = int(height * 0.56)
    for y in range(height):
        t = y / max(height - 1, 1)
        if y < horizon:
            glow = max(0, 1 - y / horizon)
            color = (int(5 + glow * 15), int(8 + glow * 17), int(10 + glow * 18))
        else:
            floor_t = (y - horizon) / max(height - horizon, 1)
            color = (int(10 - floor_t * 6), int(12 - floor_t * 7), int(12 - floor_t * 7))
        draw.line((0, y, width, y), fill=color)

    # Subtle road/floor perspective grid, tied to actual camera projection.
    scene_items = []
    for x in [v * 0.7 for v in range(-10, 11)]:
        add_scene_line(scene_items, (x, -12, 0.01), (x, 10, 0.01), (36, 48, 45), lane_x, cam_z, cam_h, yaw, width, height, 1, 58)
    for z in [v * 0.85 - 10.5 for v in range(24)]:
        add_scene_line(scene_items, (-7, z, 0.012), (7, z, 0.012), (34, 43, 42), lane_x, cam_z, cam_h, yaw, width, height, 1, 52)

    tris = []
    for i in range(0, len(mesh.tris), 14):
        mat = mesh.tris[i + 1]
        idxs = [int(mesh.tris[i + 2]), int(mesh.tris[i + 3]), int(mesh.tris[i + 4])]
        pts = []
        depths = []
        world = []
        for idx in idxs:
            p = tuple(mesh.verts[idx * 3 : idx * 3 + 3])
            proj = project_vertex(p, lane_x, cam_z, cam_h, yaw, width, height)
            if proj is None:
                break
            pts.append((proj[0], proj[1]))
            depths.append(proj[2])
            world.append(p)
        if len(pts) != 3:
            continue
        if min(depths) < 0.48:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if max(xs) < -120 or min(xs) > width + 120 or max(ys) < -120 or min(ys) > height + 120:
            continue
        avg_depth = sum(depths) / 3
        if avg_depth < 1.15 and (max(xs) - min(xs) > width * 1.05 or max(ys) - min(ys) > height * 1.05):
            continue
        avg_height = sum(p[2] for p in world) / 3
        normal_z = float(mesh.tris[i + 7])
        color = material_color(mat, normal_z, avg_height, avg_depth)
        tris.append((avg_depth, "tri", pts, color, 218, None))

    # Hard landmarks make the view read as a horror gas station, not loose debug mesh.
    add_scene_quad(tris, [(-3.95, -4.18, 0), (3.95, -4.18, 0), (3.95, -4.18, 2.35), (-3.95, -4.18, 2.35)], (20, 27, 27), lane_x, cam_z, cam_h, yaw, width, height, 228, (60, 74, 70))
    add_scene_quad(tris, [(-1.05, -4.21, 0.05), (1.05, -4.21, 0.05), (1.05, -4.21, 1.65), (-1.05, -4.21, 1.65)], (3, 5, 5), lane_x, cam_z, cam_h, yaw, width, height, 240, (115, 20, 30))
    for x1, x2 in [(-3.25, -2.0), (2.0, 3.25)]:
        add_scene_quad(tris, [(x1, -4.23, 0.35), (x2, -4.23, 0.35), (x2, -4.23, 1.55), (x1, -4.23, 1.55)], (86, 150, 142), lane_x, cam_z, cam_h, yaw, width, height, 122, (150, 210, 196))
    add_scene_quad(tris, [(-4.75, 4.3, 2.55), (4.75, 4.3, 2.55), (4.75, 7.15, 2.55), (-4.75, 7.15, 2.55)], (35, 49, 47), lane_x, cam_z, cam_h, yaw, width, height, 232, (95, 122, 112))
    for x in (-4.2, 4.2):
        add_scene_quad(tris, [(x - 0.35, 5.0, 0), (x + 0.35, 5.0, 0), (x + 0.35, 5.75, 1.4), (x - 0.35, 5.75, 1.4)], (36, 48, 49), lane_x, cam_z, cam_h, yaw, width, height, 232, (105, 135, 124))
        add_scene_quad(tris, [(x - 0.23, 5.03, 0.36), (x + 0.23, 5.03, 0.36), (x + 0.23, 5.03, 1.1), (x - 0.23, 5.03, 1.1)], (110, 34, 45), lane_x, cam_z, cam_h, yaw, width, height, 170, (205, 54, 68))
    add_scene_quad(tris, [(-1.85, -6.06, 1.62), (1.85, -6.06, 1.62), (1.85, -6.06, 2.25), (-1.85, -6.06, 2.25)], (45, 4, 10), lane_x, cam_z, cam_h, yaw, width, height, 238, (255, 40, 58))

    for _, kind, pts, color, alpha, extra in sorted(scene_items + tris, key=lambda item: item[0], reverse=True):
        if kind == "line":
            draw.line(pts, fill=(*color, alpha), width=extra)
            continue
        draw.polygon(pts, fill=(*color, alpha))
        if extra:
            draw.line(pts + [pts[0]], fill=(*extra, min(230, alpha + 20)), width=2)
        elif color[0] + color[1] + color[2] > 90:
            draw.line((*pts[0], *pts[1]), fill=(8, 10, 10, 38), width=1)

    # Projected light panels and sign accents so rotations/position changes read.
    for lx, lz, lh, rw, rh in [(-2.5, -2.8, 2.45, 1.15, 0.16), (0, -2.8, 2.45, 1.15, 0.16), (2.5, -2.8, 2.45, 1.15, 0.16), (0, -6.03, 2.55, 2.6, 0.32)]:
        corners = [
            (lx - rw, lz, lh - rh),
            (lx + rw, lz, lh - rh),
            (lx + rw, lz, lh + rh),
            (lx - rw, lz, lh + rh),
        ]
        proj = [project_vertex(p, lane_x, cam_z, cam_h, yaw, width, height) for p in corners]
        if all(proj):
            poly = [(p[0], p[1]) for p in proj]
            draw.polygon(poly, fill=(168, 245, 215, 90))
            draw.line(poly + [poly[0]], fill=(214, 255, 238, 115), width=2)
    sign = project_vertex((0, -6.04, 2.15), lane_x, cam_z, cam_h, yaw, width, height)
    if sign:
        scale = max(0.35, min(2.3, 5 / sign[2]))
        w = 130 * scale
        h = 22 * scale
        draw.rectangle((sign[0] - w, sign[1] - h, sign[0] + w, sign[1] + h), outline=(230, 36, 58, 170), width=max(1, int(3 * scale)))
        draw.text((sign[0] - 42 * scale, sign[1] - 7 * scale), "MIDNIGHT GAS", fill=(255, 55, 72, 205))

    draw.text((22, height - 34), f"W/S depth {depth+1}/{VIEW_DEPTHS}   A/D strafe {lane+1}/{VIEW_LANES}   arrows look", fill=(135, 158, 150, 96))

    # Vignette and film grain.
    draw.rectangle((0, 0, width, height), outline=(0, 0, 0, 190), width=30)
    for i in range(34):
        x = (i * 197 + yaw_index * 31 + lane * 17) % width
        y = (i * 83 + depth * 23) % height
        draw.point((x, y), fill=(180, 210, 225, 28))
    return png_bytes(img)


def add_interactive_backdrops(project, td_path: Path, mesh: Mesh):
    stage = next(t for t in project["targets"] if t.get("isStage"))
    # Keep the two named backdrops first: title and gameplay fallback.
    while len(stage["costumes"]) > 2:
        stage["costumes"].pop()
    for depth in range(VIEW_DEPTHS):
        for lane in range(VIEW_LANES):
            for yaw in range(VIEW_YAWS):
                data = render_interactive_frame(mesh, lane, depth, yaw)
                asset = hashlib.md5(data).hexdigest()
                (td_path / f"{asset}.png").write_bytes(data)
                stage["costumes"].append(
                    {
                        "name": f"gas view d{depth} l{lane} y{yaw}",
                        "bitmapResolution": 2,
                        "dataFormat": "png",
                        "assetId": asset,
                        "md5ext": f"{asset}.png",
                        "rotationCenterX": 480,
                        "rotationCenterY": 360,
                    }
                )


def replace_costume_png(td_path: Path, costume: dict, data: bytes):
    asset = hashlib.md5(data).hexdigest()
    (td_path / f"{asset}.png").write_bytes(data)
    costume["assetId"] = asset
    costume["md5ext"] = f"{asset}.png"
    costume["dataFormat"] = "png"
    costume["bitmapResolution"] = 2
    costume["rotationCenterX"] = 480
    costume["rotationCenterY"] = 360


def replace_sky_assets(project, td_path: Path):
    variant = 0
    for target in project["targets"]:
        if target.get("isStage"):
            for costume_index, costume in enumerate(target.get("costumes", [])):
                if costume.get("dataFormat") == "png":
                    if costume.get("name") == "black":
                        art = start_menu_png(variant=variant)
                    else:
                        # Gameplay must never fall back to a dead black screen while
                        # the Mast triangle pass is warming up or culling a bad frame.
                        # Keep an actual gas-station view under the pen renderer.
                        art = interior_view_png(variant=variant)
                    replace_costume_png(td_path, costume, art)
                    variant += 1
        elif target["name"] in {"background", "gas station sky"}:
            for costume_index, costume in enumerate(target.get("costumes", [])):
                if costume.get("dataFormat") == "png":
                    art = gameplay_dark_png(variant=variant)
                    replace_costume_png(td_path, costume, art)
                    costume["name"] = f"inside midnight gas {costume_index + 1}"
                    variant += 1


def make_obj(mesh: Mesh):
    out = ["# Blender-style gas station scene generated for Scratch", "mtllib WORLD3.mtl", "o pod,VZ"]
    for i in range(0, len(mesh.verts), 3):
        x, y, z = mesh.verts[i : i + 3]
        out.append(f"v {x} {z} {y}")
    out.extend(["vt 0 1", "vt 1 1", "vt 1 0", "vt 0 0", "vn 0 0 1", "usemtl region_pod"])
    for i in range(0, len(mesh.tris), 14):
        a, b, c = int(mesh.tris[i + 2]) + 1, int(mesh.tris[i + 3]) + 1, int(mesh.tris[i + 4]) + 1
        out.append(f"f {a}/1/1 {b}/2/1 {c}/3/1")
    out.append("o pod,FL")
    return out


def build_mesh():
    m = Mesh()
    mat = "region_pod"
    m.floor_grid(-7, -7, 7, 9, 0, mat, 14, 16)
    m.floor_grid(-3.8, -4.2, 3.8, 2.4, 2.55, mat, 10, 8)
    m.wall_grid(mat, -3.8, -4.2, 3.8, -4.2, 0, 2.4, 10)
    m.wall_grid(mat, 3.8, -4.2, 3.8, 2.4, 0, 2.4, 8)
    m.wall_grid(mat, 3.8, 2.4, 1.0, 2.4, 0, 2.4, 4)
    m.wall_grid(mat, -1.0, 2.4, -3.8, 2.4, 0, 2.4, 4)
    m.wall_grid(mat, -3.8, 2.4, -3.8, -4.2, 0, 2.4, 8)
    m.wall(mat, -2.8, -4.18, -1.2, -4.18, 0.2, 1.55)
    m.wall(mat, 1.2, -4.18, 2.8, -4.18, 0.2, 1.55)
    m.wall(mat, -1.0, 2.42, 1.0, 2.42, 0, 2.05)
    m.box(mat, -3.1, -2.0, -1.45, -1.45, 1.15)
    m.box(mat, 0.6, -2.0, 2.35, -1.45, 1.15)
    m.box(mat, 1.65, 0.0, 3.15, 1.4, 1.2)
    m.box(mat, -3.2, 0.7, -1.4, 1.6, 1.0)
    m.box(mat, -5.0, 5.0, -3.7, 6.4, 1.2)
    m.box(mat, 3.7, 5.0, 5.0, 6.4, 1.2)
    m.wall(mat, -5.1, 4.6, -5.1, 6.8, 0, 2.8)
    m.wall(mat, 5.1, 4.6, 5.1, 6.8, 0, 2.8)
    m.floor_grid(-5.8, 4.4, 5.8, 6.9, 2.8, mat, 12, 3)
    m.wall(mat, -1.8, -6.0, 1.8, -6.0, 0.0, 2.8)
    for i in range(12):
        x = -5.5 + i
        m.wall(mat, x, 6.75, x + 0.45, 6.75, 2.8, 3.05)
    for i in range(8):
        z = -3.8 + i * 0.72
        m.wall(mat, -3.75, z, -3.75, z + 0.28, 2.4, 2.7)
        m.wall(mat, 3.75, z, 3.75, z + 0.28, 2.4, 2.7)
    for row in range(3):
        for col in range(8):
            x = -3.0 + col * 0.42
            z = -1.15 + row * 0.32
            m.box(mat, x, z, x + 0.18, z + 0.12, 0.95 + row * 0.18)
    for row in range(3):
        for col in range(8):
            x = 0.85 + col * 0.36
            z = -1.15 + row * 0.32
            m.box(mat, x, z, x + 0.16, z + 0.12, 0.92 + row * 0.16)
    for col in range(10):
        x = -3.2 + col * 0.64
        m.box(mat, x, 1.62, x + 0.28, 1.82, 1.15)
    for pump_x in (-4.35, 4.35):
        for hose in range(4):
            z = 5.15 + hose * 0.25
            m.wall(mat, pump_x, z, pump_x + 0.02, z + 0.18, 0.25, 1.35)
    for rib in range(9):
        x = -5.6 + rib * 1.4
        m.wall(mat, x, 4.45, x, 6.85, 2.82, 3.0)
    for light in range(5):
        x = -3.2 + light * 1.6
        m.box(mat, x, 5.45, x + 0.55, 5.75, 2.62)
    for sign_part in range(8):
        x = -1.75 + sign_part * 0.5
        m.wall(mat, x, -6.02, x + 0.32, -6.02, 1.25, 2.65)
    m.tag("door", 0, 1.1, 2.5, "E toggles doors")
    m.tag("document", -2.2, 1.0, -1.5, "The register is still warm.")
    m.tag("sound", 4.3, 1.2, 5.8, "Pump hum")
    return m


def set_list(target, name, values):
    for list_id, item in target.get("lists", {}).items():
        if item[0] == name:
            item[1] = values
            return
    target.setdefault("lists", {})[f"generated_{name}"] = [name, values]


def set_var(target, name, value):
    for var_id, item in target.get("variables", {}).items():
        if item[0] == name:
            item[1] = value
            return
    target.setdefault("variables", {})[f"generated_{name}"] = [name, value]


def block_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:20]}"


def literal_number(value):
    return [1, [4, str(value)]]


def literal_text(value):
    return [1, [10, str(value)]]


def field_var(stage: dict, name: str):
    for var_id, item in stage.get("variables", {}).items():
        if item[0] == name:
            return [name, var_id]
    raise KeyError(f"Missing stage variable {name!r}")


def add_block(blocks: dict, opcode: str, *, parent=None, next_id=None, inputs=None, fields=None, top_level=False, x=None, y=None):
    bid = block_id("gas_ctrl")
    block = {
        "opcode": opcode,
        "next": next_id,
        "parent": parent,
        "inputs": inputs or {},
        "fields": fields or {},
        "shadow": False,
        "topLevel": top_level,
    }
    if top_level:
        block["x"] = 80 if x is None else x
        block["y"] = 80 if y is None else y
    blocks[bid] = block
    return bid


def key_pressed_reporter(blocks: dict, key: str, parent: str):
    menu_id = add_block(
        blocks,
        "sensing_keyoptions",
        parent=parent,
        fields={"KEY_OPTION": [key, None]},
    )
    blocks[menu_id]["shadow"] = True
    return add_block(
        blocks,
        "sensing_keypressed",
        parent=parent,
        inputs={"KEY_OPTION": [1, menu_id]},
    )


def mathop_reporter(blocks: dict, op: str, value_input, parent: str):
    return add_block(
        blocks,
        "operator_mathop",
        parent=parent,
        inputs={"NUM": value_input},
        fields={"OPERATOR": [op, None]},
    )


def binary_reporter(blocks: dict, opcode: str, num1, num2, parent: str):
    return add_block(
        blocks,
        opcode,
        parent=parent,
        inputs={"NUM1": num1, "NUM2": num2},
    )


def camera_delta_input(blocks: dict, stage: dict, trig: str, speed: float, parent: str):
    rot_z = [3, [12, *field_var(stage, "cam rot z")], [4, "0"]]
    trig_id = mathop_reporter(blocks, trig, rot_z, parent)
    mul_id = binary_reporter(blocks, "operator_multiply", [3, trig_id, [4, "0"]], literal_number(speed), parent)
    return [3, mul_id, [4, "0"]]


def change_stage_var(blocks: dict, stage: dict, name: str, value_input, parent: str):
    return add_block(
        blocks,
        "data_changevariableby",
        parent=parent,
        inputs={"VALUE": value_input},
        fields={"VARIABLE": field_var(stage, name)},
    )


def make_key_step(blocks: dict, stage: dict, key: str, changes: list[tuple[str, str | None, float]], parent: str):
    key_id = key_pressed_reporter(blocks, key, parent)
    first = None
    prev = None
    for var_name, trig, amount in changes:
        if trig is None:
            value_input = literal_number(amount)
        else:
            value_input = camera_delta_input(blocks, stage, trig, amount, parent)
        step_id = change_stage_var(blocks, stage, var_name, value_input, parent)
        if first is None:
            first = step_id
        if prev is not None:
            blocks[prev]["next"] = step_id
            blocks[step_id]["parent"] = prev
        prev = step_id
    return add_block(
        blocks,
        "control_if",
        parent=parent,
        inputs={"CONDITION": [2, key_id], "SUBSTACK": [2, first]},
    )


def add_keyboard_driver(project: dict):
    """Add direct hold-to-move controls so the remix does not depend on Mast menus."""
    stage = next(t for t in project["targets"] if t.get("isStage"))
    # Keep Mast's own player controls usable too, but force the friendly defaults.
    set_var(stage, "# controls (move)", 3)  # keymap options item 3 = WASD
    set_var(stage, "# controls (look)", 9)  # keymap options item 9 = Arrow Keys
    set_var(stage, "# controls (run)", 22)  # keymap options item 22 = Space
    set_var(stage, "cam mode", "walk")

    blocks: dict = {}
    sprite = {
        "isStage": False,
        "name": "gas station keyboard driver",
        "variables": {},
        "lists": {},
        "broadcasts": {},
        "blocks": blocks,
        "comments": {},
        "currentCostume": 0,
        "costumes": [],
        "sounds": [],
        "volume": 100,
        "layerOrder": len(project["targets"]) + 1,
        "visible": False,
        "x": 0,
        "y": 0,
        "size": 100,
        "direction": 90,
        "draggable": False,
        "rotationStyle": "all around",
    }

    hat = add_block(blocks, "event_whenflagclicked", top_level=True, x=80, y=80)
    hide_id = add_block(blocks, "looks_hide", parent=hat)
    wait_id = add_block(blocks, "control_wait", parent=hide_id, inputs={"DURATION": [1, [5, "0.1"]]})
    forever_id = add_block(blocks, "control_forever", parent=wait_id)
    blocks[hat]["next"] = hide_id
    blocks[hide_id]["next"] = wait_id
    blocks[wait_id]["next"] = forever_id

    speed = 0.16
    turn = 3.5
    pitch = 2.0
    key_steps = [
        ("w", [("cam x", "sin", speed), ("cam y", "cos", speed)]),
        ("s", [("cam x", "sin", -speed), ("cam y", "cos", -speed)]),
        ("a", [("cam x", "cos", -speed), ("cam y", "sin", speed)]),
        ("d", [("cam x", "cos", speed), ("cam y", "sin", -speed)]),
        ("left arrow", [("cam rot z", None, -turn)]),
        ("right arrow", [("cam rot z", None, turn)]),
        ("up arrow", [("cam rot x", None, pitch)]),
        ("down arrow", [("cam rot x", None, -pitch)]),
    ]
    first_if = None
    prev_if = None
    for key, changes in key_steps:
        if_id = make_key_step(blocks, stage, key, changes, forever_id)
        if first_if is None:
            first_if = if_id
        if prev_if is not None:
            blocks[prev_if]["next"] = if_id
            blocks[if_id]["parent"] = prev_if
        prev_if = if_id
    forever_id_block = blocks[forever_id]
    forever_id_block["inputs"]["SUBSTACK"] = [2, first_if]
    project["targets"].append(sprite)


def set_broadcast_sequence(target, after_id: str, broadcasts: list[tuple[str, str]], wait_before=0.2):
    blocks = target.setdefault("blocks", {})
    cursor = after_id
    wait_id = block_id("gas_wait")
    blocks[wait_id] = {
        "opcode": "control_wait",
        "next": None,
        "parent": cursor,
        "inputs": {"DURATION": [1, [5, str(wait_before)]]},
        "fields": {},
        "shadow": False,
        "topLevel": False,
    }
    blocks[cursor]["next"] = wait_id
    cursor = wait_id
    for name, message_id in broadcasts:
        bid = block_id("gas_broadcast")
        blocks[bid] = {
            "opcode": "event_broadcastandwait",
            "next": None,
            "parent": cursor,
            "inputs": {"BROADCAST_INPUT": [1, [11, name, message_id]]},
            "fields": {},
            "shadow": False,
            "topLevel": False,
        }
        blocks[cursor]["next"] = bid
        cursor = bid


def add_broadcast_block(blocks: dict, parent: str, name: str, message_id: str):
    bid = block_id("gas_broadcast")
    blocks[bid] = {
        "opcode": "event_broadcastandwait",
        "next": None,
        "parent": parent,
        "inputs": {"BROADCAST_INPUT": [1, [11, name, message_id]]},
        "fields": {},
        "shadow": False,
        "topLevel": False,
    }
    blocks[parent]["next"] = bid
    return bid


def add_switch_backdrop_block(blocks: dict, parent: str, backdrop_name: str):
    menu = block_id("gas_backdrop_menu")
    switch = block_id("gas_backdrop")
    blocks[menu] = {
        "opcode": "looks_backdrops",
        "next": None,
        "parent": switch,
        "inputs": {},
        "fields": {"BACKDROP": [backdrop_name, None]},
        "shadow": True,
        "topLevel": False,
    }
    blocks[switch] = {
        "opcode": "looks_switchbackdropto",
        "next": None,
        "parent": parent,
        "inputs": {"BACKDROP": [1, menu]},
        "fields": {},
        "shadow": False,
        "topLevel": False,
    }
    blocks[parent]["next"] = switch
    return switch


def add_stage_var_set_block(blocks: dict, stage: dict, parent: str, name: str, value):
    bid = block_id("gas_set")
    blocks[bid] = {
        "opcode": "data_setvariableto",
        "next": None,
        "parent": parent,
        "inputs": {"VALUE": [1, [10, str(value)]]},
        "fields": {"VARIABLE": [name, var_id(stage, name)]},
        "shadow": False,
        "topLevel": False,
    }
    blocks[parent]["next"] = bid
    return bid


def disable_inherited_runtime_hats(project: dict):
    """Turn Mast's old story/input hats into inert broadcasts.

    The renderer targets still answer our broadcasts, but the old game/menu
    project no longer drives the stage, tags, documents, or cutscene state.
    """
    allowed_key_targets = {"gas station boot"}
    disabled = ["gas station disabled old runtime", "gas_disabled_old_runtime"]
    for target in project["targets"]:
        for block in target.get("blocks", {}).values():
            if not isinstance(block, dict):
                continue
            opcode = block.get("opcode")
            if opcode == "event_whenflagclicked" and target["name"] not in {"gas station keyboard driver"}:
                block["opcode"] = "event_whenbroadcastreceived"
                block["fields"] = {"BROADCAST_OPTION": disabled}
            elif opcode == "event_whenkeypressed" and target["name"] not in allowed_key_targets:
                block["opcode"] = "event_whenbroadcastreceived"
                block["fields"] = {"BROADCAST_OPTION": disabled}


def add_clean_start_flow(project: dict):
    stage = next(t for t in project["targets"] if t.get("isStage"))
    target = next(t for t in project["targets"] if t["name"] == "gas station boot")
    blocks = target.setdefault("blocks", {})
    broadcast_ids = {
        "! initalise": "Ii,lolD.?=BH;LQMNy?j",
        "reset all": "L^O5lIX4Us6[Lb|L1D+.",
        "update camera data": "r|(^wWxA=q-.@iB~ZE_X",
        "update dynamic geometry": "0V_{b`ppo6[qY.0rYuBF",
        "constrain camera": "]XGG;!dhuZb$?Up^*,y,",
        "handle bounding boxes": "8*!$j!Gg$,3N*5HOBG^G",
        "LOAD REGION": "@V#r+Qc*lU6a=}X+wIR7",
        "project verts": "QMR]=+!$6f=XL3d}*y[Z",
        "render sky": "{|1D.Krini0/q{:+5lt3",
        "render world": "tcmd-([+cG*sPA;y-4qj",
        "draw overlay": "5a3O|U^}UptoCQL0o,CE",
    }

    # Green flag: show the horror gas station start card and keep the old game idle.
    hat = block_id("gas_clean_flag")
    blocks[hat] = {
        "opcode": "event_whenflagclicked",
        "next": None,
        "parent": None,
        "inputs": {},
        "fields": {},
        "shadow": False,
        "topLevel": True,
        "x": 32,
        "y": 32,
    }
    cursor = add_switch_backdrop_block(blocks, hat, "black")
    for name, value in [
        ("viewed document", ""),
        ("region", "pod"),
        ("cam x", 0),
        ("cam y", -5.6),
        ("cam z", 1.55),
        ("cam rot x", 70),
        ("cam rot y", 0),
        ("cam rot z", 0),
        ("FOV", 112),
        ("target FOV", 112),
    ]:
        cursor = add_stage_var_set_block(blocks, stage, cursor, name, value)
    # Do not initialise the old Mast runtime on the title card. Some of its
    # init targets repaint/blank the stage; keep the title as a pure backdrop
    # until the player presses E.

    # E: enter gameplay, switch away from the title card, then run the full render chain.
    hat = block_id("gas_clean_enter")
    blocks[hat] = {
        "opcode": "event_whenkeypressed",
        "next": None,
        "parent": None,
        "inputs": {},
        "fields": {"KEY_OPTION": ["e", None]},
        "shadow": False,
        "topLevel": True,
        "x": 360,
        "y": 32,
    }
    cursor = add_switch_backdrop_block(blocks, hat, "xy-grid dark")
    for name, value in [
        ("viewed document", ""),
        ("region", "pod"),
        ("cam x", 0),
        ("cam y", -5.6),
        ("cam z", 1.55),
        ("cam rot x", 70),
        ("cam rot y", 0),
        ("cam rot z", 0),
        ("FOV", 112),
        ("target FOV", 112),
    ]:
        cursor = add_stage_var_set_block(blocks, stage, cursor, name, value)
    for name in [
        "! initalise",
        "LOAD REGION",
        "update camera data",
        "update dynamic geometry",
        "constrain camera",
        "handle bounding boxes",
        "project verts",
        "render sky",
        "render world",
    ]:
        cursor = add_broadcast_block(blocks, cursor, name, broadcast_ids[name])
    loop_id = block_id("gas_start_loop")
    blocks[loop_id] = {
        "opcode": "event_broadcast",
        "next": None,
        "parent": cursor,
        "inputs": {"BROADCAST_INPUT": [1, [11, "gas gameplay loop", "gas_gameplay_loop"]]},
        "fields": {},
        "shadow": False,
        "topLevel": False,
    }
    blocks[cursor]["next"] = loop_id


def add_gameplay_render_loop(project: dict):
    target = next(t for t in project["targets"] if t["name"] == "gas station boot")
    blocks = target.setdefault("blocks", {})
    broadcast_ids = {
        "update camera data": "r|(^wWxA=q-.@iB~ZE_X",
        "update dynamic geometry": "0V_{b`ppo6[qY.0rYuBF",
        "constrain camera": "]XGG;!dhuZb$?Up^*,y,",
        "handle bounding boxes": "8*!$j!Gg$,3N*5HOBG^G",
        "project verts": "QMR]=+!$6f=XL3d}*y[Z",
        "render sky": "{|1D.Krini0/q{:+5lt3",
        "render world": "tcmd-([+cG*sPA;y-4qj",
        "draw overlay": "5a3O|U^}UptoCQL0o,CE",
    }
    hat = block_id("gas_render_loop")
    forever = block_id("gas_render_forever")
    blocks[hat] = {
        "opcode": "event_whenbroadcastreceived",
        "next": forever,
        "parent": None,
        "inputs": {},
        "fields": {"BROADCAST_OPTION": ["gas gameplay loop", "gas_gameplay_loop"]},
        "shadow": False,
        "topLevel": True,
        "x": 1120,
        "y": 32,
    }
    blocks[forever] = {
        "opcode": "control_forever",
        "next": None,
        "parent": hat,
        "inputs": {},
        "fields": {},
        "shadow": False,
        "topLevel": False,
    }
    first = None
    prev = None
    for name in [
        "update camera data",
        "update dynamic geometry",
        "constrain camera",
        "handle bounding boxes",
        "project verts",
        "render sky",
        "render world",
    ]:
        bid = block_id("gas_loop_broadcast")
        blocks[bid] = {
            "opcode": "event_broadcastandwait",
            "next": None,
            "parent": forever if prev is None else prev,
            "inputs": {"BROADCAST_INPUT": [1, [11, name, broadcast_ids[name]]]},
            "fields": {},
            "shadow": False,
            "topLevel": False,
        }
        if first is None:
            first = bid
        if prev is not None:
            blocks[prev]["next"] = bid
        prev = bid
    wait_id = block_id("gas_loop_wait")
    blocks[wait_id] = {
        "opcode": "control_wait",
        "next": None,
        "parent": prev,
        "inputs": {"DURATION": [1, [5, "0.02"]]},
        "fields": {},
        "shadow": False,
        "topLevel": False,
    }
    blocks[prev]["next"] = wait_id
    blocks[forever]["inputs"]["SUBSTACK"] = [2, first]


def var_id(stage, name):
    for vid, item in stage.get("variables", {}).items():
        if item[0] == name:
            return vid
    raise KeyError(name)


def add_key_move(blocks, parent_if, key_name, variable_name, variable_id, amount):
    key_id = block_id("gas_key")
    menu_id = block_id("gas_key_menu")
    change_id = block_id("gas_move")
    blocks[key_id] = {
        "opcode": "sensing_keypressed",
        "next": None,
        "parent": parent_if,
        "inputs": {"KEY_OPTION": [1, menu_id]},
        "fields": {},
        "shadow": False,
        "topLevel": False,
    }
    blocks[menu_id] = {
        "opcode": "sensing_keyoptions",
        "next": None,
        "parent": key_id,
        "inputs": {},
        "fields": {"KEY_OPTION": [key_name, None]},
        "shadow": True,
        "topLevel": False,
    }
    blocks[change_id] = {
        "opcode": "data_changevariableby",
        "next": None,
        "parent": parent_if,
        "inputs": {"VALUE": [1, [4, str(amount)]]},
        "fields": {"VARIABLE": [variable_name, variable_id]},
        "shadow": False,
        "topLevel": False,
    }
    return key_id, change_id


def add_direct_controls(project):
    stage = next(t for t in project["targets"] if t.get("isStage"))
    target = next(t for t in project["targets"] if t["name"] == "gas station boot")
    blocks = target.setdefault("blocks", {})
    event_id = block_id("gas_controls_start")
    forever_id = block_id("gas_controls_forever")
    controls = [
        ("w", "cam y", 0.12),
        ("s", "cam y", -0.12),
        ("a", "cam x", -0.12),
        ("d", "cam x", 0.12),
        ("left arrow", "cam rot z", -3),
        ("right arrow", "cam rot z", 3),
        ("up arrow", "cam rot x", -2),
        ("down arrow", "cam rot x", 2),
    ]
    if_ids = []
    for key_name, variable_name, amount in controls:
        if_id = block_id("gas_if_key")
        key_id, change_id = add_key_move(blocks, if_id, key_name, variable_name, var_id(stage, variable_name), amount)
        blocks[if_id] = {
            "opcode": "control_if",
            "next": None,
            "parent": forever_id,
            "inputs": {"CONDITION": [2, key_id], "SUBSTACK": [2, change_id]},
            "fields": {},
            "shadow": False,
            "topLevel": False,
        }
        if_ids.append(if_id)
    for a, b in zip(if_ids, if_ids[1:]):
        blocks[a]["next"] = b
    blocks[event_id] = {
        "opcode": "event_whenflagclicked",
        "next": forever_id,
        "parent": None,
        "inputs": {},
        "fields": {},
        "shadow": False,
        "topLevel": True,
        "x": 48,
        "y": 460,
    }
    blocks[forever_id] = {
        "opcode": "control_forever",
        "next": None,
        "parent": event_id,
        "inputs": {"SUBSTACK": [2, if_ids[0]]},
        "fields": {},
        "shadow": False,
        "topLevel": False,
    }


def add_start_trigger(project):
    stage = next(t for t in project["targets"] if t.get("isStage"))
    target = next(t for t in project["targets"] if t["name"] == "gas station boot")
    blocks = target.setdefault("blocks", {})
    hat = block_id("gas_start_e")
    blocks[hat] = {
        "opcode": "event_whenkeypressed",
        "next": None,
        "parent": None,
        "inputs": {},
        "fields": {"KEY_OPTION": ["e", None]},
        "shadow": False,
        "topLevel": True,
        "x": 360,
        "y": 460,
    }
    cursor = hat
    for name, value in [
        ("viewed document", ""),
        ("region", "pod"),
        ("cam x", "0.2"),
        ("cam y", "-0.9"),
        ("cam z", "1.55"),
        ("cam rot x", "86"),
        ("cam rot y", "0"),
        ("cam rot z", "0"),
        ("FOV", "112"),
        ("target FOV", "112"),
    ]:
        bid = block_id("gas_start_set")
        blocks[bid] = {
            "opcode": "data_setvariableto",
            "next": None,
            "parent": cursor,
            "inputs": {"VALUE": [1, [10, value]]},
            "fields": {"VARIABLE": [name, var_id(stage, name)]},
            "shadow": False,
            "topLevel": False,
        }
        blocks[cursor]["next"] = bid
        cursor = bid
    menu = block_id("gas_start_backdrop_menu")
    switch = block_id("gas_start_backdrop")
    blocks[menu] = {
        "opcode": "looks_backdrops",
        "next": None,
        "parent": switch,
        "inputs": {},
        "fields": {"BACKDROP": ["xy-grid dark", None]},
        "shadow": True,
        "topLevel": False,
    }
    blocks[switch] = {
        "opcode": "looks_switchbackdropto",
        "next": None,
        "parent": cursor,
        "inputs": {"BACKDROP": [1, menu]},
        "fields": {},
        "shadow": False,
        "topLevel": False,
    }
    blocks[cursor]["next"] = switch
    cursor = switch
    for name, message_id in [
        ("LOAD REGION", "@V#r+Qc*lU6a=}X+wIR7"),
        ("render world", "tcmd-([+cG*sPA;y-4qj"),
    ]:
        bid = block_id("gas_start_broadcast")
        blocks[bid] = {
            "opcode": "event_broadcastandwait",
            "next": None,
            "parent": cursor,
            "inputs": {"BROADCAST_INPUT": [1, [11, name, message_id]]},
            "fields": {},
            "shadow": False,
            "topLevel": False,
        }
        blocks[cursor]["next"] = bid
        cursor = bid


def add_tap_controls(project):
    stage = next(t for t in project["targets"] if t.get("isStage"))
    target = next(t for t in project["targets"] if t["name"] == "gas station boot")
    blocks = target.setdefault("blocks", {})
    controls = [
        ("w", "cam y", "0.42"),
        ("s", "cam y", "-0.42"),
        ("a", "cam x", "-0.42"),
        ("d", "cam x", "0.42"),
        ("left arrow", "cam rot z", "-9"),
        ("right arrow", "cam rot z", "9"),
        ("up arrow", "cam rot x", "5"),
        ("down arrow", "cam rot x", "-5"),
    ]
    for index, (key_name, variable_name, amount) in enumerate(controls):
        hat = block_id("gas_tap_hat")
        change = block_id("gas_tap_change")
        render = block_id("gas_tap_render")
        blocks[hat] = {
            "opcode": "event_whenkeypressed",
            "next": change,
            "parent": None,
            "inputs": {},
            "fields": {"KEY_OPTION": [key_name, None]},
            "shadow": False,
            "topLevel": True,
            "x": 690,
            "y": 460 + index * 72,
        }
        blocks[change] = {
            "opcode": "data_changevariableby",
            "next": render,
            "parent": hat,
            "inputs": {"VALUE": [1, [4, amount]]},
            "fields": {"VARIABLE": [variable_name, var_id(stage, variable_name)]},
            "shadow": False,
            "topLevel": False,
        }
        blocks[render] = {
            "opcode": "event_broadcastandwait",
            "next": None,
            "parent": change,
            "inputs": {"BROADCAST_INPUT": [1, [11, "render world", "tcmd-([+cG*sPA;y-4qj"]]},
            "fields": {},
            "shadow": False,
            "topLevel": False,
        }


def primitive_var(stage: dict, name: str):
    return [3, [12, name, var_id(stage, name)], [4, "0"]]


def make_binary(blocks: dict, opcode: str, input1, input2, parent: str):
    bid = block_id("gas_calc")
    blocks[bid] = {
        "opcode": opcode,
        "next": None,
        "parent": parent,
        "inputs": {"NUM1": input1, "NUM2": input2},
        "fields": {},
        "shadow": False,
        "topLevel": False,
    }
    return bid


def make_compare(blocks: dict, opcode: str, input1, input2, parent: str):
    bid = block_id("gas_cmp")
    blocks[bid] = {
        "opcode": opcode,
        "next": None,
        "parent": parent,
        "inputs": {"OPERAND1": input1, "OPERAND2": input2},
        "fields": {},
        "shadow": False,
        "topLevel": False,
    }
    return bid


def switch_to_gas_frame(blocks: dict, stage: dict, parent: str):
    # gas frame = ((gas depth * lanes + gas lane) * yaws) + gas yaw + first costume
    clear_pen = add_block(blocks, "pen_clear", parent=parent)
    depth_mul = make_binary(blocks, "operator_multiply", primitive_var(stage, "gas depth"), literal_number(VIEW_LANES), parent)
    pose_add = make_binary(blocks, "operator_add", [3, depth_mul, [4, "0"]], primitive_var(stage, "gas lane"), parent)
    pose_mul = make_binary(blocks, "operator_multiply", [3, pose_add, [4, "0"]], literal_number(VIEW_YAWS), parent)
    yaw_add = make_binary(blocks, "operator_add", [3, pose_mul, [4, "0"]], primitive_var(stage, "gas yaw"), parent)
    frame_add = make_binary(blocks, "operator_add", [3, yaw_add, [4, "0"]], literal_number(VIEW_FIRST_COSTUME), parent)
    set_frame = add_block(
        blocks,
        "data_setvariableto",
        parent=clear_pen,
        inputs={"VALUE": [3, frame_add, [4, str(VIEW_FIRST_COSTUME)]]},
        fields={"VARIABLE": field_var(stage, "gas frame")},
    )
    switch = add_block(
        blocks,
        "looks_switchbackdropto",
        parent=set_frame,
        inputs={"BACKDROP": primitive_var(stage, "gas frame")},
    )
    blocks[clear_pen]["next"] = set_frame
    blocks[set_frame]["next"] = switch
    return clear_pen, switch


def clamp_stage_var(blocks: dict, stage: dict, parent: str, name: str, low: int, high: int):
    low_cmp = make_compare(blocks, "operator_lt", primitive_var(stage, name), literal_number(low), parent)
    low_set = add_block(
        blocks,
        "data_setvariableto",
        parent=parent,
        inputs={"VALUE": literal_number(low)},
        fields={"VARIABLE": field_var(stage, name)},
    )
    low_if = add_block(
        blocks,
        "control_if",
        parent=parent,
        inputs={"CONDITION": [2, low_cmp], "SUBSTACK": [2, low_set]},
    )
    blocks[low_set]["parent"] = low_if
    high_cmp = make_compare(blocks, "operator_gt", primitive_var(stage, name), literal_number(high), parent)
    high_set = add_block(
        blocks,
        "data_setvariableto",
        parent=parent,
        inputs={"VALUE": literal_number(high)},
        fields={"VARIABLE": field_var(stage, name)},
    )
    high_if = add_block(
        blocks,
        "control_if",
        parent=low_if,
        inputs={"CONDITION": [2, high_cmp], "SUBSTACK": [2, high_set]},
    )
    blocks[high_set]["parent"] = high_if
    blocks[low_if]["next"] = high_if
    return low_if, high_if


def wrap_yaw(blocks: dict, stage: dict, parent: str):
    low_cmp = make_compare(blocks, "operator_lt", primitive_var(stage, "gas yaw"), literal_number(0), parent)
    low_set = add_block(
        blocks,
        "data_setvariableto",
        parent=parent,
        inputs={"VALUE": literal_number(VIEW_YAWS - 1)},
        fields={"VARIABLE": field_var(stage, "gas yaw")},
    )
    low_if = add_block(blocks, "control_if", parent=parent, inputs={"CONDITION": [2, low_cmp], "SUBSTACK": [2, low_set]})
    blocks[low_set]["parent"] = low_if
    high_cmp = make_compare(blocks, "operator_gt", primitive_var(stage, "gas yaw"), literal_number(VIEW_YAWS - 1), parent)
    high_set = add_block(
        blocks,
        "data_setvariableto",
        parent=parent,
        inputs={"VALUE": literal_number(0)},
        fields={"VARIABLE": field_var(stage, "gas yaw")},
    )
    high_if = add_block(blocks, "control_if", parent=low_if, inputs={"CONDITION": [2, high_cmp], "SUBSTACK": [2, high_set]})
    blocks[high_set]["parent"] = high_if
    blocks[low_if]["next"] = high_if
    return low_if, high_if


def add_dynamic_camera_controller(project: dict):
    stage = next(t for t in project["targets"] if t.get("isStage"))
    for name, value in [
        ("gas active", 0),
        ("gas lane", VIEW_LANES // 2),
        ("gas depth", 0),
        ("gas yaw", 0),
        ("gas frame", VIEW_FIRST_COSTUME),
    ]:
        set_var(stage, name, value)

    blocks = stage.setdefault("blocks", {})

    # Green flag: title only.
    hat = add_block(blocks, "event_whenflagclicked", top_level=True, x=40, y=40)
    wait = add_block(blocks, "control_wait", parent=hat, inputs={"DURATION": [1, [5, "0"]]})
    clear = add_block(blocks, "pen_clear", parent=wait)
    set_active = add_block(blocks, "data_setvariableto", parent=clear, inputs={"VALUE": literal_number(0)}, fields={"VARIABLE": field_var(stage, "gas active")})
    menu = block_id("gas_title_menu")
    switch = add_block(blocks, "looks_switchbackdropto", parent=set_active, inputs={"BACKDROP": [1, menu]})
    blocks[menu] = {
        "opcode": "looks_backdrops",
        "next": None,
        "parent": switch,
        "inputs": {},
        "fields": {"BACKDROP": ["black", None]},
        "shadow": True,
        "topLevel": False,
    }
    blocks[hat]["next"] = wait
    blocks[wait]["next"] = clear
    blocks[clear]["next"] = set_active
    blocks[set_active]["next"] = switch

    # E enters the first-person view.
    ehat = add_block(blocks, "event_whenkeypressed", top_level=True, x=350, y=40, fields={"KEY_OPTION": ["e", None]})
    cursor = ehat
    for name, value in [("gas active", 1), ("gas lane", VIEW_LANES // 2), ("gas depth", 0), ("gas yaw", 0)]:
        bid = add_block(blocks, "data_setvariableto", parent=cursor, inputs={"VALUE": literal_number(value)}, fields={"VARIABLE": field_var(stage, name)})
        blocks[cursor]["next"] = bid
        cursor = bid
    first, last = switch_to_gas_frame(blocks, stage, cursor)
    blocks[cursor]["next"] = first

    key_specs = [
        ("w", "gas depth", 1, 0, VIEW_DEPTHS - 1, False),
        ("s", "gas depth", -1, 0, VIEW_DEPTHS - 1, False),
        ("a", "gas lane", -1, 0, VIEW_LANES - 1, False),
        ("d", "gas lane", 1, 0, VIEW_LANES - 1, False),
        ("left arrow", "gas yaw", -1, 0, VIEW_YAWS - 1, True),
        ("right arrow", "gas yaw", 1, 0, VIEW_YAWS - 1, True),
    ]
    for row, (key, var_name, amount, low, high, wrap) in enumerate(key_specs):
        khat = add_block(blocks, "event_whenkeypressed", top_level=True, x=40 + (row % 2) * 420, y=260 + (row // 2) * 150, fields={"KEY_OPTION": [key, None]})
        cmp_id = make_compare(blocks, "operator_equals", primitive_var(stage, "gas active"), literal_number(1), khat)
        change = add_block(
            blocks,
            "data_changevariableby",
            parent=khat,
            inputs={"VALUE": literal_number(amount)},
            fields={"VARIABLE": field_var(stage, var_name)},
        )
        if wrap:
            first_clamp, last_clamp = wrap_yaw(blocks, stage, change)
        else:
            first_clamp, last_clamp = clamp_stage_var(blocks, stage, change, var_name, low, high)
        first_switch, last_switch = switch_to_gas_frame(blocks, stage, last_clamp)
        blocks[change]["next"] = first_clamp
        blocks[last_clamp]["next"] = first_switch
        if_block = add_block(blocks, "control_if", parent=khat, inputs={"CONDITION": [2, cmp_id], "SUBSTACK": [2, change]})
        blocks[change]["parent"] = if_block
        blocks[khat]["next"] = if_block

def patch_gas_station_boot(project):
    """Keep the Mast renderer, but replace the Mast game/menu boot path."""
    broadcast_ids = {
        "reset all": "L^O5lIX4Us6[Lb|L1D+.",
        "load half-res textures": "oFk%G~:.6rX/?B_Gy[iS",
    }
    thumbnail = next(t for t in project["targets"] if t["name"] == "thumbnail")
    thumbnail["visible"] = False
    thumbnail["name"] = "gas station boot"
    thumb_blocks = thumbnail.get("blocks", {})
    for block in thumb_blocks.values():
        if isinstance(block, dict) and block.get("opcode") == "looks_show":
            block["opcode"] = "looks_hide"
    for bid, block in list(thumb_blocks.items()):
        if isinstance(block, dict) and block.get("opcode") == "event_whenflagclicked":
            cursor = bid
            while thumb_blocks.get(cursor, {}).get("next"):
                cursor = thumb_blocks[cursor]["next"]
            set_broadcast_sequence(
                thumbnail,
                cursor,
                [
                    ("reset all", broadcast_ids["reset all"]),
                    ("load half-res textures", broadcast_ids["load half-res textures"]),
                ],
            )

    main = next(t for t in project["targets"] if t["name"] == "main")
    main["name"] = "gas station controller"
    for block in main.get("blocks", {}).values():
        if not isinstance(block, dict):
            continue
        fields = block.get("fields", {})
        var_field = fields.get("VARIABLE")
        if (
            block.get("opcode") == "data_setvariableto"
            and isinstance(var_field, list)
            and var_field[0] == "region"
            and block.get("inputs", {}).get("VALUE", [None, [None, ""]])[1][1] == "start_off"
        ):
            block["inputs"]["VALUE"] = [1, [10, "pod"]]
        if (
            block.get("opcode") == "data_setvariableto"
            and isinstance(var_field, list)
            and var_field[0] == "viewed document"
        ):
            block["inputs"]["VALUE"] = [1, [10, ""]]

    literal_overrides = {
        "viewed document": "",
        "region": "pod",
        "cam x": "0",
        "cam y": "-5.4",
        "cam z": "1.55",
        "cam rot x": "82",
        "cam rot y": "0",
        "cam rot z": "0",
    }
    for target in project["targets"]:
        for block in target.get("blocks", {}).values():
            if not isinstance(block, dict) or block.get("opcode") != "data_setvariableto":
                continue
            var_field = block.get("fields", {}).get("VARIABLE")
            if not isinstance(var_field, list) or var_field[0] not in literal_overrides:
                continue
            value = block.get("inputs", {}).get("VALUE")
            if isinstance(value, list) and len(value) > 1 and isinstance(value[1], list) and value[1][0] == 10:
                block["inputs"]["VALUE"] = [1, [10, literal_overrides[var_field[0]]]]

    rename = {
        "processor": "gas station geometry",
        "obj loader": "gas station OBJ loader",
        "img loader": "gas station texture loader",
        "render debug 3d": "gas station render core",
        "TexturedFiller": "gas station triangle filler",
        "background": "gas station sky",
        "overlay": "gas station HUD",
    }
    for target in project["targets"]:
        if target["name"] in rename:
            target["name"] = rename[target["name"]]

    preserve_lists = {
        "verts",
        "tris",
        "floor tris",
        "boundaries",
        "bounding boxes",
        "tags",
        "loaded textures",
        "loaded textures metadata",
        "TI: 1 r",
        "TI: 2 g",
        "TI: 3 b",
        "TI: 4 a",
    }
    for target in project["targets"]:
        for block in target.get("blocks", {}).values():
            if not isinstance(block, dict) or block.get("opcode") != "data_deletealloflist":
                continue
            list_field = block.get("fields", {}).get("LIST")
            if isinstance(list_field, list) and list_field[0] in preserve_lists:
                block["opcode"] = "control_wait"
                block["inputs"] = {"DURATION": [1, [5, "0"]]}
                block["fields"] = {}

    stage = next(t for t in project["targets"] if t.get("isStage"))
    for name, value in {
        "viewed document": "",
        "cam x": 0,
        "cam y": -5.4,
        "cam z": 1.55,
        "cam rot x": 70,
        "cam rot y": 0,
        "cam rot z": 0,
        "target FOV": 112,
        "FOV": 112,
    }.items():
        set_var(stage, name, value)


def hide_all_runtime_sprites(project):
    for target in project["targets"]:
        if not target.get("isStage"):
            target["visible"] = False


def main():
    if not BASE_SB3.exists():
        raise SystemExit(f"Missing base renderer: {BASE_SB3}")
    OUT_SB3.parent.mkdir(parents=True, exist_ok=True)
    mesh = build_mesh()
    texture = make_texture()
    rr, gg, bb, aa = texture_channels(texture)
    obj_lines = make_obj(mesh)
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        with zipfile.ZipFile(BASE_SB3) as zin:
            zin.extractall(td_path)
        project_path = td_path / "project.json"
        project = json.loads(project_path.read_text())
        stage = next(t for t in project["targets"] if t["isStage"])
        obj_loader = next(t for t in project["targets"] if t["name"] == "obj loader")
        set_list(stage, "verts", mesh.verts)
        set_list(stage, "tris", mesh.tris)
        set_list(stage, "verts projected", [])
        set_list(stage, "verts cam space", [])
        set_list(stage, "floor tris", mesh.floor_tris)
        set_list(stage, "boundaries", mesh.boundaries)
        set_list(stage, "tags", mesh.tags)
        set_list(stage, "loaded textures metadata", ["region_pod", 0, 256, 256])
        set_list(stage, "loaded textures", texture)
        set_list(stage, "TI: 1 r", rr)
        set_list(stage, "TI: 2 g", gg)
        set_list(stage, "TI: 3 b", bb)
        set_list(stage, "TI: 4 a", aa)
        set_list(stage, "verts extra data", [False, "", ""] * (len(mesh.verts) // 3))
        set_list(stage, "game states", ["front door open", "side door open", "power flicker", "pump hum", "register note"])
        set_list(stage, "game states values", ["0", "0", "0", "1", "0"])
        set_list(stage, "bounding boxes", ["pod", "1", -3.8, -4.2, -0.05, 3.8, 2.4, 2.6, 0, 0, 0, 0, 0, len(mesh.floor_tris), 0, len(mesh.verts) // 3])
        set_list(obj_loader, "WORLD.obj", obj_lines)
        set_var(stage, "region", "pod")
        set_var(stage, "DISPLAY: Resolution", 2)
        set_var(stage, "target FOV", 118)
        set_var(stage, "FOV", 118)
        set_var(stage, "zclip", 0.05)
        textured = next(t for t in project["targets"] if t["name"] == "TexturedFiller")
        set_var(textured, "last resolution", 2)
        set_list(textured, "depth", [0] * 43200)
        set_list(textured, "time", [0] * 43200)
        replace_sky_assets(project, td_path)
        add_interactive_backdrops(project, td_path, mesh)
        patch_gas_station_boot(project)
        disable_inherited_runtime_hats(project)
        hide_all_runtime_sprites(project)
        add_dynamic_camera_controller(project)
        project.setdefault("meta", {})["agent"] = "ScratchCodex Mast-class gas station renderer builder"
        project.setdefault("meta", {})["title"] = PROJECT_NAME
        project.setdefault("meta", {})["midnightServiceRenderer"] = {
            "features": [
                "OBJ/world loader",
                "region geometry lists",
                "256x256 packed texture list",
                "UV triangle filler",
                "depth/time buffer",
                "floor tris",
                "tags",
                "boundaries",
                "bounding boxes and collision systems inherited from base",
            ],
            "verts": len(mesh.verts) // 3,
            "tris": len(mesh.tris) // 14,
            "floorTris": len(mesh.floor_tris) // 14,
            "textureTexels": len(texture),
            "displayResolution": 2,
            "fov": 118,
            "zclip": 0.05,
        }
        project_path.write_text(json.dumps(project, separators=(",", ":")))
        if OUT_SB3.exists():
            OUT_SB3.unlink()
        with zipfile.ZipFile(OUT_SB3, "w", zipfile.ZIP_DEFLATED) as zout:
            for path in td_path.rglob("*"):
                if path.is_file():
                    zout.write(path, path.relative_to(td_path))
    print(json.dumps({"success": True, "output": str(OUT_SB3), "verts": len(mesh.verts) // 3, "tris": len(mesh.tris) // 14, "texture": len(texture)}))


if __name__ == "__main__":
    main()
