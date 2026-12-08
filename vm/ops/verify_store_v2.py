#!/usr/bin/env python3
"""Check the v2 dataset view against the store: every kept record has its picture.

Read-only. Inputs are the v2 manifest and label tables already on the box.
Prints JSON; exit 1 on any missing picture, size mismatch or orphan label row.

Usage on the VM:
    ssh amd-a100-vm 'python3 - ' < vm/ops/verify_store_v2.py
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

STORE = Path("/data/FMD_Data_26082026/frozen_data_20261117")
V2 = STORE / "v2_20261124"
IMAGES = STORE / "images"


def rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def main() -> None:
    man = rows(V2 / "manifest.csv")
    kept = [r for r in man if r["record_status"] == "kept"]
    dropped = [r for r in man if r["record_status"] == "duplicate_dropped"]
    boxes = rows(V2 / "labels/boxes.csv")
    tags = rows(V2 / "labels/tags.csv")

    missing, size_bad = [], []
    for r in kept:
        p = IMAGES / r["basename"]
        if not p.is_file():
            missing.append(r["basename"])
        elif r["bytes"] and p.stat().st_size != int(r["bytes"]):
            size_bad.append((r["basename"], p.stat().st_size, int(r["bytes"])))

    kept_names = {r["basename"] for r in kept}
    orphan_boxes = sorted({b["basename"] for b in boxes} - kept_names)
    orphan_tags = sorted({t["basename"] for t in tags} - kept_names)

    out = {
        "records": len(man),
        "kept": len(kept),
        "duplicate_dropped": len(dropped),
        "distinct_kept_keys": len({r["picture_key"] for r in kept}),
        "images_on_disk": sum(1 for _ in IMAGES.iterdir()),
        "missing_pictures": missing[:20],
        "missing_pictures_count": len(missing),
        "size_mismatch": size_bad[:20],
        "size_mismatch_count": len(size_bad),
        "box_rows": len(boxes),
        "tag_rows": len(tags),
        "orphan_label_pictures": len(orphan_boxes) + len(orphan_tags),
        "addback_records": sum(1 for r in kept if r["record_source"] == "addback_20261124"),
        "addback_with_no_label": sorted(
            {r["basename"] for r in kept if r["record_source"] == "addback_20261124"}
            - ({b["basename"] for b in boxes} | {t["basename"] for t in tags}))[:20],
        "class_pictures": dict(Counter(
            c for r in kept for c in r["box_codes"].split(";") if c)),
    }
    print(json.dumps(out, indent=1))
    ok = (not missing and not size_bad and not orphan_boxes and not orphan_tags
          and len(kept) == 13_825 and out["addback_records"] == 147
          and not out["addback_with_no_label"])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
