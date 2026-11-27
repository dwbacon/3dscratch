#!/usr/bin/env python3
"""
Scratch Compiler GUI - HTTP Server
Serves the GUI and provides API endpoints for compile/run/decompile operations.
"""

import http.server
import socketserver
import json
import base64
import binascii
import os
import sys
import tempfile
import subprocess
from urllib.parse import urlparse, parse_qs
from pathlib import Path

# Add parent directory to path to import the compiler
SCRIPT_DIR = Path(__file__).parent.absolute()
PROJECT_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_DIR))

# Import the compiler/decompiler
try:
    from compiler.sb3_compiler import SB3Compiler
    from compiler.sb3_decompiler import decompile_to_string
    COMPILER_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Could not import compiler modules: {e}")
    COMPILER_AVAILABLE = False

PORT = 8080
HOST = 'localhost'
MAX_REQUEST_BODY_BYTES = int(os.environ.get('SCRATCHPY_GUI_MAX_BODY_BYTES', str(25 * 1024 * 1024)))
MAX_SB3_BASE64_CHARS = int(os.environ.get('SCRATCHPY_GUI_MAX_SB3_BASE64_CHARS', str(25 * 1024 * 1024)))


def decode_sb3_base64(sb3_base64):
    if len(sb3_base64) > MAX_SB3_BASE64_CHARS:
        raise ValueError('SB3 payload is too large')
    try:
        return base64.b64decode(sb3_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError('Invalid SB3 base64 payload') from exc


def unlink_quietly(path):
    if not path:
        return
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass


class ScratchCompilerHandler(http.server.SimpleHTTPRequestHandler):
    """Custom HTTP handler for the Scratch Compiler GUI."""

    def __init__(self, *args, **kwargs):
        # Set the directory to serve files from
        super().__init__(*args, directory=str(SCRIPT_DIR), **kwargs)

    def do_GET(self):
        """Handle GET requests."""
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        # API endpoints
        if path == '/api/status':
            self.send_json_response({'status': 'ok', 'compiler_available': COMPILER_AVAILABLE})
            return

        # Serve static files
        if path == '/' or path == '':
            self.path = '/index.html'

        return super().do_GET()

    def do_POST(self):
        """Handle POST requests."""
        parsed_path = urlparse(self.path)
        path = parsed_path.path

        # Read request body
        try:
            content_length = int(self.headers.get('Content-Length', 0))
        except ValueError:
            self.send_json_response({'success': False, 'error': 'Invalid Content-Length'}, status=400)
            return

        if content_length > MAX_REQUEST_BODY_BYTES:
            self.send_json_response({'success': False, 'error': 'Request body too large'}, status=413)
            return

        body = self.rfile.read(content_length)

        try:
            data = json.loads(body) if body else {}
        except json.JSONDecodeError:
            self.send_json_response({'success': False, 'error': 'Invalid JSON'}, status=400)
            return

        # Route to appropriate handler
        if path == '/api/compile':
            self.handle_compile(data)
        elif path == '/api/run':
            self.handle_run(data)
        elif path == '/api/decompile':
            self.handle_decompile(data)
        elif path == '/api/roundtrip':
            self.handle_roundtrip(data)
        else:
            self.send_json_response({'success': False, 'error': 'Unknown endpoint'}, status=404)

    def handle_compile(self, data):
        """Compile Python code to SB3."""
        code = data.get('code', '')

        if not code.strip():
            self.send_json_response({'success': False, 'error': 'No code provided'})
            return

        if not COMPILER_AVAILABLE:
            self.send_json_response({
                'success': False,
                'error': 'Compiler not available. Check that compiler modules exist.'
            })
            return

        try:
            # Compile the code
            compiler = SB3Compiler(embed_source=True)
            project = compiler.compile(code)

            # Create output directory if it doesn't exist
            output_dir = PROJECT_DIR / 'dist' / 'compiled'
            output_dir.mkdir(parents=True, exist_ok=True)

            # Save to output folder
            import time
            timestamp = int(time.time() * 1000)
            output_path = output_dir / f'compiled_{timestamp}.sb3'
            compiler.save_sb3(project, str(output_path))

            # Read the SB3 file and encode to base64
            with open(output_path, 'rb') as f:
                sb3_bytes = f.read()
                sb3_base64 = base64.b64encode(sb3_bytes).decode('utf-8')

            # Get compilation info
            variables = []
            block_count = 0
            for target in compiler.targets:
                variables.extend(list(target.variables.values()))
                block_count += len(target.blocks)

            self.send_json_response({
                'success': True,
                'sb3_base64': sb3_base64,
                'variables': [v[0] for v in variables],
                'block_count': block_count,
                'project_json': project
            })

        except SyntaxError as e:
            self.send_json_response({
                'success': False,
                'error': f'Syntax error in Python code: {e}'
            })
        except NotImplementedError as e:
            self.send_json_response({
                'success': False,
                'error': f'Unsupported feature: {e}'
            })
        except Exception as e:
            self.send_json_response({
                'success': False,
                'error': f'Compilation error: {str(e)}'
            })

    def handle_run(self, data):
        """Run an SB3 file."""
        sb3_base64 = data.get('sb3_base64', '')

        if not sb3_base64:
            self.send_json_response({'success': False, 'error': 'No SB3 data provided'})
            return

        tmp_path = None

        try:
            # Decode base64 to bytes
            sb3_bytes = decode_sb3_base64(sb3_base64)
            # Save to temporary file
            with tempfile.NamedTemporaryFile(suffix='.sb3', delete=False) as tmp:
                tmp.write(sb3_bytes)
                tmp_path = tmp.name

            # Check if run_sb3.js exists
            run_script = PROJECT_DIR / 'tools' / 'run_sb3.js'

            if run_script.exists():
                # Try to run with Node.js
                try:
                    result = subprocess.run(
                        ['node', str(run_script), tmp_path],
                        capture_output=True,
                        text=True,
                        timeout=30,
                        cwd=str(PROJECT_DIR)
                    )

                    if result.returncode != 0:
                        self.send_json_response({
                            'success': False,
                            'error': f'Node runner failed with exit code {result.returncode}',
                            'output': result.stdout,
                            'stderr': result.stderr if result.stderr else None,
                            'returncode': result.returncode
                        })
                        return

                    self.send_json_response({
                        'success': True,
                        'output': result.stdout,
                        'stderr': result.stderr if result.stderr else None,
                        'returncode': result.returncode
                    })
                except subprocess.TimeoutExpired:
                    self.send_json_response({
                        'success': False,
                        'error': 'Execution timed out after 30 seconds'
                    })
                except FileNotFoundError:
                    self.send_json_response({
                        'success': False,
                        'error': 'Node.js not found. Install Node.js to run SB3 files.'
                    })
            else:
                self.send_json_response({
                    'success': True,
                    'output': 'SB3 saved successfully. Run script not available - open in TurboWarp to execute.',
                    'note': 'To run SB3 files locally, you need tools/run_sb3.js and scratch-vm installed.'
                })

        except Exception as e:
            self.send_json_response({
                'success': False,
                'error': f'Run error: {str(e)}'
            })
        finally:
            unlink_quietly(tmp_path)

    def handle_decompile(self, data):
        """Decompile SB3 to Python code."""
        sb3_base64 = data.get('sb3_base64', '')

        if not sb3_base64:
            self.send_json_response({'success': False, 'error': 'No SB3 data provided'})
            return

        tmp_path = None

        try:
            import zipfile
            import io

            # Decode base64 to bytes
            sb3_bytes = decode_sb3_base64(sb3_base64)

            # Read project.json from the SB3 (zip) file
            with zipfile.ZipFile(io.BytesIO(sb3_bytes), 'r') as zf:
                project_json = json.loads(zf.read('project.json'))

            # Decompile using full decompiler (prefers embedded source)
            with tempfile.NamedTemporaryFile(suffix='.sb3', delete=False) as tmp:
                tmp.write(sb3_bytes)
                tmp_path = tmp.name

            result = decompile_to_string(tmp_path)
            python_code = result["python_code"] if result["success"] else ""

            self.send_json_response({
                'success': True,
                'python_code': python_code,
                'project_json': project_json
            })

        except Exception as e:
            self.send_json_response({
                'success': False,
                'error': f'Decompilation error: {str(e)}'
            })
        finally:
            unlink_quietly(tmp_path)

    def decompile_project(self, project_json):
        """Simple decompiler: convert SB3 project JSON to Python code."""
        lines = []
        lines.append("# Decompiled from SB3")
        lines.append("")

        # Find the sprite with blocks
        for target in project_json.get('targets', []):
            if target.get('isStage'):
                continue

            blocks = target.get('blocks', {})
            variables = target.get('variables', {})

            # Create variable name mapping
            var_map = {var_id: var_data[0] for var_id, var_data in variables.items()}

            # Find the starting block (when flag clicked)
            start_block_id = None
            for block_id, block in blocks.items():
                if isinstance(block, dict) and block.get('opcode') == 'event_whenflagclicked':
                    start_block_id = block_id
                    break

            if not start_block_id:
                continue

            # Follow the block chain
            current_id = blocks[start_block_id].get('next')

            while current_id:
                block = blocks.get(current_id)
                if not block or not isinstance(block, dict):
                    break

                opcode = block.get('opcode', '')

                if opcode == 'data_setvariableto':
                    # Variable assignment
                    var_field = block.get('fields', {}).get('VARIABLE', [])
                    var_name = var_field[0] if var_field else 'unknown'

                    value_input = block.get('inputs', {}).get('VALUE', [])
                    value = self.decompile_input(value_input, blocks, var_map)

                    lines.append(f"{var_name} = {value}")

                elif opcode == 'looks_say':
                    # Print statement
                    message_input = block.get('inputs', {}).get('MESSAGE', [])
                    message = self.decompile_input(message_input, blocks, var_map)

                    lines.append(f"print({message})")

                current_id = block.get('next')

        return '\n'.join(lines)

    def decompile_input(self, input_data, blocks, var_map):
        """Decompile a block input to Python expression."""
        if not input_data or len(input_data) < 2:
            return '0'

        value = input_data[1]

        # Primitive value [type, value]
        if isinstance(value, list):
            if len(value) >= 2:
                val_type = value[0]
                val_data = value[1]

                # Number
                if val_type == 4:
                    return str(val_data)
                # String
                elif val_type == 10:
                    return f'"{val_data}"'
                # Variable reference [12, name, id]
                elif val_type == 12:
                    return val_data  # Variable name
                # Nested block reference
                else:
                    return str(val_data)
            return str(value)

        # Block reference (string ID)
        if isinstance(value, str) and value in blocks:
            block = blocks[value]
            if isinstance(block, dict):
                opcode = block.get('opcode', '')

                # Operator blocks
                if opcode.startswith('operator_'):
                    left = self.decompile_input(block.get('inputs', {}).get('NUM1', []), blocks, var_map)
                    right = self.decompile_input(block.get('inputs', {}).get('NUM2', []), blocks, var_map)

                    op_map = {
                        'operator_add': '+',
                        'operator_subtract': '-',
                        'operator_multiply': '*',
                        'operator_divide': '/',
                        'operator_mod': '%'
                    }

                    op = op_map.get(opcode, '+')
                    return f"({left} {op} {right})"

        return str(value)

    def handle_roundtrip(self, data):
        """Run a roundtrip test: compile to SB3 then decompile back."""
        code = data.get('code', '')

        if not code.strip():
            self.send_json_response({'success': False, 'error': 'No code provided'})
            return

        if not COMPILER_AVAILABLE:
            self.send_json_response({
                'success': False,
                'error': 'Compiler not available'
            })
            return

        tmp_path = None

        try:
            # Compile
            compiler = SB3Compiler(embed_source=True)
            project = compiler.compile(code)

            # Decompile via SB3 file
            with tempfile.NamedTemporaryFile(suffix='.sb3', delete=False) as tmp:
                compiler.save_sb3(project, tmp.name)
                tmp_path = tmp.name

            result = decompile_to_string(tmp_path)
            decompiled = result["python_code"] if result["success"] else ""

            # Simple comparison (normalize whitespace)
            original_normalized = '\n'.join(
                line.strip() for line in code.strip().split('\n')
                if line.strip() and not line.strip().startswith('#')
            )
            decompiled_normalized = '\n'.join(
                line.strip() for line in decompiled.strip().split('\n')
                if line.strip() and not line.strip().startswith('#')
            )

            self.send_json_response({
                'success': True,
                'original_code': code.strip(),
                'decompiled_code': decompiled,
                'match': original_normalized == decompiled_normalized
            })

        except Exception as e:
            self.send_json_response({
                'success': False,
                'error': f'Roundtrip error: {str(e)}'
            })
        finally:
            unlink_quietly(tmp_path)

    def send_json_response(self, data, status=200):
        """Send a JSON response."""
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        """Custom logging format."""
        print(f"[{self.log_date_time_string()}] {args[0]}")


class ThreadedHTTPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    """Threaded HTTP server for handling concurrent requests."""
    allow_reuse_address = True


def main():
    """Start the server."""
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║           Scratch Compiler GUI Server                         ║
╠══════════════════════════════════════════════════════════════╣
║  Server running at: http://{HOST}:{PORT}                        ║
║  Press Ctrl+C to stop                                         ║
╚══════════════════════════════════════════════════════════════╝
""")

    if COMPILER_AVAILABLE:
        print("[OK] compiler modules loaded successfully")
    else:
        print("[WARN] compiler modules not found - compile feature disabled")

    print(f"[INFO] Serving files from: {SCRIPT_DIR}")
    print(f"[INFO] Project directory: {PROJECT_DIR}")
    print()

    try:
        with ThreadedHTTPServer((HOST, PORT), ScratchCompilerHandler) as httpd:
            print(f"[INFO] Server started on http://{HOST}:{PORT}")
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[INFO] Server stopped.")
    except OSError as e:
        if e.errno == 48:  # Address already in use
            print(f"[ERROR] Port {PORT} is already in use. Try a different port or kill the process using it.")
            print(f"        To find the process: lsof -i :{PORT}")
            print(f"        To kill it: kill -9 <PID>")
        else:
            raise


if __name__ == '__main__':
    main()
