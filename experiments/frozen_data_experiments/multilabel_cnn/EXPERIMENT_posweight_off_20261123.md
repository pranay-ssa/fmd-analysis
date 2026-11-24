---
title: Unweighted arm on the frozen 17 columns
date: 2026-11-23
type: experiment
status: active
where: experiments/frozen_data_experiments/multilabel_cnn/EXPERIMENT_posweight_off_20261123.md
---

# Unweighted arm on the frozen 17 columns

## The question

The frozen run trained with `pos_weight` on, which is the default for the frozen17 column set. Is the
weighting earning its place, or would plain BCE do as well or better on the same split?

This is the first continuation arm after the frozen run. It is a single-variable ablation, not a new
protocol, and it does not change anything the report has already quoted.

## What changes

One thing: the loss.

| Setting | Frozen run (baseline) | This arm |
|---|---|---|
| Loss | `BCEWithLogitsLoss` with inverse-frequency `pos_weight`, train split only | `BCEWithLogitsLoss`, no `pos_weight` |
| Columns | frozen17 | frozen17 |
| Split | `split.csv` md5 `31a41925e0c349608ff77bf24d801585` | same file |
| Labels | `labels_17.csv` md5 `0d76b29097bc3a95e1b4bb14e9c172cb` | same file |
| Architecture, size, batch, epochs, lr, seed | ResNet-50, 224, 8, 50, 1e-4 SGD, 42 | identical |

Baseline to beat, from the frozen run: macro AUPRC 0.8423, macro AUROC 0.9624, macro F1 0.8040 at 0.5 and
0.8187 at the validation-chosen cuts.

## Why this arm

The weighting exists to stop the rare classes being drowned. The frozen run's weakest classes at the
chosen cuts are Wet Package (F1 44.6), Fiber (49.8), Foreign Matter (60.7) and Extraneous Polymer (69.7).
Weighting trades precision for recall on exactly those classes, and macro AUPRC does not necessarily
reward that trade: AUPRC is computed from scores, so a loss that lifts recall by lowering all scores
evenly can leave it flat.

So the arm prices the lever: if unweighted is equal or better, the weighting is costing calibration for
nothing. If unweighted is worse, the weighting stays and we now know what it buys.

## Expected direction, written before the run

- Precision should rise on the rare classes, recall should fall.
- Macro F1 at a fixed 0.5 should fall, because fewer positives cross the line.
- Macro AUPRC should move little. A move beyond about 0.01 is the interesting case.
- The Bubble and Cluster columns should barely move, because they are not rare.

## Decision rule

One seed per arm, so a difference under about 0.005 in macro AUPRC is not attributable. The seed-noise
floor is not measured yet; that is the next arm (seed 43 on the baseline), and until it exists any
verdict below 0.01 is provisional.

- Unweighted higher by more than 0.01: weighting does not earn its place on this column set; switch the
  default to off.
- Within 0.01 either way: keep weighting, record that it is a wash on macro AUPRC, and report the
  precision/recall trade instead.
- Unweighted lower by more than 0.01: keep weighting, and state what it buys by class.

## Cost and artefacts

- One run, about 27 minutes on the A100, after checking the GPU is idle (shared box, one job at a time).
- Run folder: `frozen_data_experiments/multilabel_cnn/runs/20261123_resnet50_224_seed42_posweight_off`.
- Launch script: `vm/drivers/launch_frozen17_posweight_off.sh`, piped over SSH.
- The trainer writes `metrics.json`, `thresholds.json`, `predictions.npz` and `run.log`. `run.json` for
  this family is still the runner's to write; no CNN run in this family has one yet.
