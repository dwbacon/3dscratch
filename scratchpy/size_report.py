"""Where do the bytes of project.json go?

    scratchpy stats game.py --size [--top 30]
    python3 dev/size_report.py game.py|game.sb3|project.json [--top 30]

Every number is the size of that piece in the compact JSON the compiler writes
(`json.dumps(..., separators=(",", ":"))`), so the categories add up to the
project.json size (up to a few bytes of punctuation).
"""

import json
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

LIMIT = 5 * 1024 * 1024


def _size(obj: Any) -> int:
    return len(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def _script_name(blocks: Dict[str, Any], top_id: str) -> str:
    top = blocks.get(top_id)
    if not isinstance(top, dict):
        return "(primitive)"
    if top.get("opcode") == "procedures_definition":
        proto_ref = (top.get("inputs", {}).get("custom_block") or [None, None])[1]
        proto = blocks.get(proto_ref) if isinstance(proto_ref, str) else None
        if isinstance(proto, dict):
            return "def " + proto.get("mutation", {}).get("proccode", "?").split(" %")[0]
    return top.get("opcode", "?")


def analyze(project: Dict[str, Any]) -> Dict[str, Any]:
    total = _size(project)
    lists: List[Tuple[int, str, str, int]] = []
    targets: List[Tuple[str, Dict[str, int]]] = []
    opcodes: Counter = Counter()
    scripts: Counter = Counter()
    parts: Counter = Counter()   # cross-cutting: what kind of text inside blocks
    variables: List[Tuple[int, str, str]] = []
    for t in project["targets"]:
        tname = t["name"]
        blocks = t.get("blocks", {})
        row = {
            "blocks": _size(blocks), "lists": _size(t.get("lists", {})),
            "variables": _size(t.get("variables", {})),
            "assets": _size(t.get("costumes", [])) + _size(t.get("sounds", [])),
            "comments": _size(t.get("comments", {})),
        }
        row["other"] = _size(t) - sum(row.values())
        targets.append((tname, row))
        for lid, (name, items) in t.get("lists", {}).items():
            lists.append((_size([name, items]) + len(lid) + 4, name, tname, len(items)))
        for vid, v in t.get("variables", {}).items():
            variables.append((_size(v) + len(vid) + 4, v[0], tname))
        # blocks: attribute to opcode and to the top-level script
        tops: Dict[str, str] = {}

        def top_of(bid: str) -> str:
            seen = []
            cur = bid
            while True:
                if cur in tops:
                    break
                b = blocks.get(cur)
                if not isinstance(b, dict) or not b.get("parent"):
                    tops[cur] = cur
                    break
                seen.append(cur)
                cur = b["parent"]
            for s in seen:
                tops[s] = tops[cur]
            return tops[cur]

        for bid, b in blocks.items():
            n = _size(b) + len(bid) + 4
            if not isinstance(b, dict):
                opcodes["(top-level primitive)"] += n
                continue
            opcodes[b["opcode"]] += n
            scripts[f"{tname}: {_script_name(blocks, top_of(bid))}"] += n
            parts["block ids (keys, parent, next, input refs)"] += len(bid) + 4 + (len(b["parent"]) + 11 if b.get("parent") else 0) \
                + (len(b["next"]) + 9 if b.get("next") else 0)
            parts["opcode keys+names"] += len(b["opcode"]) + 11
            for f, v in b.get("fields", {}).items():
                if f in ("VARIABLE", "LIST"):
                    parts["variable/list fields (name+id)"] += _size(v) + len(f) + 3
                else:
                    parts["other fields"] += _size(v) + len(f) + 3
            for k, v in b.get("inputs", {}).items():
                for x in v[1:]:
                    if isinstance(x, list) and x and x[0] in (12, 13):
                        parts["variable/list reporters (name+id)"] += _size(x)
                    elif isinstance(x, list):
                        parts["literal/shadow primitives"] += _size(x)
                    elif isinstance(x, str):
                        parts["block ids (keys, parent, next, input refs)"] += len(x) + 2
                if b["opcode"] in ("procedures_call", "procedures_prototype"):
                    parts["procedure argument ids (input keys)"] += len(k) + 3
            m = b.get("mutation")
            if m is not None:
                parts["mutations"] += _size(m) + 11
    lists.sort(reverse=True)
    variables.sort(reverse=True)
    return {
        "total": total,
        "limit": LIMIT,
        "targets": targets,
        "lists": lists,
        "opcodes": opcodes.most_common(),
        "scripts": scripts.most_common(),
        "parts": parts.most_common(),
        "variables": variables,
        "meta": _size(project.get("meta", {})),
        "monitors": _size(project.get("monitors", [])),
    }


def format_report(rep: Dict[str, Any], top: int = 30) -> str:
    out: List[str] = []
    kb = lambda n: f"{n / 1024:9.1f} KB"  # noqa: E731
    total = rep["total"]
    out.append(f"project.json: {total:,} bytes ({total / rep['limit'] * 100:.1f}% of the 5 MB limit)")
    agg = defaultdict(int)
    for _n, row in rep["targets"]:
        for k, v in row.items():
            agg[k] += v
    agg["meta+monitors"] = rep["meta"] + rep["monitors"]
    out.append("\nby kind:")
    for k, v in sorted(agg.items(), key=lambda kv: -kv[1]):
        out.append(f"  {k:28s}{kb(v)}  {v / total * 100:5.1f}%")
    out.append("\nby target (blocks / lists / variables):")
    for name, row in sorted(rep["targets"], key=lambda r: -sum(r[1].values()))[:top]:
        out.append(f"  {name:28s}{kb(row['blocks'])} {kb(row['lists'])} {kb(row['variables'])}")
    out.append(f"\ntop {top} lists:")
    for n, name, tname, count in rep["lists"][:top]:
        out.append(f"  {name:32s}{kb(n)}  {count:7d} items  {n / max(1, count):5.1f} B/item  ({tname})")
    rest = rep["lists"][top:]
    if rest:
        out.append(f"  ... {len(rest)} more lists: {kb(sum(r[0] for r in rest))}")
    out.append("\ninside blocks:")
    for k, v in rep["parts"]:
        out.append(f"  {k:46s}{kb(v)}")
    out.append(f"\ntop {top} opcodes:")
    for op, n in rep["opcodes"][:top]:
        out.append(f"  {op:46s}{kb(n)}")
    out.append(f"\ntop {top} scripts/procedures:")
    for s, n in rep["scripts"][:top]:
        out.append(f"  {s[:60]:60s}{kb(n)}")
    vs = rep["variables"]
    out.append(f"\nvariables: {len(vs)} ({kb(sum(v[0] for v in vs)).strip()}), longest names cost the most "
               f"in every block that reads them")
    return "\n".join(out)


def load_project(path: Path):
    """A .py (compiled with packing as configured), .sb3 or project.json."""
    if path.suffix == ".sb3":
        with zipfile.ZipFile(path) as z:
            return json.loads(z.read("project.json"))
    if path.suffix == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    import sys
    root = Path(__file__).resolve().parent.parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from compiler.sb3_compiler import SB3Compiler
    c = SB3Compiler(embed_source=False)
    return c.compile(path.read_text(encoding="utf-8"), filename=str(path.resolve()))
