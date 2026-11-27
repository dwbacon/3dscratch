"""Lossless packing of big constant lists, plus a chunked startup decoder.

Large constant lists (textures, model tables, light bakes) dominate project.json.
This pass stores them as compact strings and emits a decoder that refills the
real lists at startup, a few milliseconds per frame, so the game can draw a
loading screen meanwhile. The decoded lists are bit-identical to the unpacked
ones (same values, same JSON types), see tests/test_packing.py.

Format (one job per packed list)
--------------------------------
Each list becomes a string over ALPHABET: 66 characters (digits, lowercase letters
and 30 ASCII symbols; Scratch string comparison is case-insensitive, so `item #
of` can't tell "a" from "A", and `"` and `\\` would need JSON escapes). Tokens are
fixed-width codes of `w` characters in base 66:

    code <  K        run:   append the current value code+2 more times
    code == K        match (only for "+lz" jobs): two varints follow, distance d
                     and length n; append n items copied from d items back
                     (overlap allowed), like LZ77; varint digits 0..32 end a
                     number, 33..65 mean "more digits follow" (base 33)
    code >  K (+lz)  value: direct mode   v = code + B          (int lists)
    code >= K        value: palette mode  v = _pk_P[code + B]   (anything else; the
                                          palette holds the exact original items,
                                          most frequent first)

w, K, B, the mode and lz are chosen per list to minimise bytes (headers live in
_pk_H, 5 numbers per job; strings in _pk_D; shared palette _pk_P; alphabet _pk_A).
A list is packed only when that saves more than PACK_MIN_SAVING bytes (a job's
decoder blocks cost about 1 KB, 2 KB with matches).

Runtime API (stage variables, readable from every sprite)
---------------------------------------------------------
    load_done      0 while decoding, 1 when every packed list is filled
    load_progress  0..1, fraction of packed data decoded so far

The decoder is a green-flag script on the stage that runs ~8 ms of decoding per
frame (wall clock via `days since 2000`, since `timer` only advances between
frames) and yields (about 13 frames for LAST STOP's ~300 KB of packed data in
TurboWarp), so other scripts keep running. Sprites whose code reads
`load_done` are trusted to wait for it (`while load_done == 0: draw_loading()`);
every other green-flag script that reads a packed list is gated automatically
with `wait until load_done = 1`. Decoding happens once: after a full decode
`_pk_ready` stays 1 and later green flags skip it.
"""

import ast
import json
import textwrap
from collections import Counter
from typing import Any, Dict, List, Optional, Set, Tuple

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyz!#$%&'()*+,-./:;<=>?@[]^_`{|}~"
BASE = len(ALPHABET)  # 66
PACK_MIN_SAVING = 2048          # bytes a list must save to be packed
AUTO_MIN_TOTAL_SAVING = 64 * 1024  # "auto" mode packs only when the whole project saves this much
DECODE_BUDGET_MS = 8
LOAD_NAMES = ("load_done", "load_progress")


def _size(obj: Any) -> int:
    return len(json.dumps(obj, separators=(",", ":")))


def _key(v: Any) -> Tuple[str, Any]:
    return (type(v).__name__, v)


LZ_JOB_OVERHEAD = 900          # bytes of extra decoder blocks for a job that uses matches
VAR_BASE = 33                  # varint digits: 0..32 final, 33..65 "more follows"


def _varint(x: int) -> str:
    digits = []
    while True:
        x, r = divmod(x, VAR_BASE)
        digits.append(r)
        if x == 0:
            break
    digits.reverse()
    return "".join(ALPHABET[d + VAR_BASE] for d in digits[:-1]) + ALPHABET[digits[-1]]


def _vlen(x: int) -> int:
    n = 1
    while x >= VAR_BASE:
        x //= VAR_BASE
        n += 1
    return n


def _code_text(c: int, w: int) -> str:
    s = []
    for _ in range(w):
        c, r = divmod(c, BASE)
        s.append(ALPHABET[r])
    return "".join(reversed(s))


