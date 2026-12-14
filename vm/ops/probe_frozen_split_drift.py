"""Probe: where the published frozen LP10 table disagrees, and with whom.

Compares three things for the frozen rows:
  - the published frozen table (frozendata_split_lp10_70_15_15)
  - the frozen rows inside the published augmented table (trainaug2)
  - each folder's own meta.json
Prints per-column totals, split counts, and the exact rows that differ.
"""
import csv
import json
import os

S = "/data/FMD_Data_26082026/frozen_data_20261117/splits"
FROZEN = os.path.join(S, "frozendata_split_lp10_70_15_15")
AUG = os.path.join(S, "frozendata_split_lp10_70_15_15_trainaug2")
LP = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL",
      "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"]


def load(folder):
    rows = list(csv.DictReader(open(os.path.join(folder, "labels_10.csv"), newline="",
                                    encoding="utf-8")))
    meta = json.loads(open(os.path.join(folder, "meta.json"), encoding="utf-8").read())
    return rows, meta


fz, fm = load(FROZEN)
aug, am = load(AUG)
aug_frozen = [r for r in aug if not r["image_path"].startswith("augmented")]

print(f"frozen table rows {len(fz)} | meta {fm['split_counts']} | sums "
      f"{ {s: sum(1 for r in fz if r['split'] == s) for s in ('train','val','test')} }")
print(f"augmented table rows {len(aug)}, of which frozen {len(aug_frozen)} | meta {am['split_counts']}")
print(f"{'column':8s} {'frozen':>7s} {'fmeta':>7s} {'augfroz':>8s} {'augmeta':>8s}")
for c in LP:
    tf = sum(int(r[c]) for r in fz)
    ta = sum(int(r[c]) for r in aug_frozen)
    print(f"{c:8s} {tf:7d} {fm['class_totals'].get(c, -1):7d} {ta:8d} {am['class_totals'].get(c, -1):8d}")

# row-level comparison keyed by md5
key = lambda r: (r["md5"],) 
fmap = {r["md5"]: r for r in fz}
amap = {r["md5"]: r for r in aug_frozen}
print("\nmd5 sets: only in frozen", len(set(fmap) - set(amap)),
      "| only in aug frozen part", len(set(amap) - set(fmap)))
diffs = []
for m in set(fmap) & set(amap):
    a, b = fmap[m], amap[m]
    for c in ["split"] + LP:
        if a[c] != b[c]:
            diffs.append((m, c, a[c], b[c], a["image_path"].split("/")[-1]))
print("cell differences", len(diffs))
for d in diffs[:10]:
    print("  ", d)
