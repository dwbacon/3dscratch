#!/usr/bin/env python3
"""MCP server for Scratch-Python compiler tools.

Implements a minimal JSON-RPC over stdio MCP server with tool calls for
compile/decompile/round-trip/run.
"""

import base64
import binascii
import json
import os
import socket
import sys
import tempfile
import traceback
import importlib
import subprocess
import time
from pathlib import Path
from typing import Optional

# Project setup
SCRIPT_DIR = Path(__file__).parent.absolute()
PROJECT_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_DIR))

LOG_FILE = os.environ.get("SCRATCHPY_MCP_LOG", "/tmp/scratchpy_mcp.io")
START_TIME = time.time()
GUI_HOST = os.environ.get("SCRATCHPY_GUI_HOST", "localhost")
GUI_PORT = int(os.environ.get("SCRATCHPY_GUI_PORT", "8080"))
GUI_URL = f"http://{GUI_HOST}:{GUI_PORT}"
MAX_BASE64_CHARS = int(os.environ.get("SCRATCHPY_MCP_MAX_BASE64_CHARS", str(25 * 1024 * 1024)))
MAX_CODE_CHARS = int(os.environ.get("SCRATCHPY_MCP_MAX_CODE_CHARS", str(2 * 1024 * 1024)))


def _log(message):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(message + "\n")
    except Exception:
        # Never crash on logging failures.
        pass


def is_gui_running():
    try:
        with socket.create_connection((GUI_HOST, GUI_PORT), timeout=0.2):
            return True
    except OSError:
        return False

_compile_file = None
_compile_code = None
_decompile_file = None
_decompile_to_string = None
_compiler_module = None
_decompiler_module = None
_compiler_mtime = None
_decompiler_mtime = None
_import_error = None
_shutdown_requested = False
_restart_requested = False


def _get_mtime(path: Path) -> Optional[float]:
    try:
        return path.stat().st_mtime
    except FileNotFoundError:
        return None


def _unlink_quietly(path):
    if not path:
        return
    try:
        Path(path).unlink()
    except FileNotFoundError:
        pass
    except OSError:
        _log(f"failed to remove temp file: {path}")


