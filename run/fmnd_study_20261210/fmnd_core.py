"""Computation core for the FM&D above/below deliverables (diagonal measure).

Every box of the four FM&Debris tags is measured on its diagonal:
    diagonal_px = hypot(xbr - xtl, ybr - ytl)
(the corner-to-corner length of the annotated rectangle, rotation-invariant), at
15.337 microns per pixel. A box is ABOVE the threshold when its diagonal is over
300 microns (19.5605 px), BELOW when at or under.

A picture carries a tag when it has at least one box of that tag; its reading for the
tag is the largest diagonal among that tag's boxes. A picture with no box of the four
tags has no reading ("None" in the CSVs).
"""
import csv
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FROZEN_SPLITS = ROOT / "experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124"
BOXES_FROZEN = ROOT / "run/frozen_store_20261124/labels/boxes_v2.csv"
VM = ROOT / "run/fmnd_study_20261210/vm"

SCALE = 15.337
THRESHOLD_UM = 300.0
CUT_PX = THRESHOLD_UM / SCALE
CLASSES = ["P3_FM", "P3_FIB", "P3_EP", "P3_HE"]
LABELS = {"P3_FM": "Foreign Matter", "P3_FIB": "Fiber",
          "P3_EP": "Extraneous Polymer", "P3_HE": "HEMA"}
GATE = {"P3_FM": "gate_foreign_matter", "P3_FIB": "gate_fiber",
        "P3_EP": "gate_extraneous_polymer", "P3_HE": "gate_hema"}
# Standalone classes carry no other label, box or size gate (lead ruling, 10 December).
STANDALONE = ["P1_MPP", "P1_PPM", "P1_COC", "P2_FOV"]


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def diag(r):
    return math.hypot(abs(float(r["xbr"]) - float(r["xtl"])),
                      abs(float(r["ybr"]) - float(r["ytl"])))


def flagged(gates, key, cls):
    try:
        return float(gates[key].get(GATE[cls]) or 0) >= 0.5
    except KeyError:
        return False


def load_frozen():
    imgs = {}
    for r in read(FROZEN_SPLITS / "split.csv"):
        imgs[r["md5"]] = {"path": r["image_full_path"], "split": r["split"],
                          "cls_max": {}}
    gates = {r["md5"]: r for r in read(FROZEN_SPLITS / "gates_4.csv")}
    standalone = {r["md5"] for r in read(FROZEN_SPLITS / "labels_17.csv")
                  if any(float(r[t] or 0) >= 0.5 for t in STANDALONE)}
    boxes = {c: Counter() for c in CLASSES}
    for r in read(BOXES_FROZEN):
        c = r["code"]
        if c not in CLASSES:
            continue
        if r["picture_key"] in standalone:
            continue
        d = diag(r)
        boxes[c]["above" if d > CUT_PX else "below"] += 1
        rec = imgs[r["picture_key"]]
        if d > rec["cls_max"].get(c, -1.0):
            rec["cls_max"][c] = d
    return imgs, gates, boxes


def load_augmented():
    imgs = {}
    for r in read(VM / "labels_17_aug.csv"):
        imgs[r["image_path"]] = {"path": r["image_full_path"], "split": r["split"],
                                 "cls_max": {}}
    gates = {r["image_path"]: r for r in read(VM / "gates_4_aug.csv")}
    standalone = {r["image_path"] for r in read(VM / "labels_17_aug.csv")
                  if any(float(r[t] or 0) >= 0.5 for t in STANDALONE)}
    boxes = {c: Counter() for c in CLASSES}
    for r in read(VM / "boxes.csv"):
        c = r["code"]
        if c not in CLASSES:
            continue
        if r["image_path"] in standalone:
            continue
        d = diag(r)
        boxes[c]["above" if d > CUT_PX else "below"] += 1
        rec = imgs[r["image_path"]]
        if d > rec["cls_max"].get(c, -1.0):
            rec["cls_max"][c] = d
    return imgs, gates, boxes


def status(rec):
    """Above, Below or None for one picture."""
    if not rec["cls_max"]:
        return "None"
    return "Above" if max(rec["cls_max"].values()) > CUT_PX else "Below"


