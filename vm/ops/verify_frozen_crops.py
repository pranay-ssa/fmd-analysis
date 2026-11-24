#!/usr/bin/env python3
"""Verify a frozen single-size crop run.

Checks, in order:
  1. every expected basename has a manifest row and a crop file
  2. no extra crop files
  3. file size matches the manifest
  4. decoded crop shape matches out_w/out_h
  5. decoded pixel md5 matches pixel_md5 (file is intact)
  6. on a random sample, the crop equals the source slice exactly (pixel identity)

Usage (piped):
    cat vm/ops/verify_frozen_crops.py | ssh amd-a100-vm 'python3 -' -- --out ... --sample 350
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import sys

import numpy as np
from PIL import Image

SRC = "/data/FMD_Data_26082026/frozen_data_20261117/images"
OUT = "/home/amd100-user/FMD_Data_26082026/frozen_data_20261117/crops"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--manifest", default="")
    ap.add_argument("--list", default="")
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--pixel-sample", type=int, default=350)
    ap.add_argument("--limit", type=int, default=0,
                    help="check only the first N expected basenames (smoke test)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(argv)

    man = args.manifest or os.path.join(args.out, "manifest.csv")
    lst = args.list or os.path.join(args.out, "_inputs", "sample50.txt")
    wanted = [ln.strip() for ln in open(lst) if ln.strip()]
    if args.limit:
        wanted = wanted[: args.limit]
    rows = list(csv.DictReader(open(man)))
    by = {r["basename"]: r for r in rows}

    fails = []
    # 1. coverage
    missing_row = [b for b in wanted if b not in by]
    if missing_row:
        fails.append(f"{len(missing_row)} basenames without a manifest row")

    # 2/3/4/5. files
    files = {f for f in os.listdir(args.out)
             if os.path.isfile(os.path.join(args.out, f))
             and not f.endswith((".csv", ".json", ".log"))
             and not f.startswith(".")}
    extra = sorted(files - set(by))
    if extra:
        fails.append(f"{len(extra)} crop files not in manifest")

    size_bad = shape_bad = md5_bad = 0
    total_bytes = 0
    for i, r in enumerate(rows):
        p = os.path.join(args.out, r["basename"])
        if not os.path.exists(p):
            fails.append(f"missing crop {r['basename']}")
            continue
        size = os.path.getsize(p)
        total_bytes += size
        if size != int(r["crop_bytes"]):
            size_bad += 1
        a = np.array(Image.open(p).convert("L"))
        if a.shape != (int(r["out_h"]), int(r["out_w"])):
            shape_bad += 1
        if hashlib.md5(a.tobytes()).hexdigest() != r["pixel_md5"]:
            md5_bad += 1
        if (i + 1) % 2000 == 0:
            sys.stderr.write(f"checked {i+1}/{len(rows)}\n")
    for label, n in (("size", size_bad), ("shape", shape_bad), ("md5", md5_bad)):
        if n:
            fails.append(f"{n} crops with {label} mismatch")

    # 6. source slice identity on a sample
    pick = random.Random(args.seed).sample(rows, min(args.pixel_sample, len(rows)))
    slice_bad = 0
    for r in pick:
        b = r["basename"]
        src = np.array(Image.open(os.path.join(args.src, b)).convert("L"))
        top, bot = int(r["top"]), int(r["bottom"])
        left, right = int(r["left"]), int(r["right"])
        got = np.array(Image.open(os.path.join(args.out, b)).convert("L"))
        if src[top:bot + 1, left:right + 1].shape != got.shape or \
                not np.array_equal(src[top:bot + 1, left:right + 1], got):
            slice_bad += 1
    if slice_bad:
        fails.append(f"{slice_bad} sampled crops differ from the source slice")

    status = {}
    for r in rows:
        status[r["status"]] = status.get(r["status"], 0) + 1
    out = {
        "manifest_rows": len(rows), "expected": len(wanted),
        "missing_rows": len(missing_row), "extra_files": len(extra),
        "size_bad": size_bad, "shape_bad": shape_bad, "md5_bad": md5_bad,
        "source_slice_checked": len(pick), "source_slice_bad": slice_bad,
        "status_counts": status,
        "total_crop_bytes": total_bytes,
        "total_crop_gb": round(total_bytes / 1e9, 3),
        "failures": fails,
        "verdict": "PASS" if not fails else "FAIL",
    }
    print(json.dumps(out, indent=2))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
