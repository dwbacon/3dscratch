"""Differential testing: run a program under CPython and in the Scratch VM, compare output.

`print()` in CPython and `print()`/`say()` in Scratch should produce the same
lines. Numbers are compared numerically (Scratch prints 2.0 as "2") and
booleans compare against 1/0/true/false.
"""

import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from compiler.sb3_compiler import SB3Compiler
from .runner import run_sb3, said


def _norm_token(tok: str) -> str:
    low = tok.lower()
    if low in ("true", "false"):
        return "1" if low == "true" else "0"
    try:
        f = float(tok)
    except ValueError:
        return tok
    if f != f:  # NaN
        return "nan"
    if f.is_integer() and abs(f) < 1e15:
        return str(int(f))
    return repr(round(f, 9))


def normalize(line: str) -> str:
    return " ".join(_norm_token(t) for t in line.split(" "))


def run_cpython(path: Path, timeout: float = 60) -> List[str]:
    proc = subprocess.run([sys.executable, "-I", str(path)], capture_output=True, text=True, timeout=timeout,
                          cwd=str(path.parent))
    if proc.returncode != 0:
        raise RuntimeError(f"CPython failed on {path.name}:\n{proc.stderr[-3000:]}")
    return [line for line in proc.stdout.splitlines() if line != ""]


def run_scratch(path: Path, frames: int = 200000, max_wall_ms: int = 120000) -> Tuple[List[str], Dict]:
    compiler = SB3Compiler(embed_source=False)
    project = compiler.compile(path.read_text(encoding="utf-8"), filename=str(path))
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / (path.stem + ".sb3")
        compiler.save_sb3(project, str(out))
        result = run_sb3(str(out), frames=frames, until_idle=True, max_wall_ms=max_wall_ms)
    result["stats"] = compiler.stats
    result["warnings"] = compiler.warnings
    return said(result), result


def compare(path: Path) -> Dict:
    path = path.resolve()
    expected = run_cpython(path)
    try:
        actual, result = run_scratch(path)
    except Exception as e:  # compile error or harness failure
        return {"program": path.name, "ok": False, "finished": False, "mismatches": [], "python_lines": len(expected),
                "scratch_lines": 0, "frames": 0, "wall_ms": 0, "blocks": 0, "errors": [f"{type(e).__name__}: {e}"]}
    exp_n = [normalize(x) for x in expected]
    act_n = [normalize(x) for x in actual]
    mismatches = []
    for i in range(max(len(exp_n), len(act_n))):
        e = exp_n[i] if i < len(exp_n) else None
        a = act_n[i] if i < len(act_n) else None
        if e != a:
            mismatches.append({"line": i + 1, "python": expected[i] if i < len(expected) else None,
                               "scratch": actual[i] if i < len(actual) else None})
    return {
        "program": path.name,
        "ok": not mismatches and result.get("ok", False) and result.get("idle", False),
        "finished": result.get("idle", False),
        "mismatches": mismatches,
        "python_lines": len(expected),
        "scratch_lines": len(actual),
        "frames": result.get("frames"),
        "wall_ms": result.get("wallMs"),
        "blocks": result["stats"]["blocks"],
        "errors": result.get("errors", []),
    }


def main(argv: Optional[List[str]] = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Compare CPython and Scratch output for programs")
    parser.add_argument("programs", nargs="+")
    args = parser.parse_args(argv)
    failed = 0
    for p in args.programs:
        r = compare(Path(p))
        status = "PASS" if r["ok"] else "FAIL"
        print(f"{status} {r['program']:28s} {r['python_lines']:3d}/{r['scratch_lines']:3d} lines  {r['blocks']:5d} blocks  {r['frames']} frames  {r['wall_ms']} ms")
        for m in r["mismatches"][:10]:
            print(f"     line {m['line']}: python={m['python']!r}  scratch={m['scratch']!r}")
        if not r["finished"]:
            print("     (did not finish within the frame budget)")
        for e in r["errors"][:5]:
            print(f"     error: {e}")
        failed += not r["ok"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
