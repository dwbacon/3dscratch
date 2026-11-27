"""Text to Speech extension blocks."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compiler.errors import CompileError  # noqa: E402
from compiler.sb3_compiler import SB3Compiler  # noqa: E402
from scratchpy.runner import run_sb3, check_runtime, RuntimeUnavailable  # noqa: E402
from scratchpy.validate import validate_sb3  # noqa: E402

SAMPLE = ROOT / "tests" / "samples" / "tts_demo.py"

try:
    check_runtime()
    HAVE_VM = True
except RuntimeUnavailable:
    HAVE_VM = False


def compile_sample():
    c = SB3Compiler(embed_source=False)
    return c, c.compile(SAMPLE.read_text(), filename=str(SAMPLE))


class TTSCompileTests(unittest.TestCase):
    def test_blocks_and_extension(self):
        _c, project = compile_sample()
        self.assertIn("text2speech", project["extensions"])
        blocks = {}
        for t in project["targets"]:
            blocks.update(t["blocks"])
        ops = [b["opcode"] for b in blocks.values()]
        self.assertEqual(2, ops.count("text2speech_speakAndWait"))
        voices = [b["fields"]["voices"][0] for b in blocks.values() if b["opcode"] == "text2speech_menu_voices"]
        self.assertEqual(["TENOR", "KITTEN"], voices)
        langs = [b["fields"]["languages"][0] for b in blocks.values() if b["opcode"] == "text2speech_menu_languages"]
        self.assertEqual(["en"], langs)

    def test_bad_voice_is_an_error(self):
        src = 'with sprite("S"):\n    @when_flag_clicked\n    def f():\n        set_voice("robot")\n'
        with self.assertRaises(CompileError):
            SB3Compiler(embed_source=False).compile(src)

    def test_long_constant_line_warns(self):
        src = 'with sprite("S"):\n    @when_flag_clicked\n    def f():\n        speak("' + "a" * 130 + '")\n'
        c = SB3Compiler(embed_source=False)
        c.compile(src)
        self.assertTrue(any("128" in w for w in c.warnings))


@unittest.skipUnless(HAVE_VM, "node + scratch-vm not installed (run npm install)")
class TTSRuntimeTests(unittest.TestCase):
    def test_runs_in_harness(self):
        c, project = compile_sample()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tts.sb3"
            c.save_sb3(project, str(path))
            self.assertEqual([], validate_sb3(str(path)))
            r = run_sb3(str(path), frames=600)
        self.assertTrue(r["ok"], r)
        self.assertTrue(r["idle"])
        spoken = [(s["text"], s["voice"]) for s in r["speech"]]
        self.assertEqual([("Pump four, please.", "TENOR"), ("And a coffee.", "TENOR"),
                          ("Keep the change.", "TENOR"), ("3 lines", "KITTEN")], spoken)
        self.assertEqual("done", r["says"][-1]["message"])
        self.assertGreater(r["speech"][1]["frame"], r["speech"][0]["frame"])  # speak waits


if __name__ == "__main__":
    unittest.main()
