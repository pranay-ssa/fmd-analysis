"""Does the OOI7 split select on size gates only, and what actually reaches the labels?

Compares, per class: pictures positive in the split's label table (a gate for the four
debris classes, a class flag for Bubble / Bubble Cluster / Wet Package) against pictures
that carry at least one box of that class in the built YOLO labels.
"""
import csv
from collections import Counter, defaultdict
from pathlib import Path

STORE = Path("/data/FMD_Data_26082026/frozen_data_20261117")
LAB7 = STORE / "splits/frozendata_split_ooi7_70_15_15/labels_7.csv"
DATASET = Path("/data/FMD_Data_26082026/fmd_detector_frozen_ooi7_20261201")
CLASSES = ["Bubble", "Bubble Cluster", "Wet Package", "Fiber",
           "Extraneous Polymer", "HEMA", "Foreign Matter"]
GATED = {"Fiber", "Extraneous Polymer", "HEMA", "Foreign Matter"}
COL = {"P2_BB": "Bubble", "P2_BC": "Bubble Cluster", "P2_WP": "Wet Package",
       "P3_FIB": "Fiber", "P3_EP": "Extraneous Polymer", "P3_HE": "HEMA", "P3_FM": "Foreign Matter"}

rows = list(csv.DictReader(open(LAB7, newline="", encoding="utf-8-sig")))
print("split rows:", len(rows))

tab_pics = defaultdict(set)
per_split = Counter()
only_gated = Counter()
with_p2 = Counter()
both = Counter()
for r in rows:
    part = r["split"]
    pos = [COL[c] for c in COL if r[c].strip() not in ("0", "", None)]
    for c in pos:
        tab_pics[c].add(r["md5"])
    has_gated = any(c in GATED for c in pos)
    has_p2 = any(c not in GATED for c in pos)
    per_split[part] += 1
    if has_gated and not has_p2:
        only_gated[part] += 1
    if has_p2 and not has_gated:
        with_p2[part] += 1
    if has_gated and has_p2:
        both[part] += 1

print("split sizes:", dict(per_split))
print("rows whose only positives are size-gated debris:", dict(only_gated))
print("rows whose only positives are Bubble / Cluster / Wet Package:", dict(with_p2))
print("rows with both:", dict(both))

# boxes actually present in the built labels, per split
box_pics = defaultdict(set)
box_count = Counter()
for part in ("train", "val", "test"):
    for p in (DATASET / "labels" / part).glob("*.txt"):
        for ln in p.read_text().splitlines():
            if ln.strip():
                cls = CLASSES[int(ln.split()[0])]
                box_pics[(part, cls)].add(p.stem)
                box_count[(part, cls)] += 1

print("\nclass                 gate/flag pics   pics with a box   boxes   untagged pics")
for c in CLASSES:
    gate = len(tab_pics[c])
    pics = len(box_pics[("train", c)] | box_pics[("val", c)] | box_pics[("test", c)])
    boxes = sum(box_count[(p, c)] for p in ("train", "val", "test"))
    print(f"{c:22s}{gate:15d}{pics:18d}{boxes:9d}{pics - gate:14d}")

print("\ntrain only")
for c in CLASSES:
    gate = len(tab_pics[c] & {r['md5'] for r in rows if r['split'] == 'train'})
    pics = len(box_pics[("train", c)])
    boxes = box_count[("train", c)]
    print(f"  {c:22s} gate {gate:6d}  boxed {pics:6d}  boxes {boxes:6d}  extra pictures {pics - gate:5d}")
