"""Draft workbook: FM&D pictures above and below the size threshold, measured on the diagonal.

DRAFT for review, not for circulation. Numbers come from counts_diagonal.json (the
diagonal assessment of 10 December). The final workbook is rebuilt through the workbook
worker once the content is settled.

Run: env -u PYTHONPATH .venv/Scripts/python.exe run/fmnd_study_20261210/build_draft_workbook.py
"""
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[2]
DATA = json.loads((ROOT / "run/fmnd_study_20261210/counts_diagonal.json").read_text(encoding="utf-8"))
OUT = ROOT / "reports/fmnd_study_20261210/FMD_Above_Below_Draft_20261210.xlsx"
OUT.parent.mkdir(parents=True, exist_ok=True)

TAGS = [("P3_FM", "Foreign Matter"), ("P3_FIB", "Fiber"),
        ("P3_EP", "Extraneous Polymer"), ("P3_HE", "HEMA")]
TITLE = Font(bold=True, size=14)
LINE = Font(italic=True, size=10, color="444444")
HEAD = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="1F4E79")
TOTAL_FILL = PatternFill("solid", fgColor="D9E2F3")
NUM = "#,##0"
WIDTH = {"A": 30}


def sheet(wb, name):
    ws = wb.create_sheet(name)
    return ws


def title(ws, text, line, width=6):
    ws.cell(row=1, column=1, value=text).font = TITLE
    ws.cell(row=2, column=1, value=line).font = LINE
    ws.cell(row=2, column=1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[2].height = 30


def table(ws, start_row, headers, rows, total_last=False):
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=start_row, column=c, value=h)
        cell.font = HEAD
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for r, values in enumerate(rows, start_row + 1):
        for c, v in enumerate(values, 1):
            cell = ws.cell(row=r, column=c, value=v)
            if c > 1 and isinstance(v, int):
                cell.number_format = NUM
            if total_last and r == start_row + len(rows):
                cell.fill = TOTAL_FILL
                cell.font = Font(bold=True)
    return start_row + len(rows)


def widths(ws, mapping):
    for col, w in mapping.items():
        ws.column_dimensions[col].width = w


wb = Workbook()
wb.remove(wb.active)

# ---------------- Summary ----------------
ws = sheet(wb, "Summary")
title(ws, "FM&D size study (draft)",
      "Draft for review. Pictures above and below the size threshold, measured on the "
      "diagonal of the defect box, by tag and population.")
ws.cell(row=4, column=1, value="Size threshold (microns)").font = Font(bold=True)
ws.cell(row=4, column=2, value=300).number_format = NUM

f, a, w = DATA["frozen"], DATA["augmented"], DATA["whole"]
rows = []
for key, label in TAGS:
    rows.append([label,
                 f["per_class_total"][key].get("above", 0), f["per_class_total"][key].get("below", 0),
                 a["per_class_total"][key].get("above", 0), a["per_class_total"][key].get("below", 0),
                 w[key]["above"], w[key]["below"]])
rows.append(["FM&D", f["combined_total"].get("above", 0), f["combined_total"].get("below", 0),
             a["combined_total"].get("above", 0), a["combined_total"].get("below", 0),
             w["combined"]["above"], w["combined"]["below"]])
table(ws, 6, ["Tag", "Frozen above threshold", "Frozen below threshold",
              "Augmented above threshold", "Augmented below threshold",
              "Whole above threshold", "Whole below threshold"], rows, total_last=True)
ws.cell(row=13, column=1,
        value="Each picture is counted once per tag by its largest diagonal. "
              "The FM&D row counts each picture once.").font = LINE
widths(ws, {"A": 22, **{get_column_letter(i): 17 for i in range(2, 8)}})
ws.freeze_panes = "A7"

# ---------------- Frozen ----------------
ws = sheet(wb, "Frozen")
title(ws, "Frozen pictures by split",
      "Labelled original pictures, counted once per tag by the largest diagonal on the picture.")
SPLIT = {"Train": "train", "Validation": "val", "Test": "test", "Total": "total"}
rows, first = [], True
for key, label in TAGS:
    for s in ["Train", "Validation", "Test", "Total"]:
        d = f["per_class"][key][SPLIT[s]]
        rows.append([label if first else None, s, d.get("above", 0) + d.get("below", 0),
                     d.get("above", 0), d.get("below", 0)])
        first = False
end = table(ws, 4, ["Tag", "Split", "Pictures", "Above threshold", "Below threshold"], rows)
for s in ["Train", "Validation", "Test", "Total"]:
    d = f["combined"][SPLIT[s]]
    end += 1
    for c, v in enumerate(["FM&D", s,
                           d.get("above", 0) + d.get("below", 0),
                           d.get("above", 0), d.get("below", 0)], 1):
        cell = ws.cell(row=end, column=c, value=v)
        if c > 2:
            cell.number_format = NUM
        cell.fill = TOTAL_FILL
widths(ws, {"A": 22, "B": 12, "C": 11, "D": 16, "E": 16})
ws.freeze_panes = "A5"

# ---------------- Augmented ----------------
ws = sheet(wb, "Augmented")
title(ws, "Augmented pictures",
      "Generated copies of frozen pictures; training only, with no validation or test copies.")
rows = []
for key, label in TAGS:
    d = a["per_class"][key]["train"]
    rows.append([label, "Train", d.get("above", 0) + d.get("below", 0),
                 d.get("above", 0), d.get("below", 0)])
d = a["combined"]["train"]
rows.append(["FM&D", "Train", d.get("above", 0) + d.get("below", 0),
             d.get("above", 0), d.get("below", 0)])
table(ws, 4, ["Tag", "Split", "Pictures", "Above threshold", "Below threshold"], rows,
      total_last=True)
