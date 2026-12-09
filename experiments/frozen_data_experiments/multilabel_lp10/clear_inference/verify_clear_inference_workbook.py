"""Verify the pictures-with-no-label inference workbook against its sources.

Every number in the workbook is recomputed here from the two result files and
the two summary files beside this script: fired counts are reparsed from the
fired lists, top-tag counts, confidence bands, group splits and totals are
recounted row by row. The workbook is then read back and each cell compared,
keyed by its row label rather than its position.

    uv run python verify_clear_inference_workbook.py [path/to/workbook.xlsx]

Exit code 0 when every check passes, 1 when any check fails. The path
argument lets the same verifier run against a tampered copy.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

HERE = Path(__file__).resolve().parent
DEFAULT_BOOK = HERE / "clear_picture_inference_draft_20261209.xlsx"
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

SHEET_NAMES = [
    "Summary",
    "Baseline at its threshold",
    "Baseline at 0.50",
    "Augmented at its threshold",
    "Augmented at 0.50",
    "Baseline against augmented",
    "Top tag",
    "Confidence distribution",
    "Definitions",
]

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
HEAD_TAG_OWN = ["Tag", "Threshold", "Predicted positives"]
HEAD_TAG_050 = ["Tag", "Predicted positives"]

ROW_ANY_OWN = "Pictures that get at least one tag at the chosen threshold"
ROW_NONE_OWN = "Pictures that get no tag at the chosen threshold"
ROW_ANY_050 = "Pictures that get at least one tag at threshold 0.50"
ROW_NONE_050 = "Pictures that get no tag at threshold 0.50"
NOTE_SUMMARY = "Rows are per model; the same pictures are counted once for each model."
NOTE_NONADDITIVE = ("Rows are not additive: one picture can receive more than "
                    "one tag.")
NOTE_DIFFERENCE = "Difference is the augmented count minus the baseline count."

#: Term and sense, as the build spec lists them. The verifier holds these so a
#: wrong build cannot define its own truth.
EXPECTED_SENSE = [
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

#: A count written into a sentence, the same shape the project checker uses.
COUNT_RE = re.compile(r"(?<![\d.])(\d{1,3}(?:,\d{3})+|\d{3,})(?![\d.,]*\s*(?:%|percent))")

#: The number format a Threshold column must carry, so a score never renders
#: as an integer (0.40 shown as 0). A values-only verifier cannot see this.
THRESHOLD_FMT = "0.00"


class Checker:
    def __init__(self) -> None:
        self.checks = 0
        self.failures: list[str] = []

    def check(self, ok: bool, where: str, message: str) -> None:
        self.checks += 1
        if not ok:
            self.failures.append(f"{where}: {message}")

    def text(self, sheet: str, row: int, col: int, want: str) -> None:
        got = CELL_CACHE.get((sheet, row, col))
        where = f"{sheet}!{get_column_letter(col)}{row}"
        self.check(got == want, where, f"expected {want!r}, found {got!r}")

    def num(self, sheet: str, row: int, col: int, want, tol: float = 1e-9) -> None:
        got = CELL_CACHE.get((sheet, row, col))
        where = f"{sheet}!{get_column_letter(col)}{row}"
        if isinstance(want, int) and not isinstance(got, bool) and isinstance(got, (int, float)):
            self.check(int(got) == want and abs(float(got) - want) < tol, where,
                       f"expected {want}, found {got!r}")
        else:
            ok = (isinstance(got, (int, float)) and not isinstance(got, bool)
                  and abs(float(got) - float(want)) <= tol)
            self.check(ok, where, f"expected {want}, found {got!r}")


#: Values are pulled into this cache by read_cell so a lookup that misses the
#: label reports the coordinate it actually read.
CELL_CACHE: dict[tuple[str, int, int], object] = {}


def col_a(ws, row: int):
    return ws.cell(row=row, column=1).value


def find_rows(ws, text: str) -> list[int]:
    out = []
    for row in range(1, ws.max_row + 1):
        value = col_a(ws, row)
        if isinstance(value, str) and value.strip() == text:
            out.append(row)
    return out


def after(ws, start: int, text: str) -> int | None:
    for row in range(start + 1, ws.max_row + 1):
        value = col_a(ws, row)
        if isinstance(value, str) and value.strip() == text:
            return row
    return None


def cache_sheet(wb, name: str) -> None:
    ws = wb[name]
    SHEET_CACHE[name] = ws
    for row in range(1, ws.max_row + 1):
        for col in range(1, ws.max_column + 1):
            CELL_CACHE[(name, row, col)] = ws.cell(row=row, column=col).value


# --------------------------------------------------------- recompute sources

def load_source(model: str):
    with open(HERE / f"results_{model}.csv", newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    with open(HERE / f"summary_{model}.json", encoding="utf-8") as fh:
        summary = json.load(fh)
    return rows, summary


def recompute(c: Checker) -> dict:
    data = {}
    names_by_model = {}
    for model in MODELS:
        rows, summary = load_source(model)
        where = f"source results_{model}"
        c.check(len(rows) == 238, where, f"expected 238 rows, found {len(rows)}")
        names_by_model[model] = [r["name"] for r in rows]
        cuts = dict(summary["cuts"])
        fired = {t: 0 for t in TAGS}
        fired_050 = {t: 0 for t in TAGS}
        any_chosen = any_050 = 0
        groups = {"clear": [0, 0], "pristine_new": [0, 0]}
        top = {t: 0 for t in TAGS}
        bands = [0, 0, 0, 0]
        parse_ok = prob_ok = True
        for r in rows:
            chosen = [t for t in r["fired_chosen"].split(";") if t]
            fixed = [t for t in r["fired_0.5"].split(";") if t]
            if len(chosen) != int(r["n_fired_chosen"]) or len(fixed) != int(r["n_fired_0.5"]):
                parse_ok = False
            for t in chosen:
                if t not in TAGS:
                    parse_ok = False
                fired[t] = fired.get(t, 0) + 1
            for t in fixed:
                if t not in TAGS:
                    parse_ok = False
                fired_050[t] = fired_050.get(t, 0) + 1
            for t in TAGS:
                p = float(r[t])
                if (p >= cuts[t]) != (t in chosen) or (p >= 0.5) != (t in fixed):
                    prob_ok = False
            if chosen:
                any_chosen += 1
                groups[r["group"]][1] += 1
            if fixed:
                any_050 += 1
            if r["group"] not in groups:
                parse_ok = False
                groups.setdefault(r["group"], [0, 0])
            groups[r["group"]][0] += 1
            top[r["top_tag"]] = top.get(r["top_tag"], 0) + 1
            mp = float(r["max_prob"])
            if mp < 0.50:
                bands[0] += 1
            elif mp < 0.75:
                bands[1] += 1
            elif mp < 0.90:
                bands[2] += 1
            else:
                bands[3] += 1
        c.check(parse_ok, where, "fired lists disagree with the fired counts "
                                 "or a tag code is unknown")
        c.check(prob_ok, where, "a fired list disagrees with the probabilities "
                                "and the threshold")
        c.check(groups["clear"][0] == 42, where,
                f"expected 42 Clear pictures, found {groups['clear'][0]}")
        c.check(groups["pristine_new"][0] == 196, where,
                f"expected 196 new pictures, found {groups['pristine_new'][0]}")

        total = len(rows)
        # Cross-check the saved aggregates against the recount.
        c.check(summary.get("pictures") == total, f"source summary_{model}",
                f"pictures {summary.get('pictures')} != {total}")
        allg = summary["groups"]["all"]
        c.check(allg["with_any_tag_at_chosen_cut"] == any_chosen,
                f"source summary_{model}",
                f"saved {allg['with_any_tag_at_chosen_cut']} != {any_chosen}")
        c.check(allg["with_any_tag_at_0.5"] == any_050,
                f"source summary_{model}",
                f"saved {allg['with_any_tag_at_0.5']} != {any_050}")
        saved_top = summary["groups"]["all"]["top_tag_counts"]
        c.check(saved_top == {k: v for k, v in top.items() if v},
                f"source summary_{model}", f"saved top tags {saved_top} differ")
        for code in TAGS:
            entry = summary["per_tag"][code]
            c.check(entry["fired_at_chosen_cut"] == fired[code],
                    f"source summary_{model}",
                    f"{code}: saved {entry['fired_at_chosen_cut']} != {fired[code]}")
            c.check(entry["fired_at_0.5"] == fired_050[code],
                    f"source summary_{model}",
                    f"{code}: saved {entry['fired_at_0.5']} != {fired_050[code]}")
            c.check(entry["cut"] == cuts[code], f"source summary_{model}",
                    f"{code}: cut {entry['cut']} != {cuts[code]}")
        for gkey in ("clear", "pristine_new"):
            saved = summary["groups"][gkey]
            c.check(saved["pictures"] == groups[gkey][0], f"source summary_{model}",
                    f"{gkey}: saved {saved['pictures']} != {groups[gkey][0]}")
            c.check(saved["with_any_tag_at_chosen_cut"] == groups[gkey][1],
                    f"source summary_{model}",
                    f"{gkey}: saved {saved['with_any_tag_at_chosen_cut']} != {groups[gkey][1]}")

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

    c.check(names_by_model["baseline"] == names_by_model["augmented"],
            "source files",
            "the two models were not run over the same pictures in the same order")
    return data


# --------------------------------------------------------- workbook checks

def check_header(c: Checker, sheet: str, row: int, headers: list[str]) -> None:
    for col, want in enumerate(headers, start=1):
        c.text(sheet, row, col, want)


def check_tag_table(c: Checker, sheet: str, d: dict, mode: str) -> None:
    ws = SHEET_CACHE[sheet]
    tag_headers = find_rows(ws, "Tag")
    c.check(len(tag_headers) == 1, sheet, f"expected one Tag header row, "
                                          f"found {len(tag_headers)}")
    if not tag_headers:
        return
    header_row = tag_headers[0]
    if mode == "chosen":
        check_header(c, sheet, header_row, HEAD_TAG_OWN)
    else:
        check_header(c, sheet, header_row, HEAD_TAG_050)

    # Find the Threshold column by its header text, if the sheet has one. A
    # sheet at 0.50 must not carry one: it has only Tag and Predicted positives.
    thresh_col = None
    for col in range(1, ws.max_column + 1):
        if CELL_CACHE.get((sheet, header_row, col)) == "Threshold":
            thresh_col = col
    if mode == "chosen":
        c.check(thresh_col is not None, sheet, "no Threshold column in the header")
    else:
        c.check(thresh_col is None, sheet,
                "a sheet at 0.50 must not carry a Threshold column")

    model = "baseline" if sheet.startswith("Baseline") else "augmented"
    counts = d[model]["fired"] if mode == "chosen" else d[model]["fired_050"]
    for code in TAGS:
        label = DISPLAY[code]
        rows = find_rows(ws, label)
        c.check(len(rows) == 1 and rows[0] > header_row, sheet,
                f"expected one row for {label!r} below the header, found {rows}")
        if len(rows) != 1:
            continue
        row = rows[0]
        if mode == "chosen":
            c.num(sheet, row, 2, d[model]["cuts"][code])
            c.num(sheet, row, 3, counts[code])
            if thresh_col:
                fmt = ws.cell(row=row, column=thresh_col).number_format
                c.check(fmt == THRESHOLD_FMT,
                        f"{sheet}!{get_column_letter(thresh_col)}{row}",
                        f"Threshold number_format {fmt!r} != {THRESHOLD_FMT!r}")
        else:
            c.num(sheet, row, 2, counts[code])
    notes = [r for r in range(1, ws.max_row + 1)
             if isinstance(col_a(ws, r), str) and col_a(ws, r).startswith("Rows are not additive")]
    c.check(len(notes) == 1, sheet, f"expected one non-additive note, found {len(notes)}")
    if notes:
        c.text(sheet, notes[0], 1, NOTE_NONADDITIVE)


def check_summary(c: Checker, d: dict) -> None:
    sheet = "Summary"
    ws = SHEET_CACHE[sheet]
    b, a = d["baseline"], d["augmented"]

    model_headers = find_rows(ws, "Model")
    c.check(len(model_headers) == 2, sheet, f"expected two Model header rows, "
                                            f"found {len(model_headers)}")
    if len(model_headers) == 2:
        h1, h2 = model_headers
        check_header(c, sheet, h1, HEAD_MODEL)
        check_header(c, sheet, h2, HEAD_MODEL)
        for header_row, key in ((h1, ("any_chosen", "none_chosen")),
                                (h2, ("any_050", "none_050"))):
            for model, label in (("baseline", "Baseline"), ("augmented", "Augmented")):
                row = after(ws, header_row, label)
                c.check(row is not None, sheet, f"no {label} row under header at "
                                                f"row {header_row}")
                if row is None:
                    continue
                c.num(sheet, row, 2, d[model][key[0]])
                c.num(sheet, row, 3, d[model][key[1]])
                c.num(sheet, row, 4, d[model]["n"])

    pop_headers = find_rows(ws, "Population")
    c.check(len(pop_headers) == 1, sheet, f"expected one Population header row, "
                                          f"found {len(pop_headers)}")
    if pop_headers:
        h = pop_headers[0]
        check_header(c, sheet, h, HEAD_POP)
        plan = [
            ("Clear pictures", b["groups"]["clear"][0], b["groups"]["clear"][1],
             a["groups"]["clear"][1]),
            ("New pictures", b["groups"]["pristine_new"][0],
             b["groups"]["pristine_new"][1], a["groups"]["pristine_new"][1]),
            ("Total", b["n"], b["any_chosen"], a["any_chosen"]),
        ]
        for label, examined, base_val, aug_val in plan:
            row = after(ws, h, label)
            c.check(row is not None, sheet, f"no {label!r} row under the "
                                            f"population header")
            if row is None:
                continue
            c.num(sheet, row, 2, examined)
            c.num(sheet, row, 3, base_val)
            c.num(sheet, row, 4, aug_val)
        total_row = after(ws, h, "Total")
        trailing = [r for r in range((total_row or h) + 1, ws.max_row + 1)
                    if isinstance(col_a(ws, r), str)]
        c.check(not trailing, sheet,
                f"the population table must carry no note row, found rows {trailing}")

    # The model note sits directly under Table B, whose rows are models, and
    # before the population table. Table C needs no note.
    if len(model_headers) == 2:
        b_last = after(ws, model_headers[1], "Augmented")
        note_row = b_last + 1 if b_last else None
        has_note = note_row is not None and isinstance(col_a(ws, note_row), str)
        c.check(has_note, sheet, "no note row directly under Table B")
        if has_note:
            c.text(sheet, note_row, 1, NOTE_SUMMARY)
            if pop_headers:
                c.check(note_row < pop_headers[0], sheet,
                        "the model note must sit before the population table")


def check_comparison(c: Checker, d: dict) -> None:
    sheet = "Baseline against augmented"
    ws = SHEET_CACHE[sheet]
    b, a = d["baseline"], d["augmented"]

    count_headers = find_rows(ws, "Count")
    c.check(len(count_headers) == 2, sheet, f"expected two Count header rows, "
                                            f"found {len(count_headers)}")
    if len(count_headers) == 2:
        h1, h2 = count_headers
        check_header(c, sheet, h1, HEAD_COUNT)
        check_header(c, sheet, h2, HEAD_COUNT)
        plan = [
            (h1, ROW_ANY_OWN, b["any_chosen"], a["any_chosen"]),
            (h1, ROW_NONE_OWN, b["none_chosen"], a["none_chosen"]),
            (h2, ROW_ANY_050, b["any_050"], a["any_050"]),
            (h2, ROW_NONE_050, b["none_050"], a["none_050"]),
        ]
        for header_row, label, base_val, aug_val in plan:
            row = after(ws, header_row, label)
            c.check(row is not None, sheet, f"no row labelled {label!r}")
            if row is None:
                continue
            c.num(sheet, row, 2, base_val)
            c.num(sheet, row, 3, aug_val)

    tag_headers = find_rows(ws, "Tag")
    c.check(len(tag_headers) == 1, sheet, f"expected one Tag header row, "
                                          f"found {len(tag_headers)}")
    if tag_headers:
        h = tag_headers[0]
        check_header(c, sheet, h, HEAD_TAG_BA)
        for code in TAGS:
            label = DISPLAY[code]
            rows = find_rows(ws, label)
            c.check(len(rows) == 1 and rows[0] > h, sheet,
                    f"expected one row for {label!r}, found {rows}")
            if len(rows) != 1:
                continue
            row = rows[0]
            base_val = b["fired"][code]
            aug_val = a["fired"][code]
            c.num(sheet, row, 2, base_val)
            c.num(sheet, row, 3, aug_val)
            c.num(sheet, row, 4, aug_val - base_val)
        note_rows = [r for r in range(1, ws.max_row + 1)
                     if isinstance(col_a(ws, r), str)
                     and col_a(ws, r).startswith("Difference is the")]
        c.check(len(note_rows) == 1, sheet, f"expected one difference note, "
                                            f"found {len(note_rows)}")
        if note_rows:
            c.text(sheet, note_rows[0], 1, NOTE_DIFFERENCE)


def check_top_tag(c: Checker, d: dict) -> None:
    sheet = "Top tag"
    ws = SHEET_CACHE[sheet]
    headers = find_rows(ws, "Top tag")
    c.check(len(headers) == 1, sheet, f"expected one header row, found {len(headers)}")
    if not headers:
        return
    h = headers[0]
    check_header(c, sheet, h, HEAD_TOP)
    for code in TAGS:
        label = DISPLAY[code]
        row = after(ws, h, label)
        c.check(row is not None, sheet, f"no row labelled {label!r}")
        if row is None:
            continue
        c.num(sheet, row, 2, d["baseline"]["top"][code])
        c.num(sheet, row, 3, d["augmented"]["top"][code])
    total_row = after(ws, h, "Total")
    c.check(total_row is not None, sheet, "no Total row")
    if total_row:
        c.num(sheet, total_row, 2, d["baseline"]["n"])
        c.num(sheet, total_row, 3, d["augmented"]["n"])
        summed_b = sum(d["baseline"]["top"].values())
        summed_a = sum(d["augmented"]["top"].values())
        c.check(summed_b == d["baseline"]["n"] and summed_a == d["augmented"]["n"],
                sheet, "the top-tag counts do not add to the pictures examined")


def check_confidence(c: Checker, d: dict) -> None:
    sheet = "Confidence distribution"
    ws = SHEET_CACHE[sheet]
    headers = find_rows(ws, "Top predicted probability")
    c.check(len(headers) == 1, sheet, f"expected one header row, found {len(headers)}")
    if not headers:
        return
    h = headers[0]
    check_header(c, sheet, h, HEAD_BAND)
    for i, band in enumerate(BANDS):
        row = after(ws, h, band)
        c.check(row is not None, sheet, f"no row labelled {band!r}")
        if row is None:
            continue
        c.num(sheet, row, 2, d["baseline"]["bands"][i])
        c.num(sheet, row, 3, d["augmented"]["bands"][i])
    total_row = after(ws, h, "Total")
    c.check(total_row is not None, sheet, "no Total row")
    if total_row:
        c.num(sheet, total_row, 2, d["baseline"]["n"])
        c.num(sheet, total_row, 3, d["augmented"]["n"])
        c.check(sum(d["baseline"]["bands"]) == d["baseline"]["n"]
                and sum(d["augmented"]["bands"]) == d["augmented"]["n"],
                sheet, "the confidence bands do not add to the pictures examined")


def check_definitions(c: Checker) -> None:
    sheet = "Definitions"
    ws = SHEET_CACHE[sheet]
    headers = find_rows(ws, "Term")
    c.check(len(headers) == 1, sheet, f"expected one Term header row, found {len(headers)}")
    if headers:
        check_header(c, sheet, headers[0], HEAD_DEFS)
    meanings: dict[str, str] = {}
    for term, sense in EXPECTED_SENSE:
        rows = find_rows(ws, term)
        c.check(len(rows) == 1, sheet, f"expected one row for {term!r}, found {rows}")
        if len(rows) != 1:
            continue
        row = rows[0]
        c.text(sheet, row, 2, sense)
        meaning = CELL_CACHE.get((sheet, row, 3))
        ok = isinstance(meaning, str) and meaning.strip() != ""
        c.check(ok, sheet, f"{term}: meaning is missing")
        if isinstance(meaning, str):
            meanings[term] = meaning
            c.check(COUNT_RE.search(meaning) is None, sheet,
                    f"{term}: the meaning writes a count that is not a cell")
    if "Threshold" in meanings:
        c.check("0.50" in meanings["Threshold"], sheet,
                "Threshold: the meaning does not say which tables use 0.50")
    if "Clear picture" in meanings:
        c.check("no label" in meanings["Clear picture"], sheet,
                "Clear picture: the meaning does not separate it from a "
                "picture with no label")
    if "New pictures" in meanings:
        c.check("labelled" in meanings["New pictures"], sheet,
                "New pictures: the meaning does not place it outside the "
                "labelled set")


def verify(book_path: Path) -> int:
    c = Checker()

    if not book_path.is_file():
        print(f"workbook not found: {book_path}")
        return 1

    d = recompute(c)

    wb = load_workbook(book_path, data_only=True)
    c.check(wb.sheetnames == SHEET_NAMES, "workbook",
            f"sheet order {wb.sheetnames} != {SHEET_NAMES}")
    c.check(wb.properties.creator == AUTHOR, "workbook",
            f"creator {wb.properties.creator!r} != {AUTHOR!r}")
    c.check(wb.properties.lastModifiedBy == AUTHOR, "workbook",
            f"lastModifiedBy {wb.properties.lastModifiedBy!r} != {AUTHOR!r}")

    for name in SHEET_NAMES:
        if name not in wb.sheetnames:
            continue
        ws = wb[name]
        c.check(ws.max_column <= 12, name, f"{ws.max_column} columns, limit 12")
        title = ws.cell(row=1, column=1).value
        c.check(isinstance(title, str) and title.strip() != "", f"{name}!A1",
                "no title")
        lead = ws.cell(row=2, column=1).value
        c.check(isinstance(lead, str) and len(lead) > 40, f"{name}!A2",
                f"second line is not a description ({lead!r})")

    for name in SHEET_NAMES:
        if name in wb.sheetnames:
            cache_sheet(wb, name)

    if "Summary" in SHEET_CACHE:
        check_summary(c, d)
    for sheet, mode in (("Baseline at its threshold", "chosen"),
                        ("Baseline at 0.50", "0.5"),
                        ("Augmented at its threshold", "chosen"),
                        ("Augmented at 0.50", "0.5")):
        if sheet in SHEET_CACHE:
            check_tag_table(c, sheet, d, mode)
    if "Baseline against augmented" in SHEET_CACHE:
        check_comparison(c, d)
    if "Top tag" in SHEET_CACHE:
        check_top_tag(c, d)
    if "Confidence distribution" in SHEET_CACHE:
        check_confidence(c, d)
    if "Definitions" in SHEET_CACHE:
        check_definitions(c)

    print(f"workbook: {book_path.name}")
    print(f"checks: {c.checks}, failures: {len(c.failures)}")
    for failure in c.failures[:60]:
        print("  FAIL " + failure)
    if len(c.failures) > 60:
        print(f"  ... and {len(c.failures) - 60} more")
    return 1 if c.failures else 0


SHEET_CACHE: dict[str, object] = {}


def main() -> int:
    book = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_BOOK
    return verify(book)


if __name__ == "__main__":
    sys.exit(main())
