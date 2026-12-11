"""Build list 2 (augmented pass/fail) from each copy's own delivered labels.

Verdict per copy = the requirement of record applied to the copy's own label row and gate
row (Missing Lens, Multiple Lenses, or a size-flagged FM/Fiber/EP/HEMA object fails). The
delivery is per-copy truth: C variants are defect transplants onto a clear base, so their
row carries only the transplanted class, and the donor's tags do not apply. The build also
reports how many copies would differ under source-verdict inheritance.

Run: env -u PYTHONPATH .venv/Scripts/python.exe run/fmnd_study_20261210/build_augmented_passfail.py
"""
import csv
import hashlib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPLITS = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
VM = ROOT / "run/fmnd_study_20261210/vm"
OUTDIR = ROOT / "reports/passfail_lists_20261209"
OUT = OUTDIR / "augmented_images_pass_fail.csv"

FAIL_TAGS = ["P1_NL", "P1_ML"]
GATES = ["gate_foreign_matter", "gate_fiber", "gate_extraneous_polymer", "gate_hema"]


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def is_fail(row, gates):
    return any(float(row.get(t) or 0) >= 0.5 for t in FAIL_TAGS) or \
        any(float(gates.get(g) or 0) >= 0.5 for g in GATES)


source = {r["image_path"]: r for r in read(SPLITS / "labels_17.csv")}
source_gates = {r["image_path"]: r for r in read(SPLITS / "gates_4.csv")}
source_fail = {name: is_fail(row, source_gates[name]) for name, row in source.items()}

rows = list(read(VM / "labels_17_aug.csv"))
gates_aug = {x["image_path"]: x for x in read(VM / "gates_4_aug.csv")}

out = []
inherit_diff = 0
missing = 0
for r in rows:
    fail = is_fail(r, gates_aug[r["image_path"]])
    src = r["source_image"]
    if src not in source_fail:
        missing += 1
    elif source_fail[src] != fail:
        inherit_diff += 1
    out.append([r["image_full_path"], "Fail" if fail else "Pass"])

OUTDIR.mkdir(parents=True, exist_ok=True)
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["image_path", "pass_fail"])
    w.writerows(out)

counts = Counter(v for _, v in out)
print(f"rows={len(out)} fail={counts['Fail']} pass={counts['Pass']}")
print(f"missing sources={missing}; copies where inheritance would differ={inherit_diff}")
print(f"saved {OUT}")
print(f"md5 {hashlib.md5(OUT.read_bytes()).hexdigest()}")
