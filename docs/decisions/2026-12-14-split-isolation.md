---
title: Split isolation - the published split folders are read-only
date: 2026-12-14
type: decision
status: active
where: docs/decisions/2026-12-14-split-isolation.md
---

# Split isolation: the published split folders are read-only

## The rule

The split folders on the shared box are read-only for every piece of work from now on. That
covers both families:

| Folder | Owner | Status |
|---|---|---|
| `frozendata_split_lp10_70_15_15` | amd100-user | published baseline, read-only |
| `frozendata_split_17labels_70_15_15` | amd100-user | published baseline, read-only |
| `frozendata_split_ooi7_70_15_15` | amd100-user | published, on hold with the rest of OOI |
| `frozendata_split_lp10_70_15_15_trainaug`, `_trainaug2`, `_trainaug_bmp` | pranayp | the augmentation splits, read-only |

All under `/data/FMD_Data_26082026/frozen_data_20261117/splits/`. Nothing appends to them, nothing
is re-split inside them, nothing is renamed or archived.

## How a new training population is built

1. Copy the source table set into our own tree. It is text only, about 4 MB, and the image paths
   keep resolving under `/data`, so no pixels move.
2. Append the new rows there, in that copy.
3. Leave validation and test row for row identical to the source, so the result is comparable to
   the arms already run.
4. Run and evaluate from the new folder.

The negatives arm is the first use of this rule. Its destination is
`/home/pranayp/frozen_data_experiments/splits/frozen_lp10_70_15_15_negs_20261214/`, copied from
the augmentation split that carries the current best recipe, with the 238 unlabelled pictures
appended to train only.

## Checks before that table is used

- Record the md5 of every source file and of the new table. A published split is identified by its
  md5, and the new one has to be identifiable the same way.
- Assert the row counts: train plus 238, validation and test unchanged.
- Assert no content-hash collision between the added pictures and any training row. The same
  pixels cannot be a positive row and an all-negative row at once.
- Assert every added path resolves on the box before training starts, not after.

## Why

The published splits are the basis of every number the lead and the client have seen, and the
augmentation splits are inputs to runs already reported. An edit inside them changes the meaning
of a figure that has already been quoted, and it cannot be undone by re-running anything. A copy
keeps the old numbers true and the new arm honest at the same time.

## Reopen

Only if the user decides a published split itself is wrong. Then the correction is a new folder
and a new md5, never an edit, exactly as the standalone ruling of 10 December was handled.