def _encode(items: List[Any], w: int, k: int, index_of, lz: bool) -> str:
    """Token stream: runs (code < k), a match (code == k, then varint distance and
    length; only when lz), values (code >= k + lz)."""
    keys = [_key(v) for v in items]
    n = len(keys)
    vbase = k + (1 if lz else 0)
    out: List[str] = []
    cur = None
    table: Dict[Tuple, List[int]] = {}

    def index(j: int):
        if lz and j + 3 <= n:
            table.setdefault((keys[j], keys[j + 1], keys[j + 2]), []).append(j)

    def run_codes(r: int, value_code: int, have_cur: bool) -> List[int]:
        codes = []
        rest = r
        if not have_cur:
            codes.append(value_code)
            rest -= 1
        while rest > 0:
            if rest == 1 or k == 0:
                codes.append(value_code)
                rest -= 1
            else:
                c = min(rest, k + 1)
                codes.append(c - 2)
                rest -= c
        return codes

    def plain_cost(i: int, e: int, cur_key) -> int:
        cost = 0
        while i < e:
            j = i + 1
            while j < e and keys[j] == keys[i]:
                j += 1
            r = j - i
            have = cur_key == keys[i]
            codes = (0 if have else 1) + ((r - (0 if have else 1)) + k) // (k + 1) if k else r
            cost += codes * w
            cur_key = keys[i]
            i = j
        return cost

    i = 0
    while i < n:
        if lz and i + 3 <= n:
            best, dist = 0, 0
            for j in reversed(table.get((keys[i], keys[i + 1], keys[i + 2]), [])[-24:]):
                length = 3
                while i + length < n and keys[j + length] == keys[i + length] and length < 65536:
                    length += 1
                if length > best:
                    best, dist = length, i - j
            if best >= 3:
                mcost = w + _vlen(dist) + _vlen(best)
                if mcost < plain_cost(i, i + best, cur):
                    out.append(_code_text(k, w) + _varint(dist) + _varint(best))
                    for t in range(i, i + best):
                        index(t)
                    i += best
                    cur = keys[i - 1]
                    continue
        j = i + 1
        while j < n and keys[j] == keys[i]:
            j += 1
        for c in run_codes(j - i, vbase + index_of(items[i]), cur == keys[i]):
            out.append(_code_text(c, w))
        for t in range(i, j):
            index(t)
        cur = keys[i]
        i = j
    return "".join(out)


def _candidates(items: List[Any]):
    if all(type(v) is int and abs(v) < 2 ** 52 for v in items):
        lo, hi = min(items), max(items)
        span = hi - lo + 1
        w = 1
        while BASE ** w < span + 1:
            w += 1
        if w <= 6:
            yield w, span, 0, [], (lambda v, lo=lo: v - lo), lo
    counts = Counter(_key(v) for v in items)
    order = [kv for kv, _n in counts.most_common()]
    pos = {kv: i for i, kv in enumerate(order)}
    palette = [kv[1] for kv in order]
    w = 1
    while BASE ** w < len(palette) + 1:
        w += 1
    if w <= 6:
        yield w, len(palette), 1, palette, (lambda v: pos[_key(v)]), 1


def encode_list(items: List[Any], allow_lz: bool = True) -> Optional[Dict[str, Any]]:
    """Best packing of `items`, or None when nothing can be packed.

    Returns {"text", "w", "k", "b", "mode": 0 direct | 1 palette, "lz", "palette",
    "cost"}; `b` for palette mode is relative to the start of this list's palette
    (the caller adds the palette offset). `cost` includes the palette and, for lz,
    the extra decoder blocks."""
    if not items:
        return None
    cands = []
    for w, span, mode, palette, index_of, base in _candidates(items):
        for lz in ((False, True) if allow_lz else (False,)):
            k = BASE ** w - span - (1 if lz else 0)
            text = _encode(items, w, k, index_of, lz)
            vbase = k + (1 if lz else 0)
            cands.append({"text": text, "w": w, "k": k, "b": base - vbase, "mode": mode, "lz": int(lz),
                          "palette": palette,
                          "cost": len(text) + (_size(palette) if mode else 0) + (LZ_JOB_OVERHEAD if lz else 0)})
    return min(cands, key=lambda c: c["cost"]) if cands else None


