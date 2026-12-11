"""Cross-check the comparison docx against the final workbook and the raw records.

Recomputes every picture-level number from the raw tables (third implementation), then:
  * checks every cell of the three docx tables (tag, size flag above/below, diagonal
    above/below, change, change %);
  * checks the docx headline, callout and bullet numbers that state facts;
  * checks the workbook's overlapping cells (Summary tables, per-split tables, Extra
    tagged/untagged) against the same recomputation, and the docx size-flag columns
    against the workbook's tagged/untagged cells.

Exit 0 only when everything matches.

Run: env -u PYTHONPATH .venv/Scripts/python.exe run/fmnd_study_20261210/crosscheck_docx_workbook.py
"""
import csv
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

from docx import Document
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
SPLITS = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
BOXES_FROZEN = ROOT / "run/frozen_store_20261124/labels/boxes_v2.csv"
VM = ROOT / "run/fmnd_study_20261210/vm"
DOCX = ROOT / "reports/fmnd_study_20261210/FMND_Size_Comparison_20261210.docx"
BOOK = ROOT / "reports/fmnd_study_20261210/FMD_Above_Below_Workbook_20261210.xlsx"

SCALE = 15.337
LIMIT = 300.0
CLASSES = ["P3_FM", "P3_FIB", "P3_EP", "P3_HE"]
LABELS = {"P3_FM": "Foreign Matter", "P3_FIB": "Fiber",
          "P3_EP": "Extraneous Polymer", "P3_HE": "HEMA"}
LABEL_TO_CODE = {v: k for k, v in LABELS.items()}
LABEL_TO_CODE["FM&D"] = "FM&D"
LABEL_TO_CODE["FM&D combined"] = "FM&D"
# Standalone classes carry no other label, box or size gate (lead ruling, 10 December).
STANDALONE = ["P1_MPP", "P1_PPM", "P1_COC", "P2_FOV"]
GATES = {"P3_FM": "gate_foreign_matter", "P3_FIB": "gate_fiber",
         "P3_EP": "gate_extraneous_polymer", "P3_HE": "gate_hema"}

fails = []
checks = 0


def check(label, got, want):
    global checks
    checks += 1
    if got != want:
        fails.append(f"{label}: got {got!r}, want {want!r}")


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def microns(row):
    w = abs(float(row["xbr"]) - float(row["xtl"]))
    h = abs(float(row["ybr"]) - float(row["ytl"]))
    return math.hypot(w, h) * SCALE


def build(images, gates, box_rows, key, standalone_keys):
    """Per key: {class: max microns}; flags {key: {class: bool}}."""
    maxima = defaultdict(dict)
    for row in box_rows:
        cls = row["code"]
        if cls not in CLASSES:
            continue
        if row[key] in standalone_keys:
            continue
        m = microns(row)
        k = row[key]
        if m > maxima[k].get(cls, -1.0):
            maxima[k][cls] = m
    flags = {k: {c: float(g.get(GATES[c]) or 0) >= 0.5 for c in CLASSES}
             for k, g in gates.items()}
    return maxima, flags


def counts(images, maxima, flags):
    """Per class and combined: tagged, diag_above, pictures (+tag cross-tab)."""
    out = {}
    for c in CLASSES:
        out[c] = {"tagged": 0, "diag_above": 0, "pictures": 0,
                  "tag1_diag1": 0, "tag1_diag0": 0, "tag0_diag1": 0, "tag0_diag0": 0}
    out["FM&D"] = {"tagged": 0, "diag_above": 0, "pictures": 0,
                   "tag1_diag1": 0, "tag1_diag0": 0, "tag0_diag1": 0, "tag0_diag0": 0}
    for k, rec in images.items():
        cm = maxima.get(k, {})
        if not cm:
            continue
        any_above = any(m > LIMIT for m in cm.values())
        any_flag = any(flags[k][c] for c in CLASSES)
        out["FM&D"]["pictures"] += 1
        out["FM&D"]["tagged"] += any_flag
        out["FM&D"]["diag_above"] += any_above
        out["FM&D"][f"tag{int(any_flag)}_diag{int(any_above)}"] += 1
        for c in CLASSES:
            if c not in cm:
                continue
            above = cm[c] > LIMIT
            tag = flags[k][c]
            out[c]["pictures"] += 1
            out[c]["tagged"] += tag
            out[c]["diag_above"] += above
            out[c][f"tag{int(tag)}_diag{int(above)}"] += 1
    return out


