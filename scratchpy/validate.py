"""Structural validation of .sb3 projects.

The Scratch VM is forgiving; the Scratch *editor* is not. A project that runs
in the VM can still lose blocks when opened in the editor (for example a round
reporter wired into a hexagonal slot gets detached on load). This checks the
rules the editor relies on.
"""

import json
import sys
import zipfile
from typing import Any, Dict, List

BOOLEAN_SLOTS = {"CONDITION", "OPERAND"}
BOOLEAN_SLOT_OPCODES = {  # opcode -> inputs that are hexagonal
    "operator_and": {"OPERAND1", "OPERAND2"},
    "operator_or": {"OPERAND1", "OPERAND2"},
    "operator_not": {"OPERAND"},
    "control_if": {"CONDITION"},
    "control_if_else": {"CONDITION"},
    "control_repeat_until": {"CONDITION"},
    "control_wait_until": {"CONDITION"},
    "control_while": {"CONDITION"},
}
BOOLEAN_REPORTERS = {
    "operator_lt", "operator_gt", "operator_equals", "operator_and", "operator_or", "operator_not",
    "operator_contains", "data_listcontainsitem", "argument_reporter_boolean", "sensing_touchingobject",
    "sensing_touchingcolor", "sensing_coloristouchingcolor", "sensing_keypressed", "sensing_mousedown",
}
PRIMITIVE_TYPES = {4, 5, 6, 7, 8, 9, 10, 11, 12, 13}


