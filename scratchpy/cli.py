"""scratchpy: one command for building, running, testing and inspecting projects.

  scratchpy build game.py [-o game.sb3]      compile (validates the output too)
  scratchpy check game.py                    compile without writing; errors + warnings
  scratchpy run game.py|game.sb3 [--png f]   run headlessly, print say() output and final state
  scratchpy bench game.py [--frames N]       frames/second in TurboWarp and plain Scratch modes
  scratchpy stats game.py [--size]           block counts per function, bloat ratio; --size: project.json bytes by list/opcode/script
  (build/check/run/bench/stats take --pack auto|on|off and --short-locals; see compiler/packing.py)
  scratchpy validate game.sb3                editor-compatibility checks
  scratchpy difftest prog.py ...             compare CPython vs Scratch output
  scratchpy test                             full test suite (unit + differential)
  scratchpy decompile game.sb3 [-o out.py]   SB3 -> Python DSL
  scratchpy texture brick.png [--size 32x32] inspect a texture and preview its color list
  scratchpy preview game.py                  play in the browser (TurboWarp), live FPS
"""

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from compiler.errors import CompileError  # noqa: E402
from compiler.sb3_compiler import SB3Compiler  # noqa: E402


def _copts(args) -> dict:
    """--pack / --short-locals (None = the file's `# scratchpy:` pragma or the default)."""
    return {"pack": getattr(args, "pack", None),
            "short_locals": True if getattr(args, "short_locals", False) else None,
            "drop_shadows": True if getattr(args, "drop_shadows", False) else None}


def _compile(path: Path, embed_source: bool = True, args=None):
    compiler = SB3Compiler(embed_source=embed_source, **(_copts(args) if args else {}))
    project = compiler.compile(path.read_text(encoding="utf-8"), filename=str(path.resolve()))
    return compiler, project


def _print_error(e: CompileError, compiler: SB3Compiler = None):
    print(e.format(compiler.sources if compiler else None), file=sys.stderr)


def _source_lines(compiler: SB3Compiler) -> int:
    total = 0
    for text in compiler.sources.values():
        for line in text.splitlines():
            s = line.strip()
            if s and not s.startswith("#"):
                total += 1
    return total


def cmd_build(args) -> int:
    from .validate import validate_sb3
    src = Path(args.input)
    out = Path(args.output) if args.output else src.with_suffix(".sb3")
    compiler = SB3Compiler(embed_source=not args.no_source, **_copts(args))
    try:
        project = compiler.compile(src.read_text(encoding="utf-8"), filename=str(src.resolve()))
    except CompileError as e:
        _print_error(e, compiler)
        return 1
    compiler.save_sb3(project, str(out))
    st = compiler.stats
    print(f"built {out}  ({st['blocks']} blocks, {st['procedures']} procedures, {st['variables']} variables, "
          f"{st['lists']} lists, {st['data_list_items']} list items, {len(compiler.asset_store.files)} assets)")
    _print_pack(compiler, project)
    for w in compiler.warnings:
        print(f"warning: {w}")
    problems = validate_sb3(str(out))
    if problems:
        print(f"validation found {len(problems)} problem(s):", file=sys.stderr)
        for p in problems[:20]:
            print(f"  {p}", file=sys.stderr)
        return 2
    return 0


def _print_pack(compiler: SB3Compiler, project) -> None:
    rep = compiler.pack_report or {}
    size = len(json.dumps(project, separators=(",", ":")))
    msg = f"project.json {size / 1024:.0f} KB ({size / (5 * 1024 * 1024) * 100:.0f}% of 5 MB)"
    if rep.get("packed"):
        before = sum(p["before"] for p in rep["packed"])
        after = sum(p["after"] for p in rep["packed"])
        msg += f"; packed {len(rep['packed'])} lists {before / 1024:.0f} KB -> {after / 1024:.0f} KB"
    if rep.get("merged"):
        msg += f"; {len(rep['merged'])} duplicate lists merged"
    print(msg)


