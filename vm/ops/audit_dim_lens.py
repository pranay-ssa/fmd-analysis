#!/usr/bin/env python3
"""Measure whether the crop contains the dim lens body, not just the bright blobs.

For each source image:
  * reproduce the current detection (t > 3, size >= 500, mean >= 15, retry 13)
  * take the centre of the largest kept blob as the seed
  * build the dim lens component at t > 1 and at t > 2 containing that seed
  * count how many of its pixels fall outside the crop window from the manifest
  * also report the dim component's own centre and offset from the crop centre

The dim component is the lens/cavity body that the mean gate rejects. A crop
that cuts it is cutting the ROI even when every annotation box is inside.

Read-only. CSV on stdout.
"""
from __future__ import annotations

import argparse
import csv
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
from PIL import Image
from scipy import ndimage

THRESHOLD, MIN_SIZE, MIN_MEAN, REC_MEAN = 3, 500, 15.0, 13.0
ROOT = "/data/FMD_Data_26082026/frozen_data_20261117/images"
CROPS = "/home/amd100-user/FMD_Data_26082026/frozen_data_20261117/crops"

COLS = ["basename", "tier", "blank", "dim_th", "dim_area", "dim_l", "dim_t", "dim_r", "dim_b",
        "dim_outside", "dim_outside_frac", "dim_offset_crop", "crop_l", "crop_t", "crop_r", "crop_b"]


def kept(img, floor):
    m = img > THRESHOLD
    lbl, _ = ndimage.label(m)
    sizes = np.bincount(lbl.ravel()); sizes[0] = 0
    sums = np.bincount(lbl.ravel(), weights=img.ravel()); sums[0] = 0.0
    means = np.divide(sums, sizes, out=np.zeros_like(sums, float), where=sizes > 0)
    keep = np.where((sizes >= MIN_SIZE) & (means >= floor))[0]
    if keep.size == 0:
        return None
    k = keep[np.argmax(sizes[keep])]
    sl = ndimage.find_objects(lbl)[k - 1]
    cy = (sl[0].start + sl[0].stop - 1) // 2
    cx = (sl[1].start + sl[1].stop - 1) // 2
    return cx, cy


def one(job):
    path, row = job
    name = os.path.basename(path)
    out = {c: "" for c in COLS}
    out.update({"basename": name, "blank": 0})
    try:
        img = np.array(Image.open(path).convert("L"))
    except Exception:  # noqa: BLE001
        out["tier"] = "error"
        return out
    seed = kept(img, MIN_MEAN)
    tier = "tier1"
    if seed is None:
        seed = kept(img, REC_MEAN)
        tier = "tier2"
    if seed is None:
        out.update({"tier": "blank", "blank": 1})
        return out
    out["tier"] = tier
    cx, cy = seed
    l, t, r, b = int(row["left"]), int(row["top"]), int(row["right"]), int(row["bottom"])
    out.update({"crop_l": l, "crop_t": t, "crop_r": r, "crop_b": b})
    for th in (1, 2):
        mask = img > th
        lbl, _ = ndimage.label(mask)
        lab = lbl[cy, cx]
        if lab == 0:
            continue
        ys, xs = np.where(lbl == lab)
        area = int(len(ys))
        bb = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
        outside = int(((xs < l) | (xs > r) | (ys < t) | (ys > b)).sum())
        if th == 1:
            out.update({"dim_th": 1, "dim_area": area,
                        "dim_l": bb[0], "dim_t": bb[1], "dim_r": bb[2], "dim_b": bb[3],
                        "dim_outside": outside,
                        "dim_outside_frac": round(outside / area, 6),
                        "dim_offset_crop": round(math.hypot((bb[0] + bb[2]) / 2 - (l + r) / 2,
                                                           (bb[1] + bb[3]) / 2 - (t + b) / 2), 1)})
        else:
            out.update({"dim_th2": 2, "dim_area2": area, "dim_outside2": outside})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--manifest", default=os.path.join(CROPS, "manifest.csv"))
    ap.add_argument("--list", default=os.path.join(CROPS, "_inputs", "sample50.txt"))
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    man = {r["basename"]: r for r in csv.DictReader(open(args.manifest))}
    wanted = [ln.strip() for ln in open(args.list) if ln.strip()]
    if args.limit:
        wanted = wanted[: args.limit]
    jobs = [(os.path.join(args.root, b), man[b]) for b in wanted if b in man]
    sys.stderr.write(f"jobs={len(jobs)} workers={args.workers}\n"); sys.stderr.flush()
    # keep the second threshold in the same CSV without widening COLS twice
    cols = COLS + ["dim_area2", "dim_outside2"]
    w = csv.DictWriter(sys.stdout, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    t0 = time.time(); done = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(one, j) for j in jobs]
        for fut in as_completed(futs):
            w.writerow(fut.result()); done += 1
            if done % 500 == 0:
                el = time.time() - t0
                sys.stderr.write(f"{done}/{len(jobs)} {el:.0f}s {done/el:.1f} img/s\n")
                sys.stderr.flush(); sys.stdout.flush()
    sys.stderr.write(f"done {done} in {time.time()-t0:.0f}s\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
