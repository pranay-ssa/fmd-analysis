"""Read both arms' results: headline, per class, and the like-for-like read.

The Clear arm's test set carries 35 clean pictures, so its eleven-class macro is
a different population from the negatives arm. This prints:
  - each arm's headline and per-class table as the trainer wrote it
  - the Clear arm's ten-tag macro on the same 1,356 tagged test pictures
  - how many of the Clear arm's 35 held-out clean pictures fire any tag
  - CLEAR's own average precision on those 35
"""
import json
import os

import numpy as np
from sklearn.metrics import average_precision_score

R = "/home/pranayp/frozen_data_experiments/multilabel_lp10/runs"
ARMS = {"negs": "20261214_resnet50_224_seed42_lp10aug2_negs",
        "clear11": "20261214_resnet50_224_seed42_lp10aug2_clear11"}


def show(name, folder):
    m = json.load(open(os.path.join(R, folder, "metrics.json")))
    print(f"\n===== {name}: {folder}")
    print(f"test pictures {m['rows']} | macro AUPRC {m['macro_auprc']:.4f} | "
          f"AUROC {m['macro_auroc']:.4f} | F1@chosen {m['macro_f1_chosen']:.4f} | "
          f"P {m['macro_precision_chosen']:.4f} R {m['macro_recall_chosen']:.4f} | "
          f"exact {m.get('exact_match_chosen', float('nan')):.4f}")
    print(f"{'column':8s} {'n':>4s} {'AUPRC':>6s} {'P':>6s} {'R':>6s} {'FP':>4s} {'FN':>4s}")
    for c, v in m["per_class"].items():
        print(f"{c:8s} {v['test_pictures_actual']:4d} {v['auprc']:6.3f} "
              f"{v['precision_chosen']:6.3f} {v['recall_chosen']:6.3f} "
              f"{v['fp_chosen']:4d} {v['fn_chosen']:4d}")
    return m


negs = show("negatives arm", ARMS["negs"])
clr = show("Clear arm", ARMS["clear11"])

# --- like for like: the ten tags on the tagged pictures only
d = np.load(os.path.join(R, ARMS["clear11"], "predictions.npz"), allow_pickle=True)
true = d["test_true"]
score = d["test_score"]
cols = [str(c) for c in d["columns"]]
clear_at = cols.index("CLEAR")
tagged = true[:, clear_at] == 0
print(f"\n--- Clear arm on the same population as the negatives arm ({int(tagged.sum())} tagged pictures)")
aps = []
for j, c in enumerate(cols[:10]):
    ap = average_precision_score(true[tagged, j], score[tagged, j])
    aps.append(ap)
    print(f"  {c:8s} AUPRC {ap:.4f}")
print(f"  ten-tag macro AUPRC on tagged pictures: {np.mean(aps):.4f}")

# --- the held-out clean pictures
clean = ~tagged
thr = json.load(open(os.path.join(R, ARMS["clear11"], "thresholds.json")))["per_class"]
cuts = np.array([thr[c]["threshold"] for c in cols])
fired_any = (score[clean, :10] >= cuts[:10]).any(axis=1)
clear_yes = score[clean, clear_at] >= cuts[clear_at]
print(f"\n--- Clear arm, {int(clean.sum())} held-out clean test pictures")
print(f"  fire at least one of the ten tags at this arm's cuts: {int(fired_any.sum())}")
print(f"  CLEAR above its cut {cuts[clear_at]:.2f}: {int(clear_yes.sum())}")
print(f"  CLEAR average precision on these 35: "
      f"{average_precision_score(np.ones(int(clean.sum())), score[clean, clear_at]):.4f}")
print(f"  CLEAR threshold picked at: {cuts[clear_at]:.2f}")