def decode_text(text: str, w: int, k: int, b: int, mode: int, palette: List[Any], lz: int = 0) -> List[Any]:
    """Python model of the Scratch decoder (palette is the shared 1-based _pk_P)."""
    out: List[Any] = []
    v = None
    p = 0

    def varint():
        nonlocal p
        e = 0
        while True:
            d = ALPHABET.index(text[p])
            p += 1
            if d >= VAR_BASE:
                e = e * VAR_BASE + d - VAR_BASE
            else:
                return e * VAR_BASE + d

    while p < len(text):
        c = 0
        for _ in range(w):
            c = c * BASE + ALPHABET.index(text[p])
            p += 1
        if c < k:
            out.extend([v] * (c + 2))
        elif lz and c == k:
            d = varint()
            n = varint()
            for _ in range(n):
                out.append(out[len(out) - d])
            v = out[-1]
        else:
            v = palette[c + b - 1] if mode == 1 else c + b
            out.append(v)
    return out


# ---------------------------------------------------------------------------
# Decoder source (Scratch-shaped Python compiled by the normal backend)
# ---------------------------------------------------------------------------

_NEXT_SRC = """
def _pk_next():
    if _pk_p > _pk_n:
        _pk_go = 0
        _pk_q += _pk_n
        _pk_j += 1
        if _pk_j > {njobs}:
            _pk_s = ""
            _pk_ready = 1
            load_progress = 1
            load_done = 1
        else:
            _pk_s = list_item(_pk_D, _pk_j)
            _pk_w = list_item(_pk_H, _pk_j * 5 - 4)
            _pk_k = list_item(_pk_H, _pk_j * 5 - 3)
            _pk_b = list_item(_pk_H, _pk_j * 5 - 2)
            _pk_m = list_item(_pk_H, _pk_j * 5 - 1)
            _pk_z = list_item(_pk_H, _pk_j * 5)
            _pk_p = 1
            _pk_n = len(_pk_s)
    else:
        if _pk_i > 31:
            _pk_i = 0
            if (days_since_2000() - _pk_t) * 86400000 > {budget}:
                _pk_x = 1
        if _pk_x == 1:
            _pk_go = 0
        else:
            _pk_i += 1
            _pk_cd = 0
            for _pk_r in range(_pk_w):
                _pk_cd = _pk_cd * {base} + list_item_index(_pk_A, letter_of(_pk_p, _pk_s)) - 1
                _pk_p += 1
            _pk_d = 0
            if _pk_cd < _pk_k:
                _pk_c = _pk_cd + 2
            elif _pk_z == 1 and _pk_cd == _pk_k:
                _pk_var()
                _pk_d = _pk_e
                _pk_var()
                _pk_c = _pk_e
            else:
                _pk_c = 1
                if _pk_m == 1:
                    _pk_v = list_item(_pk_P, _pk_cd + _pk_b)
                else:
                    _pk_v = _pk_cd + _pk_b
            _pk_go = 1
"""


_VAR_SRC = """
def _pk_var():
    _pk_e = 0
    _pk_g = 1
    while _pk_g == 1:
        _pk_cd = list_item_index(_pk_A, letter_of(_pk_p, _pk_s)) - 1
        _pk_p += 1
        if _pk_cd > {last}:
            _pk_e = _pk_e * {vb} + _pk_cd - {vb}
        else:
            _pk_e = _pk_e * {vb} + _pk_cd
            _pk_g = 0
"""


