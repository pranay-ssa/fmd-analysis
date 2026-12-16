---
title: Frozen split, 24 November - 13,778 rows with the add-backs in
date: 2026-11-24
type: result
status: active
where: docs/frozen_split_20261124.md
---

# Frozen split, 24 November

70/15/15 on the 24 November dataset. Same method as 19 November: iterative multi-label
stratification, seed 42, rows sorted by md5 before assignment, 17 columns, no row
without a label.

| Split | Pictures | Share |
|---|---:|---:|
| Train | 9,636 | 69.94% |
| Validation | 2,071 | 15.03% |
| Test | 2,071 | 15.03% |
| **Rows** | **13,778** | |

## Population

```
13,825  kept pictures in the 24 November dataset
    47  no mark at all (42 Clear-folder, 5 unfinished)
     0  with marks but none in the 17 columns
= 13,778 rows
```

The four duplicate copies were already out of the dataset, so the split does not meet
them. The six classes under 200 pictures are out of the label space, not out of the
rows: no picture carries only one of them, so all 13,778 remain.

## Columns

Codes throughout: `P1_MPP, P1_ML, P2_LOC, P2_DC, P1_NL, P1_FL, P2_LD, P1_COC, P2_FOV,
P1_PPM, P2_BB, P2_BC, P3_FM, P3_FIB, P2_WP, P3_HE, P3_EP`.

The 7 object columns were named `class_bubble` and so on up to 19 November. The trainer
and the workbook now map either name to the code on read, so the previous split and its
predictions still load. `P2_FOV` remains the column for the export's `F2_FOV`.

## What moved against the 19 November split

| Column | 19 November | 24 November | Change |
|---|---:|---:|---:|
| P1_ML | 1,511 | 1,514 | +3 |
| P2_BB | 9,771 | 9,869 | +98 |
| P2_BC | 4,989 | 5,010 | +21 |
| P2_WP | 813 | 837 | +24 |
| P3_FIB | 1,394 | 1,395 | +1 |
| every other column | | | unchanged |

The changes are the add-backs and nothing else: Bubble 98 (72 plain plus 26 Bubble
Irregular folded), Wet Package 24, Bubble Cluster 21, Fiber 1, Multiple Lens 3. Gate
totals in the 24 November build were Foreign Matter 1,400, Fiber 1,304, Extraneous
Polymer 1,013, HEMA 337. The 10 December standalone correction removed one Fiber gate
(`gate_fiber` on `20241206_211701_L25_C1_9610.bmp`), so the corrected `gates_4.csv` on
disk sums to Foreign Matter 1,400, Fiber 1,303, Extraneous Polymer 1,013, HEMA 337
(`docs/decisions/2026-12-10-standalone-rule.md`).

## Files

Folder `experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124/`:

| File | md5 |
|---|---|
| `split.csv` | `922129e1c10b4062b828fc4ddb79b714` |
| `labels_17.csv` | `45d8682d4f1d2f816d9cb6d748a0979b` |
| `gates_4.csv` | `96fd5b1913fe4b121bd366cdacfe7e74` |

These are the 10 December standalone-corrected files (the 24 November hashes were
`13fdf02a7a23c5342c0274f54c4c6afa` and `dc9e391fe293f24f5f4ba892e18f8a0d`); the split assignment
is unchanged.

Every table carries `image_path` (bare name, the key) and `image_full_path` (that name behind the
picture folder on the box, `/data/FMD_Data_26082026/frozen_data_20261117/images/`). All 13,778 full
paths were checked present on the box. Stripping `image_full_path` from the rebuilt tables
reproduces the previous bytes exactly, so the assignment did not move.

Builder `build_frozen_split_v2.py`; source view `run/frozen_store_20261124/`.

## Verification

- The verifier re-reads the view, rebuilds the eligible set and the label matrix,
  reruns the seed-42 assignment on the 24 November matrix (the split was never
  re-stratified after the standalone correction) and compares every cell: 34 of 34
  checks pass. Two tamper probes fire, one on a cleared label cell and one on a moved row.
- On the VM all 13,778 image paths exist under the store's `images/`.
- The folder is mirrored at
  `/home/pranayp/frozen_data_experiments/splits/frozen_70_15_15_20261124/`, with the
  same `labels_17.csv` md5.
- Published for use on the box at
  `/data/FMD_Data_26082026/frozen_data_20261117/splits/frozendata_split_17labels_70_15_15/`,
  with the folder README and the naming rule for future splits. The trainer read it from that
  path and validated the counts against its `meta.json`: 13,778 rows, 9,636 / 2,071 / 2,071.

## Head splits

Two single-head variants of the same assignment, published beside it:

| Split | Rows | Columns | Train / Val / Test |
|---|---:|---:|---|
| LP only (`frozen_70_15_15_20261124_lp10/`) | 9,199 | 10 | 6,446 / 1,397 / 1,356 |
| OOI only (`frozen_70_15_15_20261124_ooi7/`) | 10,160 | 7 | 7,108 / 1,528 / 1,524 |

Both are subsets: a picture keeps the split it already had, the other head's columns are dropped,
and rows without a label in that head are dropped. 5,581 pictures carry both kinds of label, so an
LP model, an OOI model and a 17-column model are scored on the same test pictures. Class totals
inside each head equal the 17-column totals for the same columns.

The 10 December standalone correction dropped the 12 OOI7 rows whose only remaining labels were
co-labels of a standalone class (10,172 to 10,160 rows); LP10 keeps 9,199 rows and the 17-column
split keeps all 13,778. The correction table in "What moved against the 19 November split"
describes the 24 November build before that correction.

A fresh stratification on the head alone was measured and gives the same per-class counts to within
one picture, so subsetting costs no balance. Verifier: `verify_head_splits.py`, 20 checks for the LP
split and 22 for the OOI split, both pass.

## Naming on the box

Splits are published under `/data/FMD_Data_26082026/frozen_data_20261117/splits/`, one folder
per split, named `frozendata_split_<N>labels_<train>_<val>_<test>/`. This split is
`frozendata_split_17labels_70_15_15/`. A rebuild that changes rows or labels gets a new folder
with `_v2` appended; a published folder is never edited or renamed. That folder's `README.md`
carries the rule and the file list for anyone using the box.

## Using it

The trainer and its launchers still point at the 19 November split. A run on this split
needs the pointer changed or `--table` passed, and the trainer then validates against
this folder's `meta.json`. Models trained on the 19 November split are not comparable
with models trained here.
