"""What do the variant label rows contain? C = defect transplant (user, 10 December).

For each variant family: how many tags the row carries, whether the class token in the
file name is the one set, and which tags cause a Fail under the requirement of record.
"""
import csv
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPLITS = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
VM = ROOT / "run/fmnd_study_20261210/vm"
FAIL_TAGS = ["P1_NL", "P1_ML"]
GATES = ["gate_foreign_matter", "gate_fiber", "gate_extraneous_polymer", "gate_hema"]
TAGS = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC",
        "P2_FOV", "P1_PPM", "P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]


def read(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


gates = {r["image_path"]: r for r in read(VM / "gates_4_aug.csv")}
variant = re.compile(r"_([A-D]|Dfull)_\d+\.bmp$")
class_token = re.compile(r"_((?:P[123])_[A-Z]{2,3})_([A-D]|Dfull)_\d+\.bmp$")

stats = {v: Counter() for v in ["A", "B", "C", "D", "Dfull"]}
examples = {v: [] for v in stats}
for r in read(VM / "labels_17_aug.csv"):
    m = variant.search(r["image_path"])
    v = m.group(1) if m else "?"
    cm = class_token.search(r["image_path"])
    token = cm.group(1) if cm else "?"
    set_tags = [t for t in TAGS if float(r.get(t) or 0) >= 0.5]
    g = gates[r["image_path"]]
    gate_set = [x for x in GATES if float(g.get(x) or 0) >= 0.5]
    stats[v]["copies"] += 1
    stats[v]["zero_tags"] += not set_tags
    stats[v]["one_tag"] += len(set_tags) == 1
    stats[v]["token_in_tags"] += token in set_tags
    stats[v]["lens_tags"] += any(t in set_tags for t in ("P1_NL", "P1_ML"))
    stats[v]["gated_fail"] += bool(gate_set) or any(t in set_tags for t in FAIL_TAGS)
    if len(examples[v]) < 3:
        examples[v].append((r["image_path"], token, set_tags, gate_set))

for v, s in stats.items():
    print(f"{v:6s} copies={s['copies']:5d} zero_tags={s['zero_tags']:5d} "
          f"one_tag={s['one_tag']:5d} token_set={s['token_in_tags']:5d} "
          f"lens_tag={s['lens_tags']:5d} fail={s['gated_fail']:5d}")
    for e in examples[v]:
        print("        e.g.", e[0], "| token", e[1], "| tags", e[2], "| gates", e[3])
