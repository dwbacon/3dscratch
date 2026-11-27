#!/usr/bin/env python3
"""
scratchpy compiler: Python DSL -> Scratch 3 (.sb3)

Pipeline
  1. frontend   parse the main file + `import`ed modules, collect sprites/stage,
                library functions and UPPER_CASE compile-time constants
  2. lowering   (lowering.py) rewrite Python into Scratch-shaped Python
  3. typing     infer which variables hold strings so `+` becomes join
  4. backend    emit Scratch blocks, data lists, assets, layout
"""

import ast
import copy
import io
import json
import math
import re
import sys
import tokenize
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from compiler.errors import CompileError
    from compiler.assets import AssetStore
    from compiler.consteval import ConstEvaluator, NotConstant, scratch_value
    from compiler.packing import pack_lists, finalize_load_vars, short_local_names, read_pragma, compress_block_ids, drop_obscured_shadows, LOAD_NAMES
    from compiler.lowering import (ProcInfo, Lowerer, NameUse, names_in, localize, call_graph,
                                   recursive_groups, add_recursion_frames, fold_call_temps)
else:
    from .errors import CompileError
    from .assets import AssetStore
    from .consteval import ConstEvaluator, NotConstant, scratch_value
    from .packing import pack_lists, finalize_load_vars, short_local_names, read_pragma, compress_block_ids, drop_obscured_shadows, LOAD_NAMES
    from .lowering import (ProcInfo, Lowerer, NameUse, names_in, localize, call_graph,
                           recursive_groups, add_recursion_frames, fold_call_temps)

SCRIPT_DIR = Path(__file__).parent.absolute()
PROJECT_DIR = SCRIPT_DIR.parent
ASSETS_DIR = PROJECT_DIR / "assets"

RAD = 180.0 / math.pi
AUTO_COMPACT_BYTES = 4 * 1024 * 1024  # pack="auto" adds short locals + dropped shadows above this
DATA_LIST_COPY_THRESHOLD = 16   # mutable constant lists bigger than this are restored from a hidden data list


_B36 = "0123456789abcdefghijklmnopqrstuvwxyz"
_B62 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
_ID_LEAD = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _b36(n: int) -> str:
    """Base-36 with a "~" lead (kept for target tags and other non-block ids)."""
    out = ""
    while True:
        n, r = divmod(n, 36)
        out = _B36[r] + out
        if n == 0:
            return "~" + out


def _short_id(n: int, lead: str = _ID_LEAD) -> str:
    """Shortest id for counter n >= 0: one char from `lead`, then base 62.

    Lossless size win: block ids are referenced tens of thousands of times. The
    lead is never a digit, so ids are never integer-like (JavaScript objects
    iterate integer-like keys first, which would reorder scripts), and block ids
    (uppercase lead) never equal variable/list ids (lowercase "v"/"l" lead).
    """
    n, r = divmod(n, len(lead))
    out = lead[r]
    while n:
        n -= 1
        n, r2 = divmod(n, 62)
        out += _B62[r2]
    return out


def _cjson(value: Any) -> str:
    """Compact JSON for mutation strings (argumentids etc.)."""
    return json.dumps(value, separators=(",", ":"))


_ID_FIELDS = {"VARIABLE", "LIST", "BROADCAST_OPTION"}
class SB3Block:
    """Represents a single Scratch block."""

    __slots__ = ("id", "opcode", "inputs", "fields", "next", "parent", "shadow", "topLevel", "x", "y", "mutation")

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
        # Lossless compaction: the VM treats missing inputs/fields as empty and
        # missing next/shadow/topLevel as null/false. `parent` must always be
        # present (the VM walks parents until it meets an explicit null).
        result: Dict[str, Any] = {"opcode": self.opcode, "parent": self.parent}
        if self.next is not None:
            result["next"] = self.next
        if self.inputs:
            result["inputs"] = self.inputs
        if self.fields:
            # ["this script", null] -> ["this script"]: the VM only sets a field id
            # when one is given; variable/list/broadcast fields keep theirs.
            result["fields"] = {k: ([v[0]] if isinstance(v, list) and len(v) == 2 and v[1] is None
                                    and k not in _ID_FIELDS else v)
                                for k, v in self.fields.items()}
        if self.shadow:
            result["shadow"] = True
        if self.topLevel:
            result["topLevel"] = True
            result["x"] = self.x or 0
            result["y"] = self.y or 0
        if self.mutation is not None and not (self.opcode == "control_stop" and self.mutation.get("hasnext") == "false"):
            # control_stop without a mutation is a cap block, the same as hasnext="false"
            result["mutation"] = self.mutation
        return result


# ---------------------------------------------------------------------------
# Menu normalisation
# ---------------------------------------------------------------------------

def _normalize_space(value: str) -> str:
    return " ".join(value.strip().lower().replace("_", " ").replace("-", " ").split())


def _normalize_key_option(value: str) -> str:
    v = _normalize_space(value)
    aliases = {"left": "left arrow", "right": "right arrow", "up": "up arrow", "down": "down arrow",
               "spacebar": "space"}
    if v in aliases:
        return aliases[v]
    if v in {"left arrow", "right arrow", "up arrow", "down arrow", "space", "any", "enter"}:
        return v
    return value


def _normalize_mouse_value(value: str) -> str:
    v = _normalize_space(value)
    if v in {"mouse", "mouse pointer"}:
        return "_mouse_"
    if v in {"stage", "_stage_"}:
        return "_stage_"
    return value


def _normalize_clone_option(value: str) -> str:
    return "_myself_" if _normalize_space(value) in {"myself", "_myself_"} else value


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
    return v if v in {"last", "random", "all"} else None


def _normalize_pen_param(value: str) -> str:
    v = _normalize_space(value)
    return {"hue": "color", "color": "color", "sat": "saturation", "saturation": "saturation",
            "bright": "brightness", "brightness": "brightness", "alpha": "transparency",
            "transparent": "transparency", "transparency": "transparency"}.get(v, value)


TTS_VOICES = ("ALTO", "TENOR", "SQUEAK", "GIANT", "KITTEN")
TTS_LANGUAGES = {
    "ar": "arabic", "zh-cn": "chinese", "da": "danish", "nl": "dutch", "en": "english", "fr": "french",
    "de": "german", "hi": "hindi", "is": "icelandic", "it": "italian", "ja": "japanese", "ko": "korean",
    "nb": "norwegian", "pl": "polish", "pt-br": "portuguese (brazilian)", "pt": "portuguese", "ro": "romanian",
    "ru": "russian", "es": "spanish", "es-419": "spanish (latin american)", "sv": "swedish", "tr": "turkish",
    "cy": "welsh",
}


def _normalize_tts_voice(value: str) -> str:
    v = value.strip().upper()
    return v if v in TTS_VOICES else value


def _normalize_tts_language(value: str) -> str:
    v = value.strip().lower().replace("_", "-")
    if v in TTS_LANGUAGES:
        return v
    by_name = {name: code for code, name in TTS_LANGUAGES.items()}
    by_name.update({"chinese (mandarin)": "zh-cn", "mandarin": "zh-cn", "zh": "zh-cn", "brazilian": "pt-br"})
    return by_name.get(v, value)


MENU_INPUT_SPECS: Dict[str, Dict[str, Tuple[str, str, Optional[Callable[[str], str]]]]] = {
    "motion_goto": {"TO": ("motion_goto_menu", "TO", _normalize_goto_option)},
    "motion_glideto": {"TO": ("motion_glideto_menu", "TO", _normalize_goto_option)},
    "motion_pointtowards": {"TOWARDS": ("motion_pointtowards_menu", "TOWARDS", _normalize_mouse_value)},
    "looks_switchcostumeto": {"COSTUME": ("looks_costume", "COSTUME", None)},
    "looks_switchbackdropto": {"BACKDROP": ("looks_backdrops", "BACKDROP", None)},
    "looks_switchbackdroptoandwait": {"BACKDROP": ("looks_backdrops", "BACKDROP", None)},
    "sound_play": {"SOUND_MENU": ("sound_sounds_menu", "SOUND_MENU", None)},
    "sound_playuntildone": {"SOUND_MENU": ("sound_sounds_menu", "SOUND_MENU", None)},
    "pen_changePenColorParamBy": {"COLOR_PARAM": ("pen_menu_colorParam", "colorParam", _normalize_pen_param)},
    "pen_setPenColorParamTo": {"COLOR_PARAM": ("pen_menu_colorParam", "colorParam", _normalize_pen_param)},
    "control_create_clone_of": {"CLONE_OPTION": ("control_create_clone_of_menu", "CLONE_OPTION", _normalize_clone_option)},
    "sensing_touchingobject": {"TOUCHINGOBJECTMENU": ("sensing_touchingobjectmenu", "TOUCHINGOBJECTMENU", _normalize_touching_option)},
    "sensing_distanceto": {"DISTANCETOMENU": ("sensing_distancetomenu", "DISTANCETOMENU", _normalize_mouse_value)},
    "sensing_keypressed": {"KEY_OPTION": ("sensing_keyoptions", "KEY_OPTION", _normalize_key_option)},
    "sensing_of": {"OBJECT": ("sensing_of_object_menu", "OBJECT", _normalize_mouse_value)},
    "text2speech_setVoice": {"VOICE": ("text2speech_menu_voices", "voices", _normalize_tts_voice)},
    "text2speech_setLanguage": {"LANGUAGE": ("text2speech_menu_languages", "languages", _normalize_tts_language)},
}

# Inputs that take a boolean (hexagonal) reporter.
BOOLEAN_INPUTS = {"CONDITION", "OPERAND", "OPERAND1", "OPERAND2"}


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
        self.current_costume = 0
        self._var_counter = 0
        self._list_counter = 0
        self._var_by_name: Dict[str, str] = {}
        ScratchTarget._count = getattr(ScratchTarget, "_count", 0) + 1
        self._tag = "" if is_stage else "." + _b36(ScratchTarget._count)[1:]
        self._list_by_name: Dict[str, str] = {}

    def _safe(self) -> str:
        return re.sub(r"[^A-Za-z0-9]", "_", self.name)

    def add_variable(self, name: str, initial: Any = 0) -> str:
        if name in self._var_by_name:
            return self._var_by_name[name]
        self._var_counter += 1
        ScratchTarget._ids = getattr(ScratchTarget, "_ids", 0) + 1
        var_id = _short_id(ScratchTarget._ids - 1, "v")
        self.variables[var_id] = [name, initial]
        self._var_by_name[name] = var_id
        return var_id

    def add_list(self, name: str, initial: Optional[List[Any]] = None) -> str:
        if name in self._list_by_name:
            list_id = self._list_by_name[name]
            if initial:
                self.lists[list_id][1] = list(initial)
            return list_id
        self._list_counter += 1
        ScratchTarget._ids = getattr(ScratchTarget, "_ids", 0) + 1
        list_id = _short_id(ScratchTarget._ids - 1, "l")
        self.lists[list_id] = [name, list(initial or [])]
        self._list_by_name[name] = list_id
        return list_id

    def get_var_id(self, name: str) -> Optional[str]:
        return self._var_by_name.get(name)

    def get_list_id(self, name: str) -> Optional[str]:
        return self._list_by_name.get(name)

    def is_list(self, name: str) -> bool:
        return name in self._list_by_name


class ContextPlan:
    """Everything the backend needs for one target."""

    def __init__(self, target: ScratchTarget, body: List[ast.stmt], kind: str):
        self.target = target
        self.body = body
        self.kind = kind  # "stage" | "sprite" | "default"
        self.procs: Dict[str, ProcInfo] = {}
        self.events: List[Tuple[ast.FunctionDef, Tuple, List[ast.stmt]]] = []
        self.event_defs: List[Tuple[ast.FunctionDef, Tuple]] = []
        self.implicit: List[ast.stmt] = []
        self.list_names: Set[str] = set()
        self.costume_specs: List[Any] = []
        self.sound_specs: List[Any] = []
        self.node: Optional[ast.AST] = None
        self.declarations: List[Tuple[str, ast.expr]] = []   # declare(name=value): stored initial values


IGNORED_MODULES = {"math", "random", "scratch", "scratchpy", "typing", "__future__"}
YIELDING_CALLS = {"wait", "wait_until", "glide_to_xy", "glide_to", "say_for_secs", "think_for_secs",
                  "ask_and_wait", "broadcast_and_wait", "play_sound_until_done", "switch_backdrop_and_wait",
                  "speak_and_wait", "speak"}
STRING_REPORTERS = {"str", "answer", "username", "costume_name", "backdrop_name", "chr", "join", "letter_of"}
BOOLEAN_REPORTERS = {"touching", "touching_color", "color_touching_color", "key_pressed", "mouse_down",
                     "list_contains", "contains"}


