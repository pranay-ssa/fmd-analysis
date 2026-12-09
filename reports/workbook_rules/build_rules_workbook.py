"""Build the project's rules workbook.

    uv run python reports/workbook_rules/build_rules_workbook.py

The rules come from docs/reference/workbook_rules.md and the terms from
experiments/workbook_vocabulary.py, both read at build time, so a rule change is a
rebuild and never a hand edit. Only the one-line reasons and the source titles are
written here; every rule, source name and definition is read from its document.

Five sheets:

  Rules            one row per W01 to W32 and P01 to P06 rule, in ID order
  Vocabulary       every term with its sense and its one-line meaning
  What went wrong  the clean picture row, worked through, each number a cell
  How to check     the command, the build and verify split, the check counts
  Sources          each rule group against the documents it comes from

This is a reference book, not a result book: it is verified against the rules
document, and tools/check_workbook.py is not run on it.
"""
from __future__ import annotations

import math
import os
import re
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RULES_MD = ROOT / "docs" / "reference" / "workbook_rules.md"
sys.path.insert(0, str(ROOT / "experiments"))
from workbook_vocabulary import definition_rows  # noqa: E402

OUT = Path(os.environ.get("RULES_WORKBOOK_OUT", HERE / "FMD_Workbook_Rules_20261209.xlsx"))

NAVY = "1F3864"
BLUE = "2F5597"
LIGHT_BLUE = "D9E2F3"
PALE = "F2F5FA"
INK = "262626"
GREY = "595959"
LIGHT_GREY = "D9D9D9"
GREEN = "548235"
RED = "A61C00"

THIN = Side(style="thin", color=LIGHT_GREY)
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
TITLE_FONT = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
LEAD_FONT = Font(name="Calibri", size=10.5, italic=True, color=GREY)
HEAD_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
BODY = Font(name="Calibri", size=10, color=INK)
BOLD = Font(name="Calibri", size=10, bold=True, color=INK)
SECTION = Font(name="Calibri", size=11, bold=True, color=NAVY)
MONO = Font(name="Consolas", size=9.5, color=INK)
NOTE = Font(name="Calibri", size=9, italic=True, color=GREY)

TITLE_FILL = PatternFill("solid", fgColor=NAVY)
HEAD_FILL = PatternFill("solid", fgColor=BLUE)
SECTION_FILL = PatternFill("solid", fgColor=LIGHT_BLUE)
PALE_FILL = PatternFill("solid", fgColor=PALE)

WRAP = Alignment(wrap_text=True, vertical="center")
TOP_WRAP = Alignment(wrap_text=True, vertical="top")
RIGHT = Alignment(horizontal="right", vertical="center")

#: Allowed senses. A term with a sense outside this set is a defect (rule W02).
SENSES = ("count", "rate", "score", "rule", "label", "set")

#: Words the rules themselves use, which the definitions sheet must also carry
#: (rule W01: a sheet may not use a word the definitions sheet does not define).
EXTRA_TERMS: list[tuple[str, str, str]] = [
    ("Rule", "rule",
     "One instruction a reader-facing workbook must follow, with the document it comes "
     "from and the way it is checked."),
    ("Count", "count",
     "A whole number of pictures, tags or cells, quoted with the population it was "
     "counted over."),
    ("Rate", "rate",
     "A share of a named population, printed as a percent."),
    ("Score", "score",
     "A number on a fixed 0 to 1 scale that ranks pictures, such as AUPRC. It is not a "
     "share of a population."),
    ("Sense", "rule",
     "The kind of quantity a term names: count, rate, score, rule, label or set."),
    ("Label", "label",
     "A word written in a cell to name a class, a tag or a group, as opposed to a number."),
    ("Set", "set",
     "A group of pictures picked by one test, such as the clean pictures, named with the "
     "rule that picks it."),
    ("Population", "set",
     "The group a count or a rate is measured over, stated as a number beside the figure."),
    ("Evidence", "label",
     "The document or cell a claim points to in the same sentence, so a reader can check "
     "the claim without asking."),
    ("Frozen run", "set",
     "A run scored on the frozen pictures, whose numbers may be quoted as a project result."),
    ("Exploration run", "set",
     "A run scored before the frozen pictures arrived, or outside them. Its method carries "
     "over and its numbers are never quoted."),
    ("Checker", "label",
     "The automated script that tests a workbook against the rules a machine can test, and "
     "prints how many checks it ran."),
    ("Workbook verifier", "label",
     "A second agent that recomputes every number in a built workbook from the saved "
     "artifacts and fails on any disagreement."),
    ("Build spec", "label",
     "The written description of a workbook, naming its sheets, its populations and the "
     "source of every number."),
]

