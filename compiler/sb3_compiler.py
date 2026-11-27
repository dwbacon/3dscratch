#!/usr/bin/env python3
"""
SB3 Compiler - Python to Scratch 3.0 Compiler

This compiler implements a Scratch-focused Python DSL. It maps Python AST to
Scratch 3 blocks (SB3) with strong coverage of Scratch primitives, multiple
sprites, custom costumes, and the pen extension.
"""

import ast
import hashlib
import io
import json
import re
import sys
import tokenize
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Callable

SCRIPT_DIR = Path(__file__).parent.absolute()
PROJECT_DIR = SCRIPT_DIR.parent
ASSETS_DIR = PROJECT_DIR / "assets"


def compute_md5(content: bytes) -> str:
    return hashlib.md5(content).hexdigest()


class SB3Block:
    """Represents a single Scratch block."""

    def __init__(self, block_id: str, opcode: str):
        self.id = block_id
        self.opcode = opcode
        self.inputs: Dict[str, Any] = {}
        self.fields: Dict[str, Any] = {}
        self.next: Optional[str] = None
        self.parent: Optional[str] = None
        self.shadow: bool = False
        self.topLevel: bool = False
        self.x: Optional[int] = None
        self.y: Optional[int] = None
        self.mutation: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        result = {
            "opcode": self.opcode,
            "next": self.next,
            "parent": self.parent,
            "inputs": self.inputs,
            "fields": self.fields,
            "shadow": self.shadow,
            "topLevel": self.topLevel,
        }
        if self.topLevel and self.x is not None and self.y is not None:
            result["x"] = self.x
            result["y"] = self.y
        if self.mutation is not None:
            result["mutation"] = self.mutation
        return result


def _normalize_space(value: str) -> str:
    return " ".join(value.strip().lower().replace("_", " ").replace("-", " ").split())


def _normalize_key_option(value: str) -> str:
    v = _normalize_space(value)
    if v in {"left", "left arrow"}:
        return "left arrow"
    if v in {"right", "right arrow"}:
        return "right arrow"
    if v in {"up", "up arrow"}:
        return "up arrow"
    if v in {"down", "down arrow"}:
        return "down arrow"
    if v in {"space", "spacebar"}:
        return "space"
    if v in {"any"}:
        return "any"
    return value


def _normalize_mouse_value(value: str) -> str:
    v = _normalize_space(value)
    if v in {"mouse", "mouse pointer", "mouse pointer"}:
        return "_mouse_"
    if v in {"stage", "_stage_"}:
        return "_stage_"
    return value


def _normalize_clone_option(value: str) -> str:
    v = _normalize_space(value)
    if v in {"myself", "_myself_"}:
        return "_myself_"
    return value


def _normalize_touching_option(value: str) -> str:
    v = _normalize_space(value)
    if v in {"mouse", "mouse pointer"}:
        return "_mouse_"
    if v in {"edge", "_edge_"}:
        return "_edge_"
    return value


def _normalize_goto_option(value: str) -> str:
    v = _normalize_space(value)
    if v in {"mouse", "mouse pointer"}:
        return "_mouse_"
    if v in {"random", "random position"}:
        return "_random_"
    return value


def _normalize_index_sentinel(value: str) -> Optional[str]:
    v = _normalize_space(value)
    if v in {"last", "random", "all"}:
        return v
    return None


def _normalize_pen_param(value: str) -> str:
    v = _normalize_space(value)
    if v in {"color", "hue"}:
        return "color"
    if v in {"saturation", "sat"}:
        return "saturation"
    if v in {"brightness", "bright"}:
        return "brightness"
    if v in {"transparency", "alpha", "transparent"}:
        return "transparency"
    return value


MENU_INPUT_SPECS: Dict[str, Dict[str, Tuple[str, str, Optional[Callable[[str], str]]]]] = {
    "motion_goto": {
        "TO": ("motion_goto_menu", "TO", _normalize_goto_option),
    },
    "motion_pointtowards": {
        "TOWARDS": ("motion_pointtowards_menu", "TOWARDS", _normalize_mouse_value),
    },
    "looks_switchcostumeto": {
        "COSTUME": ("looks_costume", "COSTUME", None),
    },
    "looks_switchbackdropto": {
        "BACKDROP": ("looks_backdrops", "BACKDROP", None),
    },
    "looks_switchbackdroptoandwait": {
        "BACKDROP": ("looks_backdrops", "BACKDROP", None),
    },
    "sound_play": {
        "SOUND_MENU": ("sound_sounds_menu", "SOUND_MENU", None),
    },
    "sound_playuntildone": {
        "SOUND_MENU": ("sound_sounds_menu", "SOUND_MENU", None),
    },
    "pen_changePenColorParamBy": {
        "COLOR_PARAM": ("pen_menu_colorParam", "COLOR_PARAM", _normalize_pen_param),
    },
    "pen_setPenColorParamTo": {
        "COLOR_PARAM": ("pen_menu_colorParam", "COLOR_PARAM", _normalize_pen_param),
    },
    "control_create_clone_of": {
        "CLONE_OPTION": ("control_create_clone_of_menu", "CLONE_OPTION", _normalize_clone_option),
    },
    "sensing_touchingobject": {
        "TOUCHINGOBJECTMENU": ("sensing_touchingobjectmenu", "TOUCHINGOBJECTMENU", _normalize_touching_option),
    },
    "sensing_distanceto": {
        "DISTANCETOMENU": ("sensing_distancetomenu", "DISTANCETOMENU", _normalize_mouse_value),
    },
    "sensing_keypressed": {
        "KEY_OPTION": ("sensing_keyoptions", "KEY_OPTION", _normalize_key_option),
    },
    "sensing_of": {
        "OBJECT": ("sensing_of_object_menu", "OBJECT", _normalize_mouse_value),
    },
}


class ScratchTarget:
    """Container for a Scratch target (stage or sprite)."""

    def __init__(self, name: str, is_stage: bool = False):
        self.name = name
        self.is_stage = is_stage
        self.blocks: Dict[str, SB3Block] = {}
        self.variables: Dict[str, List[Any]] = {}
        self.lists: Dict[str, List[Any]] = {}
        self.comments: Dict[str, Dict[str, Any]] = {}
        self.costumes: List[Dict[str, Any]] = []
        self.sounds: List[Dict[str, Any]] = []
        self.volume = 100
        self.layerOrder = 0
        self.visible = True
        self.x = 0
        self.y = 0
        self.size = 100
        self.direction = 90
        self.draggable = False
        self.rotationStyle = "all around"

        self._var_counter = 0
        self._list_counter = 0

    def add_variable(self, name: str, initial: Any = 0) -> str:
        for var_id, (var_name, _) in self.variables.items():
            if var_name == name:
                return var_id
        self._var_counter += 1
        var_id = f"var_{self._var_counter}_{self.name}"
        self.variables[var_id] = [name, initial]
        return var_id

    def add_list(self, name: str, initial: Optional[List[Any]] = None) -> str:
        for list_id, (list_name, _) in self.lists.items():
            if list_name == name:
                return list_id
        self._list_counter += 1
        list_id = f"list_{self._list_counter}_{self.name}"
        self.lists[list_id] = [name, list(initial or [])]
        return list_id

    def get_var_id(self, name: str) -> Optional[str]:
        for var_id, (var_name, _) in self.variables.items():
            if var_name == name:
                return var_id
        return None

    def get_list_id(self, name: str) -> Optional[str]:
        for list_id, (list_name, _) in self.lists.items():
            if list_name == name:
                return list_id
        return None

    def is_list(self, name: str) -> bool:
        return self.get_list_id(name) is not None


