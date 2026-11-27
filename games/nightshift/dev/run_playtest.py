"""Run the playtest bot with a long wall-clock limit (`scratchpy run` has no --max-wall-ms).

  python3 games/nightshift/dev/run_playtest.py [variant] [frames] [max_wall_ms] [--snap DIR] [--seed N]
  variant: danny (default) | dawn | caught | arrested

--snap DIR: compile from a snapshot of games/nightshift (other agents' files frozen at a
compiling state) with the gameplay files (tasks/npc/story/script_lines/dev) overlaid
fresh from the repo. `--take-snap DIR` refreshes the snapshot from the repo first.
"""

import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GAME = ROOT / "games" / "nightshift"
sys.path.insert(0, str(ROOT))

from scratchpy.cli import _sb3_for      # noqa: E402
from scratchpy.runner import run_sb3     # noqa: E402

MINE = ["tasks.py", "npc.py", "story.py", "script_lines.py"]

args = [a for a in sys.argv[1:]]
snap = None
take = False
seed = 1
if "--seed" in args:
    i = args.index("--seed")
    seed = int(args[i + 1])
    del args[i:i + 2]
for flag in ("--snap", "--take-snap"):
    if flag in args:
        i = args.index(flag)
        snap = Path(args[i + 1])
        take = flag == "--take-snap"
        del args[i:i + 2]
variant = args[0] if len(args) > 0 else "danny"
frames = int(args[1]) if len(args) > 1 else 60000
wall = int(args[2]) if len(args) > 2 else 900000

src = GAME / "dev" / "playtest.py"
if snap is not None:
    dst = snap / "nightshift"
    if take or not dst.exists():
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(GAME, dst, ignore=shutil.ignore_patterns("*.sb3", "__pycache__"))
    for f in MINE:
        shutil.copy(GAME / f, dst / f)
    for f in (GAME / "dev").glob("*.py"):
        shutil.copy(f, dst / "dev" / f.name)
    src = dst / "dev" / "playtest.py"
with tempfile.TemporaryDirectory() as tmp:
    sb3 = _sb3_for(src, tmp)
    r = run_sb3(str(sb3), frames=frames, until_idle=False, answer=variant, max_wall_ms=wall, seed=seed)
for s in r.get("says", []):
    print(s["message"])
print(f"-- {r.get('frames')} frames ({r.get('simulatedMs')} ms simulated, {r.get('wallMs')} ms real)")
for e in r.get("errors", []) + ([r["error"]] if r.get("error") else []):
    print(f"error: {e}")
