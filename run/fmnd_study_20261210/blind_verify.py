"""Blind cross-check of the FM&D deliverables.

Independent implementation written from the specification: it re-reads the raw records
(split, gates and box geometry, plus the augmented delivery tables), recomputes every
number and every per-image status, then checks each deliverable against that:

  * every table in the workbook (Summary, Frozen, Augmented, Total, Test set, Boxes,
    Extra), cell by cell;
  * every row of the three per-image CSVs (path order and status);
  * the invariants (above + below = pictures, splits sum to totals, populations add up,
    box totals equal the raw box counts).

It imports nothing from the generator and reads no intermediate result file, so a shared
bug cannot hide. Exit 0 only when every check passes.

Run: env -u PYTHONPATH .venv/Scripts/python.exe run/fmnd_study_20261210/blind_verify.py
"""
import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
SPLITS = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
BOXES_FROZEN = ROOT / "run/frozen_store_20261124/labels/boxes_v2.csv"
VM = ROOT / "run/fmnd_study_20261210/vm"
BOOK = ROOT / "reports/fmnd_study_20261210/FMD_Above_Below_Workbook_20261210.xlsx"
CSV_FROZEN = ROOT / "reports/fmnd_study_20261210/frozen_dataset_fmnd_above_below.csv"
CSV_AUG = ROOT / "reports/fmnd_study_20261210/augmented_images_fmnd_above_below.csv"
CSV_TEST = ROOT / "reports/fmnd_study_20261210/frozen_test_fmnd_above_below.csv"

MICRONS_PER_PIXEL = 15.337
LIMIT_MICRONS = 300.0
CLASSES = ["P3_FM", "P3_FIB", "P3_EP", "P3_HE"]
LABELS = {"P3_FM": "Foreign Matter", "P3_FIB": "Fiber",
          "P3_EP": "Extraneous Polymer", "P3_HE": "HEMA"}
GATES = {"P3_FM": "gate_foreign_matter", "P3_FIB": "gate_fiber",
         "P3_EP": "gate_extraneous_polymer", "P3_HE": "gate_hema"}
# Standalone classes carry no other label, box or size gate (lead ruling, 10 December).
STANDALONE = ["P1_MPP", "P1_PPM", "P1_COC", "P2_FOV"]

failures = []
checks = 0


def check(label, got, want):
    global checks
    checks += 1
    if got != want:
        failures.append(f"{label}: got {got!r}, want {want!r}")


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def size_microns(row):
    w = abs(float(row["xbr"]) - float(row["xtl"]))
    h = abs(float(row["ybr"]) - float(row["ytl"]))
    return math.hypot(w, h) * MICRONS_PER_PIXEL


def build(images, gate_rows, box_rows, key_field, standalone_keys):
    """images: key -> {"path", "split"}; returns per-key maxima, statuses, box counts."""
    maxima = defaultdict(dict)
    box_counts = {c: {"above": 0, "below": 0} for c in CLASSES}
    for row in box_rows:
        cls = row["code"]
        if cls not in CLASSES:
            continue
        if row[key_field] in standalone_keys:
            continue
        m = size_microns(row)
        side = "above" if m > LIMIT_MICRONS else "below"
        box_counts[cls][side] += 1
        key = row[key_field]
        if m > maxima[key].get(cls, -1.0):
            maxima[key][cls] = m

    statuses = {}
    for key in images:
        cm = maxima.get(key, {})
        if not cm:
            statuses[key] = "None"
        elif any(m > LIMIT_MICRONS for m in cm.values()):
            statuses[key] = "Above"
        else:
            statuses[key] = "Below"
    flags = {k: {c: float(v.get(GATES[c]) or 0) >= 0.5 for c in CLASSES}
             for k, v in gate_rows.items()}
    return maxima, statuses, box_counts, flags


