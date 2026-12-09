"""Numbers for the ten-LP-tag results workbook, recomputed from the saved scores.

The workbook never carries a copied number: every cell comes from this module,
which reads the arms' own `predictions.npz` and `thresholds.json` and recomputes
the counts, the rates, AUPRC and AUROC. `metrics.json` is read only to prove the
recomputation agrees with what the run wrote.

Two arms share this module: the baseline run (original training pictures) and the
augmented run (the same recipe on the original pictures plus synthesized copies of
training-side pictures). Both were scored on the same 1,356 test pictures.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
RUN = HERE.parent / "runs" / "20261126_resnet50_224_seed42" / "results"
RUN_AUG = HERE.parent / "runs" / "20261204_resnet50_224_seed42_lp10aug2" / "results"
SPLIT_DIR = HERE.parent.parent / "splits" / "frozen_70_15_15_20261124_lp10"
AUG_SPLIT_DIR = HERE.parent.parent / "splits" / "frozen_70_15_15_20261124_lp10_trainaug2"
FAIL_CODES = ("P1_NL", "P1_ML")


def average_precision(y_true, y_score) -> float:
    """Copied verbatim from the trainer so the workbook and the run agree exactly.

    The trainer's version does not collapse tied scores into one threshold, which
    is the definition every earlier FMD run was scored with. On this run that
    reads up to 0.003 higher on one tag than a tie-collapsing implementation.
    The verifier proves this copy still reproduces metrics.json.
    """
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


def auroc_score(y_true, y_score) -> float:
    """Rank AUROC with tie averaging; nan when the column is single-sided."""
    y_true = np.asarray(y_true, dtype=np.float64)
    y_score = np.asarray(y_score, dtype=np.float64)
    n_pos = int(y_true.sum())
    n_neg = len(y_true) - n_pos
    if n_pos == 0 or n_neg == 0:
        return float("nan")
    order = np.argsort(y_score, kind="stable")
    sorted_scores = y_score[order]
    ranks = np.empty(len(y_score), dtype=np.float64)
    i = 0
    while i < len(sorted_scores):
        j = i
        while j + 1 < len(sorted_scores) and sorted_scores[j + 1] == sorted_scores[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return float((ranks[y_true == 1].sum() - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg))

NAMES = {
    "P1_MPP": "Missing Primary Package",
    "P1_ML": "Multiple Lens",
    "P2_LOC": "Lens Off Center",
    "P2_DC": "Dirty Camera",
    "P1_NL": "No Lens",
    "P1_FL": "Folded Lens",
    "P2_LD": "Low Dose",
    "P1_COC": "Cavity Off Center",
    "P2_FOV": "View Obstructed",
    "P1_PPM": "Package Misalignment",
}
OUT_OF_SCOPE = [
    ("P1_EBC", "Edge Bottle-Capped"),
    ("P1_LR", "Lens Rupture"),
    ("P1_TL", "Torn Lens"),
    ("P2_BSC", "Bubble Scatter"),
    ("P2_DS", "Dirty Strobe"),
]


def _rates(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return precision, recall, f1


def load(path: Path | None = None) -> dict:
    """Load one arm's saved scores. Defaults to the baseline run."""
    path = RUN if path is None else Path(path)
    predictions = np.load(path / "predictions.npz", allow_pickle=False)
    metrics = json.loads((path / "metrics.json").read_text(encoding="utf-8"))
    thresholds = json.loads((path / "thresholds.json").read_text(encoding="utf-8"))
    columns = [str(c) for c in predictions["columns"]]
    return {"predictions": predictions, "metrics": metrics,
            "thresholds": thresholds, "columns": columns}


def load_augmented() -> dict:
    """Load the augmented run's saved scores."""
    return load(RUN_AUG)


