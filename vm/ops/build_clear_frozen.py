"""Build the Clear arm on the frozen (original) training set, as the lead asked.

Base: the published frozen LP10 split, read-only. Output: a new folder in the
pranayp tree with the ten tags plus CLEAR, the 238 unlabelled pictures split
70/15/15 by content hash. No augmented copies enter this table.

Two provenance facts drive the checks here:
  - The base folder's meta.json and verification.txt describe an older file: they
    claim labels md5 3a6b04ee..., the file on disk is bb63394a.... The table on
    disk is the post-ruling build (150 Dirty Camera cells and 1 Lens Off Center
    cell are 0 on pictures that carry a standalone tag), so the table is taken as
    the source of truth and the meta counts are checked, not trusted.
  - Its split.csv still names every picture and its side, so membership is
    verified against it.

Every added picture must resolve to one file, carry a content hash that appears
nowhere in the base, and be unique; every added path is checked readable.
"""
import csv
import hashlib
import json
import os
import random
import sys

ROOT = "/data/FMD_Data_26082026"
BASE_DIR = os.path.join(ROOT, "frozen_data_20261117", "splits", "frozendata_split_lp10_70_15_15")
BASE_TABLE = os.path.join(BASE_DIR, "labels_10.csv")
BASE_SPLIT_CSV = os.path.join(BASE_DIR, "split.csv")
BASE_META = os.path.join(BASE_DIR, "meta.json")
CLEAR_INF = "/home/pranayp/frozen_data_experiments/multilabel_lp10/clear_inference_20261214/results_baseline.csv"
OUT = "/home/pranayp/frozen_data_experiments/splits/frozen_lp10_70_15_15_clear_frozen_20261214"
LP = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL",
      "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"]
CLEAR_COLUMN = "CLEAR"
SEED = 42
SHARES = (0.70, 0.15, 0.15)


