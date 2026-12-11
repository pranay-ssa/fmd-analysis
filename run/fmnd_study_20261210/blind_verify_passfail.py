"""Blind cross-check of both pass/fail CSVs against the raw records.

Independent implementation, reads only the raw tables and the two delivered CSVs:
  * frozen: verdict recomputed per picture from labels_17 and gates_4, joined to split;
  * augmented: verdict recomputed from each copy's own label row and gate row (the
    delivery is per-copy truth; C variants are transplants onto a clear base);
  * the delivery characteristics are recomputed and asserted: 1,280 copies carry label
    rows that differ from their source, and 125 copies (all C) would differ if the source
    verdict were inherited instead.

Exit 0 only when every check passes.

Run: env -u PYTHONPATH .venv/Scripts/python.exe run/fmnd_study_20261210/blind_verify_passfail.py
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPLITS = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
VM = ROOT / "run/fmnd_study_20261210/vm"
CSV_FROZEN = ROOT / "reports/passfail_lists_20261209/frozen_dataset_pass_fail.csv"
CSV_AUG = ROOT / "reports/passfail_lists_20261209/augmented_images_pass_fail.csv"

FAIL_TAGS = ["P1_NL", "P1_ML"]
GATES = ["gate_foreign_matter", "gate_fiber", "gate_extraneous_polymer", "gate_hema"]
TAGS = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC",
        "P2_FOV", "P1_PPM", "P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]

fails = []
checks = 0


def check(label, got, want):
    global checks
    checks += 1
    if got != want:
        fails.append(f"{label}: got {got!r}, want {want!r}")


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def is_fail(row, gates):
    return any(float(row.get(t) or 0) >= 0.5 for t in FAIL_TAGS) or \
        any(float(gates.get(g) or 0) >= 0.5 for g in GATES)


# ---------------- frozen ----------------
split = list(read(SPLITS / "split.csv"))
labels = {r["md5"]: r for r in read(SPLITS / "labels_17.csv")}
gates = {r["md5"]: r for r in read(SPLITS / "gates_4.csv")}
expected = ["Fail" if is_fail(labels[r["md5"]], gates[r["md5"]]) else "Pass" for r in split]

with open(CSV_FROZEN, newline="", encoding="utf-8-sig") as f:
    reader = csv.reader(f)
    head = next(reader)
    rows = list(reader)

check("frozen header", head, ["image_path", "pass_fail"])
check("frozen rows", len(rows), 13778)
check("frozen order", [r[0] for r in rows], [r["image_full_path"] for r in split])
check("frozen verdicts", [r[1] for r in rows], expected)
fc = Counter(r[1] for r in rows)
check("frozen fail count", fc["Fail"], 5270)
check("frozen pass count", fc["Pass"], 8508)

# ---------------- augmented ----------------
source = {r["image_path"]: r for r in read(SPLITS / "labels_17.csv")}
source_g = {r["image_path"]: r for r in read(SPLITS / "gates_4.csv")}
aug = list(read(VM / "labels_17_aug.csv"))
aug_g = {r["image_path"]: r for r in read(VM / "gates_4_aug.csv")}

missing = [r for r in aug if r["source_image"] not in source]
check("augmented source join total", len(missing), 0)

expected = []
inherit_diff, label_diff = 0, 0
variant = re.compile(r"_([A-D]|Dfull)_\d+\.bmp$")
flip_variants = Counter()
for r in aug:
    own = is_fail(r, aug_g[r["image_path"]])
    src_fail = is_fail(source[r["source_image"]], source_g[r["source_image"]])
    if own != src_fail:
        inherit_diff += 1
        m = variant.search(r["image_path"])
        flip_variants[m.group(1) if m else "?"] += 1
    if any(float(r.get(t) or 0) != float(source[r["source_image"]].get(t) or 0) for t in TAGS):
        label_diff += 1
    expected.append("Fail" if own else "Pass")

with open(CSV_AUG, newline="", encoding="utf-8-sig") as f:
    reader = csv.reader(f)
    head = next(reader)
    rows = list(reader)

check("augmented header", head, ["image_path", "pass_fail"])
check("augmented rows", len(rows), 5642)
check("augmented order", [r[0] for r in rows], [r["image_full_path"] for r in aug])
check("augmented verdicts", [r[1] for r in rows], expected)
ac = Counter(r[1] for r in rows)
check("augmented fail count", ac["Fail"], 3390)
check("augmented pass count", ac["Pass"], 2252)

# delivery characteristics, recomputed
check("copies with a label difference", label_diff, 1280)
check("copies where inheritance would differ", inherit_diff, 125)
check("inheritance flips are all variant C", dict(flip_variants), {"C": 125})

print(f"checks: {checks}, failures: {len(fails)}")
for f in fails[:40]:
    print("FAIL ", f)
sys.exit(1 if fails else 0)
