"""Map the 160 standalone-conflict pictures onto our split files and boxes.

Reports, per picture: the standalone code, the co-tags present in labels_17, the co-boxes
present in boxes_v2, and what the fix would leave (would the picture still carry an object
class for the OOI7 split?).
"""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPLITS = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
BOXES = ROOT / "run/frozen_store_20261124/labels/boxes_v2.csv"
AUDIT = ROOT / "run/frozen_store_20261124/audit/standalone_recheck.json"

TAGS = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC",
        "P2_FOV", "P1_PPM", "P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]
OBJECT = ["P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]
CODE_ALIAS = {"F2_FOV": "P2_FOV"}


def read(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


audit = json.loads(AUDIT.read_text(encoding="utf-8"))
viol = audit["violation_rows"]
split = {r["image_path"]: r for r in read(SPLITS / "split.csv")}
labels = {r["image_path"]: r for r in read(SPLITS / "labels_17.csv")}
boxes = {}
for r in read(BOXES):
    boxes.setdefault(r["picture_key"], []).append(r["code"])

missing = [r for r in viol if r["basename"] not in split]
print("violation rows:", len(viol), "| not in split:", len(missing))

co_tag_cols = Counter()
co_box_codes = Counter()
boxless_after = 0
per_code = Counter()
examples = []
for r in viol:
    code = CODE_ALIAS.get(r["code"], r["code"])
    per_code[code] += 1
    row = labels.get(r["basename"])
    if row is None:
        continue
    present = [t for t in TAGS if t != code and float(row.get(t) or 0) >= 0.5]
    for t in present:
        co_tag_cols[t] += 1
    md5 = row["md5"]
    present_boxes = [c for c in boxes.get(md5, []) if c != code]
    for c in present_boxes:
        co_box_codes[c] += 1
    remaining_objects = [c for c in present_boxes if c in OBJECT]
    if not remaining_objects:
        boxless_after += 1
    if len(examples) < 5:
        examples.append((r["basename"], code, present, present_boxes, remaining_objects))

print("by standalone code:", dict(per_code))
print("co-tag columns present in labels_17:", dict(co_tag_cols))
print("co-box codes present in boxes_v2:", dict(co_box_codes))
print("pictures that would have no object class left (leave the OOI7 set):", boxless_after)
for e in examples:
    print("  e.g.", e)