def class_rows(data: dict) -> list[dict]:
    """One row per class, at 0.5 and at the validation-chosen cut."""
    pred = data["predictions"]
    truth = pred["test_true"].astype(int)
    score = pred["test_score"]
    columns = data["columns"]
    n = truth.shape[0]
    rows = []
    for j, column in enumerate(columns):
        cut = float(data["thresholds"]["per_class"][column]["threshold"])
        out = {"code": column, "name": NAMES.get(column, column),
               "actual": int(truth[:, j].sum()),
               "prevalence": float(truth[:, j].mean()),
               "threshold": cut,
               "threshold_source": data["thresholds"]["per_class"][column]["source"]}
        for label, t in (("half", 0.5), ("chosen", cut)):
            p = (score[:, j] >= t).astype(int)
            tp = int(((p == 1) & (truth[:, j] == 1)).sum())
            fp = int(((p == 1) & (truth[:, j] == 0)).sum())
            fn = int(((p == 0) & (truth[:, j] == 1)).sum())
            out[f"predicted_{label}"] = tp + fp
            out[f"tp_{label}"], out[f"fp_{label}"] = tp, fp
            out[f"fn_{label}"], out[f"tn_{label}"] = fn, n - tp - fp - fn
            out[f"precision_{label}"], out[f"recall_{label}"], out[f"f1_{label}"] = _rates(tp, fp, fn)
        out["auprc"] = average_precision(truth[:, j], score[:, j])
        out["auroc"] = auroc_score(truth[:, j], score[:, j])
        out["difference_chosen"] = out["predicted_chosen"] - out["actual"]
        out["difference_half"] = out["predicted_half"] - out["actual"]
        rows.append(out)
    return rows


def macro(rows: list[dict], data: dict) -> dict:
    pred = data["predictions"]
    truth = pred["test_true"].astype(int)
    score = pred["test_score"]
    cut = np.array([row["threshold"] for row in rows])
    half = (score >= 0.5).astype(int)
    chosen = (score >= cut).astype(int)
    truth_count = truth.sum(axis=1)
    pred_count = chosen.sum(axis=1)
    return {
        "test_pictures": int(truth.shape[0]),
        "columns": len(rows),
        "macro_auprc": float(np.mean([r["auprc"] for r in rows])),
        "macro_auroc": float(np.mean([r["auroc"] for r in rows if not np.isnan(r["auroc"])])),
        "macro_precision_0.5": float(np.mean([r["precision_half"] for r in rows])),
        "macro_recall_0.5": float(np.mean([r["recall_half"] for r in rows])),
        "macro_f1_0.5": float(np.mean([r["f1_half"] for r in rows])),
        "macro_precision_chosen": float(np.mean([r["precision_chosen"] for r in rows])),
        "macro_recall_chosen": float(np.mean([r["recall_chosen"] for r in rows])),
        "macro_f1_chosen": float(np.mean([r["f1_chosen"] for r in rows])),
        "exact_match_0.5": float((half == truth).all(axis=1).mean()),
        "exact_match_chosen": float((chosen == truth).all(axis=1).mean()),
        "hamming_0.5": float((half != truth).mean()),
        "hamming_chosen": float((chosen != truth).mean()),
        "actual_tags": int(truth_count.sum()),
        "predicted_tags_0.5": int(half.sum()),
        "predicted_tags_chosen": int(chosen.sum()),
        "pictures_with_count_agreed_0.5": int((half.sum(axis=1) == truth_count).sum()),
        "pictures_with_count_agreed_chosen": int((chosen.sum(axis=1) == truth_count).sum()),
        "mean_absolute_count_error_0.5": float(np.abs(half.sum(axis=1) - truth_count).mean()),
        "mean_absolute_count_error_chosen": float(np.abs(chosen.sum(axis=1) - truth_count).mean()),
        "predicted_count_distribution": {
            "actual": _count_buckets(truth_count),
            "predicted": _count_buckets(pred_count),
            "note": "pictures by number of tags, carried against marked at the chosen thresholds",
        },
        "inference_ms_per_image": data["metrics"]["timing"]["inference_ms_per_image"],
        "seconds_training": data["metrics"]["timing"]["seconds_training"],
        "epochs": data["metrics"]["config"]["epochs"],
    }


