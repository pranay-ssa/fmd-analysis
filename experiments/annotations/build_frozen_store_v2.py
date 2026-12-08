#!/usr/bin/env python3
"""Build the 2026-11-24 update to the frozen dataset: 147 add-backs in, 4 duplicate
records out.

The 2026-11-17 store is left untouched. This builder reads it and writes a changeset
plus a joined v2 view under run/frozen_store_20261124/:

    addbacks_147.csv            the 147 approved add-backs, in manifest columns
    duplicates_8.csv            the 4 content-duplicate pairs with the keep/drop call
    manifest_v2.csv             13,682 store rows + 147 add-backs, one record_status each
    labels/tags_v2.csv          store tags + the add-back tags
    labels/boxes_v2.csv         store boxes + the add-back boxes (Bubble Irregular folded)
    labels/box_folds.csv        the 26 boxes whose code is rewritten by the fold
    meta.json                   counts and file hashes
    audit/addback_files_check.json  VM check: presence, size, md5 of every add-back file

Rules applied:
  - Add-backs: the 147 rows of addback_candidates.csv with decision == pending_client,
    now approved by the client. Appended, never edited into the store manifest.
  - Duplicates: one record per content pair. Most boxes wins; on a tie the plain name
    (no `_0.xxxx` score suffix) wins. Source: the split already applies this rule, and
    docs/decisions/2026-11-17-addback-scope.md leaves the store copy open.
  - Bubble Irregular (P2_BI) folds into Bubble (P2_BB), the standing fold rule.

Usage: .venv/Scripts/python.exe experiments/annotations/build_frozen_store_v2.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
STORE = REPO / "run/frozen_eda_20261117/store"
OUT = REPO / "run/frozen_store_20261124"
AUDIT = OUT / "audit"
ADD_CHECK = AUDIT / "addback_files_check.json"

# The two previous annotation files that can carry an add-back. Names for the older
# library file, codes for the 22 September project file.
PRIOR_XML = {
    "annotations.xml": REPO / "data/annotations.xml",
    "Updated Annotations 20260922.xml": REPO / "data/Updated Annotations 20260922.xml",
}
GATES = {"P3_FM_MICRON_THRESHOLD", "P3_FIB_MICRON_THRESHOLD",
         "P3_EP_MICRON_THRESHOLD", "P3_HE_MICRON_THRESHOLD"}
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
FOLD = {"P2_BI": "P2_BB"}          # Bubble Irregular folds into Bubble
SCORE_SUFFIX = re.compile(r"(_\d\.\d+)+\.bmp$")

MANIFEST_FIELDS = [
    "picture_key", "basename", "bytes", "source_batch", "source_folder", "capture_date",
    "job_id", "has_marks", "n_tags", "tag_codes", "n_boxes", "box_codes", "gate_codes",
    "is_clear_source", "prev_annotation_status", "in_previous_annotation",
    "content_duplicate", "duplicate_of", "record_status", "record_source",
]


def md5_of(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def is_plain(name: str) -> bool:
    return SCORE_SUFFIX.search(name) is None


def pick_duplicate(names, box_count):
    """Most boxes wins; a tie goes to the plain name, then the shorter name."""
    return max(names, key=lambda n: (box_count[n], is_plain(n), -len(n)))


def read_prior_labels():
    """(xml name, basename) -> {'tags', 'boxes', 'job'} for both prior annotation files.

    Keyed per file: the candidate record names the file that won the label decision, and
    the boxes and tags must come from that same file, never from a merged first-wins view.
    """
    out = {}
    for xml_name, path in PRIOR_XML.items():
        # Trusted local CVAT export: no DTD, no entities, stdlib parse is fine.
        root = ET.parse(path).getroot()
        for im in root.findall("image"):
            base = im.get("name", "").rsplit("/", 1)[-1]
            tags = [t.get("label", "") for t in im.findall("tag")]
            boxes = []
            for b in im.findall("box"):
                code = NAME_TO_CODE.get(b.get("label", ""), b.get("label", ""))
                boxes.append((code, b.attrib))
            out[(xml_name, base)] = {"xml": xml_name, "tags": tags, "boxes": boxes,
                                     "job": root.findtext("meta/job/id") or ""}
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "labels").mkdir(exist_ok=True)
    AUDIT.mkdir(exist_ok=True)

    manifest = list(csv.DictReader((STORE / "manifest.csv").open(encoding="utf-8-sig")))
    tags = list(csv.DictReader((STORE / "labels/tags.csv").open(encoding="utf-8-sig")))
    boxes = list(csv.DictReader((STORE / "labels/boxes.csv").open(encoding="utf-8-sig")))
    cand = list(csv.DictReader((STORE / "addback_candidates.csv").open(encoding="utf-8-sig")))
    check = json.loads(ADD_CHECK.read_text(encoding="utf-8"))
    checked = {f["basename"]: f for f in check["files"]}

    assert len(manifest) == 13_682, len(manifest)
    assert check["present"] == 147 and not check["missing"], check["missing"]
    assert not check["md5_mismatch"], check["md5_mismatch"]

    # ---- duplicates: one record per content pair -----------------------------
    box_count = Counter(b["basename"] for b in boxes)
    pairs = defaultdict(list)
    for m in manifest:
        if m["content_duplicate"] == "yes":
            pairs[m["picture_key"]].append(m["basename"])
    assert len(pairs) == 4 and all(len(v) == 2 for v in pairs.values()), pairs

    dup_rows, drop = [], set()
    for key, names in sorted(pairs.items()):
        winner = pick_duplicate(names, box_count)
        drop.update(set(names) - {winner})
        dup_rows.append({
            "picture_key": key,
            "kept": winner,
            "dropped": "|".join(sorted(set(names) - {winner})),
            "kept_boxes": box_count[winner],
            "dropped_boxes": box_count[(set(names) - {winner}).pop()],
            "rule": "most boxes; tie goes to the plain name (no score suffix)"
                    if len({box_count[n] for n in names}) == 1 else "most boxes",
        })
    assert len(drop) == 4, drop

    # the split's own call must agree, or the dataset and the split disagree
    split_meta = json.loads((REPO / "experiments/frozen_data_experiments/splits/"
                             "frozen_70_15_15_20261119/meta.json").read_text(encoding="utf-8"))
    split_kept = {p["kept"] for p in split_meta["duplicate_pairs"]}
    assert {r["kept"] for r in dup_rows} == split_kept, (split_kept, dup_rows)

    # ---- add-backs: manifest rows, tags, boxes -------------------------------
    prior = read_prior_labels()
    approved = [r for r in cand if r["decision"] == "pending_client"]
    assert len(approved) == 147, len(approved)

    add_manifest, add_tags, add_boxes, folds = [], [], [], []
    for r in sorted(approved, key=lambda x: x["basename"]):
        base = r["basename"]
        src = prior[(r["prev_files"], base)]
        f = checked[base]
        folded_codes = sorted({FOLD.get(c, c) for c, _ in src["boxes"]})
        add_manifest.append({
            "picture_key": r["md5"],
            "basename": base,
            "bytes": f["bytes"],
            "source_batch": "addback_20261124",
            "source_folder": r["manifest_path"].split("/")[1],
            "capture_date": base[:8] if base[:8].isdigit() else "",
            "job_id": src["job"],
            "has_marks": "yes",
            "n_tags": len(src["tags"]),
            "tag_codes": ";".join(sorted({t for t in src["tags"] if t not in GATES})),
            "n_boxes": len(src["boxes"]),
            "box_codes": ";".join(folded_codes),
            "gate_codes": ";".join(sorted({t for t in src["tags"] if t in GATES})),
            "is_clear_source": "no",
            "prev_annotation_status": "addback",
            "in_previous_annotation": "yes",
            "content_duplicate": "no",
            "duplicate_of": "",
            "record_status": "kept",
            "record_source": "addback_20261124",
            "prior_file": src["xml"],
            "prior_label": r["prev_labels"],
        })
        for code, n in Counter(src["tags"]).items():
            add_tags.append({"picture_key": r["md5"], "basename": base, "code": code,
                             "kind": "gate" if code in GATES else "tag", "instances": n})
        for code, a in src["boxes"]:
            new_code = FOLD.get(code, code)
            add_boxes.append({
                "picture_key": r["md5"], "basename": base, "code": new_code,
                "xtl": a.get("xtl", ""), "ytl": a.get("ytl", ""),
                "xbr": a.get("xbr", ""), "ybr": a.get("ybr", ""),
                "rotation": a.get("rotation", "0"),
            })
            if new_code != code:
                folds.append({"picture_key": r["md5"], "basename": base,
                              "original_code": code, "code": new_code,
                              "reason": "Bubble Irregular folds into Bubble"})

    assert len(add_manifest) == 147
    assert len(add_boxes) == 994, len(add_boxes)
    assert len(add_tags) == 3, len(add_tags)
    assert all(r["has_marks"] == "yes" for r in add_manifest)
    assert not any(set(r["box_codes"].split(";")) & {"P2_BI"} for r in add_manifest)
    assert not ({r["picture_key"] for r in add_manifest} & {m["picture_key"] for m in manifest})

    # ---- v2 view ------------------------------------------------------------
    v2_manifest = []
    for m in manifest:
        row = dict(m)
        row["record_status"] = "duplicate_dropped" if m["basename"] in drop else "kept"
        row["record_source"] = "frozen_20261117"
        v2_manifest.append(row)
    v2_manifest += [{k: r.get(k, "") for k in MANIFEST_FIELDS} for r in add_manifest]

    kept = [r for r in v2_manifest if r["record_status"] == "kept"]
    assert len(v2_manifest) == 13_829, len(v2_manifest)
    assert len(kept) == 13_825, len(kept)
    assert len({r["picture_key"] for r in kept}) == 13_825

    rows_of = lambda xs, fields: [{k: r.get(k, "") for k in fields} for r in xs]  # noqa: E731

    def write(path: Path, fields, rows) -> None:
        with path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)

    write(OUT / "addbacks_147.csv", MANIFEST_FIELDS + ["prior_file", "prior_label"], add_manifest)
    write(OUT / "duplicates_8.csv", list(dup_rows[0]), dup_rows)
    write(OUT / "manifest_v2.csv", MANIFEST_FIELDS, rows_of(v2_manifest, MANIFEST_FIELDS))
    write(OUT / "labels/tags_addback.csv", ["picture_key", "basename", "code", "kind", "instances"], add_tags)
    tags_v2 = [t for t in tags if t["basename"] not in drop] + add_tags
    boxes_v2 = [b for b in boxes if b["basename"] not in drop] + add_boxes
    write(OUT / "labels/tags_v2.csv", list(tags[0]), tags_v2)
    write(OUT / "labels/boxes_addback.csv",
          ["picture_key", "basename", "code", "xtl", "ytl", "xbr", "ybr", "rotation"], add_boxes)
    write(OUT / "labels/boxes_v2.csv", list(boxes[0]), boxes_v2)
    write(OUT / "labels/box_folds.csv",
          ["picture_key", "basename", "original_code", "code", "reason"], folds)

    meta = {
        "name": "frozen_store_20261124",
        "date": "2026-11-24",
        "built_from": "run/frozen_eda_20261117/store",
        "approval": "docs/decisions/2026-11-24-addback-approval.md",
        "population": {
            "store_records_20261117": 13_682,
            "addbacks_added": len(add_manifest),
            "records_v2": len(v2_manifest),
            "duplicate_records_dropped": len(drop),
            "kept_v2": len(kept),
            "distinct_pictures_v2": len({r["picture_key"] for r in kept}),
        },
        "duplicate_rule": "one record per content pair: most boxes wins; on a tie the plain name wins",
        "labels": {
            "tags_v2": len(tags_v2),
            "boxes_v2": len(boxes_v2),
            "tags_dropped_with_duplicate_records": len(tags) - len([t for t in tags if t["basename"] not in drop]),
            "boxes_dropped_with_duplicate_records": len(boxes) - len([b for b in boxes if b["basename"] not in drop]),
            "tags_added": len(add_tags),
            "boxes_added": len(add_boxes),
        },
        "fold": FOLD,
        "addback_by_class": dict(Counter(
            c for r in add_manifest for c in r["box_codes"].split(";") if c)),
        "addback_tagged": dict(Counter(
            c for r in add_manifest for c in r["tag_codes"].split(";") if c)),
        "files": {
            "manifest_v2.csv": md5_of(OUT / "manifest_v2.csv"),
            "labels/tags_v2.csv": md5_of(OUT / "labels/tags_v2.csv"),
            "labels/boxes_v2.csv": md5_of(OUT / "labels/boxes_v2.csv"),
            "addbacks_147.csv": md5_of(OUT / "addbacks_147.csv"),
            "duplicates_8.csv": md5_of(OUT / "duplicates_8.csv"),
        },
    }
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")

    print(json.dumps(meta, indent=1))
    print("labels rows", len(tags_v2), "boxes rows", len(boxes_v2))


if __name__ == "__main__":
    main()