#: Why each rule exists, one sentence each. Keyed by rule ID; the rules file holds the
#: rule, this holds the cost of breaking it.
WHY: dict[str, str] = {
    "W01": "A reader who meets a word the book does not define has to guess, and a guess "
           "comes back as a question.",
    "W02": "A count read as a rate misstates the result, so each definition says which kind "
           "of quantity it is.",
    "W03": "A row label that drifts from the definition reads as a second, undefined quantity.",
    "W04": "Two sets under one word make every number that uses it ambiguous.",
    "W05": "An invented name forces the reader to translate, and a translated metric is a "
           "misquoted metric.",
    "W06": "A gloss in a header duplicates the definitions sheet, and one of the two copies "
           "goes stale.",
    "W07": "An undefined new term leaves the reader without the one line they need at the "
           "point they need it.",
    "W08": "A 0 to 1 score beside a percent reads as a hundredfold error, and a fraction in "
           "a percent column divides by the wrong scale.",
    "W09": "A totals row carrying a rate mixes a sum with an average, and the number cannot "
           "be reproduced.",
    "W10": "A count without its population cannot be checked or quoted.",
    "W11": "A number a reader can only reach by arithmetic is a number they will get wrong.",
    "W12": "A set defined only by its name hides what it leaves out, and the exclusion is "
           "usually the point.",
    "W13": "A sheet that opens at the table gives no population, so the first number has no "
           "denominator.",
    "W14": "Past twelve columns the book prints across pages and the header row stops being "
           "readable.",
    "W15": "Sixteen columns in one row ask the reader to compare across a page break.",
    "W16": "A share without its two counts hides how few pictures the rate rests on.",
    "W17": "A reader who meets the method first has to hold it while looking for the number.",
    "W18": "An unasked finding beside the asked number reads as part of the answer.",
    "W19": "A workbook of prose is a report with the wrong binding.",
    "W20": "A repeated group label reads as a data field and buries the grouping.",
    "W21": "A numerator and a denominator built from different filters give a rate that "
           "cannot occur.",
    "W22": "0 percent says everything tested failed, when in fact nothing was tested.",
    "W23": "A silent omission reads as a missing category rather than a zero one.",
    "W24": "The reader cannot resolve a path or a run id, and it makes the book look "
           "unfinished.",
    "W25": "Naming who asked turns a requirement into an opinion the next reader can set "
           "aside.",
    "W26": "The project style forbids it, and it survives a copy into channels that render "
           "it badly.",
    "W27": "An undefined unavoidable term is the first question the reader sends back.",
    "W28": "A claim whose evidence is elsewhere cannot be checked without a second document.",
    "W29": "A figure without its arena can be quoted against a different population.",
    "W30": "An exploration number and a frozen number come from different pictures, so a "
           "comparison between them is not a result.",
    "W31": "Overwriting a sent file destroys the record of what the reader holds.",
    "W32": "Editing a sent book changes what the reader holds, so the supersession is "
           "recorded outside the file.",
    "P01": "A main session that builds inline spends its context on layout and loses the "
           "spec.",
    "P02": "The builder cannot certify its own output, because it shares the builder's "
           "mistake.",
    "P03": "A number without a named source cannot be recomputed by the verifier.",
    "P04": "A check that never fails on a tampered copy has not been shown to work.",
    "P05": "A check count tells the next reader how much was tested, not only that it "
           "passed.",
    "P06": "A hand edit is lost on the next build and forks the book from its generator.",
}