def _decode_sb3_base64(sb3_base64):
    if len(sb3_base64) > MAX_BASE64_CHARS:
        raise ValueError("sb3_base64 payload is too large")
    try:
        return base64.b64decode(sb3_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("Invalid sb3_base64 payload") from exc


def get_compiler():
    global _compile_file, _compile_code, _decompile_file, _decompile_to_string
    global _compiler_module, _decompiler_module, _compiler_mtime, _decompiler_mtime, _import_error
    compiler_path = PROJECT_DIR / "compiler" / "sb3_compiler.py"
    decompiler_path = PROJECT_DIR / "compiler" / "sb3_decompiler.py"
    compiler_mtime = _get_mtime(compiler_path)
    decompiler_mtime = _get_mtime(decompiler_path)
    importlib.invalidate_caches()
    try:
        if _compiler_module is None:
            from compiler import sb3_compiler as compiler_mod
            _compiler_module = compiler_mod
        elif compiler_mtime and _compiler_mtime and compiler_mtime != _compiler_mtime:
            _compiler_module = importlib.reload(_compiler_module)

        if _decompiler_module is None:
            from compiler import sb3_decompiler as decompiler_mod
            _decompiler_module = decompiler_mod
        elif decompiler_mtime and _decompiler_mtime and decompiler_mtime != _decompiler_mtime:
            _decompiler_module = importlib.reload(_decompiler_module)

        _compiler_mtime = compiler_mtime
        _decompiler_mtime = decompiler_mtime

        _compile_file = _compiler_module.compile_file
        _compile_code = _compiler_module.compile_code
        _decompile_file = _decompiler_module.decompile_file
        _decompile_to_string = _decompiler_module.decompile_to_string
        _import_error = None
        return _compile_file, _compile_code, _decompile_file, _decompile_to_string, None
    except Exception:
        _compile_file = None
        _compile_code = None
        _decompile_file = None
        _decompile_to_string = None
        _import_error = traceback.format_exc()
        return None, None, None, None, _import_error


def send_response(payload):
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()
    _log(f">>> {json.dumps(payload)}")


def tool_spec(name, description, schema):
    return {
        "name": name,
        "description": description,
        "inputSchema": schema
    }


TOOLS = [
    tool_spec(
        "start_server",
        "Return MCP server status and confirm it is running.",
        {
            "type": "object",
            "properties": {},
            "additionalProperties": False
        }
    ),
    tool_spec(
        "stop_server",
        "Stop the MCP server (client must relaunch to reconnect).",
        {
            "type": "object",
            "properties": {},
            "additionalProperties": False
        }
    ),
    tool_spec(
        "restart_server",
        "Restart the MCP server (client must relaunch to reconnect).",
        {
            "type": "object",
            "properties": {},
            "additionalProperties": False
        }
    ),
    tool_spec(
        "compile_file",
        "Compile a Python file into an SB3 file.",
        {
            "type": "object",
            "properties": {
                "input_path": {"type": "string"},
                "output_path": {"type": "string"}
            },
            "required": ["input_path"],
            "additionalProperties": False
        }
    ),
    tool_spec(
        "compile_code",
        "Compile Python source code into an SB3 file and (optionally) return it as base64.",
        {
            "type": "object",
            "properties": {
                "code": {"type": "string"},
                "output_path": {"type": "string"},
                "return_sb3_base64": {"type": "boolean"}
            },
            "required": ["code"],
            "additionalProperties": False
        }
    ),
    tool_spec(
        "decompile_file",
        "Decompile an SB3 file into a Python file.",
        {
            "type": "object",
            "properties": {
                "input_path": {"type": "string"},
                "output_path": {"type": "string"}
            },
            "required": ["input_path"],
            "additionalProperties": False
        }
    ),
    tool_spec(
        "decompile_sb3_base64",
        "Decompile an SB3 provided as base64 into Python source (optionally write to file).",
        {
            "type": "object",
            "properties": {
                "sb3_base64": {"type": "string"},
                "output_path": {"type": "string"}
            },
            "required": ["sb3_base64"],
            "additionalProperties": False
        }
    ),
    tool_spec(
        "roundtrip_file",
        "Compile Python to SB3 then decompile back to Python, returning match status.",
        {
            "type": "object",
            "properties": {
                "input_path": {"type": "string"},
                "sb3_path": {"type": "string"},
                "decompiled_path": {"type": "string"}
            },
            "required": ["input_path"],
            "additionalProperties": False
        }
    ),
    tool_spec(
        "roundtrip_code",
        "Compile Python source to SB3 then decompile back, returning match status.",
        {
            "type": "object",
            "properties": {
                "code": {"type": "string"},
                "return_decompiled": {"type": "boolean"}
            },
            "required": ["code"],
            "additionalProperties": False
        }
    ),
    tool_spec(
        "run_sb3",
        "Run an SB3 file with the headless VM runner (requires Node + scratch-vm).",
        {
            "type": "object",
            "properties": {
                "input_path": {"type": "string"},
                "timeout_ms": {"type": "number"}
            },
            "required": ["input_path"],
            "additionalProperties": False
        }
    ),
]


def handle_initialize(req):
    params = req.get("params", {}) or {}
    proto = params.get("protocolVersion") or "2024-11-05"
    return {
        "protocolVersion": proto,
        "serverInfo": {"name": "scratchpy-mcp", "version": "1.0.0"},
        "capabilities": {"tools": {"listChanged": False}}
    }


def text_result(message, is_error=False):
    return {
        "isError": is_error,
        "content": [{"type": "text", "text": message}]
    }


def ensure_dist_dir():
    dist_dir = PROJECT_DIR / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    return dist_dir


def call_compile_file(args):
    compile_file, _, _, _, import_err = get_compiler()
    if import_err:
        return text_result(f"Compiler import failed:\n{import_err}", True)
    input_path = Path(args["input_path"]).expanduser()
    if not input_path.exists():
        return text_result(f"Input file not found: {input_path}", True)

    output_path = args.get("output_path")
    if output_path:
        output_path = Path(output_path).expanduser()
    else:
        dist_dir = ensure_dist_dir()
        output_path = dist_dir / f"compiled_{input_path.stem}.sb3"

    result = compile_file(str(input_path), str(output_path))
    return text_result(json.dumps(result, indent=2))


def call_compile_code(args):
    _, compile_code, _, _, import_err = get_compiler()
    if import_err:
        return text_result(f"Compiler import failed:\n{import_err}", True)
    code = args.get("code")
    if not code:
        return text_result("Missing code", True)
    if len(code) > MAX_CODE_CHARS:
        return text_result("Code payload is too large", True)

    output_path = args.get("output_path")
    if output_path:
        output_path = Path(output_path).expanduser()
    else:
        dist_dir = ensure_dist_dir()
        tmp = tempfile.NamedTemporaryFile(prefix="compiled_", suffix=".sb3", dir=dist_dir, delete=False)
        output_path = Path(tmp.name)
        tmp.close()

    result = compile_code(code, str(output_path))
    if result.get("success") and args.get("return_sb3_base64", True):
        sb3_data = output_path.read_bytes()
        result = dict(result)
        result["sb3_base64"] = base64.b64encode(sb3_data).decode("ascii")
    return text_result(json.dumps(result, indent=2), is_error=not result.get("success"))


def call_decompile_file(args):
    _, _, decompile_file, _, import_err = get_compiler()
    if import_err:
        return text_result(f"Compiler import failed:\n{import_err}", True)
    input_path = Path(args["input_path"]).expanduser()
    if not input_path.exists():
        return text_result(f"Input file not found: {input_path}", True)

    output_path = args.get("output_path")
    if output_path:
        output_path = Path(output_path).expanduser()
    else:
        dist_dir = ensure_dist_dir()
        output_path = dist_dir / f"decompiled_{input_path.stem}.py"

    result = decompile_file(str(input_path), str(output_path))
    if not result.get("success"):
        return text_result(result.get("error", "Decompilation failed"), True)
    return text_result(json.dumps(result, indent=2))


def call_decompile_sb3_base64(args):
    _, _, decompile_file, decompile_to_string, import_err = get_compiler()
    if import_err:
        return text_result(f"Compiler import failed:\n{import_err}", True)

    sb3_base64 = args.get("sb3_base64")
    if not sb3_base64:
        return text_result("Missing sb3_base64", True)

    try:
        sb3_bytes = _decode_sb3_base64(sb3_base64)
    except ValueError as exc:
        return text_result(str(exc), True)

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(prefix="sb3_", suffix=".sb3", delete=False) as tmp:
            tmp.write(sb3_bytes)
            temp_path = Path(tmp.name)

        output_path = args.get("output_path")
        if output_path:
            output_path = Path(output_path).expanduser()
            result = decompile_file(str(temp_path), str(output_path))
        else:
            result = decompile_to_string(str(temp_path))

        if not result.get("success"):
            return text_result(result.get("error", "Decompilation failed"), True)
        return text_result(json.dumps(result, indent=2))
    finally:
        _unlink_quietly(temp_path)


def call_roundtrip_file(args):
    compile_file, _, decompile_file, _, import_err = get_compiler()
    if import_err:
        return text_result(f"Compiler import failed:\n{import_err}", True)
    input_path = Path(args["input_path"]).expanduser()
    if not input_path.exists():
        return text_result(f"Input file not found: {input_path}", True)

    dist_dir = ensure_dist_dir()

    sb3_path = args.get("sb3_path")
    if sb3_path:
        sb3_path = Path(sb3_path).expanduser()
    else:
        sb3_path = dist_dir / f"roundtrip_{input_path.stem}.sb3"

    decompiled_path = args.get("decompiled_path")
    if decompiled_path:
        decompiled_path = Path(decompiled_path).expanduser()
    else:
        decompiled_path = dist_dir / f"roundtrip_{input_path.stem}_decompiled.py"

    compile_result = compile_file(str(input_path), str(sb3_path))
    decompile_result = decompile_file(str(sb3_path), str(decompiled_path))

    original = input_path.read_text(encoding="utf-8")
    decompiled = decompiled_path.read_text(encoding="utf-8") if decompile_result.get("success") else ""

    match = original == decompiled

    payload = {
        "compile": compile_result,
        "decompile": decompile_result,
        "match": match,
        "input": str(input_path),
        "sb3": str(sb3_path),
        "decompiled": str(decompiled_path)
    }
    return text_result(json.dumps(payload, indent=2), is_error=not match)


def call_roundtrip_code(args):
    _, compile_code, _, decompile_to_string, import_err = get_compiler()
    if import_err:
        return text_result(f"Compiler import failed:\n{import_err}", True)
    code = args.get("code")
    if not code:
        return text_result("Missing code", True)
    if len(code) > MAX_CODE_CHARS:
        return text_result("Code payload is too large", True)

    dist_dir = ensure_dist_dir()
    with tempfile.NamedTemporaryFile(prefix="roundtrip_", suffix=".sb3", dir=dist_dir, delete=False) as sb3_tmp:
        sb3_path = Path(sb3_tmp.name)

    try:
        compile_result = compile_code(code, str(sb3_path))
        if not compile_result.get("success"):
            return text_result(json.dumps({"compile": compile_result, "match": False}, indent=2), True)

        decompile_result = decompile_to_string(str(sb3_path))
        decompiled = decompile_result.get("python_code") if decompile_result.get("success") else ""
        match = code == decompiled

        payload = {
            "compile": compile_result,
            "decompile": decompile_result,
            "match": match
        }
        if args.get("return_decompiled", False):
            payload["decompiled_source"] = decompiled
        return text_result(json.dumps(payload, indent=2), is_error=not match)
    finally:
        _unlink_quietly(sb3_path)


def call_run_sb3(args):
    input_path = Path(args["input_path"]).expanduser()
    if not input_path.exists():
        return text_result(f"Input file not found: {input_path}", True)

    timeout_ms = int(args.get("timeout_ms", 5000))
    runner = PROJECT_DIR / "tools" / "sb3_runner.js"
    if not runner.exists():
        return text_result("tools/sb3_runner.js not found", True)

    if not shutil_which("node"):
        return text_result("Node.js not found on PATH", True)

    try:
        result = subprocess.run(
            ["node", str(runner), str(input_path), str(timeout_ms)],
            capture_output=True,
            text=True,
            cwd=str(PROJECT_DIR),
            timeout=max(5, timeout_ms / 1000 + 2)
        )
    except subprocess.TimeoutExpired:
        return text_result("SB3 run timed out", True)

    output = {
        "stdout": result.stdout,
        "stderr": result.stderr,
        "returncode": result.returncode
    }
    return text_result(json.dumps(output, indent=2), is_error=result.returncode != 0)


def call_stop_server():
    global _shutdown_requested
    _shutdown_requested = True
    payload = {
        "status": "stopping",
        "pid": os.getpid(),
        "cwd": str(PROJECT_DIR)
    }
    return text_result(json.dumps(payload, indent=2))


def call_restart_server():
    global _restart_requested
    _restart_requested = True
    payload = {
        "status": "restarting",
        "pid": os.getpid(),
        "cwd": str(PROJECT_DIR),
        "note": "Client must relaunch to reconnect."
    }
    return text_result(json.dumps(payload, indent=2))


def shutil_which(cmd):
    for path in os.environ.get("PATH", "").split(os.pathsep):
        candidate = Path(path) / cmd
        if candidate.exists() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def handle_tools_call(req):
    params = req.get("params", {})
    name = params.get("name")
    arguments = params.get("arguments", {})

    if name == "start_server":
        payload = {
            "status": "running",
            "pid": os.getpid(),
            "cwd": str(PROJECT_DIR),
            "uptime_seconds": round(time.time() - START_TIME, 3),
            "python": sys.version.split()[0],
            "gui_url": GUI_URL,
            "gui_running": is_gui_running()
        }
        return text_result(json.dumps(payload, indent=2))
    if name == "stop_server":
        return call_stop_server()
    if name == "restart_server":
        return call_restart_server()
    if name == "compile_file":
        return call_compile_file(arguments)
    if name == "compile_code":
        return call_compile_code(arguments)
    if name == "decompile_file":
        return call_decompile_file(arguments)
    if name == "decompile_sb3_base64":
        return call_decompile_sb3_base64(arguments)
    if name == "roundtrip_file":
        return call_roundtrip_file(arguments)
    if name == "roundtrip_code":
        return call_roundtrip_code(arguments)
    if name == "run_sb3":
        return call_run_sb3(arguments)

    return text_result(f"Unknown tool: {name}", True)


def main():
    _log(f"started pid={os.getpid()}")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        _log(f"<<< {line}")
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            send_response({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            continue

        method = req.get("method")
        req_id = req.get("id")

        try:
            if method == "initialize":
                result = handle_initialize(req)
                send_response({"jsonrpc": "2.0", "id": req_id, "result": result})
            elif method == "tools/list":
                send_response({"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}})
            elif method == "tools/call":
                result = handle_tools_call(req)
                send_response({"jsonrpc": "2.0", "id": req_id, "result": result})
                if _restart_requested or _shutdown_requested:
                    action = "restart" if _restart_requested else "shutdown"
                    _log(f"{action} requested")
                    sys.exit(0)
            elif method in ("initialized", "notifications/initialized"):
                # notification, no response
                continue
            else:
                send_response({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "Method not found"}})
        except Exception:
            err = traceback.format_exc()
            send_response({"jsonrpc": "2.0", "id": req_id, "result": text_result(err, True)})


if __name__ == "__main__":
    main()