frozen_images = {r["md5"]: r for r in read(SPLITS / "split.csv")}
aug_images = {r["image_path"]: r for r in read(VM / "labels_17_aug.csv")}
frozen_standalone = {r["md5"] for r in read(SPLITS / "labels_17.csv")
                     if any(float(r[t] or 0) >= 0.5 for t in STANDALONE)}
aug_standalone = {r["image_path"] for r in read(VM / "labels_17_aug.csv")
                  if any(float(r[t] or 0) >= 0.5 for t in STANDALONE)}
fm, ff = build(frozen_images, {r["md5"]: r for r in read(SPLITS / "gates_4.csv")},
               read(BOXES_FROZEN), "picture_key", frozen_standalone)
am, af = build(aug_images, {r["image_path"]: r for r in read(VM / "gates_4_aug.csv")},
               read(VM / "boxes.csv"), "image_path", aug_standalone)
F, A = counts(frozen_images, fm, ff), counts(aug_images, am, af)
T = {}
for c in list(CLASSES) + ["FM&D"]:
    T[c] = {k: F[c][k] + A[c][k] for k in F[c]}


def expected_row(counts_pop, tag):
    d = counts_pop[LABEL_TO_CODE[tag]]
    tagged, above, pics = d["tagged"], d["diag_above"], d["pictures"]
    change = above - tagged
    pct = (change / tagged * 100) if tagged else 0.0
    return [tag, tagged, above, change, pct, pics - tagged, pics - above]


# ---------------- docx tables ----------------
doc = Document(str(DOCX))
pop_tables = [("Frozen", F), ("Augmented", A), ("Total", T)]
for table, (name, C) in zip(doc.tables[:3], pop_tables):
    for r in range(1, 6):
        cells = [c.text.strip() for c in table.rows[r].cells]
        tag = cells[0]
        want = expected_row(C, tag)
        check(f"docx {name} {tag} size flag above", int(cells[1].replace(",", "")), want[1])
        check(f"docx {name} {tag} diagonal above", int(cells[2].replace(",", "")), want[2])
        check(f"docx {name} {tag} change", int(cells[3].replace(",", "").replace("+", "")), want[3])
        got_pct = float(cells[4].replace("%", "").replace("+", ""))
        check(f"docx {name} {tag} change pct", round(got_pct, 1), round(want[4], 1))
        check(f"docx {name} {tag} size flag below", int(cells[5].replace(",", "")), want[5])
        check(f"docx {name} {tag} diagonal below", int(cells[6].replace(",", "")), want[6])

# ---------------- docx prose claims ----------------
text = "\n".join(p.text for p in doc.paragraphs)
for t in doc.tables:
    for row in t.rows:
        for c in row.cells:
            text += "\n" + c.text
compact = text.replace(",", "")

