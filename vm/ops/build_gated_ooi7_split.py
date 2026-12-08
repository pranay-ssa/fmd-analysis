"""Build the OOI7 split that enforces the size-tag rule.

Rule (client, 2 December): a picture carrying at least one size-tagged instance of the four
gated debris classes belongs to train; a picture whose debris is entirely untagged belongs
to validation or test; the three packaging classes (Bubble, Bubble Cluster, Wet Package)
keep their existing assignment.

A tagged guard keeps every gated class measurable: up to GUARD_PER_CLASS pictures per gated
class, drawn in md5 order from the tagged group, half into validation and half into test.

Output: a new folder. The frozen OOI7 split is not modified.

Usage: python3 build_gated_ooi7_split.py [--guard 40] [--out DIR]
"""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

STORE = Path("/data/FMD_Data_26082026/frozen_data_20261117")
BASE = STORE / "splits/frozendata_split_ooi7_70_15_15"
LAB7 = BASE / "labels_7.csv"
TAGS = STORE / "v2_20261124/labels/tags.csv"
BOXES = STORE / "v2_20261124/labels/boxes.csv"
DEFAULT_OUT = STORE / "splits/frozendata_split_ooi7_gatedtrain_20261202"

GATE = {"P3_FM": "P3_FM_MICRON_THRESHOLD", "P3_FIB": "P3_FIB_MICRON_THRESHOLD",
        "P3_EP": "P3_EP_MICRON_THRESHOLD", "P3_HE": "P3_HE_MICRON_THRESHOLD"}
CLASSES = ["P2_BB", "P2_BC", "P2_WP", "P3_FM", "P3_FIB", "P3_EP", "P3_HE"]
SPLITS = ("train", "val", "test")


def md5_of(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--guard", type=int, default=40)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    rows = list(csv.DictReader(open(LAB7, newline="", encoding="utf-8-sig")))
    base_split = {r["md5"]: r["split"] for r in rows}
    path_by_md5 = {r["md5"]: r["image_path"] for r in rows}
    full_by_md5 = {r["md5"]: r["image_full_path"] for r in rows}

    tagged = set()
    tagged_by_class = defaultdict(set)
    for r in csv.DictReader(open(TAGS, newline="", encoding="utf-8-sig")):
        code = r["code"].strip()
        if r["kind"].strip() == "gate" and code in GATE.values():
            tagged.add(r["picture_key"].strip())
            tagged_by_class[code].add(r["picture_key"].strip())

    debris = defaultdict(set)
    for r in csv.DictReader(open(BOXES, newline="", encoding="utf-8-sig")):
        code = r["code"].strip()
        if code in GATE:
            debris[r["picture_key"].strip()].add(code)

    A = sorted(m for m in base_split if m in tagged)
    B = sorted(m for m in base_split if m in debris and m not in tagged)
    C = sorted(m for m in base_split if m not in debris)
    overlap = (set(A) & set(B)) | (set(A) & set(C)) | (set(B) & set(C))
    if overlap:
        raise SystemExit("groups overlap: {0}".format(len(overlap)))

    # tagged guard: per gated class, the first GUARD pictures in md5 order
    guard = set()
    guard_by_class = {}
    for code in ("P3_FM", "P3_FIB", "P3_EP", "P3_HE"):
        pick = [m for m in sorted(tagged_by_class[GATE[code]]) if m in base_split][:args.guard]
        guard_by_class[code] = len(pick)
        guard |= set(pick)
    guard = sorted(guard)
    guard_split = {m: ("val" if i % 2 == 0 else "test") for i, m in enumerate(guard)}

    assignment = {}
    for m in A:
        assignment[m] = guard_split.get(m, "train")
    for i, m in enumerate(B):
        assignment[m] = "val" if i % 2 == 0 else "test"
    for m in C:
        assignment[m] = base_split[m]

    group = {m: ("guard" if m in guard_split else "A") for m in A}
    group.update({m: "B" for m in B})
    group.update({m: "C" for m in C})

    with (out / "split.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["md5", "image_path", "image_full_path", "split", "group"])
        for m in sorted(assignment):
            w.writerow([m, path_by_md5[m], full_by_md5[m], assignment[m], group[m]])

    cols = ["P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]
    with (out / "labels_7.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["md5", "image_path", "image_full_path", "split"] + cols)
        for r in rows:
            m = r["md5"]
            w.writerow([m, r["image_path"], r["image_full_path"], assignment[m]] +
                       [r[c] for c in cols])

    # support tables
    def positives(m):
        return {c for c in cols if dict_rows[m][c].strip() not in ("0", "", None)}
    dict_rows = {r["md5"]: r for r in rows}
    pics = Counter()
    per_class = defaultdict(Counter)
    for m, part in assignment.items():
        pics[part] += 1
        for c in positives(m):
            per_class[c][part] += 1
    boxes = Counter()
    for r in csv.DictReader(open(BOXES, newline="", encoding="utf-8-sig")):
        m = r["picture_key"].strip()
        c = r["code"].strip()
        if m in assignment and c in cols:
            boxes[(assignment[m], c)] += 1

    meta = {
        "name": "frozen_ooi7_gatedtrain_20261202",
        "date": "2026-12-02",
        "rule": "size-tagged debris pictures train only, untagged debris pictures val/test, "
                "packaging classes keep the parent assignment",
        "guard_per_class": args.guard,
        "parent": {"folder": str(BASE), "labels_7.csv": md5_of(LAB7),
                   "split.csv": md5_of(BASE / "split.csv")},
        "boxes_csv": str(BOXES), "tags_csv": str(TAGS),
        "population": {"rows": len(assignment), "A_tagged": len(A), "B_untagged": len(B),
                       "C_no_debris": len(C), "guard": len(guard)},
        "split_counts": {p: pics[p] for p in SPLITS},
        "per_class_pictures": {c: {p: per_class[c][p] for p in SPLITS} for c in cols},
        "per_class_boxes": {c: {p: boxes[(p, c)] for p in SPLITS} for c in cols},
        "guard_by_class": guard_by_class,
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("population", "split_counts", "guard_by_class")}, indent=2))
    print("\nper-class pictures (train / val / test):")
    for c in cols:
        print("  {0:8s} {1:5d} {2:5d} {3:5d}".format(c, per_class[c]["train"],
                                                     per_class[c]["val"], per_class[c]["test"]))
    print("per-class boxes (train / val / test):")
    for c in cols:
        print("  {0:8s} {1:5d} {2:5d} {3:5d}".format(c, boxes[("train", c)],
                                                     boxes[("val", c)], boxes[("test", c)]))


if __name__ == "__main__":
    main()