#: Source token in the rules file, mapped to the document a reader can ask for. No file
#: paths and no file extensions: a reader gets a name they can search for.
SOURCE_DOCS: list[tuple[str, str, str]] = [
    ("agents", "Working rules for agents, the presentation block",
     "The header rules, counts that name their population, result first, no internal "
     "names, no role attribution, and a sent artifact never overwritten."),
    ("2026-11-26", "Presentation conventions for every deliverable, decided 26 November 2026",
     "One definitions sheet per workbook, the standard term, the percent rule, totals and "
     "averages as two rows, two tables for two operating points, one title line per sheet, "
     "and the twelve column limit."),
    ("2026-11-05", "Standard terms, decided 5 November 2026",
     "The field-standard term list, the rule against an invented substitute, and defining "
     "a new term once where it first appears."),
    ("2026-12-07", "Exploration and frozen runs, decided 7 December 2026",
     "Only a frozen run is quotable, and an exploration number is never compared with a "
     "frozen one."),
    ("xlsx", "The xlsx skill, deliverable workbooks",
     "Row labels matched to definitions, every prose number given a cell, shares from one "
     "population, split tables that name the omitted split, build from a spec, and an "
     "independent verifier."),
    ("user", "The user rules",
     "No em dash, evidence in the same sentence as the claim, and a figure always with its "
     "population."),
    ("new", "Raised on 9 December 2026 by the clean picture failure",
     "Sense on every definition, a label that uses a defined word, a count in a sentence "
     "that also exists as a cell, and the split between the workbook worker and the "
     "second agent."),
]


# --------------------------------------------------------------------------- helpers

def read_rules(path: Path) -> list[dict[str, str]]:
    """Parse the rule tables: id, rule, source, enforced, and the section they sit in."""
    rows: list[dict[str, str]] = []
    section = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        if not re.match(r"^\|\s*[WP]\d\d\s*\|", line):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 4:
            raise ValueError(f"a rule row does not have four cells: {line!r}")
        rows.append({"id": cells[0], "rule": cells[1], "source": cells[2],
                     "enforced": cells[3], "section": section})
    return rows


def status_of(enforced: str) -> str:
    if "CHECK" in enforced:
        return "enforced by the checker"
    if "VERIFY" in enforced:
        return "enforced by the workbook verifier"
    return "review only"


def source_tokens(source: str) -> list[str]:
    """Split a Source cell into canonical document keys, longest pattern first."""
    text = source.lower()
    keys: list[str] = []
    for pattern, _title, _holds in SOURCE_DOCS:
        if pattern == "new":
            if "new" in text and "2026-12-09" in text:
                keys.append("new")
            continue
        if pattern in text:
            keys.append(pattern)
    return keys


#: Short label for each source document, as the rules file names it.
SOURCE_SHORT: dict[str, str] = {
    "agents": "AGENTS.md",
    "2026-11-26": "2026-11-26 decision",
    "2026-11-05": "2026-11-05 decision",
    "2026-12-07": "2026-12-07 decision",
    "xlsx": "xlsx skill",
    "user": "user rule",
    "new": "new, 2026-12-09",
}


def doc_title(key: str) -> str:
    return next(title for pattern, title, _ in SOURCE_DOCS if pattern == key)


def doc_holds(key: str) -> str:
    return next(holds for pattern, _title, holds in SOURCE_DOCS if pattern == key)


def set_widths(ws, widths: dict[str, float]) -> None:
    for letter, width in widths.items():
        ws.column_dimensions[letter].width = width


def fit_height(ws, row: int, widths: dict[str, float], first_col: int = 1,
               last_col: int | None = None) -> None:
    """Set a row's height from its longest wrapped cell, so nothing is clipped."""
    last_col = last_col or len(widths)
    lines = 1
    for offset, letter in enumerate(list(widths)[first_col - 1:last_col]):
        value = ws.cell(row=row, column=first_col + offset).value
        if value is None:
            continue
        chars = max(widths[letter] * 1.05, 8)
        lines = max(lines, math.ceil(len(str(value)) / chars))
    ws.row_dimensions[row].height = max(15.0, 13.0 * lines + 4.0)