class SB3Compiler:
    """Compiles the Python DSL to a Scratch 3 project."""

    def __init__(self, embed_source: bool = True, search_dirs: Optional[List[Path]] = None,
                 pack: Optional[str] = None, short_locals: Optional[bool] = None,
                 drop_shadows: Optional[bool] = None):
        """pack: "auto" (default: pack big constant lists when that saves >= 64 KB),
        "on" or "off". short_locals: name function locals `var` instead of `func.var`.
        None means: use the main file's `# scratchpy: ...` pragma, else the default."""
        if pack not in (None, "auto", "on", "off"):
            raise ValueError("pack must be 'auto', 'on' or 'off'")
        self.pack = pack
        self.short_locals = short_locals
        self.drop_shadows = drop_shadows
        self.pack_report: Dict[str, Any] = {}
        self.block_id_counter = 0
        self.comment_id_counter = 0
        self.embed_source = embed_source
        self.extra_search_dirs = [Path(p) for p in (search_dirs or [])]
        self.broadcasts: Dict[str, str] = {}
        self.extensions_used: set = set()
        self.targets: List[ScratchTarget] = []
        ScratchTarget._ids = 0  # variable/list id counter (ids are unique project-wide)
        self.stage = ScratchTarget("Stage", is_stage=True)
        self.targets.append(self.stage)
        self.current_target: ScratchTarget = None
        self.proc_arg_types: Dict[str, str] = {}
        self.current_procs: Dict[str, ProcInfo] = {}
        self.line_to_block: Dict[int, str] = {}
        self.global_variables: Dict[str, str] = {}
        self.global_lists: Dict[str, str] = {}
        self.statement_start_block: Optional[str] = None
        self.warnings: List[str] = []
        self._warning_keys: set = set()
        self.sources: Dict[str, str] = {}
        self.filename = "<source>"
        self.asset_store = AssetStore([ASSETS_DIR.parent])
        self.consteval = ConstEvaluator(self.asset_store)
        self.constants: Dict[str, Any] = {}
        self.const_lists: Dict[str, List[Any]] = {}
        self.string_names: Set[str] = set()
        self.string_lists: Set[str] = set()
        self.mutated_lists: Set[str] = set()
        self.program_stores: Counter = Counter()
        self.global_names: Set[str] = set()
        self.data_list_names: Set[str] = set()
        self.compile_time_only: Set[str] = set()
        self.stats: Dict[str, Any] = {}
        self._current_unit = None
        self._unit_block_counts: Dict[str, int] = {}
        self._index_alias: Dict[str, str] = {}
        self._local_aliased: Set[str] = set()

    # ------------------------------------------------------------------
    # Small helpers
    # ------------------------------------------------------------------

    @property
    def assets(self) -> Dict[str, bytes]:
        return self.asset_store.files

    def warn(self, key: Tuple[Any, ...], message: str):
        if key in self._warning_keys:
            return
        self._warning_keys.add(key)
        self.warnings.append(message)

    def error(self, message: str, node: Optional[ast.AST] = None) -> CompileError:
        return CompileError(message, node, getattr(node, "_scratchpy_file", None) or self.filename)

    def generate_block_id(self) -> str:
        self.block_id_counter += 1
        return _short_id(self.block_id_counter - 1)

    def new_block(self, opcode: str, parent: Optional[str] = None, top_level: bool = False) -> Tuple[str, SB3Block]:
        block_id = self.generate_block_id()
        block = SB3Block(block_id, opcode)
        block.parent = parent
        block.topLevel = top_level
        self.current_target.blocks[block_id] = block
        return block_id, block

    def link(self, prev_block_id: Optional[str], block_id: str):
        if prev_block_id:
            self.current_target.blocks[prev_block_id].next = block_id

    @staticmethod
    def num(value: Any) -> List[Any]:
        v = scratch_value(value)
        return [4, str(v)]

    @staticmethod
    def text(value: Any) -> List[Any]:
        return [10, str(scratch_value(value))]

    def create_number_primitive(self, value: Any) -> List[Any]:
        return self.num(value)

    def create_text_primitive(self, value: Any) -> List[Any]:
        return self.text(value)

    def create_broadcast_primitive(self, name: str) -> List[Any]:
        msg_id = self.broadcasts.get(name)
        if not msg_id:
            msg_id = f"broadcast_{len(self.broadcasts) + 1}"
            self.broadcasts[name] = msg_id
        return [11, name, msg_id]

    # ------------------------------------------------------------------
    # Variables & lists
    # ------------------------------------------------------------------

    def resolve_variable_id(self, name: str, initial: Any = 0) -> str:
        if name in self.global_variables:
            return self.global_variables[name]
        if self.current_target.is_stage:
            var_id = self.current_target.add_variable(name, initial)
            self.global_variables[name] = var_id
            return var_id
        if self.current_target.is_list(name) or name in self.global_lists:
            raise CompileError(f"'{name}' is a list here; it can't also be used as a plain variable")
        return self.current_target.add_variable(name, initial)

    def resolve_list_id(self, name: str, initial: Optional[List[Any]] = None) -> str:
        if name in self.global_lists:
            list_id = self.global_lists[name]
            if initial:
                self.stage.add_list(name, initial)
            return list_id
        if self.current_target.is_stage:
            list_id = self.current_target.add_list(name, initial)
            self.global_lists[name] = list_id
            return list_id
        return self.current_target.add_list(name, initial)

    def is_list_name(self, name: str) -> bool:
        return name in self.global_lists or self.current_target.is_list(name)

    def get_list_id(self, name: str) -> Optional[str]:
        if name in self.global_lists:
            return self.global_lists[name]
        return self.current_target.get_list_id(name)

    def list_field(self, name: str) -> List[Any]:
        if name in self.const_lists and name not in self.global_lists:
            self.global_lists[name] = self.stage.add_list(name, self.const_lists[name])
        if not self.is_list_name(name):
            self.resolve_list_id(name, [])
        return [name, self.get_list_id(name)]

    # ------------------------------------------------------------------
    # Frontend: modules, contexts, constants
    # ------------------------------------------------------------------

    def _tag(self, tree: ast.AST, filename: str):
        for node in ast.walk(tree):
            node._scratchpy_file = filename

    def _parse(self, code: str, filename: str) -> ast.Module:
        try:
            tree = ast.parse(code, filename=filename)
        except SyntaxError as e:
            err = CompileError(f"syntax error: {e.msg}", None, filename)
            err.lineno, err.col = e.lineno, (e.offset or 1) - 1
            raise err
        self.sources[filename] = code
        self._tag(tree, filename)
        return tree

    def _resolve_module(self, dotted: str, from_file: str, level: int, node: ast.AST) -> Path:
        rel = Path(*dotted.split(".")) if dotted else Path()
        bases: List[Path] = []
        if from_file and from_file != "<source>":
            base = Path(from_file).resolve().parent
            for _ in range(max(0, level - 1)):
                base = base.parent
            bases.append(base)
        bases += self.extra_search_dirs + [PROJECT_DIR, PROJECT_DIR / "lib"]
        for base in bases:
            for candidate in (base / rel.with_suffix(".py"), base / rel / "__init__.py"):
                if candidate.is_file():
                    return candidate.resolve()
        raise self.error(f"cannot find module '{dotted}' (looked in {', '.join(str(b) for b in bases)})", node)

    def load_program(self, code: str, filename: str):
        """Parse the main file and all imports into contexts + library + constants."""
        self.library: Dict[str, ast.FunctionDef] = {}
        self.contexts: List[ContextPlan] = []
        self.default_body: List[ast.stmt] = []
        self.const_candidates: List[Tuple[str, ast.expr, ast.AST, bool]] = []
        self._loaded_modules: Set[Path] = set()
        self._all_trees: List[ast.Module] = []
        main = self._parse(code, filename)
        self.comment_tokens = self.extract_comments(code)
        self._process_module(main, filename, is_main=True)

    def _process_module(self, tree: ast.Module, filename: str, is_main: bool):
        self._all_trees.append(tree)
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                self._handle_import(node, filename)
                continue
            if isinstance(node, ast.With) and node.items:
                ctx = node.items[0].context_expr
                if isinstance(ctx, ast.Call) and isinstance(ctx.func, ast.Name) and ctx.func.id in ("sprite", "stage"):
                    self._add_context(node, ctx)
                    continue
            if isinstance(node, ast.FunctionDef):
                if any(self.parse_event_decorator(d) for d in node.decorator_list):
                    if not is_main:
                        raise self.error("event handlers in imported modules must be inside a `with sprite(...)` block", node)
                    self.default_body.append(node)
                else:
                    if node.name in self.library and getattr(self.library[node.name], "_scratchpy_file", None) != filename:
                        self.warn(("dup-func", node.name), f"function {node.name}() is defined in more than one module; using the one in {filename}")
                    self.library[node.name] = node
                continue
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                target = node.targets[0] if isinstance(node, ast.Assign) and len(node.targets) == 1 else getattr(node, "target", None)
                if isinstance(target, ast.Name) and target.id.isupper() and node.value is not None:
                    self.const_candidates.append((target.id, node.value, node, is_main))
                    continue
                if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Tuple) and isinstance(node.value, ast.Tuple) \
                        and all(isinstance(t, ast.Name) and t.id.isupper() for t in node.targets[0].elts) \
                        and len(node.targets[0].elts) == len(node.value.elts):
                    for t, v in zip(node.targets[0].elts, node.value.elts):
                        self.const_candidates.append((t.id, v, node, is_main))
                    continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue  # docstring
            if not is_main:
                raise self.error("imported modules may only contain functions, UPPER_CASE constants and sprite blocks", node)
            self.default_body.append(node)

    def _handle_import(self, node: ast.AST, filename: str):
        if isinstance(node, ast.Import):
            mods = [(a.name, 0) for a in node.names]
        else:
            mods = [(node.module or "", node.level)]
            if node.module and node.module.split(".")[0] in IGNORED_MODULES:
                return
            if any(a.name != "*" for a in node.names) and node.module not in IGNORED_MODULES:
                pass  # `from x import a, b` is treated like `from x import *`
        for dotted, level in mods:
            if dotted.split(".")[0] in IGNORED_MODULES:
                continue
            path = self._resolve_module(dotted, filename, level, node)
            if path in self._loaded_modules:
                continue
            self._loaded_modules.add(path)
            code = path.read_text(encoding="utf-8")
            tree = self._parse(code, str(path))
            self._process_module(tree, str(path), is_main=False)

    def _add_context(self, node: ast.With, call: ast.Call):
        if call.func.id == "sprite":
            info = self.parse_sprite_call(call)
            target = ScratchTarget(info["name"], is_stage=False)
            if any(t.name == target.name for t in self.targets):
                raise self.error(f"two sprites are named {target.name!r}", node)
            for key, value in info["props"].items():
                if key == "visible":
                    target.visible = bool(value)
                elif key == "draggable":
                    target.draggable = bool(value)
                elif key == "rotation_style":
                    target.rotationStyle = str(value)
                else:
                    setattr(target, key, value)
            self.targets.append(target)
            plan = ContextPlan(target, node.body, "sprite")
            plan.costume_specs = info["costumes"]
            plan.sound_specs = info["sounds"]
        else:
            info = self.parse_stage_call(call)
            existing = [c for c in self.contexts if c.target is self.stage]
            if existing:
                existing[0].body = existing[0].body + node.body
                if info["costumes"]:
                    existing[0].costume_specs = info["costumes"]
                existing[0].sound_specs += info["sounds"]
                return
            plan = ContextPlan(self.stage, node.body, "stage")
            plan.costume_specs = info["costumes"]
            plan.sound_specs = info["sounds"]
        plan.node = node
        plan.range = (node.lineno, getattr(node, "end_lineno", node.lineno), getattr(node, "_scratchpy_file", None))
        self.contexts.append(plan)

    def _asset_list(self, value: ast.expr, kind: str) -> List[Any]:
        if not isinstance(value, (ast.List, ast.Tuple)):
            raise self.error(f"{kind}= must be a list", value)
        out = []
        for elt in value.elts:
            v = self.consteval.evaluate(elt)
            if v is NotConstant:
                raise self.error(f"{kind} entries must be constant strings or (name, path) tuples", elt)
            out.append((v, elt))
        return out

    def parse_sprite_call(self, call: ast.Call) -> Dict[str, Any]:
        name = "Sprite"
        if call.args and isinstance(call.args[0], ast.Constant):
            name = str(call.args[0].value)
        costumes, sounds, props = [], [], {}
        for kw in call.keywords:
            if kw.arg == "name" and isinstance(kw.value, ast.Constant):
                name = str(kw.value.value)
            elif kw.arg == "costumes":
                costumes = self._asset_list(kw.value, "costumes")
            elif kw.arg == "sounds":
                sounds = self._asset_list(kw.value, "sounds")
            elif kw.arg in {"x", "y", "size", "direction", "visible", "draggable", "rotation_style"}:
                v = self.consteval.evaluate(kw.value)
                if v is NotConstant:
                    raise self.error(f"sprite {kw.arg}= must be a constant", kw.value)
                props[kw.arg] = v
            else:
                raise self.error(f"unknown sprite() option {kw.arg}=", kw.value)
        return {"name": name, "costumes": costumes, "sounds": sounds, "props": props}

    def parse_stage_call(self, call: ast.Call) -> Dict[str, Any]:
        costumes, sounds = [], []
        for kw in call.keywords:
            if kw.arg in ("costumes", "backdrops"):
                costumes = self._asset_list(kw.value, "backdrops")
            elif kw.arg == "sounds":
                sounds = self._asset_list(kw.value, "sounds")
            else:
                raise self.error(f"unknown stage() option {kw.arg}=", kw.value)
        return {"costumes": costumes, "sounds": sounds}

    def _resolve_constants(self):
        for tree in self._all_trees:
            for n in ast.walk(tree):
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                    self.program_stores[n.id] += 1
        for name, value, node, is_main in self.const_candidates:
            if self.program_stores[name] != 1:
                if is_main:
                    self.default_body.append(node)
                    continue
                raise self.error(f"{name} is assigned more than once, so it can't be a module-level constant", node)
            v = self.consteval.evaluate(value)
            if v is NotConstant:
                if is_main:
                    self.default_body.append(node)
                    continue
                raise self.error(f"module-level {name} must be a compile-time constant", node)
            if isinstance(v, (list, tuple)):
                if not ConstEvaluator.is_flat_list(v):
                    # Nested data (e.g. tables of tuples) is usable by other constants at
                    # compile time but can't exist at runtime: Scratch lists are flat.
                    self.consteval.constants[name] = v
                    self.compile_time_only.add(name)
                    continue
                self.const_lists[name] = [scratch_value(x) for x in v]
                self.consteval.constants[name] = list(v)
            elif ConstEvaluator.is_scalar(v):
                self.constants[name] = v
                self.consteval.constants[name] = v
            else:
                raise self.error(f"{name}: unsupported constant type {type(v).__name__}", node)

    # ------------------------------------------------------------------
    # Comments
    # ------------------------------------------------------------------

    def generate_comment_id(self) -> str:
        self.comment_id_counter += 1
        return f"comment_{self.comment_id_counter}"

    def extract_comments(self, python_code: str) -> List[Dict[str, Any]]:
        comments = []
        try:
            for token in tokenize.generate_tokens(io.StringIO(python_code).readline):
                if token.type == tokenize.COMMENT:
                    text = token.string.lstrip("#").strip()
                    if text:
                        comments.append({"line": token.start[0], "text": text})
        except (tokenize.TokenError, IndentationError):
            pass
        return comments

    def record_line(self, node: Optional[ast.AST], block_id: Optional[str]):
        if node is None or not block_id:
            return
        if getattr(node, "_scratchpy_file", self.filename) != self.filename:
            return
        lineno = getattr(node, "lineno", None)
        if lineno and lineno not in self.line_to_block:
            self.line_to_block[lineno] = block_id

    def attach_comments(self, target: ScratchTarget, comments: List[Dict[str, Any]]):
        if not comments:
            return
        sorted_lines = sorted(self.line_to_block.keys())
        floating = 0
        for comment in comments:
            block_id = self.line_to_block.get(comment["line"])
            if not block_id:
                for candidate in sorted_lines:
                    if candidate > comment["line"]:
                        block_id = self.line_to_block[candidate]
                        break
            if block_id and block_id not in target.blocks:
                block_id = None
            top = self._top_of(target, block_id) if block_id else None
            x = (top.x or 0) + 420 if top else -400
            y = (top.y or 0) if top else floating * 80
            target.comments[self.generate_comment_id()] = {
                "blockId": block_id, "x": x, "y": y, "width": 220, "height": 60,
                "minimized": block_id is not None, "text": comment["text"],
            }
            if block_id is None:
                floating += 1

    @staticmethod
    def _top_of(target: ScratchTarget, block_id: str) -> Optional[SB3Block]:
        seen = set()
        b = target.blocks.get(block_id)
        while b is not None and b.parent and b.id not in seen:
            seen.add(b.id)
            b = target.blocks.get(b.parent)
        return b

    # ------------------------------------------------------------------
    # Typing
    # ------------------------------------------------------------------

    def is_str_expr(self, node: ast.expr) -> bool:
        if isinstance(node, ast.Constant):
            return isinstance(node.value, str)
        if isinstance(node, ast.JoinedStr):
            return True
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return self.is_str_expr(node.left) or self.is_str_expr(node.right)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
            return self.is_str_expr(node.left)
        if isinstance(node, ast.Name):
            if node.id in self.proc_arg_types:
                return node.id in self._current_str_params
            if node.id in self.constants:
                return isinstance(self.constants[node.id], str)
            return node.id in self.string_names
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in STRING_REPORTERS:
                return True
            if node.func.id in ("current_time",):
                return False
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            name = node.value.id
            if self.is_list_name(name) or name in self.const_lists:
                return name in self.string_lists
            return True  # letter of
        if isinstance(node, ast.Subscript):
            return True
        return False

    def infer_string_names(self, plans: List[ContextPlan]):
        """Greatest-fixed-point inference of variables that only ever hold strings."""
        assigns: Dict[str, List[Tuple[str, ast.expr]]] = {}
        list_items: Dict[str, List[ast.expr]] = {}

        def visit(stmts):
            for n in ast.walk(ast.Module(body=stmts, type_ignores=[])):
                if isinstance(n, ast.Assign) and len(n.targets) == 1:
                    t = n.targets[0]
                    if isinstance(t, ast.Name):
                        if isinstance(n.value, ast.List):
                            list_items.setdefault(t.id, []).extend(n.value.elts)
                        else:
                            assigns.setdefault(t.id, []).append(("=", n.value))
                    elif isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name):
                        list_items.setdefault(t.value.id, []).append(n.value)
                elif isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name):
                    assigns.setdefault(n.target.id, []).append(("+=", n.value))
                elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name):
                    if n.func.attr == "append" and n.args:
                        list_items.setdefault(n.func.value.id, []).append(n.args[0])
                    elif n.func.attr == "insert" and len(n.args) == 2:
                        list_items.setdefault(n.func.value.id, []).append(n.args[1])

        for plan in plans:
            for info in plan.procs.values():
                visit(info.lowered)
            for _f, _e, body in plan.events:
                visit(body)
            visit(plan.implicit)
        for name, values in self.const_lists.items():
            if values and all(isinstance(v, str) for v in values):
                self.string_lists.add(name)

        candidates = set(self.string_names)
        for name, items in assigns.items():
            if any(op == "=" and self._literalish_str(v) for op, v in items):
                candidates.add(name)
        lists = {n for n, items in list_items.items() if items and any(self._literalish_str(v) for v in items)}
        self._current_str_params = set()
        changed = True
        while changed:
            changed = False
            self.string_names = set(candidates)
            self.string_lists |= lists
            for name in list(candidates):
                for op, v in assigns.get(name, []):
                    if op == "+=":
                        continue
                    if not self.is_str_expr(v):
                        if name not in self._forced_str:
                            candidates.discard(name)
                            changed = True
                        break
            for name in list(lists):
                if not all(self.is_str_expr(v) for v in list_items.get(name, [])):
                    lists.discard(name)
                    self.string_lists.discard(name)
                    changed = True
        self.string_names = candidates

    @staticmethod
    def _literalish_str(v: ast.expr) -> bool:
        return (isinstance(v, ast.Constant) and isinstance(v.value, str)) or isinstance(v, ast.JoinedStr) or (
            isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id in STRING_REPORTERS) or (
            isinstance(v, ast.BinOp) and isinstance(v.op, ast.Add) and (
                SB3Compiler._literalish_str(v.left) or SB3Compiler._literalish_str(v.right)))

    # ------------------------------------------------------------------
    # Expressions
    # ------------------------------------------------------------------

    def input_from_expr(self, expr: ast.expr, parent_id: str) -> List[Any]:
        return list(self.compile_expression(expr, parent_id))

    def compile_expression(self, node: ast.expr, parent_id: str) -> Tuple[Any, ...]:
        try:
            return self._compile_expression(node, parent_id)
        except CompileError as e:
            raise e.attach(node, self.filename)

    def _compile_expression(self, node: ast.expr, parent_id: str) -> Tuple[Any, ...]:
        if isinstance(node, ast.Constant):
            if isinstance(node.value, str):
                return (1, self.text(node.value))
            if node.value is None:
                raise self.error("None has no Scratch equivalent; use 0 or \"\"", node)
            if isinstance(node.value, bool):
                return (1, self.num(1 if node.value else 0))
            return (1, self.num(node.value))

        if isinstance(node, ast.Name):
            if node.id in self.compile_time_only and node.id not in self.proc_arg_types:
                raise self.error(f"{node.id} holds nested data, which only exists at compile time; "
                                 "derive flat lists from it (e.g. XS = [p[0] for p in {node.id}])", node)
            if node.id in self.proc_arg_types:
                arg_type = self.proc_arg_types[node.id]
                opcode = "argument_reporter_boolean" if arg_type == "boolean" else "argument_reporter_string_number"
                block_id, block = self.new_block(opcode, parent=parent_id)
                block.fields["VALUE"] = [node.id, None]
                return (3, block_id, self.text("")) if arg_type != "boolean" else (2, block_id)
            if node.id in self.constants:
                value = self.constants[node.id]
                return (1, self.text(value) if isinstance(value, str) else self.num(value))
            if node.id in ("True", "False"):
                return (1, self.num(1 if node.id == "True" else 0))
            if self.is_list_name(node.id) or node.id in self.const_lists:
                list_id = self.list_field(node.id)[1]
                return (3, [13, node.id, list_id], self.text(""))
            var_id = self.resolve_variable_id(node.id)
            return (3, [12, node.id, var_id], self.num(0))

        if isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Name) and node.value.id == "math":
                consts = {"pi": math.pi, "e": math.e, "tau": math.tau, "inf": float("inf")}
                if node.attr in consts:
                    return (1, self.num(consts[node.attr]))
            raise self.error(f"attribute access {ast.unparse(node)} is not supported", node)

        folded = self.fold_constant(node)
        if folded is not NotConstant:
            if isinstance(folded, str):
                return (1, self.text(folded))
            return (1, self.num(folded))

        if isinstance(node, ast.BinOp):
            return (3, self.compile_binop(node, parent_id), self.num(0))
        if isinstance(node, (ast.BoolOp, ast.Compare)) or (isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not)):
            return (2, self.compile_bool(node, parent_id))
        if isinstance(node, ast.UnaryOp):
            return (3, self.compile_unary(node, parent_id), self.num(0))
        if isinstance(node, ast.Call):
            block_id = self.compile_call_expression(node, parent_id)
            if block_id:
                return (3, block_id, self.text(""))
            raise self.error(f"{ast.unparse(node.func)}() can't be used as a value", node)
        if isinstance(node, ast.Subscript):
            return self.compile_subscript_expr(node, parent_id)
        if isinstance(node, ast.JoinedStr):
            return (3, self.compile_fstring(node, parent_id), self.text(""))
        if isinstance(node, (ast.List, ast.ListComp)):
            raise self.error("list literals can only be assigned to a name (e.g. items = [1, 2, 3])", node)
        if isinstance(node, ast.IfExp):
            raise self.error("conditional expression in an unsupported position", node)
        raise self.error(f"{type(node).__name__} expressions are not supported", node)

    def const_value(self, node: ast.expr) -> Any:
        """Number/str value of a literal, UPPER_CASE constant or foldable expression, else None."""
        if isinstance(node, ast.Constant) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.Name) and node.id in self.constants:
            return self.constants[node.id]
        v = self.fold_constant(node)
        return None if v is NotConstant else v

    def fold_constant(self, node: ast.expr) -> Any:
        """Fold arithmetic on literals (and UPPER_CASE constants) at compile time."""
        if not isinstance(node, (ast.BinOp, ast.UnaryOp)):
            return NotConstant
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return NotConstant
        for sub in ast.walk(node):
            if isinstance(sub, ast.Name) and sub.id not in self.constants:
                return NotConstant
            if not isinstance(sub, (ast.BinOp, ast.UnaryOp, ast.Constant, ast.Name, ast.Load, ast.operator,
                                    ast.unaryop, ast.Attribute)):
                return NotConstant
            if isinstance(sub, ast.Attribute) and not (isinstance(sub.value, ast.Name) and sub.value.id == "math"):
                return NotConstant
        v = self.consteval.evaluate(copy.deepcopy(node)) if self.consteval.is_constant(node) else NotConstant
        if v is NotConstant or isinstance(v, bool) or not isinstance(v, (int, float, str)):
            return NotConstant
        if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
            return NotConstant
        return v

    def compile_fstring(self, node: ast.JoinedStr, parent_id: str) -> str:
        parts: List[ast.expr] = []
        for value in node.values:
            if isinstance(value, ast.Constant):
                if value.value != "":
                    parts.append(value)
            elif isinstance(value, ast.FormattedValue):
                expr = value.value
                if value.format_spec is not None:
                    spec = "".join(v.value for v in value.format_spec.values if isinstance(v, ast.Constant))
                    expr = self._apply_format_spec(expr, spec, value)
                parts.append(expr)
        if not parts:
            parts = [ast.Constant(value="")]
        return self._join_chain(parts, parent_id)

    def _apply_format_spec(self, expr: ast.expr, spec: str, node: ast.AST) -> ast.expr:
        m = re.fullmatch(r"\.(\d+)f", spec)
        if m:
            digits = int(m.group(1))
            if digits == 0:
                return ast.Call(func=ast.Name(id="round", ctx=ast.Load()), args=[expr], keywords=[])
            return ast.Call(func=ast.Name(id="round", ctx=ast.Load()), args=[expr, ast.Constant(value=digits)], keywords=[])
        if spec in ("d", ""):
            return expr
        raise self.error(f"f-string format spec {spec!r} is not supported (use .Nf or d)", node)

    def _join_chain(self, parts: List[ast.expr], parent_id: str) -> str:
        if len(parts) == 1:
            block_id, block = self.new_block("operator_join", parent=parent_id)
            block.inputs["STRING1"] = self._text_input(parts[0], block_id)
            block.inputs["STRING2"] = [1, self.text("")]
            return block_id
        block_id, block = self.new_block("operator_join", parent=parent_id)
        block.inputs["STRING1"] = self._text_input(parts[0], block_id)
        if len(parts) == 2:
            block.inputs["STRING2"] = self._text_input(parts[1], block_id)
        else:
            block.inputs["STRING2"] = [3, self._join_chain(parts[1:], block_id), self.text("")]
        return block_id

    def _text_input(self, expr: ast.expr, parent_id: str) -> List[Any]:
        spec = list(self.compile_expression(expr, parent_id))
        if spec[0] == 1 and spec[1][0] == 4:
            spec[1] = [10, spec[1][1]]
        if spec[0] == 3 and isinstance(spec[2], list) and spec[2][0] == 4:
            spec[2] = self.text("")
        return spec

    def compile_binop(self, node: ast.BinOp, parent_id: str) -> str:
        if isinstance(node.op, ast.Add) and (self.is_str_expr(node.left) or self.is_str_expr(node.right)):
            parts: List[ast.expr] = []

            def flatten(n):
                if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) and (self.is_str_expr(n.left) or self.is_str_expr(n.right)):
                    flatten(n.left)
                    flatten(n.right)
                else:
                    parts.append(n)
            flatten(node)
            return self._join_chain(parts, parent_id)

        if isinstance(node.op, ast.Mult) and self.is_str_expr(node.left):
            raise self.error("string repetition (s * n) is not supported; build it with a loop", node)

        if isinstance(node.op, ast.FloorDiv):
            div = ast.BinOp(left=node.left, op=ast.Div(), right=node.right)
            block_id, block = self.new_block("operator_mathop", parent=parent_id)
            block.fields["OPERATOR"] = ["floor", None]
            block.inputs["NUM"] = [3, self.compile_binop(div, block_id), self.num(0)]
            return block_id

        if isinstance(node.op, ast.Pow):
            return self.compile_pow(node, parent_id)

        op_map = {ast.Add: "operator_add", ast.Sub: "operator_subtract", ast.Mult: "operator_multiply",
                  ast.Div: "operator_divide", ast.Mod: "operator_mod"}
        opcode = op_map.get(type(node.op))
        if not opcode:
            raise self.error(f"operator {type(node.op).__name__} is not supported in Scratch", node)
        block_id, block = self.new_block(opcode, parent=parent_id)
        block.inputs["NUM1"] = self.input_from_expr(node.left, block_id)
        block.inputs["NUM2"] = self.input_from_expr(node.right, block_id)
        return block_id

    def compile_pow(self, node: ast.BinOp, parent_id: str) -> str:
        exp = self.const_value(node.right)
        if isinstance(exp, (int, float)) and not isinstance(exp, bool):
            if exp == 0.5:
                return self._mathop("sqrt", node.left, parent_id)
            if isinstance(exp, int) or float(exp).is_integer():
                n = int(exp)
                if 1 <= n <= 4:
                    expr = node.left
                    for _ in range(n - 1):
                        expr = ast.BinOp(left=expr, op=ast.Mult(), right=node.left)
                    if n == 1:
                        expr = ast.BinOp(left=node.left, op=ast.Mult(), right=ast.Constant(value=1))
                    return self.compile_binop(expr, parent_id)
        base = self.const_value(node.left)
        if base == 10:
            return self._mathop("10 ^", node.right, parent_id)
        if isinstance(base, float) and abs(base - math.e) < 1e-12:
            return self._mathop("e ^", node.right, parent_id)
        # x ** y = e ^ (y * ln x)   (valid for x > 0)
        self.warn(("pow", getattr(node, "lineno", 0)),
                  f"line {getattr(node, 'lineno', '?')}: x ** y compiles to e^(y*ln x), which is only valid for x > 0")
        block_id, block = self.new_block("operator_mathop", parent=parent_id)
        block.fields["OPERATOR"] = ["e ^", None]
        mul_id, mul = self.new_block("operator_multiply", parent=block_id)
        mul.inputs["NUM1"] = self.input_from_expr(node.right, mul_id)
        ln_id = self._mathop("ln", node.left, mul_id)
        mul.inputs["NUM2"] = [3, ln_id, self.num(0)]
        block.inputs["NUM"] = [3, mul_id, self.num(0)]
        return block_id

    def compile_unary(self, node: ast.UnaryOp, parent_id: str) -> str:
        if isinstance(node.op, ast.USub):
            block_id, block = self.new_block("operator_subtract", parent=parent_id)
            block.inputs["NUM1"] = [1, self.num(0)]
            block.inputs["NUM2"] = self.input_from_expr(node.operand, block_id)
            return block_id
        if isinstance(node.op, ast.UAdd):
            block_id, block = self.new_block("operator_add", parent=parent_id)
            block.inputs["NUM1"] = [1, self.num(0)]
            block.inputs["NUM2"] = self.input_from_expr(node.operand, block_id)
            return block_id
        raise self.error(f"unary operator {type(node.op).__name__} is not supported", node)

    # -- booleans ---------------------------------------------------------

    def is_bool_expr(self, node: ast.expr) -> bool:
        if isinstance(node, (ast.Compare, ast.BoolOp)):
            return True
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return True
        if isinstance(node, ast.Name) and self.proc_arg_types.get(node.id) == "boolean":
            return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in BOOLEAN_REPORTERS:
            return True
        return False

    def condition_input(self, node: ast.expr, parent_id: str) -> Optional[List[Any]]:
        """A boolean-slot input. Returns None for an empty (false) slot."""
        block_id = self.compile_condition(node, parent_id)
        return [2, block_id] if block_id else None

    def compile_condition(self, node: ast.expr, parent_id: str) -> Optional[str]:
        try:
            return self._compile_condition(node, parent_id)
        except CompileError as e:
            raise e.attach(node, self.filename)

    def _compile_condition(self, node: ast.expr, parent_id: str) -> Optional[str]:
        if isinstance(node, ast.Constant) and not isinstance(node.value, str):
            truthy = bool(node.value)
            # Empty `not` is true, empty `and` is false: both are valid editor blocks.
            block_id, _ = self.new_block("operator_not" if truthy else "operator_and", parent=parent_id)
            return block_id
        if isinstance(node, ast.Name) and node.id in self.constants:
            return self._compile_condition(ast.Constant(value=self.constants[node.id]), parent_id)
        if self.is_bool_expr(node):
            return self.compile_bool(node, parent_id)
        # Python truthiness for a non-boolean value: value != 0 (or != "" for strings)
        block_id, block = self.new_block("operator_not", parent=parent_id)
        eq_id, eq = self.new_block("operator_equals", parent=block_id)
        eq.inputs["OPERAND1"] = self.input_from_expr(node, eq_id)
        eq.inputs["OPERAND2"] = [1, self.text("") if self.is_str_expr(node) else self.num(0)]
        block.inputs["OPERAND"] = [2, eq_id]
        return block_id

    def compile_bool(self, node: ast.expr, parent_id: str) -> str:
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            block_id, block = self.new_block("operator_not", parent=parent_id)
            inner = self.condition_input(node.operand, block_id)
            if inner:
                block.inputs["OPERAND"] = inner
            return block_id
        if isinstance(node, ast.BoolOp):
            opcode = "operator_and" if isinstance(node.op, ast.And) else "operator_or"
            values = node.values
            block_id, block = self.new_block(opcode, parent=parent_id)
            left = self.condition_input(values[0], block_id)
            if left:
                block.inputs["OPERAND1"] = left
            if len(values) == 2:
                right = self.condition_input(values[1], block_id)
            else:
                right_id = self.compile_bool(ast.BoolOp(op=node.op, values=values[1:]), block_id)
                right = [2, right_id]
            if right:
                block.inputs["OPERAND2"] = right
            return block_id
        if isinstance(node, ast.Compare):
            return self.compile_compare(node, parent_id)
        if isinstance(node, ast.Name):
            block_id, block = self.new_block("argument_reporter_boolean", parent=parent_id)
            block.fields["VALUE"] = [node.id, None]
            return block_id
        if isinstance(node, ast.Call):
            block_id = self.compile_call_expression(node, parent_id)
            if block_id:
                return block_id
        raise self.error(f"cannot use {ast.unparse(node)} as a condition", node)

    def compile_compare(self, node: ast.Compare, parent_id: str) -> str:
        if len(node.ops) > 1:
            pairs = []
            left = node.left
            for op, right in zip(node.ops, node.comparators):
                pairs.append(ast.Compare(left=left, ops=[op], comparators=[right]))
                left = right
            return self.compile_bool(ast.BoolOp(op=ast.And(), values=pairs), parent_id)

        op, left, right = node.ops[0], node.left, node.comparators[0]

        def negate(inner_op) -> str:
            block_id, block = self.new_block("operator_not", parent=parent_id)
            inner_id = self.compile_compare(ast.Compare(left=left, ops=[inner_op], comparators=[right]), block_id)
            block.inputs["OPERAND"] = [2, inner_id]
            return block_id

        if isinstance(op, (ast.NotEq, ast.IsNot)):
            return negate(ast.Eq())
        if isinstance(op, ast.LtE):
            return negate(ast.Gt())
        if isinstance(op, ast.GtE):
            return negate(ast.Lt())
        if isinstance(op, ast.NotIn):
            return negate(ast.In())
        if isinstance(op, ast.In):
            if isinstance(right, ast.Name) and (self.is_list_name(right.id) or right.id in self.const_lists):
                block_id, block = self.new_block("data_listcontainsitem", parent=parent_id)
                block.fields["LIST"] = self.list_field(right.id)
                block.inputs["ITEM"] = self._text_input(left, block_id)
                return block_id
            block_id, block = self.new_block("operator_contains", parent=parent_id)
            block.inputs["STRING1"] = self._text_input(right, block_id)
            block.inputs["STRING2"] = self._text_input(left, block_id)
            return block_id

        opcode = {ast.Lt: "operator_lt", ast.Gt: "operator_gt", ast.Eq: "operator_equals", ast.Is: "operator_equals"}.get(type(op))
        if not opcode:
            raise self.error(f"comparison {type(op).__name__} is not supported", node)
        block_id, block = self.new_block(opcode, parent=parent_id)
        block.inputs["OPERAND1"] = self.input_from_expr(left, block_id)
        block.inputs["OPERAND2"] = self.input_from_expr(right, block_id)
        return block_id

    # -- subscripts -------------------------------------------------------

    def python_index_to_scratch(self, expr: ast.expr, allow_sentinels: bool = True, list_name: Optional[str] = None) -> ast.expr:
        alias = self._index_alias
        if alias:
            if isinstance(expr, ast.Name) and expr.id in alias:
                return ast.copy_location(ast.Name(id=alias[expr.id], ctx=ast.Load()), expr)
            if isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Add, ast.Sub)) and isinstance(expr.left, ast.Name) \
                    and expr.left.id in alias and isinstance(expr.right, ast.Constant) and isinstance(expr.right.value, int) \
                    and not isinstance(expr.right.value, bool):
                if isinstance(expr.op, ast.Sub) and expr.right.value == 1:
                    return ast.copy_location(ast.Name(id=expr.left.id, ctx=ast.Load()), expr)
                delta = expr.right.value if isinstance(expr.op, ast.Add) else -expr.right.value
                return ast.copy_location(ast.BinOp(left=ast.Name(id=alias[expr.left.id], ctx=ast.Load()),
                                                   op=ast.Add() if delta >= 0 else ast.Sub(),
                                                   right=ast.Constant(value=abs(delta))), expr)
        if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
            if allow_sentinels:
                sentinel = _normalize_index_sentinel(expr.value)
                if sentinel:
                    return ast.copy_location(ast.Constant(value=sentinel), expr)
            return expr
        value = self.const_value(expr)
        if isinstance(value, int) and not isinstance(value, bool):
            if value >= 0:
                return ast.copy_location(ast.Constant(value=value + 1), expr)
            if allow_sentinels and value == -1:
                return ast.copy_location(ast.Constant(value="last"), expr)
            if list_name:
                length = ast.Call(func=ast.Name(id="len", ctx=ast.Load()), args=[ast.Name(id=list_name, ctx=ast.Load())], keywords=[])
                return ast.copy_location(ast.BinOp(left=length, op=ast.Add(), right=ast.Constant(value=value + 1)), expr)
            raise self.error("negative string indexes other than -1 are not supported", expr)
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Sub) and isinstance(expr.right, ast.Constant) \
                and isinstance(expr.right.value, int) and expr.right.value == 1:
            return expr.left  # items[i - 1]  ->  item i
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Sub) and isinstance(expr.right, ast.Constant) \
                and isinstance(expr.right.value, int):
            return ast.copy_location(ast.BinOp(left=expr.left, op=ast.Sub(), right=ast.Constant(value=expr.right.value - 1)), expr)
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Add) and isinstance(expr.right, ast.Constant) \
                and isinstance(expr.right.value, int):
            return ast.copy_location(ast.BinOp(left=expr.left, op=ast.Add(), right=ast.Constant(value=expr.right.value + 1)), expr)
        return ast.copy_location(ast.BinOp(left=expr, op=ast.Add(), right=ast.Constant(value=1)), expr)

    def input_from_python_index(self, expr: ast.expr, parent_id: str, allow_sentinels: bool = True,
                                list_name: Optional[str] = None) -> List[Any]:
        return self.input_from_expr(self.python_index_to_scratch(expr, allow_sentinels, list_name), parent_id)

    def compile_subscript_expr(self, node: ast.Subscript, parent_id: str) -> Tuple[Any, ...]:
        if isinstance(node.slice, ast.Slice):
            raise self.error("slices are not supported", node)
        if isinstance(node.value, ast.Name) and (self.is_list_name(node.value.id) or node.value.id in self.const_lists):
            list_name = node.value.id
            block_id, block = self.new_block("data_itemoflist", parent=parent_id)
            block.fields["LIST"] = self.list_field(list_name)
            block.inputs["INDEX"] = self.input_from_python_index(node.slice, block_id, list_name=list_name)
            return (3, block_id, self.text(""))
        block_id, block = self.new_block("operator_letter_of", parent=parent_id)
        block.inputs["LETTER"] = self.input_from_python_index(node.slice, block_id, allow_sentinels=False)
        block.inputs["STRING"] = self._text_input(node.value, block_id)
        return (3, block_id, self.text(""))

    # -- calls in expressions --------------------------------------------

    def _mathop(self, op: str, arg: ast.expr, parent_id: str) -> str:
        block_id, block = self.new_block("operator_mathop", parent=parent_id)
        block.fields["OPERATOR"] = [op, None]
        block.inputs["NUM"] = self.input_from_expr(arg, block_id)
        return block_id

    def _expr_block(self, expr: ast.expr, parent_id: str) -> List[Any]:
        return self.input_from_expr(expr, parent_id)

    def compile_call_expression(self, call: ast.Call, parent_id: str) -> Optional[str]:
        func = call.func
        if isinstance(func, ast.Name) and func.id in self.current_procs:
            raise self.error(f"{func.id}() used as a value in an unsupported position", call)

        if isinstance(func, ast.Name):
            name = func.id
            args = call.args
            if name == "abs":
                return self._mathop("abs", self._one_arg(call), parent_id)
            if name == "round":
                if len(args) == 2:
                    digits = self.const_value(args[1])
                    if not isinstance(digits, int):
                        raise self.error("round(x, n) needs a constant n", call)
                    scale = ast.Constant(value=10 ** digits)
                    inner = ast.Call(func=ast.Name(id="round", ctx=ast.Load()),
                                     args=[ast.BinOp(left=args[0], op=ast.Mult(), right=scale)], keywords=[])
                    return self.compile_binop(ast.BinOp(left=inner, op=ast.Div(), right=scale), parent_id)
                block_id, block = self.new_block("operator_round", parent=parent_id)
                block.inputs["NUM"] = self.input_from_expr(self._one_arg(call), block_id)
                return block_id
            if name == "int":
                return self._compile_trunc(self._one_arg(call), parent_id)
            if name == "float":
                block_id, block = self.new_block("operator_add", parent=parent_id)
                block.inputs["NUM1"] = self.input_from_expr(self._one_arg(call), block_id)
                block.inputs["NUM2"] = [1, self.num(0)]
                return block_id
            if name == "str":
                arg = self._one_arg(call)
                return self._join_chain([arg], parent_id)
            if name == "len":
                arg = self._one_arg(call)
                if isinstance(arg, ast.Name) and (self.is_list_name(arg.id) or arg.id in self.const_lists):
                    block_id, block = self.new_block("data_lengthoflist", parent=parent_id)
                    block.fields["LIST"] = self.list_field(arg.id)
                    return block_id
                block_id, block = self.new_block("operator_length", parent=parent_id)
                block.inputs["STRING"] = self._text_input(arg, block_id)
                return block_id
            if name in ("random", "randint") and len(args) == 2:
                return self._random(args, parent_id)
            if name == "join":
                return self._join_chain(list(args), parent_id)
            if name == "letter_of" and len(args) == 2:
                block_id, block = self.new_block("operator_letter_of", parent=parent_id)
                block.inputs["LETTER"] = self.input_from_expr(args[0], block_id)
                block.inputs["STRING"] = self._text_input(args[1], block_id)
                return block_id
            if name == "contains" and len(args) == 2:
                block_id, block = self.new_block("operator_contains", parent=parent_id)
                block.inputs["STRING1"] = self._text_input(args[0], block_id)
                block.inputs["STRING2"] = self._text_input(args[1], block_id)
                return block_id
            degree_ops = {"sind": "sin", "cosd": "cos", "tand": "tan", "asind": "asin", "acosd": "acos",
                          "atand": "atan", "floor": "floor", "ceil": "ceiling", "sqrt": "sqrt", "ln": "ln",
                          "log10": "log", "exp": "e ^"}
            if name in degree_ops:
                return self._mathop(degree_ops[name], self._one_arg(call), parent_id)

        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            base, attr = func.value.id, func.attr
            if base == "math":
                return self._compile_math_attr(attr, call, parent_id)
            if base == "random":
                if attr in ("randint", "uniform", "randrange") and len(call.args) == 2:
                    args = call.args
                    if attr == "randrange":
                        args = [args[0], ast.BinOp(left=args[1], op=ast.Sub(), right=ast.Constant(value=1))]
                    if attr == "uniform":
                        args = [ast.BinOp(left=args[0], op=ast.Add(), right=ast.Constant(value=0.0)), args[1]]
                    return self._random(args, parent_id, force_float=(attr == "uniform"))
                if attr == "random" and not call.args:
                    return self._random([ast.Constant(value=0), ast.Constant(value=1.0)], parent_id, force_float=True)
                if attr == "choice" and len(call.args) == 1 and isinstance(call.args[0], ast.Name):
                    block_id, block = self.new_block("data_itemoflist", parent=parent_id)
                    block.fields["LIST"] = self.list_field(call.args[0].id)
                    block.inputs["INDEX"] = [1, self.text("random")]
                    return block_id
            if self.is_list_name(base) or base in self.const_lists:
                if attr == "index" and len(call.args) == 1:
                    block_id, block = self.new_block("operator_subtract", parent=parent_id)
                    idx_id, idx = self.new_block("data_itemnumoflist", parent=block_id)
                    idx.fields["LIST"] = self.list_field(base)
                    idx.inputs["ITEM"] = self._text_input(call.args[0], idx_id)
                    block.inputs["NUM1"] = [3, idx_id, self.num(0)]
                    block.inputs["NUM2"] = [1, self.num(1)]
                    return block_id
                if attr == "count":
                    raise self.error("list.count() is not supported; loop over the list instead", call)

        if isinstance(func, ast.Name):
            reporter_spec = REPORTER_CALLS.get(func.id)
            if reporter_spec:
                opcode, input_map, field_map, ext = reporter_spec
                if ext:
                    self.extensions_used.add(ext)
                block_id, block = self.new_block(opcode, parent=parent_id)
                self._apply_inputs_fields(call, block, input_map, field_map, block_id)
                return block_id
        return None

    def _one_arg(self, call: ast.Call) -> ast.expr:
        if len(call.args) != 1 or call.keywords:
            raise self.error(f"{ast.unparse(call.func)}() takes exactly one argument", call)
        return call.args[0]

    def _random(self, args: List[ast.expr], parent_id: str, force_float: bool = False) -> str:
        block_id, block = self.new_block("operator_random", parent=parent_id)
        block.inputs["FROM"] = self.input_from_expr(args[0], block_id)
        block.inputs["TO"] = self.input_from_expr(args[1], block_id)
        if force_float and block.inputs["FROM"][0] == 1:
            v = block.inputs["FROM"][1][1]
            if "." not in v:
                block.inputs["FROM"] = [1, [4, v + ".0"]]
        return block_id

    def _compile_trunc(self, arg: ast.expr, parent_id: str) -> str:
        """Python int(): truncate toward zero.  floor(abs(x)) * (x / (abs(x) + 1e-300))"""
        folded = self.const_value(arg)
        if isinstance(folded, (int, float)) and not isinstance(folded, bool):
            block_id, _ = self.new_block("operator_add", parent=parent_id)
            self.current_target.blocks[block_id].inputs = {"NUM1": [1, self.num(int(folded))], "NUM2": [1, self.num(0)]}
            return block_id
        abs_x = ast.Call(func=ast.Name(id="abs", ctx=ast.Load()), args=[arg], keywords=[])
        floor_abs = ast.Call(func=ast.Name(id="floor", ctx=ast.Load()), args=[abs_x], keywords=[])
        sign = ast.BinOp(left=arg, op=ast.Div(), right=ast.BinOp(left=abs_x, op=ast.Add(), right=ast.Constant(value=1e-300)))
        return self.compile_binop(ast.BinOp(left=floor_abs, op=ast.Mult(), right=sign), parent_id)

    def _compile_math_attr(self, attr: str, call: ast.Call, parent_id: str) -> str:
        if call.keywords:
            raise self.error(f"math.{attr} keyword arguments are not supported", call)
        args = call.args
        if attr == "log":
            if len(args) == 1:
                return self._mathop("ln", args[0], parent_id)
            if len(args) == 2:
                block_id, block = self.new_block("operator_divide", parent=parent_id)
                block.inputs["NUM1"] = [3, self._mathop("ln", args[0], block_id), self.num(0)]
                block.inputs["NUM2"] = [3, self._mathop("ln", args[1], block_id), self.num(0)]
                return block_id
            raise self.error("math.log() takes 1 or 2 arguments", call)
        if attr in ("sin", "cos", "tan"):
            # Python trig is in radians; Scratch's is in degrees.
            arg = ast.BinOp(left=self._one_arg(call), op=ast.Mult(), right=ast.Constant(value=RAD))
            return self._mathop(attr, arg, parent_id)
        if attr in ("asin", "acos", "atan"):
            block_id, block = self.new_block("operator_divide", parent=parent_id)
            block.inputs["NUM1"] = [3, self._mathop(attr, self._one_arg(call), block_id), self.num(0)]
            block.inputs["NUM2"] = [1, self.num(RAD)]
            return block_id
        if attr in ("degrees", "radians"):
            factor = RAD if attr == "degrees" else 1 / RAD
            return self.compile_binop(ast.BinOp(left=self._one_arg(call), op=ast.Mult(), right=ast.Constant(value=factor)), parent_id)
        if attr == "hypot" and len(args) == 2:
            s = ast.BinOp(left=ast.BinOp(left=args[0], op=ast.Mult(), right=args[0]), op=ast.Add(),
                          right=ast.BinOp(left=args[1], op=ast.Mult(), right=args[1]))
            return self._mathop("sqrt", s, parent_id)
        if attr == "pow" and len(args) == 2:
            return self.compile_pow(ast.BinOp(left=args[0], op=ast.Pow(), right=args[1]), parent_id)
        if attr == "trunc":
            return self._compile_trunc(self._one_arg(call), parent_id)
        op_map = {"sqrt": "sqrt", "floor": "floor", "ceil": "ceiling", "fabs": "abs", "log10": "log", "exp": "e ^"}
        op = op_map.get(attr)
        if not op:
            raise self.error(f"math.{attr}() is not supported", call)
        return self._mathop(op, self._one_arg(call), parent_id)

    # ------------------------------------------------------------------
    # Statements
    # ------------------------------------------------------------------

    def compile_statement(self, node: ast.stmt, prev_block_id: Optional[str]) -> Optional[str]:
        try:
            return self._compile_statement(node, prev_block_id)
        except CompileError as e:
            raise e.attach(node, self.filename)

    def _compile_statement(self, node: ast.stmt, prev_block_id: Optional[str]) -> Optional[str]:
        self.statement_start_block = None
        if isinstance(node, ast.Assign):
            block_id = self.compile_assign(node, prev_block_id)
        elif isinstance(node, ast.AugAssign):
            block_id = self.compile_augassign(node, prev_block_id)
        elif isinstance(node, ast.Expr):
            block_id = self.compile_expr_statement(node, prev_block_id)
        elif isinstance(node, ast.If):
            block_id = self.compile_if(node, prev_block_id)
            self.statement_start_block = None  # nested bodies must not leak their start block
        elif isinstance(node, ast.For):
            block_id = self.compile_for(node, prev_block_id)
        elif isinstance(node, ast.While):
            block_id = self.compile_while(node, prev_block_id)
            self.statement_start_block = None
        elif isinstance(node, ast.Pass):
            return prev_block_id
        elif isinstance(node, ast.Return):
            block_id = self._stop_block("this script", prev_block_id)
        else:
            raise self.error(f"{type(node).__name__} statements are not supported", node)
        start = self.statement_start_block or block_id
        self.record_line(node, start)
        return block_id

    def _stop_block(self, option: str, prev_block_id: Optional[str]) -> str:
        block_id, block = self.new_block("control_stop", parent=prev_block_id)
        block.fields["STOP_OPTION"] = [option, None]
        block.mutation = {"tagName": "mutation", "children": [], "hasnext": "true" if option == "other scripts in sprite" else "false"}
        self.link(prev_block_id, block_id)
        return block_id

    def compile_assign(self, node: ast.Assign, prev_block_id: Optional[str]) -> Optional[str]:
        last = self._compile_assign(node, prev_block_id)
        t = node.targets[0] if len(node.targets) == 1 else None
        if isinstance(t, ast.Name):
            return self._refresh_alias(t.id, last)
        return last

    def _refresh_alias(self, name: str, last: Optional[str]) -> Optional[str]:
        """After a local that has an index alias changes: alias = local + 1."""
        alias = self._index_alias.get(name) if self._index_alias else None
        if alias is None or name not in self._local_aliased:
            return last
        start = self.statement_start_block or last
        bid = self._compile_assign(ast.Assign(targets=[ast.Name(id=alias, ctx=ast.Store())],
                                              value=ast.BinOp(left=ast.Name(id=name, ctx=ast.Load()), op=ast.Add(),
                                                              right=ast.Constant(value=1))), last)
        self.statement_start_block = start
        return bid

    def _compile_assign(self, node: ast.Assign, prev_block_id: Optional[str]) -> Optional[str]:
        if len(node.targets) != 1:
            raise self.error("multiple assignment targets should have been lowered", node)
        target = node.targets[0]
        value = node.value

        if isinstance(target, ast.Name) and self._is_list_value(value, target.id):
            return self.compile_list_assign(target.id, value, prev_block_id, node)

        if isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name):
            list_name = target.value.id
            if list_name in self.const_lists:
                raise self.error(f"{list_name} is a constant list and can't be modified", node)
            if not self.is_list_name(list_name):
                raise self.error(f"{list_name} is not a list; item assignment only works on lists", node)
            block_id, block = self.new_block("data_replaceitemoflist", parent=prev_block_id)
            block.fields["LIST"] = self.list_field(list_name)
            block.inputs["INDEX"] = self.input_from_python_index(target.slice, block_id, list_name=list_name)
            block.inputs["ITEM"] = self._item_input(value, block_id)
            self.link(prev_block_id, block_id)
            return block_id

        if not isinstance(target, ast.Name):
            raise self.error("only simple variables, list items and tuples can be assigned", node)
        if target.id in self.constants or target.id in self.const_lists:
            raise self.error(f"{target.id} is a constant", node)

        # v = items.pop() / items.pop(i)
        if isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and value.func.attr == "pop" \
                and isinstance(value.func.value, ast.Name) and self.is_list_name(value.func.value.id):
            list_name = value.func.value.id
            index_expr = value.args[0] if value.args else ast.Constant(value="last")
            get = ast.Subscript(value=value.func.value, slice=index_expr, ctx=ast.Load())
            first = self.compile_assign(ast.Assign(targets=[target], value=get), prev_block_id)
            return self.compile_call_statement(value, first)

        var_name = target.id
        var_id = self.resolve_variable_id(var_name)

        # x = x + e  ->  change x by e   (numbers only)
        if isinstance(value, ast.BinOp) and isinstance(value.op, (ast.Add, ast.Sub)) and isinstance(value.left, ast.Name) \
                and value.left.id == var_name and var_name not in self.string_names and not self.is_str_expr(value):
            delta = value.right if isinstance(value.op, ast.Add) else ast.UnaryOp(op=ast.USub(), operand=value.right)
            return self._change_var(var_name, var_id, delta, prev_block_id)

        block_id, block = self.new_block("data_setvariableto", parent=prev_block_id)
        block.fields["VARIABLE"] = [var_name, var_id]
        block.inputs["VALUE"] = self._item_input(value, block_id)
        self.link(prev_block_id, block_id)
        return block_id

    def _item_input(self, value: ast.expr, parent_id: str) -> List[Any]:
        spec = self.input_from_expr(value, parent_id)
        if spec[0] == 1 and spec[1][0] == 4:
            spec[1] = [10, spec[1][1]]  # set/add inputs are text fields in Scratch
        if spec[0] == 3 and isinstance(spec[2], list) and spec[2][0] == 4:
            spec[2] = self.text("")
        return spec

    def _change_var(self, var_name: str, var_id: str, delta: ast.expr, prev_block_id: Optional[str]) -> str:
        block_id, block = self.new_block("data_changevariableby", parent=prev_block_id)
        block.fields["VARIABLE"] = [var_name, var_id]
        block.inputs["VALUE"] = self.input_from_expr(delta, block_id)
        self.link(prev_block_id, block_id)
        return block_id

    def _is_list_value(self, value: ast.expr, name: str) -> bool:
        if isinstance(value, (ast.List, ast.ListComp)):
            return True
        if isinstance(value, ast.BinOp) and isinstance(value.op, ast.Mult) and (
                isinstance(value.left, ast.List) or isinstance(value.right, ast.List)):
            return True
        if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id in ("texture", "sprite_sheet", "list"):
            return True
        if isinstance(value, ast.Name) and (value.id in self.const_lists):
            return True
        return False

    def compile_list_assign(self, list_name: str, value: ast.expr, prev_block_id: Optional[str], node: ast.AST) -> Optional[str]:
        const = self.consteval.evaluate(copy.deepcopy(value))
        if const is not NotConstant and not ConstEvaluator.is_flat_list(const):
            raise self.error("lists can only hold numbers and strings (no nested lists)", value)
        list_id = self.resolve_list_id(list_name, [])
        field = [list_name, list_id]

        if const is not NotConstant:
            items = [scratch_value(v) for v in const]
            is_top = getattr(node, "_scratchpy_toplevel", False)
            if is_top and list_name not in self.mutated_lists and self.program_stores[list_name] <= 1:
                # Never modified: store the data in the project. Zero blocks.
                self.resolve_list_id(list_name, items)
                self.data_list_names.add(list_name)
                return prev_block_id
            if len(items) > 3 and len(set(map(str, items))) == 1:
                # [v] * n: a two-block fill loop beats storing n copies
                return self._fill_list(field, items[0], len(items), prev_block_id)
            if len(items) > DATA_LIST_COPY_THRESHOLD:
                return self._restore_from_data_list(list_name, field, items, prev_block_id)
            elts = [ast.Constant(value=v) for v in const]
        elif isinstance(value, ast.List):
            elts = value.elts
        elif isinstance(value, ast.BinOp) and isinstance(value.op, ast.Mult):
            lst, count = (value.left, value.right) if isinstance(value.left, ast.List) else (value.right, value.left)
            if len(lst.elts) != 1:
                raise self.error("[a, b] * n is only supported with a single element: [x] * n", value)
            return self._fill_list(field, lst.elts[0], count, prev_block_id)
        else:
            raise self.error("this list expression must be computable at compile time", value)

        block_id, block = self.new_block("data_deletealloflist", parent=prev_block_id)
        self.statement_start_block = block_id
        block.fields["LIST"] = field
        self.link(prev_block_id, block_id)
        current = block_id
        for elt in elts:
            add_id, add_block = self.new_block("data_addtolist", parent=current)
            add_block.fields["LIST"] = field
            add_block.inputs["ITEM"] = self._item_input(elt, add_id)
            self.current_target.blocks[current].next = add_id
            current = add_id
        self.statement_start_block = block_id
        return current

    def _fill_list(self, field: List[Any], item: Any, count: Any, prev_block_id: Optional[str]) -> str:
        """delete all; repeat count: add item"""
        del_id, del_block = self.new_block("data_deletealloflist", parent=prev_block_id)
        del_block.fields["LIST"] = field
        self.link(prev_block_id, del_id)
        rep_id, rep = self.new_block("control_repeat", parent=del_id)
        del_block.next = rep_id
        count_expr = count if isinstance(count, ast.AST) else ast.Constant(value=count)
        rep.inputs["TIMES"] = self.input_from_expr(count_expr, rep_id)
        add_id, add = self.new_block("data_addtolist", parent=rep_id)
        add.fields["LIST"] = field
        item_expr = item if isinstance(item, ast.AST) else ast.Constant(value=item)
        add.inputs["ITEM"] = self._item_input(item_expr, add_id)
        rep.inputs["SUBSTACK"] = [2, add_id]
        self.statement_start_block = del_id
        return rep_id

    def _restore_from_data_list(self, list_name: str, field: List[Any], items: List[Any], prev_block_id: Optional[str]) -> str:
        """Large mutable constant list: keep a pristine copy as data and copy it at runtime."""
        init_name = f"{list_name}.init"
        init_id = self.resolve_list_id(init_name, items)
        counter = f"{list_name}.k"
        counter_id = self.resolve_variable_id(counter)
        del_id, del_block = self.new_block("data_deletealloflist", parent=prev_block_id)
        del_block.fields["LIST"] = field
        self.link(prev_block_id, del_id)
        set_id, set_block = self.new_block("data_setvariableto", parent=del_id)
        set_block.fields["VARIABLE"] = [counter, counter_id]
        set_block.inputs["VALUE"] = [1, self.text(1)]
        del_block.next = set_id
        rep_id, rep = self.new_block("control_repeat", parent=set_id)
        set_block.next = rep_id
        len_id, len_block = self.new_block("data_lengthoflist", parent=rep_id)
        len_block.fields["LIST"] = [init_name, init_id]
        rep.inputs["TIMES"] = [3, len_id, self.num(10)]
        add_id, add = self.new_block("data_addtolist", parent=rep_id)
        add.fields["LIST"] = field
        item_id, item = self.new_block("data_itemoflist", parent=add_id)
        item.fields["LIST"] = [init_name, init_id]
        item.inputs["INDEX"] = [3, [12, counter, counter_id], self.num(1)]
        add.inputs["ITEM"] = [3, item_id, self.text("")]
        rep.inputs["SUBSTACK"] = [2, add_id]
        chg_id, chg = self.new_block("data_changevariableby", parent=add_id)
        chg.fields["VARIABLE"] = [counter, counter_id]
        chg.inputs["VALUE"] = [1, self.num(1)]
        add.next = chg_id
        self.statement_start_block = del_id
        return rep_id

    def compile_augassign(self, node: ast.AugAssign, prev_block_id: Optional[str]) -> Optional[str]:
        last = self._compile_augassign(node, prev_block_id)
        if isinstance(node.target, ast.Name):
            return self._refresh_alias(node.target.id, last)
        return last

    def _compile_augassign(self, node: ast.AugAssign, prev_block_id: Optional[str]) -> Optional[str]:
        if not isinstance(node.target, ast.Name):
            raise self.error("augmented assignment only supports variables", node)
        var_name = node.target.id
        if var_name in self.constants:
            raise self.error(f"{var_name} is a constant", node)
        var_id = self.resolve_variable_id(var_name)
        is_str = var_name in self.string_names or (isinstance(node.op, ast.Add) and self.is_str_expr(node.value))
        if not is_str and isinstance(node.op, (ast.Add, ast.Sub)):
            delta = node.value if isinstance(node.op, ast.Add) else ast.UnaryOp(op=ast.USub(), operand=node.value)
            return self._change_var(var_name, var_id, delta, prev_block_id)
        binop = ast.BinOp(left=ast.Name(id=var_name, ctx=ast.Load()), op=node.op, right=node.value)
        assign = ast.Assign(targets=[ast.Name(id=var_name, ctx=ast.Store())], value=binop)
        ast.copy_location(assign, node)
        if is_str and isinstance(node.op, ast.Add):
            block_id, block = self.new_block("data_setvariableto", parent=prev_block_id)
            block.fields["VARIABLE"] = [var_name, var_id]
            block.inputs["VALUE"] = [3, self._join_chain([ast.Name(id=var_name, ctx=ast.Load()), node.value], block_id), self.text("")]
            self.link(prev_block_id, block_id)
            return block_id
        block_id, block = self.new_block("data_setvariableto", parent=prev_block_id)
        block.fields["VARIABLE"] = [var_name, var_id]
        block.inputs["VALUE"] = self._item_input(binop, block_id)
        self.link(prev_block_id, block_id)
        return block_id

    def compile_expr_statement(self, node: ast.Expr, prev_block_id: Optional[str]) -> Optional[str]:
        if isinstance(node.value, ast.Call):
            return self.compile_call_statement(node.value, prev_block_id)
        raise self.error("only function calls can be used as statements", node)

    def compile_if(self, node: ast.If, prev_block_id: Optional[str]) -> Optional[str]:
        has_else = len(node.orelse) > 0
        block_id, block = self.new_block("control_if_else" if has_else else "control_if", parent=prev_block_id)
        cond = self.condition_input(node.test, block_id)
        if cond:
            block.inputs["CONDITION"] = cond
        body_id = self.compile_body(node.body, block_id)
        if body_id:
            block.inputs["SUBSTACK"] = [2, body_id]
        if has_else:
            else_id = self.compile_body(node.orelse, block_id)
            if else_id:
                block.inputs["SUBSTACK2"] = [2, else_id]
        self.link(prev_block_id, block_id)
        return block_id

    def compile_for(self, node: ast.For, prev_block_id: Optional[str]) -> Optional[str]:
        it = node.iter
        if not (isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "range"):
            raise self.error("for loops should have been lowered to range()", node)
        if not isinstance(node.target, ast.Name):
            raise self.error("for loops only support a single loop variable", node)
        args = it.args
        loop_var = node.target.id
        bare = len(args) == 1 and self._counter_unused(loop_var, node)
        if not bare:
            self.resolve_variable_id(loop_var)
        inc = ast.AugAssign(target=ast.Name(id=loop_var, ctx=ast.Store()), op=ast.Add(), value=ast.Constant(value=1))

        if bare:
            # `for _ in range(n)` whose variable is never read anywhere: a bare repeat
            repeat_id, repeat_block = self.new_block("control_repeat", parent=prev_block_id)
            repeat_block.inputs["TIMES"] = self.input_from_expr(args[0], repeat_id)
            self.link(prev_block_id, repeat_id)
            body_id = self.compile_body(node.body, repeat_id)
            if body_id:
                repeat_block.inputs["SUBSTACK"] = [2, body_id]
            self.statement_start_block = repeat_id
            return repeat_id

        if len(args) == 1:
            self.statement_start_block = None
            init_id = self.compile_assign(ast.Assign(targets=[ast.Name(id=loop_var, ctx=ast.Store())], value=ast.Constant(value=0)), prev_block_id)
            init_start = self.statement_start_block or init_id
            repeat_id, repeat_block = self.new_block("control_repeat", parent=init_id)
            repeat_block.inputs["TIMES"] = self.input_from_expr(args[0], repeat_id)
            self.current_target.blocks[init_id].next = repeat_id
            body_id = self.compile_body(node.body + [inc], repeat_id)
            if body_id:
                repeat_block.inputs["SUBSTACK"] = [2, body_id]
            self.statement_start_block = init_start
            return repeat_id

        start, stop = args[0], args[1]
        step = args[2] if len(args) > 2 else ast.Constant(value=1)
        step_value = self.const_value(step)
        if step_value == 0:
            raise self.error("range() step cannot be 0", node)
        self.statement_start_block = None
        init_id = self.compile_assign(ast.Assign(targets=[ast.Name(id=loop_var, ctx=ast.Store())], value=start), prev_block_id)
        init_start = self.statement_start_block or init_id
        start_value = self.const_value(start)
        stop_value = self.const_value(stop)
        loop_var_name = ast.Name(id=loop_var, ctx=ast.Load())

        if step_value == 1 and isinstance(start_value, int) and isinstance(stop_value, int):
            # Known trip count: a plain `repeat` is fewer blocks and faster.
            repeat_id, repeat_block = self.new_block("control_repeat", parent=init_id)
            repeat_block.inputs["TIMES"] = [1, self.num(max(0, stop_value - start_value))]
        else:
            repeat_id, repeat_block = self.new_block("control_repeat_until", parent=init_id)
            if step_value is None or isinstance(step_value, str):
                condition = ast.BoolOp(op=ast.Or(), values=[
                    ast.BoolOp(op=ast.And(), values=[ast.Compare(left=step, ops=[ast.Gt()], comparators=[ast.Constant(value=0)]),
                                                    ast.Compare(left=loop_var_name, ops=[ast.GtE()], comparators=[stop])]),
                    ast.BoolOp(op=ast.And(), values=[ast.Compare(left=step, ops=[ast.Lt()], comparators=[ast.Constant(value=0)]),
                                                    ast.Compare(left=loop_var_name, ops=[ast.LtE()], comparators=[stop])]),
                ])
            elif step_value > 0:
                condition = ast.Compare(left=loop_var_name, ops=[ast.GtE()], comparators=[stop])
            else:
                condition = ast.Compare(left=loop_var_name, ops=[ast.LtE()], comparators=[stop])
            cond = self.condition_input(condition, repeat_id)
            if cond:
                repeat_block.inputs["CONDITION"] = cond
            inc = ast.AugAssign(target=ast.Name(id=loop_var, ctx=ast.Store()), op=ast.Add(), value=step)
        self.current_target.blocks[init_id].next = repeat_id
        body_id = self.compile_body(node.body + [inc], repeat_id)
        if body_id:
            repeat_block.inputs["SUBSTACK"] = [2, body_id]
        self.statement_start_block = init_start
        return repeat_id

    def _counter_unused(self, loop_var: str, node: ast.For) -> bool:
        if loop_var.startswith("_pk_r"):
            return True
        if loop_var != "_" and not loop_var.endswith("._"):
            return False
        if getattr(self, "_underscore_loaded", None) is None:
            loaded = set()
            for tree in self._all_trees:
                loaded |= names_in(tree).loaded
            self._underscore_loaded = "_" in loaded
        return not self._underscore_loaded

    def compile_while(self, node: ast.While, prev_block_id: Optional[str]) -> Optional[str]:
        test = node.test
        if isinstance(test, ast.Name) and test.id in self.constants:
            test = ast.Constant(value=self.constants[test.id])
        if isinstance(test, ast.Constant) and test.value is True or (isinstance(test, ast.Constant) and test.value == 1):
            block_id, block = self.new_block("control_forever", parent=prev_block_id)
        else:
            block_id, block = self.new_block("control_repeat_until", parent=prev_block_id)
            negated = self._negate(test)
            cond = self.condition_input(negated, block_id)
            if cond:
                block.inputs["CONDITION"] = cond
        body_id = self.compile_body(node.body, block_id)
        if body_id:
            block.inputs["SUBSTACK"] = [2, body_id]
        self.link(prev_block_id, block_id)
        return block_id

    @staticmethod
    def _negate(test: ast.expr) -> ast.expr:
        """not(test), simplified so `while a < b` becomes `until not (a < b)` -> `until a >= b` style blocks."""
        if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
            return test.operand
        if isinstance(test, ast.Compare) and len(test.ops) == 1:
            flip = {ast.Lt: ast.GtE, ast.GtE: ast.Lt, ast.Gt: ast.LtE, ast.LtE: ast.Gt,
                    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In}
            new_op = flip.get(type(test.ops[0]))
            if new_op is not None:
                return ast.Compare(left=test.left, ops=[new_op()], comparators=test.comparators)
        return ast.UnaryOp(op=ast.Not(), operand=test)

    def compile_body(self, body: List[ast.stmt], parent_id: str) -> Optional[str]:
        first_block_id = None
        prev = None
        for stmt in body:
            block_id = self.compile_statement(stmt, prev)
            start_block_id = self.statement_start_block or block_id
            if first_block_id is None and start_block_id and start_block_id != prev:
                first_block_id = start_block_id
                blk = self.current_target.blocks[start_block_id]
                blk.parent = parent_id
                blk.topLevel = False
            prev = block_id
        return first_block_id

    # -- calls as statements ---------------------------------------------

    def compile_call_statement(self, call: ast.Call, prev_block_id: Optional[str]) -> Optional[str]:
        func = call.func
        if isinstance(func, ast.Name) and func.id in self.current_procs:
            return self.compile_proc_call(call, prev_block_id)

        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            list_name = func.value.id
            if list_name in self.const_lists:
                raise self.error(f"{list_name} is a constant list and can't be modified", call)
            if self.is_list_name(list_name):
                return self._list_method(list_name, func.attr, call, prev_block_id)
            if func.attr in ("append", "insert", "pop", "clear", "remove", "extend"):
                self.resolve_list_id(list_name, [])
                return self._list_method(list_name, func.attr, call, prev_block_id)

        if isinstance(func, ast.Name):
            name = func.id
            if name in ("print", "say") and (len(call.args) > 1 or call.keywords):
                sep = " "
                for kw in call.keywords:
                    if kw.arg == "sep" and isinstance(kw.value, ast.Constant):
                        sep = str(kw.value.value)
                    elif kw.arg != "sep":
                        raise self.error(f"print() keyword {kw.arg}= is not supported", call)
                parts: List[ast.expr] = []
                for i, a in enumerate(call.args):
                    if i and sep:
                        parts.append(ast.Constant(value=sep))
                    parts.append(a)
                block_id, block = self.new_block("looks_say", parent=prev_block_id)
                block.inputs["MESSAGE"] = [3, self._join_chain(parts, block_id), self.text("")]
                self.link(prev_block_id, block_id)
                return block_id
            if name == "go_to_front":
                if call.keywords or len(call.args) > 1:
                    raise self.error("go_to_front() accepts at most one argument", call)
                if call.args:
                    arg = call.args[0]
                    if not isinstance(arg, ast.Constant) or _normalize_space(str(arg.value)) != "front":
                        raise self.error("go_to_front() only supports the literal 'front'", call)
                block_id, block = self.new_block("looks_gotofrontback", parent=prev_block_id)
                block.fields["FRONT_BACK"] = ["front", None]
                self.link(prev_block_id, block_id)
                return block_id
            if name in ("stop_all", "stop_this_script", "stop_other_scripts"):
                option = {"stop_all": "all", "stop_this_script": "this script", "stop_other_scripts": "other scripts in sprite"}[name]
                return self._stop_block(option, prev_block_id)

            spec = STATEMENT_CALLS.get(name)
            if spec:
                opcode, input_map, field_map, ext = spec
                if ext:
                    self.extensions_used.add(ext)
                block_id, block = self.new_block(opcode, parent=prev_block_id)
                self._apply_inputs_fields(call, block, input_map, field_map, block_id)
                self.link(prev_block_id, block_id)
                return block_id
            if name in REPORTER_CALLS or name in ("abs", "len", "int", "str", "round"):
                raise self.error(f"{name}() returns a value; its result is unused here", call)
            raise self.error(f"unknown function {name}()", call)
        raise self.error(f"unsupported call {ast.unparse(call)}", call)

    def _list_method(self, list_name: str, method: str, call: ast.Call, prev_block_id: Optional[str]) -> str:
        field = self.list_field(list_name)

        def simple(opcode: str):
            block_id, block = self.new_block(opcode, parent=prev_block_id)
            block.fields["LIST"] = field
            self.link(prev_block_id, block_id)
            return block_id, block

        if call.keywords:
            raise self.error(f"list.{method}() keyword arguments are not supported", call)
        if method == "append":
            if len(call.args) != 1:
                raise self.error("list.append() takes exactly one argument", call)
            block_id, block = simple("data_addtolist")
            block.inputs["ITEM"] = self._item_input(call.args[0], block_id)
            return block_id
        if method == "insert":
            if len(call.args) != 2:
                raise self.error("list.insert() takes an index and an item", call)
            block_id, block = simple("data_insertatlist")
            block.inputs["INDEX"] = self.input_from_python_index(call.args[0], block_id, list_name=list_name)
            block.inputs["ITEM"] = self._item_input(call.args[1], block_id)
            return block_id
        if method == "pop":
            if len(call.args) > 1:
                raise self.error("list.pop() takes at most one argument", call)
            index_expr = call.args[0] if call.args else ast.Constant(value="last")
            block_id, block = simple("data_deleteoflist")
            block.inputs["INDEX"] = self.input_from_python_index(index_expr, block_id, list_name=list_name)
            return block_id
        if method == "clear":
            if call.args:
                raise self.error("list.clear() takes no arguments", call)
            block_id, _ = simple("data_deletealloflist")
            return block_id
        if method == "remove":
            if len(call.args) != 1:
                raise self.error("list.remove() takes exactly one argument", call)
            block_id, block = simple("data_deleteoflist")
            idx_id, idx = self.new_block("data_itemnumoflist", parent=block_id)
            idx.fields["LIST"] = field
            idx.inputs["ITEM"] = self._text_input(call.args[0], idx_id)
            block.inputs["INDEX"] = [3, idx_id, self.num(1)]
            return block_id
        if method == "extend":
            if len(call.args) != 1 or not isinstance(call.args[0], ast.List):
                raise self.error("list.extend() only supports a list literal", call)
            prev = prev_block_id
            for elt in call.args[0].elts:
                prev = self._list_method(list_name, "append", ast.Call(func=call.func, args=[elt], keywords=[]), prev)
            return prev
        raise self.error(f"list.{method}() is not supported", call)

    def compile_proc_call(self, call: ast.Call, prev_block_id: Optional[str]) -> str:
        info = self.current_procs[call.func.id]
        block_id, block = self.new_block("procedures_call", parent=prev_block_id)
        block.mutation = {
            "tagName": "mutation", "children": [],
            "proccode": info.proccode,
            "argumentids": _cjson(info.arg_ids),
        }  # no "warp" on calls: Scratch and TurboWarp read it from the definition only
        values: List[Optional[ast.expr]] = [None] * len(info.params)
        if len(call.args) > len(info.params):
            raise self.error(f"{info.name}() takes {len(info.params)} argument(s) but got {len(call.args)}", call)
        for i, a in enumerate(call.args):
            values[i] = a
        for kw in call.keywords:
            if kw.arg not in info.params:
                raise self.error(f"{info.name}() has no parameter named {kw.arg}", call)
            values[info.params.index(kw.arg)] = kw.value
        for i, arg_id in enumerate(info.arg_ids):
            v = values[i] if values[i] is not None else info.defaults[i]
            if v is None:
                raise self.error(f"{info.name}() is missing argument '{info.params[i]}'", call)
            if info.param_types[i] == "boolean":
                cond = self.condition_input(v, block_id)
                if cond:
                    block.inputs[arg_id] = cond
            else:
                block.inputs[arg_id] = self._item_input(v, block_id)
        self.link(prev_block_id, block_id)
        return block_id

    def _apply_inputs_fields(self, call: ast.Call, block: SB3Block, input_map: Dict[str, Any], field_map: Dict[str, Any], block_id: str):
        def arg_for(key):
            if isinstance(key, int):
                return call.args[key] if len(call.args) > key else None
            for kw in call.keywords:
                if kw.arg == key:
                    return kw.value
            return None

        for input_name, arg_key in input_map.items():
            value_expr = arg_for(arg_key)
            if value_expr is None:
                continue
            menu_spec = MENU_INPUT_SPECS.get(block.opcode, {}).get(input_name)
            if menu_spec is not None:
                menu_opcode, field_name, normalizer = menu_spec
                const = value_expr.value if isinstance(value_expr, ast.Constant) else self.constants.get(getattr(value_expr, "id", None))
                shadow_id, shadow_block = self.new_block(menu_opcode, parent=block_id)
                shadow_block.shadow = True
                if const is not None:
                    menu_value = str(const)
                    if normalizer:
                        menu_value = normalizer(menu_value)
                    if (menu_opcode == "text2speech_menu_voices" and menu_value not in TTS_VOICES) or \
                            (menu_opcode == "text2speech_menu_languages" and menu_value not in TTS_LANGUAGES):
                        raise self.error(f"unknown {field_name[:-1]} {menu_value!r}; use one of "
                                         f"{', '.join(TTS_VOICES if field_name == 'voices' else TTS_LANGUAGES)}",
                                         value_expr)
                    shadow_block.fields[field_name] = [menu_value, None]
                    block.inputs[input_name] = [1, shadow_id]
                else:
                    # A reporter dropped onto the menu (e.g. switch costume to (costume_var)).
                    shadow_block.fields[field_name] = ["", None]
                    reporter = self.input_from_expr(value_expr, block_id)
                    block.inputs[input_name] = [3, reporter[1], shadow_id]
                continue
            if input_name == "BROADCAST_INPUT":
                if isinstance(value_expr, ast.Constant):
                    block.inputs[input_name] = [1, self.create_broadcast_primitive(str(value_expr.value))]
                else:
                    reporter = self.input_from_expr(value_expr, block_id)
                    block.inputs[input_name] = [3, reporter[1], self.create_broadcast_primitive("message1")]
            elif input_name in {"COLOR", "COLOR2"} and isinstance(value_expr, ast.Constant) and isinstance(value_expr.value, str):
                block.inputs[input_name] = [1, [9, value_expr.value]]
            elif input_name in {"COLOR", "COLOR2"}:
                reporter = self.input_from_expr(value_expr, block_id)
                if reporter[0] == 1:
                    value = int(float(reporter[1][1]))
                    if value > 0xFFFFFF or value < 0:
                        # 0xAARRGGBB: a color picker can't hold alpha, so pass the number
                        # through a reporter (the VM reads alpha from the top byte)
                        add_id, add = self.new_block("operator_add", parent=block_id)
                        add.inputs["NUM1"] = [1, self.num(value)]
                        add.inputs["NUM2"] = [1, self.num(0)]
                        block.inputs[input_name] = [3, add_id, [9, "#000000"]]
                    else:
                        block.inputs[input_name] = [1, [9, "#%06x" % value]]
                else:
                    block.inputs[input_name] = reporter
                if reporter[0] == 3:
                    block.inputs[input_name] = [3, reporter[1], [9, "#000000"]]
            elif input_name in BOOLEAN_INPUTS:
                cond = self.condition_input(value_expr, block_id)
                if cond:
                    block.inputs[input_name] = cond
            elif input_name in {"MESSAGE", "QUESTION", "WORDS"}:
                if input_name == "WORDS" and isinstance(value_expr, ast.Constant) and len(str(value_expr.value)) > 128:
                    self.warn(("tts-long", str(value_expr.value)[:40]),
                              f"speak(): Scratch's Text to Speech only says the first 128 characters of "
                              f"{str(value_expr.value)[:40]!r}...; split the line")
                block.inputs[input_name] = self._text_input(value_expr, block_id)
            else:
                block.inputs[input_name] = self.input_from_expr(value_expr, block_id)

        for field_name, arg_key in field_map.items():
            value = arg_for(arg_key) if isinstance(arg_key, int) else arg_for(arg_key)
            if value is None:
                if isinstance(arg_key, str):
                    block.fields[field_name] = [str(arg_key), None]
                continue
            if isinstance(value, ast.Constant) or (isinstance(value, ast.Name) and field_name in {"VARIABLE", "LIST"}):
                literal = str(value.value) if isinstance(value, ast.Constant) else value.id
                if field_name == "VARIABLE":
                    block.fields[field_name] = [literal, self.resolve_variable_id(literal)]
                elif field_name == "LIST":
                    block.fields[field_name] = self.list_field(literal)
                elif field_name == "COLOR_PARAM":
                    block.fields[field_name] = [_normalize_pen_param(literal), None]
                elif field_name == "EFFECT":
                    block.fields[field_name] = [literal.upper().replace(" ", ""), None]
                else:
                    block.fields[field_name] = [literal, None]
            else:
                raise self.error(f"{field_name} must be a constant value", value)

    # ------------------------------------------------------------------
    # Events & procedures
    # ------------------------------------------------------------------

    def parse_event_decorator(self, dec: ast.expr) -> Optional[Tuple[str, Dict[str, Any], Dict[str, Any]]]:
        if isinstance(dec, ast.Name):
            simple = {"when_flag_clicked": "event_whenflagclicked", "when_sprite_clicked": "event_whenthisspriteclicked",
                      "when_stage_clicked": "event_whenstageclicked", "when_start_as_clone": "control_start_as_clone"}
            if dec.id in simple:
                return (simple[dec.id], {}, {})
        if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name):
            name = dec.func.id
            if name == "when_key_pressed" and dec.args:
                key = dec.args[0]
                if not isinstance(key, ast.Constant):
                    raise self.error("when_key_pressed requires a constant key", dec)
                return ("event_whenkeypressed", {}, {"KEY_OPTION": [_normalize_key_option(str(key.value)), None]})
            if name == "when_backdrop_switches_to" and dec.args:
                backdrop = dec.args[0]
                if not isinstance(backdrop, ast.Constant):
                    raise self.error("when_backdrop_switches_to requires a constant backdrop", dec)
                return ("event_whenbackdropswitchesto", {}, {"BACKDROP": [str(backdrop.value), None]})
            if name == "when_loudness_greater_than" and dec.args:
                return ("event_whengreaterthan", {"VALUE": dec.args[0]}, {"WHENGREATERTHANMENU": ["LOUDNESS", None]})
            if name == "when_timer_greater_than" and dec.args:
                return ("event_whengreaterthan", {"VALUE": dec.args[0]}, {"WHENGREATERTHANMENU": ["TIMER", None]})
            if name == "when_receive" and dec.args:
                msg = dec.args[0]
                if not isinstance(msg, ast.Constant):
                    raise self.error("when_receive requires a constant message", dec)
                broadcast = self.create_broadcast_primitive(str(msg.value))
                return ("event_whenbroadcastreceived", {}, {"BROADCAST_OPTION": [broadcast[1], broadcast[2]]})
        return None

    def parse_proc_decorators(self, func: ast.FunctionDef) -> ProcInfo:
        proccode, warp, explicit = None, None, False
        for dec in func.decorator_list:
            if isinstance(dec, ast.Name) and dec.id in ("warp", "run_without_screen_refresh"):
                warp = True
            elif isinstance(dec, ast.Name) and dec.id in ("no_warp", "with_screen_refresh"):
                warp = False
            elif isinstance(dec, ast.Call) and isinstance(dec.func, ast.Name) and dec.func.id == "custom_block":
                explicit = True
                if dec.args and isinstance(dec.args[0], ast.Constant):
                    proccode = str(dec.args[0].value)
                for kw in dec.keywords:
                    if kw.arg in {"name", "proccode"} and isinstance(kw.value, ast.Constant):
                        proccode = str(kw.value.value)
                    elif kw.arg == "warp" and isinstance(kw.value, ast.Constant):
                        warp = bool(kw.value.value)
                if not proccode:
                    raise self.error("custom_block requires a proccode string", dec)
            else:
                raise self.error(f"unknown decorator @{ast.unparse(dec)}", dec)
        if func.args.vararg or func.args.kwarg or func.args.kwonlyargs:
            raise self.error("*args, **kwargs and keyword-only parameters are not supported", func)
        info = ProcInfo(func, proccode=proccode, warp=warp, explicit=explicit)
        if explicit:
            placeholders = re.findall(r"%[snb]", proccode)
            if len(placeholders) != len(info.params):
                raise self.error("custom_block placeholders must match argument count", func)
            info.param_types = ["boolean" if p == "%b" else "string_number" for p in placeholders]
        return info

    PARAM_COPY_MIN_READS = 5

    def _param_copies(self, info: ProcInfo, body: List[ast.stmt]) -> Dict[str, str]:
        reads: Counter = Counter()
        module = ast.Module(body=list(body), type_ignores=[])
        taken: Set[str] = set()
        for n in ast.walk(module):
            if isinstance(n, ast.Name):
                if n.id.endswith("._stack"):
                    return {}
                taken.add(n.id)
                if isinstance(n.ctx, ast.Load):
                    reads[n.id] += 1
        out = {}
        for i, p in enumerate(info.params):
            local = f"{info.prefix}.{p}"
            if p in info.reporter_params and info.param_types[i] != "boolean" and local not in taken \
                    and reads[p] >= self.PARAM_COPY_MIN_READS:
                out[p] = local
        return out

    def _index_aliases(self, info: ProcInfo, body: List[ast.stmt]) -> Dict[str, str]:
        """Parameters used as a list index at least twice and never reassigned."""
        params = [p for p in info.params if p in info.reporter_params
                  and info.param_types[info.params.index(p)] != "boolean"]
        self._local_aliased = set()
        uses: Counter = Counter()
        module = ast.Module(body=list(body), type_ignores=[])
        for n in ast.walk(module):
            if isinstance(n, ast.Name) and n.id.endswith("._stack"):
                return {}  # recursive: a per-call alias would be clobbered
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and n.id in params:
                params.remove(n.id)
            if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) and \
                    (self.is_list_name(n.value.id) or n.value.id in self.const_lists):
                sl = n.slice
                if isinstance(sl, ast.BinOp) and isinstance(sl.op, (ast.Add, ast.Sub)) and isinstance(sl.right, ast.Constant):
                    sl = sl.left
                if isinstance(sl, ast.Name):
                    uses[sl.id] += 1
        out = {p: f"{info.prefix}.{p}+1" for p in params if uses[p] >= 2}
        # Locals: keep `v+1` up to date after every assignment to v (only this
        # function writes its locals), when uses outnumber twice the stores.
        stores: Counter = Counter()
        for n in ast.walk(module):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                stores[n.id] += 1
        local_prefix = info.prefix + "."
        for name, k in uses.items():
            if name.startswith(local_prefix) and name not in out and stores[name] and k >= 2 * stores[name] + 1:
                out[name] = name + "+1"
                self._local_aliased.add(name)
        return out

    def compile_proc_definition(self, info: ProcInfo):
        proto_id, proto = self.new_block("procedures_prototype")
        proto.shadow = True
        proto.mutation = {
            "tagName": "mutation", "children": [],
            "proccode": info.proccode,
            "argumentids": _cjson(info.arg_ids),
            "argumentnames": _cjson(info.params),
            "argumentdefaults": _cjson(["false" if t == "boolean" else "" for t in info.param_types]),
            "warp": "true" if info.warp else "false",
        }
        def_id, def_block = self.new_block("procedures_definition", parent=None, top_level=True)
        def_block.inputs["custom_block"] = [1, proto_id]
        proto.parent = def_id
        for name, arg_id, arg_type in zip(info.params, info.arg_ids, info.param_types):
            opcode = "argument_reporter_boolean" if arg_type == "boolean" else "argument_reporter_string_number"
            rep_id, rep = self.new_block(opcode, parent=proto_id)
            rep.shadow = True
            rep.fields["VALUE"] = [name, None]
            proto.inputs[arg_id] = [1, rep_id]
        self.record_line(info.node, def_id)

        prev_args, prev_str = self.proc_arg_types, self._current_str_params
        self.proc_arg_types = {name: info.param_types[i] for i, name in enumerate(info.params)}
        self._current_str_params = set(info.param_str)
        body = info.lowered
        if body and isinstance(body[-1], ast.Return):
            body = body[:-1]  # falling off the end needs no stop block
        # Copies/aliases of parameters live in sprite variables, so only for procedures
        # that can't re-enter: not recursive, and run without screen refresh (no
        # other script can call them while they are paused).
        reentrant = info.name in getattr(self, "_recursive_procs", set()) or not info.warp
        copies = {} if reentrant else self._param_copies(info, body)
        if copies:
            # A parameter read many times is copied into a local once: each read is
            # then an inline variable reference instead of an argument-reporter block.
            from .lowering import Renamer
            body = [ast.Assign(targets=[ast.Name(id=local, ctx=ast.Store())], value=ast.Name(id=p, ctx=ast.Load()),
                               lineno=None) for p, local in copies.items()] + \
                [Renamer(copies).visit(copy.deepcopy(stmt)) for stmt in body]
            for p, local in copies.items():
                if p in info.param_str:
                    self.string_names.add(local)
        aliases = self._index_aliases(info, body)
        if reentrant:
            aliases = {k: v for k, v in aliases.items() if k in self._local_aliased}
        if aliases:
            # `p + 1` computed once: every `items[p]` then reads a variable instead of
            # an (argument reporter + add) pair. Lossless; smaller and faster.
            entry = [ast.Assign(targets=[ast.Name(id=alias, ctx=ast.Store())],
                                value=ast.BinOp(left=ast.Name(id=p, ctx=ast.Load()), op=ast.Add(),
                                                right=ast.Constant(value=1)), lineno=None)
                     for p, alias in aliases.items() if p not in self._local_aliased]
            body = entry + list(body)
        prev_alias = self._index_alias
        self._index_alias = aliases
        try:
            body_id = self.compile_body(body, def_id)
        finally:
            self.proc_arg_types, self._current_str_params = prev_args, prev_str
            self._index_alias = prev_alias
        if body_id:
            def_block.next = body_id
            self.current_target.blocks[body_id].parent = def_id
        return def_id

    def compile_event_function(self, func: ast.FunctionDef, event: Tuple[str, Dict[str, Any], Dict[str, Any]], body: List[ast.stmt]):
        opcode, inputs, fields = event
        hat_id, hat_block = self.new_block(opcode, parent=None, top_level=True)
        hat_block.fields.update(fields)
        for input_name, input_expr in inputs.items():
            hat_block.inputs[input_name] = self.input_from_expr(input_expr, hat_id)
        self.record_line(func, hat_id)
        if body and isinstance(body[-1], ast.Return):
            body = body[:-1]
        body_id = self.compile_body(body, hat_id)
        if body_id:
            hat_block.next = body_id
            self.current_target.blocks[body_id].parent = hat_id
        return hat_id

    def decide_warp(self, procs: Dict[str, ProcInfo]):
        """A procedure runs without screen refresh unless it (transitively) waits or loops forever."""
        def direct_yields(info: ProcInfo) -> bool:
            for n in ast.walk(ast.Module(body=info.lowered, type_ignores=[])):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in YIELDING_CALLS:
                    return True
                if isinstance(n, ast.While) and isinstance(n.test, ast.Constant) and n.test.value is True:
                    return True
            return False
        yields = {name: direct_yields(info) for name, info in procs.items()}
        graph = call_graph(procs)
        changed = True
        while changed:
            changed = False
            for name in procs:
                if not yields[name] and any(yields.get(c) for c in graph[name]):
                    yields[name] = True
                    changed = True
        for name, info in procs.items():
            if info.warp is None:
                info.warp = not yields[name]
            elif info.warp and yields[name] and not info.explicit:
                self.warn(("warp-yield", name), f"{name}() is marked @warp but waits or loops forever; it may freeze the project")

    # ------------------------------------------------------------------
    # Planning (frontend -> lowered units)
    # ------------------------------------------------------------------

    def _collect_list_names(self, stmts: List[ast.stmt], out: Set[str]):
        for n in ast.walk(ast.Module(body=stmts, type_ignores=[])):
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                if self._is_list_value(n.value, n.targets[0].id):
                    out.add(n.targets[0].id)
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name):
                if n.func.attr in {"append", "insert", "pop", "clear", "remove", "extend"}:
                    out.add(n.func.value.id)
            elif isinstance(n, ast.Delete):
                for t in n.targets:
                    if isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name):
                        out.add(t.value.id)

    def _collect_mutations(self, stmts: List[ast.stmt]):
        for n in ast.walk(ast.Module(body=stmts, type_ignores=[])):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name):
                if n.func.attr in {"append", "insert", "pop", "clear", "remove", "extend"}:
                    self.mutated_lists.add(n.func.value.id)
            elif isinstance(n, (ast.Assign, ast.AugAssign)):
                targets = n.targets if isinstance(n, ast.Assign) else [n.target]
                for t in targets:
                    if isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name):
                        self.mutated_lists.add(t.value.id)
            elif isinstance(n, ast.Delete):
                for t in n.targets:
                    if isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name):
                        self.mutated_lists.add(t.value.id)

    def _split_context(self, plan: ContextPlan):
        local_defs: Dict[str, ast.FunctionDef] = {}
        for stmt in plan.body:
            if isinstance(stmt, ast.FunctionDef):
                event = None
                for dec in stmt.decorator_list:
                    event = self.parse_event_decorator(dec)
                    if event:
                        break
                if event:
                    if len(stmt.decorator_list) > 1:
                        raise self.error("event handlers take exactly one event decorator", stmt)
                    if stmt.args.args:
                        raise self.error("event handlers can't take parameters", stmt)
                    plan.event_defs.append((stmt, event))
                else:
                    local_defs[stmt.name] = stmt
            elif isinstance(stmt, (ast.Import, ast.ImportFrom)):
                continue
            elif (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) and isinstance(stmt.value.func, ast.Name)
                  and stmt.value.func.id == "declare"):
                if stmt.value.args:
                    raise self.error("declare() takes keyword arguments only: declare(score=0, items=[1, 2])", stmt)
                for kw in stmt.value.keywords:
                    plan.declarations.append((kw.arg, kw.value))
            else:
                stmt._scratchpy_toplevel = True
                plan.implicit.append(stmt)
        # Pull in library functions this target calls (transitively).
        available = dict(self.library)
        available.update(local_defs)
        needed: Dict[str, ast.FunctionDef] = dict(local_defs)
        frontier = [s for s in plan.body if not isinstance(s, ast.FunctionDef)] + [f for f, _ in plan.event_defs] + list(local_defs.values())
        while frontier:
            node = frontier.pop()
            for n in ast.walk(node):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in available and n.func.id not in needed:
                    needed[n.func.id] = available[n.func.id]
                    frontier.append(available[n.func.id])
        for name, fn in needed.items():
            plan.procs[name] = self.parse_proc_decorators(fn)

    def _compute_globals(self, plans: List[ContextPlan]):
        """Names that live on the stage (visible to every sprite)."""
        stage_plans = [p for p in plans if p.kind == "stage"]
        global_names: Set[str] = set()
        units: List[Tuple[ContextPlan, str, NameUse]] = []
        for p in plans:
            for f, _e in p.event_defs:
                units.append((p, "event", names_in(f)))
            for info in p.procs.values():
                units.append((p, "proc", names_in(info.node)))
            units.append((p, "implicit", names_in(p.implicit)))
        for p in stage_plans:
            stage_stored: Set[str] = set()
            for plan_, kind, use in units:
                if plan_ is p:
                    stage_stored |= use.stored
            for name in stage_stored:
                refs = [(plan_, kind, use) for plan_, kind, use in units if name in use.all]
                only_stage = all(plan_ is p for plan_, _k, _u in refs)
                if only_stage and len(refs) == 1 and refs[0][1] == "proc":
                    continue
                if only_stage and all(name in u.for_targets for _p, _k, u in refs if _k != "implicit"):
                    continue
                global_names.add(name)
        for p in stage_plans:
            global_names |= {name for name, _v in p.declarations}
        # main-file top-level variables become globals when explicit sprites use them
        default = [p for p in plans if p.kind == "default"]
        explicit = [p for p in plans if p.kind != "default"]
        if default and explicit:
            top_stored = names_in(default[0].implicit).stored
            used_elsewhere: Set[str] = set()
            for p in explicit:
                for f, _e in p.event_defs:
                    used_elsewhere |= names_in(f).all
                for info in p.procs.values():
                    used_elsewhere |= names_in(info.node).all
                used_elsewhere |= names_in(p.implicit).all
            global_names |= (top_stored & used_elsewhere)
        # Loader status (see compiler/packing.py) is always a stage global.
        for tree in self._all_trees:
            global_names |= names_in(tree).all & set(LOAD_NAMES)
        self.global_names = global_names

    def plan_target(self, plan: ContextPlan, string_refs: Set[str]):
        target = plan.target
        self.current_target = target
        protected = self.global_names | set(self.constants) | set(self.const_lists) | string_refs | \
            {name for name, _v in plan.declarations}
        counts: Counter = Counter()
        unit_names: List[Set[str]] = [names_in(f).all for f, _e in plan.event_defs]
        unit_names += [names_in(info.node).all for info in plan.procs.values()]
        unit_names.append(names_in(plan.implicit).all)
        for names in unit_names:
            counts.update(names)

        # 1. localize
        used_prefixes: Set[str] = set(plan.procs)
        localized_events = []
        for f, event in plan.event_defs:
            prefix = f.name
            k = 2
            while prefix in used_prefixes:
                prefix = f"{f.name}{k}"
                k += 1
            used_prefixes.add(prefix)
            localized_events.append((f, event, prefix, localize(f, prefix, False, protected, counts, None)))
        # Names some code uses as a *shared* variable: read without assigning in a
        # Python-scoped function, or used at all in event scripts / legacy blocks.
        shared_uses: Set[str] = set()
        for info in plan.procs.values():
            u = names_in(info.node)
            if info.explicit:
                shared_uses |= u.all - set(info.params)
            else:
                shared_uses |= u.loaded - u.stored - u.for_targets - set(info.params) - u.declared_global
        for f, _e in plan.event_defs:
            u = names_in(f)
            shared_uses |= u.all - u.for_targets
        shared_uses |= names_in(plan.implicit).all
        scope_warnings: List[Tuple[str, ast.AST]] = []
        localized_procs = {name: localize(info.node, info.prefix, True, protected, counts, info,
                                          python_scoping=not info.explicit, warnings=scope_warnings,
                                          shared_uses=shared_uses)
                           for name, info in plan.procs.items()}
        for var, fn in scope_warnings:
            self.warn(("scope", fn.name, var),
                      f"{getattr(fn, '_scratchpy_file', self.filename)}:{fn.lineno}: '{var}' is assigned in {fn.name}() "
                      f"without `global`, so it is local to {fn.name}() (Python rules), but '{var}' is also used "
                      f"elsewhere in this sprite. Add `global {var}` if you meant the shared variable.")
        implicit = plan.implicit

        # 2. list names
        list_names: Set[str] = set(self.const_lists)
        for body in list(localized_procs.values()) + [b for *_x, b in localized_events] + [implicit]:
            self._collect_list_names(body, list_names)
        list_names |= {n for n in self.global_lists}
        for name, value in plan.declarations:
            if isinstance(value, (ast.List, ast.ListComp)) or self._is_list_value(value, name):
                list_names.add(name)
        plan.list_names = list_names

        # 3. lower
        for name, info in plan.procs.items():
            lowerer = Lowerer(info.prefix, plan.procs, list_names, info)
            info.lowered = fold_call_temps(lowerer.lower_loops(lowerer.lower_block(localized_procs[name])), info.prefix)
            self._forced_str |= lowerer.string_names
        for f, event, prefix, body in localized_events:
            lowerer = Lowerer(prefix, plan.procs, list_names)
            plan.events.append((f, event, fold_call_temps(lowerer.lower_loops(lowerer.lower_block(body)), prefix)))
            self._forced_str |= lowerer.string_names
        flag_prefix = "flag"
        while flag_prefix in used_prefixes:
            flag_prefix += "_"
        lowerer = Lowerer(flag_prefix, plan.procs, list_names)
        lowered_implicit = []
        for stmt in implicit:
            for new in lowerer.lower_loops(lowerer.lower_block([stmt])):
                if new is stmt or getattr(stmt, "_scratchpy_toplevel", False):
                    new._scratchpy_toplevel = True
                lowered_implicit.append(new)
        plan.implicit = lowered_implicit
        self._forced_str |= lowerer.string_names

        # 4. recursion
        groups = recursive_groups(call_graph(plan.procs))
        for name, cycle in groups.items():
            add_recursion_frames(plan.procs[name], cycle)
            list_names.add(f"{plan.procs[name].prefix}._stack")

        for body in [i.lowered for i in plan.procs.values()] + [b for _f, _e, b in plan.events] + [plan.implicit]:
            self._collect_mutations(body)
        self.decide_warp(plan.procs)

    # ------------------------------------------------------------------
    # Emission
    # ------------------------------------------------------------------

    def emit_target(self, plan: ContextPlan, comments: List[Dict[str, Any]]):
        target = plan.target
        self.current_target = target
        self.current_procs = plan.procs
        self.line_to_block = {}
        self._current_str_params = set()

        for name, value in plan.declarations:
            v = self.consteval.evaluate(copy.deepcopy(value))
            if v is NotConstant:
                raise self.error(f"declare({name}=...) needs a constant value", value)
            if isinstance(v, (list, tuple)):
                if not ConstEvaluator.is_flat_list(v):
                    raise self.error("declared lists may only hold numbers and strings", value)
                self.resolve_list_id(name, [scratch_value(x) for x in v])
                owner = self.stage if name in self.global_lists else target
                owner.lists[self.get_list_id(name)][1] = [scratch_value(x) for x in v]
            else:
                var_id = self.resolve_variable_id(name)
                owner = self.stage if name in self.global_variables else target
                owner.variables[var_id][1] = scratch_value(v)
        for name in sorted(plan.list_names):
            if name in self.const_lists or name in self.global_lists:
                continue
            if name in self.global_names and not target.is_stage:
                continue
            self.resolve_list_id(name, [])

        # procedures that can re-enter themselves keep per-call argument reporters
        self._recursive_procs = set(recursive_groups(call_graph(plan.procs)))
        for info in plan.procs.values():
            self._unit_start(f"{target.name}.{info.name}()")
            self.compile_proc_definition(info)
        for f, event, body in plan.events:
            self._unit_start(f"{target.name}.@{f.name}")
            self.compile_event_function(f, event, body)
        if plan.implicit:
            self._unit_start(f"{target.name}.<flag>")
            hat_id, hat_block = self.new_block("event_whenflagclicked", parent=None, top_level=True)
            body_id = self.compile_body(plan.implicit, hat_id)
            if body_id:
                hat_block.next = body_id
                target.blocks[body_id].parent = hat_id
            else:
                del target.blocks[hat_id]  # only data lists: nothing to run
        self._unit_start(None)
        self.layout(target)
        self.attach_comments(target, comments)

    def _unit_start(self, label: Optional[str]):
        if self._current_unit is not None:
            self._unit_block_counts[self._current_unit] = self.block_id_counter - self._unit_mark
        self._current_unit = label
        self._unit_mark = self.block_id_counter

    def layout(self, target: ScratchTarget):
        """Stack scripts in columns so the project is readable in the editor."""
        children: Dict[str, int] = Counter()
        for b in target.blocks.values():
            if b.shadow:
                continue
            top = b
            seen = set()
            while top.parent and top.id not in seen:
                seen.add(top.id)
                top = target.blocks[top.parent]
            children[top.id] += 1
        x, y = 0, 0
        column_height = 2400
        for b in target.blocks.values():
            if not b.topLevel:
                continue
            height = 40 + children.get(b.id, 1) * 28
            if y > 0 and y + height > column_height:
                x += 520
                y = 0
            b.x, b.y = x, y
            y += height + 40

    # ------------------------------------------------------------------
    # Assets
    # ------------------------------------------------------------------

    def _load_costumes(self, plan: ContextPlan):
        target = plan.target
        for value, node in plan.costume_specs:
            if isinstance(value, str):
                name, path, center = Path(value).stem, value, None
            elif isinstance(value, (list, tuple)) and len(value) in (2, 4):
                name, path = value[0], value[1]
                center = (value[2], value[3]) if len(value) == 4 else None
            else:
                raise self.error("costume entries are 'path' or (name, path) or (name, path, cx, cy)", node)
            target.costumes.append(self.asset_store.costume(self.asset_store.resolve(path, node), str(name), center))
        for value, node in plan.sound_specs:
            if isinstance(value, str):
                name, path = Path(value).stem, value
            elif isinstance(value, (list, tuple)) and len(value) == 2:
                name, path = value
            else:
                raise self.error("sound entries are 'path' or (name, path)", node)
            target.sounds.append(self.asset_store.sound(self.asset_store.resolve(path, node), str(name)))

    def _default_costume(self, target: ScratchTarget):
        if target.is_stage:
            target.costumes.append(self.asset_store.costume(ASSETS_DIR / "backdrop_white.svg", "backdrop1", (240, 180)))
        else:
            target.costumes.append(self.asset_store.costume(ASSETS_DIR / "sprite_default.svg", "costume1", (48, 50)))

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------

    def compile(self, python_code: str, filename: Optional[str] = None) -> Dict[str, Any]:
        self.filename = str(filename) if filename else "<source>"
        if filename:
            self.asset_store.search_dirs.insert(0, Path(filename).resolve().parent)
        self.load_program(python_code, self.filename)
        self._resolve_constants()

        plans = list(self.contexts)
        default_sprite = None
        if self.default_body or not any(p.kind == "sprite" for p in plans):
            default_sprite = ScratchTarget("Sprite1", is_stage=False)
            self.targets.append(default_sprite)
            default_plan = ContextPlan(default_sprite, self.default_body, "default")
            plans.append(default_plan)
        if not any(p.kind == "stage" for p in plans):
            plans.insert(0, ContextPlan(self.stage, [], "stage"))
        plans.sort(key=lambda p: 0 if p.kind == "stage" else 1)

        # Global string refs (show_variable("x"), of("x", ...)).
        string_refs: Set[str] = set()
        for tree in self._all_trees:
            string_refs |= names_in(tree).string_refs

        self._forced_str: Set[str] = set()
        for plan in plans:
            self._split_context(plan)
        self._compute_globals(plans)

        # Stage data: constant lists and globals live on the stage.
        self.current_target = self.stage
        # Constant lists are added to the stage lazily (list_field) when code reads
        # them, so compile-time-only intermediates never ship in the project.
        for plan in plans:
            self.plan_target(plan, string_refs)
        self.current_target = self.stage
        all_lists = set().union(*(p.list_names for p in plans))
        for name in sorted(self.global_names):
            if name in all_lists:
                self.resolve_list_id(name, [])
            else:
                self.resolve_variable_id(name)

        self.infer_string_names(plans)
        self.string_names |= self._forced_str
        self.warn_undefined_names(plans)

        comments_by_target: Dict[ScratchTarget, List[Dict[str, Any]]] = {p.target: [] for p in plans}
        fallback = default_sprite or self.stage
        for comment in self.comment_tokens:
            owner = fallback
            for p in plans:
                rng = getattr(p, "range", None)
                if rng and rng[0] <= comment["line"] <= rng[1] and rng[2] in (None, self.filename):
                    owner = p.target
                    break
            comments_by_target.setdefault(owner, []).append(comment)

        for plan in plans:
            self._load_costumes(plan)
            if not plan.target.costumes:
                self._default_costume(plan.target)
            self.emit_target(plan, comments_by_target.get(plan.target, []))

        self.warn_likely_list_index_mismatches(plans)
        pragma = read_pragma(python_code)
        if self.pack is None:
            self.pack = pragma.get("pack", "auto")
        # auto: if the project would be close to Scratch's 5 MB limit, also apply the
        # other game-lossless compactions (short local names, no hidden shadows)
        auto_compact = self.pack == "auto" and self.short_locals is None and self.drop_shadows is None \
            and not pragma.get("short_locals") is False
        if self.short_locals is None:
            self.short_locals = pragma.get("short_locals", False)
        if self.drop_shadows is None:
            self.drop_shadows = pragma.get("drop_shadows", False)
        self.pack_report = pack_lists(self, self.pack)
        finalize_load_vars(self, bool(self.pack_report.get("packed")))
        if self.short_locals:
            self.pack_report["short_locals_saved"] = short_local_names(self)
        project = self.build_project(python_code)
        if auto_compact and not (self.short_locals and self.drop_shadows):
            size = len(json.dumps(project, separators=(",", ":")))
            if size > AUTO_COMPACT_BYTES:
                self.pack_report["auto_compact"] = size
                if not self.short_locals:
                    self.short_locals = True
                    self.pack_report["short_locals_saved"] = short_local_names(self)
                self.drop_shadows = True
                project = self.build_project(python_code)
        return project

    def build_project(self, python_code: str) -> Dict[str, Any]:
        # Stage first, then sprites in declaration order.
        ordered = [self.stage] + [t for t in self.targets if not t.is_stage]
        project = {
            "targets": [],
            "monitors": [],
            "extensions": sorted(self.extensions_used),
            "meta": {"semver": "3.0.0", "vm": "0.2.0", "agent": "scratchpy"},
        }
        if self.embed_source:
            project["meta"]["pythonSource"] = python_code
        if self.warnings:
            project["meta"]["compilerWarnings"] = list(self.warnings)
        for idx, target in enumerate(ordered):
            target.layerOrder = idx
            target_dict = {
                "isStage": target.is_stage,
                "name": target.name,
                "variables": target.variables,
                "lists": target.lists,
                "broadcasts": {msg_id: name for name, msg_id in self.broadcasts.items()} if target.is_stage else {},
                "blocks": {bid: block.to_dict() for bid, block in target.blocks.items()},
                "comments": target.comments,
                "currentCostume": target.current_costume,
                "costumes": target.costumes,
                "sounds": target.sounds,
                "volume": target.volume,
                "layerOrder": target.layerOrder,
            }
            if target.is_stage:
                target_dict.update({"tempo": 60, "videoTransparency": 50, "videoState": "on", "textToSpeechLanguage": None})
            else:
                target_dict.update({"visible": target.visible, "x": target.x, "y": target.y, "size": target.size,
                                    "direction": target.direction, "draggable": target.draggable,
                                    "rotationStyle": target.rotationStyle})
            project["targets"].append(target_dict)
        if self.drop_shadows:
            self.pack_report["drop_shadows_saved"] = drop_obscured_shadows(project)
        compress_block_ids(project)
        self.stats = {
            "blocks": sum(len(t.blocks) for t in self.targets),
            "targets": {t.name: len(t.blocks) for t in ordered},
            "units": dict(sorted(self._unit_block_counts.items(), key=lambda kv: -kv[1])),
            "data_list_items": sum(len(v[1]) for t in self.targets for v in t.lists.values()),
            "variables": sum(len(t.variables) for t in self.targets),
            "lists": sum(len(t.lists) for t in self.targets),
            "procedures": sum(1 for t in self.targets for b in t.blocks.values() if b.opcode == "procedures_definition"),
        }
        return project

    def warn_undefined_names(self, plans: List[ContextPlan]):
        """Python's NameError, as a warning: a variable read but never assigned anywhere.
        (Scratch would silently read 0.)"""
        stored: Set[str] = set(self.constants) | set(self.const_lists) | self.compile_time_only
        for tree in self._all_trees:
            u = names_in(tree)
            stored |= u.stored | u.declared_global
        for plan in plans:
            stored |= {name for name, _v in plan.declarations}
            for info in plan.procs.values():
                stored |= set(info.params)
        for t in self.targets:
            stored |= {v[0] for v in t.variables.values()} | {v[0] for v in t.lists.values()}
        for plan in plans:
            bodies = [(info.node.name, info.lowered) for info in plan.procs.values()]
            bodies += [(f.name, b) for f, _e, b in plan.events] + [("<flag>", plan.implicit)]
            for fname, body in bodies:
                mod = ast.Module(body=body, type_ignores=[])
                callees = {id(c.func) for c in ast.walk(mod) if isinstance(c, ast.Call)}
                for n in ast.walk(mod):
                    if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and id(n) not in callees and n.id not in stored \
                            and "." not in n.id and n.id not in ("True", "False", "math", "random"):
                        self.warn(("undefined", n.id), f"{getattr(n, '_scratchpy_file', self.filename)}:"
                                  f"{getattr(n, 'lineno', '?')}: '{n.id}' is read in {fname}() but never assigned "
                                  f"anywhere (Scratch would read 0). Typo?")

    def warn_likely_list_index_mismatches(self, plans: List[ContextPlan]):
        for plan in plans:
            body = plan.body
            list_lengths: Dict[str, int] = {}
            for stmt in ast.walk(ast.Module(body=body, type_ignores=[])):
                if isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.List):
                    for target in stmt.targets:
                        if isinstance(target, ast.Name):
                            list_lengths[target.id] = len(stmt.value.elts)
            list_lengths = {k: v for k, v in list_lengths.items() if k not in self.mutated_lists}
            if not list_lengths:
                continue
            compiler = self

            class Visitor(ast.NodeVisitor):
                def __init__(self):
                    self.loop_ranges: List[Dict[str, Tuple[int, int, int]]] = []

                def visit_For(self, node: ast.For):
                    pushed = False
                    if isinstance(node.target, ast.Name):
                        r = self.constant_range(node.iter)
                        if r:
                            current = dict(self.loop_ranges[-1]) if self.loop_ranges else {}
                            current[node.target.id] = r
                            self.loop_ranges.append(current)
                            pushed = True
                    self.generic_visit(node)
                    if pushed:
                        self.loop_ranges.pop()

                def visit_Subscript(self, node: ast.Subscript):
                    if isinstance(node.value, ast.Name) and node.value.id in list_lengths:
                        self.check(node.value.id, node.slice, node)
                    self.generic_visit(node)

                @staticmethod
                def constant_int(expr):
                    if isinstance(expr, ast.Constant) and isinstance(expr.value, int) and not isinstance(expr.value, bool):
                        return expr.value
                    return None

                def constant_range(self, expr):
                    if not (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and expr.func.id == "range"):
                        return None
                    vals = [self.constant_int(a) for a in expr.args]
                    if None in vals or not vals:
                        return None
                    if len(vals) == 1:
                        return (0, vals[0], 1)
                    return (vals[0], vals[1], vals[2] if len(vals) == 3 else 1)

                def check(self, list_name, index_expr, node):
                    length = list_lengths[list_name]
                    lineno = getattr(node, "lineno", "?")
                    c = self.constant_int(index_expr)
                    if c is not None and c >= length:
                        compiler.warn(("constant-list-index", list_name, c, lineno),
                                      f"Line {lineno}: {list_name}[{c}] is out of range for a {length}-item Python list. "
                                      "DSL list indexes are 0-based; the compiler shifts them to Scratch's 1-based list slots.")
                        return
                    if not isinstance(index_expr, ast.Name) or not self.loop_ranges:
                        return
                    r = self.loop_ranges[-1].get(index_expr.id)
                    if not r:
                        return
                    start, stop, step = r
                    if step <= 0:
                        return
                    if start == 1 and stop == length + 1:
                        compiler.warn(("scratch-style-loop", list_name, index_expr.id, lineno),
                                      f"Line {lineno}: {list_name}[{index_expr.id}] is inside range(1, {stop}) for a "
                                      f"{length}-item list. This looks like Scratch-style 1-based indexing, but the DSL uses "
                                      "normal Python indexes and then shifts to Scratch list slots. Use range(0, "
                                      f"{length}) or {list_name}[{index_expr.id} - 1] if you meant to visit every item.")
                    elif stop - 1 >= length:
                        compiler.warn(("loop-list-index", list_name, index_expr.id, lineno),
                                      f"Line {lineno}: {list_name}[{index_expr.id}] may read index {stop - 1} from a "
                                      f"{length}-item Python list. DSL list indexes are 0-based; the compiler shifts them "
                                      "to Scratch's 1-based list slots.")

            for stmt in body:
                Visitor().visit(stmt)

    def save_sb3(self, project: Dict[str, Any], output_path: str):
        with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("project.json", json.dumps(project, separators=(",", ":")))
            for md5ext, content in self.asset_store.files.items():
                zf.writestr(md5ext, content)


