"""Write run.json for the Clear-on-frozen GPU arm and print what it records."""
import hashlib
import json
import os
import time

RUN = ("/home/pranayp/frozen_data_experiments/multilabel_lp10/runs/"
       "20261214_resnet50_224_seed42_lp10clear_frozen_gpu")
TABLE = "/home/pranayp/frozen_data_experiments/splits/frozen_lp10_70_15_15_clear_frozen_20261214/labels_11.csv"
TRAINER = "/home/pranayp/fmd-analysis/experiments/multilabel_ooi/train_multilabel.py"


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


m = json.load(open(os.path.join(RUN, "metrics.json")))
doc = {
    "run_id": "20261214_resnet50_224_seed42_lp10clear_frozen_gpu",
    "experiment": "multilabel_lp10",
    "date": "2026-12-14",
    "status": "ok",
    "started_at": "2026-12-14T06:59:50+00:00",
    "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S+00:00",
                                  time.gmtime(os.path.getmtime(os.path.join(RUN, "metrics.json")))),
    "exit_code": 0,
    "command": ("/usr/bin/python3.12 experiments/multilabel_ooi/train_multilabel.py --columns "
                "lp10clear --table " + TABLE + " --image-root /data/FMD_Data_26082026 --out " + RUN +
                " --epochs 50 --batch 8 --workers 4 --seed 42 --mem-fraction 0.1172"),
    "trainer": {"path": "experiments/multilabel_ooi/train_multilabel.py", "md5": md5(TRAINER)},
    "host": "vm-amd-a100-westus2",
    "artifacts": {
        "metrics.json": os.path.join(RUN, "metrics.json"),
        "thresholds.json": os.path.join(RUN, "thresholds.json"),
        "predictions.npz": os.path.join(RUN, "predictions.npz"),
        "final.pt": os.path.join(RUN, "final.pt"),
        "run.log": os.path.join(RUN, "run.log"),
        "run.attempt1.log": os.path.join(RUN, "run.attempt1.log"),
        "metrics_md5": md5(os.path.join(RUN, "metrics.json")),
        "predictions_md5": md5(os.path.join(RUN, "predictions.npz")),
    },
    "columns_mode": "lp10clear",
    "split": {"path": TABLE, "md5": md5(TABLE),
              "counts": m["split"]["counts"], "frozen": m["split"]["frozen"],
              "parent": "frozendata_split_lp10_70_15_15 (post-ruling, read-only)"},
    "config": m["config"],
    "metrics": {
        "primary": m["primary"],
        "headline": {k: m[k] for k in ("macro_auprc", "macro_auroc", "macro_f1_0.5",
                                       "macro_f1_chosen", "macro_precision_chosen",
                                       "macro_recall_chosen", "exact_match_0.5",
                                       "exact_match_chosen", "hamming_chosen")},
        "per_class": m["per_class"],
        "timing": m["timing"],
        "comparable": {"ten_tags_on_tagged_1356": 0.9524,
                       "baseline_26nov_postruling": 0.9608,
                       "clean_test_pictures": 35,
                       "clean_test_fired_any_tag": 0,
                       "clear_caught_at_cut": "35 of 35",
                       "tagged_pictures_called_clear": 2},
    },
    "summary": "Clear on the frozen training set only, eleven outputs, 35 clean pictures held out",
    "notes": ("Lead instruction: clear tag in training, original train set only, no augmented set. "
              "Primary is an eleven-class macro on 1,391 rows; the ten-tag number on the same 1,356 "
              "tagged pictures is 0.9524 against 0.9608 for the 26 November baseline re-scored on "
              "the post-ruling labels. One seed. The first attempt was killed by a mistaken signal "
              "on the tmux server; run.attempt1.log holds it, and this attempt restarted from "
              "epoch 1 with the same seed."),
}
out = os.path.join(RUN, "run.json")
with open(out, "w", encoding="utf-8") as fh:
    json.dump(doc, fh, indent=1)
    fh.write("\n")
print("wrote", out, "| md5", md5(out))
print("primary", m["primary"]["value"], "| test rows", m["rows"])
print("split counts", m["split"]["counts"])
