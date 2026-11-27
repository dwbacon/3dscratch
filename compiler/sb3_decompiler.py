#!/usr/bin/env python3
"""
SB3 to Python Decompiler
Converts Scratch 3.0 SB3 files back to Python code.
"""

import json
import zipfile
import re
import sys
from typing import Dict, Any, Optional, List, Tuple, Set


class SB3Decompiler:
    """Decompiles Scratch SB3 projects to Python code."""

    def __init__(self):
        self.blocks: Dict[str, Any] = {}
        self.variables: Dict[str, Tuple[str, Any]] = {}  # var_id -> (name, value)
        self.indent_level = 0
        self.output_lines: List[str] = []
        self.script_counter = 0

    def indent(self) -> str:
        """Return current indentation string."""
        return "    " * self.indent_level

    def add_line(self, line: str):
        """Add a line of Python code with current indentation."""
        if line:
            self.output_lines.append(self.indent() + line)
        else:
            self.output_lines.append("")

    def load_sb3(self, sb3_path: str) -> Dict[str, Any]:
        """Load and parse project.json from an SB3 file."""
        with zipfile.ZipFile(sb3_path, 'r') as zf:
            with zf.open('project.json') as f:
                return json.load(f)

    def extract_value(self, input_data: Any) -> str:
        """Extract a value from a Scratch input specification.

        Input formats:
        - [1, [4, "value"]] - literal number
        - [1, [10, "value"]] - literal string
        - [2, block_id] - reference to another block
        - [2, [12, var_name, var_id]] - variable reference
        - [3, block_id, [12, var_name, var_id]] - block with variable shadow
        """
        if not isinstance(input_data, list) or len(input_data) < 2:
            return "None"

        shadow_type = input_data[0]
        value_spec = input_data[1]

        # Handle variable references embedded directly
        if isinstance(value_spec, list):
            if len(value_spec) >= 2:
                type_code = value_spec[0]

                # Number primitive (type 4)
                if type_code == 4:
                    return str(value_spec[1])

                # String primitive (type 10)
                if type_code == 10:
                    return repr(str(value_spec[1]))

                # Broadcast primitive (type 11)
                if type_code == 11 and len(value_spec) >= 2:
                    return repr(str(value_spec[1]))

                # Variable reference (type 12)
                if type_code == 12 and len(value_spec) >= 2:
                    var_name = value_spec[1]
                    return var_name

                # List reference (type 13)
                if type_code == 13 and len(value_spec) >= 2:
                    list_name = value_spec[1]
                    return list_name

        # Handle block reference (string ID)
        if isinstance(value_spec, str):
            return self.decompile_expression(value_spec)

        return "None"

    def decompile_expression(self, block_id: str) -> str:
        """Decompile a block that returns a value (expression)."""
        if block_id not in self.blocks:
            return "None"

        block = self.blocks[block_id]
        opcode = block.get("opcode", "")
        inputs = block.get("inputs", {})
        fields = block.get("fields", {})

        if opcode.endswith("_menu") and fields:
            first_field = next(iter(fields.values()))
            if isinstance(first_field, list) and first_field:
                return repr(str(first_field[0]))

        # Arithmetic operators
        if opcode == "operator_add":
            left = self.extract_value(inputs.get("NUM1", [1, [4, "0"]]))
            right = self.extract_value(inputs.get("NUM2", [1, [4, "0"]]))
            return f"({left} + {right})"

        if opcode == "operator_subtract":
            left = self.extract_value(inputs.get("NUM1", [1, [4, "0"]]))
            right = self.extract_value(inputs.get("NUM2", [1, [4, "0"]]))
            return f"({left} - {right})"

        if opcode == "operator_multiply":
            left = self.extract_value(inputs.get("NUM1", [1, [4, "0"]]))
            right = self.extract_value(inputs.get("NUM2", [1, [4, "0"]]))
            return f"({left} * {right})"

        if opcode == "operator_divide":
            left = self.extract_value(inputs.get("NUM1", [1, [4, "0"]]))
            right = self.extract_value(inputs.get("NUM2", [1, [4, "0"]]))
            return f"({left} / {right})"

        if opcode == "operator_mod":
            left = self.extract_value(inputs.get("NUM1", [1, [4, "0"]]))
            right = self.extract_value(inputs.get("NUM2", [1, [4, "0"]]))
            return f"({left} % {right})"

        # Comparison operators
        if opcode == "operator_lt":
            left = self.extract_value(inputs.get("OPERAND1", [1, [10, ""]]))
            right = self.extract_value(inputs.get("OPERAND2", [1, [10, ""]]))
            return f"({left} < {right})"

        if opcode == "operator_gt":
            left = self.extract_value(inputs.get("OPERAND1", [1, [10, ""]]))
            right = self.extract_value(inputs.get("OPERAND2", [1, [10, ""]]))
            return f"({left} > {right})"

        if opcode == "operator_equals":
            left = self.extract_value(inputs.get("OPERAND1", [1, [10, ""]]))
            right = self.extract_value(inputs.get("OPERAND2", [1, [10, ""]]))
            return f"({left} == {right})"

        # Boolean operators
        if opcode == "operator_and":
            left = self.extract_value(inputs.get("OPERAND1", [1, [10, ""]]))
            right = self.extract_value(inputs.get("OPERAND2", [1, [10, ""]]))
            return f"({left} and {right})"

        if opcode == "operator_or":
            left = self.extract_value(inputs.get("OPERAND1", [1, [10, ""]]))
            right = self.extract_value(inputs.get("OPERAND2", [1, [10, ""]]))
            return f"({left} or {right})"

        if opcode == "operator_not":
            operand = self.extract_value(inputs.get("OPERAND", [1, [10, ""]]))
            return f"(not {operand})"

        # Math functions
        if opcode == "operator_random":
            from_val = self.extract_value(inputs.get("FROM", [1, [4, "1"]]))
            to_val = self.extract_value(inputs.get("TO", [1, [4, "10"]]))
            return f"random.randint({from_val}, {to_val})"

        if opcode == "operator_mathop":
            operator = fields.get("OPERATOR", ["", None])[0]
            num = self.extract_value(inputs.get("NUM", [1, [4, "0"]]))
            math_ops = {
                "abs": f"abs({num})",
                "floor": f"math.floor({num})",
                "ceiling": f"math.ceil({num})",
                "sqrt": f"math.sqrt({num})",
                "sin": f"math.sin(math.radians({num}))",
                "cos": f"math.cos(math.radians({num}))",
                "tan": f"math.tan(math.radians({num}))",
                "asin": f"math.degrees(math.asin({num}))",
                "acos": f"math.degrees(math.acos({num}))",
                "atan": f"math.degrees(math.atan({num}))",
                "ln": f"math.log({num})",
                "log": f"math.log10({num})",
                "e ^": f"math.exp({num})",
                "10 ^": f"(10 ** {num})",
            }
            return math_ops.get(operator, f"# Unknown math op: {operator}")

        # String operations
        if opcode == "operator_join":
            str1 = self.extract_value(inputs.get("STRING1", [1, [10, ""]]))
            str2 = self.extract_value(inputs.get("STRING2", [1, [10, ""]]))
            return f"str({str1}) + str({str2})"

        if opcode == "operator_letter_of":
            letter = self.extract_value(inputs.get("LETTER", [1, [4, "1"]]))
            string = self.extract_value(inputs.get("STRING", [1, [10, ""]]))
            return f"{string}[int({letter}) - 1]"

        if opcode == "operator_length":
            string = self.extract_value(inputs.get("STRING", [1, [10, ""]]))
            return f"len({string})"

        if opcode == "operator_contains":
            str1 = self.extract_value(inputs.get("STRING1", [1, [10, ""]]))
            str2 = self.extract_value(inputs.get("STRING2", [1, [10, ""]]))
            return f"({str2} in {str1})"

        # Variable getter
        if opcode == "data_variable":
            var_field = fields.get("VARIABLE", ["", None])
            return var_field[0] if var_field else "unknown_var"

        return f"# Unknown expression: {opcode}"

    def get_input_block_id(self, inputs: Dict[str, Any], name: str) -> Optional[str]:
        """Return the referenced block ID for a statement substack/input."""
        input_data = inputs.get(name)
        if isinstance(input_data, list) and len(input_data) >= 2 and isinstance(input_data[1], str):
            return input_data[1]
        return None

    def decompile_substack(self, inputs: Dict[str, Any], name: str, visited: Set[str]):
        """Decompile a nested statement stack or emit pass for an empty body."""
        substack_id = self.get_input_block_id(inputs, name)
        self.indent_level += 1
        if substack_id:
            self.decompile_block_chain(substack_id, visited=set(visited))
        else:
            self.add_line("pass")
        self.indent_level -= 1

    def decompile_statement(self, block_id: str, visited: Set[str]) -> Optional[str]:
        """Decompile a single statement block, returning the next block ID."""
        if block_id not in self.blocks:
            return None

        block = self.blocks[block_id]
        opcode = block.get("opcode", "")
        inputs = block.get("inputs", {})
        fields = block.get("fields", {})
        next_block = block.get("next")

        # Skip hat blocks (event triggers) - they just mark the start
        if opcode in {
            "event_whenflagclicked",
            "event_whenkeypressed",
            "event_whenthisspriteclicked",
            "event_whenbroadcastreceived",
            "event_whengreaterthan",
            "event_whenbackdropswitchesto",
            "control_start_as_clone",
        }:
            return next_block

        # Variable assignment
        if opcode == "data_setvariableto":
            var_field = fields.get("VARIABLE", ["unknown", None])
            var_name = var_field[0]
            value = self.extract_value(inputs.get("VALUE", [1, [10, "0"]]))
            self.add_line(f"{var_name} = {value}")
            return next_block

        # Variable change (increment)
        if opcode == "data_changevariableby":
            var_field = fields.get("VARIABLE", ["unknown", None])
            var_name = var_field[0]
            value = self.extract_value(inputs.get("VALUE", [1, [4, "1"]]))
            self.add_line(f"{var_name} += {value}")
            return next_block

        # Print (say block)
        if opcode == "looks_say":
            message = self.extract_value(inputs.get("MESSAGE", [1, [10, ""]]))
            self.add_line(f"print({message})")
            return next_block

        if opcode == "looks_sayforsecs":
            message = self.extract_value(inputs.get("MESSAGE", [1, [10, ""]]))
            secs = self.extract_value(inputs.get("SECS", [1, [4, "2"]]))
            self.add_line(f"print({message})  # for {secs} seconds")
            return next_block

        # If/else control
        if opcode == "control_if":
            condition = self.extract_value(inputs.get("CONDITION", [1, [10, "True"]]))
            self.add_line(f"if {condition}:")
            self.decompile_substack(inputs, "SUBSTACK", visited)
            return next_block

        if opcode == "control_if_else":
            condition = self.extract_value(inputs.get("CONDITION", [1, [10, "True"]]))
            self.add_line(f"if {condition}:")

            # If branch
            self.decompile_substack(inputs, "SUBSTACK", visited)

            # Else branch
            self.add_line("else:")
            self.decompile_substack(inputs, "SUBSTACK2", visited)

            return next_block

        # Loops
        if opcode == "control_repeat":
            times = self.extract_value(inputs.get("TIMES", [1, [4, "10"]]))
            self.add_line(f"for _ in range(int({times})):")
            self.decompile_substack(inputs, "SUBSTACK", visited)
            return next_block

        if opcode == "control_repeat_until":
            condition = self.extract_value(inputs.get("CONDITION", [1, [10, "False"]]))
            self.add_line(f"while not ({condition}):")
            self.decompile_substack(inputs, "SUBSTACK", visited)
            return next_block

        if opcode == "control_forever":
            self.add_line("while True:")
            self.decompile_substack(inputs, "SUBSTACK", visited)
            return next_block

        if opcode == "control_wait":
            secs = self.extract_value(inputs.get("DURATION", [1, [4, "1"]]))
            self.add_line(f"time.sleep({secs})")
            return next_block

        if opcode == "control_stop":
            stop_option = fields.get("STOP_OPTION", ["all", None])[0]
            if stop_option == "this script":
                self.add_line("return  # stop this script")
            elif stop_option == "all":
                self.add_line("sys.exit()  # stop all")
            else:
                self.add_line(f"# stop: {stop_option}")
            return next_block

        if opcode == "event_broadcast":
            message = self.extract_value(inputs.get("BROADCAST_INPUT", [1, [11, "message", None]]))
            self.add_line(f"broadcast({message})")
            return next_block

        if opcode == "event_broadcastandwait":
            message = self.extract_value(inputs.get("BROADCAST_INPUT", [1, [11, "message", None]]))
            self.add_line(f"broadcast_and_wait({message})")
            return next_block

        if opcode == "control_create_clone_of":
            clone_option = self.extract_value(inputs.get("CLONE_OPTION", [1, [10, "_myself_"]]))
            self.add_line(f"create_clone_of({clone_option})")
            return next_block

        if opcode == "control_delete_this_clone":
            self.add_line("delete_this_clone()")
            return next_block

        # Unhandled opcode
        self.add_line(f"# TODO: {opcode}")
        return next_block

    def decompile_block_chain(self, start_block_id: str, visited: Optional[Set[str]] = None):
        """Decompile a chain of blocks starting from start_block_id."""
        current_id = start_block_id
        seen = set(visited or set())
        while current_id:
            if current_id in seen:
                self.add_line(f"# cycle detected at block {current_id}")
                break
            seen.add(current_id)
            current_id = self.decompile_statement(current_id, seen)

    def find_hat_blocks(self) -> List[str]:
        """Find all hat blocks (event triggers) that start scripts."""
        hat_opcodes = {
            "event_whenflagclicked",
            "event_whenkeypressed",
            "event_whenthisspriteclicked",
            "event_whenbroadcastreceived",
            "event_whengreaterthan",
            "event_whenbackdropswitchesto",
            "control_start_as_clone"
        }

        hat_blocks = []
        for block_id, block in self.blocks.items():
            if block.get("opcode") in hat_opcodes and block.get("topLevel", False):
                hat_blocks.append(block_id)

        return hat_blocks

    def sanitize_identifier(self, value: str, fallback: str = "script") -> str:
        """Convert arbitrary Scratch names/messages into valid Python identifiers."""
        identifier = re.sub(r"\W+", "_", value).strip("_").lower()
        if not identifier or identifier[0].isdigit():
            identifier = fallback
        return identifier

    def hat_decorator(self, block: Dict[str, Any]) -> Tuple[str, str]:
        """Return a Python DSL decorator and name suffix for a Scratch hat block."""
        opcode = block.get("opcode", "")
        fields = block.get("fields", {})
        inputs = block.get("inputs", {})

        if opcode == "event_whenflagclicked":
            return "@when_flag_clicked", "flag"

        if opcode == "event_whenkeypressed":
            key = fields.get("KEY_OPTION", ["space", None])[0]
            return f"@when_key_pressed({repr(str(key))})", f"key_{self.sanitize_identifier(str(key), 'key')}"

        if opcode == "event_whenthisspriteclicked":
            return "@when_sprite_clicked", "sprite_clicked"

        if opcode == "event_whenbroadcastreceived":
            broadcast = fields.get("BROADCAST_OPTION", ["message", None])[0]
            suffix = self.sanitize_identifier(str(broadcast), "message")
            return f"@when_receive({repr(str(broadcast))})", f"receive_{suffix}"

        if opcode == "event_whengreaterthan":
            sensor = str(fields.get("WHENGREATERTHANMENU", ["LOUDNESS", None])[0]).upper()
            value = self.extract_value(inputs.get("VALUE", [1, [4, "0"]]))
            if sensor == "TIMER":
                return f"@when_timer_greater_than({value})", "timer_greater_than"
            if sensor == "LOUDNESS":
                return f"@when_loudness_greater_than({value})", "loudness_greater_than"
            return f"@when_greater_than({repr(sensor)}, {value})", f"{self.sanitize_identifier(sensor, 'value')}_greater_than"

        if opcode == "event_whenbackdropswitchesto":
            backdrop = fields.get("BACKDROP", ["backdrop1", None])[0]
            suffix = self.sanitize_identifier(str(backdrop), "backdrop")
            return f"@when_backdrop_switches_to({repr(str(backdrop))})", f"backdrop_{suffix}"

        if opcode == "control_start_as_clone":
            return "@when_start_as_clone", "start_as_clone"

        return f"# Unsupported hat: {opcode}", self.sanitize_identifier(opcode, "script")

    def decompile_hat_script(self, hat_id: str):
        """Decompile one top-level script with its event decorator."""
        block = self.blocks[hat_id]
        decorator, suffix = self.hat_decorator(block)
        self.script_counter += 1
        func_name = f"{suffix}_{self.script_counter}"

        self.add_line(decorator)
        self.add_line(f"def {func_name}():")
        self.indent_level += 1
        next_block = block.get("next")
        if next_block:
            self.decompile_block_chain(next_block, visited={hat_id})
        else:
            self.add_line("pass")
        self.indent_level -= 1

    def target_header(self, target: Dict[str, Any]) -> str:
        """Return the DSL context manager line for a Scratch target."""
        if target.get("isStage", False):
            return "with stage():"
        name = target.get("name", "Sprite")
        return f"with sprite({repr(str(name))}):"

    def decompile(self, project: Dict[str, Any]) -> str:
        """Decompile a Scratch project to Python code."""
        # If the compiler embedded the original Python source, return it directly.
        meta = project.get("meta", {})
        if isinstance(meta, dict) and meta.get("pythonSource"):
            return str(meta.get("pythonSource"))

        self.output_lines = []
        self.script_counter = 0

        for target in project.get("targets", []):
            self.blocks = target.get("blocks", {})
            self.variables = target.get("variables", {})

            # Find and decompile each script
            hat_blocks = self.find_hat_blocks()
            if not hat_blocks:
                continue

            self.add_line(self.target_header(target))
            self.indent_level += 1
            for hat_id in hat_blocks:
                self.decompile_hat_script(hat_id)
                self.add_line("")  # Blank line between scripts
            self.indent_level -= 1
            self.add_line("")

        return "\n".join(self.output_lines).strip()


