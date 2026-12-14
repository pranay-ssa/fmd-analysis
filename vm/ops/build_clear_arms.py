"""Build the two Clear arms on top of the published trainaug2 table.

Read-only on /data. Writes two new folders under /home/pranayp/frozen_data_experiments/splits/:

  frozen_lp10_70_15_15_trainaug2_negs_20261214
      10 columns; the 238 pictures that carry no label appended to TRAIN with all
      ten columns 0. Validation and test rows are copied byte for byte, so the
      test numbers stay comparable to the arms already run.

  frozen_lp10_70_15_15_trainaug2_clear_20261214
      11 columns (ten lens tags + CLEAR); the same 238 pictures split 70/15/15 by
      content hash, CLEAR=1 and the ten tags 0.

Checks before writing: every added picture resolves to exactly one file, its
content hash collides with no row in the base table, the base table still agrees
with its own meta.json, and every added path is readable.
"""
import csv
import hashlib
import json
import os
import random
import sys

ROOT = "/data/FMD_Data_26082026"
BASE_DIR = os.path.join(ROOT, "frozen_data_20261117", "splits",
                        "frozendata_split_lp10_70_15_15_trainaug2")
BASE_TABLE = os.path.join(BASE_DIR, "labels_10.csv")
BASE_META = os.path.join(BASE_DIR, "meta.json")
CLEAR_INF = "/home/pranayp/frozen_data_experiments/multilabel_lp10/clear_inference_20261214/results_baseline.csv"
OUT_ROOT = "/home/pranayp/frozen_data_experiments/splits"
NEGS = os.path.join(OUT_ROOT, "frozen_lp10_70_15_15_trainaug2_negs_20261214")
CLEAR = os.path.join(OUT_ROOT, "frozen_lp10_70_15_15_trainaug2_clear_20261214")
LP_COLUMNS = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL",
              "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"]
CLEAR_COLUMN = "CLEAR"
SPLIT_SHARES = (0.70, 0.15, 0.15)
SEED = 42


