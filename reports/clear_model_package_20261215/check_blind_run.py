"""Compare the blind GPU predictions with the run's saved test record.

Usage:
    env -u PYTHONPATH .venv/Scripts/python.exe reports/clear_model_package_20261215/check_blind_run.py
"""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "experiments/frozen_data_experiments/multilabel_lp10/runs/20261214_resnet50_224_seed42_lp10clear_frozen_gpu"
BLIND = ROOT / "reports/clear_model_package_20261215/blind_test_20261215/blind_test_predictions.csv"
ROOT_IMG = "/data/FMD_Data_26082026/"


def average_precision(y_true, y_score):
    y_true = np.asarray(y_true, dtype=np.float64)
    y_score = np.asarray(y_score, dtype=np.float64)
    n_pos = y_true.sum()
    if n_pos == 0:
        return float("nan")
    order = np.argsort(-y_score, kind="stable")
    hits = y_true[order]
    tp = np.cumsum(hits)
    precision = tp / np.arange(1, len(hits) + 1)
    recall = tp / n_pos
    delta = np.diff(np.concatenate([[0.0], recall]))
    return float((delta * precision).sum())


def main():
    bl = np.load(RUN / "results/predictions.npz", allow_pickle=True)
    m = json.loads((RUN / "results/metrics.json").read_text(encoding="utf-8"))
    cols = [str(c) for c in bl["columns"]]
    thr = {c: float(m["thresholds"]["per_class"][c]["threshold"]) for c in cols}
    rows = list(csv.DictReader(open(BLIND, encoding="utf-8")))

    print("rows", len(rows), "columns", len(rows[0]))
    expected = ["image_path"] + [x for c in cols for x in (c, c + "_flag")]
    print("schema ok", list(rows[0].keys()) == expected)
    print("order ok", all(r["image_path"] == ROOT_IMG + str(p)
                         for r, p in zip(rows, bl["test_image_path"])))

    score = np.array([[float(r[c]) for c in cols] for r in rows], dtype=np.float64)
    flag = np.array([[int(r[c + "_flag"]) for c in cols] for r in rows], dtype=int)
    truth = (bl["test_true"] >= 0.5).astype(int)
    saved = bl["test_score"].astype(np.float64)
    diff = np.abs(score - saved)
    print("score diff vs saved: max %.4f mean %.5f p99 %.4f"
          % (diff.max(), diff.mean(), np.quantile(diff, 0.99)))
    mism = int(sum(int((flag[:, j] != (saved[:, j] >= thr[c]).astype(int)).sum())
                   for j, c in enumerate(cols)))
    print("flag mismatches vs saved (all classes):", mism)

    per = m["per_class"]
    exact_ok = True
    for j, c in enumerate(cols):
        f, t = flag[:, j], truth[:, j]
        tp = int(((f == 1) & (t == 1)).sum())
        fp = int(((f == 1) & (t == 0)).sum())
        fn = int(((f == 0) & (t == 1)).sum())
        prec = tp / (tp + fp) if tp + fp else float("nan")
        rec = tp / (tp + fn) if tp + fn else float("nan")
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        ok = (int(f.sum()) == int(per[c]["fired_chosen"]) and abs(f1 - per[c]["f1_chosen"]) < 1e-9
              and abs(prec - per[c]["precision_chosen"]) < 1e-9
              and abs(rec - per[c]["recall_chosen"]) < 1e-9)
        exact_ok &= ok
        ap = average_precision(t, score[:, j])
        print("%-7s fired %4d/%4d  f1 %.4f/%.4f  auprc %.4f/%.4f  %s"
              % (c, int(f.sum()), int(per[c]["fired_chosen"]), f1, per[c]["f1_chosen"],
                 ap, per[c]["auprc"], "ok" if ok else "DIFF"))
    exact = float((flag == truth).all(axis=1).mean())
    ham = float((flag != truth).mean())
    macro_f1 = float(np.mean([2 * ((flag[:, j] & truth[:, j]).sum())
                              / max(1, (flag[:, j].sum() + truth[:, j].sum()))
                              for j in range(len(cols))]))
    macro_ap = float(np.mean([average_precision(truth[:, j], score[:, j])
                              for j in range(len(cols))]))
    print("exact match %.4f/%.4f  hamming %.4f/%.4f  macro f1 %.4f/%.4f  macro auprc %.4f/%.4f"
          % (exact, m["exact_match_chosen"], ham, m["hamming_chosen"], macro_f1,
             m["macro_f1_chosen"], macro_ap, m["macro_auprc"]))
    fail_cols = [cols.index("P1_NL"), cols.index("P1_ML")]
    pred_fail = flag[:, fail_cols].any(axis=1)
    true_fail = truth[:, fail_cols].any(axis=1)
    TA = int((~pred_fail & ~true_fail).sum())
    FR = int((pred_fail & ~true_fail).sum())
    TR = int((pred_fail & true_fail).sum())
    FA = int((~pred_fail & true_fail).sum())
    print("pass/fail: TA %d FR %d TR %d FA %d" % (TA, FR, TR, FA))
    print("TAR %.2f FRR %.2f TRR %.2f FAR %.2f"
          % (100 * TA / (TA + FR), 100 * FR / (TA + FR),
             100 * TR / (TR + FA), 100 * FA / (TR + FA)))
    print("per-class f1/precision/recall/fired all ok:", exact_ok)


if __name__ == "__main__":
    main()
