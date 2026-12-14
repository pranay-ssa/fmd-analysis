"""How many of the 151 pre/post-ruling label changes sit in train, val and test."""
import csv
from collections import Counter

S = "/data/FMD_Data_26082026/frozen_data_20261117/splits"
LP = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL",
      "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"]

fz = list(csv.DictReader(open(f"{S}/frozendata_split_lp10_70_15_15/labels_10.csv", newline="",
                               encoding="utf-8")))
aug = [r for r in csv.DictReader(open(f"{S}/frozendata_split_lp10_70_15_15_trainaug2/labels_10.csv",
                                      newline="", encoding="utf-8"))
       if not r["image_path"].startswith("augmented")]
fmap = {r["md5"]: r for r in fz}
amap = {r["md5"]: r for r in aug}

by_split = Counter()
cells = Counter()
for m in fmap:
    for c in LP:
        if fmap[m][c] != amap[m][c]:
            cells[c] += 1
            by_split[fmap[m]["split"]] += 1
print("changed cells by split:", dict(by_split))
print("changed cells by column:", dict(cells))

# test-set label totals, both versions, to see what a quoted metric would sit on
for label, src in (("post-ruling (frozen file)", fmap), ("pre-ruling (augmented file)", amap)):
    test = [r for r in src.values() if r["split"] == "test"]
    print(f"\n{label}: test rows {len(test)}")
    for c in LP:
        print(f"  {c:8s} {sum(int(r[c]) for r in test):4d}")
