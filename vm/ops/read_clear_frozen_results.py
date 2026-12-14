"""Read the Clear-on-frozen arm: eleven-class headline, ten tags on the tagged
pictures (the like-for-like population), and the 35 held-out clean pictures.
"""
import json
import os

import numpy as np
from sklearn.metrics import average_precision_score

RUN = ("/home/pranayp/frozen_data_experiments/multilabel_lp10/runs/"
       "20261214_resnet50_224_seed42_lp10clear_frozen_gpu")


def main():
    m = json.load(open(os.path.join(RUN, "metrics.json")))
    print(f"test pictures {m['rows']} | eleven-class macro AUPRC {m['macro_auprc']:.4f} | "
          f"AUROC {m['macro_auroc']:.4f} | F1@cut {m['macro_f1_chosen']:.4f} | "
          f"P {m['macro_precision_chosen']:.4f} R {m['macro_recall_chosen']:.4f} | "
          f"exact@cut {m.get('exact_match_chosen', float('nan')):.4f}")
    print(f"{'column':8s} {'n':>4s} {'AUPRC':>6s} {'P':>6s} {'R':>6s} {'FP':>4s} {'FN':>4s}")
    for c, v in m["per_class"].items():
        print(f"{c:8s} {v['test_pictures_actual']:4d} {v['auprc']:6.3f} "
              f"{v['precision_chosen']:6.3f} {v['recall_chosen']:6.3f} "
              f"{v['fp_chosen']:4d} {v['fn_chosen']:4d}")

    d = np.load(os.path.join(RUN, "predictions.npz"), allow_pickle=True)
    true, score = d["test_true"], d["test_score"]
    cols = [str(c) for c in d["columns"]]
    thr = json.load(open(os.path.join(RUN, "thresholds.json")))["per_class"]
    cuts = np.array([thr[c]["threshold"] for c in cols])
    ci = cols.index("CLEAR")
    tagged = true[:, ci] == 0
    clean = ~tagged
    pred = (score >= cuts).astype(int)

    aps = [average_precision_score(true[tagged, j], score[tagged, j]) for j in range(10)]
    print(f"\nten tags on the same {int(tagged.sum())} tagged pictures: macro AUPRC {np.mean(aps):.4f}")
    print("  " + " ".join(f"{c} {a:.3f}" for c, a in zip(cols[:10], aps)))
    print(f"exact on those tagged rows: {(pred[tagged, :10] == true[tagged, :10]).all(axis=1).mean():.4f}")
    print(f"\n{int(clean.sum())} held-out clean pictures: "
          f"any tag fired {int(pred[clean, :10].any(axis=1).sum())}, "
          f"CLEAR above its cut {int(pred[clean, ci].sum())} of {int(clean.sum())} "
          f"(cut {cuts[ci]:.2f})")
    print(f"tagged pictures wrongly called CLEAR: {int(pred[tagged, ci].sum())}")
    print(f"CLEAR AUPRC over the {m['rows']} test rows: {m['per_class']['CLEAR']['auprc']:.4f}")
    print(f"thresholds: " + ", ".join(f"{c} {cuts[i]:.2f}" for i, c in enumerate(cols)))


if __name__ == "__main__":
    main()
