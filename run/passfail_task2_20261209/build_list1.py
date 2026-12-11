"""Build list 1: the pass/fail CSV over the 13,778 labelled originals.

Requirement of record (client confirmation, 9 December): fail only on Missing Lens,
Multiple Lenses, or a size-flagged object of Foreign Matter, Fiber, Extraneous Polymer or
HEMA. Everything else passes. Fail dominates. Two columns: image_path (full path, 24
November convention) and pass_fail.

Primary implementation (dict joins). The independent verifier is verify_list1.py.
Run: env -u PYTHONPATH .venv/Scripts/python.exe run/passfail_task2_20261209/build_list1.py
"""
import csv
import hashlib
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
FROZEN = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
OUTDIR = ROOT / "reports/passfail_lists_20261209"
OUTDIR.mkdir(parents=True, exist_ok=True)
OUT = OUTDIR / "frozen_dataset_pass_fail.csv"


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        return next(r), list(r)


hs, rs = read(FROZEN / "split.csv")
hL, rL = read(FROZEN / "labels_17.csv")
hG, rG = read(FROZEN / "gates_4.csv")

md5_s, fp_s = hs.index("md5"), hs.index("image_full_path")
md5_L, md5_G = hL.index("md5"), hG.index("md5")
lp_cols = [hL.index(c) for c in ("P1_NL", "P1_ML")]
gate_cols = [hG.index(c) for c in hG if c.startswith("gate_")]

labels = {r[md5_L]: r for r in rL}
gates = {r[md5_G]: r for r in rG}

rows_out = []
fail = 0
for r in rs:
    m = r[md5_s]
    lab, g = labels[m], gates[m]
    is_fail = any(float(lab[i] or 0) >= 0.5 for i in lp_cols) or \
        any(float(g[i] or 0) >= 0.5 for i in gate_cols)
    verdict = "Fail" if is_fail else "Pass"
    fail += is_fail
    rows_out.append([r[fp_s], verdict])

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["image_path", "pass_fail"])
    w.writerows(rows_out)

digest = hashlib.md5(OUT.read_bytes()).hexdigest()
print(f"rows={len(rows_out)} fail={fail} pass={len(rows_out) - fail}")
print(f"saved {OUT}")
print(f"md5 {digest}")