def counts(images, maxima, flags, splits):
    per = {c: {s: {"above": 0, "below": 0} for s in splits} for c in CLASSES}
    comb = {s: {"above": 0, "below": 0} for s in splits}
    xt = {c: {s: {"tag1_diag1": 0, "tag1_diag0": 0, "tag0_diag1": 0, "tag0_diag0": 0}
              for s in splits} for c in CLASSES}
    xtc = {s: {"tag1_diag1": 0, "tag1_diag0": 0, "tag0_diag1": 0, "tag0_diag0": 0}
           for s in splits}
    for key, rec in images.items():
        s = rec["split"]
        if s not in splits:
            continue
        cm = maxima.get(key, {})
        if not cm:
            continue
        for c in CLASSES:
            if c not in cm:
                continue
            above = cm[c] > LIMIT_MICRONS
            per[c][s]["above" if above else "below"] += 1
            xt[c][s][f"tag{int(flags[key][c])}_diag{int(above)}"] += 1
        any_above = any(m > LIMIT_MICRONS for m in cm.values())
        any_flag = any(flags[key][c] for c in CLASSES)
        comb[s]["above" if any_above else "below"] += 1
        xtc[s][f"tag{int(any_flag)}_diag{int(any_above)}"] += 1

    def total(d, keys):
        return {k: sum(d[s][k] for s in splits) for k in keys}

    per_t = {c: total(per[c], ["above", "below"]) for c in CLASSES}
    comb_t = total(comb, ["above", "below"])
    xt_t = {c: total(xt[c], ["tag1_diag1", "tag1_diag0", "tag0_diag1", "tag0_diag0"])
            for c in CLASSES}
    xtc_t = total(xtc, ["tag1_diag1", "tag1_diag0", "tag0_diag1", "tag0_diag0"])
    return per, comb, xt, xtc, per_t, comb_t, xt_t, xtc_t


# ---------------- raw loads ----------------
frozen_images = {}
frozen_order = []
for r in read(SPLITS / "split.csv"):
    frozen_images[r["md5"]] = {"path": r["image_full_path"], "split": r["split"]}
    frozen_order.append(r)

aug_images = {}
aug_order = []
for r in read(VM / "labels_17_aug.csv"):
    aug_images[r["image_path"]] = {"path": r["image_full_path"], "split": r["split"]}
    aug_order.append(r)

frozen_standalone = {r["md5"] for r in read(SPLITS / "labels_17.csv")
                     if any(float(r[t] or 0) >= 0.5 for t in STANDALONE)}
aug_standalone = {r["image_path"] for r in read(VM / "labels_17_aug.csv")
                  if any(float(r[t] or 0) >= 0.5 for t in STANDALONE)}
fm, fs, fbc, fflags = build(frozen_images, {r["md5"]: r for r in read(SPLITS / "gates_4.csv")},
                            list(read(BOXES_FROZEN)), "picture_key", frozen_standalone)
am, as_, abc, aflags = build(aug_images, {r["image_path"]: r for r in read(VM / "gates_4_aug.csv")},
                             list(read(VM / "boxes.csv")), "image_path", aug_standalone)

FP, FC, FX, FXC, FPt, FCt, FXt, FXCt = counts(frozen_images, fm, fflags, ["train", "val", "test"])
AP, AC, AX, AXC, APt, ACt, AXt, AXCt = counts(aug_images, am, aflags, ["train"])
TPt = {c: {"above": FPt[c]["above"] + APt[c]["above"],
           "below": FPt[c]["below"] + APt[c]["below"]} for c in CLASSES}
TCt = {"above": FCt["above"] + ACt["above"], "below": FCt["below"] + ACt["below"]}
TBC = {c: {"above": fbc[c]["above"] + abc[c]["above"],
           "below": fbc[c]["below"] + abc[c]["below"]} for c in CLASSES}
TBC["FM&D"] = {"above": sum(TBC[c]["above"] for c in CLASSES),
               "below": sum(TBC[c]["below"] for c in CLASSES)}

# ---------------- workbook ----------------
wb = load_workbook(BOOK)


def table(ws, title):
    for r in range(1, ws.max_row + 1):
        if ws.cell(r, 1).value == title:
            hdr = r + 1
            n = 0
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
    raise AssertionError(f"table not found in {ws.title}: {title}")