def put_title(ws, text: str, last_col: int) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    cell = ws.cell(row=1, column=1, value=text)
    cell.font = TITLE_FONT
    cell.fill = TITLE_FILL
    cell.alignment = Alignment(vertical="center", indent=1)
    ws.row_dimensions[1].height = 29.0
    for col in range(1, last_col + 1):
        ws.cell(row=1, column=col).fill = TITLE_FILL


def put_lead(ws, text: str, last_col: int, widths: dict[str, float]) -> None:
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
    cell = ws.cell(row=2, column=1, value=text)
    cell.font = LEAD_FONT
    cell.alignment = TOP_WRAP
    total = sum(widths[get_column_letter(c)] for c in range(1, last_col + 1))
    ws.row_dimensions[2].height = max(18.0, 13.0 * math.ceil(len(text) / max(total * 1.02, 20)) + 6)


def put_section(ws, row: int, text: str, last_col: int) -> None:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = SECTION
    cell.alignment = Alignment(vertical="center", indent=1)
    for col in range(1, last_col + 1):
        ws.cell(row=row, column=col).fill = SECTION_FILL
    ws.row_dimensions[row].height = 20.0


def put_header(ws, row: int, values: list[str], widths: dict[str, float]) -> None:
    for index, value in enumerate(values, start=1):
        cell = ws.cell(row=row, column=index, value=value)
        cell.font = HEAD_FONT
        cell.fill = HEAD_FILL
        cell.alignment = WRAP
        cell.border = BOX
    fit_height(ws, row, widths, last_col=len(values))


def put_row(ws, row: int, values: list, widths: dict[str, float], *,
            band: bool = False, bold_cols: tuple[int, ...] = (),
            numeric_cols: tuple[int, ...] = ()) -> None:
    for index, value in enumerate(values, start=1):
        cell = ws.cell(row=row, column=index, value=value)
        cell.font = BOLD if index in bold_cols else BODY
        cell.border = BOX
        if index in numeric_cols:
            cell.number_format = "#,##0"
            cell.alignment = RIGHT
        else:
            cell.alignment = TOP_WRAP if index > 1 else WRAP
        if band:
            cell.fill = PALE_FILL
    fit_height(ws, row, widths, last_col=len(values))


def put_note(ws, row: int, text: str, last_col: int, widths: dict[str, float]) -> None:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = NOTE
    cell.alignment = TOP_WRAP
    total = sum(widths[get_column_letter(c)] for c in range(1, last_col + 1))
    ws.row_dimensions[row].height = max(15.0, 12.5 * math.ceil(len(text) / max(total, 20)) + 6)


def setup_sheet(ws, last_col: int, freeze: str | None = None, *,
                one_page: bool = False, title_rows: str | None = None) -> None:
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1 if one_page else 0
    ws.print_area = f"A1:{get_column_letter(last_col)}{ws.max_row}"
    if title_rows:
        ws.print_title_rows = title_rows
    if freeze:
        ws.freeze_panes = freeze


# --------------------------------------------------------------------------- sheets

def build_rules(wb: Workbook, rules: list[dict[str, str]]) -> int:
    ws = wb.create_sheet("Rules")
    widths = {"A": 9, "B": 60, "C": 54, "D": 25, "E": 24, "F": 29}
    set_widths(ws, widths)
    put_title(ws, "The workbook rules, one per row", 6)
    put_lead(ws, "Every rule this project holds for a reader-facing workbook, with the "
                 "document it comes from and the way it is checked.", 6, widths)
    put_header(ws, 4, ["Rule ID", "Rule", "Why", "Source", "Enforced by", "Status"], widths)
    missing = [rule["id"] for rule in rules if rule["id"] not in WHY]
    if missing:
        raise SystemExit(f"no reason written for these rule ids: {missing}. Add one to WHY.")
    row = 5
    for index, rule in enumerate(rules):
        put_row(ws, row, [rule["id"], rule["rule"], WHY[rule["id"]], rule["source"],
                          rule["enforced"], status_of(rule["enforced"])],
                widths, band=index % 2 == 1, bold_cols=(1,))
        row += 1
    ws.auto_filter.ref = f"A4:F{row - 1}"
    setup_sheet(ws, 6, freeze="A5", title_rows="1:4")
    return row - 1


