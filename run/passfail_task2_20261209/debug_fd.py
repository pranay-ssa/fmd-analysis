"""Debug the second-implementation mismatch in full_dataset_counts.py."""
import csv
import math
from pathlib import Path

ROOT = Path(".")
FROZEN = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
STORE = ROOT / "run/frozen_store_20261124"
HERE = ROOT / "run/passfail_task2_20261209"
SCALE = 15.337
CUT = 300.0 / SCALE
COMPUTED = {"P2_BB", "P2_BC", "P2_WP"}

rows = list(csv.DictReader(open(FROZEN / "split.csv", encoding="utf-8")))
md5_by_path = {r["image_path"]: r["md5"] for r in rows}
labels = {r["md5"]: r for r in csv.DictReader(open(FROZEN / "labels_17.csv", encoding="utf-8"))}
gates = {r["md5"]: r for r in csv.DictReader(open(FROZEN / "gates_4.csv", encoding="utf-8"))}

lp = {m for m in labels if float(labels[m]["P1_NL"]) >= 0.5 or float(labels[m]["P1_ML"]) >= 0.5}
gt = set()
for m, g in gates.items():
    if any(float(v) >= 0.5 for k, v in g.items() if k.startswith("gate_")):
        gt.add(m)
cur = lp | gt

largest = {}
for r in csv.DictReader(open(STORE / "labels/boxes_v2.csv", encoding="utf-8")):
    m, code = r["picture_key"], r["code"]
    if code in COMPUTED and m in labels:
        w = abs(float(r["xbr"]) - float(r["xtl"]))
        h = abs(float(r["ybr"]) - float(r["ytl"]))
        d = largest.setdefault(m, {})
        if code not in d or max(w, h) > d[code][0]:
            d[code] = (max(w, h), math.hypot(w, h))


def comp(m, proxy):
    return any((v[0] if proxy == "side" else v[1]) > CUT for v in largest.get(m, {}).values())


hd = list(csv.DictReader(open(HERE / "labels_lp10_aug.csv", encoding="utf-8")))
copies = [(r["image_path"], md5_by_path[r["source_image"]]) for r in hd]

c1 = sum(1 for _, s in copies if s in cur)
print("copies with source in current_fail:", c1)
print("fail_current check:", 5270 + c1, "vs recorded 8785")

side_only = {m for m in labels if m not in cur and comp(m, "side")}
diag_only = {m for m in labels if m not in cur and comp(m, "diag")}
c2s = sum(1 for _, s in copies if s in side_only)
c2d = sum(1 for _, s in copies if s in diag_only)
print("originals side_only:", len(side_only), "diag_only:", len(diag_only))
print("copies of side_only:", c2s, "| copies of diag_only:", c2d)
print("formula side:", 5270 + c1 + len(side_only) + c2s, "vs recorded fail_side 11645")
print("formula diag:", 5270 + c1 + len(diag_only) + c2d, "vs recorded fail_diag 12364")
