"""Build corrected frozen splits for the 160 standalone-rule conflicts.

Rule (client, via the annotation guide): a picture carrying P1_MPP, P1_PPM, P1_COC or
P2_FOV (F2_FOV is the same class) carries no other tag and no box. For each of the 160
conflict pictures this build keeps the standalone tag and removes every other tag, every
box, and every size gate that belonged to a removed box.

Families corrected (staged, then swapped into the same paths with the old folders archived):
  frozen_70_15_15_20261124            labels_17, gates_4, split (unchanged)
  frozen_70_15_15_20261124_ooi7       labels_7, split (rows leaving the object head dropped)
  frozen_70_15_15_20261124_lp10       labels_10
  frozen_70_15_15_20261124_lp10_trainaug, _trainaug_bmp, _trainaug2   labels_10

Run: env -u PYTHONPATH .venv/Scripts/python.exe run/standalone_fix_20261210/build_standalone_fix.py [--apply]
"""
import csv
import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPLITS = ROOT / "experiments/frozen_data_experiments/splits"
AUDIT = ROOT / "run/frozen_store_20261124/audit/standalone_recheck.json"
BOXES = ROOT / "run/frozen_store_20261124/labels/boxes_v2.csv"
VM_AUG = ROOT / "run/fmnd_study_20261210/vm/labels_17_aug.csv"
STAGE = ROOT / "run/standalone_fix_20261210/stage"

TAGS = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC",
        "P2_FOV", "P1_PPM", "P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]
