"""Diagonal size assessment for the four FM&Debris classes (FM, Fiber, EP, HEMA).

Measure: every annotated defect box is measured on its DIAGONAL,
    diag_px = hypot(xbr - xtl, ybr - ytl)
(rotation-invariant: a rotated rectangle has the same corner-to-corner length),
converted at 15.337 microns per pixel. Above threshold = diagonal > 300 microns
(19.5606 px); below = at or under.

Picture-level per class = the largest diagonal among that class's boxes on the picture
(user decision, 10 December).

Populations:
  frozen     the labelled originals; splits train/val/test; geometry boxes_v2.csv
  augmented  srikanth's delivery tables, pulled md5-verified (run/fmnd_study_20261210/vm)

Outputs: run/fmnd_study_20261210/counts_diagonal.json + printed tables.
Run: env -u PYTHONPATH .venv/Scripts/python.exe run/fmnd_study_20261210/diagonal_assessment.py
"""
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FROZEN_SPLITS = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
BOXES_FROZEN = ROOT / "run/frozen_store_20261124/labels/boxes_v2.csv"
VM = ROOT / "run/fmnd_study_20261210/vm"
OUT = ROOT / "run/fmnd_study_20261210/counts_diagonal.json"

SCALE = 15.337
CUT_PX = 300.0 / SCALE
CLASSES = ["P3_FM", "P3_FIB", "P3_EP", "P3_HE"]
GATE = {"P3_FM": "gate_foreign_matter", "P3_FIB": "gate_fiber",
        "P3_EP": "gate_extraneous_polymer", "P3_HE": "gate_hema"}


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def diag_px(r):
    return math.hypot(abs(float(r["xbr"]) - float(r["xtl"])),
                      abs(float(r["ybr"]) - float(r["ytl"])))


def dip(v):
    try:
        return float(v) >= 0.5
    except (TypeError, ValueError):
        return False


def assess(population, box_rows, split_of, gates, splits):
    """box_rows: iterable of dicts with keys _img, code, xtl, ytl, xbr, ybr.
    split_of(img), gates(img) -> dict of gate flags."""
    maxd = defaultdict(dict)          # image -> class -> max diagonal px
    boxes = {c: Counter() for c in CLASSES}
    for r in box_rows:
        code = r["code"]
        if code not in CLASSES:
            continue
        img, d = r["_img"], diag_px(r)
        boxes[code]["above" if d > CUT_PX else "below"] += 1
        if d > maxd[img].get(code, -1.0):
            maxd[img][code] = d

    per_class = {c: {s: Counter() for s in splits} for c in CLASSES}
    xtab = {c: {s: Counter() for s in splits} for c in CLASSES}
    combined = {s: Counter() for s in splits}
    for img, d in maxd.items():
        s = split_of(img)
        any_above = False
        g = gates.get(img, {})
        for c in CLASSES:
            if c not in d:
                continue
            above = d[c] > CUT_PX
            per_class[c][s]["above" if above else "below"] += 1
            if "total" in per_class[c]:
                per_class[c]["total"]["above" if above else "below"] += 1
            tag = dip(g.get(GATE[c]))
            xtab[c][s][f"tag{int(tag)}_diag{int(above)}"] += 1
            any_above = any_above or above
        combined[s]["above" if any_above else "below"] += 1
        if "total" in combined:
            combined["total"]["above" if any_above else "below"] += 1

    real = [s for s in splits if s != "total"]
    tot = Counter()
    for s in real:
        for c in CLASSES:
            tot.update(per_class[c][s])
    return {
        "images_with_any_4class_box": {
            s: {"above": combined[s]["above"], "below": combined[s]["below"],
                "images": combined[s]["above"] + combined[s]["below"]}
            for s in splits},
        "per_class": {c: {s: dict(per_class[c][s]) for s in splits} for c in CLASSES},
        "per_class_total": {c: dict(sum((per_class[c][s] for s in real), Counter()))
                            for c in CLASSES},
        "combined": {s: dict(combined[s]) for s in splits},
        "combined_total": dict(sum((combined[s] for s in real), Counter())),
        "boxes": {c: dict(boxes[c]) for c in CLASSES},
        "tag_vs_diagonal": {c: {s: dict(xtab[c][s]) for s in splits} for c in CLASSES},
        "pictures_with_boxes": len(maxd),
    }


# ---------------- frozen ----------------
split_of_md5 = {r["md5"]: r["split"] for r in read(FROZEN_SPLITS / "split.csv")}
gates_md5 = {r["md5"]: r for r in read(FROZEN_SPLITS / "gates_4.csv")}
assert all(k in split_of_md5 for k in gates_md5)
frozen_box_rows = list(read(BOXES_FROZEN))
for r in frozen_box_rows:
    r["_img"] = r["picture_key"]
frozen = assess("frozen", frozen_box_rows,
                split_of_md5.get, gates_md5, ["train", "val", "test", "total"])

