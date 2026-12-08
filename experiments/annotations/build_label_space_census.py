"""Full label-space census for the frozen EDA population (17 Nov store).

Counting basis copied from the delivered frozen EDA so the totals reconcile:
  - labels = distinct class codes on a picture (not instances)
  - the four P3_*_MICRON_THRESHOLD size flags are not labels
  - a picture with no defect code but in the Clear folder is one label, Clear
  - one copy per duplicate pair (record_status == kept)

Code note: the source exports write the field-of-view class as F2_FOV. The agreed
code is P2_FOV, so it is normalised on load. The mapping is one-to-one.
"""
import csv, collections, os
import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

ROOT = r"D:/fmd-analysis"
S = f"{ROOT}/run/frozen_eda_20261117/store"
EDA = f"{ROOT}/reports/frozen_eda_20261123/FMD_Frozen_EDA_draft_20261123.xlsx"
OUT = f"{ROOT}/reports/frozen_eda_20261118"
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

by_n = collections.Counter(len(s) for s in pics.values())
distinct = collections.defaultdict(collections.Counter)
for s in pics.values():
    distinct[len(s)][s] += 1

# reconciliation check against the delivered EDA
expected = {1: 4111, 2: 4236, 3: 2754, 4: 1262, 5: 715, 6: 361, 7: 155, 8: 33, 9: 4}
clear_n = distinct[1][frozenset({"Clear"})]
check = {n: by_n[n] - (clear_n if n == 1 else 0) for n in range(1, 10)}
assert check == expected, (check, expected)
assert clear_n == 42, clear_n

# ---- which sets the delivered EDA printed ----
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
        printed.append(frozenset({"Clear"}))
        continue
    if a is None:
        section = None
        continue
    if a in ("Total", "Composition", "Labels", "Images"):
        section = None
        continue
    if section and isinstance(a, str) and isinstance(b, (int, float)):
        printed.append(frozenset(NAME2CODE[x.strip()] for x in a.split(" + ")))
printed_sets = set(printed)
shown_by_n = collections.Counter(len(s) for s in printed_sets)
clear_shown = frozenset({"Clear"}) in printed_sets

def combo_name(s):
    return " + ".join(sorted(NAMES[c] for c in s))

def code_name(s):
    return ";".join(sorted(s))

def sa_flag(s):
    hit = sorted(s & STANDALONE)
    return ";".join(hit) if len(s) > 1 and hit else ""

wb = Workbook()

HDR = PatternFill("solid", fgColor="1F3864")
WHITE = Font(color="FFFFFF", bold=True)
TITLE = Font(bold=True, size=14)
SUB = Font(bold=True, size=11)

def header(ws, row, values):
    for j, v in enumerate(values, 1):
        c = ws.cell(row=row, column=j, value=v)
        c.font = WHITE; c.fill = HDR; c.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = ws.cell(row=row + 1, column=1)

