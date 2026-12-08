#!/usr/bin/env python3
"""Copy the approved add-back pictures into the frozen store and verify each copy.

Read-only on the source tree; additive on the store. Never overwrites a file in
images/: an existing name with different content stops the run.

Input: CSV with basename, md5 (expected content hash), manifest_path (relative to the
image root). Output: JSON on stdout; checksums/addback_147.sha256 in the store.

Usage on the VM:
    ssh amd-a100-vm 'python3 - /tmp/addback_147.csv' < vm/ops/apply_addbacks_to_store.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path("/data/FMD_Data_26082026/fmd_temp_images")
STORE = Path("/data/FMD_Data_26082026/frozen_data_20261117")
IMAGES = STORE / "images"
SUMS = STORE / "checksums/addback_147.sha256"


def digests_of(path: Path) -> tuple[str, str]:
    md5 = hashlib.md5()
    sha = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            md5.update(chunk)
            sha.update(chunk)
    return md5.hexdigest(), sha.hexdigest()


def main() -> None:
    rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")))
    copied, already, conflicts, bad = [], [], [], []
    lines = []
    for r in rows:
        base, want = r["basename"], r["md5"]
        src = ROOT / r["manifest_path"]
        dst = IMAGES / base
        if not src.is_file():
            bad.append({"basename": base, "problem": "source missing"})
            continue
        if dst.exists():
            md5, _ = digests_of(dst)
            if md5 == want:
                already.append(base)
                continue
            conflicts.append({"basename": base, "on_disk": md5, "expected": want})
            continue
        shutil.copy2(src, dst)
        md5, sha = digests_of(dst)
        if md5 != want:
            bad.append({"basename": base, "problem": "md5 mismatch after copy",
                        "got": md5, "expected": want})
            continue
        copied.append(base)
        lines.append(f"{sha}  {base}")

    if copied:
        with SUMS.open("w", encoding="utf-8") as fh:
            fh.write("\n".join(sorted(lines)) + "\n")

    total = len(list(IMAGES.iterdir()))
    print(json.dumps({
        "asked": len(rows),
        "copied": len(copied),
        "already_present_identical": len(already),
        "conflicts": conflicts,
        "failed": bad,
        "images_in_store": total,
        "checksum_file": str(SUMS),
        "checksum_lines": len(lines),
    }, indent=1))
    if conflicts or bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