def build_vocabulary(wb: Workbook) -> int:
    ws = wb.create_sheet("Vocabulary")
    widths = {"A": 30, "B": 12, "C": 96}
    set_widths(ws, widths)
    put_title(ws, "Every word the rules use, with its sense and its meaning", 3)
    put_lead(ws, "The terms a reader of this book meets, each with the kind of quantity it "
                 "names and one sentence saying what it means.", 3, widths)
    put_header(ws, 4, ["Term", "Sense", "Meaning"], widths)
    row = 5
    terms = [(term, sense, meaning) for term, sense, meaning in definition_rows()]
    terms += EXTRA_TERMS
    for index, (term, sense, meaning) in enumerate(terms):
        if sense not in SENSES:
            raise ValueError(f"{term} has an unknown sense: {sense}")
        put_row(ws, row, [term, sense, meaning], widths, band=index % 2 == 1,
                bold_cols=(1,))
        row += 1
    setup_sheet(ws, 3, freeze="A5", title_rows="1:4")
    return row - 1


def build_failure(wb: Workbook) -> int:
    ws = wb.create_sheet("What went wrong")
    widths = {"A": 40, "B": 15, "C": 17, "D": 24, "E": 56}
    set_widths(ws, widths)
    put_title(ws, "The clean picture row: what went wrong and what changed", 5)
    put_lead(ws, "The lens rule on the 1,356 test pictures, the same pictures in both runs. "
                 "One row used a word the book never defined, and a count a reader needed "
                 "was not on the sheet.", 5, widths)

    put_section(ws, 4, "The row that used an undefined word", 5)
    put_header(ws, 5, ["Row label as delivered", "Baseline count", "Augmented count",
                       "The word at fault", "What went wrong"], widths)
    put_row(ws, 6, ["TA: clean pictures accepted", 990, 1009, "clean",
                    "Clean was not defined. The sheet defined Clear picture as a picture "
                    "with no tag at all, which is a different set, so the row could not be "
                    "read."], widths, numeric_cols=(2, 3))
    put_row(ws, 7, ["FR: clean pictures wrongly failed", 31, 12, "clean",
                    "The same word in the second row. The checker failed both rows on it, "
                    "twice in total."], widths, band=True, numeric_cols=(2, 3))

    put_section(ws, 9, "The count that was missing", 5)
    put_header(ws, 10, ["Quantity", "Count", "Run", "Where it belongs",
                        "Why it was needed"], widths)
    put_row(ws, 11, ["Clean test pictures", 1021, "Both runs",
                     "On the picture block, beside the failed count.",
                     "The failed count was printed and the clean count was not, so a reader "
                     "had to subtract to reach it."], widths, numeric_cols=(2,))

    put_section(ws, 13, "The arithmetic, baseline run: failed plus clean is the test set", 5)
    put_header(ws, 14, ["Quantity", "Count", "Comes from", "Adds up",
                        "Note"], widths)
    put_row(ws, 15, ["Failed test pictures", 335, "The picture block", "",
                     "The lens rule fails a picture that carries No Lens or Multiple Lens."],
            widths, numeric_cols=(2,))
    put_row(ws, 16, ["Clean test pictures", 1021, "The added row", "",
                     "Neither fail tag. It may carry other tags, and every one of these does."],
            widths, band=True, numeric_cols=(2,))
    put_row(ws, 17, ["Test pictures", 1356, "The test split", "",
                     "The population both parts come from."], widths, numeric_cols=(2,))
    put_row(ws, 18, ["Failed plus clean", 1356, "335 plus 1,021", "Yes",
                     "The two parts add to the test pictures, which is what a reader needs "
                     "to see."], widths, band=True, bold_cols=(4,), numeric_cols=(2,))

    put_section(ws, 20, "The corrected rows, same counts", 5)
    put_header(ws, 21, ["Row label after the correction", "Baseline count",
                        "Augmented count", "What changed", "What stayed the same"], widths)
    put_row(ws, 22, ["Clean pictures", 1021, 1021,
                     "New row, the complement of the failed count.",
                     "The count itself, which both runs share."], widths, numeric_cols=(2, 3))
    put_row(ws, 23, ["TA: clean pictures accepted", 990, 1009,
                     "Clean picture is now defined with the lens meaning, so the label uses "
                     "a word the book carries.",
                     "Both counts, unchanged."], widths, band=True, numeric_cols=(2, 3))
    put_row(ws, 24, ["FR: clean pictures wrongly failed", 31, 12,
                     "The same definition now covers this label.",
                     "Both counts, unchanged."], widths, numeric_cols=(2, 3))

    put_note(ws, 26, "The counts did not move. What changed is the word, now defined, and "
                     "the missing row, now printed. The file the reader holds was not "
                     "overwritten; the correction is a new file.", 5, widths)
    setup_sheet(ws, 5, one_page=True)
    return 27


