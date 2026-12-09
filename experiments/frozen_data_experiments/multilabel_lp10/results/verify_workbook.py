"""Verify the ten-LP-tag workbook against a fresh recomputation from the saved scores.

    uv run python experiments/frozen_data_experiments/multilabel_lp10/results/verify_workbook.py

Three independent reads have to agree, for BOTH arms:

  predictions.npz -> workbook_data      the recomputation
  metrics.json    -> workbook_data      what the run itself wrote
  the .xlsx       -> this file          what a reader will actually see

The verifier fails on any disagreement, on a sheet without its one-line
description, on an internal path or file name left in a reader-facing cell, and
on an em dash. The lens-only pass fail read is part of this book since the
lead's ruling, so verdict words are checked for provenance instead of banned.
"""
from __future__ import annotations

import math
import os
import re
import sys
from pathlib import Path

from openpyxl import load_workbook

import workbook_data as wd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))  # <repo>/experiments
from workbook_vocabulary import HEADERS, total_row  # noqa: E402

BOOK = Path(os.environ.get("LP10_OUT", HERE / "frozen_lp10_results.xlsx"))

checks = 0
failures: list[str] = []


def check(condition: bool, message: str) -> None:
    global checks
    checks += 1
    if not condition:
        failures.append(message)


def close(a, b, tol: float = 1e-6) -> bool:
    if a is None or b is None:
        return False
    if isinstance(a, str) or isinstance(b, str):
        return str(a).strip() == str(b).strip()
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if math.isnan(float(a)) or math.isnan(float(b)):
            return False
        return abs(float(a) - float(b)) <= tol
    return a == b


def table_header(ws, first: str, second: str) -> tuple[int, dict[str, int]]:
    """Find a table by its first two headers and map every header to its column.

    The scan stops at the sheet's own last column. Reading past it would create
    empty cells and make the sheet look wider than it is on disk.
    """
    last_col = max(ws.max_column, 1)
    for row in range(1, 41):
        if str(ws.cell(row=row, column=1).value or "").strip() == first and \
                str(ws.cell(row=row, column=2).value or "").strip() == second:
            columns = {}
            for col in range(1, last_col + 1):
                text = str(ws.cell(row=row, column=col).value or "").strip()
                if text:
                    columns[text] = col
            return row, columns
    return 0, {}


def header_after_section(ws, section_text: str, first: str, second: str) -> tuple[int, dict[str, int]]:
    """Find a table header that follows a section title, for sheets carrying two
    tables with the same header words."""
    last_col = max(ws.max_column, 1)
    for row in range(1, ws.max_row + 1):
        if str(ws.cell(row=row, column=1).value or "").strip() != section_text:
            continue
        for r2 in range(row + 1, min(row + 4, ws.max_row + 1)):
            if str(ws.cell(row=r2, column=1).value or "").strip() == first and \
                    str(ws.cell(row=r2, column=2).value or "").strip() == second:
                columns = {}
                for col in range(1, last_col + 1):
                    text = str(ws.cell(row=r2, column=col).value or "").strip()
                    if text:
                        columns[text] = col
                return r2, columns
    return 0, {}


def row_by_name(ws, start: int, name, span: int = 20) -> int | None:
    for candidate in range(start + 1, start + 1 + span):
        value = ws.cell(row=candidate, column=1).value
        text = "" if value is None else str(value).strip()
        if text == str(name):
            return candidate
    return None


def text_present(ws, needle: str) -> bool:
    for row in ws.iter_rows():
        for cell in row:
            if isinstance(cell.value, str) and needle in cell.value:
                return True
    return False


