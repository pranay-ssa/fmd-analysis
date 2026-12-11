"""Shape of the label differences for D and Dfull, and whether they look like composites."""
import csv
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPLITS = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
VM = ROOT / "run/fmnd_study_20261210/vm"
TAGS = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC",
        "P2_FOV", "P1_PPM", "P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]


def read(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


src = {r["image_path"]: r for r in read(SPLITS / "labels_17.csv")}
variant = re.compile(r"_([A-D]|Dfull)_\d+\.bmp$")
class_token = re.compile(r"_((?:P[123])_[A-Z]{2,3})_([A-D]|Dfull)_\d+\.bmp$")

for v in ["A", "B", "C", "D", "Dfull"]:
    lost, gained, lens_lost, only_token = Counter(), Counter(), 0, 0
    n = diff = 0
    for r in read(VM / "labels_17_aug.csv"):
        m = variant.search(r["image_path"])
        if not m or m.group(1) != v:
            continue
        n += 1
        s = src[r["source_image"]]
        changed = [t for t in TAGS if float(r.get(t) or 0) != float(s.get(t) or 0)]
        if not changed:
            continue
        diff += 1
        for t in changed:
            if float(r.get(t) or 0) < float(s.get(t) or 0):
                lost[t] += 1
            else:
                gained[t] += 1
        if any(float(r.get(t) or 0) < float(s.get(t) or 0) for t in ("P1_NL", "P1_ML")):
            lens_lost += 1
        cm = class_token.search(r["image_path"])
        set_tags = [t for t in TAGS if float(r.get(t) or 0) >= 0.5]
        if cm and set_tags and all(t == cm.group(1) for t in set_tags):
            only_token += 1
    print(f"{v:6s} copies={n:5d} differing={diff:5d} lens_lost={lens_lost:4d} "
          f"only_token={only_token:4d} top_lost={lost.most_common(5)} top_gained={gained.most_common(5)}")
