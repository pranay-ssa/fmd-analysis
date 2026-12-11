---
title: Frozen split, 24 November - LP head only, 10 columns
date: 2026-11-24
type: reference
status: active
where: experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124_lp10/README.md
---

# Frozen split, LP head only

The 10 lens-presentation columns, on the pictures that carry at least one of them. Same pictures and
the same train/val/test membership as the 17-column split: it is that assignment with the object
columns removed and the rows without an LP tag dropped. A freshly stratified split gives the same
per-class counts to within one picture, so subsetting costs no balance and keeps the test pictures
identical.

| Split | Pictures |
|---|---:|
| Train | 6,446 |
| Validation | 1,397 |
| Test | 1,356 |
| **Rows** | **9,199** |

9,199 of the 13,778 pictures carry at least one LP tag. The other 4,579 carry only object classes and
belong to the OOI split.

## Columns

```
P1_MPP  P1_ML  P2_LOC  P2_DC  P1_NL  P1_FL  P2_LD  P1_COC  P2_FOV  P1_PPM
```

`P2_FOV` is the column for the export's `F2_FOV`. Five LP classes under 200 pictures are out of the
label space: `P1_EBC P1_LR P1_TL P2_BSC P2_DS`.

## Files

| File | Content |
|---|---|
| `labels_10.csv` | **read this one**: `md5, image_path, image_full_path, split`, then the 10 label columns |
| `split.csv` | the same assignment without labels |
| `meta.json` | population, parent split, columns, counts, file hashes |
| `verification.txt` | the check that produced the table |

`image_path` is a bare file name and the key. `image_full_path` is that name behind the picture
folder on the A100 box:

```
image_full_path = /data/FMD_Data_26082026/frozen_data_20261117/images/ + image_path
```

Use it to open a picture directly. If it ever stops opening, ignore it and join `image_path` to
`images.root` in `meta.json`; the name is the key and `md5` is the identity. Read the pictures where
they are: do not copy or move them (about 69 GB, and moving needs permission).

No gate table: every size-gated class belongs to the OOI head.

This split is a subset of the 17-column assignment, not a fresh stratification. Do not edit it; a new
assignment gets a new folder.

## Standalone correction (10 December 2026)

The 160 pictures that paired a standalone class (P1_MPP, P1_PPM, P1_COC, P2_FOV) with another label were corrected: the standalone tag stays, every other tag, box and size gate is removed. This folder replaces the 24 November build in place; the old build is archived beside it as *_superseded_20261210.