def _step_src(names: List[str], total: int, lz_flags: List[int]) -> str:
    jobs = []
    for i, (name, lz) in enumerate(zip(names, lz_flags), 1):
        if lz:
            jobs.append(textwrap.indent(textwrap.dedent(f"""
                if _pk_j == {i}:
                    _pk_next()
                    while _pk_go == 1:
                        if _pk_d > 0:
                            for _pk_r in range(_pk_c):
                                {name}.append({name}[len({name}) - _pk_d])
                            _pk_v = {name}[len({name}) - 1]
                        else:
                            for _pk_r in range(_pk_c):
                                {name}.append(_pk_v)
                        _pk_next()
            """), "    "))
            continue
        jobs.append(textwrap.indent(textwrap.dedent(f"""
            if _pk_j == {i}:
                _pk_next()
                while _pk_go == 1:
                    for _pk_r in range(_pk_c):
                        {name}.append(_pk_v)
                    _pk_next()
        """), "    "))
    return ("def _pk_step():\n    _pk_t = days_since_2000()\n    _pk_x = 0\n    _pk_i = 0\n"
            + "".join(jobs) + f"    if load_done == 0:\n        load_progress = (_pk_q + _pk_p - 1) / {max(1, total)}\n")


def _flag_src(names: List[str]) -> str:
    clears = "".join(f"    {n}.clear()\n" for n in names)
    return ("if _pk_ready == 1:\n    load_progress = 1\n    load_done = 1\nelse:\n"
            "    load_done = 0\n    load_progress = 0\n" + clears +
            "    _pk_j = 0\n    _pk_p = 1\n    _pk_n = 0\n    _pk_q = 0\n    _pk_i = 0\n    _pk_x = 0\n"
            "    _pk_next()\n    while load_done == 0:\n        _pk_step()\n")


# ---------------------------------------------------------------------------
# The pass
# ---------------------------------------------------------------------------

def immutable_stage_lists(compiler) -> Dict[str, str]:
    """name -> list id for stage lists whose contents never change at runtime."""
    out = {}
    for lid, (name, items) in compiler.stage.lists.items():
        if not items or name in compiler.mutated_lists or name.startswith("_pk_"):
            continue
        if name in compiler.const_lists or name in compiler.data_list_names or name.endswith(".init"):
            out[name] = lid
    return out


def _remap_lists(compiler, remap: Dict[str, Tuple[str, str]]):
    """Point every LIST field / list reporter at another list (by id)."""
    if not remap:
        return
    for t in compiler.targets:
        for b in t.blocks.values():
            f = b.fields.get("LIST")
            if f and f[1] in remap:
                b.fields["LIST"] = list(remap[f[1]])
            for k, spec in b.inputs.items():
                for i, x in enumerate(spec):
                    if i and isinstance(x, list) and len(x) == 3 and x[0] == 13 and x[2] in remap:
                        name, lid = remap[x[2]]
                        spec[i] = [13, name, lid]


def dedupe_lists(compiler) -> List[Tuple[str, str]]:
    """Identical immutable stage lists share one copy. Returns (dropped, kept) names."""
    seen: Dict[str, Tuple[str, str]] = {}
    remap: Dict[str, Tuple[str, str]] = {}
    merged = []
    for name, lid in sorted(immutable_stage_lists(compiler).items()):
        items = compiler.stage.lists[lid][1]
        key = json.dumps(items, separators=(",", ":"))
        if len(key) < 64:
            continue
        if key in seen:
            remap[lid] = seen[key]
            merged.append((name, seen[key][0]))
        else:
            seen[key] = (name, lid)
    _remap_lists(compiler, remap)
    for lid in remap:
        del compiler.stage.lists[lid]
    return merged


def _reads_lists(target, list_ids: Set[str]) -> bool:
    for b in target.blocks.values():
        f = b.fields.get("LIST")
        if f and f[1] in list_ids:
            return True
        for spec in b.inputs.values():
            for x in spec[1:]:
                if isinstance(x, list) and len(x) == 3 and x[0] == 13 and x[2] in list_ids:
                    return True
    return False


def _reads_var(target, var_id: str) -> bool:
    for b in target.blocks.values():
        f = b.fields.get("VARIABLE")
        if f and f[1] == var_id:
            return True
        for spec in b.inputs.values():
            for x in spec[1:]:
                if isinstance(x, list) and len(x) == 3 and x[0] == 12 and x[2] == var_id:
                    return True
    return False