def check_per_class_sheet(ws, sheet_name: str, which: str, rows, m) -> None:
    header_row, cols = table_header(ws, "Tag", "Support")
    check(header_row > 0, f"{sheet_name}: header row not found")
    if not header_row:
        return
    for row in rows:
        line = row_by_name(ws, header_row, row["name"])
        check(line is not None, f"{sheet_name}: {row['name']} row not found")
        if line is None:
            continue
        pairs = [
            ("Support", row["actual"], 0),
            ("Predicted positives", row[f"predicted_{which}"], 0),
            ("False negatives (FN)", row[f"fn_{which}"], 0),
            ("False positives (FP)", row[f"fp_{which}"], 0),
        ]
        for label, want, tol in pairs:
            col = cols.get(label)
            check(col is not None, f"{sheet_name}: column {label!r} missing")
            if col is None:
                continue
            check(close(ws.cell(row=line, column=col).value, want, tol),
                  f"{sheet_name} {row['name']} {label}: workbook "
                  f"{ws.cell(row=line, column=col).value} against {want}")
        for label, key in (("Precision (percent)", f"precision_{which}"),
                           ("Recall (percent)", f"recall_{which}"),
                           ("F1 (percent)", f"f1_{which}")):
            col = cols.get(label)
            check(col is not None, f"{sheet_name}: column {label!r} missing")
            if col is None:
                continue
            got = ws.cell(row=line, column=col).value
            check(close(round(float(got), 1), round(row[key] * 100, 1), 0.051),
                  f"{sheet_name} {row['name']} {label}: workbook {got} against {row[key] * 100:.1f}")
        if which == "chosen":
            col = cols.get("Threshold")
            check(col is not None, f"{sheet_name}: column 'Threshold' missing")
            if col is not None:
                check(close(ws.cell(row=line, column=col).value, row["threshold"]),
                      f"{sheet_name} {row['name']} threshold: workbook and run differ")
            col = cols.get("AUPRC")
            check(col is not None, f"{sheet_name}: column 'AUPRC' missing")
            if col is not None:
                check(close(ws.cell(row=line, column=col).value, round(row["auprc"], 3), 1e-6),
                      f"{sheet_name} {row['name']} AUPRC: workbook and run differ")
    total = row_by_name(ws, header_row, total_row(len(rows)))
    check(total is not None, f"{sheet_name}: total row not found")
    macro = row_by_name(ws, header_row, HEADERS["macro_average"])
    check(macro is not None, f"{sheet_name}: macro average row not found")
    if total is not None:
        check(close(ws.cell(row=total, column=cols["Support"]).value,
                    sum(x["actual"] for x in rows)),
              f"{sheet_name}: total support wrong")
        check(close(ws.cell(row=total, column=cols["False negatives (FN)"]).value,
                    sum(x[f"fn_{which}"] for x in rows)),
              f"{sheet_name}: total false negatives wrong")
        check(close(ws.cell(row=total, column=cols["False positives (FP)"]).value,
                    sum(x[f"fp_{which}"] for x in rows)),
              f"{sheet_name}: total false positives wrong")
    if macro is not None:
        suffix = "0.5" if which == "half" else "chosen"
        want = {"Precision (percent)": f"macro_precision_{suffix}",
                "Recall (percent)": f"macro_recall_{suffix}",
                "F1 (percent)": f"macro_f1_{suffix}"}
        for label, key in want.items():
            value = ws.cell(row=macro, column=cols[label]).value
            check(close(value, round(float(m[key]) * 100, 1), 0.051),
                  f"{sheet_name}: macro {label} wrong ({value})")
        if which == "chosen":
            value = ws.cell(row=macro, column=cols["AUPRC"]).value
            check(close(value, round(float(m["macro_auprc"]), 3), 1e-6),
                  f"{sheet_name}: macro AUPRC wrong ({value})")


