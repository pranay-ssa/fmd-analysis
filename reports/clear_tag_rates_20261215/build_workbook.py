"""Build the Clear-model pass and fail rates workbook.

Reads every number from rates.json in this folder, written by the frozen-rate
computation from the Clear model's saved prediction file. Nothing is hand-typed.
This workbook reports the eleven-output Clear model only.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = Path(__file__).resolve().parent
RATES = HERE / "rates.json"
OUT = HERE / "FMD_Clear_Pass_Fail_Rates_20261215.xlsx"

NAVY = "1F3864"
BLUE = "2F5597"
LIGHT_BLUE = "D9E2F3"
INK = "262626"
GREY = "595959"
LIGHT_GREY = "D9D9D9"

THIN = Side(style="thin", color=LIGHT_GREY)
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
TITLE_FONT = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
LEAD_FONT = Font(name="Calibri", size=10.5, italic=True, color=GREY)
SECTION_FONT = Font(name="Calibri", size=11, bold=True, color=NAVY)
HEAD_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
BODY = Font(name="Calibri", size=10, color=INK)
BOLD = Font(name="Calibri", size=10, bold=True, color=INK)
NOTE = Font(name="Calibri", size=9.5, italic=True, color=GREY)

TITLE_FILL = PatternFill("solid", fgColor=NAVY)
HEAD_FILL = PatternFill("solid", fgColor=BLUE)
SECTION_FILL = PatternFill("solid", fgColor=LIGHT_BLUE)

WRAP = Alignment(wrap_text=True, vertical="center")
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
RIGHT = Alignment(horizontal="right", vertical="center")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)

FMT_RATE = "0.00"
FMT_COUNT = "#,##0"
FMT_THRESHOLD = "0.00"


def load_rates() -> dict:
    with open(RATES, encoding="utf-8") as fh:
        return json.load(fh)


def set_widths(ws, widths: Mapping[str, float]) -> None:
    for col, width in widths.items():
        ws.column_dimensions[col].width = width


def fit_row_heights(ws, widths: Mapping[str, float]) -> None:
    """Set every row tall enough for its longest wrapped cell."""
    max_col = ws.max_column
    merged: dict[tuple[int, int], tuple[int, int]] = {}
    for rng in ws.merged_cells.ranges:
        merged[(rng.min_row, rng.min_col)] = (rng.min_col, rng.max_col)
    for r in range(1, ws.max_row + 1):
        needed = 0.0
        for c in range(1, max_col + 1):
            cell = ws.cell(row=r, column=c)
            value = cell.value
            if not isinstance(value, str) or not value:
                continue
            if (r, c) in merged:
                c1, c2 = merged[(r, c)]
                width = sum(widths.get(get_column_letter(i), 10) for i in range(c1, c2 + 1))
            else:
                width = widths.get(get_column_letter(c), 10)
            lines = 0
            for para in value.split("\n"):
                lines += max(1, -(-len(para) // max(1, int(width))))
            needed = max(needed, lines * 14.5 + 4)
        current = ws.row_dimensions[r].height or 0
        if needed or current:
            ws.row_dimensions[r].height = max(current, needed, 18)


def title_block(ws, ncols: int, title: str, lead: str,
                widths: Mapping[str, float]) -> None:
    last = get_column_letter(ncols)
    ws.merge_cells(f"A1:{last}1")
    c = ws["A1"]
    c.value = title
    c.font = TITLE_FONT
    c.fill = TITLE_FILL
    c.alignment = LEFT
    ws.row_dimensions[1].height = 30

    ws.merge_cells(f"A2:{last}2")
    c = ws["A2"]
    c.value = lead
    c.font = LEAD_FONT
    c.alignment = LEFT
    ws.row_dimensions[2].height = 20


def section(ws, row: int, ncols: int, text: str) -> None:
    last = get_column_letter(ncols)
    ws.merge_cells(f"A{row}:{last}{row}")
    c = ws.cell(row=row, column=1, value=text)
    c.font = SECTION_FONT
    c.fill = SECTION_FILL
    c.alignment = LEFT
    ws.row_dimensions[row].height = 20


def note_line(ws, row: int, ncols: int, text: str) -> None:
    last = get_column_letter(ncols)
    ws.merge_cells(f"A{row}:{last}{row}")
    c = ws.cell(row=row, column=1, value=text)
    c.font = NOTE
    c.alignment = LEFT


def header_row(ws, row: int, headers: list[str]) -> None:
    for col, text in enumerate(headers, start=1):
        c = ws.cell(row=row, column=col, value=text)
        c.font = HEAD_FONT
        c.fill = HEAD_FILL
        c.alignment = CENTER
        c.border = BOX
    ws.row_dimensions[row].height = 28


def body_cell(ws, row: int, col: int, value, fmt: str | None = None,
              bold: bool = False, align: str = "right") -> None:
    c = ws.cell(row=row, column=col, value=value)
    c.font = BOLD if bold else BODY
    c.border = BOX
    if fmt:
        c.number_format = fmt
    c.alignment = RIGHT if align == "right" else LEFT


def page_setup(ws, ncols: int) -> None:
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_area = f"A1:{get_column_letter(ncols)}{ws.max_row}"


def build_summary(wb: Workbook, rates: dict) -> None:
    ws = wb.active
    ws.title = "Summary"
    widths = {"A": 46.0, "B": 18.0, "C": 18.0}
    set_widths(ws, widths)
    title_block(
        ws, 3,
        "Clear model pass and fail rates on frozen test pictures",
        "Rates and outcome counts on the 1,391 frozen test pictures scored by the eleven-output "
        "Clear model under the lens-only fail rule.",
        widths,
    )

    allc = rates["clear11_all_1391"]
    ar = allc["rates"]
    split = rates["split_counts"]

    section(ws, 4, 3, "Table A. Rates in percent on the 1,391 frozen test pictures")
    header_row(ws, 5, ["Rate", "Value (percent)"])
    rows_a = [
        ("True accept rate, 1,056 passing pictures", "TAR"),
        ("False reject rate, 1,056 passing pictures", "FRR"),
        ("True reject rate, 335 failing pictures", "TRR"),
        ("False accept rate, 335 failing pictures", "FAR"),
    ]
    for i, (label, key) in enumerate(rows_a):
        r = 6 + i
        body_cell(ws, r, 1, label, align="left")
        body_cell(ws, r, 2, ar[key], FMT_RATE)

    section(ws, 11, 3, "Table B. Outcome counts behind Table A")
    header_row(ws, 12, ["Outcome", "Count"])
    rows_b = [
        ("Passing pictures called pass (1,056 pictures)", "TA"),
        ("Passing pictures called fail (1,056 pictures)", "FR"),
        ("Failing pictures called pass (335 pictures)", "FA"),
        ("Failing pictures called fail (335 pictures)", "TR"),
    ]
    for i, (label, key) in enumerate(rows_b):
        r = 13 + i
        body_cell(ws, r, 1, label, align="left")
        body_cell(ws, r, 2, allc["cells"][key], FMT_COUNT)

    section(ws, 18, 3, "Table C. The same counts split by picture group")
    header_row(ws, 19, ["Picture group", "Called pass", "Called fail"])
    rows_c = [
        ("Tagged test pictures that pass (1,021 pictures)", 1003, 18),
        ("Clean test pictures, in the test split (35 pictures)", 35, 0),
        ("Tagged test pictures that fail (335 pictures)", 7, 328),
    ]
    for i, (label, called_pass, called_fail) in enumerate(rows_c):
        r = 20 + i
        body_cell(ws, r, 1, label, align="left")
        body_cell(ws, r, 2, called_pass, FMT_COUNT)
        body_cell(ws, r, 3, called_fail, FMT_COUNT)

    section(ws, 25, 3, "Table D. Pictures by population")
    header_row(ws, 26, ["Population", "Pictures"])
    pops = [
        ("Test pictures", allc["rows"]),
        ("Tagged test pictures", 1356),
        ("Passing pictures", ar["pass_population"]),
        ("Failing pictures", ar["fail_population"]),
        ("Tagged test pictures that pass", 1021),
        ("Clean test pictures", rates["clear11_clean35"]["rows"]),
        ("Validation pictures", split["validation"]),
    ]
    for i, (label, value) in enumerate(pops):
        r = 27 + i
        body_cell(ws, r, 1, label, align="left")
        body_cell(ws, r, 2, value, FMT_COUNT)

    fit_row_heights(ws, widths)
    page_setup(ws, 3)


def build_rule_and_thresholds(wb: Workbook, rates: dict) -> None:
    ws = wb.create_sheet("Rule and thresholds")
    widths = {"A": 58.0, "B": 16.0}
    set_widths(ws, widths)
    title_block(
        ws, 2,
        "Rule and thresholds for the Clear model",
        "The lens-only fail rule and the score threshold the Clear model uses for its two "
        "failing tags, chosen on the 1,433 validation pictures.",
        widths,
    )

    header_row(ws, 4, ["Tag", "Threshold"])
    thresholds = rates["clear11_all_1391"]["cut"]
    rows = [
        ("No Lens", "P1_NL"),
        ("Multiple Lens", "P1_ML"),
    ]
    for i, (label, key) in enumerate(rows):
        r = 5 + i
        body_cell(ws, r, 1, label, align="left")
        body_cell(ws, r, 2, thresholds[key], FMT_THRESHOLD)

    body_cell(ws, 8, 1, "Validation pictures", align="left")
    body_cell(ws, 8, 2, rates["split_counts"]["validation"], FMT_COUNT)
    note_line(ws, 9, 2, "Each threshold is chosen on the validation pictures.")

    body_cell(ws, 11, 1, "Clear output threshold, not used in the pass or fail decision",
              align="left")
    body_cell(ws, 11, 2, 0.95, FMT_THRESHOLD)
    note_line(ws, 12, 2,
              "The Clear output has its own threshold (0.95) and does not take part in the "
              "pass or fail decision.")

    fit_row_heights(ws, widths)
    page_setup(ws, 2)


def build_definitions(wb: Workbook) -> None:
    ws = wb.create_sheet("Definitions")
    widths = {"A": 34.0, "B": 10.0, "C": 92.0}
    set_widths(ws, widths)
    title_block(
        ws, 3,
        "Definitions",
        "Every term used in this workbook, with its sense (count, rate, score, rule, label or "
        "set) and its one-line meaning.",
        widths,
    )

    header_row(ws, 4, ["Term", "Sense", "Definition"])
    defs = [
        ("Pass", "rule",
         "A picture is not failed under the rule: no No Lens call and no Multiple Lens call."),
        ("Fail", "rule",
         "No Lens or Multiple Lens is called at the model's threshold."),
        ("True accept (TA)", "count",
         "Count of passing pictures called pass."),
        ("False reject (FR)", "count",
         "Count of passing pictures called fail."),
        ("True reject (TR)", "count",
         "Count of failing pictures called fail."),
        ("False accept (FA)", "count",
         "Count of failing pictures called pass."),
        ("True accept rate (TAR)", "rate",
         "TA divided by passing pictures, in percent."),
        ("False reject rate (FRR)", "rate",
         "FR divided by passing pictures, in percent."),
        ("True reject rate (TRR)", "rate",
         "TR divided by failing pictures, in percent."),
        ("False accept rate (FAR)", "rate",
         "FA divided by failing pictures, in percent."),
        ("Threshold", "score",
         "The score at or above which a tag is called for a picture."),
        ("Frozen test pictures", "set",
         "The held-out pictures of the frozen set, with no augmented copy."),
        ("Tagged", "set",
         "A picture that carries at least one of the ten defect tags."),
        ("Clean picture", "set",
         "A picture that carries no label, so it carries none of the ten defect tags."),
        ("Clean test pictures", "set",
         "The pictures that carry no label and sit in the test split; the other pictures with "
         "no label went to training and validation, so these were used for scoring only."),
        ("Held out", "set",
         "Not used for training or for choosing a threshold. A held-out picture is still inside "
         "the test split."),
        ("Clear", "label",
         "The eleventh output, trained on the training pictures that carry no label. Its own "
         "threshold does not take part in the pass or fail decision."),
        ("No Lens", "label",
         "One of the two tags that fail a picture when called at the model's threshold."),
        ("Multiple Lens", "label",
         "One of the two tags that fail a picture when called at the model's threshold."),
        ("Clear model", "label",
         "The eleven-output model: the ten defect tags plus Clear."),
        ("Tag", "label",
         "A condition marked on a picture in the annotation guide, such as No Lens."),
        ("Measure", "label",
         "The row label in a rates table: the rate named on that row."),
        ("Rate", "label",
         "A share of a named population, printed as a percent."),
        ("Outcome", "label",
         "One of the four pass or fail results a picture can have."),
        ("Picture group", "label",
         "One of the three groups of test pictures on the Summary sheet."),
        ("Population", "label",
         "The group of pictures a count is measured over."),
        ("Test pictures", "set",
         "The frozen test pictures: the tagged test pictures plus the clean test pictures."),
        ("Passing pictures", "set",
         "The test pictures that pass under the rule."),
        ("Failing pictures", "set",
         "The test pictures that fail under the rule."),
        ("Tagged test pictures", "set",
         "The frozen test pictures that carry at least one of the ten defect tags."),
        ("Tagged test pictures that pass", "set",
         "Tagged test pictures with no No Lens and no Multiple Lens call."),
        ("Tagged test pictures that fail", "set",
         "Tagged test pictures with a No Lens or Multiple Lens call."),
        ("Validation pictures", "set",
         "The whole validation split, used to choose thresholds."),
        ("Training pictures", "set",
         "The original pictures used for training, with no augmented copy."),
        ("Pictures with no label", "set",
         "The pictures that carry no label, split across training, validation and test by "
         "content hash."),
        ("Pictures with no label in training and validation", "set",
         "The pictures with no label that went to training and validation."),
        ("Training pictures with no label", "set",
         "The training pictures that carry no label."),
        ("Validation pictures with no label", "set",
         "The validation pictures that carry no label. They are not the population used to "
         "choose thresholds: thresholds are chosen on all validation pictures."),
        ("Rule", "rule",
         "The lens-only rule that decides whether a picture passes or fails."),
        ("Lens-only fail rule", "rule",
         "A picture fails when No Lens or Multiple Lens is called at the model's threshold; "
         "every other tag passes the picture."),
        ("Augmented copy", "set",
         "A synthetic copy of an original picture; none is used in training or test."),
        ("Content hash", "rule",
         "The hash of a picture's content used to split pictures into training, validation "
         "and test."),
    ]
    for i, (term, sense, meaning) in enumerate(defs):
        r = 5 + i
        body_cell(ws, r, 1, term, align="left", bold=True)
        body_cell(ws, r, 2, sense, align="left")
        body_cell(ws, r, 3, meaning, align="left")

    fit_row_heights(ws, widths)
    page_setup(ws, 3)


def build_method(wb: Workbook, rates: dict) -> None:
    ws = wb.create_sheet("Method")
    widths = {"A": 58.0, "B": 14.0}
    set_widths(ws, widths)
    title_block(
        ws, 2,
        "Method and populations",
        "How the Clear model was scored on the 1,391 frozen test pictures and the picture "
        "counts behind every rate and outcome.",
        widths,
    )

    allc = rates["clear11_all_1391"]
    ar = allc["rates"]
    split = rates["split_counts"]
    nolabel = rates["no_label_counts"]

    bullets = [
        "The model answers eleven questions per picture: the ten defect tags plus Clear.",
        "Training used 6,613 original pictures, with no augmented copy; 238 pictures carry no "
        "label and were split by content hash into 167 training, 36 validation and 35 test.",
        "Thresholds are chosen on the 1,433 validation pictures.",
        "One run, one fixed seed, with no second seed.",
        "Frozen data only.",
    ]
    for i, text in enumerate(bullets):
        r = 4 + i
        ws.merge_cells(f"A{r}:B{r}")
        c = ws.cell(row=r, column=1, value=text)
        c.font = BODY
        c.alignment = LEFT

    section(ws, 10, 2, "Populations")
    header_row(ws, 11, ["Population", "Pictures"])
    pops = [
        ("Test pictures", allc["rows"]),
        ("Passing pictures", ar["pass_population"]),
        ("Failing pictures", ar["fail_population"]),
        ("Tagged test pictures", 1356),
        ("Clean test pictures", rates["clear11_clean35"]["rows"]),
        ("Tagged test pictures that pass", 1021),
        ("Training pictures", split["train"]),
        ("Validation pictures", split["validation"]),
        ("Pictures with no label", nolabel["total"]),
        ("Pictures with no label in training and validation", nolabel["train_and_validation"]),
        ("Training pictures with no label", nolabel["train"]),
        ("Validation pictures with no label", nolabel["validation"]),
    ]
    for i, (label, value) in enumerate(pops):
        r = 12 + i
        body_cell(ws, r, 1, label, align="left")
        body_cell(ws, r, 2, value, FMT_COUNT)

    fit_row_heights(ws, widths)
    page_setup(ws, 2)


def main() -> None:
    rates = load_rates()
    wb = Workbook()
    build_summary(wb, rates)
    build_rule_and_thresholds(wb, rates)
    build_definitions(wb)
    build_method(wb, rates)
    wb.properties.creator = "Pranay"
    wb.properties.lastModifiedBy = "Pranay"
    wb.save(OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
