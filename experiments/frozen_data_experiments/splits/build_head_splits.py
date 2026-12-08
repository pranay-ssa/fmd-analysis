#!/usr/bin/env python3
"""Build the two single-head splits: LP only (10 columns) and OOI only (7 columns).

Both are subsets of the 70/15/15 assignment already made on the 17 columns, so a picture
keeps the split it had. A row survives only if it carries at least one label in the head
being kept. Dropping the other head's columns without dropping the rows would leave
thousands of all-zero rows.

Inputs:
    frozen_70_15_15_20261124/{labels_17.csv, split.csv, gates_4.csv, meta.json}
    run/frozen_store_20261124/{manifest_v2.csv, labels/tags_v2.csv, labels/boxes_v2.csv}

Outputs:
    frozen_70_15_15_20261124_lp10/   labels_10.csv, split.csv, meta.json, README.md
    frozen_70_15_15_20261124_ooi7/   labels_7.csv,  split.csv, gates_4.csv, meta.json, README.md

Usage: .venv/Scripts/python.exe experiments/frozen_data_experiments/splits/build_head_splits.py
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PARENT = HERE / "frozen_70_15_15_20261124"
VIEW = REPO / "run/frozen_store_20261124"
IMAGES_ROOT = "/data/FMD_Data_26082026/frozen_data_20261117/images"

LP_COLUMNS = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC",
              "P2_FOV", "P1_PPM"]
OOI_COLUMNS = ["P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]
ALL_COLUMNS = LP_COLUMNS + OOI_COLUMNS
CODE_IN_DATA = {c: ("F2_FOV" if c == "P2_FOV" else c) for c in ALL_COLUMNS}


def md5_of(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def build(name: str, columns: list[str], kind: str, with_gates: bool) -> dict:
    """kind is 'lp' or 'box': which label table a picture's head labels come from."""
    parent_rows = read(PARENT / "labels_17.csv")
    tags = read(VIEW / "labels/tags_v2.csv")
    boxes = read(VIEW / "labels/boxes_v2.csv")

    have = defaultdict(lambda: {"lp": set(), "box": set()})
    for t in tags:
        if t["kind"] == "tag":
            have[t["basename"]]["lp"].add(t["code"])
    for b in boxes:
        have[b["basename"]]["box"].add(b["code"])

    out_dir = HERE / name
    out_dir.mkdir(parents=True, exist_ok=True)

    kept = []
    for r in parent_rows:
        source = have[r["image_path"]][kind]
        if not any(CODE_IN_DATA[c] in source for c in columns):
            continue
        kept.append(r)

    # the labels must be the parent's own cells, not a re-read of the annotation
    for r in kept:
        if any(int(r[c]) != (1 if CODE_IN_DATA[c] in have[r["image_path"]][kind] else 0)
               for c in columns):
            raise SystemExit(f"{r['image_path']}: label cell disagrees with the store")

    counts = Counter(r["split"] for r in kept)
    totals = {c: sum(int(r[c]) for r in kept) for c in columns}

    with (out_dir / f"labels_{len(columns)}.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["md5", "image_path", "image_full_path", "split"] + columns)
        for r in kept:
            w.writerow([r["md5"], r["image_path"], f"{IMAGES_ROOT}/{r['image_path']}", r["split"]]
                       + [int(r[c]) for c in columns])
    with (out_dir / "split.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["md5", "image_path", "image_full_path", "split"])
        for r in kept:
            w.writerow([r["md5"], r["image_path"], f"{IMAGES_ROOT}/{r['image_path']}", r["split"]])

    if with_gates:
        gate_rows = {r["md5"]: r for r in read(PARENT / "gates_4.csv")}
        gate_cols = [c for c in next(iter(gate_rows.values())) if c not in ("md5", "image_path")]
        with (out_dir / "gates_4.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["md5", "image_path"] + gate_cols)
            for r in kept:
                g = gate_rows[r["md5"]]
                w.writerow([r["md5"], r["image_path"]] + [g[c] for c in gate_cols])

    files = {"split.csv": md5_of(out_dir / "split.csv"),
             f"labels_{len(columns)}.csv": md5_of(out_dir / f"labels_{len(columns)}.csv")}
    if with_gates:
        files["gates_4.csv"] = md5_of(out_dir / "gates_4.csv")

    meta = {
        "name": name,
        "date": str(date(2026, 11, 24)),
        "head": "LP presentation tags" if kind == "lp" else "OOI object classes",
        "assignment": "subset of frozen_70_15_15_20261124: every picture keeps the split it "
                      "already had, and rows without a label in this head are dropped",
        "parent": {
            "folder": PARENT.name,
            "labels_17.csv": md5_of(PARENT / "labels_17.csv"),
            "split.csv": md5_of(PARENT / "split.csv"),
        },
        "images": {
            "root": IMAGES_ROOT,
            "note": "image_full_path is root plus image_path, generated for the A100 box. The bare "
                    "name is the key; if the full path stops opening, join image_path to this root.",
        },
        "population": {
            "parent_rows": len(parent_rows),
            "kept_rows": len(kept),
            "dropped_no_label_in_head": len(parent_rows) - len(kept),
        },
        "columns": columns,
        "column_sources": {c: CODE_IN_DATA[c] for c in columns},
        "split_counts": {s: counts[s] for s in ("train", "val", "test")},
        "class_totals": totals,
        "files": files,
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")

    print(f"{name}: rows {len(kept)} of {len(parent_rows)}",
          {s: counts[s] for s in ('train', 'val', 'test')})
    for c in columns:
        print(f"  {c:6s} {totals[c]:6d}")
    print(f"  labels_{len(columns)}.csv md5 {files[f'labels_{len(columns)}.csv']}")
    return meta


def main() -> None:
    build("frozen_70_15_15_20261124_lp10", LP_COLUMNS, "lp", with_gates=False)
    build("frozen_70_15_15_20261124_ooi7", OOI_COLUMNS, "box", with_gates=True)


if __name__ == "__main__":
    main()
