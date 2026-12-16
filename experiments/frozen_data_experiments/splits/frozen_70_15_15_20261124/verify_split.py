#!/usr/bin/env python3
"""Verify the 24 November frozen split against the 24 November dataset view.

Independent of the builder: it re-reads the view, rebuilds the eligible set and the
label matrix, re-runs the same stratified assignment from seed 42, and compares every
cell. Two tamper probes then prove the guards fire.

Usage: .venv/Scripts/python.exe <this file>
Writes verification.txt beside itself. Exit 0 only when every check passes.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from iterstrat.ml_stratifiers import MultilabelStratifiedShuffleSplit

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[4]
VIEW = ROOT / "run/frozen_store_20261124"
META = json.loads((HERE / "meta.json").read_text(encoding="utf-8"))

COLUMNS = [
    "P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC",
    "P2_FOV", "P1_PPM",
    "P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP",
]
CODE_IN_DATA = {c: ("F2_FOV" if c == "P2_FOV" else c) for c in COLUMNS}
EXCLUDED = {"P1_EBC", "P1_LR", "P1_TL", "P2_BSC", "P2_DS", "P1_SG"}
GATES = {
    "gate_foreign_matter": "P3_FM_MICRON_THRESHOLD",
    "gate_fiber": "P3_FIB_MICRON_THRESHOLD",
    "gate_extraneous_polymer": "P3_EP_MICRON_THRESHOLD",
    "gate_hema": "P3_HE_MICRON_THRESHOLD",
}
STANDALONE = {"P1_MPP", "P1_PPM", "P1_COC", "P2_FOV", "F2_FOV"}
GATE_CLASS = {"gate_foreign_matter": "P3_FM", "gate_fiber": "P3_FIB",
              "gate_extraneous_polymer": "P3_EP", "gate_hema": "P3_HE"}
SEED = 42

checks: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    checks.append((name, bool(ok), detail))


def md5_of(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def assign(X: np.ndarray) -> dict[int, str]:
    """The builder's assignment, recomputed: seed 42, test first, then val inside train+val."""
    ph = np.zeros((len(X), 1))
    kw = dict(n_splits=1, random_state=SEED)
    trainval, test = next(MultilabelStratifiedShuffleSplit(test_size=0.15, **kw).split(ph, X))
    train_rel, val_rel = next(
        MultilabelStratifiedShuffleSplit(test_size=0.15 / 0.85, **kw).split(ph[trainval], X[trainval]))
    out = {}
    for i in trainval[train_rel]:
        out[int(i)] = "train"
    for i in trainval[val_rel]:
        out[int(i)] = "val"
    for i in test:
        out[int(i)] = "test"
    return out