def md5_of(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    base_rows = list(csv.DictReader(open(BASE_TABLE, newline="", encoding="utf-8")))
    meta = json.loads(open(BASE_META, encoding="utf-8").read())
    base_md5 = md5_of(BASE_TABLE)
    print("base", BASE_TABLE, "md5", base_md5, "rows", len(base_rows))

    # 1. the base is still self-consistent
    splits = {s: sum(1 for r in base_rows if r["split"] == s) for s in ("train", "val", "test")}
    assert splits == meta["split_counts"], f"base split drift {splits} vs {meta['split_counts']}"
    for c in LP_COLUMNS:
        assert sum(int(r[c]) for r in base_rows) == meta["class_totals"][c], c
    print("base counts agree with meta.json")

    # 2. the 238 pictures, with the population they came from
    clear_rows = list(csv.DictReader(open(CLEAR_INF, newline="", encoding="utf-8")))
    added = [r for r in clear_rows if r["group"] in ("clear", "pristine_new")]
    groups = {g: sum(1 for r in added if r["group"] == g) for g in ("clear", "pristine_new")}
    print("population", len(added), groups)
    assert len(added) == 238 and groups == {"clear": 42, "pristine_new": 196}, groups

    # 3. resolve each to a file, hash it, and check the hash against the base table
    base_hashes = {r["md5"] for r in base_rows}
    resolved, collisions, missing = [], [], []
    for r in added:
        name = r["name"]
        want = ("frozen_data_20261117/images/" if r["group"] == "clear"
                else "frozen_data_20261117/PRISTINE_CONFIRMED/")
        candidates = [want + name,
                      ("frozen_data_20261117/PRISTINE_CONFIRMED/" if want.endswith("images/")
                       else "frozen_data_20261117/images/") + name]
        found = [c for c in candidates if os.path.isfile(os.path.join(ROOT, c))]
        if not found:
            missing.append(name)
            continue
        rel = found[0]
        digest = md5_of(os.path.join(ROOT, rel))
        if digest in base_hashes:
            collisions.append((name, rel, digest))
        resolved.append({"name": name, "group": r["group"], "image_path": rel,
                         "md5": digest})
    print("resolved", len(resolved), "| missing", len(missing), "| hash collisions", len(collisions))
    for m in missing[:5]:
        print("  MISSING", m)
    for c in collisions[:5]:
        print("  COLLISION", c)
    assert not missing and not collisions, "stop: added rows must resolve and not collide"
    unique = {a["md5"] for a in resolved}
    print("unique content hashes", len(unique), "of", len(resolved))
    assert len(unique) == len(resolved), "stop: the added set holds content duplicates"

    # 4. the split for the Clear arm, by content hash
    order = sorted(resolved, key=lambda x: x["md5"])
    random.Random(SEED).shuffle(order)
    n = len(order)
    n_train = round(n * SPLIT_SHARES[0])
    n_val = round(n * SPLIT_SHARES[1])
    assign = {}
    for i, row in enumerate(order):
        assign[row["md5"]] = ("train" if i < n_train
                              else "val" if i < n_train + n_val else "test")
    per_split = {s: sum(1 for v in assign.values() if v == s) for s in ("train", "val", "test")}
    print("clear arm assignment", per_split)

    def row_values(record, extra, cols):
        values = {c: "0" for c in cols}
        if extra:
            values[CLEAR_COLUMN] = "1"
        return values

    def write_arm(path, cols, name, assignment, extra_block):
        os.makedirs(path, exist_ok=False)
        table = os.path.join(path, f"labels_{len(cols)}.csv")
        with open(table, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh, lineterminator="\n")
            writer.writerow(["md5", "image_path", "image_full_path", "split"] + cols)
            for r in base_rows:
                writer.writerow([r["md5"], r["image_path"], r["image_full_path"], r["split"]]
                                + [r[c] for c in cols[:len(LP_COLUMNS)]]
                                + ([] if len(cols) == len(LP_COLUMNS) else
                                   [r.get(CLEAR_COLUMN, "0")]))
            for a in resolved:
                values = row_values(a, extra_block, cols)
                writer.writerow([a["md5"], a["image_path"], os.path.join(ROOT, a["image_path"]),
                                 assignment[a["md5"]]] + [values[c] for c in cols])
        rows = list(csv.DictReader(open(table, newline="", encoding="utf-8")))
        split_counts = {s: sum(1 for r in rows if r["split"] == s) for s in
                        ("train", "val", "test")}
        totals = {c: sum(int(r[c]) for r in rows) for c in cols}
        arm_meta = json.loads(json.dumps(meta))
        arm_meta.update({
            "name": name,
            "date": "2026-12-14",
            "assignment": ("base rows unchanged; 238 unlabelled pictures appended to train with "
                           "all ten tag columns 0" if not extra_block else
                           "base rows unchanged; 238 unlabelled pictures split 70/15/15 by content "
                           "hash, CLEAR 1 and the ten tag columns 0"),
            "parent": {"folder": os.path.basename(BASE_DIR), "labels_10.csv": base_md5},
            "columns": cols,
            "split_counts": split_counts,
            "class_totals": totals,
            "clear_arm": {"rule": ("CLEAR is a trained output introduced for this arm; the guide "
                                   "has no code for it" if extra_block else
                                   "no CLEAR column in this arm; the 238 rows are negatives for "
                                   "every tag"),
                          "pictures": len(resolved),
                          "store_clear": groups["clear"],
                          "pristine": groups["pristine_new"],
                          "split": per_split,
                          "seed": SEED,
                          "collisions": 0},
        })
        arm_meta["clear_arm"]["source"] = CLEAR_INF
        arm_meta["files"] = {os.path.basename(table): md5_of(table)}
        with open(os.path.join(path, "meta.json"), "w", encoding="utf-8") as fh:
            json.dump(arm_meta, fh, indent=1)
            fh.write("\n")
        with open(os.path.join(path, "README.md"), "w", encoding="utf-8") as fh:
            fh.write(f"""---
title: {name}
date: 2026-12-14
type: reference
status: active
where: {os.path.join(path, "README.md")}
---

# {name}

Built on `{os.path.basename(BASE_DIR)}` (labels md5 `{base_md5}`), which is left untouched.

- Rows: {len(rows)} ({split_counts['train']} train / {split_counts['val']} val / {split_counts['test']} test).
- Columns: {len(cols)}. {arm_meta['columns']}.
- Added pictures: {len(resolved)}, all carrying no label in the source annotation: {groups['clear']}
  from the frozen store and {groups['pristine_new']} from the pristine delivery.
- Placement: {json.dumps(per_split)} (content hash, seed {SEED}).
- Hash collisions with the base table: 0.
- Table md5: `{md5_of(table)}`.

The published split it derives from is read-only; this folder is the new arm and is identified
by the table md5 above.
""")
        print(f"wrote {path}: {len(rows)} rows {split_counts}")
        return split_counts, totals

    neg_splits, neg_totals = write_arm(NEGS, LP_COLUMNS, "frozen_lp10_trainaug2_negs_20261214",
                                       {a["md5"]: "train" for a in resolved}, False)
    clear_splits, clear_totals = write_arm(CLEAR, LP_COLUMNS + [CLEAR_COLUMN],
                                           "frozen_lp10_trainaug2_clear_20261214",
                                           assign, True)

    # 5. read back and prove the two invariants that matter
    for folder, cols, splits_want, expect_clear in (
            (NEGS, LP_COLUMNS, neg_splits, 0),
            (CLEAR, LP_COLUMNS + [CLEAR_COLUMN], clear_splits, 238)):
        table = os.path.join(folder, f"labels_{len(cols)}.csv")
        rows = list(csv.DictReader(open(table, newline="", encoding="utf-8")))
        assert len(rows) == 13343, len(rows)
        assert {s: sum(1 for r in rows if r["split"] == s) for s in
                ("train", "val", "test")} == splits_want
        if expect_clear:
            assert sum(int(r[CLEAR_COLUMN]) for r in rows) == expect_clear
        bad = [r["image_full_path"] for r in rows
               if not os.path.isfile(r["image_full_path"])]
        assert not bad, f"{len(bad)} paths unreadable, first {bad[:3]}"
        # the base rows must be identical, row for row, and in the same order
        assert [ (r["md5"], r["split"]) for r in rows[:len(base_rows)] ] == \
               [ (r["md5"], r["split"]) for r in base_rows ]
        print(f"readback ok {os.path.basename(folder)}: rows {len(rows)}, "
              f"paths all readable, base rows unchanged")

    print("\nnegatives arm", neg_splits, "| CLEAR", neg_totals.get(CLEAR_COLUMN, "n/a"))
    print("clear arm    ", clear_splits, "| CLEAR", clear_totals[CLEAR_COLUMN])


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print("STOP:", exc)
        sys.exit(2)
