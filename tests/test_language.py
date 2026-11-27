"""Compiler unit tests for language features (no VM needed)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compiler.errors import CompileError  # noqa: E402
from compiler.sb3_compiler import SB3Compiler  # noqa: E402


def compile_src(src):
    c = SB3Compiler(embed_source=False)
    project = c.compile(src)
    return c, project


def opcodes(project, target="Sprite1"):
    for t in project["targets"]:
        if t["name"] == target:
            return [b["opcode"] for b in t["blocks"].values() if isinstance(b, dict)]
    raise AssertionError(target)


class LanguageTests(unittest.TestCase):
    def test_errors_carry_line_and_column(self):
        with self.assertRaises(CompileError) as ctx:
            compile_src("x = 1\nfor i in range(3):\n    y = nope(i)\n")
        self.assertEqual(3, ctx.exception.lineno)
        self.assertIn("nope", str(ctx.exception))

    def test_string_concatenation_uses_join(self):
        _, p = compile_src('name = "a"\nmsg = "hi " + name\nsay(msg)\n')
        self.assertIn("operator_join", opcodes(p))
        self.assertNotIn("operator_add", opcodes(p))

    def test_functions_become_custom_blocks_not_inlined(self):
        src = "def f(a, b):\n    return a * b + 1\n" + "".join(f"x{i} = f({i}, 2)\n" for i in range(10))
        c, p = compile_src(src)
        ops = opcodes(p)
        self.assertEqual(1, ops.count("procedures_definition"))
        self.assertEqual(10, ops.count("procedures_call"))
        self.assertEqual(1, ops.count("operator_multiply"))

    def test_pure_functions_run_without_screen_refresh(self):
        _, p = compile_src("def f(n):\n    return n + 1\ndef g():\n    wait(1)\nx = f(1)\ng()\n")
        protos = {b["mutation"]["proccode"]: b["mutation"]["warp"] for t in p["targets"]
                  for b in t["blocks"].values() if isinstance(b, dict) and b["opcode"] == "procedures_prototype"}
        self.assertEqual("true", protos["f %s"])
        self.assertEqual("false", protos["g"])

    def test_constant_lists_cost_zero_blocks(self):
        c, p = compile_src("TABLE = [i * i for i in range(1000)]\nx = TABLE[10]\n")
        stage = p["targets"][0]
        self.assertEqual(list(range(0, 1000 * 1000, 1)) [:0], [])
        self.assertEqual(1000, len(next(iter(stage["lists"].values()))[1]))
        self.assertLess(c.stats["blocks"], 6)

    def test_declare_sets_stored_values_without_blocks(self):
        c, p = compile_src("declare(score=5, names=['a', 'b'])\n")
        sprite = [t for t in p["targets"] if t["name"] == "Sprite1"][0]
        self.assertIn(["score", 5], list(sprite["variables"].values()))
        self.assertIn(["names", ["a", "b"]], list(sprite["lists"].values()))
        self.assertEqual(0, c.stats["blocks"])

    def test_boolean_slots_never_hold_round_reporters(self):
        _, p = compile_src("x = 3\nif x:\n    say(1)\nwhile x:\n    x -= 1\n")
        blocks = [t for t in p["targets"] if t["name"] == "Sprite1"][0]["blocks"]
        for b in blocks.values():
            for name in ("CONDITION", "OPERAND"):
                if name in b.get("inputs", {}):
                    child = blocks[b["inputs"][name][1]]
                    self.assertIn(child["opcode"], {"operator_not", "operator_equals", "operator_lt", "operator_gt",
                                                    "operator_and", "operator_or"})

    def test_stage_globals_declared_after_sprites_are_shared(self):
        _, p = compile_src('with sprite("A"):\n    @when_flag_clicked\n    def go():\n        seen = score\n\n'
                           'with stage():\n    score = 7\n')
        a = [t for t in p["targets"] if t["name"] == "A"][0]
        self.assertNotIn("score", [v[0] for v in a["variables"].values()])

    def test_imports_pull_in_functions_and_constants(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "lib.py").write_text("WIDTH = 480\n\ndef double(x):\n    return x * 2\n")
            main = Path(tmp, "main.py")
            main.write_text("from lib import *\nsay(double(WIDTH))\n")
            c = SB3Compiler(embed_source=False)
            p = c.compile(main.read_text(), filename=str(main))
            self.assertIn("procedures_definition", opcodes(p))


if __name__ == "__main__":
    unittest.main()
