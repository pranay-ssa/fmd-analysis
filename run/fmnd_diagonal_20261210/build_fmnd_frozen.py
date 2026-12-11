"""FM&Debris diagonal measurement - frozen side (ticket 055).

Builds, under run/fmnd_diagonal_20261210/:
  objects_fmnd.csv      one row per FM&Debris object box, with its diagonal
  images_class.csv      one row per (image, class), largest diagonal + client tag
  images_wide.csv       one row per image carrying any of the four classes
  counts_fmnd.json      counts per class per split and for the union

Inputs (authority files, not re-derived here):
  run/frozen_store_20261124/labels/boxes_v2.csv
  experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124/{split.csv,gates_4.csv}

Run with: env -u PYTHONPATH .venv/Scripts/python.exe run/fmnd_diagonal_20261210/build_fmnd_frozen.py
"""

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "run" / "fmnd_diagonal_20261210"
BOXES = ROOT / "run" / "frozen_store_20261124" / "labels" / "boxes_v2.csv"
SPLIT_DIR = ROOT / "experiments" / "frozen_data_experiments" / "splits" / "frozen_70_15_15_20261124"
SPLIT = SPLIT_DIR / "split.csv"
GATES = SPLIT_DIR / "gates_4.csv"

SCALE_UM_PER_PX = 15.337
CUT_UM = 300.0
CUT_PX = CUT_UM / SCALE_UM_PER_PX
SPLITS = ["train", "val", "test"]

CLASSES = [
    ("P3_FM", "Foreign Matter", "gate_foreign_matter"),
    ("P3_FIB", "Fiber", "gate_fiber"),
    ("P3_EP", "Extraneous Polymer", "gate_extraneous_polymer"),
    ("P3_HE", "HEMA", "gate_hema"),
]
CODE_TO_NAME = {c: n for c, n, _ in CLASSES}
CODE_TO_GATE = {c: g for c, _, g in CLASSES}