# ---------------------------------------------------------------------------
# Block call specs: name -> (opcode, input_map, field_map, extension)
# ---------------------------------------------------------------------------

STATEMENT_CALLS: Dict[str, Tuple[str, Dict[str, Any], Dict[str, Any], Optional[str]]] = {
    # motion
    "move": ("motion_movesteps", {"STEPS": 0}, {}, None),
    "turn_right": ("motion_turnright", {"DEGREES": 0}, {}, None),
    "turn_left": ("motion_turnleft", {"DEGREES": 0}, {}, None),
    "go_to": ("motion_goto", {"TO": 0}, {}, None),
    "go_to_xy": ("motion_gotoxy", {"X": 0, "Y": 1}, {}, None),
    "glide_to": ("motion_glideto", {"SECS": 0, "TO": 1}, {}, None),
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
    "next_backdrop": ("looks_nextbackdrop", {}, {}, None),
    "change_size": ("looks_changesizeby", {"CHANGE": 0}, {}, None),
    "set_size": ("looks_setsizeto", {"SIZE": 0}, {}, None),
    "change_effect": ("looks_changeeffectby", {"CHANGE": 1}, {"EFFECT": 0}, None),
    "set_effect": ("looks_seteffectto", {"VALUE": 1}, {"EFFECT": 0}, None),
    "clear_graphic_effects": ("looks_cleargraphiceffects", {}, {}, None),
    "show": ("looks_show", {}, {}, None),
    "hide": ("looks_hide", {}, {}, None),
    "go_to_back": ("looks_gotofrontback", {}, {"FRONT_BACK": "back"}, None),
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

    # text to speech (extension; needs internet at runtime; speaks the first 128 characters)
    "speak_and_wait": ("text2speech_speakAndWait", {"WORDS": 0}, {}, "text2speech"),
    "speak": ("text2speech_speakAndWait", {"WORDS": 0}, {}, "text2speech"),
    "set_voice": ("text2speech_setVoice", {"VOICE": 0}, {}, "text2speech"),
    "set_language": ("text2speech_setLanguage", {"LANGUAGE": 0}, {}, "text2speech"),

    # data
    "show_variable": ("data_showvariable", {}, {"VARIABLE": 0}, None),
    "hide_variable": ("data_hidevariable", {}, {"VARIABLE": 0}, None),
    "show_list": ("data_showlist", {}, {"LIST": 0}, None),
    "hide_list": ("data_hidelist", {}, {"LIST": 0}, None),
}

