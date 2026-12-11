"""Per-image FM&D above/below CSVs, same convention as the pass/fail files.

Three two-column files (image_path, fmnd_status), status Above, Below or None:
  frozen_dataset_fmnd_above_below.csv    all 13,778 labelled originals, split order
  augmented_images_fmnd_above_below.csv  all 5,642 augmented copies
  frozen_test_fmnd_above_below.csv       the 2,071 test pictures (detector evaluation)

Run: env -u PYTHONPATH .venv/Scripts/python.exe run/fmnd_study_20261210/build_final_csvs.py
"""
import csv
import hashlib
from collections import Counter

import fmnd_core as C

OUTDIR = C.ROOT / "reports/fmnd_study_20261210"
OUTDIR.mkdir(parents=True, exist_ok=True)

frozen_imgs, _, _ = C.load_frozen()
aug_imgs, _, _ = C.load_augmented()

with open(C.FROZEN_SPLITS / "split.csv", newline="", encoding="utf-8-sig") as f:
    frozen_order = list(csv.DictReader(f))

# frozen: split.csv order
rows = [(r["image_full_path"], C.status(frozen_imgs[r["md5"]])) for r in frozen_order]
path = OUTDIR / "frozen_dataset_fmnd_above_below.csv"
with open(path, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["image_path", "fmnd_status"])
    w.writerows(rows)
print(f"{path.name}: rows={len(rows)} status={dict(Counter(s for _, s in rows))} "
      f"md5={hashlib.md5(path.read_bytes()).hexdigest()}")

# augmented: delivery order
with open(C.VM / "labels_17_aug.csv", newline="", encoding="utf-8-sig") as f:
    aug_order = list(csv.DictReader(f))
rows = [(r["image_full_path"], C.status(aug_imgs[r["image_path"]])) for r in aug_order]
path = OUTDIR / "augmented_images_fmnd_above_below.csv"
with open(path, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["image_path", "fmnd_status"])
    w.writerows(rows)
print(f"{path.name}: rows={len(rows)} status={dict(Counter(s for _, s in rows))} "
      f"md5={hashlib.md5(path.read_bytes()).hexdigest()}")

# test: frozen rows in the test split
rows = [(r["image_full_path"], C.status(frozen_imgs[r["md5"]]))
        for r in frozen_order if r["split"] == "test"]
path = OUTDIR / "frozen_test_fmnd_above_below.csv"
with open(path, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["image_path", "fmnd_status"])
    w.writerows(rows)
print(f"{path.name}: rows={len(rows)} status={dict(Counter(s for _, s in rows))} "
      f"md5={hashlib.md5(path.read_bytes()).hexdigest()}")
