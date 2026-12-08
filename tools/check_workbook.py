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