class SB3Compiler:
    """Compiles Python AST to Scratch SB3 format."""

    def __init__(self, embed_source: bool = True):
        self.block_id_counter = 0
        self.comment_id_counter = 0
        self.assets: Dict[str, bytes] = {}
        self.broadcasts: Dict[str, str] = {}
        self.extensions_used: set = set()
        self.embed_source = embed_source

        self.targets: List[ScratchTarget] = []
        self.stage = ScratchTarget("Stage", is_stage=True)
        self.targets.append(self.stage)

        self.current_target: ScratchTarget = None  # set during compilation
        self.user_functions: Dict[str, ast.FunctionDef] = {}
        self.custom_blocks: Dict[str, Dict[str, Any]] = {}
        self.proc_arg_types: Dict[str, str] = {}
        self.comment_tokens: List[Dict[str, Any]] = []
        self.line_to_block: Dict[int, str] = {}
        self.global_variables: Dict[str, str] = {}
        self.global_lists: Dict[str, str] = {}
        self.statement_start_block: Optional[str] = None
        self.warnings: List[str] = []
        self._warning_keys: set = set()

    def resolve_variable_id(self, name: str, initial: Any = 0) -> str:
        if self.current_target.is_stage:
            var_id = self.current_target.add_variable(name, initial)
            self.global_variables.setdefault(name, var_id)
            return var_id
        if name in self.global_variables:
            return self.global_variables[name]
        return self.current_target.add_variable(name, initial)

    def resolve_list_id(self, name: str, initial: Optional[List[Any]] = None) -> str:
        if self.current_target.is_stage:
            list_id = self.current_target.add_list(name, initial)
            self.global_lists.setdefault(name, list_id)
            return list_id
        if name in self.global_lists:
            return self.global_lists[name]
        return self.current_target.add_list(name, initial)

    def is_list_name(self, name: str) -> bool:
        return name in self.global_lists or self.current_target.is_list(name)

    def get_list_id(self, name: str) -> Optional[str]:
        if name in self.global_lists:
            return self.global_lists[name]
        return self.current_target.get_list_id(name)

    def pre_register_lists(self, body: List[ast.stmt]):
        class ListCollector(ast.NodeVisitor):
            def __init__(self):
                self.names = set()

            def visit_Assign(self, node: ast.Assign):
                if isinstance(node.value, ast.List):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            self.names.add(target.id)
                self.generic_visit(node)

            def visit_AnnAssign(self, node: ast.AnnAssign):
                if isinstance(node.target, ast.Name) and isinstance(node.value, ast.List):
                    self.names.add(node.target.id)
                self.generic_visit(node)

            def visit_Call(self, node: ast.Call):
                if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                    if node.func.attr in {"append", "insert", "pop", "clear"}:
                        self.names.add(node.func.value.id)
                self.generic_visit(node)

        collector = ListCollector()
        for stmt in body:
            collector.visit(stmt)
        for name in sorted(collector.names):
            self.resolve_list_id(name, [])

    def warn(self, key: Tuple[Any, ...], message: str):
        if key in self._warning_keys:
            return
        self._warning_keys.add(key)
        self.warnings.append(message)

    def warn_likely_list_index_mismatches(self, body: List[ast.stmt]):
        list_lengths: Dict[str, int] = {}
        for stmt in ast.walk(ast.Module(body=body, type_ignores=[])):
            if isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.List):
                for target in stmt.targets:
                    if isinstance(target, ast.Name):
                        list_lengths[target.id] = len(stmt.value.elts)

        if not list_lengths:
            return

        compiler = self

        class ListIndexWarningVisitor(ast.NodeVisitor):
            def __init__(self):
                self.loop_ranges: List[Dict[str, Tuple[int, int, int]]] = []

            def visit_For(self, node: ast.For):
                pushed = False
                if isinstance(node.target, ast.Name):
                    loop_range = self.constant_range(node.iter)
                    if loop_range:
                        current = dict(self.loop_ranges[-1]) if self.loop_ranges else {}
                        current[node.target.id] = loop_range
                        self.loop_ranges.append(current)
                        pushed = True
                self.generic_visit(node)
                if pushed:
                    self.loop_ranges.pop()

            def visit_Subscript(self, node: ast.Subscript):
                if isinstance(node.value, ast.Name) and node.value.id in list_lengths:
                    self.warn_if_suspicious(node.value.id, node.slice, node)
                self.generic_visit(node)

            def constant_range(self, expr: ast.expr) -> Optional[Tuple[int, int, int]]:
                if not isinstance(expr, ast.Call) or not isinstance(expr.func, ast.Name) or expr.func.id != "range":
                    return None
                args = expr.args
                if len(args) == 1:
                    stop = self.constant_int(args[0])
                    if stop is None:
                        return None
                    return (0, stop, 1)
                if len(args) in {2, 3}:
                    start = self.constant_int(args[0])
                    stop = self.constant_int(args[1])
                    step = self.constant_int(args[2]) if len(args) == 3 else 1
                    if start is None or stop is None or step is None:
                        return None
                    return (start, stop, step)
                return None

            def constant_int(self, expr: ast.expr) -> Optional[int]:
                if isinstance(expr, ast.Constant) and isinstance(expr.value, int) and not isinstance(expr.value, bool):
                    return expr.value
                return None

            def warn_if_suspicious(self, list_name: str, index_expr: ast.expr, node: ast.AST):
                if isinstance(index_expr, ast.Index):
                    index_expr = index_expr.value
                length = list_lengths[list_name]
                lineno = getattr(node, "lineno", "?")

                constant_index = self.constant_int(index_expr)
                if constant_index is not None and constant_index >= length:
                    compiler.warn(
                        ("constant-list-index", list_name, constant_index, lineno),
                        (
                            f"Line {lineno}: {list_name}[{constant_index}] is out of range for a {length}-item "
                            "Python list. DSL list indexes are 0-based; the compiler shifts them to Scratch's "
                            "1-based list slots."
                        ),
                    )
                    return

                if not isinstance(index_expr, ast.Name):
                    return
                if not self.loop_ranges:
                    return
                loop_range = self.loop_ranges[-1].get(index_expr.id)
                if not loop_range:
                    return
                start, stop, step = loop_range
                if step <= 0:
                    return
                max_index = stop - 1
                if start == 1 and stop == length + 1:
                    compiler.warn(
                        ("scratch-style-loop", list_name, index_expr.id, lineno),
                        (
                            f"Line {lineno}: {list_name}[{index_expr.id}] is inside range(1, {stop}) for a "
                            f"{length}-item list. This looks like Scratch-style 1-based indexing, but the DSL uses "
                            "normal Python indexes and then shifts to Scratch list slots. Use range(0, "
                            f"{length}) or {list_name}[{index_expr.id} - 1] if you meant to visit every item."
                        ),
                    )
                elif max_index >= length:
                    compiler.warn(
                        ("loop-list-index", list_name, index_expr.id, lineno),
                        (
                            f"Line {lineno}: {list_name}[{index_expr.id}] may read index {max_index} from a "
                            f"{length}-item Python list. DSL list indexes are 0-based; the compiler shifts them "
                            "to Scratch's 1-based list slots."
                        ),
                    )

        for stmt in body:
            ListIndexWarningVisitor().visit(stmt)

    # ---------------------------
    # Utility helpers
    # ---------------------------
    def generate_block_id(self) -> str:
        self.block_id_counter += 1
        return f"block_{self.block_id_counter}"

    def new_block(self, opcode: str, parent: Optional[str] = None, top_level: bool = False) -> Tuple[str, SB3Block]:
        block_id = self.generate_block_id()
        block = SB3Block(block_id, opcode)
        block.parent = parent
        block.topLevel = top_level
        if top_level:
            block.x = 100
            block.y = 100 + (self.block_id_counter * 5)
        self.current_target.blocks[block_id] = block
        return block_id, block

    def create_number_primitive(self, value: Any) -> List[Any]:
        return [4, str(value)]

    def create_text_primitive(self, value: Any) -> List[Any]:
        return [10, str(value)]

    def create_color_primitive(self, value: str) -> List[Any]:
        return [9, value]

    def create_variable_primitive(self, name: str, var_id: str) -> List[Any]:
        return [12, name, var_id]

    def create_list_primitive(self, name: str, list_id: str) -> List[Any]:
        return [13, name, list_id]

    def create_broadcast_primitive(self, name: str) -> List[Any]:
        msg_id = self.broadcasts.get(name)
        if not msg_id:
            msg_id = f"broadcast_{len(self.broadcasts) + 1}"
            self.broadcasts[name] = msg_id
        return [11, name, msg_id]

    def generate_comment_id(self) -> str:
        self.comment_id_counter += 1
        return f"comment_{self.comment_id_counter}"

    def extract_comments(self, python_code: str) -> List[Dict[str, Any]]:
        comments = []
        reader = io.StringIO(python_code).readline
        for token in tokenize.generate_tokens(reader):
            if token.type == tokenize.COMMENT:
                text = token.string.lstrip("#").strip()
                if text:
                    comments.append({"line": token.start[0], "text": text})
        return comments

    def record_line(self, lineno: Optional[int], block_id: Optional[str]):
        if not lineno or not block_id:
            return
        if lineno not in self.line_to_block:
            self.line_to_block[lineno] = block_id

    def attach_comments(self, target: ScratchTarget, comments: List[Dict[str, Any]]):
        if not comments:
            return

        sorted_lines = sorted(self.line_to_block.keys())
        floating_index = 0

        for comment in comments:
            line = comment["line"]
            text = comment["text"]
            block_id = self.line_to_block.get(line)

            if not block_id:
                for candidate in sorted_lines:
                    if candidate > line:
                        block_id = self.line_to_block.get(candidate)
                        break

            x = 10
            y = 10 + floating_index * 70
            if block_id:
                block = target.blocks.get(block_id)
                if block and block.x is not None and block.y is not None:
                    x = block.x
                    y = block.y

            comment_id = self.generate_comment_id()
            target.comments[comment_id] = {
                "blockId": block_id,
                "x": x,
                "y": y,
                "width": 200,
                "height": 60,
                "minimized": False,
                "text": text,
            }

            if block_id is None:
                floating_index += 1

    def input_from_expr(self, expr: ast.expr, parent_id: str) -> List[Any]:
        spec = self.compile_expression(expr, parent_id)
        return list(spec)

    def python_index_to_scratch(self, expr: ast.expr, allow_sentinels: bool = True) -> ast.expr:
        if isinstance(expr, ast.Index):
            expr = expr.value

        if allow_sentinels and isinstance(expr, ast.Constant) and isinstance(expr.value, str):
            sentinel = _normalize_index_sentinel(expr.value)
            if sentinel:
                return ast.copy_location(ast.Constant(value=sentinel), expr)
            return expr

        if isinstance(expr, ast.Constant) and isinstance(expr.value, int):
            if expr.value >= 0:
                return ast.copy_location(ast.Constant(value=expr.value + 1), expr)
            if allow_sentinels and expr.value == -1:
                return ast.copy_location(ast.Constant(value="last"), expr)
            raise NotImplementedError("Negative indexes other than -1 are not supported")

        return ast.copy_location(ast.BinOp(left=expr, op=ast.Add(), right=ast.Constant(value=1)), expr)

    def input_from_python_index(self, expr: ast.expr, parent_id: str, allow_sentinels: bool = True) -> List[Any]:
        return self.input_from_expr(self.python_index_to_scratch(expr, allow_sentinels=allow_sentinels), parent_id)

    def constant_number_value(self, expr: ast.expr) -> Optional[float]:
        try:
            value = ast.literal_eval(expr)
        except (ValueError, TypeError):
            return None
        if isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            return value
        return None

    # ---------------------------
    # Asset handling
    # ---------------------------
    def load_asset(self, asset_path: Path) -> Tuple[str, bytes, str]:
        content = asset_path.read_bytes()
        asset_id = compute_md5(content)
        ext = asset_path.suffix.lstrip(".") or "svg"
        return asset_id, content, ext

    def add_costume(self, target: ScratchTarget, path: Optional[str], name: str, rotation_center: Tuple[int, int]):
        if path:
            asset_path = Path(path)
            if not asset_path.is_absolute():
                asset_path = PROJECT_DIR / asset_path
        else:
            asset_path = None

        if asset_path and asset_path.exists():
            asset_id, content, ext = self.load_asset(asset_path)
            self.assets[asset_id] = content
            costume = {
                "name": name,
                "bitmapResolution": 1,
                "dataFormat": ext,
                "assetId": asset_id,
                "md5ext": f"{asset_id}.{ext}",
                "rotationCenterX": rotation_center[0],
                "rotationCenterY": rotation_center[1],
            }
        else:
            # Fallback to default assets
            if target.is_stage:
                fallback = ASSETS_DIR / "backdrop_white.svg"
                rotation_center = (240, 180)
            else:
                fallback = ASSETS_DIR / "sprite_default.svg"
                rotation_center = (48, 50)
            asset_id, content, ext = self.load_asset(fallback)
            self.assets[asset_id] = content
            costume = {
                "name": name,
                "bitmapResolution": 1,
                "dataFormat": ext,
                "assetId": asset_id,
                "md5ext": f"{asset_id}.{ext}",
                "rotationCenterX": rotation_center[0],
                "rotationCenterY": rotation_center[1],
            }

        target.costumes.append(costume)

    # ---------------------------
    # Parsing target contexts
    # ---------------------------
    def parse_sprite_call(self, call: ast.Call) -> Dict[str, Any]:
        name = "Sprite"
        costumes = []
        props = {}

        if call.args:
            if isinstance(call.args[0], ast.Constant):
                name = str(call.args[0].value)
        for kw in call.keywords:
            if kw.arg == "name" and isinstance(kw.value, ast.Constant):
                name = str(kw.value.value)
            elif kw.arg == "costumes" and isinstance(kw.value, (ast.List, ast.Tuple)):
                for elt in kw.value.elts:
                    if isinstance(elt, ast.Constant):
                        costumes.append(str(elt.value))
            elif kw.arg in {"x", "y", "size", "direction", "visible", "draggable", "rotation_style"}:
                if isinstance(kw.value, ast.Constant):
                    props[kw.arg] = kw.value.value

        return {"name": name, "costumes": costumes, "props": props}

    def parse_stage_call(self, call: ast.Call) -> Dict[str, Any]:
        costumes = []
        for kw in call.keywords:
            if kw.arg == "costumes" and isinstance(kw.value, (ast.List, ast.Tuple)):
                for elt in kw.value.elts:
                    if isinstance(elt, ast.Constant):
                        costumes.append(str(elt.value))
        return {"costumes": costumes}

    # ---------------------------
    # Expression compilation
    # ---------------------------
    def compile_expression(self, node: ast.expr, parent_id: str) -> Tuple[Any, ...]:
        if isinstance(node, ast.Constant):
            if isinstance(node.value, str):
                return (1, self.create_text_primitive(node.value))
            if isinstance(node.value, bool):
                return (1, self.create_number_primitive(1 if node.value else 0))
            return (1, self.create_number_primitive(node.value))

        if isinstance(node, ast.Name):
            if node.id in self.proc_arg_types:
                arg_type = self.proc_arg_types[node.id]
                opcode = "argument_reporter_boolean" if arg_type == "boolean" else "argument_reporter_string_number"
                block_id, block = self.new_block(opcode, parent=parent_id)
                block.fields["VALUE"] = [node.id, None]
                return (2, block_id)
            if self.is_list_name(node.id):
                list_id = self.get_list_id(node.id)
                return (3, self.create_list_primitive(node.id, list_id), self.create_text_primitive(""))
            var_id = self.resolve_variable_id(node.id)
            return (3, self.create_variable_primitive(node.id, var_id), self.create_number_primitive(0))

        if isinstance(node, ast.BinOp):
            return (2, self.compile_binop(node, parent_id))

        if isinstance(node, ast.BoolOp):
            return (2, self.compile_boolop(node, parent_id))

        if isinstance(node, ast.Compare):
            return (2, self.compile_compare(node, parent_id))

        if isinstance(node, ast.UnaryOp):
            constant_number = self.constant_number_value(node)
            if constant_number is not None:
                return (1, self.create_number_primitive(constant_number))
            return (2, self.compile_unary(node, parent_id))

        if isinstance(node, ast.Call):
            call = node
            block_id = self.compile_call_expression(call, parent_id)
            if block_id:
                return (2, block_id)

        if isinstance(node, ast.Subscript):
            return self.compile_subscript_expr(node, parent_id)

        raise NotImplementedError(f"Expression type {type(node).__name__} not supported")

    def compile_binop(self, node: ast.BinOp, parent_id: str) -> str:
        op_map = {
            ast.Add: "operator_add",
            ast.Sub: "operator_subtract",
            ast.Mult: "operator_multiply",
            ast.Div: "operator_divide",
            ast.Mod: "operator_mod",
        }
        if isinstance(node.op, ast.FloorDiv):
            # floor(a / b)
            div_id = self.compile_binop(ast.BinOp(node.left, ast.Div(), node.right), parent_id)
            block_id, block = self.new_block("operator_mathop", parent=parent_id)
            block.fields["OPERATOR"] = ["floor", None]
            block.inputs["NUM"] = [2, div_id]
            return block_id

        opcode = op_map.get(type(node.op))
        if not opcode:
            raise NotImplementedError(f"Operator {type(node.op).__name__} not supported")

        block_id, block = self.new_block(opcode, parent=parent_id)
        block.inputs["NUM1"] = self.input_from_expr(node.left, block_id)
        block.inputs["NUM2"] = self.input_from_expr(node.right, block_id)
        return block_id

    def compile_unary(self, node: ast.UnaryOp, parent_id: str) -> str:
        if isinstance(node.op, ast.Not):
            block_id, block = self.new_block("operator_not", parent=parent_id)
            block.inputs["OPERAND"] = self.input_from_expr(node.operand, block_id)
            return block_id
        if isinstance(node.op, ast.USub):
            # 0 - x
            block_id, block = self.new_block("operator_subtract", parent=parent_id)
            block.inputs["NUM1"] = [1, self.create_number_primitive(0)]
            block.inputs["NUM2"] = self.input_from_expr(node.operand, block_id)
            return block_id
        raise NotImplementedError(f"Unary operator {type(node.op).__name__} not supported")

    def compile_compare(self, node: ast.Compare, parent_id: str) -> str:
        if len(node.ops) != 1 or len(node.comparators) != 1:
            raise NotImplementedError("Chained comparisons not supported")

        op = node.ops[0]
        left = node.left
        right = node.comparators[0]

        if isinstance(op, ast.NotEq):
            inner_id = self.compile_compare(ast.Compare(left=left, ops=[ast.Eq()], comparators=[right]), parent_id)
            block_id, block = self.new_block("operator_not", parent=parent_id)
            block.inputs["OPERAND"] = [2, inner_id]
            return block_id

        if isinstance(op, ast.LtE):
            inner_id = self.compile_compare(ast.Compare(left=left, ops=[ast.Gt()], comparators=[right]), parent_id)
            block_id, block = self.new_block("operator_not", parent=parent_id)
            block.inputs["OPERAND"] = [2, inner_id]
            return block_id

        if isinstance(op, ast.GtE):
            inner_id = self.compile_compare(ast.Compare(left=left, ops=[ast.Lt()], comparators=[right]), parent_id)
            block_id, block = self.new_block("operator_not", parent=parent_id)
            block.inputs["OPERAND"] = [2, inner_id]
            return block_id

        op_map = {
            ast.Lt: "operator_lt",
            ast.Gt: "operator_gt",
            ast.Eq: "operator_equals",
        }
        opcode = op_map.get(type(op))
        if not opcode:
            raise NotImplementedError(f"Comparison {type(op).__name__} not supported")

        block_id, block = self.new_block(opcode, parent=parent_id)
        block.inputs["OPERAND1"] = self.input_from_expr(left, block_id)
        block.inputs["OPERAND2"] = self.input_from_expr(right, block_id)
        return block_id

    def compile_boolop(self, node: ast.BoolOp, parent_id: str) -> str:
        op_map = {
            ast.And: "operator_and",
            ast.Or: "operator_or",
        }
        opcode = op_map.get(type(node.op))
        if not opcode:
            raise NotImplementedError(f"Boolean operator {type(node.op).__name__} not supported")

        values = node.values
        if len(values) < 2:
            raise ValueError("Boolean operation requires at least 2 operands")

        block_id, block = self.new_block(opcode, parent=parent_id)
        block.inputs["OPERAND1"] = self.input_from_expr(values[0], block_id)
        block.inputs["OPERAND2"] = self.input_from_expr(values[1], block_id)

        for i in range(2, len(values)):
            prev_id = block_id
            block_id, block = self.new_block(opcode, parent=parent_id)
            block.inputs["OPERAND1"] = [2, prev_id]
            block.inputs["OPERAND2"] = self.input_from_expr(values[i], block_id)
        return block_id

    def compile_subscript_expr(self, node: ast.Subscript, parent_id: str) -> Tuple[Any, ...]:
        if isinstance(node.value, ast.Name) and self.is_list_name(node.value.id):
            list_name = node.value.id
            list_id = self.get_list_id(list_name)
            index_expr = node.slice
            if isinstance(index_expr, ast.Index):
                index_expr = index_expr.value
            block_id, block = self.new_block("data_itemoflist", parent=parent_id)
            block.fields["LIST"] = [list_name, list_id]
            block.inputs["INDEX"] = self.input_from_python_index(index_expr, block_id)
            return (2, block_id)

        if not (isinstance(node.value, ast.Name) and self.is_list_name(node.value.id)):
            # string indexing -> letter of
            index_expr = node.slice
            if isinstance(index_expr, ast.Index):
                index_expr = index_expr.value
            block_id, block = self.new_block("operator_letter_of", parent=parent_id)
            block.inputs["LETTER"] = self.input_from_python_index(index_expr, block_id, allow_sentinels=False)
            block.inputs["STRING"] = self.input_from_expr(node.value, block_id)
            return (2, block_id)

        raise NotImplementedError(f"Subscript only supported for lists and strings: base={ast.dump(node.value)} slice={ast.dump(node.slice)}")

    # ---------------------------
    # Statement compilation
    # ---------------------------
    def compile_statement(self, node: ast.stmt, prev_block_id: Optional[str]) -> Optional[str]:
        block_id = None
        self.statement_start_block = None
        if isinstance(node, ast.Assign):
            block_id = self.compile_assign(node, prev_block_id)
        elif isinstance(node, ast.AugAssign):
            block_id = self.compile_augassign(node, prev_block_id)
        elif isinstance(node, ast.Expr):
            block_id = self.compile_expr_statement(node, prev_block_id)
        elif isinstance(node, ast.If):
            block_id = self.compile_if(node, prev_block_id)
        elif isinstance(node, ast.For):
            block_id = self.compile_for(node, prev_block_id)
        elif isinstance(node, ast.While):
            block_id = self.compile_while(node, prev_block_id)
        elif isinstance(node, ast.Pass):
            block_id = prev_block_id
        elif isinstance(node, ast.Return):
            raise NotImplementedError("return is not supported in Scratch-Python")
        else:
            raise NotImplementedError(f"Statement type {type(node).__name__} not supported")

        if hasattr(node, "lineno"):
            self.record_line(node.lineno, block_id)
        return block_id

    def compile_assign(self, node: ast.Assign, prev_block_id: Optional[str]) -> Optional[str]:
        if len(node.targets) != 1:
            raise NotImplementedError("Multiple assignment targets not supported")

        target = node.targets[0]

        # List assignment
        if isinstance(target, ast.Name) and isinstance(node.value, ast.List):
            return self.compile_list_assign(target.id, node.value, prev_block_id)

        # List item assignment
        if isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name):
            list_name = target.value.id
            if not self.is_list_name(list_name):
                raise NotImplementedError("Subscript assignment only supported for lists")
            list_id = self.get_list_id(list_name)
            index_expr = target.slice
            if isinstance(index_expr, ast.Index):
                index_expr = index_expr.value

            block_id, block = self.new_block("data_replaceitemoflist", parent=prev_block_id)
            block.fields["LIST"] = [list_name, list_id]
            block.inputs["INDEX"] = self.input_from_python_index(index_expr, block_id)
            block.inputs["ITEM"] = self.input_from_expr(node.value, block_id)

            if prev_block_id:
                self.current_target.blocks[prev_block_id].next = block_id
            return block_id

        if not isinstance(target, ast.Name):
            raise NotImplementedError("Only simple variable assignment supported")

        var_name = target.id
        var_id = self.resolve_variable_id(var_name)

        block_id, block = self.new_block("data_setvariableto", parent=prev_block_id)
        block.fields["VARIABLE"] = [var_name, var_id]
        block.inputs["VALUE"] = self.input_from_expr(node.value, block_id)

        if prev_block_id:
            self.current_target.blocks[prev_block_id].next = block_id
        else:
            block.topLevel = True
            block.x = 100
            block.y = 100

        return block_id

    def compile_list_assign(self, list_name: str, list_node: ast.List, prev_block_id: Optional[str]) -> Optional[str]:
        list_id = self.resolve_list_id(list_name, [])

        # delete all
        block_id, block = self.new_block("data_deletealloflist", parent=prev_block_id)
        self.statement_start_block = block_id
        block.fields["LIST"] = [list_name, list_id]
        if prev_block_id:
            self.current_target.blocks[prev_block_id].next = block_id
        else:
            block.topLevel = True
            block.x = 100
            block.y = 100

        current = block_id

        for elt in list_node.elts:
            add_id, add_block = self.new_block("data_addtolist", parent=current)
            add_block.fields["LIST"] = [list_name, list_id]
            add_block.inputs["ITEM"] = self.input_from_expr(elt, add_id)
            self.current_target.blocks[current].next = add_id
            current = add_id

        return current

    def compile_augassign(self, node: ast.AugAssign, prev_block_id: Optional[str]) -> Optional[str]:
        if not isinstance(node.target, ast.Name):
            raise NotImplementedError("Augmented assignment only supports variables")

        var_name = node.target.id
        var_id = self.resolve_variable_id(var_name)

        if isinstance(node.op, ast.Add):
            block_id, block = self.new_block("data_changevariableby", parent=prev_block_id)
            block.fields["VARIABLE"] = [var_name, var_id]
            block.inputs["VALUE"] = self.input_from_expr(node.value, block_id)

            if prev_block_id:
                self.current_target.blocks[prev_block_id].next = block_id
            else:
                block.topLevel = True
                block.x = 100
                block.y = 100
            return block_id

        # Fallback to x = x op value
        binop = ast.BinOp(left=ast.Name(id=var_name, ctx=ast.Load()), op=node.op, right=node.value)
        assign = ast.Assign(targets=[ast.Name(id=var_name, ctx=ast.Store())], value=binop)
        return self.compile_assign(assign, prev_block_id)

    def compile_expr_statement(self, node: ast.Expr, prev_block_id: Optional[str]) -> Optional[str]:
        if isinstance(node.value, ast.Call):
            return self.compile_call_statement(node.value, prev_block_id)
        raise NotImplementedError("Only function calls are supported as expression statements")

    def compile_if(self, node: ast.If, prev_block_id: Optional[str]) -> Optional[str]:
        has_else = len(node.orelse) > 0
        opcode = "control_if_else" if has_else else "control_if"
        block_id, block = self.new_block(opcode, parent=prev_block_id)
        block.inputs["CONDITION"] = self.input_from_expr(node.test, block_id)

        if_body_id = self.compile_body(node.body, block_id)
        if if_body_id:
            block.inputs["SUBSTACK"] = [2, if_body_id]

        if has_else:
            else_body_id = self.compile_body(node.orelse, block_id)
            if else_body_id:
                block.inputs["SUBSTACK2"] = [2, else_body_id]

        if prev_block_id:
            self.current_target.blocks[prev_block_id].next = block_id
        else:
            block.topLevel = True
            block.x = 100
            block.y = 100

        return block_id

    def compile_for(self, node: ast.For, prev_block_id: Optional[str]) -> Optional[str]:
        if not isinstance(node.iter, ast.Call) or not isinstance(node.iter.func, ast.Name) or node.iter.func.id != "range":
            raise NotImplementedError("for loops only support range()")
        if not isinstance(node.target, ast.Name):
            raise NotImplementedError("for loops only support simple variables")

        args = node.iter.args
        loop_var = node.target.id
        self.resolve_variable_id(loop_var)

        if len(args) > 3:
            raise NotImplementedError("range() supports at most 3 arguments")

        if len(args) == 1:
            # init loop_var = 0
            init_assign = ast.Assign(targets=[ast.Name(id=loop_var, ctx=ast.Store())], value=ast.Constant(value=0))
            init_id = self.compile_assign(init_assign, prev_block_id)
            self.statement_start_block = init_id

            repeat_id, repeat_block = self.new_block("control_repeat", parent=init_id)
            repeat_block.inputs["TIMES"] = self.input_from_expr(args[0], repeat_id)
            self.current_target.blocks[init_id].next = repeat_id

            body_with_inc = node.body + [
                ast.AugAssign(target=ast.Name(id=loop_var, ctx=ast.Store()), op=ast.Add(), value=ast.Constant(value=1))
            ]
            body_id = self.compile_body(body_with_inc, repeat_id)
            if body_id:
                repeat_block.inputs["SUBSTACK"] = [2, body_id]
            self.statement_start_block = init_id
            return repeat_id

        if len(args) >= 2:
            start, stop = args[0], args[1]
            step = args[2] if len(args) > 2 else ast.Constant(value=1)
            step_value = self.constant_number_value(step)
            if step_value == 0:
                raise ValueError("range() step cannot be 0")

            init_assign = ast.Assign(targets=[ast.Name(id=loop_var, ctx=ast.Store())], value=start)
            init_id = self.compile_assign(init_assign, prev_block_id)
            self.statement_start_block = init_id

            repeat_id, repeat_block = self.new_block("control_repeat_until", parent=init_id)
            if step_value is None:
                condition = ast.BoolOp(
                    op=ast.Or(),
                    values=[
                        ast.BoolOp(
                            op=ast.And(),
                            values=[
                                ast.Compare(left=step, ops=[ast.Gt()], comparators=[ast.Constant(value=0)]),
                                ast.Compare(left=ast.Name(id=loop_var, ctx=ast.Load()), ops=[ast.GtE()], comparators=[stop]),
                            ],
                        ),
                        ast.BoolOp(
                            op=ast.And(),
                            values=[
                                ast.Compare(left=step, ops=[ast.Lt()], comparators=[ast.Constant(value=0)]),
                                ast.Compare(left=ast.Name(id=loop_var, ctx=ast.Load()), ops=[ast.LtE()], comparators=[stop]),
                            ],
                        ),
                        ast.Compare(left=step, ops=[ast.Eq()], comparators=[ast.Constant(value=0)]),
                    ],
                )
            elif step_value > 0:
                condition = ast.Compare(left=ast.Name(id=loop_var, ctx=ast.Load()), ops=[ast.GtE()], comparators=[stop])
            else:
                condition = ast.Compare(left=ast.Name(id=loop_var, ctx=ast.Load()), ops=[ast.LtE()], comparators=[stop])
            repeat_block.inputs["CONDITION"] = self.input_from_expr(condition, repeat_id)
            self.current_target.blocks[init_id].next = repeat_id

            body_with_inc = node.body + [
                ast.AugAssign(target=ast.Name(id=loop_var, ctx=ast.Store()), op=ast.Add(), value=step)
            ]
            body_id = self.compile_body(body_with_inc, repeat_id)
            if body_id:
                repeat_block.inputs["SUBSTACK"] = [2, body_id]
            self.statement_start_block = init_id
            return repeat_id

        raise NotImplementedError("range() requires at least 1 argument")

    def compile_while(self, node: ast.While, prev_block_id: Optional[str]) -> Optional[str]:
        is_forever = isinstance(node.test, ast.Constant) and node.test.value is True

        if is_forever:
            block_id, block = self.new_block("control_forever", parent=prev_block_id)
            body_id = self.compile_body(node.body, block_id)
            if body_id:
                block.inputs["SUBSTACK"] = [2, body_id]
            if prev_block_id:
                self.current_target.blocks[prev_block_id].next = block_id
            else:
                block.topLevel = True
                block.x = 100
                block.y = 100
            return block_id

        # repeat_until (not condition)
        block_id, block = self.new_block("control_repeat_until", parent=prev_block_id)
        not_condition = ast.UnaryOp(op=ast.Not(), operand=node.test)
        block.inputs["CONDITION"] = self.input_from_expr(not_condition, block_id)
        body_id = self.compile_body(node.body, block_id)
        if body_id:
            block.inputs["SUBSTACK"] = [2, body_id]

        if prev_block_id:
            self.current_target.blocks[prev_block_id].next = block_id
        else:
            block.topLevel = True
            block.x = 100
            block.y = 100
        return block_id

    def compile_body(self, body: List[ast.stmt], parent_id: str) -> Optional[str]:
        if not body:
            return None

        first_block_id = None
        prev = None
        for stmt in body:
            block_id = self.compile_statement(stmt, prev)
            start_block_id = self.statement_start_block or block_id
            if first_block_id is None:
                first_block_id = start_block_id
                if start_block_id:
                    self.current_target.blocks[start_block_id].parent = parent_id
                    self.current_target.blocks[start_block_id].topLevel = False
                    self.current_target.blocks[start_block_id].x = None
                    self.current_target.blocks[start_block_id].y = None
            prev = block_id
        return first_block_id

    # ---------------------------
    # Call handling
    # ---------------------------
    def compile_call_expression(self, call: ast.Call, parent_id: str) -> Optional[str]:
        if isinstance(call.func, ast.Name) and call.func.id in self.custom_blocks:
            raise NotImplementedError("Custom blocks cannot be used as expressions")
        # math / random functions
        if isinstance(call.func, ast.Name):
            name = call.func.id
            if name == "abs":
                return self._compile_mathop("abs", call, parent_id)
            if name == "round":
                block_id, block = self.new_block("operator_round", parent=parent_id)
                block.inputs["NUM"] = self.input_from_expr(call.args[0], block_id)
                return block_id
            if name == "int":
                return self._compile_mathop("floor", call, parent_id)
            if name == "len" and call.args:
                arg = call.args[0]
                if isinstance(arg, ast.Name) and self.is_list_name(arg.id):
                    list_id = self.get_list_id(arg.id)
                    block_id, block = self.new_block("data_lengthoflist", parent=parent_id)
                    block.fields["LIST"] = [arg.id, list_id]
                    return block_id
                block_id, block = self.new_block("operator_length", parent=parent_id)
                block.inputs["STRING"] = self.input_from_expr(arg, block_id)
                return block_id
            if name == "random" and len(call.args) == 2:
                block_id, block = self.new_block("operator_random", parent=parent_id)
                block.inputs["FROM"] = self.input_from_expr(call.args[0], block_id)
                block.inputs["TO"] = self.input_from_expr(call.args[1], block_id)
                return block_id

        if isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name):
            base = call.func.value.id
            attr = call.func.attr
            if base == "math":
                return self._compile_math_attr(attr, call, parent_id)
            if base == "random" and attr == "randint" and len(call.args) == 2:
                block_id, block = self.new_block("operator_random", parent=parent_id)
                block.inputs["FROM"] = self.input_from_expr(call.args[0], block_id)
                block.inputs["TO"] = self.input_from_expr(call.args[1], block_id)
                return block_id

        # sensing reporters
        if isinstance(call.func, ast.Name):
            name = call.func.id
            reporter_spec = REPORTER_CALLS.get(name)
            if reporter_spec:
                opcode, input_map, field_map, ext = reporter_spec
                if ext:
                    self.extensions_used.add(ext)
                block_id, block = self.new_block(opcode, parent=parent_id)
                self._apply_inputs_fields(call, block, input_map, field_map, block_id)
                return block_id

        return None

    def compile_call_statement(self, call: ast.Call, prev_block_id: Optional[str]) -> Optional[str]:
        if isinstance(call.func, ast.Name) and call.func.id in self.custom_blocks:
            return self.compile_custom_block_call(call, prev_block_id)
        # user-defined functions (inline)
        if isinstance(call.func, ast.Name) and call.func.id in self.user_functions:
            return self.compile_user_call(call, prev_block_id)

        # list method calls (append, insert, pop, remove)
        if isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name):
            list_name = call.func.value.id
            if self.is_list_name(list_name):
                method = call.func.attr
                list_id = self.get_list_id(list_name)
                if method == "append":
                    if len(call.args) != 1 or call.keywords:
                        raise NotImplementedError("list.append() requires exactly 1 positional argument")
                    block_id, block = self.new_block("data_addtolist", parent=prev_block_id)
                    block.fields["LIST"] = [list_name, list_id]
                    block.inputs["ITEM"] = self.input_from_expr(call.args[0], block_id)
                    if prev_block_id:
                        self.current_target.blocks[prev_block_id].next = block_id
                    return block_id
                if method == "insert":
                    if len(call.args) != 2 or call.keywords:
                        raise NotImplementedError("list.insert() requires index and item positional arguments")
                    block_id, block = self.new_block("data_insertatlist", parent=prev_block_id)
                    block.fields["LIST"] = [list_name, list_id]
                    block.inputs["INDEX"] = self.input_from_python_index(call.args[0], block_id)
                    block.inputs["ITEM"] = self.input_from_expr(call.args[1], block_id)
                    if prev_block_id:
                        self.current_target.blocks[prev_block_id].next = block_id
                    return block_id
                if method == "pop":
                    if len(call.args) > 1 or call.keywords:
                        raise NotImplementedError("list.pop() accepts at most 1 positional argument")
                    index_expr = call.args[0] if call.args else ast.Constant(value="last")
                    block_id, block = self.new_block("data_deleteoflist", parent=prev_block_id)
                    block.fields["LIST"] = [list_name, list_id]
                    block.inputs["INDEX"] = self.input_from_python_index(index_expr, block_id)
                    if prev_block_id:
                        self.current_target.blocks[prev_block_id].next = block_id
                    return block_id
                if method == "clear":
                    if call.args or call.keywords:
                        raise NotImplementedError("list.clear() accepts no arguments")
                    block_id, block = self.new_block("data_deletealloflist", parent=prev_block_id)
                    block.fields["LIST"] = [list_name, list_id]
                    if prev_block_id:
                        self.current_target.blocks[prev_block_id].next = block_id
                    return block_id

        # known statement calls
        if isinstance(call.func, ast.Name):
            name = call.func.id
            if name == "go_to_front":
                if call.keywords:
                    raise NotImplementedError("go_to_front() does not support keyword arguments")
                if len(call.args) > 1:
                    raise NotImplementedError("go_to_front() accepts at most one argument")
                if call.args:
                    arg = call.args[0]
                    if not isinstance(arg, ast.Constant) or _normalize_space(str(arg.value)) != "front":
                        raise NotImplementedError("go_to_front() only supports the literal 'front'")
                block_id, block = self.new_block("looks_gotofrontback", parent=prev_block_id)
                block.fields["FRONT_BACK"] = ["front", None]
                if prev_block_id:
                    self.current_target.blocks[prev_block_id].next = block_id
                return block_id

            spec = STATEMENT_CALLS.get(name)
            if spec:
                opcode, input_map, field_map, ext = spec
                if ext:
                    self.extensions_used.add(ext)
                block_id, block = self.new_block(opcode, parent=prev_block_id)
                self._apply_inputs_fields(call, block, input_map, field_map, block_id)
                if prev_block_id:
                    self.current_target.blocks[prev_block_id].next = block_id
                return block_id

        raise NotImplementedError(f"Call not supported: {ast.dump(call)}")

    def compile_custom_block_call(self, call: ast.Call, prev_block_id: Optional[str]) -> Optional[str]:
        meta = self.custom_blocks[call.func.id]
        block_id, block = self.new_block("procedures_call", parent=prev_block_id)
        block.mutation = {
            "tagName": "mutation",
            "children": [],
            "proccode": meta["proccode"],
            "argumentids": json.dumps(meta["arg_ids"]),
            "argumentnames": json.dumps(meta["arg_names"]),
            "argumentdefaults": json.dumps(meta["defaults"]),
            "warp": "true" if meta["warp"] else "false",
        }

        arg_values = [None] * len(meta["arg_names"])
        for i, arg in enumerate(call.args):
            if i < len(arg_values):
                arg_values[i] = arg
        for kw in call.keywords:
            if kw.arg in meta["arg_names"]:
                idx = meta["arg_names"].index(kw.arg)
                arg_values[idx] = kw.value

        for i, arg_id in enumerate(meta["arg_ids"]):
            value_expr = arg_values[i]
            if value_expr is None:
                value_expr = ast.Constant(value=meta["defaults"][i])
            block.inputs[arg_id] = self.input_from_expr(value_expr, block_id)

        if prev_block_id:
            self.current_target.blocks[prev_block_id].next = block_id
        return block_id

    def compile_user_call(self, call: ast.Call, prev_block_id: Optional[str]) -> Optional[str]:
        func_def = self.user_functions.get(call.func.id)
        if not func_def:
            raise NotImplementedError(f"Function {call.func.id} not defined")

        # Bind parameters as variables
        param_names = [arg.arg for arg in func_def.args.args]
        call_args = list(call.args)
        for kw in call.keywords:
            if kw.arg in param_names:
                idx = param_names.index(kw.arg)
                if idx < len(call_args):
                    call_args[idx] = kw.value
                else:
                    while len(call_args) < idx:
                        call_args.append(ast.Constant(value=None))
                    call_args.append(kw.value)

        for i, param in enumerate(param_names):
            if i < len(call_args):
                assign = ast.Assign(targets=[ast.Name(id=param, ctx=ast.Store())], value=call_args[i])
                prev_block_id = self.compile_assign(assign, prev_block_id)
            else:
                assign = ast.Assign(targets=[ast.Name(id=param, ctx=ast.Store())], value=ast.Constant(value=0))
                prev_block_id = self.compile_assign(assign, prev_block_id)

        # Inline body
        for stmt in func_def.body:
            prev_block_id = self.compile_statement(stmt, prev_block_id)
        return prev_block_id

    def _apply_inputs_fields(self, call: ast.Call, block: SB3Block, input_map: Dict[str, Any], field_map: Dict[str, Any], block_id: str):
        # Inputs
        for input_name, arg_key in input_map.items():
            value_expr = None
            if isinstance(arg_key, int) and len(call.args) > arg_key:
                value_expr = call.args[arg_key]
            elif isinstance(arg_key, str):
                for kw in call.keywords:
                    if kw.arg == arg_key:
                        value_expr = kw.value
                        break
            if value_expr is not None:
                menu_spec = MENU_INPUT_SPECS.get(block.opcode, {}).get(input_name)
                if menu_spec is not None:
                    if not isinstance(value_expr, ast.Constant):
                        raise NotImplementedError(f"{block.opcode}.{input_name} requires a constant menu value")
                    menu_opcode, field_name, normalizer = menu_spec
                    menu_value = str(value_expr.value)
                    if normalizer:
                        menu_value = normalizer(menu_value)
                    shadow_id, shadow_block = self.new_block(menu_opcode, parent=block_id)
                    shadow_block.fields[field_name] = [menu_value, None]
                    shadow_block.shadow = True
                    shadow_block.topLevel = False
                    block.inputs[input_name] = [1, shadow_id]
                    continue
                # Special handling for broadcast inputs and color inputs
                if input_name == "BROADCAST_INPUT" and isinstance(value_expr, ast.Constant):
                    block.inputs[input_name] = [1, self.create_broadcast_primitive(str(value_expr.value))]
                elif input_name in {"COLOR", "COLOR2"} and isinstance(value_expr, ast.Constant):
                    block.inputs[input_name] = [1, self.create_color_primitive(str(value_expr.value))]
                else:
                    block.inputs[input_name] = self.input_from_expr(value_expr, block_id)

        # Fields
        for field_name, arg_key in field_map.items():
            value = None
            if isinstance(arg_key, int) and len(call.args) > arg_key:
                value = call.args[arg_key]
            elif isinstance(arg_key, str):
                for kw in call.keywords:
                    if kw.arg == arg_key:
                        value = kw.value
                        break
                if value is None:
                    # Treat the arg_key as a literal field value
                    block.fields[field_name] = [str(arg_key), None]
                    continue
            if isinstance(value, ast.Constant):
                literal = str(value.value)
                if field_name == "VARIABLE":
                    var_id = self.resolve_variable_id(literal)
                    block.fields[field_name] = [literal, var_id]
                elif field_name == "LIST":
                    list_id = self.resolve_list_id(literal, [])
                    block.fields[field_name] = [literal, list_id]
                elif field_name == "COLOR_PARAM":
                    block.fields[field_name] = [_normalize_pen_param(literal), None]
                else:
                    block.fields[field_name] = [literal, None]
            elif isinstance(value, ast.Name) and field_name in {"VARIABLE", "LIST"}:
                literal = value.id
                if field_name == "VARIABLE":
                    var_id = self.resolve_variable_id(literal)
                    block.fields[field_name] = [literal, var_id]
                else:
                    list_id = self.resolve_list_id(literal, [])
                    block.fields[field_name] = [literal, list_id]
            elif value is not None:
                raise NotImplementedError(f"Field {field_name} requires a constant value")

    def _compile_mathop(self, op: str, call: ast.Call, parent_id: str) -> str:
        if len(call.args) != 1:
            raise NotImplementedError(f"math operation {op} requires exactly 1 argument")
        block_id, block = self.new_block("operator_mathop", parent=parent_id)
        block.fields["OPERATOR"] = [op, None]
        block.inputs["NUM"] = self.input_from_expr(call.args[0], block_id)
        return block_id

    def _compile_math_attr(self, attr: str, call: ast.Call, parent_id: str) -> str:
        if call.keywords:
            raise NotImplementedError(f"math.{attr} keyword arguments are not supported")
        if attr == "log":
            if len(call.args) == 1:
                return self._compile_mathop("ln", call, parent_id)
            if len(call.args) == 2:
                block_id, block = self.new_block("operator_divide", parent=parent_id)
                numerator_id = self._compile_mathop("ln", ast.Call(func=call.func, args=[call.args[0]], keywords=[]), block_id)
                denominator_id = self._compile_mathop("ln", ast.Call(func=call.func, args=[call.args[1]], keywords=[]), block_id)
                block.inputs["NUM1"] = [2, numerator_id]
                block.inputs["NUM2"] = [2, denominator_id]
                return block_id
            raise NotImplementedError("math.log() requires 1 or 2 arguments")

        op_map = {
            "sqrt": "sqrt",
            "sin": "sin",
            "cos": "cos",
            "tan": "tan",
            "asin": "asin",
            "acos": "acos",
            "atan": "atan",
            "log10": "log",
            "exp": "e ^",
        }
        op = op_map.get(attr)
        if not op:
            raise NotImplementedError(f"math.{attr} not supported")
        if len(call.args) != 1:
            raise NotImplementedError(f"math.{attr} requires exactly 1 argument")
        return self._compile_mathop(op, call, parent_id)

    # ---------------------------
    # Event decorator handling
    # ---------------------------
    def compile_event_function(self, func: ast.FunctionDef, event: Tuple[str, Dict[str, Any], Dict[str, Any]]):
        opcode, inputs, fields = event
        hat_id, hat_block = self.new_block(opcode, parent=None, top_level=True)
        hat_block.fields.update(fields)
        for input_name, input_expr in inputs.items():
            hat_block.inputs[input_name] = self.input_from_expr(input_expr, hat_id)
        self.record_line(getattr(func, "lineno", None), hat_id)

        body_id = self.compile_body(func.body, hat_id)
        if body_id:
            hat_block.next = body_id
            self.current_target.blocks[body_id].parent = hat_id

    def parse_event_decorator(self, dec: ast.expr) -> Optional[Tuple[str, Dict[str, Any], Dict[str, Any]]]:
        if isinstance(dec, ast.Name):
            name = dec.id
            if name == "when_flag_clicked":
                return ("event_whenflagclicked", {}, {})
            if name == "when_sprite_clicked":
                return ("event_whenthisspriteclicked", {}, {})
            if name == "when_start_as_clone":
                return ("control_start_as_clone", {}, {})

        if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name):
            name = dec.func.id
            if name == "when_key_pressed" and dec.args:
                key = dec.args[0]
                if not isinstance(key, ast.Constant):
                    raise NotImplementedError("when_key_pressed requires a constant key")
                key_value = _normalize_key_option(str(key.value))
                return ("event_whenkeypressed", {}, {"KEY_OPTION": [key_value, None]})
            if name == "when_backdrop_switches_to" and dec.args:
                backdrop = dec.args[0]
                if not isinstance(backdrop, ast.Constant):
                    raise NotImplementedError("when_backdrop_switches_to requires a constant backdrop")
                return ("event_whenbackdropswitchesto", {}, {"BACKDROP": [str(backdrop.value), None]})
            if name == "when_loudness_greater_than" and dec.args:
                return ("event_whengreaterthan", {"VALUE": dec.args[0]}, {"WHENGREATERTHANMENU": ["LOUDNESS", None]})
            if name == "when_timer_greater_than" and dec.args:
                return ("event_whengreaterthan", {"VALUE": dec.args[0]}, {"WHENGREATERTHANMENU": ["TIMER", None]})
            if name == "when_receive" and dec.args:
                msg = dec.args[0]
                if not isinstance(msg, ast.Constant):
                    raise NotImplementedError("when_receive requires a constant message")
                broadcast = self.create_broadcast_primitive(str(msg.value))
                return ("event_whenbroadcastreceived", {}, {"BROADCAST_OPTION": [broadcast[1], broadcast[2]]})

        return None

    def parse_custom_block_decorator(self, func: ast.FunctionDef) -> Optional[Dict[str, Any]]:
        for dec in func.decorator_list:
            if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name) and dec.func.id == "custom_block":
                proccode = None
                warp = False

                if dec.args and isinstance(dec.args[0], ast.Constant):
                    proccode = str(dec.args[0].value)

                for kw in dec.keywords:
                    if kw.arg in {"name", "proccode"} and isinstance(kw.value, ast.Constant):
                        proccode = str(kw.value.value)
                    elif kw.arg == "warp" and isinstance(kw.value, ast.Constant):
                        warp = bool(kw.value.value)

                if not proccode:
                    raise NotImplementedError("custom_block requires a proccode string")

                placeholders = re.findall(r"%[snb]", proccode)
                arg_names = [arg.arg for arg in func.args.args]
                if len(placeholders) != len(arg_names):
                    raise NotImplementedError("custom_block placeholders must match argument count")

                arg_types = []
                for placeholder in placeholders:
                    if placeholder == "%b":
                        arg_types.append("boolean")
                    else:
                        arg_types.append("string_number")

                return {
                    "name": func.name,
                    "proccode": proccode,
                    "warp": warp,
                    "arg_names": arg_names,
                    "arg_types": arg_types,
                }

        return None

    def compile_custom_block_def(self, func: ast.FunctionDef, meta: Dict[str, Any]):
        arg_names = meta["arg_names"]
        arg_types = meta["arg_types"]
        arg_ids = [f"{func.name}_arg_{i}" for i in range(len(arg_names))]
        defaults = [0 if t == "boolean" else "" for t in arg_types]

        self.custom_blocks[func.name] = {
            "proccode": meta["proccode"],
            "warp": meta["warp"],
            "arg_names": arg_names,
            "arg_ids": arg_ids,
            "arg_types": arg_types,
            "defaults": defaults,
        }

        # Prototype block
        proto_id, proto = self.new_block("procedures_prototype")
        proto.shadow = True
        proto.mutation = {
            "tagName": "mutation",
            "children": [],
            "proccode": meta["proccode"],
            "argumentids": json.dumps(arg_ids),
            "argumentnames": json.dumps(arg_names),
            "argumentdefaults": json.dumps(defaults),
            "warp": "true" if meta["warp"] else "false",
        }

        # Definition block
        def_id, def_block = self.new_block("procedures_definition", parent=None, top_level=True)
        def_block.inputs["custom_block"] = [1, proto_id]
        proto.parent = def_id
        self.record_line(getattr(func, "lineno", None), def_id)

        # Compile body with argument reporters
        prev_proc_args = self.proc_arg_types
        self.proc_arg_types = {name: arg_types[i] for i, name in enumerate(arg_names)}
        body_id = self.compile_body(func.body, def_id)
        self.proc_arg_types = prev_proc_args

        if body_id:
            def_block.next = body_id
            self.current_target.blocks[body_id].parent = def_id

    # ---------------------------
    # Compilation entry
    # ---------------------------
    def compile(self, python_code: str) -> Dict[str, Any]:
        tree = ast.parse(python_code)
        self.comment_tokens = self.extract_comments(python_code)

        default_sprite = ScratchTarget("Sprite1", is_stage=False)

        # Pre-pass: collect sprites/stage contexts
        contexts: List[Tuple[ScratchTarget, List[ast.stmt]]] = []
        default_body: List[ast.stmt] = []
        explicit_sprite_count = 0
        context_ranges: Dict[ScratchTarget, Tuple[int, int]] = {}

        for node in tree.body:
            if isinstance(node, ast.With) and node.items:
                item = node.items[0]
                if isinstance(item.context_expr, ast.Call) and isinstance(item.context_expr.func, ast.Name):
                    ctx_name = item.context_expr.func.id
                    if ctx_name == "sprite":
                        sprite_info = self.parse_sprite_call(item.context_expr)
                        target = ScratchTarget(sprite_info["name"], is_stage=False)
                        self.targets.append(target)
                        explicit_sprite_count += 1
                        ctx_start = getattr(node, "lineno", None) or 0
                        ctx_end = getattr(node, "end_lineno", None)
                        if ctx_end is None and node.body:
                            ctx_end = getattr(node.body[-1], "end_lineno", None) or getattr(node.body[-1], "lineno", None)
                        ctx_end = ctx_end or ctx_start
                        context_ranges[target] = (ctx_start, ctx_end)
                        for key, value in sprite_info["props"].items():
                            if key == "x":
                                target.x = value
                            elif key == "y":
                                target.y = value
                            elif key == "size":
                                target.size = value
                            elif key == "direction":
                                target.direction = value
                            elif key == "visible":
                                target.visible = bool(value)
                            elif key == "draggable":
                                target.draggable = bool(value)
                            elif key == "rotation_style":
                                target.rotationStyle = str(value)
                        contexts.append((target, node.body))
                        if sprite_info["costumes"]:
                            for costume in sprite_info["costumes"]:
                                self.add_costume(target, costume, Path(costume).stem, (48, 50))
                        continue
                    if ctx_name == "stage":
                        stage_info = self.parse_stage_call(item.context_expr)
                        contexts.append((self.stage, node.body))
                        ctx_start = getattr(node, "lineno", None) or 0
                        ctx_end = getattr(node, "end_lineno", None)
                        if ctx_end is None and node.body:
                            ctx_end = getattr(node.body[-1], "end_lineno", None) or getattr(node.body[-1], "lineno", None)
                        ctx_end = ctx_end or ctx_start
                        context_ranges[self.stage] = (ctx_start, ctx_end)
                        if stage_info["costumes"]:
                            self.stage.costumes = []
                            for costume in stage_info["costumes"]:
                                self.add_costume(self.stage, costume, Path(costume).stem, (240, 180))
                        continue
            default_body.append(node)

        if not self.stage.costumes:
            self.add_costume(self.stage, str(ASSETS_DIR / "backdrop_white.svg"), "backdrop1", (240, 180))

        if default_body or explicit_sprite_count == 0:
            if not default_sprite.costumes:
                self.add_costume(default_sprite, str(ASSETS_DIR / "sprite_default.svg"), "costume1", (48, 50))
            self.targets.append(default_sprite)
            if default_body:
                contexts.append((default_sprite, default_body))

        default_comment_target = default_sprite if default_sprite in self.targets else self.stage
        comments_by_target: Dict[ScratchTarget, List[Dict[str, Any]]] = {t: [] for t in self.targets}
        for comment in self.comment_tokens:
            line = comment["line"]
            assigned = False
            for target, (start, end) in context_ranges.items():
                if start <= line <= end:
                    comments_by_target.setdefault(target, []).append(comment)
                    assigned = True
                    break
            if not assigned:
                comments_by_target.setdefault(default_comment_target, []).append(comment)

        # Compile each context
        for target, body in contexts:
            self.current_target = target
            self.user_functions = {}
            self.custom_blocks = {}
            self.proc_arg_types = {}
            self.line_to_block = {}
            self.pre_register_lists(body)
            self.warn_likely_list_index_mismatches(body)

            # collect user function defs (no event decorator)
            for stmt in body:
                if isinstance(stmt, ast.FunctionDef):
                    custom_meta = self.parse_custom_block_decorator(stmt)
                    if custom_meta:
                        self.compile_custom_block_def(stmt, custom_meta)
                        continue
                    has_event = any(self.parse_event_decorator(dec) for dec in stmt.decorator_list)
                    if not has_event:
                        self.user_functions[stmt.name] = stmt

            implicit_script: List[ast.stmt] = []
            for stmt in body:
                if isinstance(stmt, ast.FunctionDef):
                    if self.parse_custom_block_decorator(stmt):
                        continue
                    event = None
                    for dec in stmt.decorator_list:
                        event = self.parse_event_decorator(dec)
                        if event:
                            break
                    if event:
                        self.compile_event_function(stmt, event)
                    else:
                        # user function already recorded
                        continue
                else:
                    implicit_script.append(stmt)

            if implicit_script:
                # implicit when_flag_clicked
                hat_id, hat_block = self.new_block("event_whenflagclicked", parent=None, top_level=True)
                body_id = self.compile_body(implicit_script, hat_id)
                if body_id:
                    hat_block.next = body_id
                    self.current_target.blocks[body_id].parent = hat_id

            self.attach_comments(target, comments_by_target.get(target, []))

        # Build project
        project = {
            "targets": [],
            "monitors": [],
            "extensions": sorted(self.extensions_used),
            "meta": {
                "semver": "3.0.0",
                "vm": "0.2.0",
                "agent": "Scratch-Python Compiler",
            },
        }

        if self.embed_source:
            project["meta"]["pythonSource"] = python_code
        if self.warnings:
            project["meta"]["compilerWarnings"] = list(self.warnings)

        for idx, target in enumerate(self.targets):
            target.layerOrder = idx
            target_dict = {
                "isStage": target.is_stage,
                "name": target.name,
                "variables": target.variables,
                "lists": target.lists,
                "broadcasts": self.broadcasts,
                "blocks": {bid: block.to_dict() for bid, block in target.blocks.items()},
                "comments": target.comments,
                "currentCostume": 0,
                "costumes": target.costumes,
                "sounds": target.sounds,
                "volume": target.volume,
                "layerOrder": target.layerOrder,
            }
            if target.is_stage:
                target_dict.update({
                    "tempo": 60,
                    "videoTransparency": 50,
                    "videoState": "on",
                    "textToSpeechLanguage": None,
                })
            else:
                target_dict.update({
                    "visible": target.visible,
                    "x": target.x,
                    "y": target.y,
                    "size": target.size,
                    "direction": target.direction,
                    "draggable": target.draggable,
                    "rotationStyle": target.rotationStyle,
                })
            project["targets"].append(target_dict)

        return project

    def save_sb3(self, project: Dict[str, Any], output_path: str):
        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
            project_json = json.dumps(project, separators=(",", ":"))
            zf.writestr("project.json", project_json)

            for asset_id, content in self.assets.items():
                if content.startswith(b"<svg") or content.startswith(b"<?xml"):
                    ext = "svg"
                elif content.startswith(b"\x89PNG"):
                    ext = "png"
                elif content.startswith(b"RIFF"):
                    ext = "wav"
                else:
                    ext = "svg"
                zf.writestr(f"{asset_id}.{ext}", content)