# ---------------- augmented ----------------
aug_split = {r["image_path"]: r["split"] for r in read(VM / "labels_17_aug.csv")}
aug_gates = {r["image_path"]: r for r in read(VM / "gates_4_aug.csv")}
aug_box_rows = list(read(VM / "boxes.csv"))
for r in aug_box_rows:
    r["_img"] = r["image_path"]
aug = assess("augmented", aug_box_rows, aug_split.get, aug_gates,
             ["train", "val", "test", "total"])

# ---------------- whole dataset (populations are disjoint) ----------------
whole = {}
for c in CLASSES:
    whole[c] = {"above": frozen["per_class_total"][c].get("above", 0)
                       + aug["per_class_total"][c].get("above", 0),
                "below": frozen["per_class_total"][c].get("below", 0)
                       + aug["per_class_total"][c].get("below", 0)}
whole["combined"] = {"above": frozen["combined_total"].get("above", 0)
                             + aug["combined_total"].get("above", 0),
                     "below": frozen["combined_total"].get("below", 0)
                             + aug["combined_total"].get("below", 0)}
whole["images_with_any_4class_box"] = {
    "above": frozen["images_with_any_4class_box"]["total"]["above"]
             + aug["images_with_any_4class_box"]["total"]["above"],
    "below": frozen["images_with_any_4class_box"]["total"]["below"]
             + aug["images_with_any_4class_box"]["total"]["below"]}

result = {
    "parameters": {"scale_um_per_px": SCALE, "threshold_um": 300.0,
                   "cut_px": CUT_PX, "measure": "diagonal hypot(xbr-xtl, ybr-ytl)",
                   "picture_rule": "largest diagonal per class"},
    "frozen": frozen, "augmented": aug, "whole": whole,
}
OUT.write_text(json.dumps(result, indent=1), encoding="utf-8")

# ---------------- print ----------------
def line(c, s, d):
    a, b = d.get("above", 0), d.get("below", 0)
    return f"{c:7s} {s:5s} {a + b:6d} {a:6d} {b:6d}"

print(f"DIAGONAL MEASURE - scale {SCALE} um/px, cut {CUT_PX:.4f} px (300 um)\n")
print("FROZEN - picture level (images with >=1 box of the class)")
print("class   split  images  above  below")
for c in CLASSES:
    for s in ["train", "val", "test", "total"]:
        print(line(c, s, frozen["per_class"][c][s]))
print("\nFROZEN - FM&D combined (images with >=1 of the four classes)")
print("split  images  above  below")
for s in ["train", "val", "test", "total"]:
    a, b = frozen["combined"][s]["above"], frozen["combined"][s]["below"]
    print(f"{s:5s} {a + b:6d} {a:6d} {b:6d}")

print("\nAUGMENTED - picture level (5,642 copies, all train)")
print("class   split  images  above  below")
for c in CLASSES:
    for s in ["train", "total"]:
        print(line(c, s, aug["per_class"][c][s]))
print("\nAUGMENTED - FM&D combined")
for s in ["train", "total"]:
    a, b = aug["combined"][s]["above"], aug["combined"][s]["below"]
    print(f"{s:5s} {a + b:6d} {a:6d} {b:6d}")

print("\nWHOLE DATASET - picture level (frozen + augmented, disjoint sets)")
print("class       above  below  images")
for c in CLASSES:
    a, b = whole[c]["above"], whole[c]["below"]
    print(f"{c:7s} {a:7d} {b:6d} {a + b:7d}")
a, b = whole["combined"]["above"], whole["combined"]["below"]
print(f"FM&D     {a:7d} {b:6d} {a + b:7d}")

print("\nBOX LEVEL (objects, not pictures)")
print("class   frozen above/below   augmented above/below")
for c in CLASSES:
    f, g = frozen["boxes"][c], aug["boxes"][c]
    print(f"{c:7s} {f.get('above', 0):6d} / {f.get('below', 0):6d}   "
          f"{g.get('above', 0):6d} / {g.get('below', 0):6d}")

print("\nTAG vs DIAGONAL (picture level, frozen total; tag = client longest-side flag)")
print("class   tag0_diag0 tag0_diag1 tag1_diag0 tag1_diag1")
for c in CLASSES:
    x = Counter()
    for s in ["train", "val", "test"]:
        x.update(frozen["tag_vs_diagonal"][c][s])
    print(f"{c:7s} {x.get('tag0_diag0', 0):9d} {x.get('tag0_diag1', 0):9d} "
          f"{x.get('tag1_diag0', 0):9d} {x.get('tag1_diag1', 0):9d}")

print("\nTAG vs DIAGONAL (picture level, augmented; tag inherited from the source)")
print("class   tag0_diag0 tag0_diag1 tag1_diag0 tag1_diag1")
for c in CLASSES:
    x = Counter()
    for s in ["train"]:
        x.update(aug["tag_vs_diagonal"][c][s])
    print(f"{c:7s} {x.get('tag0_diag0', 0):9d} {x.get('tag0_diag1', 0):9d} "
          f"{x.get('tag1_diag0', 0):9d} {x.get('tag1_diag1', 0):9d}")

print(f"\nsaved {OUT}")