def picture_rows(per, per_t, comb, comb_t, split=None):
    rows = []
    for c in CLASSES:
        d = per_t[c] if split is None else per[c][split]
        rows.append([LABELS[c], d["above"] + d["below"], d["above"], d["below"]])
    d = comb_t if split is None else comb[split]
    rows.append(["FM&D", d["above"] + d["below"], d["above"], d["below"]])
    return rows


check("summary frozen table",
      table(wb["Summary"], "Frozen: labelled original pictures"), picture_rows(FP, FPt, FC, FCt))
check("summary augmented table",
      table(wb["Summary"], "Augmented: generated copies of frozen pictures, training only"),
      picture_rows(AP, APt, AC, ACt))
check("summary total table",
      table(wb["Summary"], "Total: frozen and augmented pictures together"),
      [[LABELS[c], TPt[c]["above"] + TPt[c]["below"], TPt[c]["above"], TPt[c]["below"]]
       for c in CLASSES] + [["FM&D", TCt["above"] + TCt["below"], TCt["above"], TCt["below"]]])

exp = []
for c in CLASSES:
    for s in ["train", "val", "test"]:
        d = FP[c][s]
        exp.append([LABELS[c], {"train": "Train", "val": "Validation", "test": "Test"}[s],
                    d["above"] + d["below"], d["above"], d["below"]])
    d = FPt[c]
    exp.append([LABELS[c], "Total", d["above"] + d["below"], d["above"], d["below"]])
check("frozen per-tag split table", table(wb["Frozen"], "Pictures with the tag, by split"), exp)

exp = []
for s in ["train", "val", "test"]:
    d = FC[s]
    exp.append(["FM&D", {"train": "Train", "val": "Validation", "test": "Test"}[s],
                d["above"] + d["below"], d["above"], d["below"]])
exp.append(["FM&D", "Total", FCt["above"] + FCt["below"], FCt["above"], FCt["below"]])
check("frozen FM&D split table", table(wb["Frozen"], "FM&D pictures, by split"), exp)

exp = []
for c in CLASSES:
    d = AP[c]["train"]
    exp.append([LABELS[c], "Train", d["above"] + d["below"], d["above"], d["below"]])
exp.append(["FM&D", "Train", AC["train"]["above"] + AC["train"]["below"],
            AC["train"]["above"], AC["train"]["below"]])
check("augmented table", table(wb["Augmented"], "Pictures with the tag"), exp)

check("total table", table(wb["Total"], "Pictures with the tag"),
      [[LABELS[c], TPt[c]["above"] + TPt[c]["below"], TPt[c]["above"], TPt[c]["below"]]
       for c in CLASSES] + [["FM&D", TCt["above"] + TCt["below"], TCt["above"], TCt["below"]]])

check("test table", table(wb["Test set"], "Pictures with the tag, test split"),
      [[LABELS[c], FP[c]["test"]["above"] + FP[c]["test"]["below"],
        FP[c]["test"]["above"], FP[c]["test"]["below"]] for c in CLASSES]
      + [["FM&D", FC["test"]["above"] + FC["test"]["below"],
          FC["test"]["above"], FC["test"]["below"]]])

check("boxes frozen", table(wb["Boxes"], "Frozen: objects"),
      [[LABELS[c], fbc[c]["above"], fbc[c]["below"]] for c in CLASSES]
      + [["FM&D", sum(fbc[c]["above"] for c in CLASSES),
          sum(fbc[c]["below"] for c in CLASSES)]])
check("boxes augmented", table(wb["Boxes"], "Augmented: objects"),
      [[LABELS[c], abc[c]["above"], abc[c]["below"]] for c in CLASSES]
      + [["FM&D", sum(abc[c]["above"] for c in CLASSES),
          sum(abc[c]["below"] for c in CLASSES)]])
check("boxes total", table(wb["Boxes"], "Total: objects"),
      [[LABELS[c], TBC[c]["above"], TBC[c]["below"]] for c in CLASSES]
      + [["FM&D", TBC["FM&D"]["above"], TBC["FM&D"]["below"]]])