# ---------------------------
# Block call specs
# ---------------------------

# name -> (opcode, input_map, field_map, extension)
STATEMENT_CALLS: Dict[str, Tuple[str, Dict[str, Any], Dict[str, Any], Optional[str]]] = {
    # motion
    "move": ("motion_movesteps", {"STEPS": 0}, {}, None),
    "turn_right": ("motion_turnright", {"DEGREES": 0}, {}, None),
    "turn_left": ("motion_turnleft", {"DEGREES": 0}, {}, None),
    "go_to": ("motion_goto", {"TO": 0}, {}, None),
    "go_to_xy": ("motion_gotoxy", {"X": 0, "Y": 1}, {}, None),
    "glide_to_xy": ("motion_glidesecstoxy", {"SECS": 0, "X": 1, "Y": 2}, {}, None),
    "point_in_direction": ("motion_pointindirection", {"DIRECTION": 0}, {}, None),
    "point_towards": ("motion_pointtowards", {"TOWARDS": 0}, {}, None),
    "change_x": ("motion_changexby", {"DX": 0}, {}, None),
    "set_x": ("motion_setx", {"X": 0}, {}, None),
    "change_y": ("motion_changeyby", {"DY": 0}, {}, None),
    "set_y": ("motion_sety", {"Y": 0}, {}, None),
    "bounce_on_edge": ("motion_ifonedgebounce", {}, {}, None),
    "set_rotation_style": ("motion_setrotationstyle", {}, {"STYLE": 0}, None),

    # looks
    "print": ("looks_say", {"MESSAGE": 0}, {}, None),
    "say": ("looks_say", {"MESSAGE": 0}, {}, None),
    "say_for_secs": ("looks_sayforsecs", {"MESSAGE": 0, "SECS": 1}, {}, None),
    "think": ("looks_think", {"MESSAGE": 0}, {}, None),
    "think_for_secs": ("looks_thinkforsecs", {"MESSAGE": 0, "SECS": 1}, {}, None),
    "switch_costume": ("looks_switchcostumeto", {"COSTUME": 0}, {}, None),
    "next_costume": ("looks_nextcostume", {}, {}, None),
    "switch_backdrop": ("looks_switchbackdropto", {"BACKDROP": 0}, {}, None),
    "switch_backdrop_and_wait": ("looks_switchbackdroptoandwait", {"BACKDROP": 0}, {}, None),
    "change_size": ("looks_changesizeby", {"CHANGE": 0}, {}, None),
    "set_size": ("looks_setsizeto", {"SIZE": 0}, {}, None),
    "change_effect": ("looks_changeeffectby", {"CHANGE": 1}, {"EFFECT": 0}, None),
    "set_effect": ("looks_seteffectto", {"VALUE": 1}, {"EFFECT": 0}, None),
    "clear_graphic_effects": ("looks_cleargraphiceffects", {}, {}, None),
    "show": ("looks_show", {}, {}, None),
    "hide": ("looks_hide", {}, {}, None),
    "go_to_front": ("looks_gotofrontback", {}, {"FRONT_BACK": 0}, None),
    "go_forward_layers": ("looks_goforwardbackwardlayers", {"NUM": 0}, {"FORWARD_BACKWARD": "forward"}, None),
    "go_backward_layers": ("looks_goforwardbackwardlayers", {"NUM": 0}, {"FORWARD_BACKWARD": "backward"}, None),
    "go_back_layers": ("looks_goforwardbackwardlayers", {"NUM": 0}, {"FORWARD_BACKWARD": "backward"}, None),

    # sound
    "play_sound": ("sound_play", {"SOUND_MENU": 0}, {}, None),
    "play_sound_until_done": ("sound_playuntildone", {"SOUND_MENU": 0}, {}, None),
    "stop_all_sounds": ("sound_stopallsounds", {}, {}, None),
    "change_sound_effect": ("sound_changeeffectby", {"VALUE": 1}, {"EFFECT": 0}, None),
    "set_sound_effect": ("sound_seteffectto", {"VALUE": 1}, {"EFFECT": 0}, None),
    "clear_sound_effects": ("sound_cleareffects", {}, {}, None),
    "change_volume": ("sound_changevolumeby", {"VOLUME": 0}, {}, None),
    "set_volume": ("sound_setvolumeto", {"VOLUME": 0}, {}, None),

    # events
    "broadcast": ("event_broadcast", {"BROADCAST_INPUT": 0}, {}, None),
    "broadcast_and_wait": ("event_broadcastandwait", {"BROADCAST_INPUT": 0}, {}, None),

    # control
    "wait": ("control_wait", {"DURATION": 0}, {}, None),
    "wait_until": ("control_wait_until", {"CONDITION": 0}, {}, None),
    "stop_all": ("control_stop", {}, {"STOP_OPTION": "all"}, None),
    "stop_this_script": ("control_stop", {}, {"STOP_OPTION": "this script"}, None),
    "stop_other_scripts": ("control_stop", {}, {"STOP_OPTION": "other scripts in sprite"}, None),
    "create_clone_of": ("control_create_clone_of", {"CLONE_OPTION": 0}, {}, None),
    "delete_this_clone": ("control_delete_this_clone", {}, {}, None),

    # sensing
    "ask_and_wait": ("sensing_askandwait", {"QUESTION": 0}, {}, None),
    "set_drag_mode": ("sensing_setdragmode", {}, {"DRAG_MODE": 0}, None),
    "reset_timer": ("sensing_resettimer", {}, {}, None),

    # pen (extension)
    "pen_down": ("pen_penDown", {}, {}, "pen"),
    "pen_up": ("pen_penUp", {}, {}, "pen"),
    "pen_clear": ("pen_clear", {}, {}, "pen"),
    "pen_stamp": ("pen_stamp", {}, {}, "pen"),
    "pen_set_color": ("pen_setPenColorToColor", {"COLOR": 0}, {}, "pen"),
    "pen_change_color": ("pen_changePenColorParamBy", {"COLOR_PARAM": 0, "VALUE": 1}, {}, "pen"),
    "pen_set_color_param": ("pen_setPenColorParamTo", {"COLOR_PARAM": 0, "VALUE": 1}, {}, "pen"),
    "pen_change_size": ("pen_changePenSizeBy", {"SIZE": 0}, {}, "pen"),
    "pen_set_size": ("pen_setPenSizeTo", {"SIZE": 0}, {}, "pen"),

    # data
    "show_variable": ("data_showvariable", {}, {"VARIABLE": 0}, None),
    "hide_variable": ("data_hidevariable", {}, {"VARIABLE": 0}, None),
    "show_list": ("data_showlist", {}, {"LIST": 0}, None),
    "hide_list": ("data_hidelist", {}, {"LIST": 0}, None),
}

