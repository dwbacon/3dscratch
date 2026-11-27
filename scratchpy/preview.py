"""`scratchpy preview game.py`: play a project in a real browser with TurboWarp.

Starts a local HTTP server. Every page load recompiles the .py, so the loop is
edit -> refresh. The page shows live FPS and frame time (window.__scratchpy
holds the numbers for automated checks).
"""

import http.server
import json
import socketserver
import sys
import threading
import webbrowser
from pathlib import Path

import importlib


def _fresh_compiler():
    """Reload the compiler package so edits to the compiler itself show up on refresh."""
    import compiler.errors, compiler.assets, compiler.consteval, compiler.lowering, compiler.sb3_compiler
    for mod in (compiler.errors, compiler.assets, compiler.consteval, compiler.lowering, compiler.sb3_compiler):
        importlib.reload(mod)
    return compiler.sb3_compiler.SB3Compiler, compiler.errors.CompileError

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>scratchpy preview</title>
<style>
  :root { color-scheme: dark; }
  body { margin: 0; background: #0f1115; color: #d8dee9; font: 14px/1.4 system-ui, sans-serif;
         display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 16px; }
  #stage { width: min(960px, 100%); aspect-ratio: 4 / 3; background: #000; border-radius: 6px; overflow: hidden; }
  #bar { display: flex; gap: 16px; align-items: center; flex-wrap: wrap; justify-content: center; }
  .stat { font-variant-numeric: tabular-nums; background: #1b1f27; padding: 4px 10px; border-radius: 4px; }
  button { background: #2e7d32; color: white; border: 0; border-radius: 4px; padding: 6px 14px; font: inherit; cursor: pointer; }
  button.stop { background: #b71c1c; }
  #err { color: #ff6b6b; white-space: pre-wrap; font-family: ui-monospace, monospace; max-width: 960px; }
  label { display: flex; gap: 6px; align-items: center; }
</style>
<script src="https://cdn.jsdelivr.net/npm/@turbowarp/scaffolding@0.4.0/dist/scaffolding-min.js"></script>
</head>
<body>
<div id="bar">
  <strong>__TITLE__</strong>
  <button id="stop" class="stop">Stop</button>
  <label><input type="checkbox" id="sixty"> 60 fps mode</label>
  <span class="stat" id="fps">-- fps</span>
  <span class="stat" id="ms">-- ms/frame</span>
  <span class="stat" id="blocks">__BLOCKS__ blocks</span>
  <button id="restart">Restart game</button>
  <button id="update" style="display:none;background:#b8860b">Update available - click to load</button>
  <label><input type="checkbox" id="auto"> auto reload</label>
</div>
<div id="stage"></div>
<div id="err"></div>
<script>
const stats = window.__scratchpy = {fps: 0, msPerFrame: 0, frames: 0, ready: false, error: null};
(async () => {
  try {
    const Cls = window.Scaffolding.Scaffolding || window.Scaffolding;
    const s = new Cls();
    s.width = 480; s.height = 360; s.resizeMode = 'preserve-ratio';
    s.setup();
    s.appendTo(document.getElementById('stage'));
    const vm = s.vm;
    window.__vm = vm;
    // crisp pen at the display's real resolution instead of an upscaled 480x360 layer
    try { (s.renderer || vm.renderer).setUseHighQualityRender(true); } catch (e) {}   // for debugging from the console: __vm.runtime.targets ...
    vm.setCompilerOptions({enabled: true, warpTimer: false});
    const res = await fetch('project.sb3');
    if (!res.ok) throw new Error(await res.text());
    await s.loadProject(await res.arrayBuffer());
    let stepStart = 0, work = 0, count = 0, last = performance.now();
    vm.runtime.on('BEFORE_EXECUTE', () => { stepStart = performance.now(); });
    vm.runtime.on('AFTER_EXECUTE', () => {
      work += performance.now() - stepStart; count++; stats.frames++;
      const now = performance.now();
      if (now - last >= 1000) {
        stats.fps = Math.round(count * 1000 / (now - last));
        stats.msPerFrame = +(work / count).toFixed(2);
        document.getElementById('fps').textContent = stats.fps + ' fps';
        document.getElementById('ms').textContent = stats.msPerFrame + ' ms/frame (scripts)';
        count = 0; work = 0; last = now;
      }
    });
    document.getElementById('stop').onclick = () => s.stopAll();
    document.getElementById('sixty').onchange = e => vm.setFramerate(e.target.checked ? 60 : 30);
    s.start();
    s.greenFlag();
    stats.ready = true;
    // updates: show a badge when sources change; reload only when the player wants
    // (or automatically if "auto reload" is ticked). A reload always restarts the game.
    let version = await (await fetch('version')).text();
    const badge = document.getElementById('update');
    const auto = document.getElementById('auto');
    auto.checked = localStorage.getItem('scratchpy_auto') === '1';
    auto.onchange = () => { try { localStorage.setItem('scratchpy_auto', auto.checked ? '1' : '0'); } catch (e) {} };
    badge.onclick = () => location.reload();
    setInterval(async () => {
      try {
        const v = await (await fetch('version')).text();
        if (v !== version) {
          if (auto.checked) { location.reload(); return; }
          badge.style.display = 'inline-block';
        }
      } catch (e) {}
    }, 2000);
    document.getElementById('restart').onclick = () => { s.stopAll(); s.greenFlag(); };
  } catch (e) {
    stats.error = String(e && e.message || e);
    document.getElementById('err').textContent = stats.error;
  }
})();
</script>
</body>
</html>
"""


def _source_version(source: Path) -> float:
    """Newest modification time of anything that affects the build."""
    newest = 0.0
    roots = [source.parent, Path(__file__).resolve().parent.parent / "compiler"]
    for root in roots:
        for p in root.rglob("*"):
            if p.suffix.lower() in (".py", ".png", ".svg", ".wav", ".mp3") and "dev" not in p.parts:
                try:
                    newest = max(newest, p.stat().st_mtime)
                except OSError:
                    pass
    return newest


LAST_GOOD = {}


def serve(source: Path, port: int = 8765, open_browser: bool = True) -> None:
    source = source.resolve()

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code: int, body: bytes, ctype: str):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                SB3Compiler, CompileError = _fresh_compiler()
                blocks = "?"
                try:
                    c = SB3Compiler(embed_source=False)
                    c.compile(source.read_text(encoding="utf-8"), filename=str(source))
                    blocks = str(c.stats["blocks"])
                except CompileError:
                    pass
                page = PAGE.replace("__TITLE__", source.name).replace("__BLOCKS__", blocks)
                self._send(200, page.encode(), "text/html; charset=utf-8")
            elif path == "/version":
                self._send(200, str(_source_version(source)).encode(), "text/plain")
            elif path == "/project.sb3":
                SB3Compiler, CompileError = _fresh_compiler()
                compiler = SB3Compiler(embed_source=True)
                try:
                    project = compiler.compile(source.read_text(encoding="utf-8"), filename=str(source))
                except Exception as e:
                    # mid-edit breakage: keep playing the last build that worked
                    msg = e.format(compiler.sources) if isinstance(e, CompileError) else repr(e)
                    cache = source.parent / ".preview_last_good.sb3"
                    if not LAST_GOOD.get("sb3") and cache.exists():
                        LAST_GOOD["sb3"] = cache.read_bytes()
                    if LAST_GOOD.get("sb3"):
                        print("build failed, serving last good build:\n" + msg)
                        self._send(200, LAST_GOOD["sb3"], "application/octet-stream")
                    else:
                        self._send(500, msg.encode(), "text/plain; charset=utf-8")
                    return
                import io
                import zipfile
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                    zf.writestr("project.json", json.dumps(project, separators=(",", ":")))
                    for name, content in compiler.asset_store.files.items():
                        zf.writestr(name, content)
                LAST_GOOD["sb3"] = buf.getvalue()
                try:
                    (source.parent / ".preview_last_good.sb3").write_bytes(buf.getvalue())
                except OSError:
                    pass
                self._send(200, buf.getvalue(), "application/octet-stream")
            else:
                self._send(404, b"not found", "text/plain")

    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("127.0.0.1", port), Handler) as httpd:
        url = f"http://127.0.0.1:{port}/"
        print(f"previewing {source.name} at {url}  (refresh the page after editing; Ctrl+C to stop)")
        if open_browser:
            threading.Timer(0.5, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    serve(Path(sys.argv[1]))
