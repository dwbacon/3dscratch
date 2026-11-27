import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from compiler.sb3_compiler import SB3Compiler
from compiler.sb3_decompiler import SB3Decompiler


class DecompilerRoundtripTests(unittest.TestCase):
    def compile_semantic(self, source: str):
        compiler = SB3Compiler(embed_source=False)
        return compiler.compile(textwrap.dedent(source))

    def test_semantic_decompile_preserves_targets_and_event_decorators(self):
        project = self.compile_semantic(
            """
            with stage():
                @when_flag_clicked
                def setup_stage():
                    score = 0
                    if score > 3:
                        broadcast("go")

                @when_loudness_greater_than(10)
                def loud():
                    print("loud")

                @when_timer_greater_than(5)
                def timer_done():
                    print("timer")

            with sprite("Player"):
                @when_key_pressed("space")
                def jump():
                    print("jump")

                @when_sprite_clicked
                def clicked():
                    broadcast_and_wait("clicked")

                @when_receive("go")
                def received():
                    create_clone_of("_myself_")

                @when_start_as_clone
                def clone_started():
                    delete_this_clone()
            """
        )

        code = SB3Decompiler().decompile(project)

        self.assertIn("with stage():", code)
        self.assertIn("with sprite('Player'):", code)
        self.assertIn("@when_flag_clicked", code)
        self.assertIn("@when_key_pressed('space')", code)
        self.assertIn("@when_sprite_clicked", code)
        self.assertIn("@when_receive('go')", code)
        self.assertIn("@when_loudness_greater_than(10)", code)
        self.assertIn("@when_timer_greater_than(5)", code)
        self.assertIn("@when_start_as_clone", code)
        self.assertIn("if (score > 3):", code)
        self.assertIn("broadcast('go')", code)
        self.assertNotIn("# TODO: event_", code)
        self.assertNotIn("# TODO: control_start_as_clone", code)

        # The semantic output should be honest DSL, not just readable comments.
        SB3Compiler(embed_source=False).compile(code)

    def test_block_chain_cycle_is_reported_once(self):
        project = {
            "targets": [
                {
                    "isStage": True,
                    "name": "Stage",
                    "variables": {},
                    "blocks": {
                        "hat": {
                            "opcode": "event_whenflagclicked",
                            "next": "say",
                            "parent": None,
                            "inputs": {},
                            "fields": {},
                            "shadow": False,
                            "topLevel": True,
                        },
                        "say": {
                            "opcode": "looks_say",
                            "next": "say",
                            "parent": "hat",
                            "inputs": {"MESSAGE": [1, [10, "loop"]]},
                            "fields": {},
                            "shadow": False,
                            "topLevel": False,
                        },
                    },
                }
            ],
            "meta": {},
        }

        code = SB3Decompiler().decompile(project)

        self.assertEqual(code.count("print('loop')"), 1)
        self.assertIn("# cycle detected at block say", code)

    def test_roundtrip_script_defaults_to_semantic_mode(self):
        source = textwrap.dedent(
            """
            with stage():
                @when_flag_clicked
                def main():
                    print("hi")
            """
        )
        with tempfile.TemporaryDirectory() as tmp:
            source_path = Path(tmp) / "semantic_input.py"
            source_path.write_text(source)

            result = subprocess.run(
                ["bash", str(PROJECT_ROOT / "tools" / "roundtrip_test.sh"), str(source_path), "--json"],
                cwd=PROJECT_ROOT,
                text=True,
                capture_output=True,
                check=False,
            )

        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn('"mode": "semantic"', result.stdout)
        self.assertIn('"embedded_source": false', result.stdout)
        self.assertIn('"semantic_validated": true', result.stdout)


if __name__ == "__main__":
    unittest.main()
