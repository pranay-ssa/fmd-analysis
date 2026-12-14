"""Re-score the 26 November frozen baseline on the post-ruling frozen labels.

Its predictions are keyed by test picture md5 and its thresholds live inside its
metrics.json, so the same scores can be read against the current labels with no
retraining. Prints the pre-ruling numbers, the post-ruling numbers, and the shift.
"""
import csv
import json
import os

import numpy as np
from sklearn.metrics import average_precision_score

RUN = "/home/pranayp/frozen_data_experiments/multilabel_lp10/runs/20261126_resnet50_224_seed42_copy"
TABLE = "/data/FMD_Data_26082026/frozen_data_20261117/splits/frozendata_split_lp10_70_15_15/labels_10.csv"


def main():
    pred = np.load(os.path.join(RUN, "predictions.npz"), allow_pickle=True)
    score, md5s = pred["test_score"], [str(m) for m in pred["test_md5"]]
    cols = [str(c) for c in pred["columns"]]
    metrics = json.load(open(os.path.join(RUN, "metrics.json")))
    thr = metrics["thresholds"]["per_class"]

    labels = {r["md5"]: r for r in csv.DictReader(open(TABLE, newline="", encoding="utf-8"))
              if r["split"] == "test"}
    missing = [m for m in md5s if m not in labels]
    assert not missing, f"{len(missing)} test pictures absent from the frozen table"
    truth = np.array([[int(labels[m][c]) for c in cols] for m in md5s])

    print(f"test pictures {len(md5s)} | reported pre-ruling macro AP {metrics['macro_auprc']:.4f}")
    print(f"{'column':8s} {'pre':>7s} {'post':>7s} {'shift':>7s} {'pos old':>7s} {'pos new':>7s}")
    aps = []
    for j, c in enumerate(cols):
        ap = average_precision_score(truth[:, j], score[:, j])
        aps.append(ap)
        old = metrics["per_class"][c]["auprc"]
        print(f"{c:8s} {old:7.4f} {ap:7.4f} {ap - old:+7.4f} "
              f"{metrics['per_class'][c]['test_pictures_actual']:7d} {int(truth[:, j].sum()):7d}")
    print(f"macro    {metrics['macro_auprc']:7.4f} {np.mean(aps):7.4f} "
          f"{np.mean(aps) - metrics['macro_auprc']:+7.4f}")

    cuts = np.array([thr[c]["threshold"] for c in cols])
    for name, preds in (("own cuts", (score >= cuts).astype(int)),
                        ("0.50", (score >= 0.5).astype(int))):
        print(f"exact at {name}, post-ruling labels: {(preds == truth).all(axis=1).mean():.4f}")


if __name__ == "__main__":
    main()
