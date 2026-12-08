"""Read-only: what the size-tag rule would do to the 17-column, LP10 and OOI7 splits.

No files are written. Prints the picture moves and the per-head counts before and after.
"""
import csv
from collections import Counter, defaultdict
from pathlib import Path

S = Path("/data/FMD_Data_26082026/frozen_data_20261117")
P17 = S / "splits/frozendata_split_17labels_70_15_15/split.csv"
L17 = S / "splits/frozendata_split_17labels_70_15_15/labels_17.csv"
TAGS = S / "v2_20261124/labels/tags.csv"
BOXES = S / "v2_20261124/labels/boxes.csv"

GATE = {"P3_FM": "P3_FM_MICRON_THRESHOLD", "P3_FIB": "P3_FIB_MICRON_THRESHOLD",
        "P3_EP": "P3_EP_MICRON_THRESHOLD", "P3_HE": "P3_HE_MICRON_THRESHOLD"}
LP = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"]
OOI = ["P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]
SPLITS = ("train", "val", "test")

cur = {r["md5"]: r["split"] for r in csv.DictReader(open(P17, newline="", encoding="utf-8-sig"))}
rows = {r["md5"]: r for r in csv.DictReader(open(L17, newline="", encoding="utf-8-sig"))}
print("parent rows:", len(cur), dict(Counter(cur.values())))

tagged = set()
for r in csv.DictReader(open(TAGS, newline="", encoding="utf-8-sig")):
    if r["kind"].strip() == "gate" and r["code"].strip() in GATE.values():
        tagged.add(r["picture_key"].strip())
debris = set()
for r in csv.DictReader(open(BOXES, newline="", encoding="utf-8-sig")):
    if r["code"].strip() in GATE:
        debris.add(r["picture_key"].strip())

A = sorted(m for m in cur if m in tagged)
B = sorted(m for m in cur if m in debris and m not in tagged)
C = sorted(m for m in cur if m not in debris)
print("groups: A tagged", len(A), "| B untagged-only debris", len(B), "| C no debris box", len(C))

print("\nmoves")
for name, grp in (("A tagged", A), ("B untagged", B)):
    print(" ", name, dict(Counter(cur[m] for m in grp)))

new = {}
for m in A:
    new[m] = "train"
for i, m in enumerate(B):
    new[m] = "val" if i % 2 == 0 else "test"
for m in C:
    new[m] = cur[m]

moves = Counter((cur[m], new[m]) for m in cur if new[m] != cur[m])
print("\npicture moves:")
for (a, b), n in sorted(moves.items()):
    print(f"  {a:5s} -> {b:5s}  {n:5d}")
print("pictures staying put:", sum(1 for m in cur if new[m] == cur[m]))
print("new split counts:", dict(Counter(new.values())))


def col(m, c):
    return rows[m][c].strip() not in ("0", "", None)


def head_counts(cols):
    out = {}
    for label, assign in (("before", cur), ("after", new)):
        per = Counter()
        cls = defaultdict(Counter)
        for m, part in assign.items():
            if any(col(m, c) for c in cols):
                per[part] += 1
                for c in cols:
                    if col(m, c):
                        cls[c][part] += 1
        out[label] = (per, cls)
    return out


for name, cols in (("17 columns", LP + OOI), ("LP10", LP), ("OOI7", OOI)):
    h = head_counts(cols)
    (pb, cb), (pa, ca) = h["before"], h["after"]
    print(f"\n=== {name} ===")
    print("  rows   before", {p: pb[p] for p in SPLITS}, " total", sum(pb.values()))
    print("  rows   after ", {p: pa[p] for p in SPLITS}, " total", sum(pa.values()))
    print(f"  {'class':8s} {'train before -> after':>24s} {'val before -> after':>22s} {'test before -> after':>23s}")
    for c in cols:
        print("  {0:8s} {1:9d} {2:9d} {3:11d} {4:9d} {5:12d} {6:9d}".format(
            c, cb[c]["train"], ca[c]["train"], cb[c]["val"], ca[c]["val"],
            cb[c]["test"], ca[c]["test"]))
