#!/usr/bin/env python3
"""Break project.json down by list, target, opcode and script.

    python3 dev/size_report.py games/nightshift/game.py [--top 30]
    (same as: bin/scratchpy stats games/nightshift/game.py --size)
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scratchpy.size_report import analyze, format_report, load_project  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("input")
ap.add_argument("--top", type=int, default=30)
a = ap.parse_args()
print(format_report(analyze(load_project(Path(a.input))), a.top))