def _count_buckets(counts: np.ndarray) -> dict:
    """Pictures grouped by tag count, including the pictures with none."""
    out = {str(n): int((counts == n).sum()) for n in range(0, 6)}
    out["6 or more"] = int((counts >= 6).sum())
    return out


def comparison(rows_base: list[dict], data_base: dict,
               rows_aug: list[dict], data_aug: dict) -> dict:
    """Everything the baseline-against-augmented sheet needs, recomputed.

    The decomposition buckets pictures by whether every tag came out right in
    each run, each run read at its own validation-chosen thresholds. The two
    score files must carry the same test pictures in the same order; anything
    else is a different population and the comparison is refused.
    """
    md5_b = data_base["predictions"]["test_md5"]
    md5_a = data_aug["predictions"]["test_md5"]
    if not np.array_equal(md5_b.astype(str), md5_a.astype(str)):
        raise ValueError("the two runs were scored on different test pictures; refusing to compare")
    base_by = {r["code"]: r for r in rows_base}
    aug_by = {r["code"]: r for r in rows_aug}
    if set(base_by) != set(aug_by):
        raise ValueError("the two runs scored different tag sets")
    per_class = []
    for code, b in base_by.items():
        a = aug_by[code]
        per_class.append({
            "code": code, "name": b["name"],
            "auprc_base": b["auprc"], "auprc_aug": a["auprc"],
            "auprc_change": a["auprc"] - b["auprc"],
            "f1_base": b["f1_chosen"], "f1_aug": a["f1_chosen"],
            "f1_change_pts": (a["f1_chosen"] - b["f1_chosen"]) * 100,
            "recall_base": b["recall_chosen"], "recall_aug": a["recall_chosen"],
            "precision_base": b["precision_chosen"], "precision_aug": a["precision_chosen"],
            "actual": b["actual"],
        })
    per_class.sort(key=lambda r: r["auprc_change"], reverse=True)
    truth = data_base["predictions"]["test_true"].astype(int)
    cuts_b = np.array([r["threshold"] for r in rows_base])
    cuts_a = np.array([r["threshold"] for r in rows_aug])
    pred_b = (data_base["predictions"]["test_score"] >= cuts_b).astype(int)
    pred_a = (data_aug["predictions"]["test_score"] >= cuts_a).astype(int)
    right_b = (pred_b == truth).all(axis=1)
    right_a = (pred_a == truth).all(axis=1)
    decomposition = {
        "both": int((right_b & right_a).sum()),
        "only_base": int((right_b & ~right_a).sum()),
        "only_aug": int((~right_b & right_a).sum()),
        "wrong": int((~right_b & ~right_a).sum()),
        "pictures": int(truth.shape[0]),
    }
    return {"per_class": per_class,
            "macro_base": macro(rows_base, data_base),
            "macro_aug": macro(rows_aug, data_aug),
            "decomposition": decomposition}


def split_rows() -> list[dict]:
    """Per class, the picture count in each side of the split."""
    with open(SPLIT_DIR / "labels_10.csv", newline="", encoding="utf-8") as fh:
        raw = list(csv.DictReader(fh))
    columns = list(NAMES)
    rows = []
    for column in columns:
        row = {"code": column, "name": NAMES[column]}
        for side in ("train", "val", "test"):
            row[side] = sum(int(r[column]) for r in raw if r["split"] == side)
        row["total"] = row["train"] + row["val"] + row["test"]
        rows.append(row)
    counts = {side: sum(1 for r in raw if r["split"] == side) for side in ("train", "val", "test")}
    return rows, counts


