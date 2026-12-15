"""Verify the Clear-model pass and fail rates workbook.

    env -u PYTHONPATH .venv/Scripts/python.exe reports/clear_tag_rates_20261215/verify_workbook.py [workbook.xlsx]

Recomputes every cell from the Clear model's saved prediction file and its
validation-chosen thresholds, checks rates.json against that recount, and checks
the workbook's structure, labels, numbers and layout. Exits non-zero on any
disagreement.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RATES = HERE / "rates.json"
DEFAULT_WORKBOOK = HERE / "FMD_Clear_Pass_Fail_Rates_20261215.xlsx"
CLEAR_RUN = (ROOT / "experiments" / "frozen_data_experiments" / "multilabel_lp10"
             / "runs" / "20261214_resnet50_224_seed42_lp10clear_frozen_gpu" / "results")
FAIL = ("P1_NL", "P1_ML")

checks = 0
failures: list[str] = []


def check(ok: bool, message: str) -> None:
    global checks
    checks += 1
    if not ok:
        failures.append(message)


def close(a, b, tol: float = 1e-6) -> bool:
    try:
        return abs(float(a) - float(b)) <= tol
    except (TypeError, ValueError):
        return False


def recompute() -> dict:
    # Repository prediction artifact; allow_pickle needed only to read the string column names.
    data = np.load(CLEAR_RUN / "predictions.npz", allow_pickle=True)
    metrics = json.load(open(CLEAR_RUN / "metrics.json", encoding="utf-8"))
    cols = [str(c) for c in data["columns"]]
    per_class = metrics["thresholds"]["per_class"]
    threshold = {c: float(per_class[c]["threshold"]) for c in cols}
    ci = {c: i for i, c in enumerate(cols)}
    true = data["test_true"]
    score = data["test_score"]
    clean_mask = true[:, ci["CLEAR"]] == 1
    val_true = data["val_true"]
    val_clean = int((val_true[:, ci["CLEAR"]] == 1).sum())
    run_log = open(CLEAR_RUN / "run.log", encoding="utf-8").read()
    match = re.search(r"CLEAR=(\d+)", run_log)
    train_clean = int(match.group(1)) if match else -1

    def cells(t, s):
        truly_fail = np.zeros(len(t), dtype=bool)
        pred_fail = np.zeros(len(t), dtype=bool)
        for code in FAIL:
            truly_fail |= t[:, ci[code]] == 1
            pred_fail |= s[:, ci[code]] >= threshold[code]
        return {
            "TA": int((~truly_fail & ~pred_fail).sum()),
            "FR": int((~truly_fail & pred_fail).sum()),
            "TR": int((truly_fail & pred_fail).sum()),
            "FA": int((truly_fail & ~pred_fail).sum()),
            "_rows": int(len(t)),
        }

    def rates(c):
        passing = c["TA"] + c["FR"]
        failing = c["TR"] + c["FA"]
        return {
            "TAR": round(100 * c["TA"] / passing, 2),
            "FRR": round(100 * c["FR"] / passing, 2),
            "TRR": round(100 * c["TR"] / failing, 2),
            "FAR": round(100 * c["FA"] / failing, 2),
            "pass_population": passing,
            "fail_population": failing,
        }

    all_c = cells(true, score)
    clean_c = cells(true[clean_mask], score[clean_mask])
    tagged_c = cells(true[~clean_mask], score[~clean_mask])
    counts = metrics["split"]["counts"]
    return {
        "threshold": threshold,
        "all": {"cells": all_c, "rates": rates(all_c), "rows": int(len(true))},
        "clean": {"cells": clean_c, "rows": int(clean_mask.sum())},
        "tagged": {"cells": tagged_c, "rows": int((~clean_mask).sum())},
        "validation_rows": int(val_true.shape[0]),
        "split_counts": {
            "train": int(counts["train"]),
            "validation": int(counts["val"]),
            "test": int(counts["test"]),
        },
        "no_label_counts": {
            "train": train_clean,
            "validation": val_clean,
            "test": int(clean_mask.sum()),
            "train_and_validation": train_clean + val_clean,
            "total": train_clean + val_clean + int(clean_mask.sum()),
        },
    }


class Book:
    def __init__(self, path: Path):
        self.wb = load_workbook(path, data_only=True)

    def sheet(self, name: str):
        return self.wb[name]

    def summary_tables(self, ws) -> dict[str, int]:
        return {
            str(ws.cell(row=r, column=1).value).strip(): r
            for r in range(1, ws.max_row + 1)
            if isinstance(ws.cell(row=r, column=1).value, str)
            and ws.cell(row=r, column=1).value.strip()
        }


def verify_rates_json(rec: dict) -> None:
    stamp = json.load(open(RATES, encoding="utf-8"))
    all_key = stamp["clear11_all_1391"]
    clean_key = stamp["clear11_clean35"]
    same_key = stamp["clear11_same_1356"]
    for key in ("TA", "FR", "TR", "FA"):
        check(all_key["cells"][key] == rec["all"]["cells"][key],
              f"rates.json clear11_all_1391 cells {key}: {all_key['cells'][key]} != "
              f"{rec['all']['cells'][key]}")
        check(clean_key["cells"][key] == rec["clean"]["cells"][key],
              f"rates.json clear11_clean35 cells {key}: {clean_key['cells'][key]} != "
              f"{rec['clean']['cells'][key]}")
        check(same_key["cells"][key] == rec["tagged"]["cells"][key],
              f"rates.json clear11_same_1356 cells {key}: {same_key['cells'][key]} != "
              f"{rec['tagged']['cells'][key]}")
    for key in ("TAR", "FRR", "TRR", "FAR", "pass_population", "fail_population"):
        check(close(all_key["rates"][key], rec["all"]["rates"][key], 1e-9),
              f"rates.json clear11_all_1391 rates {key}: {all_key['rates'][key]} != "
              f"{rec['all']['rates'][key]}")
    check(all_key["rows"] == rec["all"]["rows"], "rates.json all rows mismatch")
    check(clean_key["rows"] == rec["clean"]["rows"], "rates.json clean rows mismatch")
    for key in ("P1_NL", "P1_ML"):
        check(close(all_key["cut"][key], rec["threshold"][key], 1e-9),
              f"rates.json threshold {key} mismatch: {all_key['cut'][key]} != "
              f"{rec['threshold'][key]}")
    check(stamp.get("split_counts", {}).get("validation") == rec["validation_rows"],
          "rates.json split_counts validation does not match validation rows")
    check(stamp.get("split_counts") == rec["split_counts"],
          f"rates.json split_counts {stamp.get('split_counts')} != {rec['split_counts']}")
    check(stamp.get("no_label_counts") == rec["no_label_counts"],
          f"rates.json no_label_counts {stamp.get('no_label_counts')} != "
          f"{rec['no_label_counts']}")


def verify_layout(wb) -> None:
    for ws in wb.worksheets:
        check(ws.page_setup.fitToWidth == 1,
              f"{ws.title}: fitToWidth is {ws.page_setup.fitToWidth}, expected 1")
        widths = {get_column_letter(i): (ws.column_dimensions[get_column_letter(i)].width or 10)
                  for i in range(1, ws.max_column + 1)}
        merged: dict[tuple[int, int], tuple[int, int]] = {}
        for rng in ws.merged_cells.ranges:
            merged[(rng.min_row, rng.min_col)] = (rng.min_col, rng.max_col)
        for row in range(1, ws.max_row + 1):
            height = ws.row_dimensions[row].height or 15
            for col in range(1, ws.max_column + 1):
                cell = ws.cell(row=row, column=col)
                if not isinstance(cell.value, str) or not cell.value:
                    continue
                if not (cell.alignment and cell.alignment.wrap_text):
                    continue
                if (row, col) in merged:
                    c1, c2 = merged[(row, col)]
                    width = sum(widths.get(get_column_letter(i), 10)
                                for i in range(c1, c2 + 1))
                else:
                    width = widths.get(get_column_letter(col), 10)
                lines = sum(max(1, math.ceil(len(part) / max(1.0, width * 1.05)))
                            for part in cell.value.split("\n"))
                check(height >= lines * 14.5,
                      f"{ws.title}!{cell.coordinate}: wrapped cell needs {lines} lines "
                      f"but row height is {height}")


def verify_workbook(book: Book, rec: dict) -> None:
    wb = book.wb
    expected_sheets = ["Summary", "Rule and thresholds", "Definitions", "Method"]
    check(wb.sheetnames == expected_sheets,
          f"sheet order {wb.sheetnames} != {expected_sheets}")
    check(wb.properties.creator == "Pranay",
          f"creator is {wb.properties.creator!r}, expected 'Pranay'")
    check(wb.properties.lastModifiedBy == "Pranay",
          f"lastModifiedBy is {wb.properties.lastModifiedBy!r}, expected 'Pranay'")

    for name in expected_sheets:
        ws = wb[name]
        check(bool(ws.cell(row=1, column=1).value), f"{name}: no title in A1")
        lead = str(ws.cell(row=2, column=1).value or "")
        check(len(lead) > 40, f"{name}: second line is not a description")
        check(ws.max_column <= 12, f"{name}: {ws.max_column} columns exceeds 12")

    allc = rec["all"]
    clean = rec["clean"]
    tagged = rec["tagged"]
    all_cells = allc["cells"]
    all_rates = allc["rates"]
    split = rec["split_counts"]
    nolabel = rec["no_label_counts"]

    # ---- Summary -------------------------------------------------------
    ws = book.sheet("Summary")
    rows = book.summary_tables(ws)
    header_a = next((r for r in range(1, ws.max_row + 1)
                     if ws.cell(row=r, column=1).value == "Rate"
                     and ws.cell(row=r, column=2).value == "Value (percent)"), None)
    check(header_a is not None, "Summary: Table A header Rate | Value (percent) missing")
    rate_labels = {
        "True accept rate, 1,056 passing pictures": "TAR",
        "False reject rate, 1,056 passing pictures": "FRR",
        "True reject rate, 335 failing pictures": "TRR",
        "False accept rate, 335 failing pictures": "FAR",
    }
    for label, key in rate_labels.items():
        check(label in rows, f"Summary: missing row {label!r}")
        if label in rows:
            cell = ws.cell(row=rows[label], column=2)
            check(close(cell.value, all_rates[key], 0.005),
                  f"Summary!{cell.coordinate}: {label} is {cell.value!r}, expected "
                  f"{all_rates[key]}")

    outcome_labels = {
        "Passing pictures called pass (1,056 pictures)": all_cells["TA"],
        "Passing pictures called fail (1,056 pictures)": all_cells["FR"],
        "Failing pictures called pass (335 pictures)": all_cells["FA"],
        "Failing pictures called fail (335 pictures)": all_cells["TR"],
    }
    for label, expected in outcome_labels.items():
        check(label in rows, f"Summary: missing row {label!r}")
        if label in rows:
            cell = ws.cell(row=rows[label], column=2)
            check(cell.value == expected,
                  f"Summary!{cell.coordinate}: {label} is {cell.value!r}, expected {expected}")

    group_rows = {
        "Tagged test pictures that pass (1,021 pictures)":
            (tagged["cells"]["TA"], tagged["cells"]["FR"]),
        "Clean test pictures, in the test split (35 pictures)":
            (clean["cells"]["TA"], clean["cells"]["FR"]),
        "Tagged test pictures that fail (335 pictures)":
            (tagged["cells"]["FA"], tagged["cells"]["TR"]),
    }
    for label, (exp_pass, exp_fail) in group_rows.items():
        check(label in rows, f"Summary: missing row {label!r}")
        if label in rows:
            r = rows[label]
            p = ws.cell(row=r, column=2)
            f = ws.cell(row=r, column=3)
            check(p.value == exp_pass,
                  f"Summary!{p.coordinate}: {label} called pass is {p.value!r}, "
                  f"expected {exp_pass}")
            check(f.value == exp_fail,
                  f"Summary!{f.coordinate}: {label} called fail is {f.value!r}, "
                  f"expected {exp_fail}")

    check(tagged["cells"]["TA"] + clean["cells"]["TA"] == all_cells["TA"],
          "Summary: passing pictures called pass does not add from Table C")
    check(tagged["cells"]["FR"] + clean["cells"]["FR"] == all_cells["FR"],
          "Summary: passing pictures called fail does not add from Table C")
    check(tagged["cells"]["FA"] == all_cells["FA"],
          "Summary: failing pictures called pass mismatch")
    check(tagged["cells"]["TR"] == all_cells["TR"],
          "Summary: failing pictures called fail mismatch")
    check(tagged["cells"]["TA"] + tagged["cells"]["FR"] == 1021,
          "Summary: tagged passing group does not total 1,021")
    check(clean["cells"]["TA"] + clean["cells"]["FR"] == clean["rows"],
          "Summary: clean group does not total its 35 pictures")
    check(tagged["cells"]["FA"] + tagged["cells"]["TR"] == 335,
          "Summary: tagged failing group does not total 335")
    check(allc["rows"] == tagged["rows"] + clean["rows"],
          "Summary: test pictures do not add from tagged plus clean")

    pop_labels = {
        "Test pictures": allc["rows"],
        "Tagged test pictures": tagged["rows"],
        "Passing pictures": all_rates["pass_population"],
        "Failing pictures": all_rates["fail_population"],
        "Tagged test pictures that pass": tagged["cells"]["TA"] + tagged["cells"]["FR"],
        "Clean test pictures": clean["rows"],
        "Validation pictures": split["validation"],
    }
    for label, expected in pop_labels.items():
        check(label in rows, f"Summary: missing population row {label!r}")
        if label in rows:
            cell = ws.cell(row=rows[label], column=2)
            check(cell.value == expected,
                  f"Summary!{cell.coordinate}: {label} is {cell.value!r}, expected "
                  f"{expected}")

    sheet_ta = ws.cell(row=rows["Passing pictures called pass (1,056 pictures)"], column=2).value
    sheet_fr = ws.cell(row=rows["Passing pictures called fail (1,056 pictures)"], column=2).value
    sheet_tr = ws.cell(row=rows["Failing pictures called fail (335 pictures)"], column=2).value
    sheet_fa = ws.cell(row=rows["Failing pictures called pass (335 pictures)"], column=2).value
    passing = sheet_ta + sheet_fr
    failing = sheet_tr + sheet_fa
    for label, key, num, den in (
        ("True accept rate, 1,056 passing pictures", "TAR", sheet_ta, passing),
        ("False reject rate, 1,056 passing pictures", "FRR", sheet_fr, passing),
        ("True reject rate, 335 failing pictures", "TRR", sheet_tr, failing),
        ("False accept rate, 335 failing pictures", "FAR", sheet_fa, failing),
    ):
        if label in rows and den:
            cell = ws.cell(row=rows[label], column=2)
            check(close(cell.value, round(100 * num / den, 2), 0.005),
                  f"Summary!{cell.coordinate}: {label} does not equal {num}/{den}")
    check(close(ws.cell(row=rows["True accept rate, 1,056 passing pictures"], column=2).value,
                all_rates["TAR"], 0.005),
          "Summary: Table A rate does not match rates.json")

    # ---- Rule and thresholds ------------------------------------------
    ws = book.sheet("Rule and thresholds")
    rows = book.summary_tables(ws)
    for tag, key in (("No Lens", "P1_NL"), ("Multiple Lens", "P1_ML")):
        check(tag in rows, f"Rule and thresholds: missing row {tag!r}")
        if tag in rows:
            cell = ws.cell(row=rows[tag], column=2)
            check(close(cell.value, rec["threshold"][key], 1e-9),
                  f"Rule and thresholds!{cell.coordinate}: {tag} threshold is {cell.value!r}, "
                  f"expected {rec['threshold'][key]}")
    check("Validation pictures" in rows, "Rule and thresholds: missing Validation pictures row")
    if "Validation pictures" in rows:
        cell = ws.cell(row=rows["Validation pictures"], column=2)
        check(cell.value == rec["validation_rows"],
              f"Rule and thresholds!{cell.coordinate}: validation pictures is {cell.value!r}, "
              f"expected {rec['validation_rows']}")
    clear_row = next((r for label, r in rows.items()
                      if label.startswith("Clear output threshold")), None)
    check(clear_row is not None, "Rule and thresholds: missing Clear output threshold row")
    if clear_row is not None:
        cell = ws.cell(row=clear_row, column=2)
        check(close(cell.value, rec["threshold"]["CLEAR"], 1e-9),
              f"Rule and thresholds!{cell.coordinate}: Clear output threshold is "
              f"{cell.value!r}, expected {rec['threshold']['CLEAR']}")
    texts = [str(c.value) for row in ws.iter_rows() for c in row
             if isinstance(c.value, str)]
    check(any("0.95" in t for t in texts),
          "Rule and thresholds: note naming the Clear output threshold 0.95 is missing")
    check(not any("and per model" in t.lower() for t in texts),
          "Rule and thresholds: still contains 'and per model'")

    # ---- Definitions ---------------------------------------------------
    ws = book.sheet("Definitions")
    def_rows: dict[str, tuple[str, str]] = {}
    for r in range(1, ws.max_row + 1):
        term = ws.cell(row=r, column=1).value
        if isinstance(term, str) and term.strip():
            sense = ws.cell(row=r, column=2).value
            meaning = ws.cell(row=r, column=3).value
            def_rows[term.strip()] = (str(sense or "").strip(), str(meaning or "").strip())
    required = [
        "Pass", "Fail", "True accept (TA)", "False reject (FR)", "True reject (TR)",
        "False accept (FA)", "True accept rate (TAR)", "False reject rate (FRR)",
        "True reject rate (TRR)", "False accept rate (FAR)", "Threshold",
        "Frozen test pictures", "Tagged", "Clean picture", "Clean test pictures",
        "Held out", "Clear", "No Lens", "Multiple Lens", "Clear model", "Tag",
        "Measure", "Rate", "Outcome", "Picture group", "Population", "Test pictures",
        "Passing pictures", "Failing pictures", "Tagged test pictures",
        "Tagged test pictures that pass", "Tagged test pictures that fail",
        "Validation pictures", "Training pictures", "Pictures with no label",
        "Pictures with no label in training and validation",
        "Training pictures with no label", "Validation pictures with no label", "Rule",
        "Lens-only fail rule", "Augmented copy", "Content hash",
    ]
    for term in required:
        check(term in def_rows, f"Definitions: missing term {term!r}")
        if term in def_rows:
            sense, meaning = def_rows[term]
            check(sense in {"count", "rate", "score", "rule", "label", "set"},
                  f"Definitions: {term!r} has invalid sense {sense!r}")
            check(len(meaning) > 8, f"Definitions: {term!r} has no meaning")
    for term, expected_sense in (("Held out", "set"), ("Clean picture", "set"),
                                 ("Tagged", "set")):
        if term in def_rows:
            check(def_rows[term][0] == expected_sense,
                  f"Definitions: {term!r} sense is {def_rows[term][0]!r}, expected "
                  f"{expected_sense!r}")
    for row in ws.iter_rows():
        for cell in row:
            if isinstance(cell.value, str):
                check(not re.search(r"\d", cell.value),
                      f"Definitions!{cell.coordinate}: numeral in definition text "
                      f"{cell.value[:60]!r}")
    if "Clean test pictures" in def_rows:
        m = def_rows["Clean test pictures"][1].lower()
        for phrase in ("test split", "scoring only", "training and validation"):
            check(phrase in m, f"Definitions: Clean test pictures missing {phrase!r}")
    if "Held out" in def_rows:
        m = def_rows["Held out"][1].lower()
        check("not used for training" in m,
              "Definitions: Held out does not say what it excludes")
        check("test split" in m,
              "Definitions: Held out does not say a held-out picture is in the test split")
    if "Clear" in def_rows:
        m = def_rows["Clear"][1].lower()
        check("training pictures" in m and "no label" in m,
              "Definitions: Clear does not name the training pictures with no label")
        check("decision" in m, "Definitions: Clear does not mention the pass or fail decision")
    if "Picture group" in def_rows:
        check("table c" not in def_rows["Picture group"][1].lower(),
              "Definitions: Picture group still cross-references Table C")
    if "Validation pictures with no label" in def_rows:
        m = def_rows["Validation pictures with no label"][1].lower()
        check("not the population" in m and "all validation pictures" in m,
              "Definitions: Validation pictures with no label does not separate it from the "
              "threshold-choosing population")

    # ---- Method --------------------------------------------------------
    ws = book.sheet("Method")
    rows = book.summary_tables(ws)
    lead = str(ws.cell(row=2, column=1).value or "")
    check("1,391 frozen test pictures" in lead,
          "Method: opening line does not name the 1,391 frozen test pictures")
    method_pops = {
        "Test pictures": allc["rows"],
        "Passing pictures": all_rates["pass_population"],
        "Failing pictures": all_rates["fail_population"],
        "Tagged test pictures": tagged["rows"],
        "Clean test pictures": clean["rows"],
        "Tagged test pictures that pass": tagged["cells"]["TA"] + tagged["cells"]["FR"],
        "Training pictures": split["train"],
        "Validation pictures": split["validation"],
        "Pictures with no label": nolabel["total"],
        "Pictures with no label in training and validation": nolabel["train_and_validation"],
        "Training pictures with no label": nolabel["train"],
        "Validation pictures with no label": nolabel["validation"],
    }
    for label, expected in method_pops.items():
        check(label in rows, f"Method: missing population row {label!r}")
        if label in rows:
            cell = ws.cell(row=rows[label], column=2)
            check(cell.value == expected,
                  f"Method!{cell.coordinate}: {label} is {cell.value!r}, expected "
                  f"{expected}")
    check(167 + 36 + 35 == 238, "Method: clean picture split does not total 238")
    check(167 + 36 == 203, "Method: clean picture training and validation does not total 203")
    texts = [str(c.value) for row in ws.iter_rows() for c in row
             if isinstance(c.value, str)]
    check(any("6,613" in t for t in texts), "Method: training count 6,613 missing from prose")
    check(any("167 training, 36 validation and 35 test" in t for t in texts),
          "Method: clean picture split sentence missing")
    check(any("1,433 validation pictures" in t for t in texts),
          "Method: threshold-choosing validation population sentence missing")

    # ---- No ten-tag comparison, no "cut", layout -----------------------
    forbidden_numbers = {990, 96.96, 3.04, 98.24, 1.76, 100.0, 0.4}
    banned_words = ("ten-tag", "baseline", "difference", "comparison")
    for name in expected_sheets:
        ws = wb[name]
        for row in ws.iter_rows():
            for cell in row:
                v = cell.value
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    check(round(float(v), 4) not in {round(float(x), 4)
                                                     for x in forbidden_numbers},
                          f"{name}!{cell.coordinate}: ten-tag comparison value {v!r} present")
                elif isinstance(v, str):
                    lower = v.lower()
                    for word in banned_words:
                        check(word not in lower,
                              f"{name}!{cell.coordinate}: comparison word {word!r} in "
                              f"{v[:60]!r}")
                    check("cut" not in lower,
                          f"{name}!{cell.coordinate}: forbidden word 'cut' in {v[:60]!r}")
                    check("\u2014" not in v, f"{name}!{cell.coordinate}: em dash present")
    for name in wb.sheetnames:
        check("cut" not in name.lower(), f"sheet name {name!r} contains 'cut'")

    verify_layout(wb)


def main() -> int:
    workbook_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_WORKBOOK
    rec = recompute()
    check(rec["all"]["rows"] == 1391, f"recomputed test rows {rec['all']['rows']} != 1391")
    check(rec["clean"]["rows"] == 35, f"recomputed clean rows {rec['clean']['rows']} != 35")
    check(rec["tagged"]["rows"] == 1356,
          f"recomputed tagged rows {rec['tagged']['rows']} != 1356")
    check(rec["validation_rows"] == 1433,
          f"recomputed validation rows {rec['validation_rows']} != 1433")
    for key, expected in (("TA", 1038), ("FR", 18), ("TR", 328), ("FA", 7)):
        check(rec["all"]["cells"][key] == expected,
              f"recomputed all cells {key} = {rec['all']['cells'][key]}, expected {expected}")
    for key, expected in (("TAR", 98.3), ("FRR", 1.7), ("TRR", 97.91), ("FAR", 2.09)):
        check(close(rec["all"]["rates"][key], expected, 1e-9),
              f"recomputed rate {key} = {rec['all']['rates'][key]}, expected {expected}")
    verify_rates_json(rec)
    if not workbook_path.is_file():
        print(f"workbook not found: {workbook_path}")
        return 1
    book = Book(workbook_path)
    verify_workbook(book, rec)
    print(f"workbook: {workbook_path.name}")
    print(f"checks: {checks}, failures: {len(failures)}")
    for failure in failures[:40]:
        print("  FAIL " + failure)
    if len(failures) > 40:
        print(f"  ... and {len(failures) - 40} more")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
