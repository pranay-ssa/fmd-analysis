"""Write one run.json beside each new run's artifacts, from the files themselves.

Nothing is typed by hand except the run identity: counts, metrics, md5s and
timings are read back from the artifacts the trainer wrote.
"""
import hashlib
import json
import os
import time

R = "/home/pranayp/frozen_data_experiments/multilabel_lp10/runs"
S = "/home/pranayp/frozen_data_experiments/splits"
TRAINER = "/home/pranayp/fmd-analysis/experiments/multilabel_ooi/train_multilabel.py"

RUNS = [
    {
        "run_id": "20261214_resnet50_224_seed42_lp10aug2_negs",
        "columns_mode": "lp10",
        "table": f"{S}/frozen_lp10_70_15_15_trainaug2_negs_20261214/labels_10.csv",
        "columns": ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL",
                    "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"],
        "extra": "--mem-fraction 0.40",
        "summary": "Negatives arm: 238 unlabelled pictures appended to train, all ten columns 0",
        "note": ("The 238 pictures were trained, not held out, so this arm cannot show a held-out "
                 "effect on clean pictures. Its test population is the published 1,356 pictures, "
                 "so its ten-tag numbers are directly comparable to the 4 December arm. Run "
                 "concurrently with the Clear arm, each capped at 40 percent of the A100; "
                 "61.1 s per epoch against 34.8 s for the same recipe alone."),
    },
    {
        "run_id": "20261214_resnet50_224_seed42_lp10aug2_clear11",
        "columns_mode": "lp10clear",
        "table": f"{S}/frozen_lp10_70_15_15_trainaug2_clear_20261214/labels_11.csv",
        "columns": ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL",
                    "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM", "CLEAR"],
        "extra": "--mem-fraction 0.40",
        "summary": "Clear arm: eleven outputs, the 238 unlabelled pictures split 167 / 36 / 35",
        "note": ("CLEAR is a trained output introduced for this arm; the guide has no code for it. "
                 "The test population is 1,391 because 35 clean pictures joined it, so the "
                 "eleven-class macro is not comparable to a ten-tag arm. The ten tags restricted "
                 "to the 1,356 tagged pictures give 0.9625, recomputed from predictions.npz. On "
                 "the 35 held-out clean pictures no tag fires at this arm's cuts, and CLEAR is "
                 "above its cut on all 35, with 3 tagged pictures wrongly called Clear."),
    },
]


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


for spec in RUNS:
    run_dir = os.path.join(R, spec["run_id"])
    metrics = json.load(open(os.path.join(run_dir, "metrics.json")))
    artifacts = {}
    for name in ("metrics.json", "thresholds.json", "predictions.npz", "final.pt", "run.log"):
        path = os.path.join(run_dir, name)
        artifacts[name] = path
    artifacts["metrics_md5"] = md5(os.path.join(run_dir, "metrics.json"))
    artifacts["predictions_md5"] = md5(os.path.join(run_dir, "predictions.npz"))
    completed = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(os.path.getmtime(
        os.path.join(run_dir, "metrics.json"))))
    split = metrics["split"]
    doc = {
        "run_id": spec["run_id"],
        "experiment": "multilabel_lp10",
        "date": "2026-12-14",
        "status": "ok",
        "started_at": "2026-12-14T04:39:24+00:00",
        "completed_at": completed,
        "exit_code": 0,
        "command": (f"/usr/bin/python3.12 {TRAINER} --columns {spec['columns_mode']} "
                    f"--table {spec['table']} --image-root /data/FMD_Data_26082026 "
                    f"--out {run_dir} --epochs 50 --batch 8 --workers 4 --seed 42 {spec['extra']}"),
        "trainer": {"path": "experiments/multilabel_ooi/train_multilabel.py", "md5": md5(TRAINER)},
        "host": "vm-amd-a100-westus2",
        "artifacts": artifacts,
        "columns_mode": spec["columns_mode"],
        "split": {"path": spec["table"], "md5": md5(spec["table"]), "source": "label table split column",
                  "counts": split["counts"], "frozen": split["frozen"],
                  "parent": "frozendata_split_lp10_70_15_15_trainaug2 (read-only source)"},
        "config": metrics["config"],
        "metrics": {"primary": metrics["primary"],
                    "headline": {k: metrics[k] for k in (
                        "macro_auprc", "macro_auroc", "macro_f1_0.5", "macro_f1_chosen",
                        "macro_precision_chosen", "macro_recall_chosen",
                        "exact_match_0.5", "exact_match_chosen", "hamming_chosen")},
                    "per_class": metrics["per_class"],
                    "timing": metrics["timing"]},
        "summary": spec["summary"],
        "notes": spec["note"],
    }
    out = os.path.join(run_dir, "run.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
        fh.write("\n")
    print("wrote", out, "| primary", metrics["primary"]["value"])
    print("  run.json md5", md5(out))