def plan_packing(compiler, mode: str) -> List[Tuple[str, str, Dict[str, Any]]]:
    jobs = []
    for name, lid in sorted(immutable_stage_lists(compiler).items(), key=lambda kv: kv[0]):
        items = compiler.stage.lists[lid][1]
        enc = encode_list(items)
        if enc is None:
            continue
        overhead = 64 + 2 * len(name)
        if _size(items) - enc["cost"] - overhead < PACK_MIN_SAVING:
            continue
        jobs.append((name, lid, enc))
    if mode == "auto":
        saving = sum(_size(compiler.stage.lists[lid][1]) - enc["cost"] - 1000 for _n, lid, enc in jobs)
        if saving < AUTO_MIN_TOTAL_SAVING:
            return []
    return jobs


def pack_lists(compiler, mode: str = "auto") -> Dict[str, Any]:
    """Run after every target is emitted, before build_project."""
    report: Dict[str, Any] = {"mode": mode, "merged": [], "packed": []}
    if mode == "off":
        return report
    report["merged"] = dedupe_lists(compiler)
    jobs = plan_packing(compiler, mode)
    stage = compiler.stage
    if not jobs:
        return report

    # data lists: alphabet, headers, strings, shared palette
    palette: List[Any] = []
    headers: List[Any] = []
    texts: List[str] = []
    for name, lid, enc in jobs:
        b = enc["b"]
        if enc["mode"] == 1:
            b += len(palette)
            palette.extend(enc["palette"])
        headers += [enc["w"], enc["k"], b, enc["mode"], enc["lz"]]
        texts.append(enc["text"])
        report["packed"].append({"name": name, "items": len(stage.lists[lid][1]),
                                 "before": _size(stage.lists[lid][1]), "after": enc["cost"],
                                 "w": enc["w"], "mode": ("palette" if enc["mode"] else "direct") + ("+lz" if enc["lz"] else "")})
        stage.lists[lid][1] = []
    total = sum(len(t) for t in texts)
    prev_target, prev_procs = compiler.current_target, compiler.current_procs
    compiler.current_target = stage
    compiler.resolve_list_id("_pk_A", list(ALPHABET))
    compiler.resolve_list_id("_pk_H", headers)
    compiler.resolve_list_id("_pk_D", texts)
    compiler.resolve_list_id("_pk_P", palette)
    for n in LOAD_NAMES + ("_pk_ready",):
        compiler.resolve_variable_id(n, 0)

    names = [name for name, _l, _e in jobs]
    # the decoder may write these lists; hide their constant status while compiling it
    saved_consts = {n: compiler.const_lists.pop(n) for n in names if n in compiler.const_lists}
    py_names = {n: f"_pk_L{i}" for i, n in enumerate(names)}
    try:
        from .lowering import ProcInfo, Renamer
        lz_flags = [enc["lz"] for _n, _l, enc in jobs]
        src = _NEXT_SRC.format(njobs=len(jobs), budget=DECODE_BUDGET_MS, base=BASE) + "\n" + \
            _VAR_SRC.format(last=VAR_BASE - 1, vb=VAR_BASE) + "\n" + \
            _step_src([py_names[n] for n in names], total, lz_flags)
        tree = ast.parse(src)
        flag_tree = ast.parse(_flag_src([py_names[n] for n in names]))
        # real list names (may contain dots) and the run counter
        back = {v: k for k, v in py_names.items()}
        tree = Renamer(back).visit(tree)
        flag_tree = Renamer(back).visit(flag_tree)
        procs = {}
        for fn in tree.body:
            info = ProcInfo(fn)
            info.warp = True
            info.lowered = fn.body
            procs[fn.name] = info
        compiler.current_procs = procs
        for n in ("_pk_s",):
            compiler.string_names.add(n)
        for info in procs.values():
            compiler.compile_proc_definition(info)
        hat_id, hat = compiler.new_block("event_whenflagclicked", parent=None, top_level=True)
        body_id = compiler.compile_body(flag_tree.body, hat_id)
        hat.next = body_id
        stage.blocks[body_id].parent = hat_id
    finally:
        compiler.const_lists.update(saved_consts)
        compiler.current_target, compiler.current_procs = prev_target, prev_procs

    # gate green-flag scripts that read packed lists but don't watch load_done
    done_id = compiler.global_variables["load_done"]
    packed_ids = {lid for _n, lid, _e in jobs}
    for t in compiler.targets:
        if _reads_var(t, done_id) or not _reads_lists(t, packed_ids):
            continue
        compiler.current_target = t
        for hid, hb in list(t.blocks.items()):
            if hb.opcode != "event_whenflagclicked" or hid == hat_id:
                continue
            wid, wb = compiler.new_block("control_wait_until", parent=hid)
            eid, eb = compiler.new_block("operator_equals", parent=wid)
            eb.inputs["OPERAND1"] = [3, [12, "load_done", done_id], [10, ""]]
            eb.inputs["OPERAND2"] = [1, [10, "1"]]
            wb.inputs["CONDITION"] = [2, eid]
            wb.next = hb.next
            if hb.next:
                t.blocks[hb.next].parent = wid
            hb.next = wid
        report.setdefault("gated", []).append(t.name)
    compiler.current_target = prev_target
    compiler.layout(stage)
    report["chars"] = total
    return report


