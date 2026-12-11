"""Pick the cleanest worked-example picture for the pass/fail write-up.

Wants: a picture with exactly ONE annotated box, of Bubble / Bubble Cluster / Wet Package,
whose verdict flips between the longest-side and diagonal readings, and which carries no
fail condition under the agreed rules (no Missing Lens, no Multiple Lenses, no size flag).
Such a picture's whole verdict rides on the measuring choice.

Run: env -u PYTHONPATH .venv/Scripts/python.exe run/passfail_task2_20261209/pick_example.py
"""
import csv
import math
from pathlib import Path

ROOT = Path(r"D:/fmd-analysis")
FROZEN = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
STORE = ROOT / "run/frozen_store_20261124"
SCALE = 15.337
CUT_PX = 300.0 / SCALE

COMPUTED = {"P2_BB", "P2_BC", "P2_WP"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        return next(r), list(r)


hs, rs = read(FROZEN / "split.csv")
mi, pi, si = hs.index("md5"), hs.index("image_path"), hs.index("split")
md5_to_path = {r[mi]: r[pi] for r in rs}
md5_to_split = {r[mi]: r[si] for r in rs}

hL, rL = read(FROZEN / "labels_17.csv")
miL = hL.index("md5")
lp_fail_cols = [hL.index(c) for c in ("P1_NL", "P1_ML")]
lp_fail = {r[miL] for r in rL if any(float(r[i] or 0) >= 0.5 for i in lp_fail_cols)}

hG, rG = read(FROZEN / "gates_4.csv")
miG = hG.index("md5")
gcols = [i for i, c in enumerate(hG) if c.startswith("gate_")]
gated = {r[miG] for r in rG if any(float(r[i] or 0) >= 0.5 for i in gcols)}

hb, rb = read(STORE / "labels/boxes_v2.csv")
ki, ci = hb.index("picture_key"), hb.index("code")
xi = [hb.index(c) for c in ("xtl", "ytl", "xbr", "ybr", "rotation")]
boxes = {}
for r in rb:
    boxes.setdefault(r[ki], []).append((r[ci], *[float(r[i]) for i in xi]))

picked = []
for m, blist in boxes.items():
    if len(blist) != 1 or m not in md5_to_path or m in lp_fail or m in gated:
        continue
    code, xtl, ytl, xbr, ybr, rot = blist[0]
    if code not in COMPUTED:
        continue
    w, h = abs(xbr - xtl), abs(ybr - ytl)
    side, diag = max(w, h), math.hypot(w, h)
    if side <= CUT_PX < diag:
        picked.append({
            "md5": m, "basename": md5_to_path[m], "split": md5_to_split[m],
            "class": code, "w_px": round(w, 2), "h_px": round(h, 2),
            "rotation_deg": rot,
            "side_px": round(side, 3), "diag_px": round(diag, 3),
            "side_um": round(side * SCALE, 1), "diag_um": round(diag * SCALE, 1),
            "xtl": xtl, "ytl": ytl, "xbr": xbr, "ybr": ybr,
        })

picked.sort(key=lambda p: abs(CUT_PX - p["side_px"]))
print(f"single-box flip pictures: {len(picked)}")
for p in picked[:8]:
    print(p)
