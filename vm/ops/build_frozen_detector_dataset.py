"""Build the Experiment 2 part 2 detector dataset on the frozen OOI7 split.

Reads the frozen OOI7 split and the store's box table, writes one image symlink
and one YOLO label file per split picture, plus the two training lists.

Image and label names are the content md5. A split picture with no box gets an
empty label file, which YOLO reads as a background frame.

Usage:  python3 build_frozen_detector_dataset.py [--out DIR] [--force]
"""
import argparse
import csv
import json
import os
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

STORE = Path("/data/FMD_Data_26082026/frozen_data_20261117")
SPLIT = STORE / "splits/frozendata_split_ooi7_70_15_15/split.csv"
BOXES = STORE / "v2_20261124/labels/boxes.csv"
IMAGES = STORE / "images"
DEFAULT_OUT = Path("/data/FMD_Data_26082026/fmd_detector_frozen_ooi7_20261201")

# Same class order as fmd_detector_20261110, so the two datasets stay comparable.
CLASSES = ["Bubble", "Bubble Cluster", "Wet Package", "Fiber",
           "Extraneous Polymer", "HEMA", "Foreign Matter"]
CODE_TO_CLASS = {
    "P2_BB": 0,
    "P2_BC": 1,
    "P2_WP": 2,
    "P3_FIB": 3,
    "P3_EP": 4,
    "P3_HE": 5,
    "P3_FM": 6,
}
SPLITS = ("train", "val", "test")


def image_size(path):
    with open(path, "rb") as fh:
        head = fh.read(26)
    if head[:2] != b"BM":
        raise ValueError("not a BMP: {0}".format(path))
    width, height = struct.unpack("<ii", head[18:26])
    return width, height


def read_split():
    split = {}
    with SPLIT.open(newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            md5 = row["md5"].strip()
            part = row["split"].strip()
            if part not in SPLITS:
                raise SystemExit("unknown split {0!r} for {1}".format(part, md5))
            if md5 in split and split[md5][0] != part:
                raise SystemExit("{0} appears in two splits".format(md5))
            split[md5] = (part, row["image_path"].strip())
    return split


def read_boxes(split):
    boxes = defaultdict(list)
    skipped = Counter()
    outside = 0
    with BOXES.open(newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            md5 = row["picture_key"].strip()
            if md5 not in split:
                outside += 1
                continue
            code = row["code"].strip()
            cls = CODE_TO_CLASS.get(code)
            if cls is None:
                skipped[code] += 1
                continue
            try:
                x1 = float(row["xtl"]); y1 = float(row["ytl"])
                x2 = float(row["xbr"]); y2 = float(row["ybr"])
            except (TypeError, ValueError):
                skipped["bad_coords"] += 1
                continue
            if x2 <= x1 or y2 <= y1:
                skipped["zero_area"] += 1
                continue
            boxes[md5].append((cls, x1, y1, x2, y2))
    return boxes, skipped, outside


def build(out, force):
    if out.exists() and any(out.iterdir()) and not force:
        raise SystemExit("{0} already holds files; pass --force to rebuild".format(out))
    split = read_split()
    boxes, skipped, outside = read_boxes(split)

    for part in SPLITS:
        (out / "images" / part).mkdir(parents=True, exist_ok=True)
        (out / "labels" / part).mkdir(parents=True, exist_ok=True)

    missing = []
    has_boxes = Counter()
    empty = Counter()
    box_count = Counter()
    pics = defaultdict(set)
    rows = []

    seen_names = {}
    for i, (md5, (part, basename)) in enumerate(sorted(split.items()), 1):
        if basename in seen_names:
            raise SystemExit("basename collision: {0} and {1}".format(md5, seen_names[basename]))
        seen_names[basename] = md5
        src = IMAGES / basename
        if not src.is_file():
            missing.append(basename)
            continue
        width, height = image_size(src)

        img_link = out / "images" / part / (md5 + ".bmp")
        if not img_link.exists():
            os.symlink(str(src), str(img_link))

        lines = []
        present = set()
        for cls, x1, y1, x2, y2 in boxes.get(md5, []):
            x1 = max(0.0, min(float(width), x1)); x2 = max(0.0, min(float(width), x2))
            y1 = max(0.0, min(float(height), y1)); y2 = max(0.0, min(float(height), y2))
            if x2 <= x1 or y2 <= y1:
                continue
            cx = (x1 + x2) / 2.0 / width
            cy = (y1 + y2) / 2.0 / height
            w = (x2 - x1) / width
            h = (y2 - y1) / height
            lines.append("{0} {1:.6f} {2:.6f} {3:.6f} {4:.6f}".format(cls, cx, cy, w, h))
            present.add(CLASSES[cls])
            box_count[(part, CLASSES[cls])] += 1

        label_path = out / "labels" / part / (md5 + ".txt")
        label_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        if lines:
            has_boxes[part] += 1
            for name in present:
                pics[(part, name)].add(md5)
        else:
            empty[part] += 1

        rows.append([md5, part, len(lines), "|".join(sorted(present)), basename])
        if i % 2000 == 0:
            print("  {0}/{1}".format(i, len(split)), flush=True)

    if missing:
        raise SystemExit("{0} split pictures have no image file: {1}".format(
            len(missing), missing[:5]))

    with (out / "manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["md5", "split", "n_boxes", "classes", "source_basename"])
        writer.writerows(rows)

    names = "\n".join("  {0}: {1}".format(i, n) for i, n in enumerate(CLASSES))
    (out / "data_all.yaml").write_text(
        "path: {0}\ntrain: images/train\nval: images/val\ntest: images/test\n"
        "nc: {1}\nnames:\n{2}\n".format(out, len(CLASSES), names), encoding="utf-8")
    train_objects = [str(out / "images" / "train" / (md5 + ".bmp"))
                     for md5, (part, _) in sorted(split.items())
                     if part == "train" and (out / "labels" / "train" / (md5 + ".txt")).stat().st_size > 0]
    (out / "train_objects.txt").write_text("\n".join(train_objects) + "\n", encoding="utf-8")
    (out / "data_objects.yaml").write_text(
        "path: {0}\ntrain: train_objects.txt\nval: images/val\ntest: images/test\n"
        "nc: {1}\nnames:\n{2}\n".format(out, len(CLASSES), names), encoding="utf-8")

    counts = {
        "built": "2026-12-01",
        "split_csv": str(SPLIT),
        "boxes_csv": str(BOXES),
        "image_root": str(IMAGES),
        "output": str(out),
        "classes": CLASSES,
        "split_rows": {p: sum(1 for v in split.values() if v[0] == p) for p in SPLITS},
        "pictures_with_boxes": {p: has_boxes[p] for p in SPLITS},
        "pictures_with_empty_labels": {p: empty[p] for p in SPLITS},
        "per_class": {name: {p: {"pictures": len(pics[(p, name)]),
                                 "boxes": box_count[(p, name)]} for p in SPLITS}
                      for name in CLASSES},
        "skipped_codes": dict(sorted(skipped.items())),
        "boxes_outside_split": outside,
        "missing_images": missing,
        "train_objects": len(train_objects),
    }
    (out / "counts.json").write_text(json.dumps(counts, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: counts[k] for k in ("split_rows", "pictures_with_boxes",
                                             "pictures_with_empty_labels",
                                             "skipped_codes", "train_objects")}, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    build(Path(args.out), args.force)
