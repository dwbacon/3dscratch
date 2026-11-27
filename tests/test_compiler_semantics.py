import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from compiler.sb3_compiler import SB3Compiler


def compile_sprite_blocks(source):
    project = SB3Compiler(embed_source=False).compile(source)
    for target in project["targets"]:
        if target["name"] == "Sprite1":
            return target["blocks"]
    raise AssertionError("Sprite1 target not found")


def compile_with_warnings(source):
    compiler = SB3Compiler(embed_source=False)
    project = compiler.compile(source)
    return project, compiler.warnings


def blocks_with_opcode(blocks, opcode):
    return [block for block in blocks.values() if block["opcode"] == opcode]


def literal_input_value(block, input_name):
    value = block["inputs"][input_name]
    primitive = value[1]
    return primitive[1]


class CompilerSemanticTests(unittest.TestCase):
    def test_python_indices_translate_to_scratch_indices_and_keep_sentinels(self):
        blocks = compile_sprite_blocks(
            """
items = [1, 2, 3]
first = items[0]
last = items["last"]
items[1] = 9
items.insert(0, 8)
items.pop(0)
items.pop()
letter = "abc"[0]
"""
        )

        self.assertEqual(
            ["1", "last"],
            [literal_input_value(block, "INDEX") for block in blocks_with_opcode(blocks, "data_itemoflist")],
        )
        self.assertEqual("2", literal_input_value(blocks_with_opcode(blocks, "data_replaceitemoflist")[0], "INDEX"))
        self.assertEqual("1", literal_input_value(blocks_with_opcode(blocks, "data_insertatlist")[0], "INDEX"))
        self.assertEqual(
            ["1", "last"],
            [literal_input_value(block, "INDEX") for block in blocks_with_opcode(blocks, "data_deleteoflist")],
        )
        self.assertEqual("1", literal_input_value(blocks_with_opcode(blocks, "operator_letter_of")[0], "LETTER"))

    def test_go_to_front_emits_front_field_and_rejects_bad_argument(self):
        blocks = compile_sprite_blocks("go_to_front()\n")
        front_blocks = blocks_with_opcode(blocks, "looks_gotofrontback")

        self.assertEqual(1, len(front_blocks))
        self.assertEqual("front", front_blocks[0]["fields"]["FRONT_BACK"][0])  # id omitted (compact)

        with self.assertRaises(NotImplementedError):
            compile_sprite_blocks('go_to_front("back")\n')

    def test_range_stop_condition_matches_step_direction_and_rejects_zero_step(self):
        blocks = compile_sprite_blocks(
            """
for i in range(5, 0, -1):
    move(i)
for j in range(0, 5, 2):
    move(j)
"""
        )

        comparisons = {
            (block["opcode"], literal_input_value(block, "OPERAND2"))
            for block in blocks.values()
            if block["opcode"] in {"operator_gt", "operator_lt"}
        }
        self.assertIn(("operator_gt", "0"), comparisons)
        self.assertIn(("operator_lt", "5"), comparisons)
        top_level_blocks = [block for block in blocks.values() if block.get("topLevel")]
        self.assertEqual(["event_whenflagclicked"], [block["opcode"] for block in top_level_blocks])
        self.assertEqual("data_setvariableto", blocks[top_level_blocks[0]["next"]]["opcode"])

        with self.assertRaisesRegex(ValueError, "step cannot be 0"):
            compile_sprite_blocks(
                """
for i in range(0, 5, 0):
    move(i)
"""
            )

    def test_math_log_with_base_compiles_to_ln_division(self):
        blocks = compile_sprite_blocks("value = math.log(8, 2)\n")

        self.assertEqual(1, len(blocks_with_opcode(blocks, "operator_divide")))
        self.assertEqual(
            ["ln", "ln"],
            [block["fields"]["OPERATOR"][0] for block in blocks_with_opcode(blocks, "operator_mathop")],
        )

    def test_warns_when_loop_uses_scratch_style_list_indices(self):
        _, warnings = compile_with_warnings(
            """
points = [10, 20, 30]
for i in range(1, 4):
    x = points[i]
"""
        )

        self.assertTrue(warnings)
        self.assertIn("Scratch-style 1-based indexing", warnings[0])
        self.assertIn("range(0, 3)", warnings[0])

    def test_no_warning_for_python_style_list_indices(self):
        _, warnings = compile_with_warnings(
            """
points = [10, 20, 30]
for i in range(0, 3):
    x = points[i]
"""
        )

        self.assertEqual([], warnings)


if __name__ == "__main__":
    unittest.main()