def finalize_load_vars(compiler, packed: bool):
    """load_done/load_progress start at 1 when nothing needs decoding."""
    for n in LOAD_NAMES:
        vid = compiler.global_variables.get(n)
        if vid and vid in compiler.stage.variables:
            compiler.stage.variables[vid][1] = 0 if packed else 1


# ---------------------------------------------------------------------------
# Short local variable names (opt-in)
# ---------------------------------------------------------------------------

def short_local_names(compiler) -> int:
    """Rename function locals `func.var` to `var` (or `var2`, `var3`... when that
    name is taken in the sprite or on the stage). Variables are looked up by id,
    so behaviour is unchanged; only the names shown in the editor get shorter.
    Returns the number of bytes saved in block references (approximate)."""
    stage_names = {v[0] for v in compiler.stage.variables.values()} | {v[0] for v in compiler.stage.lists.values()}
    saved = 0
    for t in compiler.targets:
        if t.is_stage:
            continue
        taken = set(stage_names) | {v[0] for v in t.variables.values()} | {v[0] for v in t.lists.values()}
        renames: Dict[str, str] = {}
        for vid, (name, _val) in sorted(t.variables.items(), key=lambda kv: kv[1][0]):
            if "." not in name or name.startswith("_"):
                continue
            base = name.rsplit(".", 1)[1] or "v"
            new = base
            k = 2
            while new in taken:
                new = f"{base}{k}"
                k += 1
            taken.add(new)
            renames[vid] = new
        if not renames:
            continue
        for vid, new in renames.items():
            t.variables[vid][0] = new
        for b in t.blocks.values():
            f = b.fields.get("VARIABLE")
            if f and f[1] in renames:
                saved += len(f[0]) - len(renames[f[1]])
                b.fields["VARIABLE"] = [renames[f[1]], f[1]]
            for spec in b.inputs.values():
                for i, x in enumerate(spec):
                    if i and isinstance(x, list) and len(x) == 3 and x[0] == 12 and x[2] in renames:
                        saved += len(x[1]) - len(renames[x[2]])
                        spec[i] = [12, renames[x[2]], x[2]]
    return saved


