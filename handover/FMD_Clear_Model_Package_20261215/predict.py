"""Score images with the trained eleven-class presentation defect model.

One image:
    python predict.py                              # uses config.json
    python predict.py --image path/to/image.bmp
    python predict.py --config other_config.json

A CSV list of images (one row per image, written beside the input or to --out):
    python predict.py --csv images.csv
    python predict.py --csv images.csv --out predictions.csv

The CSV needs an image_path column; relative paths are resolved from the CSV's
folder. The output has one row per image: the path, then a score and a 1/0 flag
column for each of the 11 classes, in model order. A class is flagged when its
score is at or above that class's threshold in the config file.

The script uses a CUDA GPU if one is available and the CPU otherwise; pass
--device cpu or --device cuda to choose.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import torch
import torchvision
from PIL import Image
from torchvision import transforms


def load_config(path):
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    for key in ("checkpoint", "classes"):
        if key not in cfg:
            sys.exit(f"config is missing the '{key}' entry")
    return cfg


def pick_device(name):
    device = torch.device(name or ("cuda" if torch.cuda.is_available() else "cpu"))
    if device.type == "cuda" and not torch.cuda.is_available():
        sys.exit("cuda was requested but is not available")
    return device


def load_model(cfg, device):
    ckpt = Path(cfg["checkpoint"])
    if not ckpt.exists():
        sys.exit(f"checkpoint not found: {ckpt} (set 'checkpoint' in the config file)")
    model = torchvision.models.resnet50(weights=None)
    model.fc = torch.nn.Linear(model.fc.in_features, len(cfg["classes"]))
    # weights_only=True loads only tensors, so the file needs no pickle code.
    model.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
    model.to(device)
    model.eval()
    return model


def build_transform(cfg):
    # The same square resize and ImageNet normalisation the model was trained with;
    # there is no separate preprocessing step.
    size = int(cfg.get("input_size", 224))
    return transforms.Compose([
        transforms.Resize((size, size)),
        transforms.ToTensor(),
        transforms.Normalize(cfg.get("mean", [0.485, 0.456, 0.406]),
                             cfg.get("std", [0.229, 0.224, 0.225])),
    ])


def score_image(model, image_path, transform, device):
    with Image.open(image_path) as img:
        x = transform(img.convert("RGB")).unsqueeze(0).to(device)
    with torch.no_grad():
        if device.type == "cuda":
            # Half precision on GPU, the same precision the saved test scores used.
            with torch.autocast(device_type="cuda", dtype=torch.float16):
                logits = model(x)
        else:
            logits = model(x)
        return torch.sigmoid(logits).float().cpu()[0].tolist()


def score_one(args, cfg):
    image_path = Path(args.image or cfg.get("image_path", ""))
    if not image_path.is_file():
        sys.exit(f"image not found: {image_path} "
                 "(set 'image_path' in the config file or pass --image)")
    device = pick_device(args.device)
    model = load_model(cfg, device)
    scores = score_image(model, image_path, build_transform(cfg), device)

    print(f"image: {image_path}")
    print(f"device: {device}")
    print("")
    print(f"{'class':28} {'code':8} {'threshold':>9} {'score':>7}  flag")
    for cls, s in zip(cfg["classes"], scores):
        thr = float(cls.get("threshold", 0.5))
        flag = "FLAGGED" if s >= thr else "-"
        print(f"{cls['name']:28} {cls['code']:8} {thr:9.2f} {s:7.4f}  {flag}")


def score_csv(args, cfg):
    csv_path = Path(args.csv)
    if not csv_path.is_file():
        sys.exit(f"csv not found: {csv_path}")
    # utf-8-sig also accepts a CSV saved by Excel with a byte-order mark.
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or "image_path" not in reader.fieldnames:
            sys.exit("csv has no 'image_path' column")
        rows = list(reader)

    device = pick_device(args.device)
    model = load_model(cfg, device)
    transform = build_transform(cfg)
    classes = cfg["classes"]

    # One row per image: the path, then score and 1/0 flag for each class.
    out_fields = ["image_path"]
    for cls in classes:
        out_fields += [cls["code"], cls["code"] + "_flag"]
    out_path = Path(args.out) if args.out else csv_path.with_name(csv_path.stem + "_predictions.csv")

    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=out_fields)
        writer.writeheader()
        for line_no, row in enumerate(rows, start=2):
            raw = (row.get("image_path") or "").strip()
            image_path = Path(raw)
            if not image_path.is_absolute():
                # Relative paths are relative to the CSV file, not the working folder.
                image_path = csv_path.resolve().parent / image_path
            if not image_path.is_file():
                sys.exit(f"line {line_no}: image not found: {image_path}")
            scores = score_image(model, image_path, transform, device)
            out = {"image_path": raw}
            for cls, s in zip(classes, scores):
                thr = float(cls.get("threshold", 0.5))
                out[cls["code"]] = round(float(s), 6)
                out[cls["code"] + "_flag"] = 1 if s >= thr else 0
            writer.writerow(out)
    print(f"wrote {len(rows)} rows to {out_path} (device: {device})")


def main():
    ap = argparse.ArgumentParser(description="Score images with the trained model.")
    ap.add_argument("--config", default="config.json", help="path to the config file")
    ap.add_argument("--image", help="image to score (overrides image_path in the config)")
    ap.add_argument("--csv", help="CSV list of images to score, one row per image")
    ap.add_argument("--out", help="output CSV path for --csv (default: beside the input CSV)")
    ap.add_argument("--device", help="cuda or cpu (default: cuda when available, else cpu)")
    args = ap.parse_args()

    cfg = load_config(args.config)
    if args.csv:
        score_csv(args, cfg)
    else:
        score_one(args, cfg)


if __name__ == "__main__":
    main()
