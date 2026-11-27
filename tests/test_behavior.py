"""Behavioral tests: compiled projects are executed in the real Scratch VM.

* every program in tests/programs must print exactly what CPython prints
* the same programs must survive compile -> decompile -> recompile unchanged
* every sample and game must pass the editor-compatibility validator
"""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compiler.sb3_compiler import SB3Compiler  # noqa: E402
from compiler.sb3_decompiler import SB3Decompiler  # noqa: E402
from scratchpy.difftest import compare, run_cpython, normalize  # noqa: E402
from scratchpy.runner import run_sb3, said, check_runtime, RuntimeUnavailable  # noqa: E402
from scratchpy.validate import validate_sb3  # noqa: E402

PROGRAMS = sorted((ROOT / "tests" / "programs").glob("*.py"))
SAMPLES = sorted(ROOT.glob("*.py")) + sorted(p for p in (ROOT / "games").rglob("*.py")
                                             if "dev" not in p.parts and not p.name.startswith("make_"))
# Library modules (imported by a game, not entry points) and generator scripts.
NOT_DSL = {"scratchpy.py", "make_mast_class_sb3.py", "texture_tools.py", "world_builder.py", "make_textures.py",
           "world.py", "engine.py", "player.py", "font.py", "ui.py", "audio.py", "audio_index.py", "npc.py",
           "tasks.py", "story.py", "script_lines.py", "art.py", "models_npc.py", "models_props.py",
           "models_env.py", "models_vm.py", "models.py", "models_tex.py", "models_place.py", "core.py"}

try:
    check_runtime()
    HAVE_VM = True
except RuntimeUnavailable:
    HAVE_VM = False


@unittest.skipUnless(HAVE_VM, "node + scratch-vm not installed (run npm install)")
class DifferentialTests(unittest.TestCase):
    def test_programs_match_cpython(self):
        for program in PROGRAMS:
            with self.subTest(program=program.name):
                r = compare(program)
                self.assertTrue(r["ok"], f"{program.name}: {r['mismatches'][:3]} {r['errors'][:3]}")

    def test_decompiled_programs_still_match_cpython(self):
        with tempfile.TemporaryDirectory() as tmp:
            for program in PROGRAMS:
                with self.subTest(program=program.name):
                    project = SB3Compiler(embed_source=False).compile(program.read_text(), filename=str(program))
                    code = SB3Decompiler(prefer_source=False).decompile(project)
                    again = SB3Compiler(embed_source=False)
                    out = Path(tmp) / (program.stem + ".sb3")
                    again.save_sb3(again.compile(code, filename=str(Path(tmp) / "dec.py")), str(out))
                    got = [normalize(x) for x in said(run_sb3(str(out), frames=100000))]
                    want = [normalize(x) for x in run_cpython(program)]
                    self.assertEqual(want, got)


class ValidationTests(unittest.TestCase):
    def test_every_sample_compiles_to_a_valid_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            for src in SAMPLES + PROGRAMS:
                if src.name in NOT_DSL:
                    continue
                with self.subTest(sample=str(src.relative_to(ROOT))):
                    c = SB3Compiler(embed_source=False)
                    out = Path(tmp) / (src.stem + ".sb3")
                    c.save_sb3(c.compile(src.read_text(), filename=str(src)), str(out))
                    self.assertEqual([], validate_sb3(str(out)))


if __name__ == "__main__":
    unittest.main()