def main() -> None:
    man = read(VIEW / "manifest_v2.csv")
    tags = read(VIEW / "labels/tags_v2.csv")
    boxes = read(VIEW / "labels/boxes_v2.csv")
    split_rows = read(HERE / "split.csv")
    label_rows = read(HERE / "labels_17.csv")
    gate_rows = read(HERE / "gates_4.csv")

    kept = [m for m in man if m["record_status"] == "kept"]
    unmarked = {m["basename"] for m in kept if m["has_marks"] != "yes"}
    dropped = {m["basename"] for m in man if m["record_status"] == "duplicate_dropped"}
    addbacks = {m["basename"] for m in kept if m["record_source"] == "addback_20261124"}

    raw_lp = defaultdict(set)
    raw_box = defaultdict(set)
    for t in tags:
        if t["kind"] == "tag":
            raw_lp[t["basename"]].add(t["code"])
    for b in boxes:
        raw_box[b["basename"]].add(b["code"])

    pic = defaultdict(lambda: {"lp": set(), "box": set(), "gate": set()})
    standalone = {t["basename"] for t in tags
                  if t["kind"] == "tag" and t["code"] in STANDALONE}
    for t in tags:
        if t["basename"] in standalone:
            if t["kind"] == "tag" and t["code"] in STANDALONE:
                pic[t["basename"]]["lp"].add(t["code"])
            continue
        pic[t["basename"]]["gate" if t["kind"] == "gate" else "lp"].add(t["code"])
    for b in boxes:
        if b["basename"] in standalone:
            continue
        pic[b["basename"]]["box"].add(b["code"])

    # independent eligible set and label matrix
    eligible = {}
    for m in kept:
        if m["has_marks"] != "yes":
            continue
        p = pic[m["basename"]]
        row = [1 if (CODE_IN_DATA[c] in p["lp"] or CODE_IN_DATA[c] in p["box"]) else 0
               for c in COLUMNS]
        if any(row):
            eligible[m["picture_key"]] = (m["basename"], row)
    order = sorted(eligible.items(), key=lambda kv: (kv[0], kv[1][0]))
    X = np.array([v[1] for _, v in order], dtype=np.int8)
    # The split was assigned on the 24 November matrix and never re-stratified after the
    # standalone correction, so the seed-42 rerun is checked against the uncorrected view matrix.
    X_raw = np.array([[1 if (CODE_IN_DATA[c] in raw_lp[basename]
                            or CODE_IN_DATA[c] in raw_box[basename]) else 0
                       for c in COLUMNS]
                      for _, (basename, _) in order], dtype=np.int8)
    want = assign(X_raw)
    want_split = {(order[i][0], order[i][1][0]): want[i] for i in range(len(order))}

    # ---- population ---------------------------------------------------------
    check("split.csv holds 13,778 rows", len(split_rows) == 13_778, str(len(split_rows)))
    check("labels_17.csv holds 13,778 rows", len(label_rows) == 13_778, str(len(label_rows)))
    check("the table names the same pictures as split.csv",
          {(r["md5"], r["image_path"]) for r in split_rows}
          == {(r["md5"], r["image_path"]) for r in label_rows})
    check("no picture appears twice",
          len({r["md5"] for r in label_rows}) == len(label_rows),
          f"{len(label_rows)} rows, {len({r['md5'] for r in label_rows})} unique")
    check("picture set equals the recomputation from the view",
          {(r["md5"], r["image_path"]) for r in label_rows} == {(k, v[0]) for k, v in eligible.items()},
          f"table {len(label_rows)}, view {len(eligible)}")

    # ---- split --------------------------------------------------------------
    got = Counter(r["split"] for r in split_rows)
    check("every split value is train, val or test",
          set(got) == {"train", "val", "test"}, str(sorted(got)))
    check("split counts are 9,636 / 2,071 / 2,071",
          (got["train"], got["val"], got["test"]) == (9_636, 2_071, 2_071), str(dict(got)))
    check("split counts match meta.json",
          all(got[s] == META["split_counts"][s] for s in got), str(META["split_counts"]))
    for side, target in (("train", 70), ("val", 15), ("test", 15)):
        share = got[side] / len(split_rows) * 100
        check(f"{side} share within 1 point of {target}%", abs(share - target) <= 1,
              f"{share:.2f}%")
    differing = [r["image_path"] for r in split_rows
                 if want_split.get((r["md5"], r["image_path"])) != r["split"]]
    check("assignment equals a rerun of seed 42 on the 24 November matrix", not differing,
          f"{len(differing)} rows differ")

    # ---- labels -------------------------------------------------------------
    mismatched = []
    for r in label_rows:
        expect = eligible.get(r["md5"], (None, None))[1]
        got_row = [int(r[c]) for c in COLUMNS]
        if expect != got_row:
            mismatched.append(r["image_path"])
    check("every label cell matches the store", not mismatched, f"{len(mismatched)} mismatches")
    check("every row has at least one positive",
          all(any(int(r[c]) for c in COLUMNS) for r in label_rows))
    check("17 columns, all codes",
          [c for c in label_rows[0] if c not in ("md5", "image_path", "image_full_path", "split")]
          == COLUMNS,
          str([c for c in label_rows[0]
               if c not in ("md5", "image_path", "image_full_path", "split")]))
    root = META["images"]["root"].rstrip("/")
    wrong_path = [r["image_path"] for r in label_rows
                  if r["image_full_path"] != f"{root}/{r['image_path']}"]
    check("image_full_path is images.root plus image_path, every row", not wrong_path,
          f"{len(wrong_path)} wrong")
    check("no excluded class is a column", not (set(EXCLUDED) & set(COLUMNS)))
    totals = {c: sum(int(r[c]) for r in label_rows) for c in COLUMNS}
    recomputed = {c: int(X[:, j].sum()) for j, c in enumerate(COLUMNS)}
    check("class totals match the view", totals == recomputed,
          str({c: (totals[c], recomputed[c]) for c in COLUMNS if totals[c] != recomputed[c]}))
    check("class totals match meta.json", totals == META["class_totals"])

    # ---- exclusions ---------------------------------------------------------
    table_names = {r["image_path"] for r in label_rows}
    check("the 47 unmarked pictures are absent", not (table_names & unmarked),
          str(sorted(table_names & unmarked)[:5]))
    check("the four duplicate-dropped records are absent", not (table_names & dropped),
          str(sorted(table_names & dropped)))
    keepers = {r["kept"] for r in read(VIEW / "duplicates_8.csv")}
    check("the four duplicate keepers are present", keepers <= table_names,
          f"{len(keepers - table_names)} missing")
    check("all 147 add-backs are rows", addbacks <= table_names,
          f"{len(addbacks - table_names)} missing")
    check("Clear contributes no row", not any(
        m["is_clear_source"] == "yes" and m["has_marks"] != "yes"
        for m in kept if m["basename"] in table_names))

    # ---- gates --------------------------------------------------------------
    check("gates_4.csv holds 13,778 rows", len(gate_rows) == 13_778, str(len(gate_rows)))
    check("the gate table names the same pictures",
          {(r["md5"], r["image_path"]) for r in gate_rows}
          == {(r["md5"], r["image_path"]) for r in label_rows})
    gate_totals = {g: sum(int(r[g]) for r in gate_rows) for g in GATES}
    check("gate totals match the view",
          gate_totals == {g: sum(1 for r in gate_rows
                                 if GATES[g] in pic[r["image_path"]]["gate"]) for g in GATES},
          str(gate_totals))
    check("gate totals match meta.json", gate_totals == META["gate_totals"])
    leaks = [r["image_path"] for r in gate_rows for g in GATES
             if int(r[g]) and GATE_CLASS[g] not in pic[r["image_path"]]["box"]]
    check("a gate only sits on a picture of its class", not leaks, str(leaks[:5]))

    # ---- file evidence ------------------------------------------------------
    for name, digest in META["files"].items():
        check(f"{name} md5 matches meta.json", md5_of(HERE / name) == digest, digest)

    # ---- tamper probes ------------------------------------------------------
    tampered = [dict(r) for r in label_rows]
    victim = next(i for i, r in enumerate(tampered) if int(r["P2_BB"]) == 1)
    tampered[victim]["P2_BB"] = "0"
    caught = any([int(r[c]) for c in COLUMNS] != eligible[r["md5"]][1] for r in tampered)
    check("tamper probe: clearing one label cell is caught", caught)

    moved = [dict(r) for r in split_rows]
    moved[0]["split"] = "test" if moved[0]["split"] != "test" else "train"
    moved_diff = sum(1 for r in moved if want_split.get((r["md5"], r["image_path"])) != r["split"])
    check("tamper probe: moving one row to another split is caught", moved_diff == 1)

    failed = [c for c in checks if not c[1]]
    lines = [f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else "")
             for name, ok, detail in checks]
    lines.append("")
    lines.append(f"{len(checks) - len(failed)} passed, {len(failed)} failed")
    text = "\n".join(lines) + "\n"
    (HERE / "verification.txt").write_text(text, encoding="utf-8")
    print(text, end="")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