def build_how(wb: Workbook) -> int:
    ws = wb.create_sheet("How to check")
    widths = {"A": 30, "B": 34, "C": 62, "D": 18}
    set_widths(ws, widths)
    put_title(ws, "How a workbook is checked before it is sent", 4)
    put_lead(ws, "The command that tests a built workbook against the rules, the two people "
                 "who build and verify it, and the check counts the handoff quotes.", 4, widths)

    put_section(ws, 4, "The command, before any workbook leaves the team", 4)
    ws.merge_cells(start_row=5, start_column=1, end_row=5, end_column=4)
    cmd = ("uv run python tools/check_workbook.py path/to/workbook.xlsx\n"
           'uv run python tools/check_workbook.py path/to/workbook.xlsx --definitions "Vocabulary"')
    cell = ws.cell(row=5, column=1, value=cmd)
    cell.font = MONO
    cell.alignment = TOP_WRAP
    cell.fill = PALE_FILL
    cell.border = BOX
    ws.row_dimensions[5].height = 34.0
    put_note(ws, 6, "It exits 0 when every check passes and 1 otherwise, and it prints how "
                    "many checks it ran so the handoff can quote the count.", 4, widths)

    put_section(ws, 8, "Who builds and who verifies", 4)
    put_header(ws, 9, ["Step", "Who does it", "What happens", "Rules"], widths)
    put_row(ws, 10, ["Build", "A workbook worker using the xlsx skill",
                     "Builds the book from a written spec that names the population and the "
                     "source of every number. A correction is a rebuild, never a hand edit.",
                     "P01, P03, P06"], widths)
    put_row(ws, 11, ["Verify", "A second agent, the workbook verifier",
                     "Recomputes every number from the saved artifacts and fails on any "
                     "disagreement. The check is proved to fail on a tampered copy.",
                     "P02, P04"], widths, band=True)
    put_row(ws, 12, ["Report", "The handoff",
                     "Quotes the checker's and the verifier's check counts and failures, so "
                     "the next reader knows how much was tested.",
                     "P05"], widths)

    put_section(ws, 14, "The check counts quoted in the handoff", 4)
    put_header(ws, 15, ["Check", "Book", "Checks run", "Failures"], widths)
    put_row(ws, 16, ["Workbook verifier", "The lens tag results book, earlier delivery",
                     1036, 0], widths, numeric_cols=(3, 4))
    put_row(ws, 17, ["Hygiene checker", "The lens tag results book, earlier delivery",
                     1862, 0], widths, band=True, numeric_cols=(3, 4))
    put_row(ws, 18, ["Workbook verifier", "The same book with the clean picture row corrected",
                     1042, 0], widths, numeric_cols=(3, 4))
    put_note(ws, 20, "The corrected book passed 1,042 checks with no failure. The checker's "
                     "label scan fails a book that uses the word clean without a definition, "
                     "and the count check fails a book that prints a number in a sentence and "
                     "holds it in no cell. The corrected book still failed 20 older spots of "
                     "the second kind, each to be given a cell or dropped in the next build.",
             4, widths)
    setup_sheet(ws, 4, one_page=True)
    return 21


