#!/usr/bin/env python3
"""Check that every add-back candidate file is present and unchanged in the image root.

Input: a CSV with columns basename, md5, manifest_path (paths relative to the image root).
Output: one JSON object on stdout. Read-only; writes nothing.

Usage on the VM:
    ssh amd-a100-vm 'python3 - /tmp/addback_147.csv' < vm/ops/check_addback_files.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path("/data/FMD_Data_26082026/fmd_temp_images")


def digests_of(path: Path) -> tuple[str, str, int]:
    md5 = hashlib.md5()
    sha = hashlib.sha256()
    size = 0
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            md5.update(chunk)
            sha.update(chunk)
            size += len(chunk)
    return md5.hexdigest(), sha.hexdigest(), size


def main() -> None:
    rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")))
    present, missing, bad = [], [], []
    for r in rows:
        path = ROOT / r["manifest_path"]
        if not path.is_file():
            missing.append(r["manifest_path"])
            continue
        md5, sha, size = digests_of(path)
        rec = {
            "basename": r["basename"],
            "manifest_path": r["manifest_path"],
            "bytes": size,
            "md5": md5,
            "md5_expected": r["md5"],
            "md5_match": md5 == r["md5"],
            "sha256": sha,
        }
        present.append(rec)
        if md5 != r["md5"]:
            bad.append(r["manifest_path"])
    print(json.dumps({
        "root": str(ROOT),
        "asked": len(rows),
        "present": len(present),
        "missing": missing,
        "md5_mismatch": bad,
        "files": present,
    }, indent=1))


if __name__ == "__main__":
    main()
