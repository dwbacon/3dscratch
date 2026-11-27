#!/usr/bin/env python3
import base64
import importlib.util
import json
import subprocess
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


PROJECT_DIR = Path(__file__).resolve().parents[1]


def load_module(name, relative_path):
    module_path = PROJECT_DIR / relative_path
    spec = importlib.util.spec_from_file_location(name, module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


gui_server = load_module("scratch_gui_server_under_test", "gui/server.py")
mcp_server = load_module("scratch_mcp_server_under_test", "mcp/server.py")


class ServerRunnerReliabilityTests(unittest.TestCase):
    def make_gui_handler(self):
        handler = object.__new__(gui_server.ScratchCompilerHandler)
        responses = []

        def send_json_response(data, status=200):
            responses.append((status, data))

        handler.send_json_response = send_json_response
        handler.responses = responses
        return handler

    def test_gui_run_reports_nonzero_node_exit_and_cleans_temp_file(self):
        handler = self.make_gui_handler()
        seen_paths = []

        def fake_run(cmd, **kwargs):
            seen_paths.append(Path(cmd[2]))
            self.assertTrue(seen_paths[-1].exists())
            return subprocess.CompletedProcess(cmd, 42, stdout="runner out", stderr="runner err")

        payload = {"sb3_base64": base64.b64encode(b"not really an sb3").decode("ascii")}
        with mock.patch.object(gui_server.subprocess, "run", side_effect=fake_run):
            handler.handle_run(payload)

        self.assertEqual(handler.responses[0][0], 200)
        body = handler.responses[0][1]
        self.assertFalse(body["success"])
        self.assertEqual(body["returncode"], 42)
        self.assertIn("runner failed", body["error"])
        self.assertEqual(len(seen_paths), 1)
        self.assertFalse(seen_paths[0].exists())

    def test_mcp_import_error_is_not_sticky_after_successful_retry(self):
        original_state = {
            "_compile_file": mcp_server._compile_file,
            "_compile_code": mcp_server._compile_code,
            "_decompile_file": mcp_server._decompile_file,
            "_decompile_to_string": mcp_server._decompile_to_string,
            "_compiler_module": mcp_server._compiler_module,
            "_decompiler_module": mcp_server._decompiler_module,
            "_compiler_mtime": mcp_server._compiler_mtime,
            "_decompiler_mtime": mcp_server._decompiler_mtime,
            "_import_error": mcp_server._import_error,
        }
        try:
            compiler_mtime = mcp_server._get_mtime(mcp_server.PROJECT_DIR / "compiler" / "sb3_compiler.py")
            decompiler_mtime = mcp_server._get_mtime(mcp_server.PROJECT_DIR / "compiler" / "sb3_decompiler.py")
            compile_file = lambda *_args, **_kwargs: {"success": True}
            compile_code = lambda *_args, **_kwargs: {"success": True}
            decompile_file = lambda *_args, **_kwargs: {"success": True}
            decompile_to_string = lambda *_args, **_kwargs: {"success": True, "python_code": ""}

            mcp_server._compiler_module = types.SimpleNamespace(
                compile_file=compile_file,
                compile_code=compile_code,
            )
            mcp_server._decompiler_module = types.SimpleNamespace(
                decompile_file=decompile_file,
                decompile_to_string=decompile_to_string,
            )
            mcp_server._compiler_mtime = compiler_mtime
            mcp_server._decompiler_mtime = decompiler_mtime
            mcp_server._import_error = "old failure"

            result = mcp_server.get_compiler()

            self.assertEqual(result, (compile_file, compile_code, decompile_file, decompile_to_string, None))
            self.assertIsNone(mcp_server._import_error)
        finally:
            for name, value in original_state.items():
                setattr(mcp_server, name, value)

    def test_mcp_base64_decompile_cleans_temp_file(self):
        seen_paths = []

        def fake_decompile_to_string(path):
            temp_path = Path(path)
            seen_paths.append(temp_path)
            self.assertTrue(temp_path.exists())
            return {"success": True, "python_code": "print('ok')"}

        with mock.patch.object(
            mcp_server,
            "get_compiler",
            return_value=(None, None, None, fake_decompile_to_string, None),
        ):
            result = mcp_server.call_decompile_sb3_base64({
                "sb3_base64": base64.b64encode(b"fake sb3").decode("ascii")
            })

        self.assertFalse(result["isError"])
        self.assertEqual(len(seen_paths), 1)
        self.assertFalse(seen_paths[0].exists())

    def test_mcp_roundtrip_code_cleans_temp_sb3(self):
        seen_paths = []

        def fake_compile_code(code, output_path):
            temp_path = Path(output_path)
            seen_paths.append(temp_path)
            temp_path.write_bytes(b"fake sb3")
            return {"success": True}

        def fake_decompile_to_string(path):
            self.assertTrue(Path(path).exists())
            return {"success": True, "python_code": "print('ok')"}

        with mock.patch.object(
            mcp_server,
            "get_compiler",
            return_value=(None, fake_compile_code, None, fake_decompile_to_string, None),
        ):
            result = mcp_server.call_roundtrip_code({"code": "print('ok')"})

        self.assertFalse(result["isError"])
        payload = json.loads(result["content"][0]["text"])
        self.assertTrue(payload["match"])
        self.assertEqual(len(seen_paths), 1)
        self.assertFalse(seen_paths[0].exists())


if __name__ == "__main__":
    unittest.main()