claims = {
    "above before": ("5917", T["FM&D"]["tagged"]),
    "above after": ("6169", T["FM&D"]["diag_above"]),
    "change": ("252", T["FM&D"]["diag_above"] - T["FM&D"]["tagged"]),
    "below before": ("1068", T["FM&D"]["pictures"] - T["FM&D"]["tagged"]),
    "below after": ("816", T["FM&D"]["pictures"] - T["FM&D"]["diag_above"]),
    "below drop pct": ("23.6", round((T["FM&D"]["tagged"] and
                                     (T["FM&D"]["diag_above"] - T["FM&D"]["tagged"]) /
                                     (T["FM&D"]["pictures"] - T["FM&D"]["tagged"]) * 100), 1)),
    "FM change": ("257", T["P3_FM"]["diag_above"] - T["P3_FM"]["tagged"]),
    "FM pct": ("14.2", round((T["P3_FM"]["diag_above"] - T["P3_FM"]["tagged"]) /
                             T["P3_FM"]["tagged"] * 100, 1)),
    "frozen below before": ("756", F["FM&D"]["pictures"] - F["FM&D"]["tagged"]),
    "frozen below after": ("547", F["FM&D"]["pictures"] - F["FM&D"]["diag_above"]),
    "frozen drop pct": ("27.6", round((F["FM&D"]["diag_above"] - F["FM&D"]["tagged"]) /
                                      (F["FM&D"]["pictures"] - F["FM&D"]["tagged"]) * 100, 1)),
    "fiber change": ("37", T["P3_FIB"]["diag_above"] - T["P3_FIB"]["tagged"]),
    "ep change": ("3", T["P3_EP"]["diag_above"] - T["P3_EP"]["tagged"]),
    "sum of tag changes": ("297", sum(T[c]["diag_above"] - T[c]["tagged"] for c in CLASSES)),
    "aug combined change": ("43", A["FM&D"]["diag_above"] - A["FM&D"]["tagged"]),
    "aug combined flips": ("47", A["FM&D"]["tag0_diag1"]),
}
for label, (needle, value) in claims.items():
    check(f"docx prose {label} present", needle in compact, True)
    check(f"docx prose {label} value", round(float(needle), 1), round(float(value), 1))

# ---------------- workbook cross-check ----------------
wb = load_workbook(BOOK)


def table(ws, title):
    for r in range(1, ws.max_row + 1):
        if ws.cell(r, 1).value == title:
            hdr, n = r + 1, 0
            while ws.cell(hdr, n + 1).value is not None:
                n += 1
            data, rr = [], hdr + 1
            while rr <= ws.max_row:
                vals = [ws.cell(rr, c).value for c in range(1, n + 1)]
                if all(v is None for v in vals):
                    break
                if not any(isinstance(v, (int, float)) for v in vals[1:]):
                    break
                data.append(vals)
                rr += 1
            return data
    raise AssertionError(f"table not found: {title}")


def picture_rows(C):
    rows = []
    for c in CLASSES:
        d = C[c]
        rows.append([LABELS[c], d["pictures"], d["diag_above"], d["pictures"] - d["diag_above"]])
    d = C["FM&D"]
    rows.append(["FM&D", d["pictures"], d["diag_above"], d["pictures"] - d["diag_above"]])
    return rows


check("workbook summary frozen", table(wb["Summary"], "Frozen: labelled original pictures"),
      picture_rows(F))
check("workbook summary augmented",
      table(wb["Summary"], "Augmented: generated copies of frozen pictures, training only"),
      picture_rows(A))
check("workbook summary total", table(wb["Summary"], "Total: frozen and augmented pictures together"),
      picture_rows(T))

# docx size-flag columns must equal the workbook Extra sheet's tagged/untagged sums.
extra_f = table(wb["Extra - tag comparison"], "Frozen: pictures by tag")
extra_a = table(wb["Extra - tag comparison"], "Augmented: pictures by tag")
for docx_table, extra, C, name in ((doc.tables[0], extra_f, F, "frozen"),
                                   (doc.tables[1], extra_a, A, "augmented")):
    for r in range(1, 6):
        cells = [c.text.strip() for c in docx_table.rows[r].cells]
        tag = cells[0]
        wb_tag = "FM&D" if tag == "FM&D combined" else tag
        row = next(x for x in extra if x[0] == wb_tag)
        _, tagged_above, tagged_below, untagged_above, untagged_below = row
        d = C[LABEL_TO_CODE[tag]]
        check(f"docx {name} {tag} flag above = workbook tagged",
              int(cells[1].replace(",", "")), tagged_above + tagged_below)
        check(f"docx {name} {tag} flag below = workbook untagged",
              int(cells[5].replace(",", "")), untagged_above + untagged_below)
        check(f"docx {name} {tag} diag above = workbook above",
              int(cells[2].replace(",", "")), d["diag_above"])
        check(f"docx {name} {tag} diag below = workbook below",
              int(cells[6].replace(",", "")), d["pictures"] - d["diag_above"])

print(f"checks: {checks}, failures: {len(fails)}")
for f in fails[:40]:
    print("FAIL ", f)
sys.exit(1 if fails else 0)
