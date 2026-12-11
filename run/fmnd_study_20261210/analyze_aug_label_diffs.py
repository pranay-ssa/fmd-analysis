"""Who are the copies whose delivered labels differ from their source, and how do they flip?"""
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


def fail(row, gates):
    return any(float(row.get(t) or 0) >= 0.5 for t in FAIL_TAGS) or \
        any(float(gates.get(g) or 0) >= 0.5 for g in GATES)


src = {r["image_path"]: r for r in read(SPLITS / "labels_17.csv")}
src_g = {r["image_path"]: r for r in read(SPLITS / "gates_4.csv")}
gates = {r["image_path"]: r for r in read(VM / "gates_4_aug.csv")}

variant = re.compile(r"_([A-D]|Dfull)_\d+\.bmp$")
rows = list(read(VM / "labels_17_aug.csv"))
diff_verdict, diff_labels = [], []
tag_diffs = Counter()
for r in rows:
    s = src[r["source_image"]]
    f_copy, f_src = fail(r, gates[r["image_path"]]), fail(s, src_g[r["source_image"]])
    if f_copy != f_src:
        diff_verdict.append((r, s, f_copy, f_src))
    changed = [t for t in TAGS if float(r.get(t) or 0) != float(s.get(t) or 0)]
    if changed:
        diff_labels.append((r, s, changed))
        for t in changed:
            tag_diffs[t] += 1

print(f"copies: {len(rows)}; label-different: {len(diff_labels)}; verdict-different: {len(diff_verdict)}")
print("tag differences (copies):", dict(tag_diffs))
print("variants among verdict-different:",
      Counter(variant.search(r["image_path"]).group(1)
              if variant.search(r["image_path"]) else "?" for r, *_ in diff_verdict))
print("variants among label-different:",
      Counter(variant.search(r["image_path"]).group(1)
              if variant.search(r["image_path"]) else "?" for r, *_ in diff_labels))
print("\nfirst 10 verdict-different copies (copy labels -> source labels):")
for r, s, fc, fs in diff_verdict[:10]:
    gained = [t for t in TAGS if float(r.get(t) or 0) > float(s.get(t) or 0)]
    lost = [t for t in TAGS if float(r.get(t) or 0) < float(s.get(t) or 0)]
    print(f"  {r['image_path']}: copy={'Fail' if fc else 'Pass'} source={'Fail' if fs else 'Pass'} "
          f"gained={gained} lost={lost}")
