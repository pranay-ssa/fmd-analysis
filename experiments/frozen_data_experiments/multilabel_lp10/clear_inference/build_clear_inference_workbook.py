"""Build the draft workbook for pictures that carry no label.

Reads the two result files and the two summary files beside this script and
writes the nine-sheet draft book. Nothing in the book is typed by hand: every
number is recomputed here from those sources, and every header that has a
canonical name comes from experiments/workbook_vocabulary.py.

    uv run python experiments/frozen_data_experiments/multilabel_lp10/clear_inference/build_clear_inference_workbook.py
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from workbook_vocabulary import DEFINITIONS, SENSE, definition_rows  # noqa: E402

OUT_NAME = "clear_picture_inference_draft_20261209.xlsx"
AUTHOR = "Pranay"

MODELS = ("baseline", "augmented")
TAGS = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL",
        "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"]
DISPLAY = {
    "P1_MPP": "Missing Primary Package",
    "P1_ML": "Multiple Lens",
    "P2_LOC": "Lens Off Center",
    "P2_DC": "Dirty Camera",
    "P1_NL": "No Lens",
    "P1_FL": "Folded Lens",
    "P2_LD": "Low Dose",
    "P1_COC": "Cavity Off Center",
    "P2_FOV": "View Obstructed",
    "P1_PPM": "Primary Package Misalignment",
}
BANDS = ("Below 0.50", "0.50 to 0.75", "0.75 to 0.90", "0.90 and above")

SHEET_NAMES = (
    "Summary",
    "Baseline at its threshold",
    "Baseline at 0.50",
    "Augmented at its threshold",
    "Augmented at 0.50",
    "Baseline against augmented",
    "Top tag",
    "Confidence distribution",
    "Definitions",
)

H_OWN = "At each tag's own threshold"
H_050 = "At threshold 0.50"
NOTE_SUMMARY = "Rows are per model; the same pictures are counted once for each model."
NOTE_NONADDITIVE = ("Rows are not additive: one picture can receive more than "
                    "one tag.")
NOTE_DIFFERENCE = "Difference is the augmented count minus the baseline count."

HEAD_MODEL = ["Model", "Pictures that get at least one tag",
              "Pictures that get no tag", "Pictures examined"]
HEAD_POP = ["Population", "Pictures examined", "Baseline gets a tag",
            "Augmented gets a tag"]
HEAD_COUNT = ["Count", "Baseline", "Augmented"]
HEAD_TAG_BA = ["Tag", "Baseline", "Augmented", "Difference"]
HEAD_TOP = ["Top tag", "Baseline pictures", "Augmented pictures"]
HEAD_BAND = ["Top predicted probability", "Baseline pictures",
             "Augmented pictures"]
HEAD_DEFS = ["Term", "Sense", "Meaning"]

ROW_ANY_OWN = "Pictures that get at least one tag at the chosen threshold"
ROW_NONE_OWN = "Pictures that get no tag at the chosen threshold"
ROW_ANY_050 = "Pictures that get at least one tag at threshold 0.50"
ROW_NONE_050 = "Pictures that get no tag at threshold 0.50"


# ---------------------------------------------------------------- source data

def load_source(model: str):
    with open(HERE / f"results_{model}.csv", newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    with open(HERE / f"summary_{model}.json", encoding="utf-8") as fh:
        summary = json.load(fh)
    return rows, summary


def compute() -> dict:
    """Recompute every number the book prints, from the saved artifacts."""
    data = {}
    for model in MODELS:
        rows, summary = load_source(model)
        cuts = dict(summary["cuts"])
        fired = {t: 0 for t in TAGS}
        fired_050 = {t: 0 for t in TAGS}
        any_chosen = any_050 = 0
        groups = {"clear": [0, 0], "pristine_new": [0, 0]}
        top = {t: 0 for t in TAGS}
        bands = [0, 0, 0, 0]
        for r in rows:
            chosen = [t for t in r["fired_chosen"].split(";") if t]
            fixed = [t for t in r["fired_0.5"].split(";") if t]
            for t in chosen:
                fired[t] += 1
            for t in fixed:
                fired_050[t] += 1
            if chosen:
                any_chosen += 1
                groups[r["group"]][1] += 1
            if fixed:
                any_050 += 1
            groups[r["group"]][0] += 1
            top[r["top_tag"]] += 1
            mp = float(r["max_prob"])
            if mp < 0.50:
                bands[0] += 1
            elif mp < 0.75:
                bands[1] += 1
            elif mp < 0.90:
                bands[2] += 1
            else:
                bands[3] += 1
        total = len(rows)
        data[model] = {
            "n": total,
            "cuts": cuts,
            "fired": fired,
            "fired_050": fired_050,
            "any_chosen": any_chosen,
            "none_chosen": total - any_chosen,
            "any_050": any_050,
            "none_050": total - any_050,
            "groups": groups,
            "top": top,
            "bands": bands,
        }
    return data


# ---------------------------------------------------------------- definitions

#: The rows the build spec lists, in the order it lists them.
SPEC_ORDER = [
    ("Pictures examined", "count"),
    ("Clear picture", "set"),
    ("New pictures", "set"),
    ("Population", "set"),
    ("Baseline", "label"),
    ("Augmented", "label"),
    ("Model", "label"),
    ("Tag", "label"),
    ("Label", "label"),
    ("Top tag", "label"),
    ("Threshold", "score"),
    ("Predicted positives", "count"),
    ("Difference", "count"),
    ("Top predicted probability", "score"),
    ("Count", "count"),
    ("Total", "count"),
    ("Missing Primary Package", "label"),
    ("Multiple Lens", "label"),
    ("Lens Off Center", "label"),
    ("Dirty Camera", "label"),
    ("No Lens", "label"),
    ("Folded Lens", "label"),
    ("Low Dose", "label"),
    ("Cavity Off Center", "label"),
    ("View Obstructed", "label"),
    ("Primary Package Misalignment", "label"),
]

#: Meanings for the terms this book defines itself.
BOOK_MEANINGS = {
    "Pictures examined": "The number of pictures with no label that both models examined.",
    "Clear picture": ("A picture from the labelled set that carries no mark at all; "
                      "it is not the same as a picture with no label, which never "
                      "comes from that set."),
    "New pictures": "Pictures received without a label, from outside the labelled set.",
    "Population": ("The group of pictures that a count covers; in this book it is "
                   "the pictures with no label."),
    "Baseline": ("The first of the two models; a picture gets a tag when its "
                 "probability passes a tag's threshold."),
    "Augmented": ("The second of the two models, compared with the first on the "
                  "same pictures."),
    "Model": ("One of the two models that gave each picture a probability for "
              "each tag."),
    "Label": ("The answer already written for a picture; the pictures in this "
              "book carry none."),
    "Top tag": "The tag the model gives the highest probability on a picture.",
    "Predicted positives": ("The number of the pictures with no label that the "
                            "model predicts the tag for, counted separately for "
                            "each tag."),
    "Difference": "The augmented count minus the baseline count.",
    "Top predicted probability": ("The highest probability the model gives any "
                                  "tag on a picture."),
    "Count": "How many pictures a row covers.",
    "Total": "The sum of the rows above it, covering every picture once.",
    "Missing Primary Package": "The tag for a picture with no primary package in view.",
    "Multiple Lens": "The tag for a picture where more than one lens is visible.",
    "Lens Off Center": ("The tag for a picture whose lens sits away from the "
                        "center of the view."),
    "Dirty Camera": "The tag for a picture taken through a dirty camera window.",
    "No Lens": "The tag for a picture with no lens in view.",
    "Folded Lens": "The tag for a picture whose lens is folded.",
    "Low Dose": "The tag for a picture marked as low dose in the annotation guide.",
    "Cavity Off Center": ("The tag for a picture whose cavity sits away from the "
                          "center of the view."),
    "View Obstructed": ("The tag for a picture whose view is blocked by something "
                        "in front of it."),
    "Primary Package Misalignment": ("The tag for a picture whose primary package "
                                     "is not aligned with the view."),
}

#: Shared vocabulary terms whose meaning the build spec restates for this book.
#: Tag keeps the canonical meaning from workbook_vocabulary.
SHARED_OVERRIDES = {
    "Threshold": DEFINITIONS["Threshold"] + " One table for each model uses 0.50 "
                 "for every tag while the other tables use the tag's own value.",
}


def definitions_table() -> list[tuple[str, str, str]]:
    """Term, sense and meaning for the definitions sheet."""
    shared = {term: (sense, meaning) for term, sense, meaning in definition_rows()}
    rows = []
    for term, sense in SPEC_ORDER:
        if term in shared:
            assert shared[term][0] == sense, f"sense mismatch for {term}"
            meaning = SHARED_OVERRIDES.get(term, shared[term][1])
        else:
            meaning = BOOK_MEANINGS[term]
        rows.append((term, sense, meaning))
    return rows


# ------------------------------------------------------------------- styling

TITLE_FONT = Font(bold=True, size=14)
HEADER_FONT = Font(bold=True)
COUNT_FMT = "0"
THRESHOLD_FMT = "0.00"


def fit_height(text: str, width_chars: int) -> float:
    """Row height for wrapped text of the given merged width, in character units."""
    lines = max(1, math.ceil(len(text) / max(1.0, width_chars * 1.05)))
    return 16 * lines + 6


def new_sheet(wb: Workbook, name: str, title: str, lead: str,
              widths: dict[str, int]):
    ws = wb.create_sheet(name)
    ncols = len(widths)
    for letter, width in widths.items():
        ws.column_dimensions[letter].width = width
    span = sum(widths.values())

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
    cell = ws.cell(row=1, column=1, value=title)
    cell.font = TITLE_FONT
    cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 22

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
    cell = ws.cell(row=2, column=1, value=lead)
    cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[2].height = fit_height(lead, span)
    return ws


def put_heading(ws, row: int, text: str) -> None:
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = HEADER_FONT


def put_header(ws, row: int, headers: list[str]) -> None:
    for col, text in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col, value=text)
        cell.font = HEADER_FONT


def put_row(ws, row: int, values: list, formats: list[str | None] = None) -> None:
    for col, value in enumerate(values, start=1):
        cell = ws.cell(row=row, column=col, value=value)
        if formats and formats[col - 1]:
            cell.number_format = formats[col - 1]


def put_note(ws, row: int, text: str, ncols: int, widths: dict[str, int]) -> None:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    cell = ws.cell(row=row, column=1, value=text)
    cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[row].height = fit_height(text, sum(widths.values()))


def finish_sheet(ws, ncols: int) -> None:
    ws.freeze_panes = ws.freeze_panes or "A4"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = 8  # A3
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    last = get_column_letter(ncols)
    ws.print_area = f"A1:{last}{ws.max_row}"


# --------------------------------------------------------------- sheet builds

def build_summary(wb, d):
    widths = {"A": 30, "B": 36, "C": 30, "D": 22}
    ws = new_sheet(
        wb, "Summary",
        "What the model tags on pictures that carry no label",
        "Two models over the same 238 pictures with no label, counted at each "
        "model's own threshold and at 0.50. Every number is a count of pictures.",
        widths)
    b, a = d["baseline"], d["augmented"]

    put_heading(ws, 3, H_OWN)
    put_header(ws, 4, HEAD_MODEL)
    put_row(ws, 5, ["Baseline", b["any_chosen"], b["none_chosen"], b["n"]],
            [None, COUNT_FMT, COUNT_FMT, COUNT_FMT])
    put_row(ws, 6, ["Augmented", a["any_chosen"], a["none_chosen"], a["n"]],
            [None, COUNT_FMT, COUNT_FMT, COUNT_FMT])

    put_heading(ws, 8, H_050)
    put_header(ws, 9, HEAD_MODEL)
    put_row(ws, 10, ["Baseline", b["any_050"], b["none_050"], b["n"]],
            [None, COUNT_FMT, COUNT_FMT, COUNT_FMT])
    put_row(ws, 11, ["Augmented", a["any_050"], a["none_050"], a["n"]],
            [None, COUNT_FMT, COUNT_FMT, COUNT_FMT])

    put_heading(ws, 13, "By population")
    put_header(ws, 14, HEAD_POP)
    clear_b = b["groups"]["clear"]
    clear_a = a["groups"]["clear"]
    new_b = b["groups"]["pristine_new"]
    new_a = a["groups"]["pristine_new"]
    put_row(ws, 15, ["Clear pictures", clear_b[0], clear_b[1], clear_a[1]],
            [None, COUNT_FMT, COUNT_FMT, COUNT_FMT])
    put_row(ws, 16, ["New pictures", new_b[0], new_b[1], new_a[1]],
            [None, COUNT_FMT, COUNT_FMT, COUNT_FMT])
    total = ws.cell(row=17, column=1, value="Total")
    total.font = HEADER_FONT
    for col, value in enumerate([b["n"], b["any_chosen"], a["any_chosen"]], start=2):
        cell = ws.cell(row=17, column=col, value=value)
        cell.font = HEADER_FONT
        cell.number_format = COUNT_FMT
    # The model note belongs directly under Table B: it describes rows that are
    # models. The population table below needs no note, its headers say which
    # column is which model.
    put_note(ws, 12, NOTE_SUMMARY, 4, widths)
    ws.freeze_panes = "A5"
    finish_sheet(ws, 4)


def build_per_tag(wb, d, sheet: str, model: str, mode: str) -> None:
    """One model at one operating point: ten tags, one count each."""
    if mode == "chosen":
        title = (f"{model.title()}: tags the model gives the pictures"
                 if model == "baseline" else
                 "Augmented: tags the model gives the pictures")
        lead = (f"The {model} model over the 238 pictures with no label, counting "
                f"for each tag how many pictures receive it at that tag's own "
                f"threshold.")
        widths = {"A": 32, "B": 12, "C": 21}
        headers = ["Tag", "Threshold", "Predicted positives"]
        ncols = 3
    else:
        title = (f"{model.title()}: tags the model gives at threshold 0.50"
                 if model == "baseline" else
                 "Augmented: tags the model gives at threshold 0.50")
        lead = (f"The {model} model over the same 238 pictures with no label, "
                f"counting for each tag how many pictures receive it when the "
                f"threshold is 0.50 for every tag.")
        widths = {"A": 32, "B": 24}
        headers = ["Tag", "Predicted positives"]
        ncols = 2

    ws = new_sheet(wb, sheet, title, lead, widths)
    put_header(ws, 3, headers)
    counts = d[model]["fired"] if mode == "chosen" else d[model]["fired_050"]
    cuts = d[model]["cuts"]
    for i, code in enumerate(TAGS):
        row = 4 + i
        if mode == "chosen":
            put_row(ws, row, [DISPLAY[code], cuts[code], counts[code]],
                    [None, THRESHOLD_FMT, COUNT_FMT])
        else:
            put_row(ws, row, [DISPLAY[code], counts[code]],
                    [None, COUNT_FMT])
    put_note(ws, 14, NOTE_NONADDITIVE, ncols, widths)
    ws.freeze_panes = "A4"
    finish_sheet(ws, ncols)


def build_comparison(wb, d):
    widths = {"A": 58, "B": 14, "C": 14, "D": 12}
    ws = new_sheet(
        wb, "Baseline against augmented",
        "Baseline against augmented",
        "The same 238 pictures with no label counted for both models, first at "
        "each model's own threshold, then at 0.50, then tag by tag.",
        widths)
    b, a = d["baseline"], d["augmented"]

    put_heading(ws, 3, H_OWN)
    put_header(ws, 4, HEAD_COUNT)
    put_row(ws, 5, [ROW_ANY_OWN, b["any_chosen"], a["any_chosen"]],
            [None, COUNT_FMT, COUNT_FMT])
    put_row(ws, 6, [ROW_NONE_OWN, b["none_chosen"], a["none_chosen"]],
            [None, COUNT_FMT, COUNT_FMT])

    put_heading(ws, 8, H_050)
    put_header(ws, 9, HEAD_COUNT)
    put_row(ws, 10, [ROW_ANY_050, b["any_050"], a["any_050"]],
            [None, COUNT_FMT, COUNT_FMT])
    put_row(ws, 11, [ROW_NONE_050, b["none_050"], a["none_050"]],
            [None, COUNT_FMT, COUNT_FMT])

    put_heading(ws, 13, "Tag by tag at each tag's own threshold")
    put_header(ws, 14, HEAD_TAG_BA)
    for i, code in enumerate(TAGS):
        row = 15 + i
        base = b["fired"][code]
        aug = a["fired"][code]
        put_row(ws, row, [DISPLAY[code], base, aug, aug - base],
                [None, COUNT_FMT, COUNT_FMT, COUNT_FMT])
    put_note(ws, 25, NOTE_DIFFERENCE, 4, widths)
    ws.freeze_panes = "A5"
    finish_sheet(ws, 4)


def build_top_tag(wb, d):
    widths = {"A": 30, "B": 19, "C": 20}
    ws = new_sheet(
        wb, "Top tag",
        "The tag that comes first on each picture",
        "Each of the 238 pictures with no label grouped by the tag the model "
        "gives the highest probability, for both models. The ten tags are listed "
        "whether or not they come first.",
        widths)
    b, a = d["baseline"], d["augmented"]
    put_header(ws, 3, HEAD_TOP)
    for i, code in enumerate(TAGS):
        put_row(ws, 4 + i, [DISPLAY[code], b["top"][code], a["top"][code]],
                [None, COUNT_FMT, COUNT_FMT])
    total = ws.cell(row=14, column=1, value="Total")
    total.font = HEADER_FONT
    for col, value in enumerate([b["n"], a["n"]], start=2):
        cell = ws.cell(row=14, column=col, value=value)
        cell.font = HEADER_FONT
        cell.number_format = COUNT_FMT
    ws.freeze_panes = "A4"
    finish_sheet(ws, 3)


def build_confidence(wb, d):
    widths = {"A": 27, "B": 19, "C": 20}
    ws = new_sheet(
        wb, "Confidence distribution",
        "How high the top probability is",
        "The 238 pictures with no label grouped by the highest probability the "
        "model gives any tag, for both models. Every picture falls in exactly "
        "one band.",
        widths)
    b, a = d["baseline"], d["augmented"]
    put_header(ws, 3, HEAD_BAND)
    for i, band in enumerate(BANDS):
        put_row(ws, 4 + i, [band, b["bands"][i], a["bands"][i]],
                [None, COUNT_FMT, COUNT_FMT])
    total = ws.cell(row=8, column=1, value="Total")
    total.font = HEADER_FONT
    for col, value in enumerate([b["n"], a["n"]], start=2):
        cell = ws.cell(row=8, column=col, value=value)
        cell.font = HEADER_FONT
        cell.number_format = COUNT_FMT
    ws.freeze_panes = "A4"
    finish_sheet(ws, 3)


def build_definitions(wb):
    widths = {"A": 30, "B": 8, "C": 90}
    ws = new_sheet(
        wb, "Definitions",
        "Words used in this book",
        "Every word that appears as a header or a row label, with what kind of "
        "quantity it is and what it means.",
        widths)
    put_header(ws, 3, HEAD_DEFS)
    for i, (term, sense, meaning) in enumerate(definitions_table()):
        row = 4 + i
        ws.cell(row=row, column=1, value=term).alignment = Alignment(vertical="top")
        ws.cell(row=row, column=2, value=sense).alignment = Alignment(vertical="top")
        cell = ws.cell(row=row, column=3, value=meaning)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[row].height = fit_height(meaning, widths["C"])
    ws.freeze_panes = "A4"
    finish_sheet(ws, 3)


# ---------------------------------------------------------------------- build

def assert_formats(wb) -> None:
    """Build-time guard: a Threshold column renders as a two-decimal score.

    A count column next to it renders as an integer, so a swapped format list
    would print 0.40 as 0. The verifier carries the same assertion.
    """
    for name in ("Baseline at its threshold", "Augmented at its threshold"):
        ws = wb[name]
        header_row = thresh_col = None
        for row in range(1, ws.max_row + 1):
            for col in range(1, ws.max_column + 1):
                if ws.cell(row=row, column=col).value == "Threshold":
                    header_row, thresh_col = row, col
        assert header_row and thresh_col, f"{name}: no Threshold column"
        for i in range(1, len(TAGS) + 1):
            cell = ws.cell(row=header_row + i, column=thresh_col)
            assert cell.number_format == THRESHOLD_FMT, (
                f"{name}!{cell.coordinate} has number_format "
                f"{cell.number_format!r}, expected {THRESHOLD_FMT!r}")
    for name in ("Baseline at 0.50", "Augmented at 0.50"):
        ws = wb[name]
        for row in range(1, ws.max_row + 1):
            for col in range(1, ws.max_column + 1):
                assert ws.cell(row=row, column=col).value != "Threshold", (
                    f"{name}: a sheet at 0.50 must not carry a Threshold column")


def build(out_path: Path) -> None:
    d = compute()
    assert d["baseline"]["n"] == 238 and d["augmented"]["n"] == 238

    wb = Workbook()
    wb.remove(wb.active)
    build_summary(wb, d)
    build_per_tag(wb, d, "Baseline at its threshold", "baseline", "chosen")
    build_per_tag(wb, d, "Baseline at 0.50", "baseline", "0.5")
    build_per_tag(wb, d, "Augmented at its threshold", "augmented", "chosen")
    build_per_tag(wb, d, "Augmented at 0.50", "augmented", "0.5")
    build_comparison(wb, d)
    build_top_tag(wb, d)
    build_confidence(wb, d)
    build_definitions(wb)

    assert tuple(wb.sheetnames) == SHEET_NAMES, wb.sheetnames
    assert_formats(wb)
    for ws in wb.worksheets:
        assert ws.max_column <= 12, f"{ws.title} is {ws.max_column} columns wide"
        assert isinstance(ws.cell(row=1, column=1).value, str)
        assert len(str(ws.cell(row=2, column=1).value)) > 40, ws.title

    wb.properties.creator = AUTHOR
    wb.properties.lastModifiedBy = AUTHOR
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    print(f"wrote {out_path}")
    print("sheets: " + ", ".join(wb.sheetnames))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / OUT_NAME)
    args = parser.parse_args()
    build(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
