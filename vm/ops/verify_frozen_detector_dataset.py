"""Independent check of the frozen OOI7 detector dataset.

Re-reads the split, the store box table and the per-picture label table, then
checks the built dataset against them. Exits non-zero on any mismatch.

Usage: python3 verify_frozen_detector_dataset.py [DATASET_DIR]
"""
import csv
import os
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

STORE = Path("/data/FMD_Data_26082026/frozen_data_20261117")
SPLIT = STORE / "splits/frozendata_split_ooi7_70_15_15/split.csv"
LABELS7 = STORE / "splits/frozendata_split_ooi7_70_15_15/labels_7.csv"
BOXES = STORE / "v2_20261124/labels/boxes.csv"
IMAGES = STORE / "images"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else
           "/data/FMD_Data_26082026/fmd_detector_frozen_ooi7_20261201")

CLASSES = ["Bubble", "Bubble Cluster", "Wet Package", "Fiber",
           "Extraneous Polymer", "HEMA", "Foreign Matter"]
CODE_TO_CLASS = {"P2_BB": 0, "P2_BC": 1, "P2_WP": 2, "P3_FIB": 3,
                 "P3_EP": 4, "P3_HE": 5, "P3_FM": 6}
COL_TO_CLASS = {"P2_BB": 0, "P2_BC": 1, "P2_WP": 2, "P3_FIB": 3,
                "P3_EP": 4, "P3_HE": 5, "P3_FM": 6}
SPLITS = ("train", "val", "test")

fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)
        print("FAIL:", msg)


split = {}
for r in csv.DictReader(open(SPLIT, newline="", encoding="utf-8-sig")):
    split[r["md5"].strip()] = (r["split"].strip(), r["image_path"].strip())
print("source split rows:", len(split), dict(Counter(v[0] for v in split.values())))

src_boxes = Counter()
src_pics = defaultdict(set)
for r in csv.DictReader(open(BOXES, newline="", encoding="utf-8-sig")):
    md5 = r["picture_key"].strip()
    if md5 not in split:
        continue
    cls = CODE_TO_CLASS.get(r["code"].strip())
    if cls is None:
        continue
    src_boxes[(split[md5][0], CLASSES[cls])] += 1
    src_pics[(split[md5][0], CLASSES[cls])].add(md5)
src_empty = Counter(p for m, (p, _) in split.items()
                    if m not in {r for r in src_pics.get((p, ""), set())})

# pictures with any box, per split, from the box table
anybox = defaultdict(set)
for r in csv.DictReader(open(BOXES, newline="", encoding="utf-8-sig")):
    md5 = r["picture_key"].strip()
    if md5 in split and r["code"].strip() in CODE_TO_CLASS:
        anybox[split[md5][0]].add(md5)

# per-picture positive columns, a second source for the picture counts
tab_pics = defaultdict(set)
for r in csv.DictReader(open(LABELS7, newline="", encoding="utf-8-sig")):
    md5 = r["md5"].strip()
    part = r["split"].strip()
    for col, cls in COL_TO_CLASS.items():
        if r[col].strip() not in ("0", "", None):
            tab_pics[(part, CLASSES[cls])].add(md5)

# --- built dataset -----------------------------------------------------------
img_count = Counter()
label_count = Counter()
for part in SPLITS:
    imgs = sorted(p.name for p in (OUT / "images" / part).iterdir())
    labs = sorted(p.name for p in (OUT / "labels" / part).iterdir())
    img_count[part] = len(imgs)
    label_count[part] = len(labs)
    check(len(imgs) == len(labs), "{0}: image/label count differ {1} vs {2}".format(part, len(imgs), len(labs)))
    check(set(os.path.splitext(i)[0] for i in imgs) == set(os.path.splitext(l)[0] for l in labs),
          "{0}: image and label stems differ".format(part))
    for name in imgs:
        link = OUT / "images" / part / name
        check(link.is_symlink(), "not a symlink: {0}".format(link))
        target = Path(os.path.realpath(link))
        check(target.is_file(), "dangling symlink: {0}".format(link))
        md5 = os.path.splitext(name)[0]
        check(md5 in split, "image not in split: {0}".format(name))
        if md5 in split:
            check(split[md5][0] == part, "image in wrong split: {0}".format(name))
            check(target.name == split[md5][1], "symlink target is not the split picture: {0}".format(name))

built_boxes = Counter()
built_pics = defaultdict(set)
built_empty = Counter()
for part in SPLITS:
    for p in (OUT / "labels" / part).iterdir():
        lines = [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if not lines:
            built_empty[part] += 1
        for ln in lines:
            f = ln.split()
            check(len(f) == 5, "label line not 5 fields: {0}".format(p.name))
            if len(f) != 5:
                continue
            cls = int(f[0])
            cx, cy, w, h = (float(x) for x in f[1:])
            check(0 <= cls < len(CLASSES), "class out of range in {0}".format(p.name))
            check(all(0.0 < v <= 1.0 for v in (cx, cy, w, h)),
                  "coord out of range in {0}: {1}".format(p.name, ln))
            check(w > 0 and h > 0, "zero size box in {0}".format(p.name))
            built_boxes[(part, CLASSES[cls])] += 1
            built_pics[(part, CLASSES[cls])].add(os.path.splitext(p.name)[0])

check(sum(img_count.values()) == len(split),
      "image total {0} != split rows {1}".format(sum(img_count.values()), len(split)))
for part in SPLITS:
    want = sum(1 for v in split.values() if v[0] == part)
    check(img_count[part] == want, "{0}: {1} images, split says {2}".format(part, img_count[part], want))
    check(built_empty[part] == want - len(anybox[part]),
          "{0}: {1} empty labels, expected {2}".format(part, built_empty[part], want - len(anybox[part])))

for part in SPLITS:
    for name in CLASSES:
        check(built_boxes[(part, name)] == src_boxes[(part, name)],
              "{0} {1}: {2} boxes built, source says {3}".format(part, name, built_boxes[(part, name)], src_boxes[(part, name)]))
        check(len(built_pics[(part, name)]) == len(src_pics[(part, name)]),
              "{0} {1}: {2} pictures built, box table says {3}".format(part, name, len(built_pics[(part, name)]), len(src_pics[(part, name)])))
        check(len(built_pics[(part, name)]) == len(tab_pics[(part, name)]),
              "{0} {1}: {2} pictures built, label table says {3}".format(part, name, len(built_pics[(part, name)]), len(tab_pics[(part, name)])))

train_objects = [ln for ln in (OUT / "train_objects.txt").read_text(encoding="utf-8").splitlines() if ln.strip()]
check(len(train_objects) == img_count["train"] - built_empty["train"],
      "train_objects.txt holds {0}, expected {1}".format(len(train_objects), img_count["train"] - built_empty["train"]))

print("\nimages:", dict(img_count))
print("empty labels:", dict(built_empty))
print("boxes per class, train:", {n: built_boxes[("train", n)] for n in CLASSES})
print("pictures per class, train:", {n: len(built_pics[("train", n)]) for n in CLASSES})
print("\nRESULT:", "PASS" if not fails else "FAIL ({0} checks)".format(len(fails)))
sys.exit(0 if not fails else 1)
