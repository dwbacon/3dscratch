#!/usr/bin/env python3
"""
Simple Python to Scratch SB3 Compiler
A minimal example showing how to generate SB3 files from Python code.
"""

import json
import zipfile
import ast
from typing import Dict, Any, Optional


class SB3Block:
    """Represents a single Scratch block."""

    def __init__(self, block_id: str, opcode: str):
        self.id = block_id
        self.opcode = opcode
        self.inputs = {}
        self.fields = {}
        self.next = None
        self.parent = None
        self.shadow = False
        self.topLevel = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert block to SB3 JSON format."""
        return {
            "opcode": self.opcode,
            "next": self.next,
            "parent": self.parent,
            "inputs": self.inputs,
            "fields": self.fields,
            "shadow": self.shadow,
            "topLevel": self.topLevel
        }


class SB3Compiler:
    """Compiles Python AST to Scratch SB3 format."""

    def __init__(self):
        self.blocks = {}
        self.variables = {}
        self.block_id_counter = 0
        self.var_id_counter = 0

    def generate_block_id(self) -> str:
        """Generate a unique block ID."""
        self.block_id_counter += 1
        return f"block_{self.block_id_counter}"

    def generate_var_id(self) -> str:
        """Generate a unique variable ID."""
        self.var_id_counter += 1
        return f"var_{self.var_id_counter}"

    def add_variable(self, name: str) -> str:
        """Add a variable and return its ID."""
        if name not in [v[0] for v in self.variables.values()]:
            var_id = self.generate_var_id()
            self.variables[var_id] = [name, 0]
            return var_id
        # Find existing variable ID
        for var_id, (var_name, _) in self.variables.items():
            if var_name == name:
                return var_id

    def create_number_block(self, value: float) -> list:
        """Create a number primitive [type, value]."""
        return [4, str(value)]  # 4 = MATH_NUM_PRIMITIVE

    def create_string_block(self, value: str) -> list:
        """Create a text primitive [type, value]."""
        return [10, value]  # 10 = TEXT_PRIMITIVE

    def compile_binop(self, node: ast.BinOp, parent_id: Optional[str] = None) -> str:
        """Compile a binary operation (e.g., x + y)."""
        # Map Python operators to Scratch opcodes
        op_map = {
            ast.Add: 'operator_add',
            ast.Sub: 'operator_subtract',
            ast.Mult: 'operator_multiply',
            ast.Div: 'operator_divide',
            ast.Mod: 'operator_mod'
        }

        opcode = op_map.get(type(node.op))
        if not opcode:
            raise NotImplementedError(f"Operator {type(node.op).__name__} not supported")

        block_id = self.generate_block_id()
        block = SB3Block(block_id, opcode)
        block.parent = parent_id

        # Compile left operand
        if isinstance(node.left, ast.Constant):
            block.inputs['NUM1'] = [1, self.create_number_block(node.left.value)]
        elif isinstance(node.left, ast.BinOp):
            left_id = self.compile_binop(node.left, block_id)
            block.inputs['NUM1'] = [2, left_id]
        elif isinstance(node.left, ast.Name):
            var_id = self.add_variable(node.left.id)
            block.inputs['NUM1'] = [2, [12, node.left.id, var_id]]

        # Compile right operand
        if isinstance(node.right, ast.Constant):
            block.inputs['NUM2'] = [1, self.create_number_block(node.right.value)]
        elif isinstance(node.right, ast.BinOp):
            right_id = self.compile_binop(node.right, block_id)
            block.inputs['NUM2'] = [2, right_id]
        elif isinstance(node.right, ast.Name):
            var_id = self.add_variable(node.right.id)
            block.inputs['NUM2'] = [2, [12, node.right.id, var_id]]

        self.blocks[block_id] = block
        return block_id

    def compile_assign(self, node: ast.Assign, prev_block_id: Optional[str] = None) -> str:
        """Compile an assignment statement (e.g., x = 10)."""
        target = node.targets[0]
        if not isinstance(target, ast.Name):
            raise NotImplementedError("Only simple variable assignment supported")

        var_name = target.id
        var_id = self.add_variable(var_name)

        block_id = self.generate_block_id()
        block = SB3Block(block_id, 'data_setvariableto')
        block.fields['VARIABLE'] = [var_name, var_id]
        block.topLevel = prev_block_id is None

        # Compile value
        if isinstance(node.value, ast.Constant):
            if isinstance(node.value.value, str):
                block.inputs['VALUE'] = [1, self.create_string_block(node.value.value)]
            else:
                block.inputs['VALUE'] = [1, self.create_number_block(node.value.value)]
        elif isinstance(node.value, ast.BinOp):
            value_block_id = self.compile_binop(node.value, block_id)
            block.inputs['VALUE'] = [2, value_block_id]

        # Link to previous block
        if prev_block_id:
            self.blocks[prev_block_id].next = block_id

        self.blocks[block_id] = block
        return block_id

    def compile_print(self, node: ast.Expr, prev_block_id: Optional[str] = None) -> str:
        """Compile a print statement."""
        if not isinstance(node.value, ast.Call) or node.value.func.id != 'print':
            raise NotImplementedError("Only print() calls supported in expressions")

        block_id = self.generate_block_id()
        block = SB3Block(block_id, 'looks_say')
        block.topLevel = prev_block_id is None

        # Get the argument to print
        arg = node.value.args[0]
        if isinstance(arg, ast.Constant):
            if isinstance(arg.value, str):
                block.inputs['MESSAGE'] = [1, self.create_string_block(arg.value)]
            else:
                block.inputs['MESSAGE'] = [1, self.create_string_block(str(arg.value))]
        elif isinstance(arg, ast.Name):
            var_id = self.add_variable(arg.id)
            block.inputs['MESSAGE'] = [2, [12, arg.id, var_id]]

        # Link to previous block
        if prev_block_id:
            self.blocks[prev_block_id].next = block_id

        self.blocks[block_id] = block
        return block_id

    def compile(self, python_code: str) -> Dict[str, Any]:
        """Compile Python code to SB3 format."""
        tree = ast.parse(python_code)

        # Add "when flag clicked" block
        flag_block_id = self.generate_block_id()
        flag_block = SB3Block(flag_block_id, 'event_whenflagclicked')
        flag_block.topLevel = True
        self.blocks[flag_block_id] = flag_block

        prev_block_id = flag_block_id

        # Compile each statement
        for node in tree.body:
            if isinstance(node, ast.Assign):
                prev_block_id = self.compile_assign(node, prev_block_id)
            elif isinstance(node, ast.Expr):
                prev_block_id = self.compile_print(node, prev_block_id)

        # Build SB3 project structure
        project = {
            "targets": [
                {
                    "isStage": False,
                    "name": "Sprite1",
                    "variables": self.variables,
                    "lists": {},
                    "broadcasts": {},
                    "blocks": {
                        block_id: block.to_dict()
                        for block_id, block in self.blocks.items()
                    },
                    "comments": {},
                    "currentCostume": 0,
                    "costumes": [
                        {
                            "name": "costume1",
                            "bitmapResolution": 1,
                            "dataFormat": "svg",
                            "assetId": "bcf454acf82e4504149f7ffe07081dbc",
                            "md5ext": "bcf454acf82e4504149f7ffe07081dbc.svg",
                            "rotationCenterX": 48,
                            "rotationCenterY": 50
                        }
                    ],
                    "sounds": [],
                    "volume": 100,
                    "layerOrder": 1,
                    "visible": True,
                    "x": 0,
                    "y": 0,
                    "size": 100,
                    "direction": 90,
                    "draggable": False,
                    "rotationStyle": "all around"
                },
                {
                    "isStage": True,
                    "name": "Stage",
                    "variables": {},
                    "lists": {},
                    "broadcasts": {},
                    "blocks": {},
                    "comments": {},
                    "currentCostume": 0,
                    "costumes": [
                        {
                            "name": "backdrop1",
                            "bitmapResolution": 1,
                            "dataFormat": "svg",
                            "assetId": "cd21514d0531fdffb22204e0ec5ed84a",
                            "md5ext": "cd21514d0531fdffb22204e0ec5ed84a.svg",
                            "rotationCenterX": 240,
                            "rotationCenterY": 180
                        }
                    ],
                    "sounds": [],
                    "volume": 100,
                    "layerOrder": 0,
                    "tempo": 60,
                    "videoTransparency": 50,
                    "videoState": "on",
                    "textToSpeechLanguage": None
                }
            ],
            "monitors": [],
            "extensions": [],
            "meta": {
                "semver": "3.0.0",
                "vm": "0.2.0",
                "agent": "Python-to-Scratch Compiler v0.1"
            }
        }

        return project

    def save_sb3(self, project: Dict[str, Any], output_path: str):
        """Save the project as an SB3 file."""
        with zipfile.ZipFile(output_path, 'w') as zf:
            # Write project.json
            zf.writestr('project.json', json.dumps(project))

            # Note: For a complete SB3, you'd also need to include costume/sound assets
            # For now, we're creating a minimal SB3 that references default assets


def main():
    """Example usage."""
    # Example Python code to compile
    python_code = """
x = 10
y = 5
result = x + y
print(result)
"""

    # Compile to SB3
    compiler = SB3Compiler()
    project = compiler.compile(python_code)

    # Save as SB3 file
    output_file = 'output.sb3'
    compiler.save_sb3(project, output_file)

    print(f"Compiled to {output_file}")
    print(f"Variables: {list(compiler.variables.values())}")
    print(f"Blocks: {len(compiler.blocks)}")

    # Print JSON for inspection
    print("\nGenerated project.json:")
    print(json.dumps(project, indent=2))


if __name__ == '__main__':
    main()
