---
title: Results
date: 2026-11-20
type: reference
status: superseded
where: experiments/frozen_data_experiments/multilabel_cnn/results/README.md
---

# Results

> **Superseded 2026-12-07.** This workbook has not been rebuilt since 20 November
> and fails both its verifier and the hygiene checker, so it is not quoted. The
> current record for this head is `../multilabel_lp10/results/frozen_lp10_results.xlsx`.
> The run itself is unchanged and its numbers still stand in
> `../runs/20261119_resnet50_224_seed42/results/`; only the workbook is retired.

Pulled from the VM after the frozen 17-class run. No weights.

The copied run files are in `../runs/20261119_resnet50_224_seed42/results/`:

- `metrics.json`
- `predictions.npz`
- `thresholds.json`
- `run.log`
- `watcher.log`
- `watcher_status.json`

The review workbook is `frozen_multilabel_results.xlsx`. It has 11 sheets: Read me, Summary, Pass fail, Pass images, Per class, Class split, Selected thresholds, Threshold rule, Scope and exclusions, Method, Definitions. It is built by `build_workbook.py` and checked by `verify_workbook.py` (7,385 checks). `workbook_data.py` is the shared data layer; it recomputes AUROC, the pass/fail counts, the pass-image tables and the per-class split counts from the saved test scores, labels and size tags.

The workbook's main table uses a 0.5 threshold. The validation-chosen cuts are on a separate sheet and are provisional.