def aggregates(imgs, gates, splits=("train", "val", "test")):
    """Picture-level counts per tag per split, combined counts, and tag cross-tabs."""
    per = {c: {s: Counter() for s in splits} for c in CLASSES}
    comb = {s: Counter() for s in splits}
    xt = {c: {s: Counter() for s in splits} for c in CLASSES}
    xtc = {s: Counter() for s in splits}
    for key, rec in imgs.items():
        s = rec["split"]
        if s not in splits:
            continue
        cm = rec["cls_max"]
        any_above = any(d > CUT_PX for d in cm.values())
        any_flag = any(flagged(gates, key, c) for c in CLASSES) if cm else False
        for c in CLASSES:
            if c in cm:
                above = cm[c] > CUT_PX
                per[c][s]["above" if above else "below"] += 1
                xt[c][s][f"tag{int(flagged(gates, key, c))}_diag{int(above)}"] += 1
        if cm:
            comb[s]["above" if any_above else "below"] += 1
            xtc[s][f"tag{int(any_flag)}_diag{int(any_above)}"] += 1

    def total(d):
        out = Counter()
        for s in splits:
            out.update(d[s])
        return out

    per_total = {c: total(per[c]) for c in CLASSES}
    comb_total = total(comb)
    xt_total = {c: total(xt[c]) for c in CLASSES}
    xtc_total = total(xtc)
    return {"per_class": per, "combined": comb, "per_class_total": per_total,
            "combined_total": comb_total, "tag_vs_diagonal": xt,
            "tag_vs_diagonal_total": xt_total,
            "combined_tag_vs_diagonal": xtc, "combined_tag_vs_diagonal_total": xtc_total}


def box_totals(boxes):
    out = {}
    for c in CLASSES:
        out[c] = {"above": boxes[c].get("above", 0), "below": boxes[c].get("below", 0)}
    out["FM&D"] = {"above": sum(out[c]["above"] for c in CLASSES),
                   "below": sum(out[c]["below"] for c in CLASSES)}
    return out


def picture_table(agg, split=None):
    """Rows for one population: [label, pictures, above, below] per tag then FM&D."""
    rows = []
    for c in CLASSES:
        d = agg["per_class_total"][c] if split is None else agg["per_class"][c][split]
        rows.append([LABELS[c], d.get("above", 0) + d.get("below", 0),
                     d.get("above", 0), d.get("below", 0)])
    d = agg["combined_total"] if split is None else agg["combined"][split]
    rows.append(["FM&D", d.get("above", 0) + d.get("below", 0),
                 d.get("above", 0), d.get("below", 0)])
    return rows


def total_agg(a, b):
    """Merge two aggregate dicts (same structure)."""
    out = {"per_class": {}, "combined": {}, "per_class_total": {},
           "combined_total": Counter(), "tag_vs_diagonal": {},
           "tag_vs_diagonal_total": {},
           "combined_tag_vs_diagonal": {},
           "combined_tag_vs_diagonal_total": Counter()}
    splits = set(a["combined"]) | set(b["combined"])
    for c in CLASSES:
        out["per_class"][c] = {}
        for s in splits:
            out["per_class"][c][s] = Counter(a["per_class"][c].get(s, {}))
            out["per_class"][c][s].update(b["per_class"][c].get(s, {}))
        out["per_class_total"][c] = Counter(a["per_class_total"][c])
        out["per_class_total"][c].update(b["per_class_total"][c])
        out["tag_vs_diagonal"][c] = {}
        for s in splits:
            out["tag_vs_diagonal"][c][s] = Counter(a["tag_vs_diagonal"][c].get(s, {}))
            out["tag_vs_diagonal"][c][s].update(b["tag_vs_diagonal"][c].get(s, {}))
        out["tag_vs_diagonal_total"][c] = Counter(a["tag_vs_diagonal_total"][c])
        out["tag_vs_diagonal_total"][c].update(b["tag_vs_diagonal_total"][c])
    for s in splits:
        out["combined"][s] = Counter(a["combined"].get(s, {}))
        out["combined"][s].update(b["combined"].get(s, {}))
        out["combined_tag_vs_diagonal"][s] = Counter(a["combined_tag_vs_diagonal"].get(s, {}))
        out["combined_tag_vs_diagonal"][s].update(b["combined_tag_vs_diagonal"].get(s, {}))
    out["combined_total"] = Counter(a["combined_total"])
    out["combined_total"].update(b["combined_total"])
    out["combined_tag_vs_diagonal_total"] = Counter(a["combined_tag_vs_diagonal_total"])
    out["combined_tag_vs_diagonal_total"].update(b["combined_tag_vs_diagonal_total"])
    return out