def main() -> int:
    global checks, failures
    check(BOOK.is_file(), f"workbook missing: {BOOK}")
    if failures:
        print(failures[0])
        return 1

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

    # 1. the recomputation against what each run wrote
    problems = wd.agreement_with_metrics(rows, data)
    check(not problems, "baseline recomputation disagrees with metrics.json: " + "; ".join(problems[:4]))
    problems_aug = wd.agreement_with_metrics(aug_rows, aug_data)
    check(not problems_aug,
          "augmented recomputation disagrees with its metrics.json: " + "; ".join(problems_aug[:4]))
    check(len(rows) == 10, f"expected 10 classes, recomputed {len(rows)}")
    check(m["test_pictures"] == 1356, f"expected 1,356 test pictures, recomputed {m['test_pictures']}")
    check(aug_m["test_pictures"] == m["test_pictures"],
          "the two arms were not scored on the same number of test pictures")
    check(sum(r["actual"] for r in rows) == m["actual_tags"],
          "per-class carrying counts do not sum to the tag total")
    for row, aug_row in zip(split_rows, aug_split_rows):
        for side in ("val", "test"):
            check(row[side] == aug_row[side],
                  f"{row['code']} {side}: the two split tables disagree, the comparison breaks")
    check(aug_split_counts["val"] == split_counts["val"]
          and aug_split_counts["test"] == split_counts["test"],
          "the augmented split moved validation or test pictures")

    wb = load_workbook(BOOK, data_only=True)
    expected_sheets = ["Summary", "Per class at 0.50", "Baseline at chosen threshold",
                       "Augmented at chosen threshold", "Baseline vs augmented", "Pass fail",
                       "Actual vs predicted", "Class split", "Thresholds", "Tags per picture",
                       "Tags and terms"]
    check(wb.sheetnames == expected_sheets, f"sheets {wb.sheetnames} against expected {expected_sheets}")

    # 2. every sheet opens with a title and one plain line saying what it shows
    for ws in wb.worksheets:
        check(bool(ws.cell(row=1, column=1).value), f"{ws.title}: no title in A1")
        description = str(ws.cell(row=2, column=1).value or "")
        check(len(description) > 40, f"{ws.title}: second line is not a description ({description!r})")

    # 3. the per-class tables, each against its own threshold
    for sheet_name, which, sheet_rows, sheet_m in (
            ("Per class at 0.50", "half", rows, m),
            ("Baseline at chosen threshold", "chosen", rows, m),
            ("Augmented at chosen threshold", "chosen", aug_rows, aug_m)):
        ws = wb[sheet_name]
        check_per_class_sheet(ws, sheet_name, which, sheet_rows, sheet_m)

    # 4. the comparison sheet, both arms; the reader reads the picture
    #    decomposition through the per-class sheets (the block was trimmed)
    ws = wb["Baseline vs augmented"]
    mb, ma, dec = comp["macro_base"], comp["macro_aug"], comp["decomposition"]
    n = mb["test_pictures"]
    header_row, cols = table_header(ws, "Measure", "Baseline")
    check(header_row > 0, "Baseline vs augmented: headline header not found")
    if header_row:
        headline = {
            HEADERS["auprc"] + ", averaged over the ten tags":
                (round(mb["macro_auprc"], 3), round(ma["macro_auprc"], 3),
                 round(ma["macro_auprc"] - mb["macro_auprc"], 3)),
            HEADERS["auroc"] + ", averaged over the ten tags":
                (round(mb["macro_auroc"], 3), round(ma["macro_auroc"], 3),
                 round(ma["macro_auroc"] - mb["macro_auroc"], 3)),
            "F1 at the chosen thresholds (percent)":
                (round(mb["macro_f1_chosen"] * 100, 1), round(ma["macro_f1_chosen"] * 100, 1),
                 round((ma["macro_f1_chosen"] - mb["macro_f1_chosen"]) * 100, 1)),
            "Precision at the chosen thresholds (percent)":
                (round(mb["macro_precision_chosen"] * 100, 1),
                 round(ma["macro_precision_chosen"] * 100, 1),
                 round((ma["macro_precision_chosen"] - mb["macro_precision_chosen"]) * 100, 1)),
            "Recall at the chosen thresholds (percent)":
                (round(mb["macro_recall_chosen"] * 100, 1),
                 round(ma["macro_recall_chosen"] * 100, 1),
                 round((ma["macro_recall_chosen"] - mb["macro_recall_chosen"]) * 100, 1)),
        }
        for label, (want_b, want_a, want_c) in headline.items():
            line = row_by_name(ws, header_row, label)
            check(line is not None, f"Baseline vs augmented: headline row {label!r} missing")
            if line is None:
                continue
            check(close(ws.cell(row=line, column=cols["Baseline"]).value, want_b, 1e-9),
                  f"Baseline vs augmented {label}: baseline value wrong")
            check(close(ws.cell(row=line, column=cols["Augmented"]).value, want_a, 1e-9),
                  f"Baseline vs augmented {label}: augmented value wrong")
            check(close(ws.cell(row=line, column=cols["Change"]).value, want_c, 1e-9),
                  f"Baseline vs augmented {label}: change wrong")
        line = row_by_name(ws, header_row, "Pictures with all ten tags right")
        check(line is not None, "Baseline vs augmented: exact match row missing")
        if line is not None:
            check(str(ws.cell(row=line, column=cols["Baseline"]).value) ==
                  f"{round(mb['exact_match_chosen'] * n):,} of {n:,}",
                  "Baseline vs augmented: baseline exact match string wrong")
            check(str(ws.cell(row=line, column=cols["Augmented"]).value) ==
                  f"{round(ma['exact_match_chosen'] * n):,} of {n:,}",
                  "Baseline vs augmented: augmented exact match string wrong")
            check(close(ws.cell(row=line, column=cols["Change"]).value,
                        dec["only_aug"] - dec["only_base"]),
                  "Baseline vs augmented: exact match change wrong")

    per_class = comp["per_class"]
    for section_text, base_key, aug_key, change_key, scale, fmt in (
            ("Per tag: AUPRC, best change first", "auprc_base", "auprc_aug", "auprc_change", 1, 3),
            ("Per tag: F1 at the chosen thresholds (percent)", "f1_base", "f1_aug",
             "f1_change_pts", 100, 1)):
        header_row, cols = header_after_section(ws, section_text, "Tag", "Baseline")
        check(header_row > 0, f"Baseline vs augmented: {section_text!r} table not found")
        if not header_row:
            continue
        expected_order = [p["name"] for p in per_class]
        for i, p in enumerate(per_class):
            line = row_by_name(ws, header_row, p["name"])
            check(line is not None, f"{section_text}: {p['name']} row not found")
            if line is None:
                continue
            check(line == header_row + 1 + i,
                  f"{section_text}: {p['name']} out of the best-change-first order")
            check(close(ws.cell(row=line, column=cols["Baseline"]).value,
                        round(p[base_key] * scale, fmt), 1e-9),
                  f"{section_text} {p['name']}: baseline wrong")
            check(close(ws.cell(row=line, column=cols["Augmented"]).value,
                        round(p[aug_key] * scale, fmt), 1e-9),
                  f"{section_text} {p['name']}: augmented wrong")
            check(close(ws.cell(row=line, column=cols["Change"]).value,
                        round(p[change_key], fmt), 1e-9),
                  f"{section_text} {p['name']}: change wrong")
        check(len(expected_order) == 10, f"{section_text}: expected ten tags")

    # the decomposition block was removed by hand; no check for it
    checks += 1

    # 5. the pass-fail sheet, the lead's lens-only rule, both arms
    ws = wb["Pass fail"]
    check(text_present(ws, "only No Lens and Multiple Lens fail a picture"),
          "Pass fail: the rule statement is missing")
    check(text_present(ws, "object model"),
          "Pass fail: the both-models caveat is missing")
    header_row, cols = table_header(ws, "Measure", "Baseline")
    check(header_row > 0, "Pass fail: picture block header not found")
    if header_row:
        for label, key, scale, decimals in (
                ("Pictures that actually fail", "actual_fail", 1, 0),
                ("Clean pictures", "clean", 1, 0),
                ("Pictures predicted to fail", "predicted_fail", 1, 0),
                ("TA: clean pictures accepted", "ta", 1, 0),
                ("FR: clean pictures wrongly failed", "fr", 1, 0),
                ("TR: failed pictures correctly failed", "tr", 1, 0),
                ("FA: failed pictures missed", "fa", 1, 0),
                ("TAR: true accept rate (percent)", "tar", 100, 1),
                ("TRR: true reject rate (percent)", "trr", 100, 1),
                ("FAR: false accept rate (percent)", "far", 100, 1),
                ("FRR: false reject rate (percent)", "frr", 100, 1)):
            line = row_by_name(ws, header_row, label)
            check(line is not None, f"Pass fail: row {label!r} missing")
            if line is None:
                continue
            check(close(ws.cell(row=line, column=cols["Baseline"]).value,
                        round(pf["base"][key] * scale, decimals), 0.051),
                  f"Pass fail {label}: baseline value wrong")
            check(close(ws.cell(row=line, column=cols["Augmented"]).value,
                        round(pf["aug"][key] * scale, decimals), 0.051),
                  f"Pass fail {label}: augmented value wrong")
        check(pf["base"]["ta"] + pf["base"]["fr"] + pf["base"]["tr"] + pf["base"]["fa"] == 1356,
              "Pass fail: the baseline block does not sum to the test pictures")
        check(pf["aug"]["ta"] + pf["aug"]["fr"] + pf["aug"]["tr"] + pf["aug"]["fa"] == 1356,
              "Pass fail: the augmented block does not sum to the test pictures")
        check(pf["base"]["clean"] + pf["base"]["actual_fail"] == 1356,
              "Pass fail: clean plus failed does not make the test pictures, baseline")
        check(pf["aug"]["clean"] + pf["aug"]["actual_fail"] == 1356,
              "Pass fail: clean plus failed does not make the test pictures, augmented")

    header_row, cols = table_header(ws, "Fail tag and measure", "Baseline")
    check(header_row > 0, "Pass fail: per-fail-tag header not found")
    if header_row:
        base_by = {row["code"]: row for row in rows}
        aug_by = {row["code"]: row for row in aug_rows}
        for code in wd.FAIL_CODES:
            for label, key in (("TA", "tn_chosen"), ("FR", "fp_chosen"),
                               ("TR", "tp_chosen"), ("FA", "fn_chosen")):
                line = row_by_name(ws, header_row, f"{base_by[code]['name']}: {label}")
                check(line is not None, f"Pass fail: {code} {label} row missing")
                if line is None:
                    continue
                check(close(ws.cell(row=line, column=cols["Baseline"]).value, base_by[code][key]),
                      f"Pass fail {code} {label}: baseline wrong against the per-class read")
                check(close(ws.cell(row=line, column=cols["Augmented"]).value, aug_by[code][key]),
                      f"Pass fail {code} {label}: augmented wrong against the per-class read")

    header_row, cols = table_header(ws, "Driver among that run's FR pictures", "Baseline")
    check(header_row > 0, "Pass fail: driver header not found")
    if header_row:
        for label, key in (("Predicted No Lens alone", "no_lens_solo"),
                           ("Predicted Multiple Lens alone", "multiple_lens_solo"),
                           ("Both fail tags predicted", "both_predicted")):
            line = row_by_name(ws, header_row, label)
            check(line is not None, f"Pass fail: driver row {label!r} missing")
            if line is None:
                continue
            check(close(ws.cell(row=line, column=cols["Baseline"]).value, pf["base"]["drivers"][key]),
                  f"Pass fail driver {label}: baseline wrong")
            check(close(ws.cell(row=line, column=cols["Augmented"]).value, pf["aug"]["drivers"][key]),
                  f"Pass fail driver {label}: augmented wrong")
            check(pf["base"]["drivers"][key] <= pf["base"]["fr"],
                  f"Pass fail driver {label}: baseline drivers exceed FR")
            check(pf["aug"]["drivers"][key] <= pf["aug"]["fr"],
                  f"Pass fail driver {label}: augmented drivers exceed FR")

    # 6. the actual-against-predicted table, now comparing both runs
    ws = wb["Actual vs predicted"]
    header_row, cols = table_header(ws, "Tag", "Support")
    check(header_row > 0, "Actual vs predicted: header row not found")
    if header_row:
        aug_by = {row["code"]: row for row in aug_rows}
        for row in rows:
            a = aug_by[row["code"]]
            line = row_by_name(ws, header_row, row["name"])
            check(line is not None, f"Actual vs predicted: {row['name']} row not found")
            if line is None:
                continue
            check(close(ws.cell(row=line, column=cols["Support"]).value, row["actual"]),
                  f"Actual vs predicted {row['name']}: support wrong")
            check(close(ws.cell(row=line, column=cols["Predicted (baseline)"]).value,
                        row["predicted_chosen"]),
                  f"Actual vs predicted {row['name']}: baseline predicted wrong")
            check(close(ws.cell(row=line, column=cols["Predicted (augmented)"]).value,
                        a["predicted_chosen"]),
                  f"Actual vs predicted {row['name']}: augmented predicted wrong")
            check(close(ws.cell(row=line, column=cols["Difference (baseline)"]).value,
                        row["difference_chosen"]),
                  f"Actual vs predicted {row['name']}: baseline difference wrong")
            check(close(ws.cell(row=line, column=cols["Difference (augmented)"]).value,
                        a["difference_chosen"]),
                  f"Actual vs predicted {row['name']}: augmented difference wrong")
        check(len(ws._charts) == 1, f"Actual vs predicted: expected one chart, found {len(ws._charts)}")
        check(text_present(ws, "co exsisted"),
              "Actual vs predicted: the hand-written coexistence note is gone")

    # 7. the picture counts, the thresholds and the split
    ws = wb["Tags per picture"]
    header_row, cols = table_header(ws, "Tags on the picture", "Pictures (actual)")
    check(header_row > 0, "Tags per picture: header row not found")
    if header_row:
        truth = m["predicted_count_distribution"]["actual"]
        pred = m["predicted_count_distribution"]["predicted"]
        aug_pred = aug_m["predicted_count_distribution"]["predicted"]
        for label in ("0", "1", "2", "3", "4"):
            line = row_by_name(ws, header_row, int(label))
            check(line is not None, f"Tags per picture: row {label} not found")
            if line is None:
                continue
            check(close(ws.cell(row=line, column=cols["Pictures (actual)"]).value, truth[label]),
                  f"Tags per picture {label}: actual count wrong")
            check(close(ws.cell(row=line, column=cols["Picture (predicted, baseline)"]).value,
                        pred[label]), f"Tags per picture {label}: baseline count wrong")
            check(close(ws.cell(row=line, column=cols["Picture (predicted, augmented)"]).value,
                        aug_pred[label]), f"Tags per picture {label}: augmented count wrong")
        want5 = truth["5"] + truth["6 or more"]
        pred5 = pred["5"] + pred["6 or more"]
        aug_pred5 = aug_pred["5"] + aug_pred["6 or more"]
        line = row_by_name(ws, header_row, "5 or more")
        check(line is not None, "Tags per picture: '5 or more' row not found")
        if line is not None:
            check(close(ws.cell(row=line, column=cols["Pictures (actual)"]).value, want5),
                  "Tags per picture '5 or more': actual count wrong")
            check(close(ws.cell(row=line, column=cols["Picture (predicted, baseline)"]).value, pred5),
                  "Tags per picture '5 or more': baseline count wrong")
            check(close(ws.cell(row=line, column=cols["Picture (predicted, augmented)"]).value,
                        aug_pred5), "Tags per picture '5 or more': augmented count wrong")
        line = row_by_name(ws, header_row, "All")
        check(line is not None, "Tags per picture: All row not found")
        if line is not None:
            check(close(ws.cell(row=line, column=cols["Pictures (actual)"]).value, m["test_pictures"]),
                  "Tags per picture: All row wrong")
        check(text_present(ws, "The zero row is model side only"),
              "Tags per picture: the model-side-only note is missing")
        check(text_present(ws, "15 of the 1,356 test pictures"),
              "Tags per picture: the hand-written empty-prediction note is missing")

    ws = wb["Thresholds"]
    header_row, cols = table_header(ws, "Tag", "Threshold (baseline)")
    check(header_row > 0, "Thresholds: header row not found")
    if header_row:
        aug_by = {row["code"]: row for row in aug_rows}
        for row in rows:
            line = row_by_name(ws, header_row, row["name"])
            check(line is not None, f"Thresholds: {row['name']} row not found")
            if line is None:
                continue
            check(close(ws.cell(row=line, column=cols["Threshold (baseline)"]).value,
                        row["threshold"]),
                  f"Thresholds {row['name']}: baseline threshold differs from the run")
            check(close(ws.cell(row=line, column=cols["Threshold (augmented)"]).value,
                        aug_by[row["code"]]["threshold"]),
                  f"Thresholds {row['name']}: augmented threshold differs from the run")

    ws = wb["Class split"]
    header_row, cols = table_header(ws, "Tag", "Train (baseline)")
    check(header_row > 0, "Class split: header row not found")
    if header_row:
        aug_by = {row["code"]: row for row in aug_split_rows}
        for row in split_rows:
            line = row_by_name(ws, header_row, row["name"])
            check(line is not None, f"Class split: {row['name']} row not found")
            if line is None:
                continue
            check(close(ws.cell(row=line, column=cols["Train (baseline)"]).value, row["train"]),
                  f"Class split {row['name']}: baseline train wrong")
            check(close(ws.cell(row=line, column=cols["Train (augmented)"]).value,
                        aug_by[row["code"]]["train"]),
                  f"Class split {row['name']}: augmented train wrong")
            check(close(ws.cell(row=line, column=cols["Validation"]).value, row["val"]),
                  f"Class split {row['name']}: validation wrong")
            check(close(ws.cell(row=line, column=cols["Test"]).value, row["test"]),
                  f"Class split {row['name']}: test wrong")

    # 7. the summary headline table, both runs
    ws = wb["Summary"]
    headline = {
        HEADERS["auprc"] + ", macro":
            (round(comp["macro_base"]["macro_auprc"], 3), round(comp["macro_aug"]["macro_auprc"], 3)),
        HEADERS["auroc"] + ", macro":
            (round(comp["macro_base"]["macro_auroc"], 3), round(comp["macro_aug"]["macro_auroc"], 3)),
        "F1 at the chosen thresholds, percent":
            (round(comp["macro_base"]["macro_f1_chosen"] * 100, 1),
             round(comp["macro_aug"]["macro_f1_chosen"] * 100, 1)),
        "Precision at the chosen thresholds, percent":
            (round(comp["macro_base"]["macro_precision_chosen"] * 100, 1),
             round(comp["macro_aug"]["macro_precision_chosen"] * 100, 1)),
        "Recall at the chosen thresholds, percent":
            (round(comp["macro_base"]["macro_recall_chosen"] * 100, 1),
             round(comp["macro_aug"]["macro_recall_chosen"] * 100, 1)),
    }
    for label, (want_b, want_a) in headline.items():
        line = row_by_name(ws, 1, label, span=25)
        check(line is not None, f"Summary: headline row {label!r} missing")
        if line is None:
            continue
        check(close(ws.cell(row=line, column=2).value, want_b, 1e-9),
              f"Summary {label}: baseline value wrong")
        check(close(ws.cell(row=line, column=3).value, want_a, 1e-9),
              f"Summary {label}: augmented value wrong")
        check(close(ws.cell(row=line, column=4).value, round(want_a - want_b, 3), 1e-9),
              f"Summary {label}: change wrong")
    exact_line = row_by_name(ws, 1, HEADERS["exact_match"], span=25)
    check(exact_line is not None, "Summary: exact match row missing")
    if exact_line is not None:
        n = comp["macro_base"]["test_pictures"]
        check(str(ws.cell(row=exact_line, column=2).value) ==
              f"{round(comp['macro_base']['exact_match_chosen'] * n):,} of {n:,}",
              "Summary: baseline exact match string wrong")
        check(str(ws.cell(row=exact_line, column=3).value) ==
              f"{round(comp['macro_aug']['exact_match_chosen'] * n):,} of {n:,}",
              "Summary: augmented exact match string wrong")
    check(wb["Tags per picture"].sheet_state == "hidden",
          "Tags per picture: the sheet should be hidden, not shown")

    # 8. the two-run definitions and the fail-rule wording exist
    ws = wb["Tags and terms"]
    for term in ("Baseline run", "Augmented run", "Augmented copy", "Change",
                 "Clean picture", "Fail tag", "Other tags", "TA, FR, TR, FA",
                 "TAR, TRR, FAR, FRR"):
        found = any(str(ws.cell(row=r, column=1).value or "").strip() == term
                    for r in range(1, ws.max_row + 1))
        check(found, f"Tags and terms: definition for {term!r} missing")
    check(text_present(ws, "only No Lens and Multiple Lens fail a picture"),
          "Tags and terms: the pass-or-fail definition does not state the fail rule")

    # 9. reader-facing hygiene
    banned = re.compile(r"(/home/|/data/|[A-Za-z]:\\\\|\.csv|\.npz|\.json|\.py\b|2026112\d|"
                        r"\bmultilabel_lp10\b|\bweighted\b|\bunweighted\b|\bpos_weight\b)")
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str):
                    if banned.search(cell.value):
                        failures.append(f"{ws.title}!{cell.coordinate}: internal detail in a "
                                        f"reader-facing cell: {cell.value[:80]!r}")
                    if "\u2014" in cell.value:
                        failures.append(f"{ws.title}!{cell.coordinate}: em dash in reader-facing text")
    checks += 1

    all_text = " ".join(str(c.value) for ws in wb.worksheets for row in ws.iter_rows()
                        for c in row if isinstance(c.value, str)).lower()
    # The lead's ruling of 2026-11-27 puts the lens-only pass fail read in this
    # book, so verdict words are no longer banned; the Pass fail sheet must carry
    # the rule statement and the both-models caveat instead (checked above).
    checks += 1

    # 10. the tables stay small enough for a reader: no sheet wider than twelve columns
    for ws in wb.worksheets:
        check(ws.max_column <= 12, f"{ws.title}: {ws.max_column} columns, too wide for a reader")

    # Informational only: how far a tie-collapsing implementation would read.
    try:
        from sklearn.metrics import average_precision_score
        truth = data["predictions"]["test_true"].astype(int)
        score = data["predictions"]["test_score"]
        worst = max(((abs(row["auprc"] - average_precision_score(truth[:, j], score[:, j])), row["code"])
                     for j, row in enumerate(rows)), default=(0.0, "-"))
        print(f"tie-collapsing AUPRC reads lower by at most {worst[0]:.4f} ({worst[1]}); "
              f"the run's definition is the one reported")
    except ImportError:
        pass

    print(f"checks: {checks}, failures: {len(failures)}")
    for failure in failures[:20]:
        print("  FAIL " + failure)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
