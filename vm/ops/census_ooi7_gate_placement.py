"""Where size-tagged debris pictures actually sit in the frozen OOI7 split."""
import csv
from collections import Counter, defaultdict
from pathlib import Path

S = Path("/data/FMD_Data_26082026/frozen_data_20261117")
LAB7 = S / "splits/frozendata_split_ooi7_70_15_15/labels_7.csv"
GATES = S / "splits/frozendata_split_ooi7_70_15_15/gates_4.csv"
BOXES = S / "v2_20261124/labels/boxes.csv"
PARENT = S / "splits/frozendata_split_17labels_70_15_15/labels_17.csv"

GATED = {"P3_FM": "Foreign Matter", "P3_FIB": "Fiber", "P3_EP": "Extraneous Polymer", "P3_HE": "HEMA"}
P2 = {"P2_BB": "Bubble", "P2_BC": "Bubble Cluster", "P2_WP": "Wet Package"}

rows = list(csv.DictReader(open(LAB7, newline="", encoding="utf-8-sig")))
per_split = Counter(r["split"] for r in rows)
any_gate = Counter()
only_p2 = Counter()
both = Counter()
per_class = defaultdict(Counter)
for r in rows:
    part = r["split"]
    g = [c for c in GATED if r[c].strip() not in ("0", "", None)]
    p = [c for c in P2 if r[c].strip() not in ("0", "", None)]
    if g:
        any_gate[part] += 1
    if p and not g:
        only_p2[part] += 1
    if p and g:
        both[part] += 1
    for c in g:
        per_class[GATED[c]][part] += 1

print("OOI7 split rows:", dict(per_split))
print("with at least one size-tagged debris class:", dict(any_gate))
print("with only packaging objects (Bubble/Cluster/WP):", dict(only_p2))
print("with both:", dict(both))
print("\nper gated class, pictures per split:")
for c in GATED.values():
    print(f"  {c:20s}" + "  ".join(f"{p} {per_class[c][p]:4d}" for p in ("train", "val", "test")))

# pictures that carry an untagged debris box and no gate anywhere: candidates the rule would move
lab = {r["md5"]: r for r in rows}
untagged_only = Counter()
gate_pics = {r["md5"] for r in rows if any(r[c].strip() not in ("0", "", None) for c in GATED)}
for r in csv.DictReader(open(BOXES, newline="", encoding="utf-8-sig")):
    md5 = r["picture_key"].strip()
    if md5 in lab and r["code"].strip() in GATED and lab[md5][r["code"].strip()].strip() in ("0", ""):
        untagged_only[md5] += 1
print("\npictures inside the split holding an untagged debris box of a class not gated on them:",
      len(untagged_only))

# parent rows dropped from the OOI7 head: do they hold debris boxes?
parent = {r["md5"]: r for r in csv.DictReader(open(PARENT, newline="", encoding="utf-8-sig"))} if PARENT.is_file() else {}
dropped = set(parent) - set(lab)
print("parent rows:", len(parent), "| dropped from the OOI7 head:", len(dropped))
deb = Counter()
for r in csv.DictReader(open(BOXES, newline="", encoding="utf-8-sig")):
    md5 = r["picture_key"].strip()
    if md5 in dropped and r["code"].strip() in GATED:
        deb[r["code"].strip()] += 1
print("debris boxes on dropped rows, by class:", dict(deb))