REPORTER_CALLS: Dict[str, Tuple[str, Dict[str, Any], Dict[str, Any], Optional[str]]] = {
    "x_position": ("motion_xposition", {}, {}, None),
    "y_position": ("motion_yposition", {}, {}, None),
    "direction": ("motion_direction", {}, {}, None),
    "size": ("looks_size", {}, {}, None),
    "costume_number": ("looks_costumenumbername", {}, {"NUMBER_NAME": "number"}, None),
    "costume_name": ("looks_costumenumbername", {}, {"NUMBER_NAME": "name"}, None),
    "backdrop_number": ("looks_backdropnumbername", {}, {"NUMBER_NAME": "number"}, None),
    "backdrop_name": ("looks_backdropnumbername", {}, {"NUMBER_NAME": "name"}, None),
    "volume": ("sound_volume", {}, {}, None),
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
    "list_length": ("data_lengthoflist", {}, {"LIST": 0}, None),
    "list_item": ("data_itemoflist", {"INDEX": 1}, {"LIST": 0}, None),
    "list_contains": ("data_listcontainsitem", {"ITEM": 1}, {"LIST": 0}, None),
    "list_item_index": ("data_itemnumoflist", {"ITEM": 1}, {"LIST": 0}, None),
}


# ---------------------------------------------------------------------------
# Convenience wrappers (used by the CLI, GUI and MCP server)
# ---------------------------------------------------------------------------