def cmd_check(args) -> int:
    compiler = SB3Compiler(embed_source=False)
    status = 0
    for f in args.inputs:
        compiler = SB3Compiler(embed_source=False, **_copts(args))
        try:
            compiler.compile(Path(f).read_text(encoding="utf-8"), filename=str(Path(f).resolve()))
            print(f"ok   {f} ({compiler.stats['blocks']} blocks)")
        except CompileError as e:
            _print_error(e, compiler)
            status = 1
        for w in compiler.warnings:
            print(f"warning: {w}")
    return status


def _sb3_for(path: Path, tmpdir: str, args=None) -> Path:
    if path.suffix == ".sb3":
        return path
    compiler, project = _compile(path, embed_source=False, args=args)
    out = Path(tmpdir) / (path.stem + ".sb3")
    compiler.save_sb3(project, str(out))
    return out


def cmd_run(args) -> int:
    from .runner import run_sb3
    with tempfile.TemporaryDirectory() as tmp:
        try:
            sb3 = _sb3_for(Path(args.input), tmp, args)
        except CompileError as e:
            _print_error(e)
            return 1
        result = run_sb3(str(sb3), frames=args.frames, until_idle=not args.full, png=args.png,
                         png_every=args.png_every, keys=args.keys, mouse=args.mouse, answer=args.answer,
                         compiler=not args.interpreter, seed=args.seed)
    if args.json:
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1
    for s in result.get("says", []):
        print(f"[{s['sprite']}] {s['message']}")
    for s in result.get("speech", []):
        print(f"[{s['sprite']}] (speaks, {s.get('voice')}/{s.get('language')}, frame {s['frame']}) {s['text']}")
    state = "finished" if result.get("idle") else "still running"
    print(f"-- {result.get('frames')} frames ({result.get('simulatedMs')} ms simulated, {result.get('wallMs')} ms real), {state}")
    pen = result.get("pen", {})
    if pen.get("lines") or pen.get("points"):
        print(f"-- pen: {pen.get('lines')} lines, {pen.get('points')} dots, {pen.get('clears')} clears"
              + (f" -> {pen['png']}" if pen.get("png") else ""))
    if args.vars:
        for name, t in result.get("targets", {}).items():
            for k, v in t.get("variables", {}).items():
                print(f"   {name}.{k} = {v}")
    for e in result.get("errors", []) + ([result["error"]] if result.get("error") else []):
        print(f"error: {e}", file=sys.stderr)
    return 0 if result.get("ok") else 1


def cmd_bench(args) -> int:
    from .runner import run_sb3
    with tempfile.TemporaryDirectory() as tmp:
        sb3 = _sb3_for(Path(args.input), tmp, args)
        rows = []
        for label, jit in (("TurboWarp (compiled)", True), ("Scratch (interpreted)", False)):
            if not jit and args.turbowarp_only:
                continue
            r = run_sb3(str(sb3), frames=args.frames, until_idle=False, compiler=jit, max_wall_ms=args.max_wall_ms)
            frames = r.get("frames", 0) or 1
            ms = r.get("wallMs", 0)
            rows.append((label, frames, ms, ms / frames, r.get("pen", {}).get("lines", 0) / frames))
    print(f"{'runtime':24s} {'frames':>7s} {'wall ms':>9s} {'ms/frame':>9s} {'pen lines/frame':>16s}")
    for label, frames, ms, per, lines in rows:
        print(f"{label:24s} {frames:7d} {ms:9d} {per:9.2f} {lines:16.0f}")
    print("A frame must take under 33 ms to hold Scratch's 30 fps.")
    return 0


