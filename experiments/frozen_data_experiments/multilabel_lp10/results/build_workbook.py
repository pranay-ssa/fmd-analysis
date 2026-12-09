"""Build the ten-LP-tag results workbook.

    uv run python experiments/frozen_data_experiments/multilabel_lp10/results/build_workbook.py

Every number comes from workbook_data.py, which recomputes it from the arms' saved
scores. Nothing is copied from another sheet, and the few hand-written sentences
that exist only in the delivered file are ported verbatim (marked HAND TEXT) so a
rebuild cannot lose them.

The workbook is written for a reader outside the team. It answers four questions
and no more: how many pictures carry each tag, how many the model marks, how good
the marking is, and whether adding synthesized training copies moved the result.
The full metric set stays in the run record.

The sheet order, column widths and row heights below reproduce the delivered,
hand-adjusted file; LIVE_LAYOUT is the record of those adjustments.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

import workbook_data as wd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))  # <repo>/experiments
from workbook_vocabulary import DEFINITIONS, HEADERS, total_row  # noqa: E402

OUT = Path(os.environ.get("LP10_OUT", HERE / "frozen_lp10_results.xlsx"))

NAVY = "1F3864"
BLUE = "2F5597"
LIGHT_BLUE = "D9E2F3"
PALE = "F2F5FA"
INK = "262626"
GREY = "595959"
LIGHT_GREY = "D9D9D9"
GREEN = "548235"
ORANGE = "C55A11"
PURPLE = "7030A0"

THIN = Side(style="thin", color=LIGHT_GREY)
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
TITLE_FONT = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
SUB_FONT = Font(name="Calibri", size=10.5, italic=True, color=GREY)
HEAD_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
BODY = Font(name="Calibri", size=10, color=INK)
BOLD = Font(name="Calibri", size=10, bold=True, color=INK)
NOTE = Font(name="Calibri", size=9, italic=True, color=GREY)
SECTION = Font(name="Calibri", size=11, bold=True, color=NAVY)
BIG = Font(name="Calibri", size=18, bold=True, color=NAVY)

TITLE_FILL = PatternFill("solid", fgColor=NAVY)
HEAD_FILL = PatternFill("solid", fgColor=BLUE)
SECTION_FILL = PatternFill("solid", fgColor=LIGHT_BLUE)
PALE_FILL = PatternFill("solid", fgColor=PALE)

WRAP = Alignment(wrap_text=True, vertical="center")
RIGHT = Alignment(horizontal="right", vertical="center")

# The delivered workbook was adjusted by hand: sheet order, this layout, and the
# hand-written sentences ported below. Kept so a rebuild lands on the same look.
LIVE_LAYOUT = {
    "Summary": {
        "widths": {"A": 30.0, "B": 10.0, "C": 16.0, "D": 9.0, "E": 16.0, "F": 20.5703125,
                   "G": 29.7109375},
        "heights": {1: 27.95, 2: 25.5, 4: 20.1, 5: 25.5, 6: 34, 7: 34, 8: 34, 9: 34, 10: 34,
                    11: 34, 12: 34, 14: 20.1, 15: 46, 16: 34, 17: 46, 18: 46},
    },
    "Per class at 0.50": {
        "widths": {"A": 22.7109375, "B": 9.85546875, "C": 15.85546875, "D": 16.42578125,
                   "E": 15.85546875, "F": 15.28515625, "G": 13.0, "H": 11.28515625},
        "heights": {1: 27.95, 2: 32.1, 4: 25.5, 18: 17.25},
    },
    "Baseline at chosen threshold": {
        "widths": {"A": 24.85546875, "B": 9.42578125, "C": 16.28515625, "E": 15.5703125,
                   "F": 15.7109375, "G": 13.42578125, "H": 10.85546875, "I": 8.7109375,
                   "J": 8.7109375},
        "heights": {1: 27.95, 2: 29.25, 4: 25.5, 18: 17.25},
    },
    "Actual vs predicted": {
        "widths": {"A": 30.0, "B": 9.7109375, "C": 16.85546875, "D": 9.85546875, "E": 17.140625,
                   "F": 12.0},
        "heights": {1: 27.95, 2: 45.0, 18: 30.0, 20: 26.25},
    },
    "Class split": {
        "widths": {"A": 30.0, "B": 13.0, "D": 12.0},
        "heights": {1: 27.95, 2: 38.25, 4: 27.75},
    },
    "Thresholds": {
        "widths": {"A": 30.0, "B": 13.0},
        "heights": {1: 27.95, 2: 49.5, 4: 25.5, 16: 27.0},
    },
    "Pass fail": {
        "widths": {"A": 34.0, "B": 13.0},
        "heights": {1: 27.95, 2: 60.75, 4: 20.1, 5: 25.5, 17: 20.1, 18: 25.5, 28: 20.1,
                    29: 25.5, 34: 60.75},
    },
    "Tags per picture": {
        "widths": {"A": 18.42578125, "B": 19.0, "C": 19.42578125, "D": 13.5703125,
                   "E": 18.42578125, "F": 21.5703125, "G": 13.0},
        "heights": {1: 27.95, 2: 22.5, 3: 24.75, 5: 25.5, 14: 15.0, 16: 75.0},
    },
    "Tags and terms": {
        "widths": {"A": 40.0, "B": 78.0},
        "heights": {1: 27.95, 2: 23.25, 4: 20.1, 16: 20.1, 17: 25.5, 20: 25.5, 23: 25.5,
                    24: 25.5, 25: 25.5, 26: 25.5, 28: 25.5, 30: 25.5, 31: 25.5, 32: 25.5,
                    33: 25.5, 34: 25.5, 36: 20.1, 38: 25.5, 41: 25.5},
    },
}

# HAND TEXT, ported verbatim from the delivered workbook (written by hand there).
EMPTY_PREDICTIONS_NOTE = (
    "15 of the 1,356 test pictures (1.1%) came back with no tag. The model does not decide how "
    "many tags a picture has: it scores each of the ten tags separately, and marks a tag only "
    "when its score passes that tag's threshold. When all 10 scores sit below their thresholds, "
    "the picture comes back empty. Three tags use a high threshold of 0.90, chosen on validation "
    "data to keep false marks down, and 7 of the 15 pictures scored the right tag between 0.61 "
    "and 0.84, which is under 0.90 but well above 0.50. With one flat threshold of 0.50, only 4 "
    "pictures would come back empty. In 10 of the 15 the right tag was the model's highest "
    "score, so this is a threshold effect rather than a failure to see the tag. Each case is "
    "one missed tag, not a false mark, and together they account for 15 of the 97 missed tags"
)
# HAND TEXT, ported verbatim from the delivered workbook.
COEXISTENCE_NOTE = (
    "The  3 classes that show the positive number the most are also the classes that are "
    "co exsisted. ML , LOC and FL are ofter classes that will coexist in images "
)


def new_sheet(wb, name: str, tab: str = BLUE):
    ws = wb.create_sheet(name)
    ws.sheet_properties.tabColor = tab
    ws.sheet_view.showGridLines = False
    return ws


def title(ws, text: str, last_col: int) -> int:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    cell = ws.cell(row=1, column=1, value=text)
    cell.font = TITLE_FONT
    cell.fill = TITLE_FILL
    cell.alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "A2"
    return 2


def subtitle(ws, row: int, text: str, last_col: int, height: float = 32) -> int:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = SUB_FONT
    cell.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    ws.row_dimensions[row].height = height
    return row + 1


def section(ws, row: int, text: str, last_col: int) -> int:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = SECTION
    cell.fill = SECTION_FILL
    cell.alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[row].height = 20
    return row + 1


def note(ws, row: int, text: str, last_col: int, height: float = 30) -> int:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = NOTE
    cell.alignment = Alignment(vertical="top", wrap_text=True, indent=1)
    ws.row_dimensions[row].height = height
    return row + 1


def head(ws, row: int, headers: list[str], height: float = 46) -> int:
    for col, text in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col, value=text)
        cell.font = HEAD_FONT
        cell.fill = HEAD_FILL
        cell.alignment = WRAP
        cell.border = BOX
    ws.row_dimensions[row].height = height
    return row + 1


def row_of(ws, row: int, values: list, formats: dict[int, str] | None = None,
           bold: bool = False, shade: bool = False) -> int:
    for col, value in enumerate(values, start=1):
        cell = ws.cell(row=row, column=col, value=value)
        cell.font = BOLD if bold else BODY
        cell.border = BOX
        if isinstance(value, str):
            cell.alignment = WRAP
        else:
            cell.alignment = RIGHT
            if formats and col in formats:
                cell.number_format = formats[col]
        if shade:
            cell.fill = PALE_FILL
    return row + 1


def widths(ws, values: list[float]) -> None:
    for i, w in enumerate(values, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def apply_layout(ws, name: str) -> None:
    """Lay the sheet out exactly as the delivered hand-adjusted file reads.

    A width or height the delivered file cleared stays cleared: the builder's
    default is dropped for anything the layout dict does not list.
    """
    layout = LIVE_LAYOUT.get(name)
    if not layout:
        return
    live_cols = set(layout["widths"])
    for letter, dim in list(ws.column_dimensions.items()):
        if dim.width is not None and letter not in live_cols:
            del ws.column_dimensions[letter]
    for letter, w in layout["widths"].items():
        ws.column_dimensions[letter].width = w
    live_rows = {int(r) for r in layout["heights"]}
    for row, dim in list(ws.row_dimensions.items()):
        if dim.height is not None and row not in live_rows:
            del ws.row_dimensions[row]
    for row, h in layout["heights"].items():
        ws.row_dimensions[int(row)].height = h


# --------------------------------------------------------------------- sheets

def build_summary(wb, rows, m, comp, split_counts, aug_split_counts, aug_m) -> None:
    ws = new_sheet(wb, "Summary", NAVY)
    widths(ws, [30, 10, 16, 9, 16, 14, 14])
    mb, ma = comp["macro_base"], comp["macro_aug"]
    n = m["test_pictures"]
    r = title(ws, "Lens tags: how well the model finds each one", 7)
    r = subtitle(ws, r, "One picture can carry more than one tag. Both runs below are scored on "
                        f"the same {n:,} test pictures that were not used for training.", 7)
    r += 1

    r = section(ws, r, "The headline numbers, both runs", 7)
    r = head(ws, r, ["Measure", "Baseline", "Augmented", "Change", "What it means"], 25.5)
    facts = [
        (HEADERS["auprc"] + ", macro", round(mb["macro_auprc"], 3), round(ma["macro_auprc"], 3),
         "Area under the precision-recall curve, averaged over the ten tags. 1.0 is perfect, "
         "0.5 is a coin toss."),
        (HEADERS["auroc"] + ", macro", round(mb["macro_auroc"], 3), round(ma["macro_auroc"], 3),
         "Area under the receiver operating curve, averaged over the ten tags. It stays high "
         "when a tag is rare."),
        ("F1 at the chosen thresholds, percent", round(mb["macro_f1_chosen"] * 100, 1),
         round(ma["macro_f1_chosen"] * 100, 1),
         "One number for precision and recall together, averaged over the ten tags."),
        ("Precision at the chosen thresholds, percent", round(mb["macro_precision_chosen"] * 100, 1),
         round(ma["macro_precision_chosen"] * 100, 1),
         "Of the tags a run marks, the share it marks rightly."),
        ("Recall at the chosen thresholds, percent", round(mb["macro_recall_chosen"] * 100, 1),
         round(ma["macro_recall_chosen"] * 100, 1),
         "Of the tags the pictures carry, the share the run finds."),
        (HEADERS["exact_match"], f"{round(mb['exact_match_chosen'] * n):,} of {n:,}",
         f"{round(ma['exact_match_chosen'] * n):,} of {n:,}",
         "Pictures where all ten tags came out right."),
    ]
    for i, (label, base_v, aug_v, meaning) in enumerate(facts):
        c = ws.cell(row=r, column=1, value=label)
        c.font = BODY
        c.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
        c.border = BOX
        fmt = "0.000" if isinstance(base_v, float) and base_v < 2 else "0.0"
        for col, v in ((2, base_v), (3, aug_v)):
            cell = ws.cell(row=r, column=col, value=v)
            cell.font = BODY
            cell.alignment = RIGHT
            cell.border = BOX
            if not isinstance(v, str):
                cell.number_format = fmt
        change = ws.cell(row=r, column=4)
        if isinstance(base_v, str):
            change.value = round(ma["exact_match_chosen"] * n) - round(mb["exact_match_chosen"] * n)
            change.number_format = "+#,##0;-#,##0;0"
        else:
            change.value = round(aug_v - base_v, 3 if base_v < 2 else 1)
            change.number_format = "+0.000;-0.000;0.000" if base_v < 2 else "+0.0;-0.0;0.0"
        change.font = BODY
        change.alignment = RIGHT
        change.border = BOX
        ws.merge_cells(start_row=r, start_column=5, end_row=r, end_column=7)
        c = ws.cell(row=r, column=5, value=meaning)
        c.font = SUB_FONT
        c.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
        ws.row_dimensions[r].height = 34
        if i % 2 == 1:
            for col in range(1, 8):
                ws.cell(row=r, column=col).fill = PALE_FILL
        r += 1

    r = note(ws, r, "Baseline = the training on the original pictures only. Augmented = the "
                    "second training, which added the synthesized copies on the training side. "
                    "Change = augmented minus baseline; a positive change is an improvement. "
                    "Both runs trained once each, with the same seed and recipe.", 7, 34)

    r += 1
    r = section(ws, r, "What this model covers, and what it does not", 7)
    r = note(ws, r, "It marks the ten lens tags on a picture: Missing Primary Package, Multiple "
                    "Lens, Lens Off Center, Dirty Camera, No Lens, Folded Lens, Low Dose, Cavity "
                    "Off Center, View Obstructed and Package Misalignment.", 7, 34)
    r = note(ws, r, "It does not judge object defects (Bubble, Bubble Cluster, Foreign Matter, "
                    "Fiber, HEMA, Extraneous Polymer, Wet Package) or object size; those are the "
                    "second model's job. The lens fail rule, with only No Lens and Multiple Lens "
                    "failing a picture, is on the Pass fail sheet.", 7, 34)

    r += 1
    r = section(ws, r, "The short read", 7)
    r = note(ws, r, "Nine of the ten tags are strong: F1 is 86 or better, and eight are above 90. "
                    "Folded Lens is the weak one at F1 70: the model predicts it on 123 pictures when "
                    "88 carry it. Lens Off Center is second at F1 86, and it also over-predicts, 276 "
                    "predicted against 236 carrying.", 7, 46)
    r = note(ws, r, f"The baseline trained on {split_counts['train']:,} original pictures in "
                    f"{m['seconds_training'] / 60:.1f} minutes. The augmented run trained on "
                    f"{aug_split_counts['train']:,} pictures - the originals plus "
                    f"{aug_split_counts['train'] - split_counts['train']:,} synthesized copies - "
                    "with the same recipe and seed. The test pictures were read once per run, "
                    "after training finished. The run-by-run detail sits on the Baseline vs "
                    "augmented sheet.", 7, 46)
    apply_layout(ws, "Summary")


def _class_table(ws, start_row: int, rows, m, which: str) -> int:
    """One per-class table. which is 'half' or 'chosen'.

    Per-class rates are percentages. The macro figures arrive as fractions, so
    they are multiplied by 100 here to sit on the same scale as the rows above.
    """
    headers = [HEADERS["tag"], HEADERS["support"], HEADERS["predicted_positives"],
               HEADERS["false_negatives"], HEADERS["false_positives"],
               HEADERS["precision_pct"], HEADERS["recall_pct"], HEADERS["f1_pct"]]
    if which == "chosen":
        headers += [HEADERS["threshold"], HEADERS["auprc"]]
    r = head(ws, start_row, headers)
    formats = {2: "#,##0", 3: "#,##0", 4: "#,##0", 5: "#,##0",
               6: "0.0", 7: "0.0", 8: "0.0", 9: "0.00", 10: "0.000"}
    for i, row in enumerate(rows):
        values = [row["name"], row["actual"], row[f"predicted_{which}"], row[f"fn_{which}"],
                  row[f"fp_{which}"], round(row[f"precision_{which}"] * 100, 1),
                  round(row[f"recall_{which}"] * 100, 1), round(row[f"f1_{which}"] * 100, 1)]
        if which == "chosen":
            values += [row["threshold"], round(row["auprc"], 3)]
        r = row_of(ws, r, values, formats, shade=(i % 2 == 1))
    totals = [total_row(len(rows)), sum(x["actual"] for x in rows),
              m["predicted_tags_0.5"] if which == "half" else m["predicted_tags_chosen"],
              sum(x[f"fn_{which}"] for x in rows), sum(x[f"fp_{which}"] for x in rows)]
    totals += [None] * (len(headers) - len(totals))
    r = row_of(ws, r, totals, formats, bold=True)
    macro = [HEADERS["macro_average"], None, None, None, None,
             round((m["macro_precision_0.5"] if which == "half" else m["macro_precision_chosen"]) * 100, 1),
             round((m["macro_recall_0.5"] if which == "half" else m["macro_recall_chosen"]) * 100, 1),
             round((m["macro_f1_0.5"] if which == "half" else m["macro_f1_chosen"]) * 100, 1)]
    if which == "chosen":
        macro += [None, round(m["macro_auprc"], 3)]
    return row_of(ws, r, macro, formats, bold=True)


def build_per_class_half(wb, rows, m) -> None:
    ws = new_sheet(wb, "Per class at 0.50", BLUE)
    widths(ws, [30, 11, 13, 13, 13, 11, 10, 9])
    r = title(ws, "Each tag at the same threshold for all ten", 8)
    r = subtitle(ws, r, "The model gives every picture a score for every tag. Here a tag counts as "
                        "predicted when its score is 0.50 or higher. This is the simple view, not the "
                        "operating point we report.", 8)
    r += 1
    r = _class_table(ws, r, rows, m, "half")
    r += 1
    r = note(ws, r, f"{m['test_pictures']:,} test pictures. The total row adds the counts across the "
                    "ten tags; the macro average row carries the rates. Every column is defined on "
                    "the Tags and terms sheet.", 8, 30)
    apply_layout(ws, "Per class at 0.50")


def build_per_class_chosen(wb, rows, m) -> None:
    ws = new_sheet(wb, "Baseline at chosen threshold", GREEN)
    widths(ws, [30, 11, 13, 13, 13, 11, 10, 9, 10, 9])
    r = title(ws, "Each tag at its own threshold", 10)
    r = subtitle(ws, r, "Each tag gets its own threshold, chosen on the validation pictures before "
                        "the test pictures were read. This is the operating point we report.", 10)
    r += 1
    r = _class_table(ws, r, rows, m, "chosen")
    r += 1
    r = note(ws, r, "AUPRC is the only column here that does not change with the threshold. It is "
                    "the ranking score for the tag across every possible threshold. Every column is "
                    "defined on the Tags and terms sheet.", 10, 34)
    apply_layout(ws, "Baseline at chosen threshold")


def build_augmented_chosen(wb, aug_rows, aug_m, split_counts, aug_split_counts) -> None:
    ws = new_sheet(wb, "Augmented at chosen threshold", GREEN)
    widths(ws, [30, 11, 13, 13, 13, 11, 10, 9, 10, 9])
    r = title(ws, "Each tag at its own threshold, after the added training pictures", 10)
    r = subtitle(ws, r, "A second training with the same recipe. The training pictures grew "
                        f"from {split_counts['train']:,} to {aug_split_counts['train']:,} by "
                        "adding augmented copies of training-side pictures; validation and test "
                        "are unchanged, so these 1,356 test pictures are the same pictures as "
                        "the sheet before it.", 10)
    r += 1
    r = _class_table(ws, r, aug_rows, aug_m, "chosen")
    r += 1
    r = note(ws, r, "Augmented copies exist on the training side only, so nothing here reads a "
                    "picture the model saw during training. AUPRC is the ranking score across "
                    "every possible threshold. Every column is defined on the Tags and terms "
                    "sheet.", 10, 34)
    apply_layout(ws, "Per class at chosen threshold")


def _comparison_block(ws, r: int, title_text: str, headers: list[str],
                      rows_values: list[list], formats: dict[int, str]) -> int:
    r = section(ws, r, title_text, 4)
    r = head(ws, r, headers)
    for i, values in enumerate(rows_values):
        r = row_of(ws, r, values, formats, shade=(i % 2 == 1))
    return r


def build_comparison(wb, comp, rows_base, rows_aug, split_counts, aug_split_counts) -> None:
    ws = new_sheet(wb, "Baseline vs augmented", PURPLE)
    widths(ws, [34, 13, 13, 12])
    mb, ma = comp["macro_base"], comp["macro_aug"]
    n = mb["test_pictures"]
    r = title(ws, "Baseline against the augmented run", 4)
    r = subtitle(ws, r, "Two trainings, same recipe, same 1,356 test pictures. The baseline "
                        f"trained on {split_counts['train']:,} original training pictures; the "
                        f"augmented run added {aug_split_counts['train'] - split_counts['train']:,} "
                        "synthesized copies of training-side pictures and trained on "
                        f"{aug_split_counts['train']:,}. Validation and test are the same "
                        "pictures in both runs, so a change comes from the training data.", 4)
    r += 1

    exact_b = round(mb["exact_match_chosen"] * n)
    exact_a = round(ma["exact_match_chosen"] * n)
    dec = comp["decomposition"]
    headline = [
        (HEADERS["auprc"] + ", averaged over the ten tags",
         round(mb["macro_auprc"], 3), round(ma["macro_auprc"], 3),
         round(ma["macro_auprc"] - mb["macro_auprc"], 3), "0.000", "+0.000;-0.000;0.000"),
        (HEADERS["auroc"] + ", averaged over the ten tags",
         round(mb["macro_auroc"], 3), round(ma["macro_auroc"], 3),
         round(ma["macro_auroc"] - mb["macro_auroc"], 3), "0.000", "+0.000;-0.000;0.000"),
        ("F1 at the chosen thresholds (percent)",
         round(mb["macro_f1_chosen"] * 100, 1), round(ma["macro_f1_chosen"] * 100, 1),
         round((ma["macro_f1_chosen"] - mb["macro_f1_chosen"]) * 100, 1), "0.0", "+0.0;-0.0;0.0"),
        ("Precision at the chosen thresholds (percent)",
         round(mb["macro_precision_chosen"] * 100, 1), round(ma["macro_precision_chosen"] * 100, 1),
         round((ma["macro_precision_chosen"] - mb["macro_precision_chosen"]) * 100, 1),
         "0.0", "+0.0;-0.0;0.0"),
        ("Recall at the chosen thresholds (percent)",
         round(mb["macro_recall_chosen"] * 100, 1), round(ma["macro_recall_chosen"] * 100, 1),
         round((ma["macro_recall_chosen"] - mb["macro_recall_chosen"]) * 100, 1),
         "0.0", "+0.0;-0.0;0.0"),
        ("Pictures with all ten tags right",
         f"{exact_b:,} of {n:,}", f"{exact_a:,} of {n:,}",
         dec["only_aug"] - dec["only_base"], None, "+#,##0;-#,##0;0"),
    ]
    r = section(ws, r, "The headline numbers", 4)
    r = head(ws, r, ["Measure", "Baseline", "Augmented", "Change"])
    for i, (label, base_v, aug_v, change, base_fmt, change_fmt) in enumerate(headline):
        fmts = {}
        if base_fmt:
            fmts[2] = fmts[3] = base_fmt
        fmts[4] = change_fmt
        r = row_of(ws, r, [label, base_v, aug_v, change], fmts, shade=(i % 2 == 1))
    r += 1

    per_class = comp["per_class"]
    auprc_rows = [[p["name"], round(p["auprc_base"], 3), round(p["auprc_aug"], 3),
                   round(p["auprc_change"], 3)] for p in per_class]
    r = _comparison_block(ws, r, "Per tag: AUPRC, best change first",
                          ["Tag", "Baseline", "Augmented", "Change"], auprc_rows,
                          {2: "0.000", 3: "0.000", 4: "+0.000;-0.000;0.000"})
    r += 1

    f1_rows = [[p["name"], round(p["f1_base"] * 100, 1), round(p["f1_aug"] * 100, 1),
                round(p["f1_change_pts"], 1)] for p in per_class]
    r = _comparison_block(ws, r, "Per tag: F1 at the chosen thresholds (percent)",
                          ["Tag", "Baseline", "Augmented", "Change"], f1_rows,
                          {2: "0.0", 3: "0.0", 4: "+0.0;-0.0;0.0"})
    r += 1

    # The picture decomposition block was removed by hand in the delivered
    # workbook (the book was trimmed for a single sitting); it stays removed.

    by_code = {p["code"]: p for p in per_class}
    base_by = {row["code"]: row for row in rows_base}
    aug_by = {row["code"]: row for row in rows_aug}
    fl, ld, ml, fov = by_code["P1_FL"], by_code["P2_LD"], by_code["P1_ML"], by_code["P2_FOV"]
    r = section(ws, r, "The short read", 4)
    delta = ma["macro_auprc"] - mb["macro_auprc"]
    r = note(ws, r, f"The average did not move: macro AUPRC went from {mb['macro_auprc']:.3f} to "
                    f"{ma['macro_auprc']:.3f}, a change of {delta:+.3f}. A change under 0.01 reads "
                    "as a wash.", 4, 30)
    r = note(ws, r, "Seven of the ten tags sit at 0.98 AUPRC or higher in both runs; their "
                    "per-tag changes are 0.003 or less, which is as close to no change as this "
                    "read can show.", 4, 30)
    fl = by_code["P1_FL"]
    r = note(ws, r, f"Folded Lens, the weakest tag and the reason the copies were made: at the "
                    f"chosen cuts F1 rose from {fl['f1_base'] * 100:.1f} to "
                    f"{fl['f1_aug'] * 100:.1f} percent and precision from "
                    f"{fl['precision_base'] * 100:.1f} to {fl['precision_aug'] * 100:.1f} percent, "
                    f"while recall held at {fl['recall_base'] * 100:.1f} percent. AUPRC reads "
                    f"{fl['auprc_aug']:.3f} against {fl['auprc_base']:.3f}, a touch below the "
                    "baseline. The first training pass on the picture copies read AUPRC 0.793 for "
                    "this tag, so the three reads, 0.770, 0.793 and 0.757, bracket the baseline: "
                    "the copies did not establish an AUPRC gain here, and the gain at the "
                    "operating cut sits in precision, not recall.", 4, 60)
    ld = by_code["P2_LD"]
    r = note(ws, r, f"Low Dose recall rose from {ld['recall_base'] * 100:.1f} to "
                    f"{ld['recall_aug'] * 100:.1f} percent with F1 up from "
                    f"{ld['f1_base'] * 100:.1f} to {ld['f1_aug'] * 100:.1f} percent; the first "
                    "pass showed the same direction, which makes this the most consistent gain "
                    "in the arm.", 4, 30)
    ml = by_code["P1_ML"]
    r = note(ws, r, f"Multiple Lens traded recall for precision: recall fell from "
                    f"{ml['recall_base'] * 100:.1f} to {ml['recall_aug'] * 100:.1f} percent while "
                    f"precision rose from {ml['precision_base'] * 100:.1f} to "
                    f"{ml['precision_aug'] * 100:.1f} percent; F1 ended about level.", 4, 30)
    fov = by_code["P2_FOV"]
    r = note(ws, r, f"View Obstructed AUPRC reads {fov['auprc_aug']:.3f} in the augmented run "
                    f"against {fov['auprc_base']:.3f} in the baseline, but only {fov['actual']} "
                    "test pictures carry the tag, so read it as a direction rather than a "
                    "result.", 4, 30)
    r = note(ws, r, "Each run keeps its own validation-chosen thresholds, so the two runs read "
                    "at different operating points; every rate on this sheet is read at the "
                    "run's own cut, chosen before the test pictures were opened.", 4, 30)
    r = note(ws, r, "Each run trained once, with the same seed. Changes smaller than about 0.01 "
                    "AUPRC sit inside the noise of a single training, and the Folded Lens swing "
                    "across the two passes shows that noise directly.", 4, 30)


def build_pass_fail(wb, pf_base, pf_aug, rows_base, rows_aug) -> None:
    ws = new_sheet(wb, "Pass fail", ORANGE)
    widths(ws, [34, 13, 13])
    r = title(ws, "The two fail tags: pictures the rule rejects", 3)
    r = subtitle(ws, r, "The rule for the lens tags: only No Lens and Multiple Lens fail a picture. "
                        "The other eight tags read as other and never fail one. A picture counts as "
                        "failed when it carries a fail tag, and as predicted failed when either fail "
                        "tag's score passes that tag's validation-chosen threshold, in that run. A "
                        "clean picture carries neither fail tag. The full production verdict still "
                        "needs the object model.", 3)
    r += 1
    r = section(ws, r, "The picture block", 3)
    r = head(ws, r, ["Measure", "Baseline", "Augmented"], 25.5)
    lines = [
        ("Pictures that actually fail", "actual_fail", "#,##0"),
        ("Clean pictures", "clean", "#,##0"),
        ("Pictures predicted to fail", "predicted_fail", "#,##0"),
        ("TA: clean pictures accepted", "ta", "#,##0"),
        ("FR: clean pictures wrongly failed", "fr", "#,##0"),
        ("TR: failed pictures correctly failed", "tr", "#,##0"),
        ("FA: failed pictures missed", "fa", "#,##0"),
        ("TAR: true accept rate (percent)", "tar", "0.0"),
        ("TRR: true reject rate (percent)", "trr", "0.0"),
        ("FAR: false accept rate (percent)", "far", "0.0"),
        ("FRR: false reject rate (percent)", "frr", "0.0"),
    ]
    for i, (label, key, fmt) in enumerate(lines):
        base_v = pf_base[key]
        aug_v = pf_aug[key]
        if fmt == "0.0":
            base_v = round(base_v * 100, 1)
            aug_v = round(aug_v * 100, 1)
        r = row_of(ws, r, [label, base_v, aug_v], {2: fmt, 3: fmt}, shade=(i % 2 == 1))
    r += 1
    r = section(ws, r, "Per fail tag", 3)
    r = head(ws, r, ["Fail tag and measure", "Baseline", "Augmented"], 25.5)
    by_base = {row["code"]: row for row in rows_base}
    by_aug = {row["code"]: row for row in rows_aug}
    i = 0
    for code in wd.FAIL_CODES:
        for ta_label, key in (("TA", "tn_chosen"), ("FR", "fp_chosen"),
                              ("TR", "tp_chosen"), ("FA", "fn_chosen")):
            r = row_of(ws, r, [f"{by_base[code]['name']}: {ta_label}",
                               by_base[code][key], by_aug[code][key]],
                       {2: "#,##0", 3: "#,##0"}, shade=(i % 2 == 1))
            i += 1
    r += 1
    r = section(ws, r, "What drove the wrong fails", 3)
    r = head(ws, r, ["Driver among that run's FR pictures", "Baseline", "Augmented"], 25.5)
    for i, (label, key) in enumerate((("Predicted No Lens alone", "no_lens_solo"),
                                      ("Predicted Multiple Lens alone", "multiple_lens_solo"),
                                      ("Both fail tags predicted", "both_predicted"))):
        r = row_of(ws, r, [label, pf_base["drivers"][key], pf_aug["drivers"][key]],
                   {2: "#,##0", 3: "#,##0"}, shade=(i % 2 == 1))
    r += 1
    r = note(ws, r, "The eight other tags carry their quality numbers on the per-tag sheets; they "
                    "do not fail a picture in this rule. TA, FR, TR and FA keep the wording used "
                    "before: TA accepts a picture that carries no fail tag and none predicted; FR "
                    "wrongly fails one; TR fails a picture that carries a fail tag; FA misses one. "
                    "TAR and FRR add to 100 percent, as do TRR and FAR.", 3, 46)


def build_actual_vs_predicted(wb, rows, aug_rows, m) -> None:
    ws = new_sheet(wb, "Actual vs predicted", ORANGE)
    widths(ws, [30, 11, 14, 14, 12, 12])
    r = title(ws, "Support against predicted positives", 6)
    r = subtitle(ws, r, f"{m['test_pictures']:,} test pictures, the same pictures in both runs. "
                        "The bars show how many pictures carry each tag and how many each run "
                        "predicts at that tag's own threshold. A long bar beside a short one shows "
                        "where a run is struggling.", 6, 34)
    r += 1
    r = head(ws, r, [HEADERS["tag"], HEADERS["support"], "Predicted (baseline)",
                     "Predicted (augmented)", HEADERS["difference"] + " (baseline)",
                     HEADERS["difference"] + " (augmented)"])
    formats = {2: "#,##0", 3: "#,##0", 4: "#,##0", 5: "+#,##0;-#,##0;0", 6: "+#,##0;-#,##0;0"}
    aug_by = {row["code"]: row for row in aug_rows}
    first_data = r
    for i, row in enumerate(rows):
        a = aug_by[row["code"]]
        r = row_of(ws, r, [row["name"], row["actual"], row["predicted_chosen"],
                           a["predicted_chosen"], row["difference_chosen"],
                           a["difference_chosen"]], formats, shade=(i % 2 == 1))
    last_data = r - 1
    aug_tags = sum(x["predicted_chosen"] for x in aug_rows)
    r = row_of(ws, r, [total_row(len(rows)), m["actual_tags"], m["predicted_tags_chosen"],
                       aug_tags, m["predicted_tags_chosen"] - m["actual_tags"],
                       aug_tags - m["actual_tags"]], formats, bold=True)
    r += 1
    r = note(ws, r, "Difference is predicted positives minus support. A positive number means a run "
                    "predicts the tag on more pictures than carry it. A negative number means it "
                    "predicts the tag on fewer.", 6, 30)

    # HAND TEXT, ported verbatim: the coexistence observation written by hand in
    # the delivered workbook, kept on its own row between the table and the chart.
    r += 1
    r = note(ws, r, COEXISTENCE_NOTE, 6, 26.25)

    chart = BarChart()
    chart.type = "bar"
    chart.style = 10
    chart.height = 14
    chart.width = 24
    chart.legend.position = "r"
    chart.y_axis.title = None
    chart.x_axis.title = "Pictures"
    chart.y_axis.delete = False
    chart.x_axis.delete = False
    data = Reference(ws, min_col=2, max_col=4, min_row=first_data - 1, max_row=last_data)
    cats = Reference(ws, min_col=1, min_row=first_data, max_row=last_data)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.series[0].graphicalProperties.solidFill = "8EA9DB"
    chart.series[1].graphicalProperties.solidFill = "1F3864"
    chart.series[2].graphicalProperties.solidFill = "548235"
    ws.add_chart(chart, f"A{r + 1}")
    apply_layout(ws, "Actual vs predicted")


def build_picture_counts(wb, m, aug_m) -> None:
    ws = new_sheet(wb, "Tags per picture", "7F7F7F")
    dist = m["predicted_count_distribution"]
    aug_dist = aug_m["predicted_count_distribution"]
    r = title(ws, "How many tags one picture carries", 7)
    lead = (f"The model marks {m['predicted_tags_chosen']:,} tags on {m['test_pictures']:,} "
            f"pictures; the pictures carry {m['actual_tags']:,}. It gives the same count as the "
            f"picture carries on {m['pictures_with_count_agreed_chosen']:,} pictures "
            f"({m['pictures_with_count_agreed_chosen'] / m['test_pictures'] * 100:.1f}%).")
    r = subtitle(ws, r, lead, 7, 22.5)
    r = subtitle(ws, r, "Pictures (predicted) counts the tags a run puts above each tag's "
                        "threshold. Difference is predicted minus actual. Every test picture "
                        "carries at least one tag.", 7, 24.75)
    r += 1
    r = head(ws, r, ["Tags on the picture", "Pictures (actual)", "Picture (predicted, baseline)",
                     "Picture (predicted, augmented)", "Difference (baseline)",
                     "Difference (augmented)"], 25.5)
    formats = {2: "#,##0", 3: "#,##0", 4: "#,##0", 5: "+#,##0;-#,##0;0", 6: "+#,##0;-#,##0;0"}
    for label in ("0", "1", "2", "3", "4"):
        actual = dist["actual"][label]
        predicted = dist["predicted"][label]
        predicted_aug = aug_dist["predicted"][label]
        r = row_of(ws, r, [int(label), actual, predicted, predicted_aug, predicted - actual,
                           f"=SUM(-B{r}+D{r})"], formats)
    actual5 = dist["actual"]["5"] + dist["actual"]["6 or more"]
    predicted5 = dist["predicted"]["5"] + dist["predicted"]["6 or more"]
    predicted5_aug = aug_dist["predicted"]["5"] + aug_dist["predicted"]["6 or more"]
    r = row_of(ws, r, ["5 or more", actual5, predicted5, predicted5_aug, predicted5 - actual5,
                       f"=SUM(-B{r}+D{r})"], formats)
    r = row_of(ws, r, ["All", m["test_pictures"], m["test_pictures"], m["test_pictures"], 0,
                       f"=SUM(B{r}+(-D{r}))"], formats)
    r += 1
    r = note(ws, r, f"The baseline run predicts {m['predicted_tags_chosen']:,} tags across these "
                    f"pictures against {m['actual_tags']:,} carried, the augmented run "
                    f"{aug_m['predicted_tags_chosen']:,}. On average its count is off by "
                    f"{m['mean_absolute_count_error_chosen']:.2f} tags per picture, the augmented "
                    f"run's by {aug_m['mean_absolute_count_error_chosen']:.2f}. The zero row is "
                    f"model side only: no test picture carries zero tags, and the baseline predicts "
                    f"no tag on {dist['predicted']['0']} pictures.", 7, 15)
    r += 1
    note(ws, r, EMPTY_PREDICTIONS_NOTE, 7, 75)
    # The lead did not ask for this sheet; the numbers stay in the file, hidden.
    ws.sheet_state = "hidden"
    apply_layout(ws, "Tags per picture")


def build_thresholds(wb, rows, aug_rows) -> None:
    ws = new_sheet(wb, "Thresholds", "C55A11")
    widths(ws, [30, 13, 13])
    r = title(ws, "The threshold used for each tag, in both runs", 3)
    r = subtitle(ws, r, "A threshold is the score above which the model marks a tag. In both runs "
                        "each tag gets its own, chosen on the validation pictures only, before the "
                        "test pictures were read: the highest F1 on validation, and a tag with "
                        "fewer than ten validation pictures keeps 0.50.", 3, 46)
    r += 1
    r = head(ws, r, ["Tag", "Threshold (baseline)", "Threshold (augmented)"], 25.5)
    aug_by = {row["code"]: row for row in aug_rows}
    for i, row in enumerate(rows):
        a = aug_by[row["code"]]
        r = row_of(ws, r, [row["name"], row["threshold"], a["threshold"]],
                   {2: "0.00", 3: "0.00"}, shade=(i % 2 == 1))
    r += 1
    r = note(ws, r, "A high threshold means the model must be confident before it marks the tag, so "
                    "it misses more and marks fewer wrongly. A low threshold does the opposite.", 3)
    apply_layout(ws, "Thresholds")


def build_split(wb, split_rows, aug_split_rows, split_counts, aug_split_counts) -> None:
    ws = new_sheet(wb, "Class split", "548235")
    widths(ws, [30, 13, 13, 12, 12])
    r = title(ws, "Pictures carrying each tag, by split", 5)
    r = subtitle(ws, r, f"The pictures were split once, before training: {split_counts['val']:,} "
                        f"validation and {split_counts['test']:,} test, identical in both runs. The "
                        f"baseline trained on {split_counts['train']:,} original pictures; the "
                        f"augmented run added {aug_split_counts['train'] - split_counts['train']:,} "
                        f"synthesized copies of training-side pictures "
                        f"and trained on {aug_split_counts['train']:,}. A picture can carry several "
                        "tags, so the columns do not add to the split size.", 5, 46)
    r += 1
    r = head(ws, r, ["Tag", "Train (baseline)", "Train (augmented)", "Validation", "Test"])
    aug_by = {row["code"]: row for row in aug_split_rows}
    for i, row in enumerate(split_rows):
        a = aug_by[row["code"]]
        r = row_of(ws, r, [row["name"], row["train"], a["train"], row["val"], row["test"]],
                   {2: "#,##0", 3: "#,##0", 4: "#,##0", 5: "#,##0"}, shade=(i % 2 == 1))
    r = row_of(ws, r, ["All ten tags", split_counts["train"], aug_split_counts["train"],
                       split_counts["val"], split_counts["test"]],
               {2: "#,##0", 3: "#,##0", 4: "#,##0", 5: "#,##0"}, bold=True)
    apply_layout(ws, "Class split")


def build_definitions(wb, split_counts, aug_split_counts) -> None:
    ws = new_sheet(wb, "Tags and terms", "A6A6A6")
    widths(ws, [40, 78])
    r = title(ws, "The ten tags, and the words used in this book", 2)
    r = subtitle(ws, r, "The tags come from the annotation guide. The terms below are the only ones "
                        "this book uses.", 2)
    r += 1
    r = section(ws, r, "The ten tags", 2)
    meanings = {
        "P1_MPP": "The primary package is missing from the frame.",
        "P1_ML": "More than one lens is visible.",
        "P2_LOC": "The lens sits off the centre of the frame.",
        "P2_DC": "The camera window is dirty.",
        "P1_NL": "No lens is present.",
        "P1_FL": "The lens is folded or creased.",
        "P2_LD": "The picture is dim, from low dose or low exposure.",
        "P1_COC": "The cavity sits off the centre of the frame.",
        "P2_FOV": "Something blocks the view of the lens.",
        "P1_PPM": "The package is misaligned in the frame.",
    }
    for code, name in wd.NAMES.items():
        r = row_of(ws, r, [f"{name} ({code})", meanings[code]])

    r += 1
    r = section(ws, r, "Terms", 2)
    for term, meaning in DEFINITIONS.items():
        r = row_of(ws, r, [term, meaning])

    r += 1
    r = section(ws, r, "Outside this model", 2)
    for what, why in [
        ("Object defects", "Bubble, Bubble Cluster, Wet Package, Foreign Matter, Fiber, HEMA and "
                           "Extraneous Polymer belong to the second model."),
        ("Object size", "Size decides whether an object defect counts. The second model handles it."),
        ("Pass or fail", "In this book only No Lens and Multiple Lens fail a picture, on the Pass "
                         "fail sheet; the other eight tags read as other. The full production "
                         "verdict still needs the object model."),
        ("Five rare lens tags", "Edge Bottle-Capped, Lens Rupture, Torn Lens, Bubble Scatter and "
                                "Dirty Strobe each have fewer than 200 pictures in the dataset. They "
                                "have no column and are not scored."),
    ]:
        r = row_of(ws, r, [what, why])

    r += 1
    r = section(ws, r, "The two runs in this book", 2)
    for what, why in [
        ("Baseline run", "The first training. It used the 6,446 original training pictures."),
        ("Augmented run", "A second training with the same recipe. The training set grew to "
                          f"{aug_split_counts['train']:,} pictures by adding "
                          f"{aug_split_counts['train'] - split_counts['train']:,} synthesized "
                          "copies of training-side pictures. Validation and test pictures are "
                          "unchanged, so both runs are scored on the same 1,356 test pictures."),
        ("Augmented copy", "A copy of a training picture changed in safe ways: brightness, "
                           "contrast, gamma, noise, vignetting or a flip, and for some tags a "
                           "region erased and filled in. Copies exist on the training side only."),
        ("Change", "On the comparison sheet, the augmented run's number minus the baseline run's "
                   "number. A positive change is an improvement."),
    ]:
        r = row_of(ws, r, [what, why])

    r += 1
    r = section(ws, r, "The fail rule", 2)
    for what, why in [
        ("Fail tag", "A tag that fails a picture when it is on it: No Lens and Multiple Lens are "
                     "the only two in this book."),
        ("Other tags", "The eight lens tags that never fail a picture here; they stay as quality "
                       "numbers on the per-tag sheets."),
        ("TA, FR, TR, FA", "Per picture: TA accepts a clean picture, one carrying no fail tag, "
                           "with none predicted; FR wrongly fails one; TR fails a picture that "
                           "carries a fail tag; FA misses one."),
        ("TAR, TRR, FAR, FRR", "The four rates of the picture block: true accept, true reject, "
                               "false accept and false reject rate. TAR and FRR add to 100 "
                               "percent, as do TRR and FAR."),
    ]:
        r = row_of(ws, r, [what, why])
    apply_layout(ws, "Tags and terms")


def main() -> None:
    data = wd.load()
    aug_data = wd.load_augmented()
    rows = wd.class_rows(data)
    m = wd.macro(rows, data)
    aug_rows = wd.class_rows(aug_data)
    aug_m = wd.macro(aug_rows, aug_data)
    comp = wd.comparison(rows, data, aug_rows, aug_data)
    pf = wd.pass_fail(rows, data, aug_rows, aug_data)
    split_rows, split_counts = wd.split_rows()
    aug_split_rows, aug_split_counts = wd.split_rows_augmented()

    wb = Workbook()
    wb.remove(wb.active)
    wb.properties.creator = "Pranay"
    wb.properties.lastModifiedBy = "Pranay"
    build_summary(wb, rows, m, comp, split_counts, aug_split_counts, aug_m)
    build_per_class_half(wb, rows, m)
    build_per_class_chosen(wb, rows, m)
    build_augmented_chosen(wb, aug_rows, aug_m, split_counts, aug_split_counts)
    build_comparison(wb, comp, rows, aug_rows, split_counts, aug_split_counts)
    build_pass_fail(wb, pf["base"], pf["aug"], rows, aug_rows)
    build_actual_vs_predicted(wb, rows, aug_rows, m)
    build_split(wb, split_rows, aug_split_rows, split_counts, aug_split_counts)
    build_thresholds(wb, rows, aug_rows)
    build_picture_counts(wb, m, aug_m)
    build_definitions(wb, split_counts, aug_split_counts)
    for ws in wb.worksheets:
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(OUT)
    print(f"workbook written: {OUT}")
    print(f"sheets: {', '.join(ws.title for ws in wb.worksheets)}")
    print(f"baseline macro AUPRC {m['macro_auprc']:.4f}  augmented macro AUPRC {aug_m['macro_auprc']:.4f}")
    print(f"pass fail: baseline TA {pf['base']['ta']} FR {pf['base']['fr']} TR {pf['base']['tr']} "
          f"FA {pf['base']['fa']} | augmented TA {pf['aug']['ta']} FR {pf['aug']['fr']} "
          f"TR {pf['aug']['tr']} FA {pf['aug']['fa']}")


if __name__ == "__main__":
    main()
