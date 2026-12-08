"""Census of the frozen OOI7 split against the store's box table. Read-only."""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

S = Path("/data/FMD_Data_26082026/frozen_data_20261117")
SPLIT = S / "splits/frozendata_split_ooi7_70_15_15/split.csv"
BOXES = S / "labels/boxes.csv"
LABELS = S / "splits/frozendata_split_ooi7_70_15_15/labels_7.csv"

split = {}
for r in csv.DictReader(open(SPLIT, newline="", encoding="utf-8-sig")):
    split[r["md5"].strip()] = r["split"].strip()
print("split rows:", len(split), Counter(split.values()))

cols = list(csv.DictReader(open(LABELS, newline="", encoding="utf-8-sig"), fieldnames=None).fieldnames or [])
with open(LABELS, newline="", encoding="utf-8-sig") as f:
    lab = list(csv.DictReader(f))
print("labels_7 rows:", len(lab), "columns:", lab[0].keys() if lab else None)
print("rows with no positive column:", sum(1 for r in lab if not any(
    r[c] not in ("0", "", None) for c in r if c.startswith(("P1_", "P2_", "P3_")))))

codes = Counter()
per_pic = defaultdict(Counter)
unknown = Counter()
for r in csv.DictReader(open(BOXES, newline="", encoding="utf-8-sig")):
    md5 = r["picture_key"].strip()
    if md5 not in split:
        continue
    code = r["code"].strip()
    codes[code] += 1
    per_pic[md5][code] += 1
print("box rows on split pictures:", sum(codes.values()), "on pictures:", len(per_pic))
print("codes:", codes.most_common(20))
zero = [m for m in split if m not in per_pic]
print("split pictures with NO box at all:", len(zero))
print("boxes per picture: min %d max %d" % (min(len(v) for v in per_pic.values()),
                                           max(len(v) for v in per_pic.values())))
by_split = Counter()
for m in zero:
    by_split[split[m]] += 1
print("no-box pictures by split:", dict(by_split))