def cmd_stats(args) -> int:
    path = Path(args.input)
    try:
        compiler, project = _compile(path, embed_source=False, args=args)
    except CompileError as e:
        _print_error(e)
        return 1
    if args.size:
        from .size_report import analyze, format_report
        print(format_report(analyze(project), args.top))
        if compiler.pack_report.get("packed"):
            print("\npacked lists (before -> after, bytes):")
            for p in compiler.pack_report["packed"]:
                print(f"  {p['name']:32s}{p['before']:9d} -> {p['after']:8d}  w={p['w']} {p['mode']}")
        return 0
    st = compiler.stats
    lines = _source_lines(compiler)
    print(f"{path.name}: {st['blocks']} blocks from {lines} lines of Python "
          f"({st['blocks'] / max(1, lines):.2f} blocks/line)")
    print(f"  procedures {st['procedures']}  variables {st['variables']}  lists {st['lists']}  "
          f"data list items {st['data_list_items']}")
    print("  blocks per target:")
    for name, n in st["targets"].items():
        print(f"    {name:30s} {n:6d}")
    print("  largest functions/scripts:")
    for unit, n in list(st["units"].items())[: args.top]:
        print(f"    {unit:50s} {n:6d}")
    size = len(json.dumps(project, separators=(",", ":")))
    print(f"  project.json size: {size / 1024:.0f} KB (scratch.mit.edu limit: 5120 KB)")
    return 0


def cmd_validate(args) -> int:
    from .validate import main as validate_main
    return validate_main(args.inputs)


def cmd_difftest(args) -> int:
    from .difftest import main as diff_main
    return diff_main(args.programs)


def cmd_test(args) -> int:
    import unittest
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    result = unittest.TextTestRunner(verbosity=1 if not args.verbose else 2).run(suite)
    return 0 if result.wasSuccessful() else 1


def cmd_decompile(args) -> int:
    from compiler.sb3_decompiler import decompile_file
    out = args.output or str(Path(args.input).with_suffix(".py"))
    result = decompile_file(args.input, out)
    if not result.get("success"):
        print(result.get("error", "decompile failed"), file=sys.stderr)
        return 1
    print(f"wrote {out}")
    return 0


