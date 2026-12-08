---
title: Experiment 2 part 1 - multilabel CNN on the ten LP tags
date: 2026-11-26
type: experiment
status: active
where: experiments/frozen_data_experiments/multilabel_lp10/README.md
---

# Experiment 2 part 1: the ten LP tags

## Question

Can one multilabel CNN learn the ten lens-presentation tags on the 24 November split, and how well
does each tag separate on pictures the model has not seen? Per class: how many pictures carry the
tag, how many the model predicts, and the precision, recall, F1, AUPRC and AUROC behind those two
counts.

This arm answers the LP head only. It carries no object column, no size gate and no pass/fail
verdict; the verdict needs the object head and is Experiment 2 part 2.

## Population

| Item | Pictures |
|---|---:|
| Rows in the LP head split | 9,199 |
| Train | 6,446 |
| Validation | 1,397 |
| Test | 1,356 |

The rows are the pictures that carry at least one LP tag. They are a subset of the 17-column
assignment: a picture keeps the split it already had, and rows with no LP tag are dropped. The test
pictures are therefore the same pictures the 17-column run scored, restricted to those with an LP
tag, so a difference against that run is the model, not the split.

One join fact to keep: the 19 November 17-column run scored only 213 of these 1,356 test pictures,
because it ran on the earlier assignment. Its saved scores cannot stand in for an object head on this
split. A pass/fail join needs a 24 November object model, which is part 2.

## Columns

```
P1_MPP  P1_ML  P2_LOC  P2_DC  P1_NL  P1_FL  P2_LD  P1_COC  P2_FOV  P1_PPM
```

Five LP classes stay out of the label space because each is under the 200-picture cut:
P1_EBC (Edge Bottle-Capped), P1_LR (Lens Rupture), P1_TL (Torn Lens), P2_BSC (Bubble Scatter) and
P2_DS (Dirty Strobe).

## Split

`experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124_lp10/`. Label table
`labels_10.csv`, described by its own `meta.json`; the trainer asserts the split counts and every
column total against that file on each run. The copy the run reads is the published one on the box,
`/data/FMD_Data_26082026/frozen_data_20261117/splits/frozendata_split_lp10_70_15_15/`, whose
`labels_10.csv` and `split.csv` md5 to the same values as the repository copy
(`3a6b04eed104dc40ee16f6a8cfd20236` and `1fdfe53924f75401992d62149928b025`). A published folder is
never edited. The assignment is the 24 November 70/15/15 split, seed 42, so no model trained on the
19 November split is comparable with this one.

## Recipe

Unchanged from Experiment 1 and the frozen 17-column run: ResNet-50, 224 px, `BCEWithLogitsLoss`
with inverse-frequency `pos_weight` on the train split only, SGD 1e-4 momentum 0.9 Nesterov, weight
decay 1e-4, batch 8, 50 epochs, seed 42, no early stopping. Thresholds are chosen per class on the
validation split over the 0.05 to 0.95 grid, maximum F1, ties to the higher cut, and a class with
fewer than 10 validation positives keeps 0.5. The test split is read once.

## What this arm reports

Per class, at 0.5 and at the validation-chosen cut:

- test pictures carrying the tag (actual) and test pictures predicted to carry it,
- TP, FP, FN and TN behind those two counts,
- precision, recall and F1,
- AUPRC and AUROC from the saved scores.

Picture level over the same ten columns: exact match, Hamming distance, the total number of tags
carried against the number predicted, and the mean absolute difference in tags per picture. The
headline is macro AUPRC over the ten columns, the metric of record for Experiment 1. Counts come
first; rates are derived from them.

No pass/fail block. A verdict cannot be computed from a lens-only head, and the skill's stand on
that is explicit: an arm without the object columns is not decided.

## Expected direction, written before the run

- The four common tags (P2_LD 2,124 pictures, P2_DC 1,991, P2_LOC 1,570, P1_ML 1,514) should land
  near the same per-class AUPRC as the 17-column run's lens block, because their pictures and
  thresholds are unchanged.
- The thin tag is P2_FOV at 222 pictures (33 test). Its AUPRC is a direction, not a number to
  compare; expect a wide interval.
- Macro AUPRC over ten lens columns should read higher than the 17-column macro only because the
  object columns are gone, not because the model improved. The two macros are not a comparison; the
  per-class lens rows are.