def md5_of(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    base = list(csv.DictReader(open(BASE_TABLE, newline="", encoding="utf-8")))
    meta = json.loads(open(BASE_META, encoding="utf-8").read())
    base_md5 = md5_of(BASE_TABLE)
    splits = {s: sum(1 for r in base if r["split"] == s) for s in ("train", "val", "test")}
    totals = {c: sum(int(r[c]) for r in base) for c in LP}
    print("base", BASE_TABLE, "md5", base_md5, "rows", len(base), splits)
    print("base meta claims md5", meta.get("files", {}).get("labels_10.csv"),
          "and totals", meta.get("class_totals"))
    stale = {c: (totals[c], meta["class_totals"].get(c)) for c in LP
             if totals[c] != meta["class_totals"].get(c)}
    print("base meta disagrees with the file on:", stale if stale else "nothing")

    assert splits == {"train": 6446, "val": 1397, "test": 1356}, splits
    zero_rows = [r for r in base if all(int(r[c]) == 0 for c in LP)]
    assert not zero_rows, f"{len(zero_rows)} all-zero rows in the base"

    # The base folder stores a bare filename in image_path and the absolute path in
    # image_full_path; the trainer resolves root / image_path. Normalise to the
    # root-relative form the augmented tables already use, and prove it resolves.
    normalised = 0
    for r in base:
        if "/" not in r["image_path"]:
            r["image_path"] = r["image_full_path"].replace(ROOT.rstrip("/") + "/", "", 1)
            normalised += 1
    unreadable = [r["image_path"] for r in base
                  if not os.path.isfile(os.path.join(ROOT, r["image_path"]))]
    print("image_path normalised to root-relative:", normalised,
          "| unreadable after normalising:", len(unreadable))
    assert not unreadable, f"base paths do not resolve, first {unreadable[:3]}"
    if os.path.isfile(BASE_SPLIT_CSV):
        split_of = {r["md5"]: r["split"] for r in csv.DictReader(
            open(BASE_SPLIT_CSV, newline="", encoding="utf-8"))}
        assert len(split_of) == len(base), "base split.csv row count differs"
        wrong = [r["md5"] for r in base if split_of.get(r["md5"]) != r["split"]]
        assert not wrong, f"{len(wrong)} rows disagree with the base split.csv"
        print("base split.csv agrees with every row")

    added = [r for r in csv.DictReader(open(CLEAR_INF, newline="", encoding="utf-8"))
             if r["group"] in ("clear", "pristine_new")]
    groups = {g: sum(1 for r in added if r["group"] == g) for g in ("clear", "pristine_new")}
    assert len(added) == 238 and groups == {"clear": 42, "pristine_new": 196}, groups
    print("population", len(added), groups)

    base_hashes = {r["md5"] for r in base}
    resolved, collisions, missing = [], [], []
    for r in added:
        first = ("frozen_data_20261117/images/" if r["group"] == "clear"
                 else "frozen_data_20261117/PRISTINE_CONFIRMED/")
        second = ("frozen_data_20261117/PRISTINE_CONFIRMED/" if r["group"] == "clear"
                  else "frozen_data_20261117/images/")
        found = [p for p in (first + r["name"], second + r["name"])
                 if os.path.isfile(os.path.join(ROOT, p))]
        if not found:
            missing.append(r["name"])
            continue
        rel = found[0]
        digest = md5_of(os.path.join(ROOT, rel))
        if digest in base_hashes:
            collisions.append((r["name"], digest))
        resolved.append({"md5": digest, "image_path": rel})
    print("resolved", len(resolved), "| missing", len(missing), "| collisions with base",
          len(collisions))
    assert not missing and not collisions, "stop: rows must resolve and not collide"
    unique = {r["md5"] for r in resolved}
    assert len(unique) == len(resolved), "stop: added set holds content duplicates"

    order = sorted(resolved, key=lambda x: x["md5"])
    random.Random(SEED).shuffle(order)
    n_train = round(len(order) * SHARES[0])
    n_val = round(len(order) * SHARES[1])
    assign = {}
    for i, row in enumerate(order):
        assign[row["md5"]] = ("train" if i < n_train
                              else "val" if i < n_train + n_val else "test")
    per_split = {s: sum(1 for v in assign.values() if v == s) for s in ("train", "val", "test")}
    print("assignment", per_split)

    os.makedirs(OUT, exist_ok=False)
    table = os.path.join(OUT, "labels_11.csv")
    cols = LP + [CLEAR_COLUMN]
    with open(table, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["md5", "image_path", "image_full_path", "split"] + cols)
        for r in base:
            w.writerow([r["md5"], r["image_path"], r["image_full_path"], r["split"]]
                       + [r[c] for c in LP] + ["0"])
        for a in resolved:
            w.writerow([a["md5"], a["image_path"], os.path.join(ROOT, a["image_path"]),
                        assign[a["md5"]]] + ["0"] * len(LP) + ["1"])

    rows = list(csv.DictReader(open(table, newline="", encoding="utf-8")))
    split_counts = {s: sum(1 for r in rows if r["split"] == s) for s in ("train", "val", "test")}
    new_totals = {c: sum(int(r[c]) for r in rows) for c in cols}
    arm_meta = {
        "name": os.path.basename(OUT),
        "date": "2026-12-14",
        "head": "LP presentation tags plus Clear, frozen training set only",
        "assignment": ("frozen LP10 rows unchanged; 238 unlabelled pictures split 70/15/15 by "
                       "content hash, CLEAR 1 and the ten tag columns 0; no augmented copy enters"),
        "parent": {"folder": os.path.basename(BASE_DIR), "labels_10.csv": base_md5},
        "images": {"root": ROOT,
                   "note": "image_path is root-relative; store pictures under "
                           "frozen_data_20261117/images, pristine under "
                           "frozen_data_20261117/PRISTINE_CONFIRMED"},
        "no_split_csv": ("the base folder's split.csv covers 9,199 rows and this table holds "
                         "9,437, so it is deliberately absent and the trainer skips it"),
        "columns": cols,
        "split_counts": split_counts,
        "class_totals": new_totals,
        "base_provenance": {
            "base_meta_claims_labels_md5": meta.get("files", {}).get("labels_10.csv"),
            "base_meta_claims_totals": meta.get("class_totals"),
            "table_on_disk_totals": totals,
            "difference": "the base file is the post-ruling build: 150 P2_DC and 1 P2_LOC cells "
                          "are 0 on pictures that carry P1_MPP, P1_PPM, P1_COC or P2_FOV, per "
                          "docs/decisions/2026-12-10-standalone-rule.md",
            "meta_and_verification_are_stale": True,
        },
        "clear_arm": {
            "rule": "CLEAR is a trained output; the guide has no code for it",
            "pictures": len(resolved), "store_clear": groups["clear"],
            "pristine": groups["pristine_new"], "split": per_split, "seed": SEED,
            "collisions": 0, "source": CLEAR_INF,
            "augmented": "excluded by instruction (lead, 14 December)",
        },
        "files": {os.path.basename(table): md5_of(table)},
    }
    with open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(arm_meta, fh, indent=1)
        fh.write("\n")
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(f"""---
title: {os.path.basename(OUT)}
date: 2026-12-14
type: reference
status: active
where: {os.path.join(OUT, "README.md")}
---

# {os.path.basename(OUT)}

Clear as an eleventh output on the frozen training set only, as the lead asked on 14 December:
"only do it in original train set, don't do augmented train set now".

- Base: `{os.path.basename(BASE_DIR)}`, labels md5 `{base_md5}`, read-only.
- Rows: {len(rows)} ({split_counts['train']} train / {split_counts['val']} val / {split_counts['test']} test).
- Added: {len(resolved)} unlabelled pictures ({groups['clear']} store, {groups['pristine_new']} pristine),
  split {json.dumps(per_split)} by content hash, seed {SEED}.
- Hash collisions with the base: 0. No augmented copy in the table.
- Table md5: `{md5_of(table)}`.

## The base folder's meta is stale

Its `meta.json` and `verification.txt` describe labels md5 `{meta.get('files', {}).get('labels_10.csv')}`
with P2_DC {meta['class_totals']['P2_DC']}; the file on disk is `{base_md5}` with P2_DC {totals['P2_DC']}.
The 151 cells that differ are all on pictures carrying a standalone tag, so the file follows the
10 December standalone rule and the meta was not regenerated. The table is taken as the source of
truth here and this folder's meta is written from it.
""")

    assert [(r["md5"], r["split"]) for r in rows[:len(base)]] == \
           [(r["md5"], r["split"]) for r in base]
    bad = [r["image_full_path"] for r in rows if not os.path.isfile(r["image_full_path"])]
    assert not bad, f"{len(bad)} unreadable, first {bad[:3]}"
    print(f"wrote {OUT}: {len(rows)} rows {split_counts} | CLEAR {new_totals[CLEAR_COLUMN]} "
          f"| md5 {md5_of(table)} | paths readable, base rows unchanged")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print("STOP:", exc)
        sys.exit(2)