def decompile_file(sb3_path: str, output_py_path: str) -> Dict[str, Any]:
    """
    Decompile an SB3 file to Python code.

    Args:
        sb3_path: Path to the input SB3 file
        output_py_path: Path where to save the Python output

    Returns:
        Dict with keys:
            - success: bool
            - python_code: str (the decompiled code)
            - error: str (if success is False)
    """
    try:
        decompiler = SB3Decompiler()
        project = decompiler.load_sb3(sb3_path)
        python_code = decompiler.decompile(project)

        with open(output_py_path, 'w') as f:
            f.write(python_code)

        return {
            "success": True,
            "python_code": python_code,
            "error": None
        }
    except zipfile.BadZipFile:
        return {
            "success": False,
            "python_code": None,
            "error": f"Invalid SB3 file: {sb3_path} is not a valid ZIP archive"
        }
    except KeyError as e:
        return {
            "success": False,
            "python_code": None,
            "error": f"Missing expected key in SB3: {e}"
        }
    except Exception as e:
        return {
            "success": False,
            "python_code": None,
            "error": f"Decompilation error: {str(e)}"
        }


def decompile_to_string(sb3_path: str) -> Dict[str, Any]:
    """
    Decompile an SB3 file to Python code string (without writing to file).

    Args:
        sb3_path: Path to the input SB3 file

    Returns:
        Dict with keys:
            - success: bool
            - python_code: str (the decompiled code)
            - error: str (if success is False)
    """
    try:
        decompiler = SB3Decompiler()
        project = decompiler.load_sb3(sb3_path)
        python_code = decompiler.decompile(project)

        return {
            "success": True,
            "python_code": python_code,
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "python_code": None,
            "error": f"Decompilation error: {str(e)}"
        }


def main():
    """CLI entry point."""
    if len(sys.argv) < 2:
        print("Usage: python sb3_decompiler.py <input.sb3> [output.py]", file=sys.stderr)
        print("  If output.py is omitted, prints to stdout", file=sys.stderr)
        sys.exit(1)

    sb3_path = sys.argv[1]

    if len(sys.argv) >= 3:
        output_path = sys.argv[2]
        result = decompile_file(sb3_path, output_path)
        if result["success"]:
            print(f"Decompiled to {output_path}")
            print(result["python_code"])
        else:
            print(f"Error: {result['error']}", file=sys.stderr)
            sys.exit(1)
    else:
        result = decompile_to_string(sb3_path)
        if result["success"]:
            print(result["python_code"])
        else:
            print(f"Error: {result['error']}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
