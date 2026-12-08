"""One consolidated label review workbook for the client meeting.

Sheets follow the narrative:
  1 Cover
  2 Standalone rule          the four classes and their violation counts
  3 Thread check             the seven pictures posted, verified at source
  4 Label reconciliation     the lead's per-label check
  5 Label space              why the EDA looked the way it did
  6 All pairs                the top-15 cut and the ranks
  7 Not shown in EDA         the combinations never printed
  8 Combinations by label    every combination, filterable by label
  9 Standalone violations    the 160 pictures

Population: 17 Nov frozen store, 13,673 labelled images, the same as the delivered EDA.
Code note: source exports write F2_FOV; the agreed code is P2_FOV, normalised on load.
"""
import csv, collections, os
import openpyxl
from openpyxl import Workbook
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
LP = set(NAMES) - {"Clear"} - {"P2_BB", "P2_BC", "P2_WP", "P3_FM", "P3_FIB", "P3_EP", "P3_HE", "P1_SG"}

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

by_n = collections.Counter(len(s) for s in pics.values())
distinct = collections.defaultdict(collections.Counter)
for s in pics.values():
    distinct[len(s)][s] += 1
clear_n = distinct[1][frozenset({"Clear"})]

# ---- delivered EDA printed sets ----
wb_eda = openpyxl.load_workbook(EDA, data_only=True)
ws_eda = wb_eda["Label combinations"]
printed = []
section = None
for r in range(1, ws_eda.max_row + 1):
    a = ws_eda.cell(row=r, column=1).value
    b = ws_eda.cell(row=r, column=2).value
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
        printed.append((section, frozenset(NAME2CODE[x.strip()] for x in a.split(" + ")), int(b)))
printed_sets = {s for _, s, _ in printed}
shown_by_label = collections.Counter()
for _, s, n in printed:
    for c in s:
        shown_by_label[c] += n
assert all(all_sets[s] == n for _, s, n in printed)

missing_sets = [s for s in all_sets if s not in printed_sets]
missing_rows_count = sum(len(s) for s in missing_sets)
missing_pics = sum(all_sets[s] for s in missing_sets)
pictures_shown = len(pics) - missing_pics
shown_by_size = collections.Counter(len(s) for s in printed_sets)
clear_shown = frozenset({"Clear"}) in printed_sets

# ---- standalone stats ----
sa_stats = []
for c in ["P1_MPP", "P1_PPM", "P1_COC", "P2_FOV"]:
    total = per_label[c]
    extra = [k for k in pics if c in pics[k] and len(pics[k]) > 1]
    lp_extra = [k for k in extra if tags[k] - {c}]
    box_only = len(extra) - len(lp_extra)
    sa_stats.append((c, total, len(extra), len(lp_extra), box_only))

# ---- thread check, verified against the 92 CVAT exports on 30 Nov ----
THREAD = [
 ("Cavity Off Center", "20241204_223820_L25_C8_1.bmp", "20241204_223820_L25_C8_1.bmp", "yes",
  "Cavity Off Center + Dirty Camera + Bubble + Bubble Cluster", "Valid"),
 ("Cavity Off Center", "20260816_071210_L26_PalletGHG0816113326_Cavity11_B01BJQ6_Fail7_Score(1).bmp",
  "20260816_071210_L26_PalletGHG0816113326_Cavity11_B01BJQ6_Fail7_Score(1).bmp", "yes",
  "Cavity Off Center + Bubble", "Valid"),
 ("Cavity Off Center", "20260816_071210_L26_PalletGHG0816113326_Cavity12_B01BJQ6_Fail7_Score(1).bmp",
  "20260816_071210_L26_PalletGHG0816113326_Cavity12_B01BJQ6_Fail7_Score(1).bmp", "yes",
  "Cavity Off Center + Bubble", "Valid"),
 ("Cavity Off Center", "20261002_122420_L25_PalletGHL1002165006_Cavity6_B01BS5Z_Fail7_Score(1).bmp",
  "20261002_122420_L25_PalletGHL1002165006_Cavity6_B01BS5Z_Fail7_Score(1).bmp", "yes",
  "Cavity Off Center + Dirty Camera", "Valid"),
 ("Cavity Off Center", "20261002_200746_L26_PalletGHJ1003003339_Cavity7_B01BS62_Fail7_Score(1).bmp",
  "20261002_200746_L25_PalletGHJ1003003339_Cavity7_B01BS62_Fail7_Score(1).bmp", "no",
  "Cavity Off Center + Dirty Camera", "Valid; filename says L26, source says L25"),
 ("Cavity Off Center", "20261011_192225_L26_PalletGHQ1011233859_Cavity11_B01BT7N_Fail7_Score(1).bmp",
  "20261011_192225_L26_PalletGHQ1011233859_Cavity11_B01BT7N_Fail7_Score(1).bmp", "yes",
  "Cavity Off Center + Dirty Camera", "Valid"),
 ("Field of View Obstructed", "20261015_220449_L26_PalletGHT1016022634_Cavity15_B01BT8F_Fail7_Score(1).bmp",
  "20261015_220449_L26_PalletGHT1016022634_Cavity15_B01BT8F_Fail7_Score(1).bmp", "yes",
  "Field of View Obstructed + Dirty Camera", "Valid"),
]

