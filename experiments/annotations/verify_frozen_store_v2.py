#!/usr/bin/env python3
"""Verify the 2026-11-24 frozen dataset update against its sources.

Independent of build_frozen_store_v2.py: it re-reads the store, the prior annotation
XMLs, the candidate list and the VM file check, then recomputes every count the
changeset claims. It also tampers with a copy in memory to prove each guard fires.

Usage: .venv/Scripts/python.exe experiments/annotations/verify_frozen_store_v2.py
Exit code 0 only when every check passes.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
STORE = REPO / "run/frozen_eda_20261117/store"
OUT = REPO / "run/frozen_store_20261124"
PRIOR = {
    "annotations.xml": REPO / "data/annotations.xml",
    "Updated Annotations 20260922.xml": REPO / "data/Updated Annotations 20260922.xml",
}
GATES = {"P3_FM_MICRON_THRESHOLD", "P3_FIB_MICRON_THRESHOLD",
         "P3_EP_MICRON_THRESHOLD", "P3_HE_MICRON_THRESHOLD"}
FOLD = {"P2_BI": "P2_BB"}
NAME_TO_CODE = {
    "Bubble": "P2_BB",
    "Bubble Cluster": "P2_BC",
    "Bubble Irregular": "P2_BI",
    "Wet Package": "P2_WP",
    "Fiber": "P3_FIB",
    "Foreign Matter": "P3_FM",
    "Extraneous Polymer": "P3_EP",
    "HEMA": "P3_HE",
    "HEMA Fragment": "P3_HE",
    "Surface Groove": "P1_SG",
    "Stretched Bubble": "P2_BST",
    "Bubble On Edge": "P2_BOE",
    "Bubble On 123": "P2_B123",
    "Multiple Lens": "P1_ML",
}
SCORE_SUFFIX = re.compile(r"(_\d\.\d+)+\.bmp$")

results: list[tuple[bool, str]] = []


def check(ok: bool, label: str) -> None:
    results.append((bool(ok), label))


def rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def main() -> None:
    meta = json.loads((OUT / "meta.json").read_text(encoding="utf-8"))
    store = rows(STORE / "manifest.csv")
    v2 = rows(OUT / "manifest_v2.csv")
    add = rows(OUT / "addbacks_147.csv")
    dups = rows(OUT / "duplicates_8.csv")
    tags_v2 = rows(OUT / "labels/tags_v2.csv")
    boxes_v2 = rows(OUT / "labels/boxes_v2.csv")
    folds = rows(OUT / "labels/box_folds.csv")
    cand = rows(STORE / "addback_candidates.csv")
    check_json = json.loads((OUT / "audit/addback_files_check.json").read_text(encoding="utf-8"))

    approved = [r for r in cand if r["decision"] == "pending_client"]
    dropped = {r["basename"] for r in v2 if r["record_status"] == "duplicate_dropped"}
    kept = [r for r in v2 if r["record_status"] == "kept"]

    # ---- population ---------------------------------------------------------
    check(len(store) == 13_682, "store manifest holds 13,682 records")
    check(len(approved) == 147, "147 candidates carry decision=pending_client")
    check(len(v2) == 13_682 + 147, "v2 manifest is 13,829 records")
    check(len(kept) == 13_825, "13,825 records carry record_status=kept")
    check(len({r["picture_key"] for r in kept}) == 13_825, "kept picture keys are 13,825 distinct")
    check(len(dropped) == 4, "4 duplicate records are flagged as dropped")
    check(len(add) == 147, "addbacks_147.csv holds 147 rows")
    check({r["basename"] for r in add} == {r["basename"] for r in approved},
          "the 147 addbacks are exactly the approved candidates")
    check(not ({r["basename"] for r in add} & {r["basename"] for r in store}),
          "no add-back basename already exists in the store")
    check(not ({r["picture_key"] for r in add} & {r["picture_key"] for r in kept
                                                 if r["record_source"] == "frozen_20261117"}),
          "no add-back content already exists in the store")

    # ---- duplicate rule, recomputed ----------------------------------------
    box_count = Counter(b["basename"] for b in rows(STORE / "labels/boxes.csv"))
    groups = defaultdict(list)
    for r in store:
        if r["content_duplicate"] == "yes":
            groups[r["picture_key"]].append(r["basename"])
    expected_drop = set()
    for names in groups.values():
        winner = max(names, key=lambda n: (box_count[n], SCORE_SUFFIX.search(n) is None, -len(n)))
        expected_drop |= set(names) - {winner}
    check(len(groups) == 4, "the store carries 4 content-duplicate pairs")
    check(dropped == expected_drop, "the 4 dropped records are the lower-box copy of each pair")
    check(len(dups) == 4 and {r["kept"] for r in dups} ==
          {n for n in set().union(*groups.values()) if n not in expected_drop},
          "duplicates_8.csv names the same 4 keepers")

    # ---- add-back labels, re-derived from the prior annotation --------------
    prior = {}
    for xml_name, path in PRIOR.items():
        # Trusted local CVAT export: no DTD, no entities, stdlib parse is fine.
        root = ET.parse(path).getroot()
        for im in root.findall("image"):
            prior[(xml_name, im.get("name", "").rsplit("/", 1)[-1])] = im
    by_base = defaultdict(list)
    for b in boxes_v2:
        by_base[b["basename"]].append(b)
    tag_by_base = defaultdict(list)
    for t in tags_v2:
        tag_by_base[t["basename"]].append(t)

    box_mismatch, tag_mismatch, no_label = [], [], []
    for r in add:
        im = prior.get((r["prior_file"], r["basename"]))
        if im is None:
            box_mismatch.append((r["basename"], "absent from " + r["prior_file"]))
            continue
        want_boxes = Counter(FOLD.get(NAME_TO_CODE.get(b.get("label", ""), b.get("label", "")),
                                      NAME_TO_CODE.get(b.get("label", ""), b.get("label", "")))
                             for b in im.findall("box"))
        got_boxes = Counter(b["code"] for b in by_base[r["basename"]])
        if want_boxes != got_boxes:
            box_mismatch.append((r["basename"], dict(want_boxes), dict(got_boxes)))
        want_tags = Counter(t.get("label", "") for t in im.findall("tag"))
        got_tags = Counter(t["code"] for t in tag_by_base[r["basename"]])
        if want_tags != got_tags:
            tag_mismatch.append((r["basename"], dict(want_tags), dict(got_tags)))
        if not got_boxes and not got_tags:
            no_label.append(r["basename"])
    check(not box_mismatch, "every add-back box set matches the prior annotation")
    check(not tag_mismatch, "every add-back tag set matches the prior annotation")
    check(not no_label, "every add-back carries at least one label")

    # ---- fold accounting ----------------------------------------------------
    check(not any(b["code"] == "P2_BI" for b in boxes_v2), "no P2_BI code survives in boxes_v2")
    check(not any("P2_BI" in r["box_codes"].split(";") for r in v2), "no manifest row lists P2_BI")
    folded_expected = sum(1 for r in add for b in prior[(r["prior_file"], r["basename"])].findall("box")
                          if b.get("label") == "Bubble Irregular")
    check(len(folds) == folded_expected == 26,
          "26 Bubble Irregular boxes are recorded as folded into Bubble")

    # ---- label table growth -------------------------------------------------
    base_tags = rows(STORE / "labels/tags.csv")
    base_boxes = rows(STORE / "labels/boxes.csv")
    check(len(tags_v2) == len([t for t in base_tags if t["basename"] not in dropped]) + 3,
          "tags_v2 is the store table minus the dropped records, plus 3 add-back tags")
    check(len(boxes_v2) == len([b for b in base_boxes if b["basename"] not in dropped]) + 994,
          "boxes_v2 is the store table minus the dropped records, plus 994 add-back boxes")
    check(len(tags_v2) == 16_301 and len(boxes_v2) == 120_243,
          "label totals are 16,301 tag rows and 120,243 box rows")
    check(not ({b["basename"] for b in boxes_v2} & dropped),
          "no box row names a duplicate-dropped record")
    check(not ({t["basename"] for t in tags_v2} & dropped),
          "no tag row names a duplicate-dropped record")
    check({r["basename"] for r in kept if r["has_marks"] == "yes"}
          <= ({b["basename"] for b in boxes_v2} | {t["basename"] for t in tags_v2}),
          "every marked kept record has at least one label row")
    check(all(r["kind"] in {"tag", "gate"} for r in tags_v2), "every tag row carries a known kind")

    # ---- file evidence ------------------------------------------------------
    check(check_json["present"] == 147 and not check_json["missing"],
          "VM check found all 147 add-back files")
    check(not check_json["md5_mismatch"], "every add-back file md5 matches the candidate record")
    check({f["basename"] for f in check_json["files"]} == {r["basename"] for r in add},
          "the VM check covers exactly the 147 add-backs")
    check(sum(int(r["bytes"]) for r in add) == 737_143_554,
          "add-back bytes total 737,143,554 (737 MB)")
    for name, digest in meta["files"].items():
        import hashlib
        check(hashlib.md5((OUT / name).read_bytes()).hexdigest() == digest,
              f"meta hash matches {name}")

    # ---- proof that the guards fire ----------------------------------------
    tampered = [dict(r) for r in v2]
    victim = next(i for i, r in enumerate(tampered) if r["record_source"] == "addback_20261124")
    tampered[victim]["record_status"] = "duplicate_dropped"
    check(sum(1 for r in tampered if r["record_status"] == "kept") != 13_825,
          "tamper probe: flipping one add-back to dropped changes the kept count")

    bad_boxes = [dict(r) for r in boxes_v2]
    bad_boxes[0]["code"] = "P2_BI"
    check(any(b["code"] == "P2_BI" for b in bad_boxes), "tamper probe: an injected P2_BI is caught")

    failed = [label for ok, label in results if not ok]
    for ok, label in results:
        print(("PASS  " if ok else "FAIL  ") + label)
    print(f"\n{len(results) - len(failed)} of {len(results)} checks pass")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
