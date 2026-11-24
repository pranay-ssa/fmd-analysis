#!/usr/bin/env python3
"""Parametric grid over the frozen crop detector.

One image load, four threshold labellings, then every (threshold, mean, size)
cell is evaluated from the same label image. Rows are printed as CSV on stdout.

Cells:
  main      t in {2,3,5,8} x m in {10,13,15,18}, s=500, recovery m-2
  size      t=3, m=15, s in {250,1000}, recovery 13
  recovery  t=3, m=15, s=500, recovery 10

Each row carries the content bbox so a local join can score window policies
and annotation containment without another pass over the images.

Usage:
    ssh amd-a100-vm 'python3 -' < vm/ops/eda_frozen_grid.py -- \
        --list .../sample50.txt --sample 3000 --seed 7 --workers 6 > grid.csv
"""
from __future__ import annotations

import argparse
import csv
import os
import random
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

COLS = ["cell", "t", "m", "s", "r", "basename", "tier", "blank",
        "content_top", "content_bottom", "content_left", "content_right",
        "content_w", "content_h", "n_blobs", "black_frac"]


def cells():
    out = []
    for t in (2, 3, 5, 8):
        for m in (10, 13, 15, 18):
            out.append((t, m, 500, max(3, m - 2)))
    out.append((3, 15, 250, 13))
    out.append((3, 15, 1000, 13))
    out.append((3, 15, 500, 10))
    # de-duplicate the (3,15,500,13) cell
    seen, uniq = set(), []
    for c in out:
        if c not in seen:
            seen.add(c); uniq.append(c)
    return uniq


def union_bbox(objs, keep):
    t = min(objs[k - 1][0].start for k in keep)
    b = max(objs[k - 1][0].stop - 1 for k in keep)
    l = min(objs[k - 1][1].start for k in keep)
    r = max(objs[k - 1][1].stop - 1 for k in keep)
    return t, b, l, r


def one(job):
    path, cells_list = job
    name = os.path.basename(path)
    try:
        img = np.array(Image.open(path).convert("L"))
    except Exception:  # noqa: BLE001
        return [{"basename": name, "cell": f"{t}-{m}-{s}-{r}", "t": t, "m": m,
                 "s": s, "r": r, "tier": "error", "blank": "error"}
                for t, m, s, r in cells_list]
    H, W = img.shape
    rows = []
    for t in sorted({c[0] for c in cells_list}):
        mask = img > t
        lbl, _ = ndimage.label(mask)
        sizes = np.bincount(lbl.ravel()); sizes[0] = 0
        sums = np.bincount(lbl.ravel(), weights=img.ravel()); sums[0] = 0.0
        means = np.divide(sums, sizes, out=np.zeros_like(sums, float),
                          where=sizes > 0)
        objs = ndimage.find_objects(lbl)
        black = float((img <= t).mean())
        for (ct, m, s, r) in cells_list:
            if ct != t:
                continue
            row = {"cell": f"{ct}-{m}-{s}-{r}", "t": ct, "m": m, "s": s, "r": r,
                   "basename": name, "n_blobs": 0,
                   "black_frac": round(black, 5),
                   "content_top": "", "content_bottom": "",
                   "content_left": "", "content_right": "",
                   "content_w": "", "content_h": ""}
            keep = np.where((sizes >= s) & (means >= m))[0]
            tier = "tier1"
            if keep.size == 0:
                keep = np.where((sizes >= s) & (means >= r))[0]
                tier = "tier2"
            if keep.size == 0:
                row.update({"tier": "blank", "blank": 1})
                rows.append(row); continue
            top, bot, left, right = union_bbox(objs, keep)
            if bot - top < MIN_CONTENT_ROWS or right - left < MIN_CONTENT_ROWS:
                row.update({"tier": "blank", "blank": 1})
                rows.append(row); continue
            row.update({"tier": tier, "blank": 0, "n_blobs": int(keep.size),
                        "content_top": top, "content_bottom": bot,
                        "content_left": left, "content_right": right,
                        "content_w": right - left + 1, "content_h": bot - top + 1})
            rows.append(row)
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--list", required=True)
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    wanted = [ln.strip() for ln in open(args.list) if ln.strip()]
    if args.sample and args.sample < len(wanted):
        wanted = sorted(random.Random(args.seed).sample(wanted, args.sample))
    files = [os.path.join(args.root, b) for b in wanted]
    cells_list = cells()
    sys.stderr.write(f"files={len(files)} cells={len(cells_list)} "
                     f"workers={args.workers}\n")
    sys.stderr.flush()

    out = csv.DictWriter(sys.stdout, fieldnames=COLS, extrasaction="ignore")
    out.writeheader()
    t0 = time.time(); done = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(one, (f, cells_list)) for f in files]
        for fut in as_completed(futs):
            for row in fut.result():
                out.writerow(row)
            done += 1
            if done % 250 == 0:
                el = time.time() - t0
                sys.stderr.write(f"{done}/{len(files)} {el:.0f}s "
                                 f"{done/el:.1f} img/s\n")
                sys.stderr.flush(); sys.stdout.flush()
    sys.stderr.write(f"done {done} in {time.time()-t0:.0f}s\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
