"""Python front-end for the headless Scratch VM harness (runtime/harness.js)."""

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
HARNESS = ROOT / "runtime" / "harness.js"


class RuntimeUnavailable(RuntimeError):
    pass


def check_runtime() -> None:
    if shutil.which("node") is None:
        raise RuntimeUnavailable("Node.js is required to run projects (install Node 18+)")
    if not (ROOT / "node_modules" / "scratch-vm" / "package.json").exists():
        raise RuntimeUnavailable(f"scratch-vm is not installed; run `npm install` in {ROOT}")


def run_sb3(path: str, frames: int = 600, until_idle: bool = True, png: Optional[str] = None,
            png_every: int = 0, keys: str = "", mouse: str = "", answer: str = "", compiler: bool = True,
            seed: int = 1, fps: float = 30, max_wall_ms: int = 120000, timeout: Optional[float] = None,
            full_lists: bool = False) -> Dict[str, Any]:
    """Run an .sb3 headlessly and return the harness result dict."""
    check_runtime()
    cmd: List[str] = ["node", str(HARNESS), str(path), "--frames", str(frames), "--fps", str(fps),
                      "--seed", str(seed), "--max-wall-ms", str(max_wall_ms)]
    if not until_idle:
        cmd.append("--no-until-idle")
    if png:
        cmd += ["--png", str(png)]
        if png_every:
            cmd += ["--png-every", str(png_every)]
    if keys:
        cmd += ["--keys", keys]
    if mouse:
        cmd += ["--mouse", mouse]
    if answer:
        cmd += ["--answer", answer]
    if not compiler:
        cmd.append("--interpreter")
    if full_lists:
        cmd.append("--full-lists")
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout or (max_wall_ms / 1000 + 30))
    line = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    try:
        result = json.loads(line)
    except json.JSONDecodeError:
        raise RuntimeError(f"harness produced no result (exit {proc.returncode}): {proc.stderr[-2000:] or proc.stdout[-2000:]}")
    return result


def said(result: Dict[str, Any]) -> List[str]:
    """Messages from say/think/print, in order."""
    return [s["message"] for s in result.get("says", [])]