def xtab_rows(xt_t, xtc_t):
    rows = [[LABELS[c], xt_t[c]["tag1_diag1"], xt_t[c]["tag1_diag0"],
             xt_t[c]["tag0_diag1"], xt_t[c]["tag0_diag0"]] for c in CLASSES]
    rows.append(["FM&D", xtc_t["tag1_diag1"], xtc_t["tag1_diag0"],
                 xtc_t["tag0_diag1"], xtc_t["tag0_diag0"]])
    return rows


check("extra frozen", table(wb["Extra - tag comparison"], "Frozen: pictures by tag"),
      xtab_rows(FXt, FXCt))
check("extra augmented", table(wb["Extra - tag comparison"], "Augmented: pictures by tag"),
      xtab_rows(AXt, AXCt))

# ---------------- CSVs ----------------
def csv_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        r = csv.reader(f)
        head = next(r)
        return head, list(r)


head, rows = csv_rows(CSV_FROZEN)
check("frozen csv header", head, ["image_path", "fmnd_status"])
check("frozen csv rows", len(rows), 13778)
check("frozen csv order",
      [r[0] for r in rows], [r["image_full_path"] for r in frozen_order])
check("frozen csv statuses",
      [r[1] for r in rows], [fs[r["md5"]] for r in frozen_order])
check("frozen csv status domain", set(r[1] for r in rows), {"Above", "Below", "None"})

head, rows = csv_rows(CSV_AUG)
check("augmented csv header", head, ["image_path", "fmnd_status"])
check("augmented csv rows", len(rows), 5642)
check("augmented csv order",
      [r[0] for r in rows], [r["image_full_path"] for r in aug_order])
check("augmented csv statuses",
      [r[1] for r in rows], [as_[r["image_path"]] for r in aug_order])
check("augmented csv status domain", set(r[1] for r in rows), {"Above", "Below", "None"})

head, rows = csv_rows(CSV_TEST)
check("test csv header", head, ["image_path", "fmnd_status"])
check("test csv rows", len(rows), 2071)
check("test csv order",
      [r[0] for r in rows],
      [r["image_full_path"] for r in frozen_order if r["split"] == "test"])
check("test csv statuses",
      [r[1] for r in rows],
      [fs[r["md5"]] for r in frozen_order if r["split"] == "test"])

# ---------------- invariants ----------------
for c in CLASSES:
    check(f"frozen {c} splits add up",
          sum(FP[c][s]["above"] + FP[c][s]["below"] for s in ["train", "val", "test"]),
          FPt[c]["above"] + FPt[c]["below"])
check("frozen class totals sum over splits",
      {c: FPt[c]["above"] + FPt[c]["below"] for c in CLASSES},
      {c: sum(FP[c][s]["above"] + FP[c][s]["below"] for s in ["train", "val", "test"])
       for c in CLASSES})
check("augmented class total adds up",
      {c: APt[c]["above"] + APt[c]["below"] for c in CLASSES},
      {c: AP[c]["train"]["above"] + AP[c]["train"]["below"] for c in CLASSES})
check("total equals frozen plus augmented",
      {c: TPt[c]["above"] + TPt[c]["below"] for c in CLASSES},
      {c: FPt[c]["above"] + FPt[c]["below"] + APt[c]["above"] + APt[c]["below"]
       for c in CLASSES})
check("frozen box totals match raw box counts",
      {c: fbc[c]["above"] + fbc[c]["below"] for c in CLASSES},
      {"P3_FM": 4812, "P3_FIB": 2828, "P3_EP": 1083, "P3_HE": 348})
check("augmented box totals match raw box counts",
      {c: abc[c]["above"] + abc[c]["below"] for c in CLASSES},
      {"P3_FM": 1354, "P3_FIB": 1334, "P3_EP": 621, "P3_HE": 969})

print(f"checks: {checks}, failures: {len(failures)}")
for f in failures[:40]:
    print("FAIL ", f)
sys.exit(1 if failures else 0)
