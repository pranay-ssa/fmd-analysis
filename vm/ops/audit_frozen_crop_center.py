#!/usr/bin/env python3
"""Audit the frozen single-size crops for the off-centre / stray-blob failure.

For each source image:
  * detect kept blobs at t=3 (size >= 500, mean >= 15, retry at 13)
  * main blob = largest kept blob
  * union box = union of all kept blobs (what the window was centred on)
  * shift = distance between main-blob centre and union-box centre
  * inflation = union box area / main box area (how far a stray blob stretched it)
  * second kept blob: area and distance from the main blob
  * crop window from the run manifest
  * main offset from the crop centre, and whether the main blob is fully inside
  * lit fraction of the discarded ring (source outside the crop, pixel > 3)
    which is the old border-assert drift check

Read-only. CSV on stdout.

Usage:
    cat vm/ops/audit_frozen_crop_center.py | ssh amd-a100-vm 'python3 -' -- \
        --manifest .../crops/manifest.csv --list .../sample50.txt > audit.csv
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

THRESHOLD = 3
MIN_SIZE = 500
MIN_MEAN = 15.0
REC_MEAN = 13.0
ROOT = "/data/FMD_Data_26082026/frozen_data_20261117/images"
CROPS = "/home/amd100-user/FMD_Data_26082026/frozen_data_20261117/crops"

COLS = ["basename", "tier", "blank", "n_keep",
        "main_area", "main_l", "main_t", "main_r", "main_b",
        "union_l", "union_t", "union_r", "union_b",
        "shift_px", "inflation", "second_area", "second_dist",
        "crop_l", "crop_t", "crop_r", "crop_b",
        "main_offset_crop", "main_inside", "ring_lit_frac", "ring_area"]


def kept_boxes(img, mean_floor):
    mask = img > THRESHOLD
    lbl, _ = ndimage.label(mask)
    sizes = np.bincount(lbl.ravel()); sizes[0] = 0
    sums = np.bincount(lbl.ravel(), weights=img.ravel()); sums[0] = 0.0
    means = np.divide(sums, sizes, out=np.zeros_like(sums, float),
                      where=sizes > 0)
    keep = np.where((sizes >= MIN_SIZE) & (means >= mean_floor))[0]
    if keep.size == 0:
        return None
    objs = ndimage.find_objects(lbl)
    boxes = []
    for k in keep:
        sl = objs[k - 1]
        boxes.append((int(sizes[k]), sl[1].start, sl[0].start,
                      sl[1].stop - 1, sl[0].stop - 1))
    return boxes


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
    H, W = img.shape
    boxes = kept_boxes(img, MIN_MEAN)
    tier = "tier1"
    if boxes is None:
        boxes = kept_boxes(img, REC_MEAN)
        tier = "tier2"
    if boxes is None:
        out.update({"tier": "blank", "blank": 1})
        if row and row["left"]:
            l, t, r, b = int(row["left"]), int(row["top"]), int(row["right"]), int(row["bottom"])
            ring = np.ones((H, W), bool); ring[t:b + 1, l:r + 1] = False
            out.update({"crop_l": l, "crop_t": t, "crop_r": r, "crop_b": b,
                        "ring_lit_frac": round(float((img[ring] > THRESHOLD).mean()), 6),
                        "ring_area": int(ring.sum())})
        return out

    boxes.sort(reverse=True)
    main = boxes[0]
    m_area, ml, mt, mr, mb = main
    ul = min(b[1] for b in boxes); ut = min(b[2] for b in boxes)
    ur = max(b[3] for b in boxes); ub = max(b[4] for b in boxes)
    mcx, mcy = (ml + mr) / 2.0, (mt + mb) / 2.0
    ucx, ucy = (ul + ur) / 2.0, (ut + ub) / 2.0
    shift = math.hypot(mcx - ucx, mcy - ucy)
    inflation = ((ur - ul + 1) * (ub - ut + 1)) / float((mr - ml + 1) * (mb - mt + 1))
    second = boxes[1] if len(boxes) > 1 else (0, 0, 0, 0, 0)
    s_area, sl, st, sr, sb = second
    sdist = math.hypot((sl + sr) / 2.0 - mcx, (st + sb) / 2.0 - mcy) if s_area else 0.0

    out.update({"tier": tier, "n_keep": len(boxes), "main_area": m_area,
                "main_l": ml, "main_t": mt, "main_r": mr, "main_b": mb,
                "union_l": ul, "union_t": ut, "union_r": ur, "union_b": ub,
                "shift_px": round(shift, 1), "inflation": round(inflation, 3),
                "second_area": s_area, "second_dist": round(sdist, 1)})

    if row and row["left"]:
        l, t, r, b = int(row["left"]), int(row["top"]), int(row["right"]), int(row["bottom"])
        out.update({"crop_l": l, "crop_t": t, "crop_r": r, "crop_b": b})
        out["main_offset_crop"] = round(math.hypot(mcx - (l + r) / 2.0,
                                                   mcy - (t + b) / 2.0), 1)
        out["main_inside"] = int(l <= ml and mr <= r and t <= mt and mb <= b)
        ring = np.ones((H, W), bool); ring[t:b + 1, l:r + 1] = False
        out["ring_lit_frac"] = round(float((img[ring] > THRESHOLD).mean()), 6)
        out["ring_area"] = int(ring.sum())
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
    jobs = [(os.path.join(args.root, b), man.get(b)) for b in wanted]
    sys.stderr.write(f"jobs={len(jobs)} workers={args.workers}\n")
    sys.stderr.flush()

    out = csv.DictWriter(sys.stdout, fieldnames=COLS, extrasaction="ignore")
    out.writeheader()
    t0 = time.time(); done = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(one, j) for j in jobs]
        for fut in as_completed(futs):
            out.writerow(fut.result()); done += 1
            if done % 500 == 0:
                el = time.time() - t0
                sys.stderr.write(f"{done}/{len(jobs)} {el:.0f}s {done/el:.1f} img/s\n")
                sys.stderr.flush(); sys.stdout.flush()
    sys.stderr.write(f"done {done} in {time.time()-t0:.0f}s\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
