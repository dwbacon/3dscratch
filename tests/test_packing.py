"""Packed constant lists decode bit-identically (Python model and the real VM)."""

import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from compiler.packing import encode_list, decode_text, ALPHABET  # noqa: E402
from compiler.sb3_compiler import SB3Compiler  # noqa: E402
from scratchpy.runner import run_sb3, check_runtime, RuntimeUnavailable  # noqa: E402
from scratchpy.validate import validate_sb3  # noqa: E402

try:
    check_runtime()
    HAVE_VM = True
except RuntimeUnavailable:
    HAVE_VM = False

PROGRAM = '''
TEX = [(i * 7919) % 13 if (i // 40) % 3 else 4 for i in range(6000)]
TILES = [(i * 31 + i // 7) % 251 for i in range(256)] * 30
COLORS = [(i * 2654435761) % 16777216 for i in range(1200)] + [0] * 300 + [-5]
MIXED = [0.5, 1.25, "x", "hello", 3, -1, "", "0"] * 300 + [1e-7, 2.5e300, 0.1, "true"]
SAME = [(i * 7919) % 13 if (i // 40) % 3 else 4 for i in range(6000)]

with sprite("Game"):
    @when_flag_clicked
    def main():
        while load_done == 0:
            say(load_progress)
            wait(0)
        h = 0
        for i in range(len(SAME)):
            h = (h * 31 + SAME[i] + TEX[i]) % 1000003
        print("ready", h, len(COLORS), MIXED[3], COLORS[1], TILES[300])

with sprite("Other"):
    @when_flag_clicked
    def other():
        print("other", TEX[5], len(MIXED))
'''


def lists_in(project):
    out = {}
    for t in project["targets"]:
        for name, items in t["lists"].values():
            out[name] = items
    return out


class EncodeTests(unittest.TestCase):
    def roundtrip(self, items):
        enc = encode_list(items)
        self.assertIsNotNone(enc)
        palette = enc["palette"]
        out = decode_text(enc["text"], enc["w"], enc["k"], enc["b"], enc["mode"], palette, enc["lz"])
        self.assertEqual(json.dumps(items), json.dumps(out))
        self.assertTrue(set(enc["text"]) <= set(ALPHABET))

    def test_shapes(self):
        rnd = random.Random(3)
        self.roundtrip([1])
        self.roundtrip([7] * 10000)
        self.roundtrip([rnd.randrange(-50, 50) for _ in range(5000)])
        self.roundtrip([rnd.randrange(0, 1 << 24) for _ in range(3000)])
        self.roundtrip([rnd.choice([0.5, "a", 2, -1.25, "", "0", 1e300]) for _ in range(3000)])
        self.roundtrip([rnd.randrange(0, 5000) for _ in range(9000)])           # w=3 palette/direct
        self.roundtrip(sum(([v] * rnd.randrange(1, 300) for v in range(200)), []))  # long runs
        self.roundtrip([1, 1.5, 1, 1.5, "1", 1])                                 # types never merge
        tile = [rnd.randrange(0, 300) for _ in range(64)]
        self.roundtrip(tile * 40 + [7] * 30 + tile[:10] * 3)                    # long repeats: lz matches
        enc = encode_list(tile * 200)
        self.assertEqual(1, enc["lz"])
        self.roundtrip([1, 2, 1, 2, 1, 2, 1, 2, 2, 2, 2, 1, 2, 1, 2, 1])          # overlapping matches

    def test_alphabet_is_case_and_json_safe(self):
        self.assertEqual(len(set(ALPHABET.lower())), len(ALPHABET))
        self.assertNotIn('"', ALPHABET)
        self.assertNotIn("\\", ALPHABET)
        self.assertEqual(json.dumps(ALPHABET)[1:-1], ALPHABET)


@unittest.skipUnless(HAVE_VM, "node + scratch-vm not installed (run npm install)")
class PackedRuntimeTests(unittest.TestCase):
    def compile(self, pack):
        c = SB3Compiler(embed_source=False, pack=pack)
        project = c.compile(PROGRAM, filename=str(ROOT / "tests" / "packed_program.py"))
        return c, project

    def test_decoded_lists_are_identical(self):
        c_off, plain = self.compile("off")
        c_on, packed = self.compile("on")
        packed_names = {p["name"] for p in c_on.pack_report["packed"]}
        self.assertTrue({"SAME", "COLORS", "MIXED", "TILES"} <= packed_names, c_on.pack_report)
        self.assertTrue(any(p["name"] == "TILES" and p["mode"].endswith("+lz") for p in c_on.pack_report["packed"]))
        self.assertIn(("TEX", "SAME"), c_on.pack_report["merged"])  # identical list stored once
        self.assertLess(len(json.dumps(packed)), len(json.dumps(plain)))
        expected = lists_in(plain)
        with tempfile.TemporaryDirectory() as tmp:
            outs = {}
            for label, comp, proj in (("off", c_off, plain), ("on", c_on, packed)):
                path = Path(tmp) / f"{label}.sb3"
                comp.save_sb3(proj, str(path))
                self.assertEqual([], validate_sb3(str(path)))
                for jit in (True, False):
                    r = run_sb3(str(path), frames=200, full_lists=True, compiler=jit)
                    self.assertTrue(r["ok"], r)
                    outs[(label, jit)] = [s["message"] for s in r["says"] if not s["message"].startswith("0")]
                    if label == "on":
                        stage = r["targets"]["Stage"]
                        self.assertEqual("1", str(stage["variables"]["load_done"]))
                        for name in ("SAME", "COLORS", "MIXED", "TILES"):
                            self.assertEqual(json.dumps(expected[name]), json.dumps(stage["lists"][name]),
                                             f"{name} differs after decoding (jit={jit})")
        for key in outs:
            self.assertIn(f"other 4 {len(expected['MIXED'])}", " | ".join(outs[key]))
            self.assertEqual([m for m in outs[("off", True)] if m.startswith("ready")],
                             [m for m in outs[key] if m.startswith("ready")])

    def test_load_done_is_one_without_packing(self):
        c, project = self.compile("off")
        stage = project["targets"][0]
        values = {v[0]: v[1] for v in stage["variables"].values()}
        self.assertEqual(1, values["load_done"])
        self.assertEqual(1, values["load_progress"])


if __name__ == "__main__":
    unittest.main()
