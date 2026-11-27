#!/usr/bin/env python3
"""Part counts and extents of every model (CPython; no compile needed).

    python3 games/nightshift/dev/model_stats.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from models_npc import NPC_MODELS            # noqa: E402
from models_props import PROP_MODELS         # noqa: E402
import models_env                            # noqa: E402
import models_vm                             # noqa: E402
import models_round3                         # noqa: E402
import kinds3                                # noqa: E402

NAMES = ["K_CUSTOMER", "K_RAY", "K_BODY", "K_COP", "K_MOP", "K_BUCKET", "K_COFFEE_MACHINE", "K_CUP", "K_REGISTER",
         "K_BOX", "K_TRASHCAN", "K_PUMP", "K_MONITOR", "K_PHONE", "K_CAR", "K_BAG", "K_DUMPSTER", "K_PHOTO",
         "K_PUNCH_CLOCK", "K_BREAKER", "K_SIGN"]
env_names = sorted([(v, k) for k, v in vars(models_env).items() if k.startswith("K_") and isinstance(v, int)])
vm_names = sorted([(v, k) for k, v in vars(models_vm).items() if k.startswith("K_VM_") and isinstance(v, int)])
rows = [(k, NAMES[k], m) for k, m in enumerate(NPC_MODELS + PROP_MODELS)]
rows += [(21 + j, dict(env_names).get(21 + j, "?"), m) for j, m in enumerate(models_env.ENV_MODELS)]
rows += [(60 + j, dict(vm_names).get(60 + j, "?"), m) for j, m in enumerate(models_vm.VM_MODELS)]
_e2 = models_env.ENV2_FIRST_KIND
rows += [(_e2 + j, dict(env_names).get(_e2 + j, "K_PUMP_N%d" % (_e2 + j - 91)), m) for j, m in enumerate(models_env.ENV2_MODELS)]
_k3 = sorted([(v, k) for k, v in vars(kinds3).items() if k.startswith("K_") and isinstance(v, int) and v >= 99])
_k3n = {}
for v, k in _k3:
    _k3n.setdefault(v, k)
rows += [(99 + j, _k3n.get(99 + j, "?"), m) for j, m in enumerate(models_round3.ROUND3_MODELS) if m]
print("| kind | name | parts | far | size x*y*z (m) | features |")
print("|---|---|---|---|---|---|")
for k, name, m in rows:
    p12 = [p + (0, 0, 0) if len(p) == 9 else p for p in m]
    far = len([p for p in p12 if p[11] % 2 == 0])
    xs = [p[0] - p[2] for p in p12] + [p[0] + p[2] for p in p12]
    ys = [p[1] - p[3] for p in p12] + [p[1] + p[3] for p in p12]
    zs = [p[4] for p in p12] + [p[5] for p in p12]
    feats = []
    if any(p[9] == 1 for p in p12):
        feats.append("prism")
    if any(p[10] != 0 for p in p12):
        feats.append("yaw")
    if any((isinstance(c, int) and c >= 100) or (isinstance(c, tuple) and len(c) == 2) for p in p12 for c in (p[6],)):
        feats.append("tex")
    if any(p[11] & 2 for p in p12):
        feats.append("glow")
    if any(abs(p[8]) < 2 and p[8] != 0 for p in p12):
        feats.append("swing")
    if any(p[8] in (2, 3) for p in p12):
        feats.append("pose")
    limit = 14 if k < 4 or 21 <= k <= 24 or 60 <= k <= 68 else 10
    flag = "" if len(p12) <= limit else " **over**"
    print(f"| {k} | {name} | {len(p12)}{flag} | {far} | {max(xs) - min(xs):.2f}*{max(ys) - min(ys):.2f}*"
          f"{max(zs) - min(zs):.2f} | {' '.join(feats)} |")