def compile_code(python_code: str, output_path: str, filename: Optional[str] = None) -> Dict[str, Any]:
    compiler = SB3Compiler(embed_source=True)
    project = compiler.compile(python_code, filename=filename)
    compiler.save_sb3(project, output_path)
    return {
        "success": True,
        "output_path": output_path,
        "block_count": compiler.stats["blocks"],
        "asset_count": len(compiler.asset_store.files),
        "warnings": list(compiler.warnings),
        "stats": compiler.stats,
        "project": project,
    }


def compile_file(input_path: str, output_path: str) -> Dict[str, Any]:
    with open(input_path, "r", encoding="utf-8") as f:
        python_code = f.read()
    return compile_code(python_code, output_path, filename=str(Path(input_path).resolve()))


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Compile Scratch-Python to SB3")
    parser.add_argument("input", nargs="?", help="Input Python file (or - for stdin)")
    parser.add_argument("-o", "--output", default="output.sb3", help="Output SB3 file")
    parser.add_argument("-c", "--code", help="Python code to compile")
    args = parser.parse_args()

    try:
        if args.code:
            result = compile_code(args.code, args.output)
        elif args.input == "-":
            result = compile_code(sys.stdin.read(), args.output)
        elif args.input:
            result = compile_file(args.input, args.output)
        else:
            parser.print_help()
            sys.exit(1)
    except CompileError as e:
        print(e.format(), file=sys.stderr)
        sys.exit(1)

    print("Compiled successfully!")
    print(f"  Output: {result['output_path']}")
    print(f"  Blocks: {result['block_count']}")
    print(f"  Assets: {result['asset_count']}")
    for warning in result.get("warnings", []):
        print(f"  Warning: {warning}")


if __name__ == "__main__":
    main()