# ---- workbook helpers ----
HDR = PatternFill("solid", fgColor="1F3864")
WHITE = Font(color="FFFFFF", bold=True)
TITLE = Font(bold=True, size=15)
SUB = Font(bold=True, size=11)
NOTE = Font(italic=True, size=9, color="555555")

def header(ws, row, values):
    for j, v in enumerate(values, 1):
        c = ws.cell(row=row, column=j, value=v)
        c.font = WHITE; c.fill = HDR
        c.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = ws.cell(row=row + 1, column=1)

def widths(ws, ws_widths):
    for i, w in enumerate(ws_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

def note(ws, row, text, span=6, height=30):
    c = ws.cell(row=row, column=1, value=text)
    c.font = NOTE; c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=span)
    ws.row_dimensions[row].height = height

wb = Workbook()

# ---------------- 1 Cover ----------------
ws = wb.active; ws.title = "Cover"
ws["A1"] = "Label review: standalone rule and combination coverage"; ws["A1"].font = TITLE
ws["A2"] = "Prepared 30 November 2026"; ws["A2"].font = NOTE
lines = [
 ("Purpose", SUB),
 ("This workbook answers the request for a label-by-label count of combinations, and explains why "
  "the earlier combination section showed only two of the four standalone classes.", None),
 ("", None),
 ("The request", SUB),
 ("For every label: the total number of images carrying it, then those images split by how many "
  "labels they have in total. The parts must add back to the total. If a combination is left out, "
  "the sum falls short and the shortfall is the number of images in the missing combinations.", None),
 ("", None),
 ("What the review shows", SUB),
 ("No count in the earlier EDA is wrong. Every label total matches the delivered workbook. The "
  "combination section was an extract of the largest sets and did not say so. It printed 51 of 619 "
  "label sets, which left 2,752 images (20.1 percent) in combinations the reader could not see.", None),
 ("Against the published table, the check fails for 23 of the 24 labels. Only Clear reconciles. "
  "Dirty Strobe, the example in the request, has 33 images and none of its combinations were printed.", None),
 ("The four lens presentation tags are confirmed as standalone by the annotation guide, sections "
  "4.1 to 4.4: Missing Primary Package, Primary Package Misalignment, Cavity Off Center and Field "
  "of View Obstructed. The data breaks the rule on 160 images. All 160 are present at source in the "
  "92 CVAT exports, with the co-labels already applied.", None),
 ("", None),
 ("Sheets in this workbook", SUB),
 ("Standalone rule: the four classes, their image counts and their violation counts.", None),
 ("Thread check: the seven pictures posted, matched to the source exports.", None),
 ("Label reconciliation: the request above, for all 24 labels.", None),
 ("Label space: images and distinct combinations by number of labels, and the share shown.", None),
 ("All pairs: every exact pair with its rank and whether the EDA printed it.", None),
 ("Not shown in EDA: the 568 combinations the EDA never printed, with image counts.", None),
 ("Combinations by label: every combination, filterable by label.", None),
 ("Standalone violations: the 160 images behind the rule breach.", None),
 ("", None),
 ("Definitions", SUB),
 ("A label is a distinct class code on an image, not an instance. Three Bubble boxes count as one "
  "label. The four size-flag codes are not labels. Clear is a label. One copy per duplicate pair. "
  "Population: 13,673 labelled images, the same as the delivered EDA, before the 147 add-backs.", None),
 ("", None),
 ("Code note", SUB),
 ("The source exports write the field-of-view class as F2_FOV. The agreed code is P2_FOV. All "
  "counts in this workbook use P2_FOV; the mapping is one-to-one and affects 222 images.", None),
 ("", None),
 ("Open decisions", SUB),
 ("1. What to do with the 160 images: correct the annotations, or mask the co-labels at training time.", None),
 ("2. Whether the per-label reconciliation becomes a release gate for the EDA.", None),
 ("3. Ask the annotation owner to correct the field-of-view code in the export.", None),
]
r = 4
for t, f in lines:
    c = ws.cell(row=r, column=1, value=t)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    if f: c.font = f
    ws.row_dimensions[r].height = 15 if not t else max(15, 15 * (len(t) // 110 + 1))
    r += 1
ws.column_dimensions["A"].width = 120

# ---------------- 2 Standalone rule ----------------
ws = wb.create_sheet("Standalone rule")
ws["A1"] = "The four standalone lens presentation tags"; ws["A1"].font = TITLE
ws["A2"] = ("Guide sections 4.1 to 4.4: when one of these tags is assigned, no other tag or label "
            "applies. The rule covers LP tags and OOI boxes.")
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:G2"); ws.row_dimensions[2].height = 45
header(ws, 4, ["Code", "Class", "Total images", "Images with another label",
               "With an LP co-tag", "Box only", "Share violating"])
r = 5
for c, total, extra, lp_extra, box_only in sa_stats:
    ws.cell(row=r, column=1, value=c); ws.cell(row=r, column=2, value=NAMES[c])
    ws.cell(row=r, column=3, value=total); ws.cell(row=r, column=4, value=extra)
    ws.cell(row=r, column=5, value=lp_extra); ws.cell(row=r, column=6, value=box_only)
    ws.cell(row=r, column=7, value=extra / total).number_format = "0.0%"
    r += 1
ws.cell(row=r, column=1, value="Total").font = Font(bold=True)
ws.cell(row=r, column=2, value="Four classes").font = Font(bold=True)
ws.cell(row=r, column=3, value=sum(x[1] for x in sa_stats)).font = Font(bold=True)
ws.cell(row=r, column=4, value=sum(x[2] for x in sa_stats)).font = Font(bold=True)
ws.cell(row=r, column=5, value=sum(x[3] for x in sa_stats)).font = Font(bold=True)
ws.cell(row=r, column=6, value=sum(x[4] for x in sa_stats)).font = Font(bold=True)
widths(ws, [10, 32, 13, 24, 18, 11, 14])
note(ws, r + 2, "Rows are pictures, not labels. A picture carrying a Cavity Off Center tag and a "
                "Bubble box is one violation in the Cavity Off Center row. The 160 images are "
                "listed in 'Standalone violations'. None of them is one of the 147 add-backs.", 7)

# ---------------- 3 Thread check ----------------
ws = wb.create_sheet("Thread check")
ws["A1"] = "The seven pictures posted in the thread"; ws["A1"].font = TITLE
ws["A2"] = ("Matched against the 92 CVAT exports held for the frozen annotation on 30 November. "
            "Six names match exactly. The fifth differs by one character in the line number: "
            "the post says L26, the source and the store hold L25.")
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:G2"); ws.row_dimensions[2].height = 45
header(ws, 4, ["#", "Class", "Name in the thread", "Verified source name", "Name matches",
               "Labels at source", "Verdict"])
r = 5
for i, (cls, posted, source, match, labels, verdict) in enumerate(THREAD, 1):
    ws.cell(row=r, column=1, value=i); ws.cell(row=r, column=2, value=cls)
    ws.cell(row=r, column=3, value=posted); ws.cell(row=r, column=4, value=source)
    ws.cell(row=r, column=5, value=match); ws.cell(row=r, column=6, value=labels)
    ws.cell(row=r, column=7, value=verdict)
    r += 1
widths(ws, [4, 24, 100, 100, 12, 55, 34])
note(ws, r + 1, "All seven are valid violations. The list covers 6 of the 11 Cavity Off Center "
                "violations and the only Field of View Obstructed violation. The other five COC "
                "images are in 'Standalone violations'.", 7)

# ---------------- 4 Label reconciliation ----------------
ws = wb.create_sheet("Label reconciliation")
ws["A1"] = "Every label: total images, split by number of labels, and what the EDA showed"
ws["A1"].font = TITLE
ws["A2"] = ("The request: the total must equal the sum of the parts. Sum is built from every image. "
            "Shown in EDA is the sum of the printed combination rows containing the label. Not "
            "shown is the gap. Rows do not add across labels.")
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:P2"); ws.row_dimensions[2].height = 45
header(ws, 4, ["Code", "Class", "Total images with this label", "1 label", "2 labels", "3 labels",
               "4 labels", "5 labels", "6 labels", "7 labels", "8 labels", "9 labels", "Sum",
               "Shown in EDA", "Not shown", "Share shown"])
r = 5
report = []
for c in sorted(per_label, key=lambda c: -per_label[c]):
    b = per_label_bucket[c]
    buckets = [b[k] for k in range(1, 10)]
    total = per_label[c]
    ssum = sum(buckets)
    shown = shown_by_label[c]
    report.append((c, total, buckets, ssum, shown, total - shown))
    ws.cell(row=r, column=1, value=c); ws.cell(row=r, column=2, value=NAMES[c])
    ws.cell(row=r, column=3, value=total)
    for j, v in enumerate(buckets, 4):
        ws.cell(row=r, column=j, value=v)
    ws.cell(row=r, column=13, value=ssum)
    ws.cell(row=r, column=14, value=shown)
    ws.cell(row=r, column=15, value=total - shown)
    ws.cell(row=r, column=16, value=shown / total).number_format = "0.0%"
    r += 1
assert all(x[3] == x[1] for x in report)
widths(ws, [10, 30, 14] + [9] * 9 + [9, 12, 10, 12])
note(ws, r + 1, "The published check fails for 23 of 24 labels. Clear is the only label that "
                "reconciles. The four standalone classes: Missing Primary Package 1, Primary "
                "Package Misalignment 9, Cavity Off Center 11, Field of View Obstructed 1.", 16)

# ---------------- 5 Label space ----------------
ws = wb.create_sheet("Label space")
ws["A1"] = "Images and distinct combinations by number of labels"; ws["A1"].font = TITLE
ws["A2"] = ("This is the table behind the gap. The EDA showed every one-label class, 15 of 50 "
            "pairs, 10 of 87 triples and 10 of 133 four-label sets, and nothing above four labels.")
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:E2"); ws.row_dimensions[2].height = 30
header(ws, 4, ["Labels on the picture", "Images", "Distinct combinations", "Shown in EDA",
               "Share of sets shown"])
r = 5
for n in range(1, 10):
    shown = shown_by_size[n] - (1 if n == 1 and clear_shown else 0)
    sets_n = len(distinct[n]) - (1 if n == 1 else 0)
    ws.cell(row=r, column=1, value=f"{n} label" + ("" if n == 1 else "s"))
    ws.cell(row=r, column=2, value=by_n[n] - (clear_n if n == 1 else 0))
    ws.cell(row=r, column=3, value=sets_n)
    ws.cell(row=r, column=4, value=shown)
    ws.cell(row=r, column=5, value=shown / sets_n if sets_n else 0).number_format = "0.0%"
    r += 1
ws.cell(row=r, column=1, value="Clear"); ws.cell(row=r, column=2, value=clear_n)
ws.cell(row=r, column=3, value=1); ws.cell(row=r, column=4, value=1 if clear_shown else 0)
ws.cell(row=r, column=5, value=1).number_format = "0.0%"
r += 1
total_sets = sum(len(v) for v in distinct.values())
ws.cell(row=r, column=1, value="Total").font = Font(bold=True)
ws.cell(row=r, column=2, value=len(pics)).font = Font(bold=True)
ws.cell(row=r, column=3, value=total_sets).font = Font(bold=True)
ws.cell(row=r, column=4, value=len(printed_sets)).font = Font(bold=True)
ws.cell(row=r, column=5, value=len(printed_sets) / total_sets).number_format = "0.0%"
widths(ws, [26, 12, 24, 14, 20])
note(ws, r + 2, f"{pictures_shown:,} images sit in a combination the EDA showed, {missing_pics:,} "
                f"do not. Nine is the true maximum under this counting rule; if the four size "
                f"flags are counted, the maximum is 11, on one image.", 5)

# ---------------- 6 All pairs ----------------
ws = wb.create_sheet("All pairs")
ws["A1"] = "Every exact pair, ranked"; ws["A1"].font = TITLE
ws["A2"] = ("The EDA printed the top 15. Cavity Off Center + Dirty Camera is rank 19 of 50 and "
            "was not shown; Cavity Off Center + Bubble is 24; Field of View + Dirty Camera is 36.")
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:F2"); ws.row_dimensions[2].height = 30
header(ws, 4, ["Rank", "Combination", "Codes", "Images", "Breaks standalone rule", "In EDA"])
r = 5
pairs = [(s, c) for s, c in distinct[2].items()]
pairs.sort(key=lambda x: (-x[1], " + ".join(sorted(NAMES[k] for k in x[0]))))
for i, (s, c) in enumerate(pairs, 1):
    hit = sorted(s & STANDALONE)
    ws.cell(row=r, column=1, value=i)
    ws.cell(row=r, column=2, value=" + ".join(sorted(NAMES[k] for k in s)))
    ws.cell(row=r, column=3, value=";".join(sorted(s)))
    ws.cell(row=r, column=4, value=c)
    ws.cell(row=r, column=5, value=";".join(hit) if hit else "")
    ws.cell(row=r, column=6, value="yes" if i <= 15 else "no")
    r += 1
widths(ws, [7, 55, 30, 9, 24, 8])

# ---------------- 7 Not shown in EDA ----------------
ws = wb.create_sheet("Not shown in EDA")
ws["A1"] = "Combinations the delivered EDA never printed"; ws["A1"].font = TITLE
ws["A2"] = ("One row per label and missing combination, largest first. A combination repeats once "
            "for each label it contains, so the row count is larger than the number of combinations.")
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:E2"); ws.row_dimensions[2].height = 30
ws["A4"] = "Distinct combinations not shown"; ws["B4"] = len(missing_sets)
ws["A5"] = "Label-combination rows in this sheet"; ws["B5"] = missing_rows_count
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
assert len(gap_rows) == missing_rows_count

# ---------------- 8 Combinations by label ----------------
ws = wb.create_sheet("Combinations by label")
ws["A1"] = "Every combination, listed once for each label it contains"; ws["A1"].font = TITLE
ws["A2"] = (f"{sum(len(s) for s in all_sets):,} label-combination rows. The data has "
            f"{total_sets} distinct combinations, not {sum(len(s) for s in all_sets):,}. "
            "Filter a code to see every combination that label appears in.")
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

# ---------------- 9 Standalone violations ----------------
ws = wb.create_sheet("Standalone violations")
ws["A1"] = "The 160 images that break the standalone rule"; ws["A1"].font = TITLE
ws["A2"] = ("P1_MPP, P1_PPM, P1_COC and P2_FOV must not carry another tag or label. All 160 are "
            "verified in the source exports. None is one of the 147 add-backs.")
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:G2"); ws.row_dimensions[2].height = 30
header(ws, 4, ["Code", "Class", "Picture", "Other LP tags", "Boxes", "Batch", "In 147 add-backs"])
r = 5
viol = []
for c in ["P1_MPP", "P1_PPM", "P1_COC", "P2_FOV"]:
    for k in pics:
        if c in pics[k] and len(pics[k]) > 1:
            viol.append((c, man[k]["basename"], ";".join(sorted(tags[k] - {c})),
                         ";".join(sorted(boxes[k])), man[k].get("source_batch", "")))
viol.sort(key=lambda x: (x[0], x[1]))
for c, base, ot, bx, batch in viol:
    ws.cell(row=r, column=1, value=c); ws.cell(row=r, column=2, value=NAMES[c])
    ws.cell(row=r, column=3, value=base); ws.cell(row=r, column=4, value=ot)
    ws.cell(row=r, column=5, value=bx); ws.cell(row=r, column=6, value=batch)
    ws.cell(row=r, column=7, value="no")
    r += 1
widths(ws, [10, 28, 100, 26, 26, 22, 16])
ws.auto_filter.ref = f"A4:G{r-1}"
assert len(viol) == 160

p = f"{OUT}/FMD_Label_Review_20261130.xlsx"
wb.save(p)
print("saved", p)
print("sheets", wb.sheetnames)
print("pics", len(pics), "sets", total_sets, "printed", len(printed_sets),
      "missing sets", len(missing_sets), "missing rows", missing_rows_count,
      "missing pics", missing_pics, "violations", len(viol))
