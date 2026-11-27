#!/usr/bin/env python3
"""Build a render-only Scratch project from the original The Mast project."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import zipfile
from pathlib import Path


DEFAULT_SOURCE = Path(
    "/Users/derek/Library/Application Support/ScratchCodex/Projects/The Mast [3D].sb3"
)
DEFAULT_OUTPUT = Path("dist/the-mast-render-only-gas-station.sb3")

KEEP_TARGETS = {
    "Stage",
    "main",
    "processor",
    "obj loader",
    "img loader",
    "TextImage",
    "TexturedFiller",
    "background",
}

CAMERA_COSTUME = """<svg xmlns="http://www.w3.org/2000/svg" width="2" height="2" viewBox="0 0 2 2"><rect width="2" height="2" fill="#000" fill-opacity="0"/></svg>"""


def obj_vertex(point):
    """Convert world x/y/z to the OBJ axes expected by The Mast loader."""
    x, y, z = point
    return f"v {x:.4f} {z:.4f} {-y:.4f}"


def obj_normal(normal):
    nx, ny, nz = normal
    return f"vn {nx} {nz} {-ny}"


MATERIAL_CELLS = {
    "mat_ground": (0, 0),
    "mat_road": (1, 0),
    "mat_wall": (2, 0),
    "mat_house": (3, 0),
    "mat_roof": (4, 0),
    "mat_canopy": (5, 0),
    "mat_metal": (6, 0),
    "mat_pump": (7, 0),
    "mat_window": (0, 1),
    "mat_light": (1, 1),
}


def material_uv(material):
    cell = MATERIAL_CELLS.get(material, (2, 0))
    return ((cell[0] + 0.5) / 8, (cell[1] + 0.5) / 8)


def num(value):
    return [1, [4, str(value)]]


def text(value):
    return [1, [10, str(value)]]


def var_ref(name, var_id, fallback="0"):
    return [3, [12, name, var_id], [10, str(fallback)]]


class BlockBuilder:
    def __init__(self, stage_vars: dict[str, str], local_vars: dict[str, str], local_lists=None):
        self.stage_vars = stage_vars
        self.local_vars = local_vars
        self.local_lists = local_lists or {}
        self.blocks = {}
        self.sequence_tails = {}
        self.i = 0

    def new_id(self) -> str:
        self.i += 1
        return f"fly_{self.i:04d}"

    def add(self, opcode, *, parent=None, next_id=None, inputs=None, fields=None, top_level=False, x=None, y=None):
        block_id = self.new_id()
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
            block["x"] = x or 0
            block["y"] = y or 0
        self.blocks[block_id] = block
        return block_id

    def stage_field(self, name):
        return [name, self.stage_vars[name]]

    def local_field(self, name):
        return [name, self.local_vars[name]]

    def stage_var(self, name, fallback="0"):
        return var_ref(name, self.stage_vars[name], fallback)

    def local_var(self, name, fallback="0"):
        return var_ref(name, self.local_vars[name], fallback)

    def tail(self, block_id):
        return self.sequence_tails.get(block_id, block_id)

    def multiply(self, parent, left, right):
        block_id = self.add(
            "operator_multiply",
            parent=parent,
            inputs={"NUM1": left, "NUM2": right},
        )
        return [3, block_id, [4, "1"]]

    def add_expr(self, parent, left, right):
        block_id = self.add("operator_add", parent=parent, inputs={"NUM1": left, "NUM2": right})
        return [3, block_id, [4, "0"]]

    def subtract_expr(self, parent, left, right):
        block_id = self.add("operator_subtract", parent=parent, inputs={"NUM1": left, "NUM2": right})
        return [3, block_id, [4, "0"]]

    def trig(self, parent, op, angle):
        block_id = self.add(
            "operator_mathop",
            parent=parent,
            inputs={"NUM": angle},
            fields={"OPERATOR": [op, None]},
        )
        return [3, block_id, [4, "0"]]

    def key_pressed(self, parent, key_name):
        block_id = self.add("sensing_keypressed", parent=parent, inputs={"KEY_OPTION": text(key_name)})
        return [2, block_id]

    def less_than(self, parent, left, right):
        block_id = self.add("operator_lt", parent=parent, inputs={"OPERAND1": left, "OPERAND2": right})
        return [2, block_id]

    def greater_than(self, parent, left, right):
        block_id = self.add("operator_gt", parent=parent, inputs={"OPERAND1": left, "OPERAND2": right})
        return [2, block_id]

    def equals(self, parent, left, right):
        block_id = self.add("operator_equals", parent=parent, inputs={"OPERAND1": left, "OPERAND2": right})
        return [2, block_id]

    def and_expr(self, parent, left, right):
        block_id = self.add("operator_and", parent=parent, inputs={"OPERAND1": left, "OPERAND2": right})
        return [2, block_id]

    def list_item(self, parent, list_name, index=None):
        list_id = self.local_lists[list_name]
        block_id = self.add(
            "data_itemoflist",
            parent=parent,
            inputs={"INDEX": index or self.local_var("collider i", "1")},
            fields={"LIST": [list_name, list_id]},
        )
        return [3, block_id, [10, ""]]

    def set_var(self, parent, name, value):
        scope = self.stage_field(name) if name in self.stage_vars else self.local_field(name)
        return self.add("data_setvariableto", parent=parent, inputs={"VALUE": value}, fields={"VARIABLE": scope})

    def change_stage_var(self, parent, name, value):
        return self.add(
            "data_changevariableby",
            parent=parent,
            inputs={"VALUE": value},
            fields={"VARIABLE": self.stage_field(name)},
        )

    def change_local_var(self, parent, name, value):
        return self.add(
            "data_changevariableby",
            parent=parent,
            inputs={"VALUE": value},
            fields={"VARIABLE": self.local_field(name)},
        )

    def step_expr(self, parent, multiplier=1):
        step = self.multiply(parent, self.stage_var("dt"), self.local_var("fly speed", "4"))
        if multiplier == 1:
            return step
        return self.multiply(parent, step, num(multiplier))

    def look_expr(self, parent, multiplier=1):
        step = self.multiply(parent, self.stage_var("dt"), self.local_var("fly look speed", "70"))
        if multiplier == 1:
            return step
        return self.multiply(parent, step, num(multiplier))

    def yaw_expr(self, parent, offset=0):
        base = self.stage_var("cam rot z")
        if offset == 0:
            return base
        if offset > 0:
            return self.add_expr(parent, base, num(offset))
        return self.subtract_expr(parent, base, num(abs(offset)))

    def planar_delta(self, parent, axis, yaw_offset, direction):
        angle = self.yaw_expr(parent, yaw_offset)
        trig = self.trig(parent, "sin" if axis == "x" else "cos", angle)
        return self.multiply(parent, trig, self.step_expr(parent, direction))

    def make_if(self, parent, condition, action_builders):
        if_id = self.add("control_if", parent=parent, inputs={"CONDITION": condition})
        first = None
        prev = None
        for make_action in action_builders:
            action = make_action(self.tail(prev) if prev else if_id)
            if first is None:
                first = action
            if prev:
                prev_tail = self.tail(prev)
                self.blocks[prev_tail]["next"] = action
                self.blocks[action]["parent"] = prev_tail
            prev = action
        if first:
            self.blocks[if_id]["inputs"]["SUBSTACK"] = [2, first]
            self.blocks[first]["parent"] = if_id
        return if_id

    def make_if_else(self, parent, condition, true_builders, false_builders):
        if_id = self.add("control_if_else", parent=parent, inputs={"CONDITION": condition})
        true_first = self.chain_substack(if_id, true_builders)
        false_first = self.chain_substack(if_id, false_builders)
        if true_first:
            self.blocks[if_id]["inputs"]["SUBSTACK"] = [2, true_first]
            self.blocks[true_first]["parent"] = if_id
        if false_first:
            self.blocks[if_id]["inputs"]["SUBSTACK2"] = [2, false_first]
            self.blocks[false_first]["parent"] = if_id
        return if_id

    def make_repeat(self, parent, times, action_builders):
        repeat_id = self.add("control_repeat", parent=parent, inputs={"TIMES": num(times)})
        first = self.chain_substack(repeat_id, action_builders)
        if first:
            self.blocks[repeat_id]["inputs"]["SUBSTACK"] = [2, first]
            self.blocks[first]["parent"] = repeat_id
        return repeat_id

    def chain_substack(self, parent, action_builders):
        first = None
        prev = None
        for make_action in action_builders:
            action = make_action(self.tail(prev) if prev else parent)
            if first is None:
                first = action
            if prev:
                prev_tail = self.tail(prev)
                self.blocks[prev_tail]["next"] = action
                self.blocks[action]["parent"] = prev_tail
            prev = action
        return first

    def chain_sequence(self, parent, action_builders):
        first = None
        prev = None
        for make_action in action_builders:
            action = make_action(self.tail(prev) if prev else parent)
            if first is None:
                first = action
            if prev:
                prev_tail = self.tail(prev)
                self.blocks[prev_tail]["next"] = action
                self.blocks[action]["parent"] = prev_tail
            prev = action
        if first and prev:
            self.sequence_tails[first] = self.tail(prev)
        return first

    def movement_if(self, parent, key_name, yaw_offset, direction):
        return self.make_if(
            parent,
            self.key_pressed(parent, key_name),
            [
                lambda p: self.change_stage_var(p, "cam x", self.planar_delta(p, "x", yaw_offset, direction)),
                lambda p: self.change_stage_var(p, "cam y", self.planar_delta(p, "y", yaw_offset, direction)),
            ],
        )

    def vertical_if(self, parent, key_name, direction):
        return self.make_if(
            parent,
            self.key_pressed(parent, key_name),
            [lambda p: self.change_stage_var(p, "cam z", self.step_expr(p, direction))],
        )

    def rotate_if(self, parent, key_name, var_name, direction):
        return self.make_if(
            parent,
            self.key_pressed(parent, key_name),
            [lambda p: self.change_stage_var(p, var_name, self.look_expr(p, direction))],
        )

    def pitch_clamp_if(self, parent, low=True):
        if low:
            cond = self.less_than(parent, self.stage_var("cam rot x", "70"), num(15))
            action = lambda p: self.set_var(p, "cam rot x", num(15))
        else:
            cond = self.greater_than(parent, self.stage_var("cam rot x", "70"), num(165))
            action = lambda p: self.set_var(p, "cam rot x", num(165))
        return self.make_if(parent, cond, [action])

    def build(self):
        init_hat = self.add(
            "event_whenbroadcastreceived",
            fields={"BROADCAST_OPTION": ["! initalise", "Ii,lolD.?=BH;LQMNy?j"]},
            top_level=True,
            x=40,
            y=40,
        )
        init_actions = [
            lambda p: self.add("looks_hide", parent=p),
            lambda p: self.set_var(p, "cam mode", text("walk")),
            lambda p: self.set_var(p, "fly speed", num(4.2)),
            lambda p: self.set_var(p, "fly look speed", num(82)),
            lambda p: self.set_var(p, "g lock", num(0)),
            lambda p: self.set_var(p, "cam x", num(0)),
            lambda p: self.set_var(p, "cam y", num(-8)),
            lambda p: self.set_var(p, "cam z", num(1.65)),
            lambda p: self.set_var(p, "cam rot x", num(72)),
            lambda p: self.set_var(p, "cam rot z", num(0)),
        ]
        self.chain(init_hat, init_actions)
        move_hat = self.add(
            "event_whenbroadcastreceived",
            fields={"BROADCAST_OPTION": ["movement", "QdE_dDSr9oKcevhF#?E]"]},
            top_level=True,
            x=360,
            y=40,
        )
        self.chain(
            move_hat,
            [
                lambda p: self.tick_god_toggle(p),
                lambda p: self.update_rotation(p),
                lambda p: self.build_motion_vector(p),
                lambda p: self.apply_motion(p),
            ],
        )
        return self.blocks

    def is_god(self, parent):
        return self.equals(parent, self.stage_var("cam mode"), text("god"))

    def tick_god_toggle(self, parent):
        return self.make_if(
            parent,
            self.greater_than(parent, self.local_var("g lock", "0"), num(0)),
            [lambda p: self.change_local_var(p, "g lock", num(-1))],
        )

    def update_rotation(self, parent):
        return self.chain_sequence(
            parent,
            [
                lambda p: self.make_if_else(
                    p,
                    self.and_expr(
                        p,
                        self.key_pressed(p, "g"),
                        self.equals(p, self.local_var("g lock", "0"), num(0)),
                    ),
                    [
                lambda q: self.make_if_else(
                    q,
                    self.is_god(q),
                    [lambda r: self.set_var(r, "cam mode", text("walk"))],
                    [lambda r: self.set_var(r, "cam mode", text("god"))],
                ),
                lambda q: self.set_var(q, "g lock", num(14)),
            ],
                    [],
                ),
                lambda p: self.rotate_if(p, "left arrow", "cam rot z", -1),
                lambda p: self.rotate_if(p, "right arrow", "cam rot z", 1),
                lambda p: self.rotate_if(p, "up arrow", "cam rot x", 1),
                lambda p: self.rotate_if(p, "down arrow", "cam rot x", -1),
                lambda p: self.pitch_clamp_if(p, low=True),
                lambda p: self.pitch_clamp_if(p, low=False),
            ],
        )

    def build_motion_vector(self, parent):
        return self.make_if_else(
            parent,
            self.is_god(parent),
            [
                lambda p: self.set_var(p, "move speed", self.multiply(p, self.stage_var("dt"), num(7.5))),
            ],
            [
                lambda p: self.set_var(p, "move speed", self.multiply(p, self.stage_var("dt"), num(3.5))),
                lambda p: self.set_var(p, "cam z", num(1.65)),
            ],
        )

    def motion_delta(self, parent, axis, yaw_offset, direction):
        angle = self.yaw_expr(parent, yaw_offset)
        trig = self.trig(parent, "sin" if axis == "x" else "cos", angle)
        return self.multiply(parent, trig, self.multiply(parent, self.local_var("move speed", "0"), num(direction)))

    def add_move_key(self, parent, key_name, yaw_offset, direction):
        return self.make_if(
            parent,
            self.key_pressed(parent, key_name),
            [
                lambda p: self.change_local_var(p, "dx", self.motion_delta(p, "x", yaw_offset, direction)),
                lambda p: self.change_local_var(p, "dy", self.motion_delta(p, "y", yaw_offset, direction)),
            ],
        )

    def apply_motion(self, parent):
        return self.make_if_else(
            parent,
            self.is_god(parent),
            [
                lambda p: self.apply_god_motion(p),
            ],
            [
                lambda p: self.apply_walk_motion(p),
            ],
        )

    def apply_god_motion(self, parent):
        return self.chain_sequence(
            parent,
            [
                lambda p: self.set_var(p, "dx", num(0)),
                lambda p: self.set_var(p, "dy", num(0)),
                lambda p: self.add_move_key(p, "w", 0, 1),
                lambda p: self.add_move_key(p, "s", 0, -1),
                lambda p: self.add_move_key(p, "a", -90, 1),
                lambda p: self.add_move_key(p, "d", 90, 1),
                lambda p: self.change_stage_var(p, "cam x", self.local_var("dx", "0")),
                lambda p: self.change_stage_var(p, "cam y", self.local_var("dy", "0")),
                lambda p: self.make_if(p, self.key_pressed(p, "space"), [lambda q: self.change_stage_var(q, "cam z", self.local_var("move speed", "0"))]),
                lambda p: self.make_if(p, self.key_pressed(p, "e"), [lambda q: self.change_stage_var(q, "cam z", self.local_var("move speed", "0"))]),
                lambda p: self.make_if(p, self.key_pressed(p, "shift"), [lambda q: self.change_stage_var(q, "cam z", self.multiply(q, self.local_var("move speed", "0"), num(-1)))]),
                lambda p: self.make_if(p, self.key_pressed(p, "q"), [lambda q: self.change_stage_var(q, "cam z", self.multiply(q, self.local_var("move speed", "0"), num(-1)))]),
            ],
        )

    def apply_walk_motion(self, parent):
        return self.chain_sequence(
            parent,
            [
                lambda p: self.set_var(p, "dx", num(0)),
                lambda p: self.set_var(p, "dy", num(0)),
                lambda p: self.add_move_key(p, "w", 0, 1),
                lambda p: self.add_move_key(p, "s", 0, -1),
                lambda p: self.add_move_key(p, "a", -90, 1),
                lambda p: self.add_move_key(p, "d", 90, 1),
                lambda p: self.set_var(p, "next x", self.add_expr(p, self.stage_var("cam x"), self.local_var("dx", "0"))),
                lambda p: self.set_var(p, "next y", self.stage_var("cam y")),
                lambda p: self.collision_test(p),
                lambda p: self.make_if(p, self.equals(p, self.local_var("blocked", "0"), num(0)), [lambda q: self.set_var(q, "cam x", self.local_var("next x", "0"))]),
                lambda p: self.set_var(p, "next x", self.stage_var("cam x")),
                lambda p: self.set_var(p, "next y", self.add_expr(p, self.stage_var("cam y"), self.local_var("dy", "0"))),
                lambda p: self.collision_test(p),
                lambda p: self.make_if(p, self.equals(p, self.local_var("blocked", "0"), num(0)), [lambda q: self.set_var(q, "cam y", self.local_var("next y", "0"))]),
            ],
        )

    def collision_test(self, parent):
        first = self.set_var(parent, "blocked", num(0))
        second = self.set_var(first, "collider i", num(1))
        self.blocks[first]["next"] = second
        self.blocks[second]["parent"] = first
        repeat = self.make_repeat(
            second,
            7,
            [
                lambda q: self.make_if(
                    q,
                    self.collider_hit(q),
                    [lambda r: self.set_var(r, "blocked", num(1))],
                ),
                lambda q: self.change_local_var(q, "collider i", num(1)),
            ],
        )
        self.blocks[second]["next"] = repeat
        self.blocks[repeat]["parent"] = second
        self.sequence_tails[first] = repeat
        return first

    def collider_hit(self, parent):
        margin = 0.35
        x_gt = self.greater_than(parent, self.local_var("next x"), self.subtract_expr(parent, self.list_item(parent, "collider x1"), num(margin)))
        x_lt = self.less_than(parent, self.local_var("next x"), self.add_expr(parent, self.list_item(parent, "collider x2"), num(margin)))
        y_gt = self.greater_than(parent, self.local_var("next y"), self.subtract_expr(parent, self.list_item(parent, "collider y1"), num(margin)))
        y_lt = self.less_than(parent, self.local_var("next y"), self.add_expr(parent, self.list_item(parent, "collider y2"), num(margin)))
        return self.and_expr(parent, self.and_expr(parent, x_gt, x_lt), self.and_expr(parent, y_gt, y_lt))

    def chain(self, hat, action_builders):
        prev = hat
        for make_action in action_builders:
            prev_tail = self.tail(prev)
            action = make_action(prev_tail)
            self.blocks[prev_tail]["next"] = action
            self.blocks[action]["parent"] = prev_tail
            prev = action


def cube(lines, x1, x2, y1, y2, z1, z2, material, vertices, normals, uvs):
    v0 = len(vertices) + 1
    pts = [
        (x1, y1, z1),
        (x2, y1, z1),
        (x2, y2, z1),
        (x1, y2, z1),
        (x1, y1, z2),
        (x2, y1, z2),
        (x2, y2, z2),
        (x1, y2, z2),
    ]
    vertices.extend(pts)
    faces = [
        ((1, 2, 3, 4), (0, 0, -1)),
        ((5, 8, 7, 6), (0, 0, 1)),
        ((1, 5, 6, 2), (0, -1, 0)),
        ((2, 6, 7, 3), (1, 0, 0)),
        ((3, 7, 8, 4), (0, 1, 0)),
        ((4, 8, 5, 1), (-1, 0, 0)),
    ]
    for p in pts:
        lines.append(obj_vertex(p))
    first_normal = len(normals) + 1
    for _, normal in faces:
        normals.append(normal)
        lines.append(obj_normal(normal))
    t0 = len(uvs) + 1
    uv = material_uv(material)
    uvs.append(uv)
    lines.append(f"vt {uv[0]:.4f} {uv[1]:.4f}")
    lines.append("s 0")
    lines.append("usemtl region_gas_station")
    for normal_offset, (idx, _) in enumerate(faces):
        n = first_normal + normal_offset
        a, b, c, d = [v0 + i - 1 for i in idx]
        lines.append(f"f {a}/{t0}/{n} {b}/{t0}/{n} {c}/{t0}/{n}")
        lines.append(f"f {a}/{t0}/{n} {c}/{t0}/{n} {d}/{t0}/{n}")


def plane(lines, x1, x2, y1, y2, z, material, vertices, normals, uvs):
    v0 = len(vertices) + 1
    pts = [(x1, y1, z), (x2, y1, z), (x2, y2, z), (x1, y2, z)]
    vertices.extend(pts)
    for p in pts:
        lines.append(obj_vertex(p))
    normals.append((0, 0, 1))
    n = len(normals)
    lines.append(obj_normal((0, 0, 1)))
    t0 = len(uvs) + 1
    uv = material_uv(material)
    uvs.append(uv)
    lines.append(f"vt {uv[0]:.4f} {uv[1]:.4f}")
    lines.append("s 0")
    lines.append("usemtl region_gas_station")
    lines.append(f"f {v0}/{t0}/{n} {v0+1}/{t0}/{n} {v0+2}/{t0}/{n}")
    lines.append(f"f {v0}/{t0}/{n} {v0+2}/{t0}/{n} {v0+3}/{t0}/{n}")


def build_gas_station_obj():
    lines = ["# Render-only gas station starter scene", "mtllib WORLD3.mtl", "o gas_station,VZ"]
    vertices = []
    normals = []
    uvs = []

    plane(lines, -28, 28, -28, 34, 0, "mat_ground", vertices, normals, uvs)
    cube(lines, -26, 26, 2.8, 8.4, 0.01, 0.05, "mat_road", vertices, normals, uvs)
    cube(lines, 4, 15, 10, 19, 0, 3.6, "mat_wall", vertices, normals, uvs)
    cube(lines, 3, 16, 0, 10, 3.2, 4.15, "mat_canopy", vertices, normals, uvs)
    for x in [4.5, 14.5]:
        for y in [1.2, 8.7]:
            cube(lines, x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0, 3.35, "mat_metal", vertices, normals, uvs)
    cube(lines, 6.1, 7.2, 3.2, 4.4, 0, 1.35, "mat_pump", vertices, normals, uvs)
    cube(lines, 11.6, 12.7, 3.2, 4.4, 0, 1.35, "mat_pump", vertices, normals, uvs)
    cube(lines, 4.2, 14.8, 9.85, 10.08, 1.1, 2.4, "mat_light", vertices, normals, uvs)
    cube(lines, 6.2, 8.8, 9.75, 10.14, 0.05, 2.7, "mat_window", vertices, normals, uvs)
    cube(lines, -13, -5, 8, 17, 0, 3.2, "mat_house", vertices, normals, uvs)
    cube(lines, -13.5, -4.5, 7.4, 17.6, 3.2, 3.75, "mat_roof", vertices, normals, uvs)
    cube(lines, -10.8, -8.2, 7.8, 8.18, 0.05, 2.35, "mat_window", vertices, normals, uvs)
    for x, y in [(-18, 3), (-16.5, 13), (19, 7), (21, 20)]:
        cube(lines, x - 0.25, x + 0.25, y - 0.25, y + 0.25, 0, 4.6, "mat_metal", vertices, normals, uvs)
        cube(lines, x - 0.75, x + 0.75, y - 0.75, y + 0.75, 4.45, 4.95, "mat_light", vertices, normals, uvs)

    lines.append("o gas_station,FL")
    plane(lines, -28, 28, -28, 34, 0, "mat_ground", vertices, normals, uvs)
    return lines


def rgb(r, g, b):
    r = max(0, min(255, int(r)))
    g = max(0, min(255, int(g)))
    b = max(0, min(255, int(b)))
    return r * 65536 + g * 256 + b


def material_pixel(name, x, y):
    grain = ((x * 17 + y * 31) % 19) - 9
    stripe = 18 if x % 16 in (0, 1) or y % 16 in (0, 1) else 0
    if name == "region_gas_station":
        palette = {
            (0, 0): (70, 82, 70),
            (1, 0): (42, 45, 50),
            (2, 0): (190, 166, 118),
            (3, 0): (132, 84, 52),
            (4, 0): (84, 55, 64),
            (5, 0): (214, 58, 48),
            (6, 0): (112, 126, 132),
            (7, 0): (56, 148, 166),
            (0, 1): (70, 156, 190),
            (1, 1): (240, 214, 112),
        }
        return rgb(*palette.get((x, y), (190, 190, 190)))
    if name == "mat_ground":
        return rgb(44 + grain, 53 + grain, 47 + grain)
    if name == "mat_road":
        lane = 95 if 28 <= x <= 35 else 0
        return rgb(30 + lane + grain, 33 + lane + grain, 38 + lane + grain)
    if name == "mat_wall":
        return rgb(178 + grain + stripe, 161 + grain + stripe, 124 + grain)
    if name == "mat_house":
        return rgb(118 + grain, 74 + grain // 2, 47 + stripe)
    if name == "mat_roof":
        return rgb(80 + grain, 54 + grain, 63 + stripe)
    if name == "mat_canopy":
        band = 55 if y < 18 else 0
        return rgb(185 + band + grain, 36 + grain, 38 + grain)
    if name == "mat_metal":
        return rgb(92 + stripe + grain, 105 + stripe + grain, 112 + stripe + grain)
    if name == "mat_pump":
        accent = 80 if x < 16 or x > 47 else 0
        return rgb(55 + accent + grain, 123 + grain, 138 + grain)
    if name == "mat_window":
        glow = 45 if (x + y) % 13 < 5 else 0
        return rgb(38 + glow, 103 + glow, 135 + glow)
    if name == "mat_light":
        falloff = max(0, 48 - int(math.hypot(x - 32, y - 32)))
        return rgb(205 + falloff, 178 + falloff, 88 + falloff // 2)
    return rgb(128 + grain, 128 + grain, 128 + grain)


def build_material_packets():
    names = ["region_gas_station"]
    metadata = []
    pixels = []
    for name in names:
        metadata.extend([name, len(pixels), 8, 8])
        for y in range(8):
            for x in range(8):
                pixels.append(material_pixel(name, x, y))
    return metadata, pixels


def replace_literal(value):
    if isinstance(value, list):
        if len(value) >= 2 and value[0] == 10:
            if value[1] in {"pod", "start_off"}:
                value[1] = "gas_station"
        else:
            for item in value:
                replace_literal(item)
    elif isinstance(value, dict):
        for item in value.values():
            replace_literal(item)


def stage_var_ids(stage):
    return {value[0]: var_id for var_id, value in stage.get("variables", {}).items()}


def make_fly_target(stage):
    stage_vars = stage_var_ids(stage)
    local_vars = {
        "fly speed": "fly_speed_var",
        "fly look speed": "fly_look_speed_var",
        "g lock": "god_toggle_lock_var",
        "move speed": "move_speed_var",
        "dx": "move_dx_var",
        "dy": "move_dy_var",
        "next x": "next_x_var",
        "next y": "next_y_var",
        "blocked": "collision_blocked_var",
        "collider i": "collider_i_var",
    }
    local_lists = {
        "collider x1": "collider_x1_list",
        "collider x2": "collider_x2_list",
        "collider y1": "collider_y1_list",
        "collider y2": "collider_y2_list",
    }
    collider_rects = [
        (4, 15, 10, 19),
        (-13, -5, 8, 17),
        (5.7, 7.6, 2.8, 4.8),
        (11.2, 13.1, 2.8, 4.8),
        (4.0, 5.0, 0.7, 1.7),
        (14.0, 15.0, 0.7, 1.7),
        (-18.9, -17.1, 2.1, 3.9),
    ]
    builder = BlockBuilder(stage_vars, local_vars, local_lists)
    costume_asset = hashlib.md5(CAMERA_COSTUME.encode("utf-8")).hexdigest()
    return {
        "isStage": False,
        "name": "fly camera",
        "variables": {
            local_vars["fly speed"]: ["fly speed", 4.2],
            local_vars["fly look speed"]: ["fly look speed", 82],
            local_vars["g lock"]: ["g lock", 0],
            local_vars["move speed"]: ["move speed", 0],
            local_vars["dx"]: ["dx", 0],
            local_vars["dy"]: ["dy", 0],
            local_vars["next x"]: ["next x", 0],
            local_vars["next y"]: ["next y", 0],
            local_vars["blocked"]: ["blocked", 0],
            local_vars["collider i"]: ["collider i", 1],
        },
        "lists": {
            local_lists["collider x1"]: ["collider x1", [rect[0] for rect in collider_rects]],
            local_lists["collider x2"]: ["collider x2", [rect[1] for rect in collider_rects]],
            local_lists["collider y1"]: ["collider y1", [rect[2] for rect in collider_rects]],
            local_lists["collider y2"]: ["collider y2", [rect[3] for rect in collider_rects]],
        },
        "broadcasts": {},
        "blocks": builder.build(),
        "comments": {},
        "currentCostume": 0,
        "costumes": [
            {
                "name": "blank",
                "bitmapResolution": 1,
                "dataFormat": "svg",
                "assetId": costume_asset,
                "md5ext": f"{costume_asset}.svg",
                "rotationCenterX": 1,
                "rotationCenterY": 1,
            }
        ],
        "sounds": [],
        "volume": 0,
        "layerOrder": 1,
        "visible": False,
        "x": 0,
        "y": 0,
        "size": 100,
        "direction": 90,
        "draggable": False,
        "rotationStyle": "all around",
    }, costume_asset


def make_material_target(stage, metadata, pixels, costume_asset):
    stage_lists = {value[0]: list_id for list_id, value in stage.get("lists", {}).items()}
    local_var_id = "material_copy_i"
    local_meta_id = "material_seed_metadata"
    local_pixels_id = "material_seed_pixels"
    blocks = {}
    counter = 0

    def new_id():
        nonlocal counter
        counter += 1
        return f"mat_{counter:04d}"

    def add(opcode, *, parent=None, next_id=None, inputs=None, fields=None, top_level=False, x=0, y=0):
        block_id = new_id()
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
            block["x"] = x
            block["y"] = y
        blocks[block_id] = block
        return block_id

    def chain(parent, makers):
        prev = parent
        first = None
        for maker in makers:
            block_id = maker(prev)
            if first is None:
                first = block_id
            blocks[prev]["next"] = block_id
            blocks[block_id]["parent"] = prev
            prev = block_id
        return first, prev

    def set_i(parent, value):
        return add(
            "data_setvariableto",
            parent=parent,
            inputs={"VALUE": num(value)},
            fields={"VARIABLE": ["i", local_var_id]},
        )

    def change_i(parent):
        return add(
            "data_changevariableby",
            parent=parent,
            inputs={"VALUE": num(1)},
            fields={"VARIABLE": ["i", local_var_id]},
        )

    def copy_item(parent, source_name, source_id, target_name):
        item = add(
            "data_itemoflist",
            parent=parent,
            inputs={"INDEX": var_ref("i", local_var_id)},
            fields={"LIST": [source_name, source_id]},
        )
        return add(
            "data_addtolist",
            parent=parent,
            inputs={"ITEM": [3, item, [10, ""]]},
            fields={"LIST": [target_name, stage_lists[target_name]]},
        )

    def repeat_copy(parent, times, source_name, source_id, target_name):
        repeat_id = add("control_repeat", parent=parent, inputs={"TIMES": num(times)})
        body_first, _ = chain(
            repeat_id,
            [
                lambda p: copy_item(p, source_name, source_id, target_name),
                lambda p: change_i(p),
            ],
        )
        blocks[repeat_id]["inputs"]["SUBSTACK"] = [2, body_first]
        blocks[body_first]["parent"] = repeat_id
        return repeat_id

    hat = add(
        "event_whenbroadcastreceived",
        fields={"BROADCAST_OPTION": ["decompress textures for current region", "Ff-}I:tHAV-;IR!a-5tb"]},
        top_level=True,
        x=40,
        y=40,
    )
    chain(
        hat,
        [
            lambda p: add("looks_hide", parent=p),
            lambda p: add("data_deletealloflist", parent=p, fields={"LIST": ["loaded textures metadata", stage_lists["loaded textures metadata"]]}),
            lambda p: add("data_deletealloflist", parent=p, fields={"LIST": ["loaded textures", stage_lists["loaded textures"]]}),
            lambda p: set_i(p, 1),
            lambda p: repeat_copy(p, len(metadata), "texture metadata seed", local_meta_id, "loaded textures metadata"),
            lambda p: set_i(p, 1),
            lambda p: repeat_copy(p, len(pixels), "texture pixels seed", local_pixels_id, "loaded textures"),
        ],
    )
    return {
        "isStage": False,
        "name": "material packets",
        "variables": {local_var_id: ["i", 1]},
        "lists": {
            local_meta_id: ["texture metadata seed", metadata],
            local_pixels_id: ["texture pixels seed", pixels],
        },
        "broadcasts": {},
        "blocks": blocks,
        "comments": {},
        "currentCostume": 0,
        "costumes": [
            {
                "name": "blank",
                "bitmapResolution": 1,
                "dataFormat": "svg",
                "assetId": costume_asset,
                "md5ext": f"{costume_asset}.svg",
                "rotationCenterX": 1,
                "rotationCenterY": 1,
            }
        ],
        "sounds": [],
        "volume": 0,
        "layerOrder": 1,
        "visible": False,
        "x": 0,
        "y": 0,
        "size": 100,
        "direction": 90,
        "draggable": False,
        "rotationStyle": "all around",
    }


def strip_project(source: Path, output: Path):
    with zipfile.ZipFile(source, "r") as zin:
        project = json.loads(zin.read("project.json"))
        retained = []
        used_assets = set()
        stage = next(target for target in project["targets"] if target.get("isStage"))

        for var in stage.get("variables", {}).values():
            name = var[0]
            if name == "cam mode":
                var[1] = "walk"
            elif name == "cam x":
                var[1] = 0
            elif name == "cam y":
                var[1] = -8
            elif name == "cam z":
                var[1] = 1.65
            elif name == "cam rot x":
                var[1] = 72
            elif name == "cam rot z":
                var[1] = 0
            elif name == "cam rot y":
                var[1] = 0
            elif name == "render mode":
                var[1] = "normal"
            elif name == "region":
                var[1] = "gas_station"
            elif name == "DISPLAY: Resolution":
                var[1] = 5
            elif name in {"volume fac music", "volume fac sfx", "reset game?"}:
                var[1] = 0

        material_metadata, material_pixels = build_material_packets()
        for list_value in stage.get("lists", {}).values():
            name = list_value[0]
            if name in {"tags", "keymap options", "game states", "game states values", "messages"}:
                list_value[1] = []
            elif name == "loaded textures metadata":
                list_value[1] = material_metadata[:]
            elif name == "loaded textures":
                list_value[1] = material_pixels[:]

        for target in project["targets"]:
            if target.get("name") not in KEEP_TARGETS:
                continue
            target["sounds"] = []
            if target.get("name") == "main":
                blocks = target.get("blocks", {})
                for block_id, block in blocks.items():
                    if not isinstance(block, dict):
                        continue
                    if block.get("opcode") in {"event_broadcast", "event_broadcastandwait"}:
                        inp = block.get("inputs", {}).get("BROADCAST_INPUT")
                        if not (isinstance(inp, list) and len(inp) >= 2 and isinstance(inp[1], list)):
                            continue
                        broadcast_name = inp[1][1] if len(inp[1]) > 1 else None
                        if broadcast_name == "constrain camera":
                            next_block = block.get("next")
                            for source_id, source_block in blocks.items():
                                if isinstance(source_block, dict) and source_block.get("next") == block_id:
                                    source_block["next"] = next_block
                            block["next"] = None

            if target.get("name") == "main":
                replace_literal(target.get("blocks", {}))
            if target.get("name") == "obj loader":
                for list_value in target.get("lists", {}).values():
                    name = list_value[0]
                    if name == "WORLD.obj":
                        list_value[1] = build_gas_station_obj()
                    elif name in {
                        "v.x",
                        "v.y",
                        "v.z",
                        "split line",
                        "vt.u",
                        "vt.v",
                        "WORLD.obj cleaned",
                        "seen vertex indices",
                        "vn.x",
                        "vn.y",
                        "vn.z",
                        "obj directory",
                        "f",
                        "bounds temp",
                        "tris directory",
                        "verts directory",
                    }:
                        list_value[1] = []
            for costume in target.get("costumes", []):
                asset_id = costume.get("assetId")
                md5ext = costume.get("md5ext")
                if asset_id:
                    used_assets.add(asset_id)
                if md5ext:
                    used_assets.add(md5ext.split(".")[0])
            retained.append(target)

        fly_target, fly_asset = make_fly_target(stage)
        material_target = make_material_target(stage, material_metadata, material_pixels, fly_asset)
        retained.append(fly_target)
        retained.append(material_target)
        used_assets.add(fly_asset)

        project["targets"] = retained
        project["extensions"] = ["pen"]
        project.setdefault("meta", {})[
            "renderMaxxingStrip"
        ] = "render-only The Mast copy; image scanner kept; player/game/audio targets removed; fly camera and gas_station OBJ inserted"

        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            zout.writestr("project.json", json.dumps(project, separators=(",", ":")))
            zout.writestr(f"{fly_asset}.svg", CAMERA_COSTUME)
            for info in zin.infolist():
                if info.filename == "project.json":
                    continue
                if Path(info.filename).stem in used_assets:
                    zout.writestr(info, zin.read(info.filename))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    strip_project(args.source, args.output)
    print(args.output)


if __name__ == "__main__":
    main()
