---
title: Frozen splits - 24 November on 13,778 rows, columns as codes
date: 2026-11-24
type: reference
status: active
where: experiments/frozen_data_experiments/splits/README.md
---

# Frozen splits

Two splits, same method: iterative multi-label stratification, seed 42, 70/15/15, rows
sorted by md5 before assignment, 17 columns (10 lens-presentation classes and 7 object
classes), every row carries at least one label.

## The current split: `frozen_70_15_15_20261124/`

Built 24 November 2026 from the 24 November dataset view, 13,825 kept pictures.

| Split | Pictures | Share |
|---|---:|---:|
| Train | 9,636 | 69.94% |
| Validation | 2,071 | 15.03% |
| Test | 2,071 | 15.03% |

- Population: 13,825 kept pictures, minus the 47 with no mark, minus 0 rows with marks
  but no kept label, giving 13,778 rows. The 147 add-backs are all rows.
- Columns are codes throughout: `P1_MPP, P1_ML, P2_LOC, P2_DC, P1_NL, P1_FL, P2_LD,
  P1_COC, P2_FOV, P1_PPM, P2_BB, P2_BC, P3_FM, P3_FIB, P2_WP, P3_HE, P3_EP`.
- Files: `split.csv` md5 `922129e1c10b4062b828fc4ddb79b714`, `labels_17.csv` md5
  `45d8682d4f1d2f816d9cb6d748a0979b`, `gates_4.csv` md5
  `96fd5b1913fe4b121bd366cdacfe7e74`, plus `meta.json`, `README.md`,
  `verify_split.py` and `verification.txt`. These are the 10 December standalone-corrected
  files; the split assignment is byte-identical to the 24 November build.
- Every table has `image_path` (bare name, the join key) and `image_full_path` (root plus that
  name, for the shared box). All paths verified present on the box; dropping the column reproduces
  the earlier bytes exactly.
- Verifier: 34 of 34 checks, including a rerun of the assignment from seed 42 and two
  tamper probes.
- On the VM: all 13,778 image paths checked present; the split is published at
  `/data/FMD_Data_26082026/frozen_data_20261117/splits/frozendata_split_17labels_70_15_15/`
  and mirrored under `/home/pranayp/frozen_data_experiments/splits/`.

Builder: `build_frozen_split_v2.py`.

## Head splits: `frozen_70_15_15_20261124_lp10/` and `frozen_70_15_15_20261124_ooi7/`

Two single-head variants of the same assignment. Both are **subsets of the 17-column split**: a
picture keeps the split it already had, the other head's columns are dropped, and rows with no label
in this head are dropped. A fresh stratification on the head alone gives per-class counts within one
picture of the subset, so the subset was chosen: an LP model, an OOI model and a 17-column model are
then scored on the same test pictures.

| Split | Rows | Columns | Train / Val / Test | Files |
|---|---:|---:|---|---|
| LP only | 9,199 | 10 | 6,446 / 1,397 / 1,356 | `labels_10.csv` |
| OOI only | 10,160 | 7 | 7,108 / 1,528 / 1,524 | `labels_7.csv`, `gates_4.csv` |

9,199 of the 13,778 rows carry at least one LP tag, 10,160 carry at least one object class, and
5,581 carry both. Class totals inside each head equal the 17-column totals for the same columns.
The 10 December standalone correction dropped 12 OOI7 rows whose only remaining labels were
co-labels of a standalone class; LP10 keeps 9,199 rows and the 17-column split keeps all 13,778.
Builder: `build_head_splits.py`; verifier: `verify_head_splits.py` (20 and 22 checks, both pass).

## The previous split: `frozen_70_15_15_20261119/`

Built 19 November 2026. Population 13,631 pictures (13,682 store records, minus 4
duplicate copies, minus 42 Clear, minus 5 unmarked).

| Split | Pictures | Share |
|---|---:|---:|
| Train | 9,537 | 69.97% |
| Validation | 2,049 | 15.03% |
| Test | 2,045 | 15.00% |

- `split.csv` md5 `31a41925e0c349608ff77bf24d801585`, `labels_17.csv` md5
  `0d76b29097bc3a95e1b4bb14e9c172cb`, `gates_4.csv` md5
  `c97cc04314d2e2b925cdd343e0b80058`.
- Column names: the 7 object columns are `class_bubble`, `class_bubble_cluster`,
  `class_wet_package`, `class_foreign_matter`, `class_fiber`, `class_hema`,
  `class_extraneous_polymer`. Kept as the record for the runs trained on it.
- `verify_split.py`: 31 checks pass.

Builder: `build_frozen_split.py`, plus `build_gates.py` for `gates_4.csv`.

## Reading either naming

The trainer (`experiments/multilabel_ooi/train_multilabel.py`) and the workbook
(`experiments/frozen_data_experiments/multilabel_cnn/results/workbook_data.py`) map a
legacy `class_*` name to its code on read. The trainer still points at the 19 November
split; a table whose folder carries a `meta.json` is validated against that file's
counts, so the 24 November split validates itself.

Image root on the VM: `/data/FMD_Data_26082026/frozen_data_20261117/images`. All 13,778
paths of the current split were checked on the VM and none is missing.
