#!/usr/bin/env python3
"""
SB3 -> Python DSL decompiler.

Produces code the compiler accepts again: sprites/stage, variables and lists
(with their contents), custom blocks with arguments (as @custom_block
functions that keep the original proccode and warp setting), event scripts,
and every block the compiler knows. Blocks the DSL can't express (extensions
other than pen, unusual hats) are kept as comments.

If the project was built by scratchpy and carries its source, that source is
returned unless prefer_source=False.
"""

import json
import keyword
import re
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from compiler.sb3_compiler import STATEMENT_CALLS, REPORTER_CALLS
else:
    from .sb3_compiler import STATEMENT_CALLS, REPORTER_CALLS

HATS = {
    "event_whenflagclicked", "event_whenkeypressed", "event_whenthisspriteclicked", "event_whenstageclicked",
    "event_whenbroadcastreceived", "event_whengreaterthan", "event_whenbackdropswitchesto", "control_start_as_clone",
}
BINOPS = {"operator_add": "+", "operator_subtract": "-", "operator_multiply": "*", "operator_divide": "/",
          "operator_mod": "%"}
CMPOPS = {"operator_lt": "<", "operator_gt": ">", "operator_equals": "=="}
MATHOPS = {"abs": "abs", "floor": "math.floor", "ceiling": "math.ceil", "sqrt": "math.sqrt", "sin": "sind",
           "cos": "cosd", "tan": "tand", "asin": "asind", "acos": "acosd", "atan": "atand", "ln": "ln",
           "log": "log10", "e ^": "exp"}
# Opcodes the compiler handles specially rather than through the call tables.
SPECIAL_STATEMENTS = {"control_stop", "looks_gotofrontback", "control_if", "control_if_else", "control_repeat",
                      "control_repeat_until", "control_while", "control_forever", "data_setvariableto",
                      "data_changevariableby", "data_addtolist", "data_deleteoflist", "data_deletealloflist",
                      "data_insertatlist", "data_replaceitemoflist", "procedures_call"}


def _build_reverse(table: Dict[str, Tuple[str, Dict[str, Any], Dict[str, Any], Optional[str]]]):
    reverse: Dict[str, List[Tuple[str, Dict[str, Any], Dict[str, Any]]]] = {}
    for name, (opcode, inputs, fields, _ext) in table.items():
        reverse.setdefault(opcode, []).append((name, inputs, fields))
    return reverse


REVERSE_STATEMENTS = _build_reverse(STATEMENT_CALLS)
REVERSE_REPORTERS = _build_reverse(REPORTER_CALLS)
PREFERRED = {"looks_say": "say", "looks_goforwardbackwardlayers": None}


def _number(text: str) -> Optional[str]:
    s = str(text).strip()
    if re.fullmatch(r"-?\d+", s):
        return str(int(s))
    if re.fullmatch(r"-?(\d+\.\d*|\.\d+|\d+)([eE][-+]?\d+)?", s):
        return repr(float(s))
    return None


