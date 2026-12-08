"""Per-image inference cost for a trained detector, measured on the test split.

No warmup pass is run and no measurement is dropped: the first image's time is
kept and also reported on its own, so a cold start is visible rather than removed.

Two passes, both over the same pictures:
  batch 1  one image per call, wall clock around each call
  batch 8  one call per group of eight, for the throughput number

Usage
  python3 measure_inference_per_image.py --ckpt <best.pt> --out <json> [--limit N]
"""
import argparse
import json
import statistics
import time
from pathlib import Path

DATA = Path("/data/FMD_Data_26082026/fmd_detector_frozen_ooi7_20261201/data_all.yaml")
IMAGES = DATA.parent / "images" / "test"


def stats(values):
    v = sorted(values)
    return {
        "n": len(v),
        "mean_ms": round(statistics.mean(v), 2),
        "median_ms": round(statistics.median(v), 2),
        "p10_ms": round(v[int(0.10 * (len(v) - 1))], 2),
        "p90_ms": round(v[int(0.90 * (len(v) - 1))], 2),
        "min_ms": round(v[0], 2),
        "max_ms": round(v[-1], 2),
        "first_ms": round(values[0], 2),
        "total_s": round(sum(values) / 1000.0, 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--data", default=str(DATA))
    ap.add_argument("--imgsz", type=int, default=1280)
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    from ultralytics import YOLO

    files = sorted(IMAGES.glob("*.bmp"))
    if args.limit:
        files = files[:args.limit]
    model = YOLO(args.ckpt)

    per_image = []
    internal = []
    for f in files:
        t0 = time.perf_counter()
        res = model.predict(source=str(f), imgsz=args.imgsz, conf=args.conf,
                            device=0, verbose=False, save=False)[0]
        dt = (time.perf_counter() - t0) * 1000.0
        per_image.append(dt)
        sp = getattr(res, "speed", None) or {}
        if sp:
            internal.append(sp)

    batched = []
    group = []
    for f in files:
        group.append(str(f))
        if len(group) == 8:
            t0 = time.perf_counter()
            model.predict(source=group, imgsz=args.imgsz, conf=args.conf,
                          device=0, verbose=False, save=False)
            batched.append(((time.perf_counter() - t0) * 1000.0) / len(group))
            group = []
    if group:
        t0 = time.perf_counter()
        model.predict(source=group, imgsz=args.imgsz, conf=args.conf,
                      device=0, verbose=False, save=False)
        batched.append(((time.perf_counter() - t0) * 1000.0) / len(group))

    record = {
        "checkpoint": args.ckpt,
        "data": args.data,
        "split": "test",
        "pictures": len(files),
        "imgsz": args.imgsz,
        "conf": args.conf,
        "warmup": "none, first image included and reported separately",
        "batch1_per_image": stats(per_image),
        "batch8_per_image": stats(batched),
        "engine_reported_ms": {
            k: round(statistics.mean([s[k] for s in internal]), 2)
            for k in ("preprocess", "inference", "postprocess")
        } if internal else None,
    }
    Path(args.out).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
