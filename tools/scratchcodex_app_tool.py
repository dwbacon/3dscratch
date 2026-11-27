#!/usr/bin/env python3
"""Send commands to ScratchCodex and wait for results.

The tool launches /Applications/ScratchCodex.app when needed, so Codex can use
the app bridge without manual app/server setup or UI automation.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
import uuid
from pathlib import Path


APP_SUPPORT = Path.home() / "Library" / "Application Support" / "ScratchCodex"
COMMANDS = APP_SUPPORT / "app_commands.jsonl"
RESULTS = APP_SUPPORT / "app_command_results"
DEFAULT_APP_PATH = Path("/Applications/ScratchCodex.app")
LOAD_GUARDED_ACTIONS = {
    "editor_green_flag",
    "editor_restart",
    "editor_snapshot",
    "stage_screenshot",
    "sprite_snapshot",
    "project_title",
    "force_autosave",
}


def emit(payload, exit_code=0):
    print(json.dumps(payload, indent=2, sort_keys=True))
    raise SystemExit(exit_code)


def app_is_running() -> bool:
    result = subprocess.run(
        ["pgrep", "-x", "ScratchCodex"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return result.returncode == 0


def launch_app(app_path: Path = DEFAULT_APP_PATH, timeout: float = 15.0) -> None:
    if app_is_running():
        return
    if not app_path.exists():
        emit(
            {
                "success": False,
                "error": f"ScratchCodex app is not installed at {app_path}",
                "hint": "Run ./Scripts/build-and-apply.sh from the project root.",
            },
            1,
        )
    subprocess.run(["open", str(app_path)], check=False)
    deadline = time.time() + timeout
    while time.time() < deadline:
        if app_is_running():
            time.sleep(0.8)
            return
        time.sleep(0.15)
    emit({"success": False, "error": "Timed out launching ScratchCodex app"}, 1)


def write_command(action: str, payload: dict) -> tuple[dict, Path]:
    command_id = str(uuid.uuid4())
    result_path = RESULTS / f"{command_id}.json"
    command = {
        "id": command_id,
        "action": action,
        "created_at": time.time(),
        "payload": payload or {},
        "result_path": str(result_path),
    }
    with COMMANDS.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(command, sort_keys=True) + "\n")
    return command, result_path


def is_loading_stale_result(action: str, result: dict, payload: dict) -> bool:
    if action not in LOAD_GUARDED_ACTIONS:
        return False
    if payload.get("allow_stale_editor") is True:
        return False
    if result.get("success") is not False:
        return False
    error = str(result.get("error", ""))
    return "has not loaded the requested project yet" in error


def image_color_stats(path: str) -> dict | None:
    try:
        from PIL import Image, ImageStat

        image = Image.open(path).convert("RGB")
        pixels = list(image.getdata())
        total = len(pixels)
        nonwhite = sum(1 for r, g, b in pixels if not (r > 245 and g > 245 and b > 245))
        colorful = sum(
            1
            for r, g, b in pixels
            if max(r, g, b) - min(r, g, b) > 25 and not (r > 245 and g > 245 and b > 245)
        )
        stat = ImageStat.Stat(image)
        return {
            "width": image.width,
            "height": image.height,
            "nonwhite_pixels": nonwhite,
            "colorful_pixels": colorful,
            "total_pixels": total,
            "nonwhite_ratio": nonwhite / total if total else 0,
            "colorful_ratio": colorful / total if total else 0,
            "mean_rgb": stat.mean,
        }
    except Exception as exc:
        return {"error": str(exc)}


def validate_stage_screenshot(action: str, result: dict, payload: dict) -> dict:
    if action != "stage_screenshot" or not result.get("success"):
        return result
    if payload.get("require_color") is False:
        return result
    screenshot_path = result.get("screenshot_path")
    if not screenshot_path:
        return result
    stats = image_color_stats(screenshot_path)
    if not stats or stats.get("error"):
        result["image_color_stats"] = stats
        return result
    result["image_color_stats"] = stats
    min_nonwhite_ratio = float(payload.get("min_nonwhite_ratio", 0.01))
    min_colorful_pixels = int(payload.get("min_colorful_pixels", 500))
    if stats["nonwhite_ratio"] < min_nonwhite_ratio or stats["colorful_pixels"] < min_colorful_pixels:
        result["success"] = False
        result["error"] = (
            "Stage screenshot looks blank or nearly blank; refusing to report it as a valid render."
        )
        result["hint"] = "Use --payload-json '{\"require_color\": false}' only for intentionally blank-stage checks."
    return result


def send(action: str, timeout: float, payload: dict | None = None, auto_launch: bool = True):
    if auto_launch:
        launch_app(timeout=min(max(timeout, 2.0), 20.0))
    APP_SUPPORT.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    payload = payload or {}
    deadline = time.time() + timeout
    command, result_path = write_command(action, payload)
    while time.time() < deadline:
        if result_path.exists():
            try:
                result = json.loads(result_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                emit({"success": False, "error": f"Invalid result JSON: {exc}", "result_path": str(result_path)}, 1)
            if is_loading_stale_result(action, result, payload) and time.time() + 0.35 < deadline:
                time.sleep(0.35)
                command, result_path = write_command(action, payload)
                continue
            result = validate_stage_screenshot(action, result, payload)
            emit(result, 0 if result.get("success", False) else 1)
        time.sleep(0.1)
    emit({"success": False, "error": "Timed out waiting for ScratchCodex app", "command": command}, 1)


def main():
    parser = argparse.ArgumentParser(description="ScratchCodex live app bridge")
    parser.add_argument(
        "action",
        choices=[
            "editor_green_flag",
            "editor_pause",
            "editor_stop",
            "editor_restart",
            "editor_status",
            "editor_snapshot",
            "stage_screenshot",
            "stage_large",
            "sprite_snapshot",
            "project_title",
            "force_autosave",
            "list_projects",
            "load_project",
            "export_context",
            "set_source",
            "compile_current",
            "inspect_current",
            "load_generated",
            "decompile_current",
            "roundtrip_current",
        ],
    )
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--payload-json", default="{}")
    parser.add_argument("--source-file", help="For set_source: read Python DSL source from this file")
    parser.add_argument("--no-launch", action="store_true", help="Do not auto-launch ScratchCodex before sending")
    args = parser.parse_args()
    try:
        payload = json.loads(args.payload_json)
    except json.JSONDecodeError as exc:
        emit({"success": False, "error": f"Invalid --payload-json: {exc}"}, 2)
    if args.source_file:
        source_path = Path(args.source_file).expanduser()
        try:
            payload["source"] = source_path.read_text(encoding="utf-8")
            payload["path"] = str(source_path)
        except OSError as exc:
            emit({"success": False, "error": f"Could not read --source-file: {exc}"}, 2)
    send(args.action, args.timeout, payload, auto_launch=not args.no_launch)


if __name__ == "__main__":
    main()