def read_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    split_rows = read_rows(SPLIT)
    split_of = {r["md5"]: r["split"] for r in split_rows}
    path_of = {r["md5"]: r["image_full_path"] for r in split_rows}
    assert len(split_of) == len(split_rows) == 13778, len(split_rows)

    gate_rows = read_rows(GATES)
    gate_of = {r["md5"]: r for r in gate_rows}
    assert set(gate_of) == set(split_of)

    # object-level table
    objects: list[dict] = []
    per_image_class: dict[tuple[str, str], list[float]] = defaultdict(list)
    for r in read_rows(BOXES):
        code = r["code"]
        if code not in CODE_TO_NAME:
            continue
        w = abs(float(r["xbr"]) - float(r["xtl"]))
        h = abs(float(r["ybr"]) - float(r["ytl"]))
        d = math.hypot(w, h)
        md5 = r["picture_key"]
        per_image_class[(md5, code)].append(d)
        objects.append({
            "picture_key": md5,
            "basename": r["basename"],
            "class": CODE_TO_NAME[code],
            "code": code,
            "width_px": f"{w:.2f}",
            "height_px": f"{h:.2f}",
            "diagonal_px": f"{d:.4f}",
            "diagonal_um": f"{d * SCALE_UM_PER_PX:.3f}",
            "above_threshold": int(d > CUT_PX),
            "split": split_of.get(md5, ""),
            "image_full_path": path_of.get(md5, ""),
        })

    objects.sort(key=lambda o: (o["split"], o["picture_key"], o["code"], float(o["diagonal_px"])))
    with open(OUT / "objects_fmnd.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(objects[0].keys()))
        wr.writeheader()
        wr.writerows(objects)

    # image x class table
    ic_rows: list[dict] = []
    for (md5, code), diags in per_image_class.items():
        largest = max(diags)
        tag = int(gate_of[md5][CODE_TO_GATE[code]])
        above = int(largest > CUT_PX)
        ic_rows.append({
            "picture_key": md5,
            "image_full_path": path_of.get(md5, ""),
            "split": split_of.get(md5, ""),
            "class": CODE_TO_NAME[code],
            "code": code,
            "boxes_of_class": len(diags),
            "boxes_above": sum(1 for d in diags if d > CUT_PX),
            "boxes_below": sum(1 for d in diags if d <= CUT_PX),
            "largest_diagonal_px": f"{largest:.4f}",
            "largest_diagonal_um": f"{largest * SCALE_UM_PER_PX:.3f}",
            "above_threshold": above,
            "client_size_tag": tag,
            "tag_and_above": int(tag and above),
            "tag_and_below": int(tag and not above),
            "untagged_above": int((not tag) and above),
            "untagged_below": int((not tag) and not above),
        })
    ic_rows.sort(key=lambda r: (r["split"], r["picture_key"], r["code"]))
    with open(OUT / "images_class.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(ic_rows[0].keys()))
        wr.writeheader()
        wr.writerows(ic_rows)

    # wide table, one row per image carrying any of the four classes
    wide: dict[str, dict] = {}
    for r in ic_rows:
        row = wide.setdefault(r["picture_key"], {
            "picture_key": r["picture_key"],
            "image_full_path": r["image_full_path"],
            "split": r["split"],
            "classes_present": 0,
            "any_above": 0,
            "largest_diagonal_um": 0.0,
        })
        row["classes_present"] += 1
        row["any_above"] = max(row["any_above"], r["above_threshold"])
        row["largest_diagonal_um"] = max(row["largest_diagonal_um"], float(r["largest_diagonal_um"]))
        slug = {"P3_FM": "fm", "P3_FIB": "fib", "P3_EP": "ep", "P3_HE": "he"}[r["code"]]
        row[f"{slug}_present"] = 1
        row[f"{slug}_largest_um"] = r["largest_diagonal_um"]
        row[f"{slug}_above"] = r["above_threshold"]
        row[f"{slug}_tag"] = r["client_size_tag"]
    for row in wide.values():
        for slug in ["fm", "fib", "ep", "he"]:
            row.setdefault(f"{slug}_present", 0)
            row.setdefault(f"{slug}_largest_um", "")
            row.setdefault(f"{slug}_above", "")
            row.setdefault(f"{slug}_tag", "")
        row["largest_diagonal_um"] = f"{row['largest_diagonal_um']:.1f}"
    wide_rows = sorted(wide.values(), key=lambda r: (r["split"], r["picture_key"]))
    fields = ["picture_key", "image_full_path", "split", "classes_present", "any_above",
              "largest_diagonal_um"]
    for slug in ["fm", "fib", "ep", "he"]:
        fields += [f"{slug}_present", f"{slug}_largest_um", f"{slug}_above", f"{slug}_tag"]
    with open(OUT / "images_wide.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=fields)
        wr.writeheader()
        wr.writerows(wide_rows)

    # counts
    counts: dict = {
        "scale_um_per_px": SCALE_UM_PER_PX,
        "cut_um": CUT_UM,
        "cut_px": round(CUT_PX, 4),
        "population": "frozen labelled pictures, 13,778 rows (9,636 train / 2,071 val / 2,071 test)",
        "counting_unit": "image, once per class, measured by its largest box diagonal",
        "cut_note": "above means strictly greater than the cut; four decimals are published so the "
                    "flag can be reproduced from the file, and a box reading 300.000 microns can be "
                    "marginally over",
        "splits": {sp: sum(1 for r in split_rows if r["split"] == sp) for sp in SPLITS},
        "classes": {},
    }
    for code, name, _ in CLASSES:
        block = {}
        for sp in SPLITS:
            rows = [r for r in ic_rows if r["code"] == code and r["split"] == sp]
            block[sp] = {
                "images_with_class": len(rows),
                "above": sum(r["above_threshold"] for r in rows),
                "below": sum(1 - r["above_threshold"] for r in rows),
                "client_tagged": sum(r["client_size_tag"] for r in rows),
                "tagged_above": sum(r["tag_and_above"] for r in rows),
                "tagged_below": sum(r["tag_and_below"] for r in rows),
                "untagged_above": sum(r["untagged_above"] for r in rows),
                "untagged_below": sum(r["untagged_below"] for r in rows),
            }
        block["all"] = {
            k: sum(block[sp][k] for sp in SPLITS)
            for k in ["images_with_class", "above", "below", "client_tagged",
                      "tagged_above", "tagged_below", "untagged_above", "untagged_below"]
        }
        block["boxes"] = sum(1 for o in objects if o["code"] == code)
        block["boxes_above"] = sum(1 for o in objects if o["code"] == code and o["above_threshold"])
        block["boxes_below"] = block["boxes"] - block["boxes_above"]
        counts["classes"][name] = block

    union = {}
    for sp in SPLITS:
        rows = [r for r in wide_rows if r["split"] == sp]
        union[sp] = {
            "images": len(rows),
            "above": sum(int(r["any_above"]) for r in rows),
            "below": sum(1 - int(r["any_above"]) for r in rows),
            "two_or_more_classes": sum(1 for r in rows if int(r["classes_present"]) > 1),
        }
    union["all"] = {k: sum(union[sp][k] for sp in SPLITS) for k in union["train"]}
    counts["union_any_of_four"] = union
    counts["overlap_note"] = (
        "Per-class image counts sum to more than the union because a picture can carry "
        "several of the four classes."
    )

    with open(OUT / "counts_fmnd.json", "w", encoding="utf-8") as f:
        json.dump(counts, f, indent=1)

    print(f"cut_px {CUT_PX:.4f}")
    print(f"objects {len(objects)}  image-class rows {len(ic_rows)}  images {len(wide_rows)}")
    for name, block in counts["classes"].items():
        a = block["all"]
        print(f"{name:18} images {a['images_with_class']:5}  above {a['above']:5}  below {a['below']:5}"
              f"  tagged {a['client_tagged']:5}  untagged_above {a['untagged_above']:4}"
              f"  boxes {block['boxes']:5}")
    print("union", counts["union_any_of_four"])
    print("wrote", OUT)


if __name__ == "__main__":
    main()
