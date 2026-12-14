"""Like-for-like exact match and threshold context for the two arms."""
import json
import os

import numpy as np

R = "/home/pranayp/frozen_data_experiments/multilabel_lp10/runs"
ARMS = {"negs": "20261214_resnet50_224_seed42_lp10aug2_negs",
        "clear11": "20261214_resnet50_224_seed42_lp10aug2_clear11"}


def arm(folder):
    d = np.load(os.path.join(R, folder, "predictions.npz"), allow_pickle=True)
    true, score = d["test_true"], d["test_score"]
    cols = [str(c) for c in d["columns"]]
    thr = json.load(open(os.path.join(R, folder, "thresholds.json")))["per_class"]
    cuts = np.array([thr[c]["threshold"] for c in cols])
    return true, score, cols, cuts


t, s, cols, cuts = arm(ARMS["clear11"])
pred = (s >= cuts).astype(int)
tagged = t[:, cols.index("CLEAR")] == 0
print(f"clear arm: exact all rows      {(pred == t).all(axis=1).mean():.4f} ({len(t)} rows)")
print(f"clear arm: exact tagged rows   {(pred[tagged, :10] == t[tagged, :10]).all(axis=1).mean():.4f} "
      f"({int(tagged.sum())} rows)")
print(f"clear arm: tagged rows called CLEAR {int(pred[tagged, cols.index('CLEAR')].sum())}")
print(f"clear arm: clean rows with any tag {int(pred[~tagged, :10].any(axis=1).sum())} of {int((~tagged).sum())}")

t2, s2, cols2, cuts2 = arm(ARMS["negs"])
pred2 = (s2 >= cuts2).astype(int)
print(f"negs arm:  exact rows          {(pred2 == t2).all(axis=1).mean():.4f} ({len(t2)} rows)")

fl = "P1_FL"
print(f"FL threshold: negs {dict(zip(cols2, cuts2))[fl]:.2f} | clear {dict(zip(cols, cuts))[fl]:.2f}")
print(f"FL AUPRC:     negs {0.783:.3f} | clear 0.781 | aug2 0.801")
