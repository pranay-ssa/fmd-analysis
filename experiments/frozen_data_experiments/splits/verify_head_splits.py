#!/usr/bin/env python3
"""Verify the two head splits against the 17-column split and the dataset view.

Independent of the builder. For each head split it recomputes the eligible rows, checks
that every label cell equals the parent's cell for that column, that every picture keeps
the parent's split, and that totals match the view. Two tamper probes per split prove the
guards fire. Writes verification.txt beside each split.

Usage: .venv/Scripts/python.exe experiments/frozen_data_experiments/splits/verify_head_splits.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
VIEW = REPO / "run/frozen_store_20261124"
PARENT = HERE / "frozen_70_15_15_20261124"

LP = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC",
      "P2_FOV", "P1_PPM"]
OOI = ["P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]
CODE = {c: ("F2_FOV" if c == "P2_FOV" else c) for c in LP + OOI}
STANDALONE = {"P1_MPP", "P1_PPM", "P1_COC", "P2_FOV", "F2_FOV"}
SPLITS = [("frozen_70_15_15_20261124_lp10", LP, "lp", False),
          ("frozen_70_15_15_20261124_ooi7", OOI, "box", True)]


def md5_of(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def main() -> None:
    parent_rows = read(PARENT / "labels_17.csv")
    parent = {r["image_path"]: r for r in parent_rows}
    parent_gates = {r["md5"]: r for r in read(PARENT / "gates_4.csv")}
    tags = read(VIEW / "labels/tags_v2.csv")
    boxes = read(VIEW / "labels/boxes_v2.csv")

    have = defaultdict(lambda: {"lp": set(), "box": set()})
    standalone = {t["basename"] for t in tags
                  if t["kind"] == "tag" and t["code"] in STANDALONE}
    for t in tags:
        if t["kind"] != "tag":
            continue
        if t["basename"] in standalone and t["code"] not in STANDALONE:
            continue
        have[t["basename"]]["lp"].add(t["code"])
    for b in boxes:
        if b["basename"] in standalone:
            continue
        have[b["basename"]]["box"].add(b["code"])

    failed_any = False
    for folder, columns, kind, with_gates in SPLITS:
        out = HERE / folder
        meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
        labels = read(out / f"labels_{len(columns)}.csv")
        split_rows = read(out / "split.csv")
        checks: list[tuple[str, bool, str]] = []

        def check(name: str, ok: bool, detail: str = "") -> None:
            checks.append((name, bool(ok), detail))

        eligible = {r["image_path"]: r for r in parent_rows
                    if any(CODE[c] in have[r["image_path"]][kind] for c in columns)}
        names = {r["image_path"] for r in labels}

        check(f"{folder} holds {len(eligible)} rows", len(labels) == len(eligible) == meta["population"]["kept_rows"],
              f"{len(labels)} / {len(eligible)}")
        check("split.csv names the same pictures as the label table",
              {(r["md5"], r["image_path"]) for r in split_rows}
              == {(r["md5"], r["image_path"]) for r in labels})
        check("no picture appears twice", len({r["md5"] for r in labels}) == len(labels))
        check("picture set equals the recomputation from the view", names == set(eligible),
              f"{len(names - set(eligible))} extra, {len(set(eligible) - names)} missing")
        check("columns are the head's own, in order",
              [c for c in labels[0]
               if c not in ("md5", "image_path", "image_full_path", "split")] == columns)
        root = meta["images"]["root"].rstrip("/")
        wrong_path = [r["image_path"] for r in labels
                      if r["image_full_path"] != f"{root}/{r['image_path']}"]
        check("image_full_path is images.root plus image_path, every row", not wrong_path,
              f"{len(wrong_path)} wrong")

        bad_cells = [r["image_path"] for r in labels
                     if any(int(r[c]) != int(parent[r["image_path"]][c]) for c in columns)]
        check("every label cell equals the parent's cell", not bad_cells, str(bad_cells[:3]))
        moved = [r["image_path"] for r in labels
                 if parent[r["image_path"]]["split"] != r["split"]]
        check("every picture keeps the parent's split", not moved, str(moved[:3]))
        check("every row has at least one positive",
              all(any(int(r[c]) for c in columns) for r in labels))

        got = Counter(r["split"] for r in labels)
        check("split counts match meta.json",
              all(got[s] == meta["split_counts"][s] for s in ("train", "val", "test")),
              str(dict(got)))
        for side, target in (("train", 70), ("val", 15), ("test", 15)):
            share = got[side] / len(labels) * 100
            check(f"{side} share within 1 point of {target}%", abs(share - target) <= 1,
                  f"{share:.2f}%")
        totals = {c: sum(int(r[c]) for r in labels) for c in columns}
        parent_totals = {c: sum(int(r[c]) for r in parent_rows) for c in columns}
        check("class totals equal the parent's totals for the same columns",
              totals == parent_totals,
              str({c: (totals[c], parent_totals[c]) for c in columns if totals[c] != parent_totals[c]}))
        check("class totals match meta.json", totals == meta["class_totals"])

        if with_gates:
            gates = {r["md5"]: r for r in read(out / "gates_4.csv")}
            check("gate table names the same pictures", set(gates) == {r["md5"] for r in labels})
            check("gate rows equal the parent's rows",
                  all(gates[m] == parent_gates[m] for m in gates))
        else:
            check("no gate table in a split with no gated class", not (out / "gates_4.csv").exists())

        for name, digest in meta["files"].items():
            check(f"{name} md5 matches meta.json", md5_of(out / name) == digest, digest)

        tampered = [dict(r) for r in labels]
        victim = next(i for i, r in enumerate(tampered) if int(r[columns[0]]) == 1)
        tampered[victim][columns[0]] = "0"
        check("tamper probe: clearing one cell is caught",
              any([int(r[c]) for c in columns] != [int(parent[r["image_path"]][c]) for c in columns]
                  for r in tampered))
        moved_rows = [dict(r) for r in labels]
        moved_rows[0]["split"] = "test" if moved_rows[0]["split"] != "test" else "train"
        check("tamper probe: moving one row is caught",
              sum(1 for r in moved_rows if parent[r["image_path"]]["split"] != r["split"]) == 1)

        failed = [c for c in checks if not c[1]]
        failed_any = failed_any or bool(failed)
        text = "\n".join([f"{'PASS' if ok else 'FAIL'}  {n}" + (f"  [{d}]" if d else "")
                          for n, ok, d in checks])
        text += f"\n\n{len(checks) - len(failed)} passed, {len(failed)} failed\n"
        (out / "verification.txt").write_text(text, encoding="utf-8")
        print(text)

    sys.exit(1 if failed_any else 0)


if __name__ == "__main__":
    main()
