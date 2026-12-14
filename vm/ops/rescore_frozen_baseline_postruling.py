"""Matched reference: re-score the 26 November frozen baseline on the post-ruling labels.

Its saved predictions are keyed by test picture md5, so the same scores can be read
against the current frozen table's labels without retraining. Prints the pre-ruling
numbers the run reported, the post-ruling numbers on the same scores, and the shift.
"""
import csv
import json
import os

import numpy as np
from sklearn.metrics import average_precision_score

RUN = "/home/pranayp/frozen_data_experiments/multilabel_lp10/runs/20261126_resnet50_224_seed42"
TABLE = "/data/FMD_Data_26082026/frozen_data_20261117/splits/frozendata_split_lp10_70_15_15/labels_10.csv"


def main():
    pred = np.load(os.path.join(RUN, "results", "predictions.npz"), allow_pickle=True)
    score, md5s = pred["test_score"], [str(m) for m in pred["test_md5"]]
    cols = [str(c) for c in pred["columns"]]
    thr = json.load(open(os.path.join(RUN, "results", "thresholds.json")))["per_class"]

    labels = {r["md5"]: r for r in csv.DictReader(open(TABLE, newline="", encoding="utf-8"))
              if r["split"] == "test"}
    missing = [m for m in md5s if m not in labels]
    assert not missing, f"{len(missing)} test pictures absent from the frozen table"
    truth = np.array([[int(labels[m][c]) for c in cols] for m in md5s])

    metrics = json.load(open(os.path.join(RUN, "results", "metrics.json")))
    print(f"test pictures {len(md5s)} | reported pre-ruling macro AP "
          f"{metrics['macro_auprc']:.4f}")
    print(f"{'column':8s} {'pre-ruling':>10s} {'post-ruling':>11s} {'shift':>7s} "
          f"{'pos old':>7s} {'pos new':>7s}")
    aps = []
    for j, c in enumerate(cols):
        ap = average_precision_score(truth[:, j], score[:, j])
        aps.append(ap)
        old = metrics["per_class"][c]["auprc"]
        old_pos = metrics["per_class"][c]["test_pictures_actual"]
        print(f"{c:8s} {old:10.4f} {ap:11.4f} {ap - old:+7.4f} {old_pos:7d} "
              f"{int(truth[:, j].sum()):7d}")
    print(f"macro    {metrics['macro_auprc']:10.4f} {np.mean(aps):11.4f} "
          f"{np.mean(aps) - metrics['macro_auprc']:+7.4f}")

    cuts = np.array([thr[c]["threshold"] for c in cols])
    pred_b = (score >= cuts).astype(int)
    print(f"exact at the run's own cuts, post-ruling labels: "
          f"{(pred_b == truth).all(axis=1).mean():.4f}")
    print(f"exact at 0.50, post-ruling labels: "
          f"{(score >= 0.5).astype(int).__eq__(truth).all(axis=1).mean():.4f}")


if __name__ == "__main__":
    main()