def read_pragma(source: str) -> Dict[str, Any]:
    """`# scratchpy: pack=on short-locals` (any line of the main file)."""
    opts: Dict[str, Any] = {}
    for line in source.splitlines():
        s = line.strip()
        if not s.startswith("#"):
            continue
        body = s[1:].strip()
        if not body.lower().startswith("scratchpy:"):
            continue
        for tok in body.split(":", 1)[1].split():
            if tok.startswith("pack=") and tok[5:] in ("auto", "on", "off"):
                opts["pack"] = tok[5:]
            elif tok in ("short-locals", "short_locals"):
                opts["short_locals"] = True
            elif tok in ("no-short-locals", "no_short_locals"):
                opts["short_locals"] = False
            elif tok in ("drop-shadows", "drop_shadows"):
                opts["drop_shadows"] = True
            elif tok == "compact":  # everything lossless for the game
                opts.setdefault("pack", "on")
                opts.setdefault("short_locals", True)
                opts.setdefault("drop_shadows", True)
    return opts


# ---------------------------------------------------------------------------
# Final JSON passes
# ---------------------------------------------------------------------------

# TurboWarp's id alphabet (tw-compress-sb3.js): no digits (integer-like keys are
# reordered by JavaScript), nothing that needs escaping in JSON or XML.
_SOUP = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ!#%()*+,-./:;=?@[]^_`{|}~"


def _soup_id(i: int) -> str:
    s = ""
    while i >= 0:
        s = _SOUP[i % len(_SOUP)] + s
        i = i // len(_SOUP) - 1
    return s


def compress_block_ids(project: Dict[str, Any]) -> None:
    """Renumber block and comment ids project-wide, most-referenced first, the way
    TurboWarp's "compress" does when it saves a project. Variable, list and
    broadcast ids are kept (and never reused)."""
    refs: Counter = Counter()
    skip = {"of"}
    for t in project["targets"]:
        skip |= set(t.get("variables", {})) | set(t.get("lists", {})) | set(t.get("broadcasts", {}))
        for bid, b in t["blocks"].items():
            refs[bid] += 1
            if isinstance(b, list):
                continue
            for k in ("parent", "next", "comment"):
                if b.get(k):
                    refs[b[k]] += 1
            for spec in b.get("inputs", {}).values():
                for x in spec[1:]:
                    if isinstance(x, str):
                        refs[x] += 1
        for cid, c in t.get("comments", {}).items():
            refs[cid] += 1
            if c.get("blockId"):
                refs[c["blockId"]] += 1
    new: Dict[str, str] = {}
    i = 0
    for old, _n in sorted(refs.items(), key=lambda kv: -kv[1]):
        nid = _soup_id(i)
        while nid in skip:
            i += 1
            nid = _soup_id(i)
        new[old] = nid
        i += 1
    for t in project["targets"]:
        blocks = {}
        for bid, b in t["blocks"].items():
            blocks[new.get(bid, bid)] = b
            if isinstance(b, list):
                continue
            for k in ("parent", "next", "comment"):
                if b.get(k):
                    b[k] = new.get(b[k], b[k])
            inputs = b.get("inputs")
            if inputs:
                b["inputs"] = {k: [new.get(x, x) if (j and isinstance(x, str)) else x for j, x in enumerate(spec)]
                               for k, spec in inputs.items()}
        t["blocks"] = blocks
        comments = {}
        for cid, c in t.get("comments", {}).items():
            if c.get("blockId"):
                c["blockId"] = new.get(c["blockId"], c["blockId"])
            comments[new.get(cid, cid)] = c
        t["comments"] = comments


def drop_obscured_shadows(project: Dict[str, Any]) -> int:
    """[3, reporter, [10, ""]] -> [2, reporter]: the VM and TurboWarp never read a
    shadow that is covered by a reporter. (Editor-only effect: dragging the reporter
    out leaves an empty slot instead of a text box.) Menu shadows are kept."""
    saved = 0
    for t in project["targets"]:
        for b in t["blocks"].values():
            if isinstance(b, list) or "inputs" not in b:
                continue
            new = {}
            for k, spec in b["inputs"].items():
                if spec[0] == 3 and len(spec) == 3 and isinstance(spec[2], list) and spec[2][0] in (4, 5, 6, 7, 8, 10):
                    saved += len(json.dumps(spec[2], separators=(",", ":"))) + 1
                    spec = [2, spec[1]]
                new[k] = spec
            b["inputs"] = new
    return saved
