"""Per-label reconciliation: the check the lead described.

For every label L:
  total = pictures carrying L
  buckets[k] = pictures carrying L whose complete label set has k labels
  sum(buckets) == total                      (identity on a complete table)
  shown(L) = sum of the EDA's printed combination rows containing L
  not_shown = total - shown                  (pictures in combinations the EDA never printed)

Counting basis matches the delivered frozen EDA: distinct class codes, size flags
excluded, Clear separate, one copy per duplicate pair.

Code note: the source exports write the field-of-view class as F2_FOV. The agreed
code is P2_FOV, so it is normalised on load. The mapping is one-to-one.
"""
import csv, collections, os
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

ROOT = r"D:/fmd-analysis"
S = f"{ROOT}/run/frozen_eda_20261117/store"
EDA = f"{ROOT}/reports/frozen_eda_20261123/FMD_Frozen_EDA_draft_20261123.xlsx"
OUT = f"{ROOT}/reports/frozen_eda_20261130"
os.makedirs(OUT, exist_ok=True)

CODE_ALIAS = {"F2_FOV": "P2_FOV"}

def norm(code):
    return CODE_ALIAS.get(code, code)

def rows(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

man = {r["picture_key"]: r for r in rows(f"{S}/manifest.csv")
       if r.get("record_status", "kept") == "kept"}
tags = collections.defaultdict(set)
boxes = collections.defaultdict(set)
for r in rows(f"{S}/labels/tags.csv"):
    if r["picture_key"] in man:
        tags[r["picture_key"]].add(norm(r["code"]))
for r in rows(f"{S}/labels/boxes.csv"):
    if r["picture_key"] in man:
        boxes[r["picture_key"]].add(norm(r["code"]))

GATES = {"P3_FM_MICRON_THRESHOLD", "P3_FIB_MICRON_THRESHOLD",
         "P3_EP_MICRON_THRESHOLD", "P3_HE_MICRON_THRESHOLD"}
STANDALONE = {"P1_MPP", "P1_PPM", "P1_COC", "P2_FOV"}

NAMES = {
 "P1_MPP": "Missing Primary Package", "P1_PPM": "Primary Package Misalignment",
 "P1_COC": "Cavity Off Center", "P2_FOV": "Field of View Obstructed",
 "P1_ML": "Multiple Lens", "P1_NL": "No Lens", "P1_FL": "Folded Lens",
 "P1_TL": "Torn Lens", "P1_LR": "Lens Rupture", "P1_EBC": "Edge Bottle-Capped",
 "P2_DC": "Dirty Camera", "P2_DS": "Dirty Strobe", "P2_LD": "Low Dose",
 "P2_LOC": "Lens Off Center", "P2_BSC": "Bubble Scatter", "P2_BB": "Bubble",
 "P2_BC": "Bubble Cluster", "P2_WP": "Wet Package", "P3_FM": "Foreign Matter",
 "P3_FIB": "Fiber", "P3_EP": "Extraneous Polymer", "P3_HE": "HEMA",
 "P1_SG": "Surface Groove", "Clear": "Clear",
}
NAME2CODE = {v: k for k, v in NAMES.items()}

pics = {}
for k, r in man.items():
    s = frozenset((tags[k] | boxes[k]) - GATES)
    if not s and r["is_clear_source"] == "yes":
        s = frozenset({"Clear"})
    if s:
        pics[k] = s

all_sets = collections.Counter(pics.values())
per_label = collections.Counter()
per_label_bucket = collections.defaultdict(collections.Counter)
for s, n in all_sets.items():
    for c in s:
        per_label[c] += n
        per_label_bucket[c][len(s)] += n

# ---- read the delivered EDA's printed combinations ----
wb = openpyxl.load_workbook(EDA, data_only=True)
ws = wb["Label combinations"]
printed = []  # (section, set, count)
section = None
for r in range(1, ws.max_row + 1):
    a = ws.cell(row=r, column=1).value
    b = ws.cell(row=r, column=2).value
    if a in ("Single label", "Exact pair (the complete label set)", "Exact label set"):
        section = a
        continue
    if a == "Clear" and isinstance(b, (int, float)):
        printed.append(("Clear", frozenset({"Clear"}), int(b)))
        continue
    if a is None:
        section = None
        continue
    if a in ("Total", "Composition", "Labels", "Images"):
        section = None
        continue
    if section and isinstance(a, str) and isinstance(b, (int, float)):
        names = [x.strip() for x in a.split(" + ")]
        try:
            codes = frozenset(NAME2CODE[x] for x in names)
        except KeyError:
            print("UNMAPPED", a)
            continue
        printed.append((section, codes, int(b)))

printed_sets = {s for _, s, _ in printed}
shown_by_label = collections.Counter()
for _, s, n in printed:
    for c in s:
        shown_by_label[c] += n

mismatch = [(s, n, all_sets[s]) for _, s, n in printed if all_sets[s] != n]
print("printed rows", len(printed), "count mismatches", len(mismatch))
print("printed pairs", sum(1 for x in printed if len(x[1]) == 2),
      "triples", sum(1 for x in printed if len(x[1]) == 3),
      "four", sum(1 for x in printed if len(x[1]) == 4))
assert not mismatch

print()
print("CODE      TOTAL  1    2    3    4    5   6  7  8  9  SUM  SHOWN  MISSING  SHARE")
report = []
for c in sorted(per_label, key=lambda c: -per_label[c]):
    b = per_label_bucket[c]
    buckets = [b[k] for k in range(1, 10)]
    total = per_label[c]
    ssum = sum(buckets)
    shown = shown_by_label[c]
    report.append((c, total, buckets, ssum, shown, total - shown))
    print(f"{c:9s} {total:5d} " + " ".join(f"{x:4d}" for x in buckets) +
          f" {ssum:5d} {shown:6d} {total-shown:8d} {shown/total:6.1%}")

assert all(r[3] == r[1] for r in report)

missing_sets = [s for s in all_sets if s not in printed_sets]
missing_rows = sum(len(s) for s in missing_sets)
missing_pics = sum(all_sets[s] for s in missing_sets)
print()
print("sets total", len(all_sets), "printed", len(printed_sets),
      "missing", len(missing_sets), "missing rows", missing_rows,
      "missing pictures", missing_pics,
      "pictures shown", len(pics) - missing_pics)

# ---- workbook ----
HDR = PatternFill("solid", fgColor="1F3864"); WHITE = Font(color="FFFFFF", bold=True)
TITLE = Font(bold=True, size=14); SUB = Font(bold=True, size=11)

def header(ws, row, values):
    for j, v in enumerate(values, 1):
        c = ws.cell(row=row, column=j, value=v)
        c.font = WHITE; c.fill = HDR
        c.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = ws.cell(row=row + 1, column=1)

def widths(ws, ws_widths):
    for i, w in enumerate(ws_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

out = openpyxl.Workbook()
ws = out.active; ws.title = "Read me"
lines = [
 ("Label by label reconciliation", TITLE), ("", None),
 ("The check: for each label, the total number of images carrying it. Those images partition "
  "by how many labels they have in total. The parts must add back to the total. If a "
  "combination is missing from the published table, the sum falls short, and the shortfall "
  "is the number of images in the missing combinations.", None),
 ("", None),
 ("Two columns carry the answer", SUB),
 ("Sum: the full census. It equals the total for every label, because it is built from every "
  "image. This proves the arithmetic works but cannot find a missing row, since nothing is "
  "missing here.", None),
 ("Shown in EDA: the sum of the combination rows the delivered EDA actually printed, for that "
  "label. Not shown is the total minus that figure. This is the column that finds the gap.", None),
 ("", None),
 ("Headline", SUB),
 ("The published table falls short for 23 of the 24 labels. Only Clear reconciles. Dirty Strobe, "
  "the example in the request, has 33 images and none of its combinations were printed: "
  "not shown 33. The four standalone classes: Missing Primary Package 1, Primary Package "
  "Misalignment 9, Cavity Off Center 11, Field of View Obstructed 1. Across the whole label "
  "space, 2,752 images (20.1 percent) sit in combinations the EDA never printed.", None),
 ("", None),
 ("How to read the rows", SUB),
 ("Rows do not add across labels. An image carrying Cavity Off Center, Dirty Camera and Bubble "
  "appears in the Cavity Off Center row, the Dirty Camera row and the Bubble row. Each row is a "
  "complete partition of that label's images; the rows are not a partition of the dataset.", None),
 ("", None),
 ("Code note", SUB),
 ("The source exports write the field-of-view class as F2_FOV. The agreed code is P2_FOV. All "
  "counts in this workbook use P2_FOV; the mapping is one-to-one and affects 222 images.", None),
 ("", None),
 ("Sheets", SUB),
 ("Reconciliation: one row per label, buckets 1 to 9, the sum, shown in EDA, not shown, share shown.", None),
 ("Not shown in EDA: the 568 combinations the EDA never printed, with their image counts.", None),
 ("Combinations by label: every combination containing each label, filterable by code.", None),
 ("", None),
 ("Basis: distinct class codes, size-flag codes excluded, Clear separate, one copy per duplicate "
  "pair. Population 13,673 labelled images, the same as the delivered EDA, before the 147 "
  "add-backs. The add-backs are outside this workbook.", None),
]
for i, (t, f) in enumerate(lines, 1):
    c = ws.cell(row=i, column=1, value=t); c.alignment = Alignment(wrap_text=True, vertical="top")
    if f: c.font = f
ws.column_dimensions["A"].width = 120

ws = out.create_sheet("Reconciliation")
ws["A1"] = "Every label: total images, split by number of labels, and what the EDA showed"
ws["A1"].font = TITLE
ws["A2"] = ("Sum is the full census and must equal the total. Shown in EDA is the sum of the EDA's "
            "printed combination rows containing the label. Not shown is what the EDA never showed.")
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:P2"); ws.row_dimensions[2].height = 30
header(ws, 4, ["Code", "Class", "Total images with this label", "1 label", "2 labels", "3 labels",
               "4 labels", "5 labels", "6 labels", "7 labels", "8 labels", "9 labels", "Sum",
               "Shown in EDA", "Not shown", "Share shown"])
r = 5
for c, total, buckets, ssum, shown, missing in report:
    ws.cell(row=r, column=1, value=c)
    ws.cell(row=r, column=2, value=NAMES[c])
    ws.cell(row=r, column=3, value=total)
    for j, v in enumerate(buckets, 4):
        ws.cell(row=r, column=j, value=v)
    ws.cell(row=r, column=13, value=ssum)
    ws.cell(row=r, column=14, value=shown)
    ws.cell(row=r, column=15, value=missing)
    ws.cell(row=r, column=16, value=shown / total).number_format = "0.0%"
    r += 1
widths(ws, [10, 30, 14] + [9] * 9 + [9, 12, 10, 12])

ws = out.create_sheet("Not shown in EDA")
ws["A1"] = "Combinations the delivered EDA never printed"; ws["A1"].font = TITLE
ws["A2"] = ("One row per label and missing combination, largest first. This is the evidence behind "
            "the Not shown column. A combination repeats once for each label it contains.")
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:E2"); ws.row_dimensions[2].height = 30
ws["A4"] = "Distinct combinations not shown"; ws["B4"] = len(missing_sets)
ws["A5"] = "Label-combination rows in this sheet"; ws["B5"] = missing_rows
ws["A6"] = "Images in those combinations"; ws["B6"] = missing_pics
for row in (4, 5, 6):
    ws.cell(row=row, column=1).font = SUB
    ws.cell(row=row, column=2).font = Font(bold=True)
header(ws, 8, ["Code", "Class", "Missing combination", "Labels in set", "Images"])
r = 9
gap_rows = []
for c in per_label:
    for s in missing_sets:
        if c in s:
            gap_rows.append((c, s, len(s), all_sets[s]))
gap_rows.sort(key=lambda x: (x[0], -x[3]))
for c, s, k, n in gap_rows:
    ws.cell(row=r, column=1, value=c); ws.cell(row=r, column=2, value=NAMES[c])
    ws.cell(row=r, column=3, value=" + ".join(sorted(NAMES[x] for x in s)))
    ws.cell(row=r, column=4, value=k); ws.cell(row=r, column=5, value=n); r += 1
widths(ws, [10, 30, 90, 12, 10])
ws.auto_filter.ref = f"A8:E{r-1}"
assert len(gap_rows) == missing_rows

ws = out.create_sheet("Combinations by label")
ws["A1"] = "Every combination, listed once for each label it contains"; ws["A1"].font = TITLE
ws["A2"] = ("Filter a code to see every combination that label appears in. The sheet holds "
            f"{sum(len(s) for s in all_sets):,} label-combination rows, not that many distinct "
            f"combinations: the data has {len(all_sets)} distinct combinations.")
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:F2"); ws.row_dimensions[2].height = 30
header(ws, 4, ["Code", "Class", "Combination", "Labels in set", "Images", "Breaks standalone rule"])
r = 5
by_label_rows = []
for c in per_label:
    for s, n in all_sets.items():
        if c in s:
            by_label_rows.append((c, s, len(s), n, "yes" if (len(s) > 1 and c in STANDALONE) else ""))
by_label_rows.sort(key=lambda x: (x[0], -x[3]))
for c, s, k, n, sa in by_label_rows:
    ws.cell(row=r, column=1, value=c); ws.cell(row=r, column=2, value=NAMES[c])
    ws.cell(row=r, column=3, value=" + ".join(sorted(NAMES[x] for x in s)))
    ws.cell(row=r, column=4, value=k); ws.cell(row=r, column=5, value=n)
    ws.cell(row=r, column=6, value=sa); r += 1
widths(ws, [10, 30, 90, 12, 10, 20])
ws.auto_filter.ref = f"A4:F{r-1}"

p = f"{OUT}/FMD_Label_Reconciliation_20261130.xlsx"
out.save(p)
print("\nsaved", p)
print("gap rows", len(gap_rows), "combination rows", len(by_label_rows))
print("labels with a shortfall", sum(1 for x in report if x[5] > 0), "of", len(report))
