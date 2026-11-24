#!/usr/bin/env python3
"""Read-only crop EDA over the frozen image store.

Re-derives the preprocessing figures from the 2026-09-03 fixed-crop spec on the
frozen dataset (13,682 raw frames), without writing any crop:

  * frame size / mode / file bytes
  * pure-black share of the frame (the "60 to 75 percent border" claim)
  * detection tier (1 = mean >= 15, 2 = mean >= 13) and blank rate
  * content bbox and its offset from the frame centre
  * kept-blob count

The exact detection pass is copied from src/fixed_crop.py: THRESHOLD > 3,
scipy.ndimage.label, size >= 500 and blob mean >= 15, retry at mean >= 13,
content must span >= 100 rows and columns.

The class fit test is NOT done here: the content bbox is emitted per image so a
local join can place every per-class canonical window without a second VM pass.

Output: CSV on stdout, progress on stderr. Nothing is written on the VM.

Usage (piped, no script left on the box):
    ssh amd-a100-vm 'python3 -' < vm/ops/eda_frozen_crop.py > raw.csv

Optional: --limit N (smoke test), --workers N (default 6).
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

THRESHOLD = 3
MIN_BLOB_SIZE = 500
MIN_BLOB_MEAN = 15.0
RECOVERY_BLOB_MEAN = 13.0
MIN_CONTENT_ROWS = 100

ROOT = "/data/FMD_Data_26082026/frozen_data_20261117/images"
EXTS = {".bmp", ".tif", ".tiff", ".png"}

COLS = [
    "basename", "bytes", "width", "height", "black_frac", "tier", "blank",
    "content_top", "content_bottom", "content_left", "content_right",
    "content_w", "content_h", "off_x", "off_y", "blob_count",
    "outside_content_frac",
]


def content_bbox(img: np.ndarray, mean_floor: float, threshold: int = THRESHOLD):
    """(top, bot, left, right, blob_count) inclusive of kept blobs, or None."""
    H, W = img.shape
    mask = img > threshold
    lbl, _ = ndimage.label(mask)
    sizes = np.bincount(lbl.ravel())
    sizes[0] = 0
    sums = np.bincount(lbl.ravel(), weights=img.ravel())
    sums[0] = 0.0
    means = np.divide(sums, sizes, out=np.zeros_like(sums, float), where=sizes > 0)
    keep = np.where((sizes >= MIN_BLOB_SIZE) & (means >= mean_floor))[0]
    if keep.size == 0:
        return None
    km = np.isin(lbl, keep)
    rs = np.where(km.any(axis=1))[0]
    cs = np.where(km.any(axis=0))[0]
    if rs[-1] - rs[0] < MIN_CONTENT_ROWS or cs[-1] - cs[0] < MIN_CONTENT_ROWS:
        return None
    return int(rs[0]), int(rs[-1]), int(cs[0]), int(cs[-1]), int(keep.size)


def one_image(job):
    path, threshold = job
    name = os.path.basename(path)
    try:
        img = np.array(Image.open(path).convert("L"))
    except Exception as exc:  # noqa: BLE001
        return {"basename": name, "tier": "error", "blank": "error",
                "error": str(exc)[:80]}
    H, W = img.shape
    black_frac = float((img <= threshold).mean())

    bb = content_bbox(img, MIN_BLOB_MEAN, threshold)
    tier = "tier1"
    if bb is None:
        bb = content_bbox(img, RECOVERY_BLOB_MEAN, threshold)
        tier = "tier2"
    blank = bb is None

    row = {
        "basename": name,
        "bytes": os.path.getsize(path),
        "width": W, "height": H,
        "black_frac": round(black_frac, 5),
        "tier": tier,
        "blank": int(blank),
        "blob_count": 0,
        "content_top": "", "content_bottom": "", "content_left": "",
        "content_right": "", "content_w": "", "content_h": "",
        "off_x": "", "off_y": "", "outside_content_frac": "",
    }
    if bb is not None:
        t, b, l, r, nblob = bb
        cw, ch = r - l + 1, b - t + 1
        row.update({
            "content_top": t, "content_bottom": b,
            "content_left": l, "content_right": r,
            "content_w": cw, "content_h": ch,
            "blob_count": nblob,
            "off_x": round((l + r) / 2.0 - (W - 1) / 2.0, 1),
            "off_y": round((t + b) / 2.0 - (H - 1) / 2.0, 1),
            "outside_content_frac": round(1.0 - (cw * ch) / float(W * H), 5),
        })
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--sample", type=int, default=0,
                    help="random sample size; 0 = all files")
    ap.add_argument("--list", default="",
                    help="file of basenames, one per line; overrides --sample")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--threshold", type=int, default=THRESHOLD)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    files = sorted(
        str(p) for p in Path(args.root).iterdir()
        if p.suffix.lower() in EXTS and p.is_file()
    )
    if args.limit:
        files = files[: args.limit]
    if args.list:
        wanted = [ln.strip() for ln in open(args.list) if ln.strip()]
        by = {os.path.basename(f): f for f in files}
        files = [by[w] for w in wanted if w in by]
    elif args.sample and args.sample < len(files):
        import random
        files = sorted(random.Random(args.seed).sample(files, args.sample))
    sys.stderr.write(
        f"files={len(files)} workers={args.workers} thr={args.threshold} "
        f"seed={args.seed} root={args.root}\n")
    sys.stderr.flush()

    out = csv.DictWriter(sys.stdout, fieldnames=COLS, extrasaction="ignore")
    out.writeheader()
    t0 = time.time()
    done = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(one_image, (f, args.threshold)) for f in files]
        for fut in as_completed(futs):
            row = fut.result()
            out.writerow(row)
            done += 1
            if done % 500 == 0:
                el = time.time() - t0
                sys.stderr.write(f"{done}/{len(files)}  {el:.0f}s  "
                                 f"{done / el:.2f} img/s\n")
                sys.stderr.flush()
                sys.stdout.flush()
    sys.stderr.write(f"done {done} in {time.time() - t0:.0f}s\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