- Dropping the 4,579 object-only pictures removes negatives the 17-column model saw, so a tag that
  co-occurs with objects may score slightly differently. That is a population effect and is named
  as one if it appears.

## Decision rule

One seed, and the seed-noise floor on this split is not measured. A per-class AUPRC move under
about 0.01 against the 17-column lens row is not attributed to the label space. The result that
matters for part 1 is the level, not a delta: per-class recall on the tags the line must catch, and
the predicted-to-actual count beside it.

## Results, first run

Trained 26 November, 50 epochs in 18.3 minutes, no errors. Test read once, on 1,356 pictures carrying
1,804 tags.

| Measure | At 0.50 | At the chosen cut per tag |
|---|---:|---:|
| Precision, average over the ten tags | 87.8 | 90.8 |
| Recall, average over the ten tags | 97.1 | 94.6 |
| F1, average over the ten tags | 91.7 | 92.4 |
| Tags predicted (carried: 1,804) | 1,941 | 1,865 |
| Pictures whose tag count came out right | 1,161 | 1,173 |
| All ten tags right on the picture | 84.7 | 85.2 |

Macro AUPRC 0.9618, macro AUROC 0.9951. Inference 3.19 ms per picture.

Per tag, AUPRC: Missing Primary Package 1.000, Cavity Off Center 0.999, No Lens 0.999, Package
Misalignment 0.997, Low Dose 0.989, Multiple Lens 0.989, View Obstructed 0.977, Dirty Camera 0.976,
Lens Off Center 0.922, Folded Lens 0.770.

Two tags carry nearly all the error at the cut:

- **Folded Lens (88 test pictures).** 123 predicted against 88 carried: recall 84.1, precision 60.2,
  F1 70.1. At 0.50 it predicted 133. This is the one tag where the model over-fires badly, and it is
  the thinnest well-populated tag in the head (586 pictures in total).
- **Lens Off Center (236 test pictures).** 276 predicted against 236: recall 93.6, precision 80.1,
  F1 86.3. Over-firing, not missing.

Nine of the ten tags reach F1 86.3 or better at their cut; seven are above 92. Folded Lens is the
exception at 70.1. The thin tag, View Obstructed (33 test pictures), reaches F1 90.9 at its chosen cut
of 0.90, with 30 of 33 caught.

The workbook is `results/frozen_lp10_results.xlsx`, rebuilt from its builder, eight sheets, 547
verifier checks passing. It carries a per-class table at 0.50 and a second at the chosen thresholds, a
support-against-predicted-positives sheet with a bar chart, the picture-level tag counts, the
thresholds and the split, and one terms sheet. No verdict block: this head cannot produce one.

## Result of the second arm: weighting earns its place

The unweighted arm finished 26 November, same split, same seed, same recipe except `--pos-weight off`.

| Measure | Weighted | Unweighted | Difference |
|---|---:|---:|---:|
| Macro AUPRC | 0.9618 | 0.9418 | -0.0200 |
| Macro AUROC | 0.9951 | 0.9924 | -0.0027 |
| F1 at the per-tag cuts | 92.4 | 91.0 | -1.4 points |
| Precision at the cuts | 90.8 | 89.9 | -0.9 points |
| Recall at the cuts | 94.6 | 92.5 | -2.1 points |
| Picture exact match at the cuts | 85.2 | 83.7 | -1.5 points |

Per tag, AUPRC falls on eight of the ten columns and rises on two by less than 0.001. The loss is
concentrated where the tag is thin or visually close to another:

| Tag | AUPRC weighted | AUPRC unweighted | Difference | F1 at cut, weighted to unweighted |
|---|---:|---:|---:|---:|
| Folded Lens | 0.7703 | 0.7031 | -0.0672 | 70.1 to 67.3 |
| Lens Off Center | 0.9225 | 0.8584 | -0.0641 | 86.3 to 86.6 |
| View Obstructed | 0.9765 | 0.9414 | -0.0351 | 90.9 to 86.2 |
| Dirty Camera | 0.9760 | 0.9634 | -0.0126 | 94.5 to 91.4 |
| Multiple Lens | 0.9889 | 0.9788 | -0.0100 | 94.0 to 95.2 |

The other five tags move by less than 0.007 in AUPRC. Two tags gain slightly in F1 without the
weighting (Multiple Lens +1.2, Lens Off Center +0.3) and Folded Lens loses 2.8, which is the
precision-for-recall trade the weighting makes: unweighted firing is tighter but misses more, and the
ranking behind the scores is worse. Since the measure of record is AUPRC, the ranking is what decides.

