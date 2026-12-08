---
title: Ten-LP-tag results workbook
date: 2026-11-26
type: result
status: active
where: experiments/frozen_data_experiments/multilabel_lp10/results/README.md
---

# Ten-LP-tag results workbook

`frozen_lp10_results.xlsx` is built by `build_workbook.py` from `workbook_data.py`, which recomputes
every number from the run's saved scores. Nothing in the workbook is typed by hand.

The book compares exactly two arms: the weighted baseline of 26 November against the newer augmented
run of 4 December. The 27 November augmented arm was discarded for comparison on 7 December and does
not appear here.

The book is written for a reader outside the team. It answers three questions: how many pictures
carry each tag, how many the model marks, and how good the marking is. The full metric set stays in
`metrics.json`.

| Sheet | What it shows |
|---|---|
| Summary | The headline numbers for both arms with one plain line each |
| Per class at 0.50 | Every tag at one common threshold: support, predicted positives, FN, FP, precision, recall, F1 |
| Baseline at chosen threshold | The baseline at each tag's own threshold, plus that threshold and the tag's AUPRC |
| Augmented at chosen threshold | The same table for the augmented arm |
| Baseline vs augmented | The two arms side by side, headline numbers and per tag, best change first |
| Pass fail | The lens-only rule, both arms, at each run's own cuts |
| Actual vs predicted | Support against predicted positives, the difference, FN, and a bar chart |
| Class split | Pictures carrying each tag in train, validation and test |
| Thresholds | The threshold per tag, where it came from, its validation support and validation F1 |
| Tags per picture | Pictures grouped by the number of tags they carry, against the number predicted |
| Tags and terms | The ten tags with one-line meanings, every term the book uses, and what is outside it |

## Two per-class tables, on purpose

The 0.50 sheet answers "how does the model behave at a fixed, simple threshold". The chosen-threshold
sheet answers "what happens at the operating point we report". Mixing both into one table put sixteen
columns on a page and made the reader translate between two thresholds in every row.

## The actual-against-predicted view

Carried against marked is the fastest way to see which tag is struggling and in which direction. A
positive difference means the model marks the tag on more pictures than carry it, which is what
Folded Lens does (123 marked, 88 carried). A negative difference means it misses pictures, which is
what Low Dose does (286 marked, 319 carried). The bar chart repeats those two columns so the shape is
visible without reading numbers.

## Plain-language pass

- Column headers use the field-standard names: support, predicted positives, false negatives (FN),
  false positives (FP), precision, recall, F1, threshold, AUPRC. A plain-English explanation belongs
  in the note under the table and in the terms sheet, never in place of the standard name.
- Rates are percentages and say so in the header.
- AUPRC and AUROC stay as 0 to 1 scores.
- One definitions sheet carries every term, so no sheet needs to explain itself twice.
- No file names, run identifiers, paths, role attribution or em dashes.

## Verifier

`verify_workbook.py` reads three things independently and requires them to agree: the recomputation
from `predictions.npz`, the numbers the run wrote to `metrics.json`, and the cells in the workbook.
It also fails on a sheet without its one-line description, on an internal path or file name left in a
reader-facing cell, on an em dash, on a verdict term this head cannot compute, and on any sheet wider
than twelve columns. 1,036 checks pass on the delivered file, and the presentation hygiene check
adds 1,862.

## One definition note

AUPRC and AUROC are computed with the same functions the trainer uses, so the workbook and the run
record agree to the last digit, and a number here is comparable with the earlier lens models. A
tie-collapsing implementation (scikit-learn's `average_precision_score`) reads up to 0.0032 lower on
Folded Lens because a few hundred pairs of pictures share an identical score. The verifier prints that
delta on every run so the definition never drifts unnoticed.
