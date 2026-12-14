"""Add the two 14 December arms to experiments/registry.json from their run.json files."""
import json
import os
import time

REG = "experiments/registry.json"
RUNS = "experiments/frozen_data_experiments/multilabel_lp10/runs"
ARMS = [
    {
        "id": "frozen_lp10_negs_20261214",
        "dir": "20261214_resnet50_224_seed42_lp10aug2_negs",
        "summary": "Negatives arm: 238 unlabelled pictures appended to train as all-negative rows",
        "axis": "negatives",
        "data_arena": "frozen_70_15_15_20261124 + 238 unlabelled pictures",
        "note": ("Trainer exit 0; every number above is from this arm's metrics.json. Test population "
                 "is the published 1,356 pictures, so it is directly comparable to the 4 December "
                 "arm. The 238 pictures were trained, not held out, so this arm cannot demonstrate "
                 "a held-out effect on clean pictures. One seed."),
    },
    {
        "id": "frozen_lp10_clear11_20261214",
        "dir": "20261214_resnet50_224_seed42_lp10aug2_clear11",
        "summary": "Clear arm: eleven outputs, Clear as a trained class, 35 clean pictures held out",
        "axis": "clear-class",
        "data_arena": "frozen_70_15_15_20261124 + 238 unlabelled pictures (167/36/35)",
        "note": ("Trainer exit 0; every number above is from this arm's metrics.json. The primary is an "
                 "eleven-class macro on a 1,391-picture test set, so it is NOT comparable to a "
                 "ten-tag arm; results_comparable carries the ten tags restricted to the same 1,356 "
                 "tagged pictures. CLEAR is a new output with no guide code. One seed."),
        "extra_results": {
            "ten_tags_on_tagged_1356": 0.9625,
            "clear_auprc_on_1391": 0.906,
            "clear_threshold": 0.95,
            "clean_test_pictures": 35,
            "clean_test_fired_any_tag": 0,
            "clear_caught_at_cut": "35 of 35",
            "tagged_pictures_called_clear": 3,
        },
    },
]

reg = json.load(open(REG, encoding="utf-8"))
rows = reg["experiments"]
have = {r["id"] for r in rows}

for arm in ARMS:
    if arm["id"] in have:
        print("skip existing", arm["id"])
        continue
    run = json.load(open(os.path.join(RUNS, arm["dir"], "run.json"), encoding="utf-8"))
    m = run["metrics"]
    row = {
        "id": arm["id"],
        "phase": "frozen",
        "file": f"{RUNS}/{arm['dir']}/run.json",
        "summary": arm["summary"],
        "axis": arm["axis"],
        "status": "ok",
        "results": {
            "primary": m["primary"],
            "headline": m["headline"],
            "timing": m["timing"],
        },
        "results_source": f"{RUNS}/{arm['dir']}/run.json",
        "model_family": "ResNet50",
        "data_arena": arm["data_arena"],
        "note": arm["note"],
    }
    if "extra_results" in arm:
        row["results"]["comparable"] = arm["extra_results"]
        row["results"]["warning"] = ("eleven-class macro on 1,391 pictures; use results.comparable "
                                     "for the ten-tag comparison")
    rows.append(row)
    have.add(arm["id"])
    print("added", arm["id"], "primary", m["primary"]["value"])

frozen = reg["data_phase"]["frozen"]
frozen["rows_here"] = sum(1 for r in rows if r.get("phase") == "frozen")
frozen["note"] = ("Seven frozen LP10 rows: baseline, the weighting control, the two 27 November "
                  "augmented arms (discarded for comparison, kept as evidence), the 4 December arm "
                  "of record, and the two 14 December arms (negatives and Clear class). The OOI7 "
                  "detector baseline is recorded in its experiment folder; its row waits on the run "
                  "record from the VM.")
reg["updated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

with open(REG, "w", encoding="utf-8") as fh:
    json.dump(reg, fh, indent=1)
    fh.write("\n")
print("frozen rows_here", frozen["rows_here"], "| total rows", len(rows))
