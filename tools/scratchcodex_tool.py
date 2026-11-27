#!/usr/bin/env python3
"""ScratchCodex JSON command tool.

This is the stable bridge used by the Swift app and by Codex in this chat.
It intentionally wraps the older compiler/decompiler with predictable JSON
outputs instead of requiring callers to parse terminal text.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import traceback
import zipfile
from pathlib import Path
from typing import Any, Dict, List


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


def print_json(payload: Dict[str, Any], exit_code: int = 0) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))
    raise SystemExit(exit_code)


def compiler_modules():
    from compiler.sb3_compiler import compile_file
    from compiler.sb3_decompiler import decompile_file

    return compile_file, decompile_file


def command_status(_args: argparse.Namespace) -> None:
    compiler_ok = True
    compiler_error = None
    try:
        compiler_modules()
    except Exception:
        compiler_ok = False
        compiler_error = traceback.format_exc()

    print_json(
        {
            "success": compiler_ok,
            "project_root": str(PROJECT_ROOT),
            "compiler_available": compiler_ok,
            "compiler_error": compiler_error,
            "examples": [
                str(PROJECT_ROOT / "fun_game.py"),
                str(PROJECT_ROOT / "snake_game.py"),
                str(PROJECT_ROOT / "cube_3d.py"),
                str(PROJECT_ROOT / "shape_editor_3d.py"),
            ],
        },
        0 if compiler_ok else 1,
    )


def command_compile(args: argparse.Namespace) -> None:
    compile_file, _ = compiler_modules()
    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    result = compile_file(str(Path(args.input).expanduser()), str(output))
    if not args.include_project_json:
        result.pop("project", None)
    result["output_path"] = str(output)
    if output.exists():
        result["size_bytes"] = output.stat().st_size
    print_json(result, 0 if result.get("success") else 1)


def command_decompile(args: argparse.Namespace) -> None:
    _, decompile_file = compiler_modules()
    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    result = decompile_file(str(Path(args.input).expanduser()), str(output))
    result["output_path"] = str(output)
    print_json(result, 0 if result.get("success") else 1)


def _hat_blocks(blocks: Dict[str, Any]) -> List[Dict[str, Any]]:
    hats = []
    for block_id, block in blocks.items():
        opcode = block.get("opcode", "")
        if not block.get("topLevel") and not opcode.startswith("event_") and opcode != "control_start_as_clone":
            continue
        if opcode.startswith("event_") or opcode == "control_start_as_clone":
            hats.append(
                {
                    "id": block_id,
                    "opcode": opcode,
                    "x": block.get("x"),
                    "y": block.get("y"),
                }
            )
    return hats


def inspect_project_json(project: Dict[str, Any]) -> Dict[str, Any]:
    targets = []
    total_blocks = 0
    for target in project.get("targets", []):
        blocks = target.get("blocks", {}) or {}
        variables = target.get("variables", {}) or {}
        lists = target.get("lists", {}) or {}
        costumes = target.get("costumes", []) or []
        sounds = target.get("sounds", []) or []
        total_blocks += len(blocks)
        targets.append(
            {
                "name": target.get("name"),
                "is_stage": bool(target.get("isStage")),
                "visible": target.get("visible"),
                "x": target.get("x"),
                "y": target.get("y"),
                "blocks": len(blocks),
                "variables": [value[0] for value in variables.values()],
                "lists": [value[0] for value in lists.values()],
                "costumes": [item.get("name") for item in costumes],
                "sounds": [item.get("name") for item in sounds],
                "scripts": _hat_blocks(blocks),
            }
        )
    return {
        "targets": targets,
        "target_count": len(targets),
        "block_count": total_blocks,
        "extensions": project.get("extensions", []),
        "meta": project.get("meta", {}),
        "has_embedded_python": bool(project.get("meta", {}).get("pythonSource")),
    }


def command_inspect(args: argparse.Namespace) -> None:
    sb3_path = Path(args.input).expanduser()
    with zipfile.ZipFile(sb3_path, "r") as archive:
        with archive.open("project.json") as handle:
            project = json.load(handle)

    summary = inspect_project_json(project)
    summary.update(
        {
            "success": True,
            "input_path": str(sb3_path),
            "size_bytes": sb3_path.stat().st_size,
        }
    )
    if args.include_project_json:
        summary["project_json"] = project
    print_json(summary)


def command_encode(args: argparse.Namespace) -> None:
    path = Path(args.input).expanduser()
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    print_json({"success": True, "input_path": str(path), "base64": encoded})


def command_ask(args: argparse.Namespace) -> None:
    app_support = Path.home() / "Library" / "Application Support" / "ScratchCodex"
    app_support.mkdir(parents=True, exist_ok=True)
    queue_path = app_support / "ask_codex_queue.jsonl"
    event = {
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "prompt": args.prompt,
        "project": args.project,
        "sb3": args.sb3,
        "code": args.code,
    }
    with queue_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, sort_keys=True) + "\n")
    print_json({"success": True, "queue_path": str(queue_path), "event": event})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ScratchCodex bridge tool")
    subparsers = parser.add_subparsers(dest="command", required=True)

    status = subparsers.add_parser("status")
    status.set_defaults(func=command_status)

    compile_parser = subparsers.add_parser("compile")
    compile_parser.add_argument("--input", required=True)
    compile_parser.add_argument("--output", required=True)
    compile_parser.add_argument("--include-project-json", action="store_true")
    compile_parser.set_defaults(func=command_compile)

    decompile_parser = subparsers.add_parser("decompile")
    decompile_parser.add_argument("--input", required=True)
    decompile_parser.add_argument("--output", required=True)
    decompile_parser.set_defaults(func=command_decompile)

    inspect_parser = subparsers.add_parser("inspect")
    inspect_parser.add_argument("--input", required=True)
    inspect_parser.add_argument("--include-project-json", action="store_true")
    inspect_parser.set_defaults(func=command_inspect)

    encode_parser = subparsers.add_parser("encode")
    encode_parser.add_argument("--input", required=True)
    encode_parser.set_defaults(func=command_encode)

    ask_parser = subparsers.add_parser("ask")
    ask_parser.add_argument("--prompt", required=True)
    ask_parser.add_argument("--project")
    ask_parser.add_argument("--sb3")
    ask_parser.add_argument("--code")
    ask_parser.set_defaults(func=command_ask)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except SystemExit:
        raise
    except Exception as exc:
        print_json(
            {
                "success": False,
                "error": str(exc),
                "traceback": traceback.format_exc(),
            },
            1,
        )


if __name__ == "__main__":
    main()
