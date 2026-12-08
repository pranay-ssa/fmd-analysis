---
title: Frozen dataset v2 - 147 add-backs and 4 duplicate records
date: 2026-11-24
type: result
status: active
where: docs/frozen_dataset_v2_20261124.md
---

# Frozen dataset, 24 November

The 17 November frozen set with the 147 client-approved add-backs in it, and one record per
content-duplicate pair. The 17 November store is unchanged; the update is a changeset plus a joined
view.

## Numbers

| Measure | 17 November | 24 November |
|---|---:|---:|
| Records named | 13,682 | 13,829 |
| Duplicate records dropped | 0 | 4 |
| **Pictures kept** | **13,682** | **13,825** |
| Tag rows | 16,306 | 16,301 |
| Box rows | 119,292 | 120,243 |
| Pictures with at least one mark | 13,635 | 13,778 |

Pictures with a mark: 13,635 store records (13,682 minus 47 with no mark), minus the 4 dropped
records, which all carried marks, plus the 147 add-backs. Still 47 pictures with no mark.

## The 147 add-backs

| Class | Pictures |
|---|---:|
| Bubble, including 26 Bubble Irregular folded | 98 |
| Wet Package | 24 |
| Bubble Cluster | 21 |
| Fiber | 1 |
| Multiple Lens (`P1_ML`, tag only, no boxes) | 3 |
| **Total** | **147** |

997 label rows: 994 boxes and 3 Multiple Lens tags. No size gate appears on any add-back. Every
picture carries exactly one class, and each one was checked against the prior annotation file that
won its label decision. Bytes: 737,143,554 (737 MB).

## The 4 duplicate pairs

| Kept | Dropped | Boxes |
|---|---|---:|
| `20241109_174228_L24_C4_9649.bmp` | `..._0.9824.bmp` | 24 against 23 |
| `20241102_004906_L24_C5_9471.bmp` | `..._0.6629.bmp` | 7 against 7, tie to the plain name |
| `20241110_024940_L24_C13_9997_0.6242.bmp` | the plain name | 17 against 10 |
| `20260816_093047_..._Score(0.989757)_0.9833_0.5392.bmp` | the plain name | 4 against 3 |

These are the same keepers the 19 November split chose. The dropped copies keep their pixels in
`images/` and are excluded by `record_status` in the manifest.

## Where it lives

| Artifact | Path |
|---|---|
| Changeset and joined view, with README and meta | `run/frozen_store_20261124/` |
| Builder | `experiments/annotations/build_frozen_store_v2.py` |
| Verifier | `experiments/annotations/verify_frozen_store_v2.py` |
| VM copy, beside the store | `/data/FMD_Data_26082026/frozen_data_20261117/v2_20261124/` |
| VM store folder | `/data/FMD_Data_26082026/frozen_data_20261117/images/`, now 13,829 files |

## Verification

- Local verifier: 37 of 37 checks pass. It recomputes the population, the duplicate call, every
  add-back box and tag set, the fold count and both label totals from the store, the two prior
  annotation files, the candidate list and the VM file check, and proves two guards fire.
- VM check before the copy: 147 of 147 files present at their recorded paths, every md5 matching
  the candidate record, 0 missing, 0 mismatch.
- Copy: 147 copied, 0 conflicts, 0 failures; the store now holds 13,829 files.
- VM verifier after the copy: 13,825 kept records, 0 missing pictures, 0 size mismatches, 0 label
  rows pointing at a dropped record, 0 add-backs without a label.
- File hashes match between the local changeset and the VM copy (`manifest`, `tags`, `boxes`).

## What it means for a run

The 19 November split (13,631 rows, 17 columns) does not contain the 147 and is unchanged. A run on
the 24 November dataset needs a new split built from `run/frozen_store_20261124/`, and its numbers
are not comparable with the 17-column run.
