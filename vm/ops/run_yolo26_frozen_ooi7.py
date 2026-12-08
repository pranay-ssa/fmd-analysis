"""Experiment 2 part 2 baseline: YOLO26n on the frozen OOI7 split.

Mirrors the recorded detector recipe (run/detector_20261110/yolo26n_fmd_7cls_all):
pretrained yolo26n.pt, 100 epochs, imgsz 1280, batch 8, seed 42, patience 50,
optimizer auto, workers 8, device 0. One run.json per run, written by this script.

Usage
  python3 run_yolo26_frozen_ooi7.py --smoke
  python3 run_yolo26_frozen_ooi7.py                # full run
"""
import argparse
import datetime
import hashlib
import json
import os
import sys
import traceback
from pathlib import Path

DATA = Path("/data/FMD_Data_26082026/fmd_detector_frozen_ooi7_20261201/data_all.yaml")
DATASET = DATA.parent
WEIGHTS = Path("/home/pranayp/yolo_ooi/yolo26n.pt")
OUT = Path("/home/pranayp/frozen_data_experiments/detector_ooi7")
NAME = "yolo26n_frozen_ooi7_baseline"

RECIPE = dict(
    epochs=100,
    imgsz=1280,
    batch=8,
    seed=42,
    patience=50,
    optimizer="auto",
    workers=8,
    device=0,
    pretrained=True,
    cos_lr=False,
    warmup_epochs=3.0,
)


def md5_of(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dataset_counts():
    """File counts, read from disk rather than from the yaml's path strings."""
    out = {}
    for part in ("train", "val", "test"):
        imgs = list((DATASET / "images" / part).glob("*.bmp"))
        labs = list((DATASET / "labels" / part).glob("*.txt"))
        out[part] = {"images": len(imgs), "labels": len(labs),
                     "empty_labels": sum(1 for p in labs if p.stat().st_size == 0)}
    return out


def smoke():
    from ultralytics import YOLO
    from ultralytics.data.utils import check_det_dataset
    print("weights:", WEIGHTS, WEIGHTS.is_file(), WEIGHTS.stat().st_size if WEIGHTS.is_file() else None)
    print("data yaml:", DATA, DATA.is_file())
    print("dataset counts:", json.dumps(dataset_counts()))
    info = check_det_dataset(str(DATA))
    print("check_det_dataset keys:", sorted(info.keys()))
    model = YOLO(str(WEIGHTS))
    net = model.model
    head = net.model[-1]
    print("task:", model.task, "nc:", int(net.nc), "params:", sum(p.numel() for p in net.parameters()))
    print("head:", type(head).__name__, "reg_max:", getattr(head, "reg_max", None),
          "end2end:", getattr(head, "end2end", None),
          "children:", [n for n, _ in head.named_children()])
    print("names:", net.names)
    return 0


def run():
    from ultralytics import YOLO

    OUT.mkdir(parents=True, exist_ok=True)
    record = {
        "run": NAME,
        "experiment": "exp2_part2_ooi7_yolo",
        "arm": "baseline",
        "model": {"weights": str(WEIGHTS), "family": "yolo26n", "pretrained": True},
        "data": {
            "yaml": str(DATA),
            "md5": md5_of(DATA),
            "counts_json_md5": md5_of(DATASET / "counts.json"),
            "pictures": dataset_counts(),
            "split": "frozen_70_15_15_20261124_ooi7",
        },
        "config": dict(RECIPE),
        "started": datetime.datetime.now().isoformat(timespec="seconds"),
        "status": "running",
    }
    run_json = OUT / NAME / "run.json"
    run_json.parent.mkdir(parents=True, exist_ok=True)
    run_json.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

    try:
        model = YOLO(str(WEIGHTS))
        model.train(data=str(DATA), project=str(OUT), name=NAME, exist_ok=True,
                    plots=True, **RECIPE)
        best = OUT / NAME / "weights" / "best.pt"
        if not best.is_file():
            best = OUT / NAME / "weights" / "last.pt"
        result = YOLO(str(best))
        metrics = result.val(data=str(DATA), split="test", imgsz=RECIPE["imgsz"],
                             batch=RECIPE["batch"], device=RECIPE["device"],
                             project=str(OUT), name=NAME + "_test", exist_ok=True)
        box = metrics.box
        names = metrics.names

        def js(o):
            """Native-type copy: ultralytics rows carry numpy scalars."""
            import numpy as np
            if isinstance(o, dict):
                return {str(k): js(v) for k, v in o.items()}
            if isinstance(o, (list, tuple)):
                return [js(v) for v in o]
            if isinstance(o, np.integer):
                return int(o)
            if isinstance(o, np.floating):
                return float(o)
            if isinstance(o, np.bool_):
                return bool(o)
            if isinstance(o, np.ndarray):
                return js(o.tolist())
            return o

        rows = []
        for row in metrics.summary():
            rows.append(js({
                "class": row.get("Class"),
                "images": row.get("Images"),
                "instances": row.get("Instances"),
                "precision": row.get("Box-P"),
                "recall": row.get("Box-R"),
                "f1": row.get("Box-F1"),
                "AP50": row.get("mAP50"),
                "AP50-95": row.get("mAP50-95"),
            }))
        record["metrics"] = {
            "primary": round(float(box.map), 4),
            "primary_name": "mAP50-95",
            "mAP50": round(float(box.map50), 4),
            "mAP50-95": round(float(box.map), 4),
            "precision": round(float(box.mp), 4),
            "recall": round(float(box.mr), 4),
            "per_class": rows,
            "names": {int(k): v for k, v in names.items()},
            "test_population": dataset_counts()["test"],
        }
        record["status"] = "ok"
        record["notes"] = ("training population: every split picture, no background rows exist on "
                           "this split, so data_all and a boxed-only list are the same 7,117 pictures")
    except Exception as exc:  # noqa: BLE001 - record the failure, do not lose it
        tb = OUT / NAME / "traceback.txt"
        tb.write_text(traceback.format_exc(), encoding="utf-8")
        record["status"] = "crashed"
        record["notes"] = "{0}: {1} (traceback: {2})".format(type(exc).__name__, exc, tb)
    finally:
        record["finished"] = datetime.datetime.now().isoformat(timespec="seconds")
        run_json.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({k: record.get(k) for k in ("run", "status", "started", "finished")}, indent=2))
        if "metrics" in record:
            print(json.dumps({k: record["metrics"][k] for k in
                              ("primary", "mAP50", "precision", "recall")}, indent=2))
    return 0 if record["status"] == "ok" else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    sys.exit(smoke() if args.smoke else run())
