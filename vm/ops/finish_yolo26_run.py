"""Finish the baseline run record after the driver crashed on JSON serialisation.

The training finished (100 epochs). The driver died while writing run.json because
ultralytics' summary() rows carry numpy scalars, which json cannot encode. This
script re-runs only the test-split evaluation, coerces every value to a native
type, and rewrites run.json with status ok.

Usage: python3 finish_yolo26_run.py [--ckpt path]
"""
import argparse
import datetime
import json
from pathlib import Path

import numpy as np

ROOT = Path("/home/pranayp/frozen_data_experiments/detector_ooi7")
RUN = ROOT / "yolo26n_frozen_ooi7_baseline"
DATA = Path("/data/FMD_Data_26082026/fmd_detector_frozen_ooi7_20261201/data_all.yaml")


def js(o):
    """Native-type version of anything ultralytics hands back."""
    if isinstance(o, dict):
        return {str(k): js(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [js(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return js(o.tolist())
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default=str(RUN / "weights/best.pt"))
    args = ap.parse_args()

    from ultralytics import YOLO

    record = json.loads((RUN / "run.json").read_text())
    model = YOLO(args.ckpt)
    metrics = model.val(data=str(DATA), split="test", imgsz=1280, batch=8, device=0,
                        project=str(ROOT), name=RUN.name + "_test", exist_ok=True)
    box = metrics.box

    rows = []
    for row in metrics.summary():
        rows.append({
            "class": row.get("Class"),
            "images": int(row.get("Images", 0)),
            "instances": int(row.get("Instances", 0)),
            "precision": round(float(row.get("Box-P", 0.0)), 4),
            "recall": round(float(row.get("Box-R", 0.0)), 4),
            "f1": round(float(row.get("Box-F1", 0.0)), 4),
            "AP50": round(float(row.get("mAP50", 0.0)), 4),
            "AP50-95": round(float(row.get("mAP50-95", 0.0)), 4),
        })

    record["metrics"] = js({
        "primary": round(float(box.map), 4),
        "primary_name": "mAP50-95",
        "mAP50": round(float(box.map50), 4),
        "mAP50-95": round(float(box.map), 4),
        "precision": round(float(box.mp), 4),
        "recall": round(float(box.mr), 4),
        "per_class": rows,
        "names": {int(k): v for k, v in metrics.names.items()},
        "speed_ms_per_image": getattr(metrics, "speed", None),
        "test_population": record["data"]["pictures"]["test"],
    })
    record["status"] = "ok"
    record["finished"] = datetime.datetime.now().isoformat(timespec="seconds")
    record["notes"] = ((record.get("notes") or "") +
                       " | run.json rewritten by finish_yolo26_run.py after the driver hit "
                       "TypeError: int64 is not JSON serializable while writing the record; "
                       "training itself completed 100 epochs")
    (RUN / "run.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: record["metrics"][k] for k in ("primary", "mAP50", "precision", "recall")}, indent=2))


if __name__ == "__main__":
    main()