widths(ws, {"A": 22, "B": 12, "C": 11, "D": 16, "E": 16})
ws.freeze_panes = "A5"

# ---------------- Whole ----------------
ws = sheet(wb, "Whole set")
title(ws, "Whole set",
      "Frozen pictures and augmented pictures together; every picture counted once.")
rows = [[label, w[key]["above"] + w[key]["below"], w[key]["above"], w[key]["below"]]
        for key, label in TAGS]
rows.append(["FM&D", w["combined"]["above"] + w["combined"]["below"],
             w["combined"]["above"], w["combined"]["below"]])
table(ws, 4, ["Tag", "Pictures", "Above threshold", "Below threshold"], rows, total_last=True)
widths(ws, {"A": 22, "B": 11, "C": 16, "D": 16})
ws.freeze_panes = "A5"

# ---------------- Test set ----------------
ws = sheet(wb, "Test set")
title(ws, "Frozen test pictures",
      "Test split only; the same pictures for the baseline and augmented runs, because "
      "augmented pictures are train only.")
rows = []
for key, label in TAGS:
    d = f["per_class"][key]["test"]
    rows.append([label, d.get("above", 0) + d.get("below", 0),
                 d.get("above", 0), d.get("below", 0)])
d = f["combined"]["test"]
rows.append(["FM&D", d.get("above", 0) + d.get("below", 0),
             d.get("above", 0), d.get("below", 0)])
table(ws, 4, ["Tag", "Pictures", "Above threshold", "Below threshold"], rows, total_last=True)
widths(ws, {"A": 22, "B": 11, "C": 16, "D": 16})
ws.freeze_panes = "A5"

# ---------------- Boxes ----------------
ws = sheet(wb, "Boxes")
title(ws, "Annotated objects",
      "Every annotated defect object counted on the diagonal; objects are not pictures.")
rows = []
for key, label in TAGS:
    fb, ab = f["boxes"][key], a["boxes"][key]
    rows.append([label, fb.get("above", 0), fb.get("below", 0),
                 ab.get("above", 0), ab.get("below", 0)])
rows.append(["FM&D",
             sum(f["boxes"][k].get("above", 0) for k, _ in TAGS),
             sum(f["boxes"][k].get("below", 0) for k, _ in TAGS),
             sum(a["boxes"][k].get("above", 0) for k, _ in TAGS),
             sum(a["boxes"][k].get("below", 0) for k, _ in TAGS)])
table(ws, 4, ["Tag", "Frozen above threshold", "Frozen below threshold",
              "Augmented above threshold", "Augmented below threshold"], rows, total_last=True)
widths(ws, {"A": 22, "B": 16, "C": 16, "D": 16, "E": 16})
ws.freeze_panes = "A5"

# ---------------- Extra: tag comparison ----------------
ws = sheet(wb, "Extra - tag comparison")
title(ws, "Extra: size flag compared with the diagonal measure",
      "Frozen pictures. Tagged means the size flag is set for the tag. The two readings "
      "side by side.")
rows = []
for key, label in TAGS:
    x = {"tag0_diag0": 0, "tag0_diag1": 0, "tag1_diag0": 0, "tag1_diag1": 0}
    for s in ["train", "val", "test"]:
        for k, v in f["tag_vs_diagonal"][key][s].items():
            x[k] += v
    rows.append([label, x["tag1_diag1"], x["tag1_diag0"], x["tag0_diag1"], x["tag0_diag0"]])
table(ws, 4, ["Tag", "Tagged above threshold", "Tagged below threshold",
              "Untagged above threshold", "Untagged below threshold"], rows)
widths(ws, {"A": 22, "B": 16, "C": 16, "D": 16, "E": 16})
ws.freeze_panes = "A5"

# ---------------- Definitions ----------------
ws = sheet(wb, "Definitions")
title(ws, "Definitions",
      "Every term used in this book, with its sense: count, rate, score, rule, label or set.")
defs = [
    ("FM&D", "set", "The four defect tags: Foreign Matter, Fiber, Extraneous Polymer and HEMA."),
    ("Foreign Matter", "tag", "A defect tag for foreign material on the lens."),
    ("Fiber", "tag", "A defect tag for a fibre on the lens."),
    ("Extraneous Polymer", "tag", "A defect tag for a polymer fragment on the lens."),
    ("HEMA", "tag", "A defect tag for lens-material residue."),
    ("Tag", "label", "The class name of a defect."),
    ("Split", "set", "The train, validation or test membership of a picture."),
    ("Frozen", "set", "The labelled original pictures, in their fixed split."),
    ("Whole", "set", "The frozen pictures together with the augmented pictures."),
    ("Pictures", "count", "Distinct pictures carrying at least one box of the tag."),
    ("Above threshold", "count", "Pictures whose largest diagonal for the tag is over the size threshold."),
    ("Below threshold", "count", "Pictures whose largest diagonal for the tag is at or under the size threshold."),
    ("Diagonal", "rule", "The corner-to-corner length of the annotated defect box, measured in pixels."),
    ("Size", "count", "The measured length of a defect."),
    ("Threshold", "rule", "The size limit applied to a defect box."),
    ("Microns", "rule", "The unit of size; the scale is 15.337 microns per pixel."),
    ("Tagged", "label", "The size flag is set for the tag on the picture."),
    ("Untagged", "label", "The size flag is not set for the tag on the picture."),
    ("Object", "count", "One annotated defect on a picture."),
    ("Count", "count", "The number in the cell."),
]
table(ws, 4, ["Term", "Sense", "Meaning"], defs)
widths(ws, {"A": 22, "B": 10, "C": 95})
ws.freeze_panes = "A5"

wb.save(OUT)
print(f"saved {OUT} ({len(wb.sheetnames)} sheets: {', '.join(wb.sheetnames)})")
