"""Build the client package config.json from the 11-output run's metrics.json.

Usage:
    env -u PYTHONPATH .venv/Scripts/python.exe reports/clear_model_package_20261215/make_config.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "experiments/frozen_data_experiments/multilabel_lp10/runs/20261214_resnet50_224_seed42_lp10clear_frozen_gpu/results/metrics.json"
OUT = ROOT / "handover/FMD_Clear_Model_Package_20261215/config.json"

# Client-facing spelling of the trainer's uppercase column name.
NAME_OVERRIDES = {"CLEAR": "Clear"}

# The trainer's image transform (train_multilabel.py: LensDataset):
# Resize((imgsz, imgsz)), ToTensor, Normalize(ImageNet mean/std).
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]


def main():
    m = json.loads(RUN.read_text(encoding="utf-8"))
    columns = m["config"]["output_columns"]
    per_class = m["thresholds"]["per_class"]
    classes = []
    for code in columns:
        entry = m["per_class"][code]
        classes.append({
            "code": code,
            "name": NAME_OVERRIDES.get(code, entry["name"]),
            "threshold": float(per_class[code]["threshold"]),
        })
    cfg = {
        "checkpoint": "final.pt",
        "image_path": "sample.bmp",
        "input_size": int(m["config"]["imgsz"]),
        "mean": MEAN,
        "std": STD,
        "classes": classes,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print("wrote %s (%d classes)" % (OUT, len(classes)))


if __name__ == "__main__":
    main()