OBJECT = ["P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]
GATES = ["gate_foreign_matter", "gate_fiber", "gate_extraneous_polymer", "gate_hema"]
CODE_ALIAS = {"F2_FOV": "P2_FOV"}
FAMILIES = ["frozen_70_15_15_20261124", "frozen_70_15_15_20261124_ooi7",
            "frozen_70_15_15_20261124_lp10", "frozen_70_15_15_20261124_lp10_trainaug",
            "frozen_70_15_15_20261124_lp10_trainaug_bmp",
            "frozen_70_15_15_20261124_lp10_trainaug2"]


def read(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


def write(p, header, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def md5(p):
    return hashlib.md5(p.read_bytes()).hexdigest()


def main():
    apply = "--apply" in sys.argv
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    viol = {r["basename"]: CODE_ALIAS.get(r["code"], r["code"]) for r in audit["violation_rows"]}

    base = SPLITS / "frozen_70_15_15_20261124"
    split_rows = list(read(base / "split.csv"))
    name_md5 = {r["image_path"]: r["md5"] for r in split_rows}
    md5_code = {name_md5[n]: c for n, c in viol.items() if n in name_md5}
    boxes = {}
    for r in read(BOXES):
        boxes.setdefault(r["picture_key"], []).append(r["code"])
    box_rows_removed = sum(len(v) for k, v in boxes.items() if k in md5_code)

    # --- corrected 17-label family ---
    labels17 = list(read(base / "labels_17.csv"))
    out17 = []
    for r in labels17:
        code = md5_code.get(r["md5"])
        vals = []
        for t in TAGS:
            if code is None:
                vals.append(r[t])
            else:
                vals.append(r[t] if t == code else "0")
        out17.append([r["md5"], r["image_path"], r["image_full_path"], r["split"], *vals])

    gates = list(read(base / "gates_4.csv"))
    gate_cells = 0
    out_g = []
    for r in gates:
        row = [r["md5"], r["image_path"]]
        for g in GATES:
            if r["md5"] in md5_code and float(r[g] or 0) >= 0.5:
                gate_cells += 1
                row.append("0")
            else:
                row.append(r[g])
        out_g.append(row)

    # --- ooi7 family ---
    ooi = SPLITS / "frozen_70_15_15_20261124_ooi7"
    l7 = list(read(ooi / "labels_7.csv"))
    out7, dropped7 = [], []
    for r in l7:
        code = md5_code.get(r["md5"])
        vals = ["0" if code is not None else r[t] for t in OBJECT]
        if code is not None and all(v == "0" for v in vals):
            dropped7.append(r["md5"])
            continue
        out7.append([r["md5"], r["image_path"], r["image_full_path"], r["split"], *vals])
    split7 = list(read(ooi / "split.csv"))
    out_split7 = [r for r in split7 if r["md5"] not in set(dropped7)]
    out_g7 = []
    for r in read(ooi / "gates_4.csv"):
        row = [r["md5"], r["image_path"]]
        for g in GATES:
            if r["md5"] in md5_code and float(r[g] or 0) >= 0.5:
                row.append("0")
            else:
                row.append(r[g])
        out_g7.append(row)

    # --- lp10 families ---
    LP10 = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC",
            "P2_FOV", "P1_PPM"]
    aug_src = {r["image_path"]: r["source_image"] for r in read(VM_AUG)}
    lp10_out = {}
    for fam in ["frozen_70_15_15_20261124_lp10",
                "frozen_70_15_15_20261124_lp10_trainaug",
                "frozen_70_15_15_20261124_lp10_trainaug_bmp",
                "frozen_70_15_15_20261124_lp10_trainaug2"]:
        rows = list(read(SPLITS / fam / "labels_10.csv"))
        out = []
        changed = 0
        for r in rows:
            code = md5_code.get(r["md5"])
            if code is None:
                src = aug_src.get(r["image_path"])
                if src in viol:
                    code = viol[src]
            vals = []
            for t in LP10:
                if code is None:
                    vals.append(r[t])
                else:
                    vals.append(r[t] if t == code else "0")
            if code is not None:
                changed += 1
            out.append([r["md5"], r["image_path"], r["image_full_path"], r["split"], *vals])
        lp10_out[fam] = (out, changed)

    # --- stage ---
    if STAGE.exists():
        shutil.rmtree(STAGE)
    for fam in FAMILIES:
        (STAGE / fam).mkdir(parents=True)

    write(STAGE / "frozen_70_15_15_20261124" / "split.csv",
          ["md5", "image_path", "image_full_path", "split"],
          [[r["md5"], r["image_path"], r["image_full_path"], r["split"]] for r in split_rows])
    write(STAGE / "frozen_70_15_15_20261124" / "labels_17.csv",
          ["md5", "image_path", "image_full_path", "split", *TAGS], out17)
    write(STAGE / "frozen_70_15_15_20261124" / "gates_4.csv",
          ["md5", "image_path", *GATES], out_g)
    for extra in ("README.md", "meta.json", "verification.txt", "verify_split.py"):
        src = base / extra
        if src.exists():
            shutil.copy2(src, STAGE / "frozen_70_15_15_20261124" / extra)

    write(STAGE / "frozen_70_15_15_20261124_ooi7" / "split.csv",
          ["md5", "image_path", "image_full_path", "split"],
          [[r["md5"], r["image_path"], r["image_full_path"], r["split"]] for r in out_split7])
    write(STAGE / "frozen_70_15_15_20261124_ooi7" / "labels_7.csv",
          ["md5", "image_path", "image_full_path", "split", *OBJECT], out7)
    write(STAGE / "frozen_70_15_15_20261124_ooi7" / "gates_4.csv",
          ["md5", "image_path", *GATES], out_g7)
    for extra in ("README.md", "meta.json", "verification.txt"):
        src = ooi / extra
        if src.exists():
            shutil.copy2(src, STAGE / "frozen_70_15_15_20261124_ooi7" / extra)

    for fam, (out, changed) in lp10_out.items():
        write(STAGE / fam / "labels_10.csv",
              ["md5", "image_path", "image_full_path", "split", *LP10], out)
        for extra in ("split.csv", "meta.json", "README.md", "verification.txt", "images_md5.csv"):
            src = SPLITS / fam / extra
            if src.exists():
                shutil.copy2(src, STAGE / fam / extra)

    # --- update meta and README in every staged folder ---
    def refresh(folder):
        meta = folder / "meta.json"
        if meta.exists():
            m = json.loads(meta.read_text(encoding="utf-8"))
            files = {}
            for f in ("split.csv", "labels_17.csv", "labels_7.csv", "labels_10.csv", "gates_4.csv"):
                q = folder / f
                if q.exists():
                    files[f] = md5(q)
            m["files"] = files
            if (folder / "labels_17.csv").exists():
                rows = list(read(folder / "labels_17.csv"))
                m["class_totals"] = {t: sum(1 for r in rows if float(r[t] or 0) >= 0.5) for t in TAGS}
                m["split_counts"] = dict(Counter(r["split"] for r in rows))
                g = list(read(folder / "gates_4.csv"))
                m["gate_totals"] = {x: sum(1 for r in g if float(r[x] or 0) >= 0.5) for x in GATES}
            elif (folder / "labels_7.csv").exists():
                rows = list(read(folder / "labels_7.csv"))
                m["class_totals"] = {t: sum(1 for r in rows if float(r[t] or 0) >= 0.5) for t in OBJECT}
                m["split_counts"] = dict(Counter(r["split"] for r in rows))
                m["population"] = {"parent_rows": 13778, "kept_rows": len(rows),
                                   "dropped_no_label_in_head": 13778 - len(rows)}
            m["standalone_fix"] = {
                "date": "2026-12-10",
                "rule": "A picture carrying P1_MPP, P1_PPM, P1_COC or P2_FOV carries no other tag and no box.",
                "violations_fixed": len(viol),
                "source": "run/frozen_store_20261124/audit/standalone_recheck.json",
                "boxes_removed": box_rows_removed,
                "gate_cells_zeroed": gate_cells,
                "ooi7_rows_dropped": len(dropped7),
                "supersedes": f"{folder.name}_superseded_20261210",
            }
            meta.write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
        readme = folder / "README.md"
        if readme.exists():
            txt = readme.read_text(encoding="utf-8")
            txt += ("\n## Standalone correction (10 December 2026)\n\n"
                    "The 160 pictures that paired a standalone class (P1_MPP, P1_PPM, P1_COC, "
                    "P2_FOV) with another label were corrected: the standalone tag stays, every "
                    "other tag, box and size gate is removed. This folder replaces the 24 November "
                    "build in place; the old build is archived beside it as *_superseded_20261210.\n")
            readme.write_text(txt, encoding="utf-8")

    for fam in FAMILIES:
        refresh(STAGE / fam)

    # --- report ---
    print(f"violation pictures: {len(viol)}; in split: {len(md5_code)}")
    print(f"labels_17 rows rewritten: {len(out17)}; gate cells zeroed: {gate_cells}")
    print(f"boxes removed: {box_rows_removed}")
    print(f"ooi7 rows dropped: {len(dropped7)}; labels_7 rows now: {len(out7)}")
    for fam, (out, changed) in lp10_out.items():
        print(f"  {fam}: labels_10 rows {len(out)}, rows changed {changed}")
    print("\nstaged at", STAGE)

    if apply:
        for fam in FAMILIES:
            live = SPLITS / fam
            old = SPLITS / f"{fam}_superseded_20261210"
            if old.exists():
                raise SystemExit(f"archive already exists: {old}")
            live.rename(old)
            shutil.move(str(STAGE / fam), str(live))
        print("swapped: old folders archived as *_superseded_20261210")


if __name__ == "__main__":
    main()