**Verdict, against the rule written before the run:** unweighted is lower by 0.0200, more than the
0.01 line, so the weighting stays and this is what it buys: about 2 points of macro AUPRC, 2.1 points
of recall at the chosen cuts, 1.5 points of picture exact match, and most of the difference on the
three weakest tags. Provisional, because one seed per arm and no noise floor exists yet. A seed 43 run
on the weighted arm would show whether 0.02 is outside the run-to-run band; the honest reading now is
that the direction is consistent across eight of ten columns and therefore unlikely to be seed noise,
but that is an argument, not a measurement.

## Second arm, as pre-registered before it ran

Written before the arm launched and kept unedited, so the rule above can be checked against it.

`--pos-weight off`, everything else identical: same split, columns, architecture, 50 epochs, seed 42.
The trainer's `--pos-weight` default for this mode is on, so this is one changed variable.

Why: inverse-frequency weighting trades precision for recall. It is the delivered Experiment 1
recipe, so the headline arm keeps it. This arm prices the lever on the LP head: if unweighted matches
or beats weighted, the weighting buys less than it costs on these ten columns; if it loses, we can
say by class what it buys.

Expected direction, written before the run: precision should rise on the thin tags (P1_FL 586,
P1_COC 816, P1_NL 721 pictures), recall should fall, and macro AUPRC should move little because it is
computed from the ranking rather than the cut. A move beyond 0.01 in macro AUPRC is the interesting
case.

Decision rule: one seed per arm and the seed-noise floor is still unmeasured, so a macro AUPRC
difference under 0.01 is recorded as a wash and the precision/recall trade is reported instead. A
second seed was declined on 7 December, so every delta on this head stays provisional by policy
rather than pending a measurement.

Launched by `vm/drivers/chain_lp10_posweight_off.sh`, which waits for this arm's trainer to exit and
then starts the unweighted one, so the two never share the card.

## Run record

`runs/20261126_resnet50_224_seed42/`. The trainer writes `metrics.json`, `thresholds.json`,
`predictions.npz`, `final.pt` and `run.log`; the launcher then writes the one `run.json` from those
artifacts and closes `stage_status.json`. Weights stay on the VM.

Launcher: `vm/drivers/launch_lp10_training.sh`. Run recorder: `vm/ops/record_run_json.py`.

## Third arm: the augmented-train run (the synthesized BMP copies)

> **Discarded for comparison on 2026-12-07.** The lead requires the comparison to read baseline
> against the newer augmentation, so this arm is no longer the augmented side of the workbook. It
> stays on file as evidence of what the first delivery did. The arm of record is the fourth arm
> below.

Trained 27 November after the tag owner delivered 2,792 synthesized copies of train-side pictures in
the final BMP format: Cavity Off Center 566, Folded Lens 687, View Obstructed 844, No Lens 695. The
copies are the same generation as the first delivery (manifests verified identical row by row: same
stems, sources, source md5s and labels; only the extension and path prefix changed), and the PNG tree
was deleted by its owner on conversion. Techniques: two safe transforms per copy (brightness,
contrast, gamma, noise, vignette, hflip, rot180), and for Folded Lens and No Lens an erase-then-fill
step on safe bubble boxes. Labels are inherited from the source row, so every copy sits in train;
validation and test are byte-identical to the baseline's.

Split: `splits/frozen_70_15_15_20261124_lp10_trainaug_bmp/` on the box
(`/data/.../splits/frozendata_split_lp10_70_15_15_trainaug_bmp/`). 11,991 rows, train 9,238. The
augmented rows carry their source's md5 by decision; the per-file content md5 of every BMP is in
`images_md5.csv` beside the table. The first publication of this folder (PNG era,
`frozendata_split_lp10_70_15_15_trainaug`) is superseded; its owner deleted the source tree during
conversion.

One changed variable against the baseline: `--table` points at the merged table; the recipe, seed and
test split are untouched. Builder: `vm/ops/build_lp10_trainaug_bmp.py`. Launcher:
`vm/drivers/launch_lp10_aug_training.sh`.

