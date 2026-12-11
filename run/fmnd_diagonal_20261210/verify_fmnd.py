"""Second implementation over the FM&Debris frozen measurement (ticket 055).

Recomputes every published number by a different route: iterate the split table (one pass
per image) instead of grouping the box table, recompute the maximum diagonal with an
explicit loop, then compare cell by cell with counts_fmnd.json and re-check the written
CSVs (uniqueness, flag consistency, totals).

Run with: env -u PYTHONPATH .venv/Scripts/python.exe run/fmnd_diagonal_20261210/verify_fmnd.py
Exits non-zero on the first failed check and prints a summary.
"""

import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "run" / "fmnd_diagonal_20261210"
BOXES = ROOT / "run" / "frozen_store_20261124" / "labels" / "boxes_v2.csv"
SPLIT_DIR = ROOT / "experiments" / "frozen_data_experiments" / "splits" / "frozen_70_15_15_20261124"
SPLIT = SPLIT_DIR / "split.csv"
GATES = SPLIT_DIR / "gates_4.csv"

SCALE = 15.337
CUT = 300.0 / SCALE
NAMES = {"P3_FM": "Foreign Matter", "P3_FIB": "Fiber", "P3_EP": "Extraneous Polymer",
         "P3_HE": "HEMA"}
GATES_BY_CODE = {"P3_FM": "gate_foreign_matter", "P3_FIB": "gate_fiber",
                 "P3_EP": "gate_extraneous_polymer", "P3_HE": "gate_hema"}
SPLITS = ("train", "val", "test")

checks = 0
failures = []


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    split_rows = rows(SPLIT)
    split_of = {r["md5"]: r["split"] for r in split_rows}
    gate_of = {r["md5"]: r for r in rows(GATES)}

    # Route B: one pass building a plain list per image, maximum by explicit loop.
    lists = {}
    box_total = Counter()
    for r in rows(BOXES):
        code = r["code"]
        if code not in NAMES:
            continue
        box_total[code] += 1
        d = math.sqrt((float(r["xbr"]) - float(r["xtl"])) ** 2 +
                      (float(r["ybr"]) - float(r["ytl"])) ** 2)
        lists.setdefault(r["picture_key"], []).append((code, d))

    per_class = {c: {sp: Counter() for sp in SPLITS} for c in NAMES}
    union = {sp: Counter() for sp in SPLITS}
    for md5, sp in split_of.items():
        entries = lists.get(md5)
        if not entries:
            continue
        largest = {}
        for code, d in entries:
            if code not in largest or d > largest[code]:
                largest[code] = d
        any_above = 0
        for code, d in largest.items():
            above = 1 if d > CUT else 0
            any_above = max(any_above, above)
            tag = int(gate_of[md5][GATES_BY_CODE[code]])
            c = per_class[code][sp]
            c["images"] += 1
            c["above"] += above
            c["below"] += 1 - above
            c["tagged"] += tag
            if tag and above:
                c["tagged_above"] += 1
            elif tag and not above:
                c["tagged_below"] += 1
            elif above:
                c["untagged_above"] += 1
            else:
                c["untagged_below"] += 1
        union[sp]["images"] += 1
        union[sp]["above"] += any_above
        union[sp]["below"] += 1 - any_above

    published = json.loads((OUT / "counts_fmnd.json").read_text(encoding="utf-8"))
    check(abs(published["cut_px"] - round(CUT, 4)) < 1e-9, "cut_px mismatch")
    check(published["splits"] == {sp: sum(1 for r in split_rows if r["split"] == sp) for sp in SPLITS},
          "split sizes mismatch")

    for code, name in NAMES.items():
        pub = published["classes"][name]
        check(pub["boxes"] == box_total[code], f"{name}: box count {pub['boxes']} vs {box_total[code]}")
        for sp in SPLITS:
            got = per_class[code][sp]
            want = pub[sp]
            for key in ("images", "above", "below", "tagged", "tagged_above",
                        "tagged_below", "untagged_above", "untagged_below"):
                pub_key = "images_with_class" if key == "images" else "client_tagged" if key == "tagged" else key
                check(got[key] == want[pub_key],
                      f"{name}/{sp}: {key} recomputed {got[key]} vs published {want[pub_key]}")
            check(got["above"] + got["below"] == got["images"], f"{name}/{sp}: above+below != images")
            check(got["tagged"] == got["tagged_above"] + got["tagged_below"],
                  f"{name}/{sp}: tag cross-tab does not sum")
            check(got["images"] - got["tagged"] == got["untagged_above"] + got["untagged_below"],
                  f"{name}/{sp}: untagged cross-tab does not sum")
        tot = Counter()
        for sp in SPLITS:
            tot.update(per_class[code][sp])
        for key, pub_key in (("images", "images_with_class"), ("above", "above"), ("below", "below"),
                             ("tagged", "client_tagged"), ("tagged_above", "tagged_above"),
                             ("tagged_below", "tagged_below"), ("untagged_above", "untagged_above"),
                             ("untagged_below", "untagged_below")):
            check(tot[key] == pub["all"][pub_key], f"{name}/all: {key} {tot[key]} vs {pub['all'][pub_key]}")
        check(pub["boxes_above"] + pub["boxes_below"] == pub["boxes"], f"{name}: box above+below")

    for sp in SPLITS:
        for key in ("images", "above", "below"):
            check(union[sp][key] == published["union_any_of_four"][sp][key],
                  f"union/{sp}: {key} {union[sp][key]} vs {published['union_any_of_four'][sp][key]}")

    # File-level checks on the written CSVs.
    obj = rows(OUT / "objects_fmnd.csv")
    check(len(obj) == sum(box_total.values()), "objects_fmnd row count")
    bad = [o for o in obj if int(o["above_threshold"]) != (float(o["diagonal_px"]) > CUT)]
    check(not bad, f"objects_fmnd flag inconsistent on {len(bad)} rows")
    check(sum(1 for o in obj if int(o["above_threshold"])) ==
          sum(published["classes"][n]["boxes_above"] for n in NAMES.values()), "objects above total")

    ic = rows(OUT / "images_class.csv")
    keys = Counter((r["picture_key"], r["code"]) for r in ic)
    check(all(v == 1 for v in keys.values()), "images_class has duplicate (image, class) keys")
    check(len(ic) == sum(v["all"]["images_with_class"] for v in published["classes"].values()),
          "images_class row count")
    bad = [r for r in ic if int(r["above_threshold"]) != (float(r["largest_diagonal_px"]) > CUT)]
    check(not bad, f"images_class flag inconsistent on {len(bad)} rows")
    bad = [r for r in ic if int(r["boxes_above"]) + int(r["boxes_below"]) != int(r["boxes_of_class"])]
    check(not bad, "images_class box counts do not sum")
    check(sum(int(r["boxes_of_class"]) for r in ic) == sum(box_total.values()),
          "images_class box total")

    wide = rows(OUT / "images_wide.csv")
    check(len(wide) == published["union_any_of_four"]["all"]["images"], "images_wide row count")
    check(len({r["picture_key"] for r in wide}) == len(wide), "images_wide duplicate keys")
    check(sum(int(r["any_above"]) for r in wide) == published["union_any_of_four"]["all"]["above"],
          "images_wide above total")

    print(f"checks run: {checks}, failures: {len(failures)}")
    for f in failures:
        print("FAIL:", f)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