def pass_fail(rows_base: list[dict], data_base: dict,
              rows_aug: list[dict], data_aug: dict) -> dict:
    """The lead's lens-only fail rule, recomputed for both runs.

    A picture FAILS when it carries No Lens or Multiple Lens; the other eight
    tags read as other and never fail one. A picture is PREDICTED to fail when
    either fail tag's score passes that tag's validation-chosen threshold, in
    that run. TA accepts a picture carrying no fail tag with none predicted;
    FR wrongly fails one; TR fails a picture that carries a fail tag; FA misses
    one. TAR = TA/(TA+FR), TRR = TR/(TR+FA), FAR = FA/(TR+FA), FRR = FR/(TA+FR).
    """
    out = {}
    for label, rows, data in (("base", rows_base, data_base), ("aug", rows_aug, data_aug)):
        pred = data["predictions"]
        truth = pred["test_true"].astype(int)
        score = pred["test_score"]
        columns = data["columns"]
        idx = {c: columns.index(c) for c in FAIL_CODES}
        cuts = np.array([r["threshold"] for r in rows])
        chosen = (score >= cuts).astype(int)
        fail_truth = truth[:, [idx[c] for c in FAIL_CODES]].max(axis=1)
        fail_pred = chosen[:, [idx[c] for c in FAIL_CODES]].max(axis=1)
        ta = int((~fail_truth.astype(bool) & ~fail_pred.astype(bool)).sum())
        fr = int((~fail_truth.astype(bool) & fail_pred.astype(bool)).sum())
        tr = int((fail_truth.astype(bool) & fail_pred.astype(bool)).sum())
        fa = int((fail_truth.astype(bool) & ~fail_pred.astype(bool)).sum())
        nl = chosen[:, idx["P1_NL"]].astype(bool)
        ml = chosen[:, idx["P1_ML"]].astype(bool)
        fr_mask = (~fail_truth.astype(bool) & fail_pred.astype(bool))
        out[label] = {
            "actual_fail": int(fail_truth.sum()),
            "clean": ta + fr,
            "predicted_fail": int(fail_pred.sum()),
            "ta": ta, "fr": fr, "tr": tr, "fa": fa,
            "tar": ta / (ta + fr) if (ta + fr) else float("nan"),
            "trr": tr / (tr + fa) if (tr + fa) else float("nan"),
            "far": fa / (tr + fa) if (tr + fa) else float("nan"),
            "frr": fr / (ta + fr) if (ta + fr) else float("nan"),
            "drivers": {
                "no_lens_solo": int((fr_mask & nl & ~ml).sum()),
                "multiple_lens_solo": int((fr_mask & ml & ~nl).sum()),
                "both_predicted": int((fr_mask & nl & ml).sum()),
            },
        }
    return out


def split_rows_augmented() -> tuple[list[dict], dict]:
    """Per class, the picture count on the train-augmented split's train side."""
    with open(AUG_SPLIT_DIR / "labels_10.csv", newline="", encoding="utf-8") as fh:
        raw = list(csv.DictReader(fh))
    columns = list(NAMES)
    rows = []
    for column in columns:
        row = {"code": column, "name": NAMES[column]}
        for side in ("train", "val", "test"):
            row[side] = sum(int(r[column]) for r in raw if r["split"] == side)
        rows.append(row)
    counts = {side: sum(1 for r in raw if r["split"] == side) for side in ("train", "val", "test")}
    return rows, counts


def agreement_with_metrics(rows: list[dict], data: dict) -> list[str]:
    """Where the recomputation and the run's metrics.json disagree, if anywhere."""
    wrote = data["metrics"]
    mine = macro(rows, data)
    problems = []
    for key in ("macro_auprc", "macro_auroc", "macro_f1_0.5", "macro_f1_chosen",
                "macro_precision_0.5", "macro_recall_0.5", "exact_match_0.5", "hamming_0.5"):
        if abs(float(wrote[key]) - float(mine[key])) > 1e-9:
            problems.append(f"{key}: workbook {mine[key]} against run {wrote[key]}")
    for row in rows:
        run_row = wrote["per_class"][row["code"]]
        for key in ("test_pictures_actual", "test_pictures_predicted", "auprc",
                    "precision_chosen", "recall_chosen", "f1_chosen"):
            mine_key = {"test_pictures_actual": "actual",
                        "test_pictures_predicted": "predicted_chosen"}.get(key, key)
            if abs(float(run_row[key]) - float(row[mine_key])) > 1e-9:
                problems.append(f"{row['code']} {key}: workbook {row[mine_key]} against run {run_row[key]}")
    return problems
