"""Independent verifier for list 1 (the 13,778-row labelled-originals pass/fail CSV).

Second implementation: re-reads the raw annotation tables with a different join strategy
(path-keyed instead of md5-keyed), recomputes every row, and asserts:
  - row count, pass/fail totals, and per-cause totals against the verified record
  - every verdict is exactly Pass or Fail, no duplicate or missing rows, split order kept
  - every image path equals the reconstructed full path (root + bare name) and is
    well-formed
Exit 0 only when every check passes.

Run: env -u PYTHONPATH .venv/Scripts/python.exe run/passfail_task2_20261209/verify_list1.py
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
FROZEN = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
CSV_PATH = ROOT / "reports/passfail_lists_20261209/frozen_dataset_pass_fail.csv"
SUMMARY = HERE / "impact_summary.json"

S = json.loads(SUMMARY.read_text(encoding="utf-8"))
FD = S["full_dataset"]
EXPECT_FAIL = S["fail_current_rule"]
EXPECT_PASS = S["labelled_images"] - EXPECT_FAIL
CC = S["cause_counts_nonexclusive"]["side"]
GATE_UNION = S["gate_union_originals"]
LP_UNION = S["lp_union_originals"]

failures = []


def check(label, cond):
    print(("PASS  " if cond else "FAIL  ") + label)
    if not cond:
        failures.append(label)


# ---------- raw inputs, path-keyed this time ----------
with open(FROZEN / "split.csv", newline="", encoding="utf-8") as f:
    split_rows = list(csv.DictReader(f))
with open(FROZEN / "labels_17.csv", newline="", encoding="utf-8") as f:
    lab_rows = list(csv.DictReader(f))
with open(FROZEN / "gates_4.csv", newline="", encoding="utf-8") as f:
    gate_rows = list(csv.DictReader(f))

lab_by_path = {r["image_path"]: r for r in lab_rows}
gate_by_path = {r["image_path"]: r for r in gate_rows}

# ---------- the CSV under test ----------
with open(CSV_PATH, newline="", encoding="utf-8") as f:
    reader = csv.reader(f)
    header = next(reader)
    out_rows = list(reader)

check("header is exactly image_path,pass_fail", header == ["image_path", "pass_fail"])
check("row count is 13,778", len(out_rows) == 13778)
check("no duplicate image paths",
      len({r[0] for r in out_rows}) == len(out_rows))
check("every verdict is exactly Pass or Fail",
      {r[1] for r in out_rows} <= {"Pass", "Fail"})

# ---------- recompute every row, path-keyed ----------
mismatch = 0
cause_counts = {"P1_NL": 0, "P1_ML": 0, "gate_foreign_matter": 0, "gate_fiber": 0,
                "gate_extraneous_polymer": 0, "gate_hema": 0}
fail_n = 0
gate_any_n = 0
lp_any_n = 0
for (full_path, verdict), srow in zip(out_rows, split_rows):
    bare = srow["image_path"]
    expected_path = srow["image_full_path"]
    if full_path != expected_path:
        mismatch += 1
        continue
    lab = lab_by_path[bare]
    g = gate_by_path[bare]
    nl = float(lab["P1_NL"] or 0) >= 0.5
    ml = float(lab["P1_ML"] or 0) >= 0.5
    gf = float(g["gate_foreign_matter"] or 0) >= 0.5
    fi = float(g["gate_fiber"] or 0) >= 0.5
    ep = float(g["gate_extraneous_polymer"] or 0) >= 0.5
    he = float(g["gate_hema"] or 0) >= 0.5
    is_fail = nl or ml or gf or fi or ep or he
    expected = "Fail" if is_fail else "Pass"
    if verdict != expected:
        mismatch += 1
        continue
    fail_n += is_fail
    lp_any_n += nl or ml
    gate_any_n += gf or fi or ep or he
    if nl:
        cause_counts["P1_NL"] += 1
    if ml:
        cause_counts["P1_ML"] += 1
    if gf:
        cause_counts["gate_foreign_matter"] += 1
    if fi:
        cause_counts["gate_fiber"] += 1
    if ep:
        cause_counts["gate_extraneous_polymer"] += 1
    if he:
        cause_counts["gate_hema"] += 1

check("every row's verdict recomputes to the same value (0 mismatches)", mismatch == 0)
check("every row's path equals the reconstructed full path, in split order", mismatch == 0)
check(f"fail total is {EXPECT_FAIL:,}", fail_n == EXPECT_FAIL)
check(f"pass total is {EXPECT_PASS:,}", len(out_rows) - fail_n == EXPECT_PASS)
for cause, expected in (("P1_NL", CC["P1_NL"]), ("P1_ML", CC["P1_ML"]),
                        ("gate_foreign_matter", CC["gate_foreign_matter"]),
                        ("gate_fiber", CC["gate_fiber"]),
                        ("gate_extraneous_polymer", CC["gate_extraneous_polymer"]),
                        ("gate_hema", CC["gate_hema"])):
    check(f"cause {cause} is {expected:,}", cause_counts[cause] == expected)
check(f"gate union (at least one flagged class) is {GATE_UNION:,}",
      gate_any_n == GATE_UNION)
check(f"lens union (Missing Lens or Multiple Lenses) is {LP_UNION:,}", lp_any_n == LP_UNION)

# ---------- well-formed paths ----------
bad_paths = [r[0] for r in out_rows
             if not r[0].startswith("/data/FMD_Data_26082026/frozen_data_20261117/images/")
             or not r[0].endswith(".bmp")]
check("every path is a frozen-store image path", not bad_paths)

print()
if failures:
    print(f"VERIFIER FAILED: {len(failures)} check(s)")
    sys.exit(1)
print("VERIFIER PASSED: all checks green")