REPORTER_CALLS: Dict[str, Tuple[str, Dict[str, Any], Dict[str, Any], Optional[str]]] = {
    # motion
    "x_position": ("motion_xposition", {}, {}, None),
    "y_position": ("motion_yposition", {}, {}, None),
    "direction": ("motion_direction", {}, {}, None),

    # looks
    "size": ("looks_size", {}, {}, None),
    "costume_number": ("looks_costumenumbername", {}, {"NUMBER_NAME": "number"}, None),
    "costume_name": ("looks_costumenumbername", {}, {"NUMBER_NAME": "name"}, None),
    "backdrop_number": ("looks_backdropnumbername", {}, {"NUMBER_NAME": "number"}, None),
    "backdrop_name": ("looks_backdropnumbername", {}, {"NUMBER_NAME": "name"}, None),

    # sound
    "volume": ("sound_volume", {}, {}, None),

    # sensing
    "touching": ("sensing_touchingobject", {"TOUCHINGOBJECTMENU": 0}, {}, None),
    "touching_color": ("sensing_touchingcolor", {"COLOR": 0}, {}, None),
    "color_touching_color": ("sensing_coloristouchingcolor", {"COLOR": 0, "COLOR2": 1}, {}, None),
    "distance_to": ("sensing_distanceto", {"DISTANCETOMENU": 0}, {}, None),
    "of": ("sensing_of", {"OBJECT": 1}, {"PROPERTY": 0}, None),
    "answer": ("sensing_answer", {}, {}, None),
    "key_pressed": ("sensing_keypressed", {"KEY_OPTION": 0}, {}, None),
    "mouse_down": ("sensing_mousedown", {}, {}, None),
    "mouse_x": ("sensing_mousex", {}, {}, None),
    "mouse_y": ("sensing_mousey", {}, {}, None),
    "loudness": ("sensing_loudness", {}, {}, None),
    "timer": ("sensing_timer", {}, {}, None),
    "current_time": ("sensing_current", {}, {"CURRENTMENU": 0}, None),
    "days_since_2000": ("sensing_dayssince2000", {}, {}, None),
    "username": ("sensing_username", {}, {}, None),

    # list reporters
    "list_length": ("data_lengthoflist", {}, {"LIST": 0}, None),
    "list_item": ("data_itemoflist", {"INDEX": 1}, {"LIST": 0}, None),
    "list_contains": ("data_listcontainsitem", {"ITEM": 1}, {"LIST": 0}, None),
    "list_item_index": ("data_itemnumoflist", {"ITEM": 1}, {"LIST": 0}, None),
}


