"""Read the draft workbook back and assert every headline number against counts_diagonal.json."""
import json
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
D = json.loads((ROOT / "run/fmnd_study_20261210/counts_diagonal.json").read_text(encoding="utf-8"))
wb = load_workbook(ROOT / "reports/fmnd_study_20261210/FMD_Above_Below_Draft_20261210.xlsx")

fails = []


def check(label, got, want):
    ok = got == want
    print(("PASS  " if ok else "FAIL  ") + f"{label}: {got} vs {want}")
    if not ok:
        fails.append(label)


ws = wb["Summary"]
tags = [("P3_FM", 7), ("P3_FIB", 8), ("P3_EP", 9), ("P3_HE", 10)]
for key, row in tags:
    check(f"summary {key} frozen", (ws.cell(row, 2).value, ws.cell(row, 3).value),
          (D["frozen"]["per_class_total"][key].get("above", 0),
           D["frozen"]["per_class_total"][key].get("below", 0)))
    check(f"summary {key} augmented", (ws.cell(row, 4).value, ws.cell(row, 5).value),
          (D["augmented"]["per_class_total"][key].get("above", 0),
           D["augmented"]["per_class_total"][key].get("below", 0)))
    check(f"summary {key} whole", (ws.cell(row, 6).value, ws.cell(row, 7).value),
          (D["whole"][key]["above"], D["whole"][key]["below"]))
check("summary FM&D frozen", (ws.cell(11, 2).value, ws.cell(11, 3).value),
      (D["frozen"]["combined_total"].get("above", 0), D["frozen"]["combined_total"].get("below", 0)))
check("summary FM&D augmented", (ws.cell(11, 4).value, ws.cell(11, 5).value),
      (D["augmented"]["combined_total"].get("above", 0), D["augmented"]["combined_total"].get("below", 0)))
check("summary FM&D whole", (ws.cell(11, 6).value, ws.cell(11, 7).value),
      (D["whole"]["combined"]["above"], D["whole"]["combined"]["below"]))

ws = wb["Test set"]
want = {"Foreign Matter": (246, 109), "Fiber": (198, 11), "Extraneous Polymer": (153, 0),
        "HEMA": (51, 0), "FM&D": (599, 81)}
for row in range(5, 10):
    check(f"test {ws.cell(row, 1).value}", (ws.cell(row, 3).value, ws.cell(row, 4).value),
          want[ws.cell(row, 1).value])
    check(f"test pictures {ws.cell(row, 1).value}", ws.cell(row, 2).value,
          (want[ws.cell(row, 1).value][0] + want[ws.cell(row, 1).value][1]))

ws = wb["Boxes"]
for row in range(5, 10):
    name = ws.cell(row, 1).value
    if name == "FM&D":
        check("boxes FM&D frozen", (ws.cell(row, 2).value, ws.cell(row, 3).value),
              (sum(D["frozen"]["boxes"][k].get("above", 0) for k, _ in
                   [("P3_FM", 0), ("P3_FIB", 0), ("P3_EP", 0), ("P3_HE", 0)]),
               sum(D["frozen"]["boxes"][k].get("below", 0) for k, _ in
                   [("P3_FM", 0), ("P3_FIB", 0), ("P3_EP", 0), ("P3_HE", 0)])))

# Invariants: above + below = pictures; split totals sum to the tag total.
ws = wb["Frozen"]
per_tag_rows = {}
last_name = None
for row in range(5, 25):
    name, split = ws.cell(row, 1).value, ws.cell(row, 2).value
    if name:
        last_name = name
    if not split:
        continue
    name = last_name
    pics, above, below = (ws.cell(row, c).value for c in (3, 4, 5))
    check(f"frozen {name} {split} adds up", above + below, pics)
    per_tag_rows.setdefault(name, {})[split] = pics
for name, splits in per_tag_rows.items():
    check(f"frozen {name} splits sum to total",
          splits.get("Train", 0) + splits.get("Validation", 0) + splits.get("Test", 0),
          splits.get("Total"))

print()
if fails:
    raise SystemExit(f"WORKBOOK AUDIT FAILED: {len(fails)}")
print("WORKBOOK AUDIT PASSED")
