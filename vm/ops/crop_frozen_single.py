#!/usr/bin/env python3
"""Single-size fixed-window crop over the frozen image store.

One crop per picture. The window is the largest per-class canonical among the
picture's labels (single-size map, 120 px border policy). Detection and window
placement are copied from src/fixed_crop.py, so the geometry is the production
geometry:

  threshold > 3, connected components, keep size >= 500 and mean >= 15,
  retry at mean >= 13, content must span >= 100 rows/cols, blank frames are
  frame-centred, and a no-loss guard expands to content + 45 px.

Nothing is rescaled. The output crop is a pure window select, written as an
8-bit BMP with the source basename.

Inputs (copied to <out>/_inputs/):
  window_map.csv  basename, classes, chosen_class, width, height
  sample50.txt    one basename per line

Outputs:
  <out>/<basename>            cropped BMP, one per picture
  <out>/manifest.csv          one row per picture, with window and md5
  <out>/run_summary.json      counts, bytes, timings

Usage (piped, no script left on the box):
    ssh amd-a100-vm 'python3 -' < vm/ops/crop_frozen_single.py -- --out ...
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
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
CONTENT_MARGIN = 45
PIPELINE_VERSION = "Frozen-Single-Crop 0.1.0"

SRC = "/data/FMD_Data_26082026/frozen_data_20261117/images"
OUT = "/home/amd100-user/FMD_Data_26082026/frozen_data_20261117/crops"

COLS = [
    "basename", "classes", "chosen_class", "canonical", "out_w", "out_h",
    "left", "top", "right", "bottom", "status", "tier",
    "content_l", "content_t", "content_r", "content_b",
    "orig_w", "orig_h", "source_bytes", "crop_bytes", "pixel_md5",
    "pipeline_version",
]


def content_bbox(img: np.ndarray, mean_floor: float):
    H, W = img.shape
    mask = img > THRESHOLD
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
    return int(rs[0]), int(rs[-1]), int(cs[0]), int(cs[-1])


def place_window(content, Wc, Hc, W, H):
    if content is None:
        left = max((W - Wc) // 2, 0)
        top = max((H - Hc) // 2, 0)
        return top, top + Hc - 1, left, left + Wc - 1, False
    t, b, l, r = content
    cx, cy = (l + r) / 2.0, (t + b) / 2.0
    left = max(0, min(int(round(cx - Wc / 2.0)), W - Wc))
    top = max(0, min(int(round(cy - Hc / 2.0)), H - Hc))
    right, bot = left + Wc - 1, top + Hc - 1
    if left <= l and r <= right and top <= t and b <= bot:
        return top, bot, left, right, False
    nl = max(0, l - CONTENT_MARGIN)
    nr = min(W - 1, r + CONTENT_MARGIN)
    nt = max(0, t - CONTENT_MARGIN)
    nb = min(H - 1, b + CONTENT_MARGIN)
    return nt, nb, nl, nr, True


def one(job):
    src_dir, out_dir, basename, chosen, Wc, Hc, classes = job
    row = {c: "" for c in COLS}
    row.update({"basename": basename, "classes": classes, "chosen_class": chosen,
                "canonical": f"{Wc}x{Hc}", "pipeline_version": PIPELINE_VERSION})
    src = os.path.join(src_dir, basename)
    try:
        img = np.array(Image.open(src).convert("L"))
    except Exception as exc:  # noqa: BLE001
        row.update({"status": "error", "tier": "error"})
        row["source_bytes"] = os.path.getsize(src) if os.path.exists(src) else 0
        return row
    H, W = img.shape
    row.update({"orig_w": W, "orig_h": H, "source_bytes": os.path.getsize(src)})

    bb = content_bbox(img, MIN_BLOB_MEAN)
    tier = "tier1"
    if bb is None:
        bb = content_bbox(img, RECOVERY_BLOB_MEAN)
        tier = "tier2"
    blank = bb is None
    top, bot, left, right, expanded = place_window(bb, Wc, Hc, W, H)
    crop = img[top:bot + 1, left:right + 1]

    final = os.path.join(out_dir, basename)
    tmp = final + ".tmp"
    Image.fromarray(crop).save(tmp, format="BMP")
    os.replace(tmp, final)

    status = "blank" if blank else ("expanded" if expanded else "ok")
    row.update({
        "out_w": int(crop.shape[1]), "out_h": int(crop.shape[0]),
        "left": left, "top": top, "right": right, "bottom": bot,
        "status": status, "tier": tier if not blank else "",
        "crop_bytes": os.path.getsize(final),
        "pixel_md5": hashlib.md5(crop.tobytes()).hexdigest(),
    })
    if bb is not None:
        row.update({"content_l": bb[2], "content_t": bb[0],
                    "content_r": bb[3], "content_b": bb[1]})
    return row


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--map", default=os.path.join(OUT, "_inputs", "window_map.csv"))
    ap.add_argument("--list", default=os.path.join(OUT, "_inputs", "sample50.txt"))
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    os.makedirs(args.out, exist_ok=True)
    man_path = os.path.join(args.out, "manifest.csv")
    if os.path.exists(man_path) and not args.force:
        sys.stderr.write(f"refusing to overwrite {man_path}; use --force\n")
        return 2

    wanted = [ln.strip() for ln in open(args.list) if ln.strip()]
    mp = {r["basename"]: r for r in csv.DictReader(open(args.map))}
    jobs = []
    missing = 0
    for b in wanted:
        r = mp.get(b)
        if not r:
            missing += 1
            continue
        jobs.append((args.src, args.out, b, r["chosen_class"],
                     int(r["width"]), int(r["height"]), r["classes"]))
    if args.limit:
        jobs = jobs[: args.limit]
    sys.stderr.write(f"jobs={len(jobs)} missing_map={missing} workers={args.workers}\n")
    sys.stderr.flush()

    status = {"ok": 0, "expanded": 0, "blank": 0, "error": 0}
    total_crop = total_src = 0
    t0 = time.time()
    done = 0
    with open(man_path, "w", newline="") as mf, \
            ProcessPoolExecutor(max_workers=args.workers) as ex:
        w = csv.DictWriter(mf, fieldnames=COLS)
        w.writeheader()
        futs = [ex.submit(one, j) for j in jobs]
        for fut in as_completed(futs):
            row = fut.result()
            w.writerow(row)
            status[row["status"]] += 1
            total_crop += int(row["crop_bytes"] or 0)
            total_src += int(row["source_bytes"] or 0)
            done += 1
            if done % 500 == 0:
                mf.flush()
                el = time.time() - t0
                sys.stderr.write(f"{done}/{len(jobs)}  {el:.0f}s  "
                                 f"{done / el:.1f} img/s\n")
                sys.stderr.flush()
    summary = {
        "pipeline_version": PIPELINE_VERSION,
        "source": args.src, "output": args.out,
        "requested": len(wanted), "processed": len(jobs), "missing_map": missing,
        "status_counts": status,
        "source_bytes": total_src, "crop_bytes": total_crop,
        "crop_gb": round(total_crop / 1e9, 3),
        "elapsed_s": round(time.time() - t0, 1),
        "threshold": THRESHOLD, "min_blob_size": MIN_BLOB_SIZE,
        "min_blob_mean": MIN_BLOB_MEAN, "recovery_mean": RECOVERY_BLOB_MEAN,
        "content_margin": CONTENT_MARGIN,
    }
    with open(os.path.join(args.out, "run_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)
    sys.stderr.write(json.dumps(summary, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