def cmd_texture(args) -> int:
    from compiler.assets import decode_png, image_to_colors
    image = decode_png(Path(args.input).read_bytes())
    if args.size:
        w, h = (int(v) for v in args.size.lower().split("x"))
        image = image.resized(w, h)
    colors = image_to_colors(image)
    unique = len(set(colors))
    print(f"{args.input}: {image.width}x{image.height} = {len(colors)} texels, {unique} distinct colors")
    print(f"  in code:  TEX = texture({args.input!r}{', size=(%d, %d)' % (image.width, image.height) if args.size else ''})")
    print(f"  sample:   color = TEX[v * {image.width} + u]      # 0xRRGGBB int, -1 = transparent")
    if args.preview:
        ramp = " .:-=+*#%@"
        step = max(1, image.width // 64)
        for y in range(0, image.height, step * 2):
            row = ""
            for x in range(0, image.width, step):
                c = colors[y * image.width + x]
                if c < 0:
                    row += " "
                else:
                    lum = ((c >> 16) * 30 + ((c >> 8) & 255) * 59 + (c & 255) * 11) // 100
                    row += ramp[min(9, lum * 10 // 256)]
            print("  |" + row + "|")
    return 0


def cmd_preview(args) -> int:
    from .preview import serve
    serve(Path(args.input), port=args.port, open_browser=not args.no_open)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="scratchpy", description="Python -> Scratch 3 compiler and toolkit")
    sub = p.add_subparsers(dest="command", required=True)

    def size_opts(sp):
        sp.add_argument("--pack", choices=("auto", "on", "off"), default=None,
                        help="pack big constant lists into strings decoded at startup "
                             "(default: the file's '# scratchpy: pack=...' pragma, else auto)")
        sp.add_argument("--short-locals", action="store_true",
                        help="name function locals 'var' instead of 'func.var' (smaller project.json)")
        sp.add_argument("--drop-shadows", action="store_true",
                        help="omit text boxes hidden under reporters (runtime-identical; in the editor a "
                             "dragged-out reporter leaves an empty slot)")

    b = sub.add_parser("build", help="compile a .py file to .sb3")
    b.add_argument("input")
    b.add_argument("-o", "--output")
    b.add_argument("--no-source", action="store_true", help="don't embed the Python source in the project")
    size_opts(b)
    b.set_defaults(func=cmd_build)

    c = sub.add_parser("check", help="compile without writing output")
    c.add_argument("inputs", nargs="+")
    size_opts(c)
    c.set_defaults(func=cmd_check)

    r = sub.add_parser("run", help="run a .py or .sb3 headlessly")
    r.add_argument("input")
    r.add_argument("--frames", type=int, default=600)
    r.add_argument("--full", action="store_true", help="run every frame even after scripts finish")
    r.add_argument("--png", help="write the pen layer to this PNG")
    r.add_argument("--png-every", type=int, default=0)
    r.add_argument("--keys", default="", help='e.g. "10:right:down,40:right:up,50:space:tap"')
    r.add_argument("--mouse", default="", help='e.g. "5:100:-20:down,8:100:-20:up"')
    r.add_argument("--answer", default="")
    r.add_argument("--interpreter", action="store_true", help="plain Scratch interpreter instead of TurboWarp's compiler")
    r.add_argument("--seed", type=int, default=1)
    r.add_argument("--vars", action="store_true", help="print final variable values")
    r.add_argument("--json", action="store_true")
    size_opts(r)
    r.set_defaults(func=cmd_run)

    be = sub.add_parser("bench", help="measure frame time")
    be.add_argument("input")
    be.add_argument("--frames", type=int, default=90)
    be.add_argument("--max-wall-ms", type=int, default=120000)
    be.add_argument("--turbowarp-only", action="store_true")
    size_opts(be)
    be.set_defaults(func=cmd_bench)

    s = sub.add_parser("stats", help="block counts and bloat")
    s.add_argument("input")
    s.add_argument("--top", type=int, default=15)
    s.add_argument("--size", action="store_true", help="where the bytes of project.json go (lists, opcodes, scripts)")
    size_opts(s)
    s.set_defaults(func=cmd_stats)

    v = sub.add_parser("validate", help="check .sb3 files for editor compatibility")
    v.add_argument("inputs", nargs="+")
    v.set_defaults(func=cmd_validate)

    d = sub.add_parser("difftest", help="compare CPython and Scratch output")
    d.add_argument("programs", nargs="+")
    d.set_defaults(func=cmd_difftest)

    t = sub.add_parser("test", help="run the full test suite")
    t.add_argument("-v", "--verbose", action="store_true")
    t.set_defaults(func=cmd_test)

    de = sub.add_parser("decompile", help="convert .sb3 back to Python")
    de.add_argument("input")
    de.add_argument("-o", "--output")
    de.set_defaults(func=cmd_decompile)

    pv = sub.add_parser("preview", help="play in a browser with TurboWarp (rebuilds on refresh)")
    pv.add_argument("input")
    pv.add_argument("--port", type=int, default=8765)
    pv.add_argument("--no-open", action="store_true")
    pv.set_defaults(func=cmd_preview)

    tx = sub.add_parser("texture", help="inspect a PNG texture")
    tx.add_argument("input")
    tx.add_argument("--size", help="resize, e.g. 32x32")
    tx.add_argument("--preview", action="store_true")
    tx.set_defaults(func=cmd_texture)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args) or 0
    except CompileError as e:
        _print_error(e)
        return 1
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except Exception as e:  # runtime missing etc.
        from .runner import RuntimeUnavailable
        if isinstance(e, RuntimeUnavailable):
            print(f"error: {e}", file=sys.stderr)
            return 1
        raise


if __name__ == "__main__":
    sys.exit(main())
