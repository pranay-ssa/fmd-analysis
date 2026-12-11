---
title: Frozen split, 24 November - 70/15/15 on 13,778 rows
date: 2026-11-24
type: reference
status: active
where: experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124/README.md
---

# Frozen split, 24 November

One split, used by every experiment so results stay comparable. 70/15/15 on the frozen dataset
after the 147 add-backs were added and the 4 duplicate copies dropped. Iterative multi-label
stratification, seed 42, rows sorted by md5 before assignment.

| Split | Pictures |
|---|---:|
| Train | 9,636 |
| Validation | 2,071 |
| Test | 2,071 |
| **Rows** | **13,778** |

13,778 rows is 13,825 kept pictures minus the 47 that carry no mark.

## Columns

The 17 model outputs, all class codes:

```
P1_MPP  P1_ML  P2_LOC  P2_DC  P1_NL  P1_FL  P2_LD  P1_COC  P2_FOV  P1_PPM
P2_BB   P2_BC  P3_FM   P3_FIB P2_WP  P3_HE  P3_EP
```

`P2_FOV` is the column for the export's `F2_FOV`. Six classes under 200 pictures are out of the
label space: `P1_EBC P1_LR P1_TL P2_BSC P2_DS P1_SG`.

## Files

| File | Content |
|---|---|
| `labels_17.csv` | **read this one**: `md5, image_path, image_full_path, split`, then the 17 label columns |
| `split.csv` | the same assignment without labels |
| `gates_4.csv` | four size-flag columns, auxiliary, not model outputs; needed only when scoring pass/fail |
| `meta.json` | population, columns, excluded classes, counts, gate totals, file hashes |
| `verification.txt`, `verify_split.py` | the check that produced the table, and its output |

`image_path` is a bare file name and the key. `image_full_path` is that name behind the picture
folder on the A100 box:

```
image_full_path = /data/FMD_Data_26082026/frozen_data_20261117/images/ + image_path
```

Use it to open a picture directly. If it ever stops opening, ignore it and join `image_path` to
`images.root` in `meta.json`; the name is the key and `md5` is the identity. Read the pictures where
they are: do not copy or move them (about 69 GB, and moving needs permission).

Gate flags are kept here because a Foreign Matter, Fiber, Extraneous Polymer or HEMA box fails only
when it carries its size flag; if you only train, ignore `gates_4.csv`.

Do not edit these files. A new assignment gets a new folder.


## Standalone correction (10 December 2026)

The 160 pictures that paired a standalone class (P1_MPP, P1_PPM, P1_COC, P2_FOV) with another label were corrected: the standalone tag stays, every other tag, box and size gate is removed. This folder replaces the 24 November build in place; the old build is archived beside it as *_superseded_20261210.
