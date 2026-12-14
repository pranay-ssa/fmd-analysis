"""Add the Clear-on-frozen arm to experiments/registry.json from its run.json."""
import json
import time

REG = "experiments/registry.json"
DIR = ("experiments/frozen_data_experiments/multilabel_lp10/runs/"
       "20261214_resnet50_224_seed42_lp10clear_frozen_gpu")
ID = "frozen_lp10_clear_frozen_20261214"

reg = json.load(open(REG, encoding="utf-8"))
rows = reg["experiments"]
if any(r["id"] == ID for r in rows):
    print("skip existing")
    raise SystemExit(0)

run = json.load(open(f"{DIR}/run.json", encoding="utf-8"))
m = run["metrics"]
row = {
    "id": ID,
    "phase": "frozen",
    "file": f"{DIR}/run.json",
    "summary": "Clear on the frozen training set only, no augmentation, 35 clean pictures held out",
    "axis": "clear-class, original train set",
    "status": "ok",
    "results": {
        "primary": m["primary"],
        "headline": m["headline"],
        "timing": m["timing"],
        "warning": ("eleven-class macro on 1,391 pictures; use results.comparable for the ten-tag "
                    "comparison"),
        "comparable": m["comparable"],
    },
    "results_source": f"{DIR}/run.json",
    "model_family": "ResNet50",
    "data_arena": "frozen_70_15_15_20261124 + 238 unlabelled pictures (no augmented copy)",
    "note": ("Trainer exit 0; numbers from metrics.json. Ten tags on the same 1,356 tagged pictures: "
             "0.9524 against 0.9608 for the 26 November baseline re-scored on the post-ruling "
             "labels, so the Clear output cost 0.008 at one seed. CLEAR AP 0.9017, 35 of 35 held-out "
             "clean pictures above its 0.95 cut, none of them firing a tag, 2 tagged pictures "
             "called Clear. Lead instruction of 14 December: original train set only."),
}
rows.append(row)
reg["data_phase"]["frozen"]["rows_here"] = sum(1 for r in rows if r.get("phase") == "frozen")
reg["data_phase"]["frozen"]["note"] = (
    "Eight frozen LP10 rows: baseline, the weighting control, the two 27 November augmented arms "
    "(discarded for comparison, kept as evidence), the 4 December arm of record, the two 14 "
    "December augmented arms (negatives and Clear class), and the 14 December Clear-on-frozen arm "
    "the lead asked for. The OOI7 detector baseline is recorded in its experiment folder; its row "
    "waits on the run record from the VM.")
reg["updated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
with open(REG, "w", encoding="utf-8") as fh:
    json.dump(reg, fh, indent=1)
    fh.write("\n")
print("added", ID, "| primary", m["primary"]["value"], "| frozen rows", reg["data_phase"]["frozen"]["rows_here"])
