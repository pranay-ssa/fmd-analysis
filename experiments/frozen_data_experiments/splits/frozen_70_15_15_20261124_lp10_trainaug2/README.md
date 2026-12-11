---
title: LP10 train-augmented split, December delivery
date: 2026-12-04
type: reference
status: active
where: experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124_lp10_trainaug2/README.md
---

# LP10 train-augmented split, December delivery

The ten lens-presentation columns, on the baseline train rows plus the LP-carrying
copies of the December augmentation delivery. Validation and test are the baseline's,
picture for picture.

| Split | Rows |
|---|---:|
| Train | 10352 |
| Validation | 1397 |
| Test | 1356 |
| **Rows** | **13105** |

9199 baseline rows plus 3906 copies. The delivery holds
5642 files; 1736 carry no LP tag and stay out of this head.

## Files

| File | Content |
|---|---|
| `labels_10.csv` | read this one: md5, image_path, image_full_path, split, then the ten columns |
| `images_md5.csv` | per-file content md5 of every copy |
| `meta.json` | counts, totals, parent hash, delivery hash |

No `split.csv`: copies share their source md5 by decision, so the md5-keyed
cross-check cannot hold and the trainer skips the file when it is absent.

Image root: `/data/FMD_Data_26082026`. Baseline rows open at `frozen_data_20261117/images/<name>.bmp`;
copies at `augmented_bmp/8class_20261202/<CLS>/<file>.bmp`.

## Added pictures per class

| Class | Copies carrying it |
|---|---:|
| P1_MPP | 0 |
| P1_ML | 924 |
| P2_LOC | 1187 |
| P2_DC | 539 |
| P1_NL | 718 |
| P1_FL | 915 |
| P2_LD | 136 |
| P1_COC | 628 |
| P2_FOV | 844 |
| P1_PPM | 0 |

`labels_10.csv` md5: `e6bda931c711a511109e8ec3dda064d3`
`images_md5.csv` md5: `03946c62704a26252290c4067c43079c`

## Standalone correction (10 December 2026)

The 160 pictures that paired a standalone class (P1_MPP, P1_PPM, P1_COC, P2_FOV) with another label were corrected: the standalone tag stays, every other tag, box and size gate is removed. This folder replaces the 24 November build in place; the old build is archived beside it as *_superseded_20261210.
