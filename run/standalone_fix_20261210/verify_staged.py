"""Verify the staged standalone-fix files before they replace the live splits."""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / "run/standalone_fix_20261210/stage"
SPLITS = ROOT / "experiments/frozen_data_experiments/splits"
AUDIT = ROOT / "run/frozen_store_20261124/audit/standalone_recheck.json"

TAGS = ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC",
        "P2_FOV", "P1_PPM", "P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]
OBJECT = ["P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]
CODE_ALIAS = {"F2_FOV": "P2_FOV"}


def read(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        yield from csv.DictReader(f)


audit = json.loads(AUDIT.read_text(encoding="utf-8"))
viol = {r["basename"]: CODE_ALIAS.get(r["code"], r["code"]) for r in audit["violation_rows"]}

fail = 0


def check(label, got, want):
    global fail
    ok = got == want
    print(("PASS  " if ok else "FAIL  ") + f"{label}: {got} (want {want})")
    fail += 0 if ok else 1


# 17-label family
rows = list(read(STAGE / "frozen_70_15_15_20261124/labels_17.csv"))
check("labels_17 rows", len(rows), 13778)
by_name = {r["image_path"]: r for r in rows}
bad = 0
for name, code in viol.items():
    r = by_name[name]
    tags = [t for t in TAGS if float(r[t] or 0) >= 0.5]
    if tags != [code]:
        bad += 1
check("violation pictures now carry exactly the standalone tag", bad, 0)
check("violation pictures still in the same split",
      sum(1 for name in viol if by_name[name]["split"] == next(
          x["split"] for x in read(SPLITS / "frozen_70_15_15_20261124/split.csv")
          if x["image_path"] == name)), len(viol))
# one gate zeroed
fiber = "20241206_211701_L25_C1_9610.bmp"
g = {r["image_path"]: r for r in read(STAGE / "frozen_70_15_15_20261124/gates_4.csv")}
check("the Fiber conflict picture's gate is cleared", g[fiber]["gate_fiber"], "0")
check("gate totals", sum(1 for r in g.values() if float(r["gate_fiber"] or 0) >= 0.5), 1303)

# ooi7 family
rows7 = list(read(STAGE / "frozen_70_15_15_20261124_ooi7/labels_7.csv"))
check("labels_7 rows", len(rows7), 10160)
check("labels_7 split counts", dict(Counter(r["split"] for r in rows7)),
      {"train": 7108, "val": 1528, "test": 1524})
split7 = list(read(STAGE / "frozen_70_15_15_20261124_ooi7/split.csv"))
check("ooi7 split rows equal labels_7 rows", len(split7), len(rows7))

# lp10 family
for fam in ["frozen_70_15_15_20261124_lp10", "frozen_70_15_15_20261124_lp10_trainaug",
            "frozen_70_15_15_20261124_lp10_trainaug_bmp",
            "frozen_70_15_15_20261124_lp10_trainaug2"]:
    rows10 = list(read(STAGE / fam / "labels_10.csv"))
    by10 = {r["image_path"]: r for r in rows10 if r["md5"] in
            {x["md5"] for x in rows}}
    bad10 = 0
    for name, code in viol.items():
        r = by10.get(name)
        if r is None:
            continue
        tags = [t for t in ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL",
                            "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"] if float(r[t] or 0) >= 0.5]
        if tags != [code]:
            bad10 += 1
    check(f"{fam}: violation rows now single-tag", bad10, 0)

# meta updated
m = json.loads((STAGE / "frozen_70_15_15_20261124/meta.json").read_text())
check("meta records the fix", m["standalone_fix"]["violations_fixed"], 160)
check("meta file md5 recorded", "labels_17.csv" in m["files"], True)

print(f"\nfailures: {fail}")
raise SystemExit(1 if fail else 0)
