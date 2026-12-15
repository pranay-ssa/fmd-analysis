"""TAR, FAR, FRR, TRR under the lens-only fail rule: frozen 10-tag baseline vs Clear-11 arm.

Rule: a picture fails when No Lens (P1_NL) or Multiple Lens (P1_ML) is called at the run's
own validation-chosen cut. Everything else passes. Accept = pass.
Cells: TA = truly pass, predicted pass; FR = truly pass, predicted fail
       TR = truly fail, predicted fail; FA = truly fail, predicted pass
Rates: TAR = TA/(TA+FR); FRR = FR/(TA+FR); TRR = TR/(TR+FA); FAR = FA/(TR+FA)
"""
import json
import os
import re

import numpy as np

BASE = "experiments/frozen_data_experiments/multilabel_lp10/runs/20261126_resnet50_224_seed42/results"
CLEAR = ("experiments/frozen_data_experiments/multilabel_lp10/runs/"
         "20261214_resnet50_224_seed42_lp10clear_frozen_gpu/results")
FAIL = ("P1_NL", "P1_ML")


def load(run):
    d = np.load(os.path.join(run, "predictions.npz"), allow_pickle=True)
    m = json.load(open(os.path.join(run, "metrics.json")))
    cols = [str(c) for c in d["columns"]]
    thr = m["thresholds"]["per_class"]
    cut = {c: float(thr[c]["threshold"]) for c in cols}
    return d, cols, cut, m


def cells(true, score, cols, cut):
    ci = {c: i for i, c in enumerate(cols)}
    truly_fail = np.zeros(len(true), dtype=bool)
    pred_fail = np.zeros(len(true), dtype=bool)
    for code in FAIL:
        truly_fail |= true[:, ci[code]] == 1
        pred_fail |= score[:, ci[code]] >= cut[code]
    return {
        "TA": int((~truly_fail & ~pred_fail).sum()),
        "FR": int((~truly_fail & pred_fail).sum()),
        "TR": int((truly_fail & pred_fail).sum()),
        "FA": int((truly_fail & ~pred_fail).sum()),
    }


def rates(c):
    acc = c["TA"] + c["FR"]
    rej = c["TR"] + c["FA"]
    return {
        "TAR": round(100 * c["TA"] / acc, 2),
        "FRR": round(100 * c["FR"] / acc, 2),
        "TRR": round(100 * c["TR"] / rej, 2),
        "FAR": round(100 * c["FA"] / rej, 2),
        "pass_population": acc, "fail_population": rej,
    }


def report(name, c):
    r = rates(c)
    print(f"{name}: TA {c['TA']} FR {c['FR']} TR {c['TR']} FA {c['FA']} | "
          f"pass n={r['pass_population']} fail n={r['fail_population']} | "
          f"TAR {r['TAR']}% FRR {r['FRR']}% TRR {r['TRR']}% FAR {r['FAR']}%")
    return r


def main():
    bd, bcols, bcut, bm = load(BASE)
    print("baseline cut NL", bcut["P1_NL"], "ML", bcut["P1_ML"], "| test rows", len(bd["test_true"]))
    b_cells = cells(bd["test_true"], bd["test_score"], bcols, bcut)
    b_r = report("10 tags, frozen (26 Nov baseline), 1,356 tagged test", b_cells)

    cd, ccols, ccut, cm = load(CLEAR)
    print("clear cut NL", ccut["P1_NL"], "ML", ccut["P1_ML"], "| test rows", len(cd["test_true"]))
    ci = {c: i for i, c in enumerate(ccols)}
    clean_mask = cd["test_true"][:, ci["CLEAR"]] == 1
    tagged_mask = ~clean_mask
    print("clean test rows", int(clean_mask.sum()), "tagged", int(tagged_mask.sum()))

    c_tag = cells(cd["test_true"][tagged_mask], cd["test_score"][tagged_mask], ccols, ccut)
    report("Clear-11, same 1,356 tagged test", c_tag)
    c_all = cells(cd["test_true"], cd["test_score"], ccols, ccut)
    report("Clear-11, all 1,391 test (35 clean added)", c_all)
    clean_c = cells(cd["test_true"][clean_mask], cd["test_score"][clean_mask], ccols, ccut)
    print("Clear-11 on the 35 held-out clean: TA", clean_c["TA"], "FR", clean_c["FR"])

    out = {
        "rule": "lens-only: fail when P1_NL or P1_ML is called at the run's own validation cut",
        "baseline_10_frozen": {"cells": b_cells, "rates": b_r, "rows": len(bd["test_true"]),
                               "cut": {"P1_NL": bcut["P1_NL"], "P1_ML": bcut["P1_ML"]}},
        "clear11_same_1356": {"cells": c_tag, "rates": rates(c_tag), "rows": int(tagged_mask.sum()),
                              "cut": {"P1_NL": ccut["P1_NL"], "P1_ML": ccut["P1_ML"]}},
        "clear11_all_1391": {"cells": c_all, "rates": rates(c_all), "rows": len(cd["test_true"]),
                             "cut": {"P1_NL": ccut["P1_NL"], "P1_ML": ccut["P1_ML"]}},
        "clear11_clean35": {"cells": clean_c, "rows": int(clean_mask.sum()),
                            "cut": {"P1_NL": ccut["P1_NL"], "P1_ML": ccut["P1_ML"]}},
        "split_counts": {
            "train": int(cm["split"]["counts"]["train"]),
            "validation": int(cm["split"]["counts"]["val"]),
            "test": int(cm["split"]["counts"]["test"]),
        },
    }
    val_clean = int((cd["val_true"][:, ci["CLEAR"]] == 1).sum())
    test_clean = int(clean_mask.sum())
    run_log = open(os.path.join(CLEAR, "run.log"), encoding="utf-8").read()
    match = re.search(r"CLEAR=(\d+)", run_log)
    if match is None:
        raise ValueError("CLEAR training count not found in run.log")
    train_clean = int(match.group(1))
    out["no_label_counts"] = {
        "train": train_clean,
        "validation": val_clean,
        "test": test_clean,
        "train_and_validation": train_clean + val_clean,
        "total": train_clean + val_clean + test_clean,
    }
    os.makedirs("reports/clear_tag_rates_20261215", exist_ok=True)
    with open("reports/clear_tag_rates_20261215/rates.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
        fh.write("\n")
    print("wrote reports/clear_tag_rates_20261215/rates.json")


if __name__ == "__main__":
    main()