**Attempt 1 failed after training**, in the trainer's provenance step: it hashed the split folder's
`split.csv` unconditionally, and this folder deliberately carries none (the md5-keyed cross-check
cannot hold once copies share a source md5). The reader already tolerated an absent split.csv; the
provenance line now records `None` when the file is absent, and every folder that has one behaves
byte-identically. Thirty-three GPU minutes lost; the failure is preserved as
`..._lp10aug_failed_attempt1`.

**Result, attempt 2, against the weighted baseline:** macro AUPRC 0.9603 against 0.9618, a change of
-0.0015 - inside the 0.01 wash band, so the average did not move. Macro AUROC 0.9952 against 0.9951,
macro F1 93.3 against 92.4, picture exact match 1,169 against 1,155. Per tag, AUPRC: nine of ten
within ±0.008 of the baseline; Folded Lens 0.757 against 0.770; Low Dose recall 92.2 against 88.4;
Multiple Lens recall 97.8 against 100.0 with precision 91.7 against 88.7.

**Lens-only fail rule (the lead's ruling of 27 November):** only No Lens and Multiple Lens fail a
picture; the other eight tags read as other. At each run's own validation-chosen cuts: baseline TA
990, FR 31, TR 335, FA 0 (TAR 97.0, FRR 3.0); augmented TA 999, FR 22, TR 329, FA 6 (TAR 98.2, FRR
1.8). The augmented run wrongly fails fewer clean pictures and misses six carried failures the
baseline caught. The full production verdict still needs the object head.

**Verdict, against the rule written before the run:** a wash at the metric of record. The Folded
Lens read is the honest caveat: across the PNG pass (0.793), the BMP pass (0.757) and the baseline
(0.770), the tag brackets the baseline, so the copies did not establish an AUPRC gain there; the
consistent gains are Folded Lens F1 at the cut (70.1 to 74.7) and Low Dose recall (88.4 to 92.2).
Provisional: one run per arm, no seed-noise floor yet.

## Fourth arm: the new augmented-train run (the arm of record)

Trained 4 December on the second augmentation delivery. The delivery holds 5,642 BMP copies in ten
class folders; 3,906 of them carry at least one LP tag and the other 1,736 are excluded by the LP
row cut, the same rule that built the baseline split. Train rows **10,352**, which is 6,446 baseline
plus 3,906 copies drawn from 2,098 distinct source pictures. Validation 1,397 and test 1,356 are
byte-identical to the baseline's.

Split: `splits/frozen_70_15_15_20261124_lp10_trainaug2/`, `labels_10.csv` md5
`e6bda931c711a511109e8ec3dda064d3`, which is the value recorded in the run and in the
pre-registration. Builder: `vm/ops/build_lp10_aug2_split.py`. Launcher:
`vm/drivers/launch_lp10_aug2_training.sh`.

The delivery was verified read-only before the run and carries three defects of its own, kept here
because they bound what the arm can show: 1,280 rows carry fewer labels than their source, dropping
2,691 class cells concentrated in the C and Dfull variants; 66 size flags sit on a class the row
marks absent; and 8 box coordinates fall outside the frame. The drops land in cells the LP row cut
never uses, so the labels on the usable copies are complete.

**Result against the weighted baseline:** macro AUPRC 0.9660 against 0.9618, macro AUROC 0.9958
against 0.9951, macro F1 93.5 against 92.4, picture exact match 1,188 against 1,155. Folded Lens
AUPRC 0.8015 against 0.770, its best of the three arms, and Lens Off Center 0.9265 against 0.9225.

**Lens-only fail rule at each run's own cuts:** baseline TA 990, FR 31, TR 335, FA 0; this arm TA
1,009, FR 12, TR 334, FA 1. It wrongly fails 12 clean pictures where the baseline fails 31, and
passes one carried failure where the baseline passes none.

**Pre-registration and full result:** `docs/lp10_aug2_prereg_20261204.md`, now `status: done`. Against
the rule written before the run: a wash at the metric of record, **not confirmed** because Folded
Lens landed above its sealed range, **not refuted** because none of the four triggers fired, and no
leakage signal.

**This arm replaces the 27 November run as the augmented side of every comparison.** The workbook
below compares baseline against this run only.

The workbook `results/frozen_lp10_results.xlsx` carries the two arms end to end: a two-run summary,
the per-class tables for each arm, the comparison sheet with the short read, the Pass fail sheet, the
comparison columns on Actual vs predicted, Class split and Thresholds; Tags per picture is hidden
with its numbers stored. Builder verifier 1,036 checks, hygiene checker 1,862, both passing.