# ---------------------------
# Convenience wrappers
# ---------------------------

def compile_code(python_code: str, output_path: str) -> Dict[str, Any]:
    compiler = SB3Compiler(embed_source=True)
    project = compiler.compile(python_code)
    compiler.save_sb3(project, output_path)

    return {
        "success": True,
        "output_path": output_path,
        "block_count": sum(len(t.blocks) for t in compiler.targets),
        "asset_count": len(compiler.assets),
        "warnings": list(compiler.warnings),
        "project": project,
    }


def compile_file(input_path: str, output_path: str) -> Dict[str, Any]:
    with open(input_path, "r", encoding="utf-8") as f:
        python_code = f.read()
    return compile_code(python_code, output_path)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Compile Scratch-Python to SB3")
    parser.add_argument("input", nargs="?", help="Input Python file (or - for stdin)")
    parser.add_argument("-o", "--output", default="output.sb3", help="Output SB3 file")
    parser.add_argument("-c", "--code", help="Python code to compile")

    args = parser.parse_args()

    if args.code:
        result = compile_code(args.code, args.output)
    elif args.input:
        if args.input == "-":
            python_code = sys.stdin.read()
            result = compile_code(python_code, args.output)
        else:
            result = compile_file(args.input, args.output)
    else:
        parser.print_help()
        sys.exit(1)

    if result["success"]:
        print("Compiled successfully!")
        print(f"  Output: {result['output_path']}")
        print(f"  Blocks: {result['block_count']}")
        print(f"  Assets: {result['asset_count']}")
        for warning in result.get("warnings", []):
            print(f"  Warning: {warning}")
    else:
        print("Compilation failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