def validate_project(project: Dict[str, Any], files: List[str] = None) -> List[str]:
    errors: List[str] = []
    targets = project.get("targets", [])
    stages = [t for t in targets if t.get("isStage")]
    if len(stages) != 1:
        errors.append(f"project must have exactly one stage (found {len(stages)})")
        return errors
    stage = stages[0]
    names = [t["name"] for t in targets]
    if len(set(names)) != len(names):
        errors.append("duplicate target names")

    for t in targets:
        tname = t["name"]
        blocks = t.get("blocks", {})
        visible_vars = dict(stage.get("variables", {}))
        visible_vars.update(t.get("variables", {}))
        visible_lists = dict(stage.get("lists", {}))
        visible_lists.update(t.get("lists", {}))
        var_names = [v[0] for v in t.get("variables", {}).values()]
        if not t.get("isStage"):
            stage_var_names = {v[0] for v in stage.get("variables", {}).values()}
            for n in var_names:
                if n in stage_var_names:
                    errors.append(f"{tname}: local variable {n!r} shadows a global with the same name")
        if not t.get("costumes"):
            errors.append(f"{tname}: has no costumes")
        if files is not None:
            for asset in t.get("costumes", []) + t.get("sounds", []):
                if asset.get("md5ext") not in files:
                    errors.append(f"{tname}: asset {asset.get('md5ext')} missing from the .sb3")

        prototypes = {}
        for bid, b in blocks.items():
            if isinstance(b, list):
                continue
            if b.get("opcode") == "procedures_prototype":
                prototypes[b["mutation"]["proccode"]] = b["mutation"]

        def err(bid, msg):
            op = blocks.get(bid, {}).get("opcode", "?") if isinstance(blocks.get(bid), dict) else "?"
            errors.append(f"{tname}/{bid} ({op}): {msg}")

        for bid, b in blocks.items():
            if isinstance(b, list):
                continue  # top-level variable reporter
            op = b.get("opcode")
            parent = b.get("parent")
            if b.get("topLevel"):
                if parent is not None:
                    err(bid, "topLevel block has a parent")
                if "x" not in b or "y" not in b:
                    err(bid, "topLevel block has no x/y")
            elif parent is None:
                err(bid, "non-topLevel block has no parent")
            if parent is not None:
                pb = blocks.get(parent)
                if pb is None:
                    err(bid, f"parent {parent} does not exist")
                else:
                    referenced = pb.get("next") == bid or any(
                        isinstance(v, list) and len(v) > 1 and (v[1] == bid or (len(v) > 2 and v[2] == bid))
                        for v in pb.get("inputs", {}).values())
                    if not referenced:
                        err(bid, f"parent {parent} does not reference this block")
            nxt = b.get("next")
            if nxt is not None:
                nb = blocks.get(nxt)
                if nb is None:
                    err(bid, f"next {nxt} does not exist")
                elif nb.get("parent") != bid:
                    err(bid, f"next block {nxt} has parent {nb.get('parent')}")

            hex_inputs = BOOLEAN_SLOT_OPCODES.get(op, set())
            for name, value in b.get("inputs", {}).items():
                if not isinstance(value, list) or len(value) < 2:
                    err(bid, f"input {name} is malformed: {value!r}")
                    continue
                for ref in value[1:]:
                    if isinstance(ref, str):
                        child = blocks.get(ref)
                        if child is None:
                            err(bid, f"input {name} references missing block {ref}")
                        elif child.get("parent") != bid:
                            err(bid, f"input {name} child {ref} has parent {child.get('parent')}")
                    elif isinstance(ref, list):
                        if not ref or ref[0] not in PRIMITIVE_TYPES:
                            err(bid, f"input {name} has bad primitive {ref!r}")
                        elif ref[0] == 12 and ref[2] not in visible_vars:
                            err(bid, f"input {name} reads unknown variable {ref[1]!r}")
                        elif ref[0] == 13 and ref[2] not in visible_lists:
                            err(bid, f"input {name} reads unknown list {ref[1]!r}")
                        elif ref[0] == 11 and ref[2] not in stage.get("broadcasts", {}):
                            err(bid, f"input {name} uses unknown broadcast {ref[1]!r}")
                if name in hex_inputs:
                    if value[0] != 2 or not isinstance(value[1], str):
                        err(bid, f"boolean input {name} holds a non-block value (editor will drop it)")
                    else:
                        child = blocks.get(value[1], {})
                        if child.get("opcode") not in BOOLEAN_REPORTERS:
                            err(bid, f"boolean input {name} holds round reporter {child.get('opcode')} (editor will detach it)")

            fields = b.get("fields", {})
            if "VARIABLE" in fields and fields["VARIABLE"][1] not in visible_vars:
                err(bid, f"field VARIABLE refers to unknown variable {fields['VARIABLE'][0]!r}")
            if "LIST" in fields and fields["LIST"][1] not in visible_lists:
                err(bid, f"field LIST refers to unknown list {fields['LIST'][0]!r}")
            if op == "event_whenbroadcastreceived":
                bo = fields.get("BROADCAST_OPTION", [None, None])
                if bo[1] not in stage.get("broadcasts", {}):
                    err(bid, f"hat listens for unknown broadcast {bo[0]!r}")
            if op == "procedures_call":
                code = b.get("mutation", {}).get("proccode")
                proto = prototypes.get(code)
                if proto is None:
                    err(bid, f"call to undefined custom block {code!r}")
                elif proto.get("argumentids") != b["mutation"].get("argumentids"):
                    err(bid, f"argument ids of call do not match definition of {code!r}")
            if op == "procedures_prototype":
                ids = json.loads(b["mutation"]["argumentids"])
                for aid in ids:
                    if aid not in b.get("inputs", {}):
                        err(bid, f"prototype is missing the argument reporter for {aid}")

        # cycles in next chains
        for bid, b in blocks.items():
            if isinstance(b, list):
                continue
            seen = set()
            cur = bid
            while cur is not None:
                if cur in seen:
                    err(bid, "cycle in next chain")
                    break
                seen.add(cur)
                nb = blocks.get(cur)
                cur = nb.get("next") if isinstance(nb, dict) else None
    return errors


def validate_sb3(path: str) -> List[str]:
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        project = json.loads(zf.read("project.json"))
    errors = validate_project(project, names)
    size = len(json.dumps(project, separators=(",", ":")))
    if size > 5 * 1024 * 1024:
        errors.append(f"project.json is {size / 1048576:.1f} MB; scratch.mit.edu rejects projects over 5 MB")
    return errors


def main(argv=None) -> int:
    paths = argv if argv is not None else sys.argv[1:]
    bad = 0
    for p in paths:
        errors = validate_sb3(p)
        if errors:
            bad += 1
            print(f"FAIL {p}: {len(errors)} problem(s)")
            for e in errors[:25]:
                print(f"  {e}")
        else:
            print(f"ok   {p}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
