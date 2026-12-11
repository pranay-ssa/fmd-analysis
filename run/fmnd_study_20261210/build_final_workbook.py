"""Final workbook: FM&D above/below threshold, measured on the diagonal.

All review changes applied (see workbook_change_log.md): tag name on every row; summary
in three population tables (frozen, augmented, total); definitions without a sense
column; a short explanation on every sheet and a reading point under every table; the
boxes sheet explaining objects versus pictures; the extra sheet explaining the earlier
size-gate tags and how the diagonal reading differs; tables separated by population
throughout.

Run: env -u PYTHONPATH .venv/Scripts/python.exe run/fmnd_study_20261210/build_final_workbook.py
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

import fmnd_core as C

OUT = C.ROOT / "reports/fmnd_study_20261210/FMD_Above_Below_Workbook_20261210.xlsx"
OUT.parent.mkdir(parents=True, exist_ok=True)

TITLE = Font(bold=True, size=14)
LINE = Font(italic=True, size=10, color="444444")
BLOCK = Font(bold=True, size=12, color="1F4E79")
HEAD = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="1F4E79")
NOTE = Font(italic=True, size=9, color="555555")
TOTAL_FILL = PatternFill("solid", fgColor="D9E2F3")
NUM = "#,##0"
DISPLAY = {"train": "Train", "val": "Validation", "test": "Test", "total": "Total"}


def sheet(wb, name):
    return wb.create_sheet(name)


def title(ws, text, line):
    ws.cell(row=1, column=1, value=text).font = TITLE
    cell = ws.cell(row=2, column=1, value=line)
    cell.font = LINE
    cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[2].height = 32


def block(ws, row, name, headers, rows, note=None):
    ws.cell(row=row, column=1, value=name).font = BLOCK
    row += 1
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=c, value=h)
        cell.font = HEAD
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for values in rows:
        row += 1
        for c, v in enumerate(values, 1):
            cell = ws.cell(row=row, column=c, value=v)
            if c > 1 and isinstance(v, int):
                cell.number_format = NUM
    if note:
        row += 1
        cell = ws.cell(row=row, column=1, value=note)
        cell.font = NOTE
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[row].height = 28
    return row + 2


def widths(ws, mapping):
    for col, w in mapping.items():
        ws.column_dimensions[col].width = w


def split_rows(agg, split):
    rows = []
    for c in C.CLASSES:
        d = agg["per_class"][c][split]
        rows.append([C.LABELS[c], d.get("above", 0) + d.get("below", 0),
                     d.get("above", 0), d.get("below", 0)])
    d = agg["combined"][split]
    rows.append(["FM&D", d.get("above", 0) + d.get("below", 0),
                 d.get("above", 0), d.get("below", 0)])
    return rows


def xtab_rows(agg):
    rows = []
    for c in C.CLASSES:
        x = agg["tag_vs_diagonal_total"][c]
        rows.append([C.LABELS[c], x.get("tag1_diag1", 0), x.get("tag1_diag0", 0),
                     x.get("tag0_diag1", 0), x.get("tag0_diag0", 0)])
    x = agg["combined_tag_vs_diagonal_total"]
    rows.append(["FM&D", x.get("tag1_diag1", 0), x.get("tag1_diag0", 0),
                 x.get("tag0_diag1", 0), x.get("tag0_diag0", 0)])
    return rows


frozen_imgs, frozen_gates, frozen_boxes = C.load_frozen()
aug_imgs, aug_gates, aug_boxes = C.load_augmented()
A = C.aggregates(frozen_imgs, frozen_gates)
B = C.aggregates(aug_imgs, aug_gates, splits=("train",))
T = C.total_agg(A, B)
boxes_f, boxes_a = C.box_totals(frozen_boxes), C.box_totals(aug_boxes)
boxes_t = {k: {"above": boxes_f[k]["above"] + boxes_a[k]["above"],
               "below": boxes_f[k]["below"] + boxes_a[k]["below"]}
           for k in boxes_f}

wb = Workbook()
wb.remove(wb.active)

# ---------------- Summary ----------------
ws = sheet(wb, "Summary")
title(ws, "FM&D size study",
      "Pictures above and below the size threshold, measured on the diagonal of the "
      "defect box. Three tables: the labelled originals, the augmented copies, and "
      "both together.")
r = block(ws, 4, "Frozen: labelled original pictures",
          ["Tag", "Pictures", "Above threshold", "Below threshold"],
          C.picture_table(A),
          "Each picture is counted once per tag, using the largest diagonal of that tag "
          "on the picture. The FM&D row counts each picture once, so the tag rows overlap.")
r = block(ws, r, "Augmented: generated copies of frozen pictures, training only",
          ["Tag", "Pictures", "Above threshold", "Below threshold"],
          C.picture_table(B),
          "Every copy belongs to the training pool; there are no validation or test "
          "copies. The FM&D row counts each copy once.")
r = block(ws, r, "Total: frozen and augmented pictures together",
          ["Tag", "Pictures", "Above threshold", "Below threshold"],
          C.picture_table(T),
          "The two populations are separate pictures, so their counts add up. The FM&D "
          "row counts each picture once.")
ws.cell(row=r, column=1, value="Size threshold (microns)").font = Font(bold=True)
ws.cell(row=r, column=2, value=300).number_format = NUM
widths(ws, {"A": 24, "B": 12, "C": 17, "D": 17})
ws.freeze_panes = "A3"

# ---------------- Frozen ----------------
ws = sheet(wb, "Frozen")
title(ws, "Frozen pictures by split",
      "The labelled original pictures. Every picture carries one split and is counted "
      "once per tag.")
rows = []
for c in C.CLASSES:
    for s in ("train", "val", "test", "total"):
        d = A["per_class_total"][c] if s == "total" else A["per_class"][c][s]
        rows.append([C.LABELS[c], DISPLAY[s], d.get("above", 0) + d.get("below", 0),
                     d.get("above", 0), d.get("below", 0)])
r = block(ws, 4, "Pictures with the tag, by split",
          ["Tag", "Split", "Pictures", "Above threshold", "Below threshold"], rows,
          "Above and below always add up to the pictures with the tag. The Total row is "
          "the sum of the three splits.")
rows = []
for s in ("train", "val", "test", "total"):
    d = A["combined_total"] if s == "total" else A["combined"][s]
    rows.append(["FM&D", DISPLAY[s], d.get("above", 0) + d.get("below", 0),
                 d.get("above", 0), d.get("below", 0)])
r = block(ws, r, "FM&D pictures, by split",
          ["Tag", "Split", "Pictures", "Above threshold", "Below threshold"], rows,
          "A picture appears in this table once, however many of the four tags it "
          "carries. The four tag tables therefore overlap, and their counts do not add "
          "up to these.")
widths(ws, {"A": 24, "B": 12, "C": 11, "D": 17, "E": 17})
ws.freeze_panes = "A3"

# ---------------- Augmented ----------------
ws = sheet(wb, "Augmented")
title(ws, "Augmented pictures",
      "Generated copies of frozen pictures. Every copy belongs to the training pool; "
      "there are no validation or test copies.")
rows = []
for c in C.CLASSES:
    d = B["per_class"][c]["train"]
    rows.append([C.LABELS[c], "Train", d.get("above", 0) + d.get("below", 0),
                 d.get("above", 0), d.get("below", 0)])
d = B["combined"]["train"]
rows.append(["FM&D", "Train", d.get("above", 0) + d.get("below", 0),
             d.get("above", 0), d.get("below", 0)])
block(ws, 4, "Pictures with the tag",
      ["Tag", "Split", "Pictures", "Above threshold", "Below threshold"], rows,
      "The FM&D row counts each copy once; the four tag rows overlap.")
widths(ws, {"A": 24, "B": 12, "C": 11, "D": 17, "E": 17})
ws.freeze_panes = "A3"

# ---------------- Total ----------------
ws = sheet(wb, "Total")
title(ws, "Total pictures",
      "The frozen pictures and the augmented copies together. Every picture is counted "
      "once.")
block(ws, 4, "Pictures with the tag",
      ["Tag", "Pictures", "Above threshold", "Below threshold"], C.picture_table(T),
      "The two populations are separate pictures, so their counts add up. The FM&D row "
      "counts each picture once.")
widths(ws, {"A": 24, "B": 11, "C": 17, "D": 17})
ws.freeze_panes = "A3"

# ---------------- Test set ----------------
ws = sheet(wb, "Test set")
title(ws, "Frozen test pictures",
      "The test split only. The same pictures apply to the baseline and augmented runs, "
      "because augmented copies are training only.")
block(ws, 4, "Pictures with the tag, test split",
      ["Tag", "Pictures", "Above threshold", "Below threshold"],
      split_rows(A, "test"),
      "Below-threshold pictures are the ones where a missed object does not change the "
      "size outcome.")
widths(ws, {"A": 24, "B": 11, "C": 17, "D": 17})
ws.freeze_panes = "A3"

# ---------------- Boxes ----------------
ws = sheet(wb, "Boxes")
title(ws, "Boxes, not pictures",
      "Counts of annotated defect objects. One picture can carry several boxes, so "
      "these counts are larger than the picture counts on the other sheets.")
r = block(ws, 4, "Frozen: objects",
          ["Tag", "Above threshold", "Below threshold"],
          [[C.LABELS[c], boxes_f[c]["above"], boxes_f[c]["below"]] for c in C.CLASSES]
          + [["FM&D", boxes_f["FM&D"]["above"], boxes_f["FM&D"]["below"]]],
          "Each object is measured on its own diagonal. A picture counts as above when "
          "any of its objects is above, which is why picture counts are smaller.")
r = block(ws, r, "Augmented: objects",
          ["Tag", "Above threshold", "Below threshold"],
          [[C.LABELS[c], boxes_a[c]["above"], boxes_a[c]["below"]] for c in C.CLASSES]
          + [["FM&D", boxes_a["FM&D"]["above"], boxes_a["FM&D"]["below"]]],
          "The FM&D row adds the four tags; every object carries exactly one tag.")
r = block(ws, r, "Total: objects",
          ["Tag", "Above threshold", "Below threshold"],
          [[C.LABELS[c], boxes_t[c]["above"], boxes_t[c]["below"]] for c in C.CLASSES]
          + [["FM&D", boxes_t["FM&D"]["above"], boxes_t["FM&D"]["below"]]])
widths(ws, {"A": 24, "B": 17, "C": 17})
ws.freeze_panes = "A3"

# ---------------- Extra: tag comparison ----------------
ws = sheet(wb, "Extra - tag comparison")
title(ws, "Extra: size flag compared with the diagonal measure",
      "This sheet is extra to the asked counts. The size flag was set earlier on the "
      "longest side of the box; the diagonal is corner to corner and is never shorter "
      "than the longest side. A picture that is untagged yet above the diagonal "
      "threshold is where the two readings differ.")
r = block(ws, 4, "Frozen: pictures by tag",
          ["Tag", "Tagged above threshold", "Tagged below threshold",
           "Untagged above threshold", "Untagged below threshold"], xtab_rows(A),
          "On the frozen pictures every tagged picture is also above the diagonal "
          "threshold, so the two readings differ only on the untagged pictures whose "
          "diagonal is above.")
r = block(ws, r, "Augmented: pictures by tag",
          ["Tag", "Tagged above threshold", "Tagged below threshold",
           "Untagged above threshold", "Untagged below threshold"], xtab_rows(B),
          "On the augmented copies a few tagged pictures have no above-threshold box "
          "left, because the copy was edited after the tag was set.")
widths(ws, {"A": 24, "B": 17, "C": 17, "D": 17, "E": 17})
ws.freeze_panes = "A3"

# ---------------- Definitions ----------------
ws = sheet(wb, "Definitions")
title(ws, "Definitions", "The terms used in this workbook and what each one means.")
defs = [
    ("FM&D", "The four defect tags: Foreign Matter, Fiber, Extraneous Polymer and HEMA."),
    ("Foreign Matter", "A defect tag for foreign material on the lens."),
    ("Fiber", "A defect tag for a fibre on the lens."),
    ("Extraneous Polymer", "A defect tag for a polymer fragment on the lens."),
    ("HEMA", "A defect tag for lens-material residue."),
    ("Tag", "The class name of a defect."),
    ("Split", "The train, validation or test membership of a picture."),
    ("Frozen", "The labelled original pictures, in their fixed split."),
    ("Augmented", "The generated copies of frozen pictures, used for training only."),
    ("Total", "The frozen and augmented pictures together."),
    ("Pictures", "Pictures that carry at least one box of the tag."),
    ("Above threshold", "Pictures whose largest diagonal for the tag is over the size threshold."),
    ("Below threshold", "Pictures whose largest diagonal for the tag is at or under the size threshold."),
    ("Diagonal", "The corner-to-corner length of the annotated box, in pixels."),
    ("Threshold", "The size limit applied to a defect box: three hundred microns."),
    ("Size", "The measured length of a defect."),
    ("Microns", "The unit of size; the scale is 15.337 microns per pixel."),
    ("Tagged", "The size flag is set for the tag on the picture."),
    ("Untagged", "The size flag is not set for the tag on the picture."),
    ("Object", "One annotated defect box on a picture."),
    ("Box", "One annotated defect box on a picture."),
    ("Meaning", "What a term stands for."),
]
block(ws, 4, "Terms", ["Term", "Meaning"], defs)
widths(ws, {"A": 24, "B": 100})
ws.freeze_panes = "A3"

wb.save(OUT)
print(f"saved {OUT}")
print(f"sheets: {', '.join(wb.sheetnames)}")
print(f"frozen pictures with FM&D: {A['combined_total'].get('above', 0) + A['combined_total'].get('below', 0)}"
      f" (above {A['combined_total'].get('above', 0)}, below {A['combined_total'].get('below', 0)})")
print(f"augmented pictures with FM&D: {B['combined_total'].get('above', 0) + B['combined_total'].get('below', 0)}"
      f" (above {B['combined_total'].get('above', 0)}, below {B['combined_total'].get('below', 0)})")
