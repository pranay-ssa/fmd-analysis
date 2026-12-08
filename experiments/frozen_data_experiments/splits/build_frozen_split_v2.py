#!/usr/bin/env python3
"""Build the 70/15/15 split for the 24 November frozen dataset (13,825 pictures).

Same method as the 19 November split: iterative multi-label stratification, seed 42,
70/15/15, 17 class columns, Clear and the six classes under 200 pictures out of the
label space. Two things change:

  - the population: the 147 add-backs are in, and the 4 duplicate copies are already
    gone from the store view;
  - the column names: all 17 are codes, including the seven object classes that were
    previously named class_bubble and so on.

Inputs (read only):
    run/frozen_store_20261124/manifest_v2.csv
    run/frozen_store_20261124/labels/tags_v2.csv
    run/frozen_store_20261124/labels/boxes_v2.csv

Outputs, in experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124/:
    split.csv, labels_17.csv, gates_4.csv, meta.json

Usage: .venv/Scripts/python.exe experiments/frozen_data_experiments/splits/build_frozen_split_v2.py
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import numpy as np
from iterstrat.ml_stratifiers import MultilabelStratifiedShuffleSplit

ROOT = Path(__file__).resolve().parents[3]
VIEW = ROOT / "run/frozen_store_20261124"
# Where the pictures live on the shared A100 box. The split is read there and nowhere else:
# no teammate copies 69 GB of bitmaps, so the table carries the full path as a convenience
# next to the bare name. The bare name stays the key; this prefix can be regenerated.
IMAGES_ROOT = "/data/FMD_Data_26082026/frozen_data_20261117/images"
OUT = Path(__file__).resolve().parent / "frozen_70_15_15_20261124"
SEED = 42
RATIOS = {"train": 0.70, "val": 0.15, "test": 0.15}

# 17 class columns, all codes. Order is the trainer's output order: ten lens
# conditions first, then the seven object classes. F2_FOV in the export maps to
# the guide code P2_FOV.
COLUMNS = [
    "P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC",
    "P2_FOV", "P1_PPM",
    "P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP",
]
LP_COLUMNS = COLUMNS[:10]
OBJ_COLUMNS = COLUMNS[10:]
CODE_IN_DATA = {"P2_FOV": "F2_FOV"}          # guide code -> export code
for c in COLUMNS:
    CODE_IN_DATA.setdefault(c, c)

# Out of the label space: five LP classes and one object class, all under 200 pictures.
EXCLUDED = {
    "P1_EBC": ("Edge Bottle-Capped", "LP"),
    "P1_LR": ("Lens Rupture", "LP"),
    "P1_TL": ("Torn Lens", "LP"),
    "P2_BSC": ("Bubble Scatter", "LP"),
    "P2_DS": ("Dirty Strobe", "LP"),
    "P1_SG": ("Surface Groove", "OOI"),
}
GATES = {
    "gate_foreign_matter": "P3_FM_MICRON_THRESHOLD",
    "gate_fiber": "P3_FIB_MICRON_THRESHOLD",
    "gate_extraneous_polymer": "P3_EP_MICRON_THRESHOLD",
    "gate_hema": "P3_HE_MICRON_THRESHOLD",
}


def md5_of(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def read(name: str) -> list[dict]:
    with (VIEW / name).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main() -> None:
    man = read("manifest_v2.csv")
    tags = read("labels/tags_v2.csv")
    boxes = read("labels/boxes_v2.csv")

    kept = [m for m in man if m["record_status"] == "kept"]
    if len(kept) != 13_825:
        raise SystemExit(f"expected 13,825 kept records, got {len(kept)}")
    if len({m["picture_key"] for m in kept}) != len(kept):
        raise SystemExit("kept records carry a repeated picture_key")

    pic = defaultdict(lambda: {"lp": set(), "box": set(), "gate": set()})
    for t in tags:
        pic[t["basename"]]["gate" if t["kind"] == "gate" else "lp"].add(t["code"])
    for b in boxes:
        pic[b["basename"]]["box"].add(b["code"])

    unmarked = [m for m in kept if m["has_marks"] != "yes"]
    rows, no_positive = [], []
    for m in kept:
        name = m["basename"]
        if m["has_marks"] != "yes":
            continue
        p = pic[name]
        labels = [0] * len(COLUMNS)
        for j, col in enumerate(COLUMNS):
            code = CODE_IN_DATA[col]
            hit = code in p["lp"] or code in p["box"]
            labels[j] = 1 if hit else 0
        if not any(labels):
            no_positive.append((name, sorted(p["lp"] | p["box"])))
            continue
        rows.append({"md5": m["picture_key"], "image_path": name, "labels": labels})

    rows.sort(key=lambda r: (r["md5"], r["image_path"]))
    X = np.array([r["labels"] for r in rows], dtype=np.int8)
    ph = np.zeros((len(rows), 1))
    kw = dict(n_splits=1, random_state=SEED)
    trainval, test = next(MultilabelStratifiedShuffleSplit(test_size=RATIOS["test"], **kw).split(ph, X))
    val_fraction = RATIOS["val"] / (RATIOS["train"] + RATIOS["val"])
    train_rel, val_rel = next(
        MultilabelStratifiedShuffleSplit(test_size=val_fraction, **kw).split(ph[trainval], X[trainval]))

    split = {}
    for i in trainval[train_rel]:
        split[int(i)] = "train"
    for i in trainval[val_rel]:
        split[int(i)] = "val"
    for i in test:
        split[int(i)] = "test"

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "split.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["md5", "image_path", "image_full_path", "split"])
        for i, r in enumerate(rows):
            w.writerow([r["md5"], r["image_path"], f"{IMAGES_ROOT}/{r['image_path']}", split[i]])
    with (OUT / "labels_17.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["md5", "image_path", "image_full_path", "split"] + COLUMNS)
        for i, r in enumerate(rows):
            w.writerow([r["md5"], r["image_path"], f"{IMAGES_ROOT}/{r['image_path']}", split[i]]
                       + r["labels"])

    # the four gate flags ride along; they are not model columns
    gate_rows, gate_totals = [], Counter()
    for i, r in enumerate(rows):
        values = [1 if code in pic[r["image_path"]]["gate"] else 0 for code in GATES.values()]
        for name_, v in zip(GATES, values):
            gate_totals[name_] += v
        gate_rows.append([r["md5"], r["image_path"]] + values)
    with (OUT / "gates_4.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["md5", "image_path"] + list(GATES))
        w.writerows(gate_rows)

    counts = Counter(split.values())
    class_totals = {c: int(X[:, j].sum()) for j, c in enumerate(COLUMNS)}
    excluded_pictures = {
        code: sum(1 for m in kept
                  if code in pic[m["basename"]]["lp"] or code in pic[m["basename"]]["box"])
        for code in EXCLUDED
    }
    meta = {
        "name": "frozen_70_15_15_20261124",
        "date": str(date(2026, 11, 24)),
        "source_view": str(VIEW).replace("\\", "/"),
        "builder": "build_frozen_split_v2.py",
        "images": {
            "root": IMAGES_ROOT,
            "note": "image_full_path is root plus image_path, generated for the A100 box. The bare "
                    "name is the key; if the full path stops opening, join image_path to this root.",
        },
        "seed": SEED,
        "ratios": RATIOS,
        "strategy": "iterative multi-label stratification (iterstrat), 70/15/15",
        "population": {
            "records_in_view": len(man),
            "kept_records": len(kept),
            "unmarked_excluded": len(unmarked),
            "unmarked_clear_source": sum(1 for m in unmarked if m["is_clear_source"] == "yes"),
            "rows_with_no_kept_positive": len(no_positive),
            "rows": len(rows),
            "addbacks_included": sum(1 for m in kept if m["record_source"] == "addback_20261124"),
        },
        "columns": COLUMNS,
        "column_sources": {c: CODE_IN_DATA[c] for c in COLUMNS},
        "excluded_classes": {c: {"name": n, "kind": k, "pictures": excluded_pictures[c]}
                             for c, (n, k) in EXCLUDED.items()},
        "split_counts": {s: counts[s] for s in ("train", "val", "test")},
        "class_totals": class_totals,
        "gate_totals": {k: gate_totals[k] for k in GATES},
        "aux_columns": list(GATES),
        "gate_sources": dict(GATES),
        "files": {
            "split.csv": md5_of(OUT / "split.csv"),
            "labels_17.csv": md5_of(OUT / "labels_17.csv"),
            "gates_4.csv": md5_of(OUT / "gates_4.csv"),
        },
    }
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")

    print("rows", len(rows))
    print("split", {s: counts[s] for s in ("train", "val", "test")})
    print("shares", {s: round(counts[s] / len(rows) * 100, 2) for s in ("train", "val", "test")})
    print("unmarked excluded", len(unmarked), "| rows with no kept positive", len(no_positive))
    for c in COLUMNS:
        print(f"  {c:6s} {class_totals[c]:6d}")
    for k in GATES:
        print(f"  {k:28s} {gate_totals[k]}")
    for f, h in meta["files"].items():
        print(f"{f} md5 {h}")


if __name__ == "__main__":
    main()