class SB3Decompiler:
    """Decompiles Scratch SB3 projects to Python DSL code."""

    def __init__(self, prefer_source: bool = True, asset_dir: Optional[str] = None):
        self.prefer_source = prefer_source
        self.asset_dir = asset_dir
        self.blocks: Dict[str, Any] = {}
        self.output_lines: List[str] = []
        self.indent_level = 0
        self.script_counter = 0
        self.names: Dict[str, str] = {}          # scratch name -> python identifier (variables & lists)
        self.taken: Set[str] = set()
        self.proc_names: Dict[str, str] = {}     # proccode -> function name
        self.arg_names: Dict[str, str] = {}      # argument name -> identifier (inside a definition)
        self.broadcast_names: Dict[str, str] = {}
        self.warnings: List[str] = []
        self.files: Dict[str, bytes] = {}

    # -- output -------------------------------------------------------------

    def indent(self) -> str:
        return "    " * self.indent_level

    def add_line(self, line: str):
        self.output_lines.append(self.indent() + line if line else "")

    def load_sb3(self, sb3_path: str) -> Dict[str, Any]:
        with zipfile.ZipFile(sb3_path, "r") as zf:
            self.files = {n: zf.read(n) for n in zf.namelist() if n != "project.json"}
            with zf.open("project.json") as f:
                return json.load(f)

    # -- identifiers --------------------------------------------------------

    def sanitize_identifier(self, value: str, fallback: str = "script") -> str:
        identifier = re.sub(r"\W+", "_", str(value)).strip("_")
        if not identifier or identifier[0].isdigit():
            identifier = f"{fallback}_{identifier}" if identifier else fallback
        if keyword.iskeyword(identifier) or identifier in {"True", "False", "None"}:
            identifier += "_"
        return identifier

    def ident_for(self, scratch_name: str, kind: str = "var") -> str:
        if scratch_name in self.names:
            return self.names[scratch_name]
        base = self.sanitize_identifier(scratch_name, kind)
        name = base
        k = 2
        while name in self.taken:
            name = f"{base}_{k}"
            k += 1
        self.taken.add(name)
        self.names[scratch_name] = name
        return name

    # -- values -------------------------------------------------------------

    def literal(self, value: Any, numeric: bool = False) -> str:
        if isinstance(value, bool):
            return "1" if value else "0"
        if isinstance(value, (int, float)):
            return repr(value)
        num = _number(value)
        if num is not None and (numeric or str(value).strip() == str(value)):
            return num
        return repr(str(value))

    def extract_value(self, input_data: Any, numeric: bool = False) -> str:
        if not isinstance(input_data, list) or len(input_data) < 2:
            return "0" if numeric else "''"
        spec = input_data[1]
        if isinstance(spec, str):
            return self.decompile_expression(spec)
        if isinstance(spec, list) and spec:
            t = spec[0]
            if t in (4, 5, 6, 7, 8):
                return self.literal(spec[1], numeric=True)
            if t == 9:
                return repr(str(spec[1]))
            if t == 10:
                return self.literal(spec[1], numeric=numeric)
            if t == 11:
                return repr(str(spec[1]))
            if t == 12:
                return self.ident_for(spec[1])
            if t == 13:
                return self.ident_for(spec[1], "list")
        if spec is None and len(input_data) > 2:
            return self.extract_value([1, input_data[2]], numeric)
        return "0" if numeric else "''"

    def inp(self, inputs, name, numeric=False, default=None) -> str:
        if name not in inputs:
            return default if default is not None else ("0" if numeric else "''")
        return self.extract_value(inputs[name], numeric)

    def cond(self, inputs, name) -> str:
        if name not in inputs or not isinstance(inputs[name], list) or not isinstance(inputs[name][1], str):
            return "False"
        return self.decompile_expression(inputs[name][1])

    def field(self, block, name, default="") -> str:
        v = block.get("fields", {}).get(name)
        return str(v[0]) if isinstance(v, list) and v else default

    # -- expressions ----------------------------------------------------------

    def decompile_expression(self, block_id: str) -> str:
        block = self.blocks.get(block_id)
        if not isinstance(block, dict):
            if isinstance(block, list) and len(block) >= 3:  # top-level reporter primitive
                return self.ident_for(block[1], "list" if block[0] == 13 else "var")
            return "0"
        opcode = block.get("opcode", "")
        inputs = block.get("inputs", {})
        fields = block.get("fields", {})

        if block.get("shadow") and fields and (opcode.endswith("menu") or opcode in {
                "looks_costume", "looks_backdrops", "sound_sounds_menu", "pen_menu_colorParam"}):
            return repr(str(next(iter(fields.values()))[0]))
        if opcode in BINOPS:
            return f"({self.inp(inputs, 'NUM1', True)} {BINOPS[opcode]} {self.inp(inputs, 'NUM2', True)})"
        if opcode in CMPOPS:
            return f"({self.inp(inputs, 'OPERAND1')} {CMPOPS[opcode]} {self.inp(inputs, 'OPERAND2')})"
        if opcode in ("operator_and", "operator_or"):
            op = "and" if opcode == "operator_and" else "or"
            return f"({self.cond(inputs, 'OPERAND1')} {op} {self.cond(inputs, 'OPERAND2')})"
        if opcode == "operator_not":
            return f"(not {self.cond(inputs, 'OPERAND')})"
        if opcode == "operator_random":
            return f"random.randint({self.inp(inputs, 'FROM', True)}, {self.inp(inputs, 'TO', True)})"
        if opcode == "operator_round":
            return f"round({self.inp(inputs, 'NUM', True)})"
        if opcode == "operator_mathop":
            op = fields.get("OPERATOR", ["abs"])[0]
            num = self.inp(inputs, "NUM", True)
            if op == "10 ^":
                return f"(10 ** {num})"
            return f"{MATHOPS.get(op, 'abs')}({num})"
        if opcode == "operator_join":
            return f"join({self.inp(inputs, 'STRING1')}, {self.inp(inputs, 'STRING2')})"
        if opcode == "operator_letter_of":
            return f"letter_of({self.inp(inputs, 'LETTER', True)}, {self.inp(inputs, 'STRING')})"
        if opcode == "operator_length":
            return f"len({self.inp(inputs, 'STRING')})"
        if opcode == "operator_contains":
            return f"contains({self.inp(inputs, 'STRING1')}, {self.inp(inputs, 'STRING2')})"
        if opcode == "data_variable":
            return self.ident_for(self.field(block, "VARIABLE"))
        if opcode == "data_listcontents":
            return self.ident_for(self.field(block, "LIST"), "list")
        if opcode == "data_itemoflist":
            lst = self.ident_for(self.field(block, "LIST"), "list")
            idx = self.inp(inputs, "INDEX", True)
            if idx in ("'last'", "'random'"):
                return f"{lst}[{idx}]"
            return f"{lst}[{self._minus_one(idx)}]"
        if opcode == "data_lengthoflist":
            return f"len({self.ident_for(self.field(block, 'LIST'), 'list')})"
        if opcode == "data_listcontainsitem":
            return f"({self.inp(inputs, 'ITEM')} in {self.ident_for(self.field(block, 'LIST'), 'list')})"
        if opcode == "data_itemnumoflist":
            return f"list_item_index({repr(self.field(block, 'LIST'))}, {self.inp(inputs, 'ITEM')})"
        if opcode in ("argument_reporter_string_number", "argument_reporter_boolean"):
            name = self.field(block, "VALUE")
            return self.arg_names.get(name, self.sanitize_identifier(name, "arg"))
        if opcode == "sensing_of":
            prop = self.field(block, "PROPERTY")
            return f"of({repr(prop)}, {self.inp(inputs, 'OBJECT')})"
        rev = REVERSE_REPORTERS.get(opcode)
        if rev:
            return self._call_from_table(block, rev)
        self.warnings.append(f"unsupported reporter {opcode}")
        return f"0  # unsupported reporter: {opcode}"

    @staticmethod
    def _minus_one(idx: str) -> str:
        num = _number(idx)
        if num is not None and "." not in num:
            return str(int(num) - 1)
        return f"{idx} - 1"

    def _call_from_table(self, block: Dict[str, Any], candidates) -> str:
        fields = block.get("fields", {})
        inputs = block.get("inputs", {})
        for name, input_map, field_map in candidates:
            ok = True
            for fname, key in field_map.items():
                if isinstance(key, str) and fname in fields and str(fields[fname][0]).lower() != key.lower():
                    ok = False
            if not ok:
                continue
            args: Dict[int, str] = {}
            for iname, key in input_map.items():
                if isinstance(key, int):
                    numeric = iname not in {"MESSAGE", "QUESTION", "COSTUME", "BACKDROP", "SOUND_MENU", "TO",
                                            "TOWARDS", "CLONE_OPTION", "TOUCHINGOBJECTMENU", "DISTANCETOMENU",
                                            "KEY_OPTION", "OBJECT", "COLOR", "COLOR2", "BROADCAST_INPUT", "COLOR_PARAM", "ITEM"}
                    if iname in {"CONDITION"}:
                        args[key] = self.cond(inputs, iname)
                    else:
                        args[key] = self.inp(inputs, iname, numeric)
            for fname, key in field_map.items():
                if isinstance(key, int):
                    args[key] = repr(str(fields.get(fname, [""])[0]))
            arg_list = [args[i] for i in sorted(args)]
            return f"{name}({', '.join(arg_list)})"
        return f"0  # unsupported: {block.get('opcode')}"

    # -- statements -----------------------------------------------------------

    def get_input_block_id(self, inputs: Dict[str, Any], name: str) -> Optional[str]:
        data = inputs.get(name)
        if isinstance(data, list) and len(data) >= 2 and isinstance(data[1], str):
            return data[1]
        return None

    def decompile_substack(self, inputs: Dict[str, Any], name: str, visited: Set[str]):
        sub = self.get_input_block_id(inputs, name)
        self.indent_level += 1
        before = len(self.output_lines)
        if sub:
            self.decompile_block_chain(sub, visited=set(visited))
        if len(self.output_lines) == before:
            self.add_line("pass")
        self.indent_level -= 1

    def decompile_statement(self, block_id: str, visited: Set[str]) -> Optional[str]:
        block = self.blocks.get(block_id)
        if not isinstance(block, dict):
            return None
        opcode = block.get("opcode", "")
        inputs = block.get("inputs", {})
        nxt = block.get("next")

        if opcode in HATS:
            return nxt
        if opcode == "data_setvariableto":
            self.add_line(f"{self.ident_for(self.field(block, 'VARIABLE'))} = {self.inp(inputs, 'VALUE')}")
        elif opcode == "data_changevariableby":
            self.add_line(f"{self.ident_for(self.field(block, 'VARIABLE'))} += {self.inp(inputs, 'VALUE', True)}")
        elif opcode == "data_addtolist":
            self.add_line(f"{self.ident_for(self.field(block, 'LIST'), 'list')}.append({self.inp(inputs, 'ITEM')})")
        elif opcode == "data_deletealloflist":
            self.add_line(f"{self.ident_for(self.field(block, 'LIST'), 'list')}.clear()")
        elif opcode == "data_deleteoflist":
            idx = self.inp(inputs, "INDEX", True)
            lst = self.ident_for(self.field(block, "LIST"), "list")
            if idx == "'all'":
                self.add_line(f"{lst}.clear()")
            elif idx == "'last'":
                self.add_line(f"{lst}.pop()")
            else:
                self.add_line(f"{lst}.pop({self._minus_one(idx)})")
        elif opcode == "data_insertatlist":
            idx = self.inp(inputs, "INDEX", True)
            idx = idx if idx in ("'last'", "'random'") else self._minus_one(idx)
            self.add_line(f"{self.ident_for(self.field(block, 'LIST'), 'list')}.insert({idx}, {self.inp(inputs, 'ITEM')})")
        elif opcode == "data_replaceitemoflist":
            idx = self.inp(inputs, "INDEX", True)
            idx = idx if idx in ("'last'", "'random'") else self._minus_one(idx)
            self.add_line(f"{self.ident_for(self.field(block, 'LIST'), 'list')}[{idx}] = {self.inp(inputs, 'ITEM')}")
        elif opcode == "control_if":
            self.add_line(f"if {self.cond(inputs, 'CONDITION')}:")
            self.decompile_substack(inputs, "SUBSTACK", visited)
        elif opcode == "control_if_else":
            self.add_line(f"if {self.cond(inputs, 'CONDITION')}:")
            self.decompile_substack(inputs, "SUBSTACK", visited)
            self.add_line("else:")
            self.decompile_substack(inputs, "SUBSTACK2", visited)
        elif opcode == "control_repeat":
            self.add_line(f"for _ in range(round({self.inp(inputs, 'TIMES', True)})):")
            self.decompile_substack(inputs, "SUBSTACK", visited)
        elif opcode == "control_repeat_until":
            self.add_line(f"while not {self.cond(inputs, 'CONDITION')}:")
            self.decompile_substack(inputs, "SUBSTACK", visited)
        elif opcode == "control_while":
            self.add_line(f"while {self.cond(inputs, 'CONDITION')}:")
            self.decompile_substack(inputs, "SUBSTACK", visited)
        elif opcode == "control_forever":
            self.add_line("while True:")
            self.decompile_substack(inputs, "SUBSTACK", visited)
        elif opcode == "control_stop":
            option = self.field(block, "STOP_OPTION", "all")
            if option == "this script":
                self.add_line("return")
            elif option == "all":
                self.add_line("stop_all()")
            else:
                self.add_line("stop_other_scripts()")
        elif opcode == "looks_gotofrontback":
            self.add_line("go_to_front()" if self.field(block, "FRONT_BACK", "front") == "front" else "go_to_back()")
        elif opcode == "looks_goforwardbackwardlayers":
            fn = "go_forward_layers" if self.field(block, "FORWARD_BACKWARD", "forward") == "forward" else "go_backward_layers"
            self.add_line(f"{fn}({self.inp(inputs, 'NUM', True)})")
        elif opcode == "procedures_call":
            code = block.get("mutation", {}).get("proccode", "")
            name = self.proc_names.get(code)
            ids = json.loads(block.get("mutation", {}).get("argumentids", "[]") or "[]")
            types = re.findall(r"%[snb]", code)
            args = []
            for i, aid in enumerate(ids):
                if i < len(types) and types[i] == "%b":
                    args.append(self.cond(inputs, aid))
                else:
                    args.append(self.inp(inputs, aid))
            if name:
                self.add_line(f"{name}({', '.join(args)})")
            else:
                self.add_line(f"pass  # call to undefined block {code!r}")
        elif opcode in ("pen_setPenColorToColor",):
            self.add_line(f"pen_set_color({self.inp(inputs, 'COLOR')})")
        elif opcode in REVERSE_STATEMENTS:
            cands = REVERSE_STATEMENTS[opcode]
            if opcode == "looks_say":
                cands = [c for c in cands if c[0] == "say"]
            self.add_line(self._call_from_table(block, cands))
        else:
            self.warnings.append(f"unsupported block {opcode}")
            self.add_line(f"pass  # unsupported block: {opcode}")
        return nxt

    def decompile_block_chain(self, start_block_id: str, visited: Optional[Set[str]] = None):
        current = start_block_id
        seen = set(visited or set())
        while current:
            if current in seen:
                self.add_line(f"# cycle detected at block {current}")
                break
            seen.add(current)
            current = self.decompile_statement(current, seen)

    def find_hat_blocks(self) -> List[str]:
        return [bid for bid, b in self.blocks.items()
                if isinstance(b, dict) and b.get("opcode") in HATS and b.get("topLevel", False)]

    def hat_decorator(self, block: Dict[str, Any]) -> Tuple[str, str]:
        opcode = block.get("opcode", "")
        if opcode == "event_whenflagclicked":
            return "@when_flag_clicked", "flag"
        if opcode == "event_whenkeypressed":
            key = self.field(block, "KEY_OPTION", "space")
            return f"@when_key_pressed({key!r})", f"key_{self.sanitize_identifier(key, 'key').lower()}"
        if opcode == "event_whenthisspriteclicked":
            return "@when_sprite_clicked", "sprite_clicked"
        if opcode == "event_whenstageclicked":
            return "@when_stage_clicked", "stage_clicked"
        if opcode == "event_whenbroadcastreceived":
            msg = self.field(block, "BROADCAST_OPTION", "message1")
            return f"@when_receive({msg!r})", f"receive_{self.sanitize_identifier(msg, 'message').lower()}"
        if opcode == "event_whengreaterthan":
            sensor = self.field(block, "WHENGREATERTHANMENU", "LOUDNESS").upper()
            value = self.inp(block.get("inputs", {}), "VALUE", True)
            if sensor == "TIMER":
                return f"@when_timer_greater_than({value})", "timer_greater_than"
            return f"@when_loudness_greater_than({value})", "loudness_greater_than"
        if opcode == "event_whenbackdropswitchesto":
            bd = self.field(block, "BACKDROP", "backdrop1")
            return f"@when_backdrop_switches_to({bd!r})", f"backdrop_{self.sanitize_identifier(bd, 'backdrop').lower()}"
        if opcode == "control_start_as_clone":
            return "@when_start_as_clone", "start_as_clone"
        return f"# unsupported hat {opcode}", "script"

    def decompile_hat_script(self, hat_id: str):
        block = self.blocks[hat_id]
        decorator, suffix = self.hat_decorator(block)
        self.script_counter += 1
        self.add_line(decorator)
        self.add_line(f"def {suffix}_{self.script_counter}():")
        self.indent_level += 1
        before = len(self.output_lines)
        if block.get("next"):
            self.decompile_block_chain(block["next"], visited={hat_id})
        if len(self.output_lines) == before:
            self.add_line("pass")
        self.indent_level -= 1

    def decompile_procedure(self, def_id: str):
        block = self.blocks[def_id]
        proto_ref = block.get("inputs", {}).get("custom_block", [None, None])[1]
        proto = self.blocks.get(proto_ref, {})
        mutation = proto.get("mutation", {})
        code = mutation.get("proccode", "")
        name = self.proc_names[code]
        arg_names = json.loads(mutation.get("argumentnames", "[]") or "[]")
        warp = str(mutation.get("warp", "false")).lower() == "true"
        self.arg_names = {}
        params = []
        for a in arg_names:
            ident = self.sanitize_identifier(a, "arg")
            while ident in params:
                ident += "_"
            self.arg_names[a] = ident
            params.append(ident)
        self.add_line(f"@custom_block({code!r}, warp={warp})")
        self.add_line(f"def {name}({', '.join(params)}):")
        self.indent_level += 1
        before = len(self.output_lines)
        if block.get("next"):
            self.decompile_block_chain(block["next"], visited={def_id})
        if len(self.output_lines) == before:
            self.add_line("pass")
        self.indent_level -= 1
        self.arg_names = {}

    def target_header(self, target: Dict[str, Any], costumes: List[str], sounds: List[str]) -> str:
        if target.get("isStage", False):
            parts = []
            if costumes:
                parts.append(f"backdrops=[{', '.join(costumes)}]")
            if sounds:
                parts.append(f"sounds=[{', '.join(sounds)}]")
            return f"with stage({', '.join(parts)}):"
        parts = [repr(str(target.get("name", "Sprite")))]
        for key, prop in (("x", "x"), ("y", "y"), ("size", "size"), ("direction", "direction")):
            value = target.get(prop)
            if value is not None and value != {"x": 0, "y": 0, "size": 100, "direction": 90}[key]:
                parts.append(f"{key}={value!r}")
        if target.get("visible") is False:
            parts.append("visible=False")
        if costumes:
            parts.append(f"costumes=[{', '.join(costumes)}]")
        if sounds:
            parts.append(f"sounds=[{', '.join(sounds)}]")
        return f"with sprite({', '.join(parts)}):"

    def _assets(self, target: Dict[str, Any], kind: str) -> List[str]:
        if not self.asset_dir:
            return []
        out = []
        folder = Path(self.asset_dir)
        folder.mkdir(parents=True, exist_ok=True)
        for asset in target.get(kind, []):
            md5ext = asset.get("md5ext") or f"{asset.get('assetId')}.{asset.get('dataFormat')}"
            data = self.files.get(md5ext)
            if data is None:
                continue
            safe = self.sanitize_identifier(f"{target.get('name')}_{asset.get('name')}", "asset")
            path = folder / f"{safe}.{asset.get('dataFormat', 'svg')}"
            path.write_bytes(data)
            rel = path.as_posix()
            if kind == "costumes":
                cx, cy = asset.get("rotationCenterX", 0), asset.get("rotationCenterY", 0)
                res = asset.get("bitmapResolution", 1) or 1
                out.append(repr((asset.get("name"), rel, cx / res, cy / res)))
            else:
                out.append(repr((asset.get("name"), rel)))
        return out

    def decompile(self, project: Dict[str, Any]) -> str:
        meta = project.get("meta", {})
        if self.prefer_source and isinstance(meta, dict) and meta.get("pythonSource"):
            return str(meta.get("pythonSource"))

        self.output_lines = ["import math", "import random", ""]
        self.script_counter = 0
        targets = project.get("targets", [])
        stage = next((t for t in targets if t.get("isStage")), None)
        global_names = {v[0] for v in (stage or {}).get("variables", {}).values()} | \
                       {v[0] for v in (stage or {}).get("lists", {}).values()}
        # Globals keep one identifier everywhere.
        for name in sorted(global_names):
            self.ident_for(name)

        for target in sorted(targets, key=lambda t: 0 if t.get("isStage") else 1):
            self.blocks = target.get("blocks", {})
            saved_names = dict(self.names)
            saved_taken = set(self.taken)
            self.proc_names = {}
            for bid, b in self.blocks.items():
                if isinstance(b, dict) and b.get("opcode") == "procedures_prototype":
                    code = b.get("mutation", {}).get("proccode", "")
                    words = [w for w in re.split(r"%[snb]", code)]
                    base = self.sanitize_identifier("_".join(w.strip() for w in words if w.strip()) or "block", "block").lower()
                    name = base
                    k = 2
                    while name in self.proc_names.values() or name in self.taken:
                        name = f"{base}_{k}"
                        k += 1
                    self.proc_names[code] = name

            costumes = self._assets(target, "costumes")
            sounds = self._assets(target, "sounds")
            self.add_line(self.target_header(target, costumes, sounds))
            self.indent_level += 1
            start = len(self.output_lines)

            # Stored state: declare() sets initial values without generating blocks.
            decls = []
            for var in target.get("variables", {}).values():
                decls.append(f"{self.ident_for(var[0])}={self.literal(var[1])}")
            for lst in target.get("lists", {}).values():
                items = ", ".join(self.literal(v) for v in lst[1])
                decls.append(f"{self.ident_for(lst[0], 'list')}=[{items}]")
            if decls:
                self.add_line("declare(")
                for d in decls:
                    self.add_line(f"    {d},")
                self.add_line(")")
                self.add_line("")

            for bid, b in self.blocks.items():
                if isinstance(b, dict) and b.get("opcode") == "procedures_definition" and b.get("topLevel"):
                    self.decompile_procedure(bid)
                    self.add_line("")
            for hat_id in self.find_hat_blocks():
                self.decompile_hat_script(hat_id)
                self.add_line("")
            if len(self.output_lines) == start:
                self.add_line("pass")
            self.indent_level -= 1
            self.add_line("")
            if not target.get("isStage"):
                # sprite-local names are free again for the next sprite
                self.names = {k: v for k, v in self.names.items() if k in saved_names}
                self.taken = saved_taken
        return "\n".join(self.output_lines).strip() + "\n"


