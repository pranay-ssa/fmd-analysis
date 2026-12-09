"""Check a reader-facing workbook against the project's presentation rules.

    uv run python tools/check_workbook.py path/to/workbook.xlsx
    uv run python tools/check_workbook.py path/to/workbook.xlsx --definitions "Definitions"

Run this before any workbook leaves the team. It checks the rules that have cost a
review round before, so they are caught here instead of in a message from the lead:

  1. every sheet opens with a title and one plain line saying what it shows
  2. no sheet is wider than twelve columns
  3. a header uses the standard term, never a plain substitute (see BANNED_HEADERS)
  4. every standard term used as a header is defined on the definitions sheet
  5. no internal path, run id, file extension or em dash in any cell
  6. no role attribution ("the lead said", "the client wants", "our side")

Exit code is 0 when everything passes, 1 otherwise. The count of checks is printed
so a handoff can quote it the way it quotes a test count.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]

#: Plain substitutes that must not appear as a header. The standard term is the
#: value on the right; see docs/reference/workbook_vocabulary.md.
BANNED_HEADERS: dict[str, str] = {
    "missed": "False negatives (FN)",
    "misses": "False negatives (FN)",
    "false marks": "False positives (FP)",
    "false mark": "False positives (FP)",
    "pictures carrying the tag": "Support",
    "pictures carrying": "Support",
    "pictures marked": "Predicted positives",
    "pictures marked by the model": "Predicted positives",
    "ranking quality": "AUPRC or AUROC",
    "average precision": "AUPRC",
    "carried": "Support",
    "marked": "Predicted positives",
}

HYGIENE = {
    "internal path": re.compile(r"(/home/|/data/|/mnt/|[A-Za-z]:\\\\|[A-Za-z]:\\)"),
    "file extension": re.compile(r"\.(csv|npz|npy|json|xlsx|py|log)\b", re.IGNORECASE),
    "run identifier": re.compile(r"\b20\d{6}\b"),
    "em dash": re.compile("\u2014"),
    "role attribution": re.compile(r"\b(the lead said|the client wants|our side|the team observed|"
                                   r"the analyst)\b", re.IGNORECASE),
}


def base_term(header: str) -> str:
    """Strip a unit suffix so a header maps to its definitions entry."""
    return re.sub(r"\s*\((percent|%)\)\s*$", "", header.strip(), flags=re.IGNORECASE)


#: A count written in a sentence: 335, 1,021, 9,636. A rate (97.0 percent) is not a
#: count and is skipped by the lookahead.
COUNT_RE = re.compile(r"(?<![\d.])(\d{1,3}(?:,\d{3})+|\d{3,})(?![\d.,]*\s*(?:%|percent))")
WORD_RE = re.compile(r"[a-z][a-z\-]{2,}")

#: Words that carry the label's grammar rather than its meaning. A content word not
#: here must appear on the definitions sheet, so a term like "clean" cannot be used
#: and left undefined. Nothing that carries a quantity's meaning belongs here.
STOPWORDS = set("""
the and for with from that this these those are was were will would can could should may
might must does did done has have had being been they their there here about after before
during while because however therefore all any each every other more most less least same
only not yes one two three four five six seven eight nine ten eleven twelve first second
third last next new old given chosen used using use uses per into over under between within
across above below then than also both either neither if but so such when where which who
what how why up down out off on in at to by as is it its he she we you they do get got
make makes made take takes taken see seen say says said call called name named number
numbers total totals row rows table tables sheet sheets book books value values picture
pictures image images test train training validation model models run runs baseline
augmented tag tags class classes true false positive positives negative negatives
predicted prediction predictions actual actually fail fails failed failing pass passes
passed accept accepts accepted reject rejected wrongly correctly correct incorrect missed
miss misses rate rates percent share shares count counts macro micro average mean
""".split())


def numeric_cells(ws) -> set[int]:
    """Every whole number held in a cell of this sheet."""
    out: set[int] = set()
    for row in ws.iter_rows():
        for cell in row:
            value = cell.value
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                out.add(int(round(float(value))))
    return out


def text_counts(ws) -> list[tuple[str, str]]:
    """Counts written into sentences, with the cell coordinate, dates and ids skipped."""
    found: list[tuple[str, str]] = []
    for row in ws.iter_rows():
        for cell in row:
            if not isinstance(cell.value, str):
                continue
            text = cell.value
            if re.search(r"\b\d{4}-\d{2}-\d{2}\b|\b20\d{6}\b", text):
                continue
            for match in COUNT_RE.finditer(text):
                found.append((cell.coordinate, match.group(1)))
    return found


def label_texts(ws) -> list[str]:
    """Strings a reader meets as labels: table headers and row labels with values beside."""
    labels = [text for _row, _col, text in header_cells(ws)]
    for row in range(1, ws.max_row + 1):
        value = ws.cell(row=row, column=1).value
        if not isinstance(value, str) or not value.strip():
            continue
        beside = [ws.cell(row=row, column=col).value for col in (2, 3, 4)]
        if any(isinstance(v, (int, float)) and not isinstance(v, bool) for v in beside):
            labels.append(value)
    return labels


def definitions_text(defs) -> str:
    """Every word printed on the definitions sheet, term and meaning alike."""
    parts = []
    for row in defs.iter_rows():
        for cell in row:
            if isinstance(cell.value, str):
                parts.append(cell.value.lower())
    return " ".join(parts)


def definitions_sheet(wb, wanted: str | None):
    if wanted:
        return wb[wanted] if wanted in wb.sheetnames else None
    for name in wb.sheetnames:
        lowered = name.lower()
        if "definition" in lowered or "terms" in lowered:
            return wb[name]
    return None


def header_cells(ws) -> list[tuple[int, int, str]]:
    """Cells that sit at the top of a table: a string with values beneath it.

    A header is taken to be a cell in a row holding at least three non-empty
    strings, where the row below holds at least three non-empty cells. That
    skips title bars, notes and single-label rows.
    """
    found = []
    for row in range(1, min(ws.max_row, 60) + 1):
        texts = [(col, str(ws.cell(row=row, column=col).value).strip())
                 for col in range(1, min(ws.max_column, 30) + 1)
                 if isinstance(ws.cell(row=row, column=col).value, str)]
        if len(texts) < 3 or row == ws.max_row:
            continue
        below = sum(1 for col in range(1, min(ws.max_column, 30) + 1)
                    if ws.cell(row=row + 1, column=col).value is not None)
        if below < 3:
            continue
        for col, text in texts:
            if len(text) <= 48:
                found.append((row, col, text))
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--definitions", help="name of the definitions sheet, if not auto-detected")
    parser.add_argument("--max-columns", type=int, default=12)
    args = parser.parse_args()

    checks = 0
    failures: list[str] = []

    def check(ok: bool, message: str) -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(message)

    if not args.workbook.is_file():
        print(f"workbook not found: {args.workbook}")
        return 1

    wb = load_workbook(args.workbook, data_only=True)
    check(True, "")  # workbook opens

    # 1. title and one-line description on every sheet
    for ws in wb.worksheets:
        check(bool(ws.cell(row=1, column=1).value), f"{ws.title}: no title in A1")
        description = str(ws.cell(row=2, column=1).value or "")
        check(len(description) > 40, f"{ws.title}: second line is not a description")

    # 2. width
    for ws in wb.worksheets:
        check(ws.max_column <= args.max_columns,
              f"{ws.title}: {ws.max_column} columns, limit {args.max_columns}")

    # 3. banned header substitutes
    for ws in wb.worksheets:
        for row, col, text in header_cells(ws):
            key = text.strip().lower().rstrip(":")
            if key in BANNED_HEADERS:
                failures.append(f"{ws.title}!R{row}C{col}: header {text!r} should be "
                                f"{BANNED_HEADERS[key]!r}")
            checks += 1

    # 4. every standard term used as a header is defined
    defs = definitions_sheet(wb, args.definitions)
    check(defs is not None, "no definitions sheet found (expected one named Definitions or "
                            "containing 'terms')")
    if defs is not None:
        defined = {str(defs.cell(row=r, column=1).value or "").strip().lower()
                   for r in range(1, defs.max_row + 1)}
        used = {base_term(text).lower() for ws in wb.worksheets if ws is not defs
                for _row, _col, text in header_cells(ws)}
        # Only the vocabulary terms are required; experiment-specific labels such as
        # "Train" or "Share of the test pictures" are allowed without an entry.
        vocabulary = {"support", "predicted positives", "false negatives", "false positives",
                      "true positives", "true negatives", "precision", "recall", "f1",
                      "threshold", "auprc", "auroc", "exact match", "macro average",
                      "difference", "tag"}
        for term in sorted(used & vocabulary):
            check(term in defined or any(entry.startswith(term) for entry in defined),
                  f"header {term!r} has no entry on the definitions sheet")

        # 4c. every content word in a header or row label is on the definitions sheet
        defined_words = set(WORD_RE.findall(definitions_text(defs)))
        for ws in wb.worksheets:
            if ws is defs:
                continue
            for label in label_texts(ws):
                for word in sorted(set(WORD_RE.findall(label.lower()))):
                    if word in STOPWORDS:
                        continue
                    check(word in defined_words,
                          f"{ws.title}: label {label[:48]!r} uses {word!r}, which the "
                          "definitions sheet does not carry")

    # 4b. a count named in a sentence must exist as a cell somewhere in the book
    all_cells: set[int] = set()
    for ws in wb.worksheets:
        all_cells |= numeric_cells(ws)
    for ws in wb.worksheets:
        for coord, raw in text_counts(ws):
            value = int(raw.replace(",", ""))
            check(value in all_cells,
                  f"{ws.title}!{coord}: the number {raw} is named but no cell holds it")

    # 5 and 6. hygiene in every cell
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if not isinstance(cell.value, str):
                    continue
                for label, pattern in HYGIENE.items():
                    checks += 1
                    if pattern.search(cell.value):
                        failures.append(f"{ws.title}!{cell.coordinate}: {label} in "
                                        f"{cell.value[:70]!r}")

    print(f"workbook: {args.workbook.name}")
    print(f"sheets: {', '.join(wb.sheetnames)}")
    print(f"checks: {checks}, failures: {len(failures)}")
    for failure in failures[:40]:
        print("  FAIL " + failure)
    if len(failures) > 40:
        print(f"  ... and {len(failures) - 40} more")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