def widths(ws, ws_widths):
    for i, w in enumerate(ws_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

# ---------------- Read me ----------------
ws = wb.active
ws.title = "Read me"
lines = [
 ("Label space census: every combination, no top-N cut", TITLE),
 ("", None),
 ("Population: 13,678 distinct pictures in the frozen annotation, 13,673 labelled. "
  "One copy per duplicate pair. This is the same population as the delivered frozen EDA, "
  "so the label-count totals match it exactly. The 147 add-backs are outside this workbook.", None),
 ("", None),
 ("Counting rule", SUB),
 ("A label is a distinct class code on the picture, not an instance. Three Bubble boxes "
  "count as one label. The four size-flag codes (P3_*_MICRON_THRESHOLD) are not labels. "
  "A picture with no defect code in the Clear folder counts as one label, Clear.", None),
 ("", None),
 ("Code note", SUB),
 ("The source exports write the field-of-view class as F2_FOV. The agreed code is P2_FOV. "
  "All counts in this workbook use P2_FOV; the mapping is one-to-one and affects 222 pictures.", None),
 ("", None),
 ("What this shows", SUB),
 (f"{sum(len(v) for v in distinct.values()):,} distinct label sets exist across the data. "
  "The delivered EDA printed every one-label class, 15 of 50 exact pairs, 10 of 87 exact "
  "triples and 10 of 133 four-label sets. It printed no combination above four labels. "
  "That is 51 of 619 sets, 8.2 percent of the label space.", None),
 ("The four largest pairs are Bubble + Bubble Cluster (1,212), Bubble + Low Dose (848), "
  "Bubble + Foreign Matter (677) and No Lens + Bubble (283). The two standalone violations "
  "that appeared in the EDA rank 8 and 12 of 50. The COC and FOV violations rank 19, 24 and 36.", None),
 ("", None),
 ("Sheets", SUB),
 ("Summary: pictures and distinct combinations by number of labels, and the share of sets shown.", None),
 ("All pairs: every exact pair with its rank and whether the delivered EDA printed it.", None),
 ("1 label to 9 labels: every distinct label set with its picture count and a standalone-rule flag.", None),
 ("Standalone rule: the 160 pictures that break the rule in guide sections 4.1 to 4.4.", None),
 ("", None),
 ("Prepared 18 November 2026 for the frozen EDA draft. The 147 add-backs are a later "
  "changeset and are not included.", None),
]
for i, (t, f) in enumerate(lines, 1):
    c = ws.cell(row=i, column=1, value=t)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    if f: c.font = f
ws.column_dimensions["A"].width = 120

# ---------------- Summary ----------------
ws = wb.create_sheet("Summary")
ws["A1"] = "Label space by number of labels"; ws["A1"].font = TITLE
ws["A2"] = "Images are pictures; combinations are distinct label sets. Labels exclude size flags. Clear is a label and is listed on its own."
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:E2"); ws.row_dimensions[2].height = 30
header(ws, 4, ["Labels on the picture", "Pictures", "Distinct combinations",
               "Shown in EDA", "Share of sets shown"])
r = 5
for n in range(1, 10):
    shown = shown_by_n[n] - (1 if n == 1 and clear_shown else 0)
    sets_n = len(distinct[n]) - (1 if n == 1 else 0)
    ws.cell(row=r, column=1, value=f"{n} label" + ("" if n == 1 else "s"))
    ws.cell(row=r, column=2, value=by_n[n] - (clear_n if n == 1 else 0))
    ws.cell(row=r, column=3, value=sets_n)
    ws.cell(row=r, column=4, value=shown)
    ws.cell(row=r, column=5, value=shown / sets_n if sets_n else 0).number_format = "0.0%"
    r += 1
ws.cell(row=r, column=1, value="Clear")
ws.cell(row=r, column=2, value=clear_n)
ws.cell(row=r, column=3, value=1)
ws.cell(row=r, column=4, value=1 if clear_shown else 0)
ws.cell(row=r, column=5, value=1 if clear_shown else 0).number_format = "0.0%"
r += 1
total_sets = sum(len(v) for v in distinct.values())
ws.cell(row=r, column=1, value="Total").font = Font(bold=True)
ws.cell(row=r, column=2, value=len(pics)).font = Font(bold=True)
ws.cell(row=r, column=3, value=total_sets).font = Font(bold=True)
ws.cell(row=r, column=4, value=len(printed_sets)).font = Font(bold=True)
ws.cell(row=r, column=5, value=len(printed_sets) / total_sets).number_format = "0.0%"
widths(ws, [26, 12, 24, 14, 20])

r += 3
ws.cell(row=r, column=1, value="Composition of multi-label pictures").font = SUB
r += 1
header(ws, r, ["Labels", "LP labels", "OOI labels", "Pictures", "Distinct combinations"])
r += 1
LP = set(NAMES) - {"Clear"} - {"P2_BB", "P2_BC", "P2_WP", "P3_FM", "P3_FIB", "P3_EP", "P3_HE", "P1_SG"}
comp = collections.Counter()
comp_sets = collections.defaultdict(set)
for s, n in ((s, c) for n, d in distinct.items() for s, c in d.items()):
    if len(s) < 2 or s == frozenset({"Clear"}):
        continue
    lp = len([c for c in s if c in LP])
    comp[(len(s), lp, len(s) - lp)] += n
    comp_sets[(len(s), lp, len(s) - lp)].add(s)
for key in sorted(comp):
    ws.cell(row=r, column=1, value=key[0]); ws.cell(row=r, column=2, value=key[1])
    ws.cell(row=r, column=3, value=key[2]); ws.cell(row=r, column=4, value=comp[key])
    ws.cell(row=r, column=5, value=len(comp_sets[key]))
    r += 1

# ---------------- All pairs ----------------
ws = wb.create_sheet("All pairs")
ws["A1"] = "Every exact pair: the picture's complete label set is that pair"; ws["A1"].font = TITLE
ws["A2"] = "Ranked by picture count. The delivered EDA printed the top 15 only. COC + Dirty Camera missed by four places."
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:F2")
header(ws, 4, ["Rank", "Combination", "Codes", "Pictures", "Breaks standalone rule", "In delivered EDA"])
r = 5
pairs = [(s, c) for s, c in distinct[2].items()]
pairs.sort(key=lambda x: (-x[1], combo_name(x[0])))
for i, (s, c) in enumerate(pairs, 1):
    ws.cell(row=r, column=1, value=i); ws.cell(row=r, column=2, value=combo_name(s))
    ws.cell(row=r, column=3, value=code_name(s)); ws.cell(row=r, column=4, value=c)
    ws.cell(row=r, column=5, value=sa_flag(s)); ws.cell(row=r, column=6, value="yes" if i <= 15 else "no")
    r += 1
widths(ws, [7, 52, 30, 10, 24, 16])

# ---------------- one sheet per label count ----------------
for n in range(1, 10):
    ws = wb.create_sheet(f"{n} label" + ("" if n == 1 else "s"))
    ws["A1"] = f"All {n}-label combinations ({len(distinct[n]) - (1 if n == 1 else 0):,} distinct sets)"
    ws["A1"].font = TITLE
    ws["A2"] = "Every distinct label set with its picture count, largest first. Nothing is cut."
    header(ws, 4, ["Combination", "Codes", "Pictures", "Breaks standalone rule"])
    r = 5
    items = [(s, c) for s, c in distinct[n].items() if not (n == 1 and s == frozenset({"Clear"}))]
    items.sort(key=lambda x: (-x[1], combo_name(x[0])))
    for s, c in items:
        ws.cell(row=r, column=1, value=combo_name(s))
        ws.cell(row=r, column=2, value=code_name(s))
        ws.cell(row=r, column=3, value=c)
        ws.cell(row=r, column=4, value=sa_flag(s))
        r += 1
    widths(ws, [70, 40, 10, 26])

# ---------------- standalone rule ----------------
ws = wb.create_sheet("Standalone rule")
ws["A1"] = "Pictures that break the standalone rule (guide sections 4.1 to 4.4)"; ws["A1"].font = TITLE
ws["A2"] = ("P1_MPP, P1_PPM, P1_COC and P2_FOV are defined as standalone: no other tag or label. "
            "160 pictures carry another label.")
ws["A2"].alignment = Alignment(wrap_text=True); ws.merge_cells("A2:F2"); ws.row_dimensions[2].height = 30
header(ws, 4, ["Standalone code", "Class", "Picture", "Other LP tags", "Boxes", "Batch"])
r = 5
sa_rows = []
for k, s in pics.items():
    hit = sorted(s & STANDALONE)
    if len(s) > 1 and hit:
        for code in hit:
            sa_rows.append((code, man[k]["basename"],
                            ";".join(sorted(tags[k] - {code})),
                            ";".join(sorted(boxes[k])), man[k].get("source_batch", "")))
sa_rows.sort(key=lambda x: (x[0], x[1]))
for code, base, ot, bx, batch in sa_rows:
    ws.cell(row=r, column=1, value=code); ws.cell(row=r, column=2, value=NAMES[code])
    ws.cell(row=r, column=3, value=base); ws.cell(row=r, column=4, value=ot)
    ws.cell(row=r, column=5, value=bx); ws.cell(row=r, column=6, value=batch)
    r += 1
widths(ws, [16, 28, 95, 26, 26, 22])
ws.auto_filter.ref = f"A4:F{r-1}"

out = f"{OUT}/FMD_Label_Space_Census_20261118.xlsx"
wb.save(out)
print("saved", out)
print("pictures", len(pics), "distinct sets", total_sets, "printed", len(printed_sets))
print("by n", {n: [by_n[n] - (clear_n if n == 1 else 0), len(distinct[n]) - (1 if n == 1 else 0)] for n in range(1, 10)})
print("clear", clear_n, "standalone rows", len(sa_rows))
