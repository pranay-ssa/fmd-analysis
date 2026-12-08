---
title: Head splits are subsets of the 17-column assignment
date: 2026-11-24
type: decision
status: active
where: docs/decisions/2026-11-24-head-splits.md
---

# Head splits are subsets of the 17-column assignment

## Decision

- **Two single-head splits are published**: LP only (10 columns, 9,199 rows) and OOI only
  (7 columns, 10,172 rows), named `frozendata_split_lp10_70_15_15` and
  `frozendata_split_ooi7_70_15_15` on the box.
- **Both are subsets of the 17-column assignment**, not fresh stratifications: a picture keeps
  the split it already had, the other head's columns are dropped, and rows without a label in
  that head are dropped.
- **The head splits share test pictures with the 17-column split** and with each other, so a
  difference between an LP model, an OOI model and a 17-column model is the model, not the split.

## Why

Two things forced a decision. The row population differs per head: 3,606 pictures carry only lens
tags and 4,579 only object classes, so dropping columns without dropping rows would leave thousands
of all-zero rows. And a head split could either reuse the existing assignment or be stratified
again on the head alone.

The second option was measured before rejecting it. On the head's own label matrix, seed 42 and the
same ratios give per-class counts within one picture of the subset (for example P1_ML 1,060 / 227 /
227 either way, P2_FOV 156 / 33 / 33 either way). There is no balance to gain, and re-stratifying
would break the shared test set.

Class totals inside each head equal the 17-column totals for the same columns, because a picture
carrying an LP tag is already a row of the 17-column split.

## Consequences

- The two head splits are not independent samples of the dataset. Do not compare their row counts
  (9,199 and 10,172) as if they were separate populations; 5,593 pictures appear in both.
- A head split's test set has to be reported as "the test pictures of the 17-column split that
  carry this head", not as its own holdout.
- Pass/fail cannot be scored from one head: the rule needs lens tags and object boxes together.
- The trainer has no `lp10` or `ooi7` column mode yet. These tables are reference artifacts until
  one is added; nothing in the trainer points at them.