def decompile_file(sb3_path: str, output_py_path: str, prefer_source: bool = True,
                   asset_dir: Optional[str] = None) -> Dict[str, Any]:
    try:
        decompiler = SB3Decompiler(prefer_source=prefer_source, asset_dir=asset_dir)
        project = decompiler.load_sb3(sb3_path)
        code = decompiler.decompile(project)
        with open(output_py_path, "w", encoding="utf-8") as f:
            f.write(code)
        return {"success": True, "python_code": code, "error": None, "warnings": decompiler.warnings}
    except zipfile.BadZipFile:
        return {"success": False, "python_code": None, "error": f"Invalid SB3 file: {sb3_path} is not a valid ZIP archive"}
    except KeyError as e:
        return {"success": False, "python_code": None, "error": f"Missing expected key in SB3: {e}"}
    except Exception as e:
        return {"success": False, "python_code": None, "error": f"Decompilation error: {e}"}


def decompile_to_string(sb3_path: str, prefer_source: bool = True) -> Dict[str, Any]:
    try:
        decompiler = SB3Decompiler(prefer_source=prefer_source)
        project = decompiler.load_sb3(sb3_path)
        return {"success": True, "python_code": decompiler.decompile(project), "error": None}
    except Exception as e:
        return {"success": False, "python_code": None, "error": f"Decompilation error: {e}"}


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Decompile an .sb3 to the Python DSL")
    parser.add_argument("input")
    parser.add_argument("output", nargs="?")
    parser.add_argument("--blocks", action="store_true", help="decompile the blocks even if the Python source is embedded")
    parser.add_argument("--assets", help="extract costumes/sounds into this folder and reference them")
    args = parser.parse_args()
    if args.output:
        result = decompile_file(args.input, args.output, prefer_source=not args.blocks, asset_dir=args.assets)
        if not result["success"]:
            print(f"Error: {result['error']}", file=sys.stderr)
            sys.exit(1)
        print(f"Decompiled to {args.output}")
    else:
        d = SB3Decompiler(prefer_source=not args.blocks, asset_dir=args.assets)
        try:
            print(d.decompile(d.load_sb3(args.input)))
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