def build_sources(wb: Workbook, rules: list[dict[str, str]]) -> int:
    ws = wb.create_sheet("Sources")
    widths = {"A": 30, "B": 20, "C": 42, "D": 24, "E": 62}
    set_widths(ws, widths)
    put_title(ws, "Where each rule comes from", 5)
    put_lead(ws, "Each group of rules against the documents it is drawn from, with the rule "
                 "ids that cite each document.", 5, widths)
    put_header(ws, 4, ["Rule group", "Rule IDs", "Source document",
                       "As the rules file names it", "What it supplies"], widths)
    row = 5
    band = False
    for section in dict.fromkeys(rule["section"] for rule in rules):
        group = [rule for rule in rules if rule["section"] == section]
        by_doc: dict[str, list[str]] = {}
        for rule in group:
            for key in source_tokens(rule["source"]):
                by_doc.setdefault(key, []).append(rule["id"])
        for key, ids in by_doc.items():
            put_row(ws, row, [section, ", ".join(ids), doc_title(key),
                              SOURCE_SHORT[key], doc_holds(key)],
                    widths, band=band, bold_cols=(1,))
            row += 1
            band = not band
    put_note(ws, row + 1, "The rule text and the source names above are read from the rules "
                          "document at build time. A rule change is a rebuild, and the "
                          "grouping follows the document's own sections.", 5, widths)
    setup_sheet(ws, 5, one_page=True, title_rows="1:4")
    return row - 1


# --------------------------------------------------------------------------- checks

def check(wb: Workbook, rules: list[dict[str, str]]) -> None:
    """Guards that hold without the workbook checker, because this is a reference book."""
    ids = [rule["id"] for rule in rules]
    expected = [f"W{n:02d}" for n in range(1, 33)] + [f"P{n:02d}" for n in range(1, 7)]
    if ids != expected:
        raise SystemExit(f"rule ids are not the expected set in order: {ids}")

    if wb.properties.creator != "Pranay" or wb.properties.lastModifiedBy != "Pranay":
        raise SystemExit("author is not Pranay")

    for ws in wb.worksheets:
        if ws.max_column > 12:
            raise SystemExit(f"{ws.title} is {ws.max_column} columns wide")
        if ws["A1"].value is None or ws["A2"].value is None:
            raise SystemExit(f"{ws.title} has no title or no lead line")
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and "\u2014" in cell.value:
                    raise SystemExit(f"em dash in {ws.title}!{cell.coordinate}")

    failure = wb["What went wrong"]
    numbers = {cell.value for row in failure.iter_rows() for cell in row
               if isinstance(cell.value, (int, float))}
    for required in (335, 1021, 1356, 990, 1009, 31, 12):
        if required not in numbers:
            raise SystemExit(f"the failure sheet has no numeric cell for {required}")

    vocab = wb["Vocabulary"]
    senses = {vocab.cell(row=r, column=2).value for r in range(5, vocab.max_row + 1)}
    if not senses <= set(SENSES):
        raise SystemExit(f"unknown sense on the vocabulary sheet: {senses - set(SENSES)}")

    sources = wb["Sources"]
    mapped: list[str] = []
    for row in sources.iter_rows(min_row=5, values_only=True):
        if row[1] and not str(row[0]).startswith("The rule text"):
            mapped += [part.strip() for part in str(row[1]).split(",") if part.strip()]
    missing = [rule_id for rule_id in ids if rule_id not in mapped]
    if missing:
        raise SystemExit(f"the sources sheet does not map these rules: {missing}")


def main() -> None:
    rules = read_rules(RULES_MD)
    wb = Workbook()
    wb.remove(wb.active)
    build_rules(wb, rules)
    build_vocabulary(wb)
    build_failure(wb)
    build_how(wb)
    build_sources(wb, rules)

    wb.properties.creator = "Pranay"
    wb.properties.lastModifiedBy = "Pranay"
    wb.properties.title = "FMD workbook rules"
    wb.properties.subject = "The project's rules for a reader-facing workbook"

    check(wb, rules)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)

    reloaded = __import__("openpyxl").load_workbook(OUT)
    print(OUT.resolve())
    for ws in reloaded.worksheets:
        print(f"{ws.title}: {ws.max_row} rows, {ws.max_column} columns")


if __name__ == "__main__":
    main()
