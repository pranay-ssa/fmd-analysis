---
title: "FM&D above/below deliverables - diagonal measure"
date: 2026-12-10
type: result
status: active
where: reports/fmnd_study_20261210/README.md
---

# FM&D above/below deliverables - diagonal measure

Pictures carrying Foreign Matter, Fiber, Extraneous Polymer or HEMA, classified above or
below the size threshold by measuring the **diagonal of the annotated defect box**
(corner to corner; 15.337 microns per pixel; above means the largest diagonal for the tag
is over 300 microns, at or under is below). This is the lead's measure for the study; it
is deliberately not the earlier size flag, which was set on the longest side.

## Files

| File | Rows | What it is |
|---|---:|---|
| `FMD_Above_Below_Workbook_20261210.xlsx` | - | The workbook: Summary (frozen, augmented, total tables), Frozen by split, Augmented, Total, Test set, Boxes, Extra tag comparison, Definitions |
| `frozen_dataset_fmnd_above_below.csv` | 13,778 | Every labelled original picture; `image_path, fmnd_status` |
| `augmented_images_fmnd_above_below.csv` | 5,642 | Every augmented copy; `image_path, fmnd_status` |
| `frozen_test_fmnd_above_below.csv` | 2,071 | The test split only, for detector evaluation; `image_path, fmnd_status` |

Status values: `Above` (at least one of the four tags above the threshold on that
picture), `Below` (carries the tags but every box at or under), `None` (no box of the four
tags).

## Counts

| Population | Pictures with FM&D | Above | Below |
|---|---:|---:|---:|
| Frozen (labelled originals) | 4,494 | 3,947 | 547 |
| Augmented (copies, training only) | 2,491 | 2,222 | 269 |
| Total | 6,985 | 6,169 | 816 |

These are the post-ruling numbers: the 10 December standalone ruling removed one Fiber
picture from the set (the pre-ruling build had 4,495 / 3,948 / 547 and 6,986 / 6,170 / 816).
The pre-ruling copies of the workbook and the CSVs are archived beside the deliverables as
`*_pre_standalone`.

Per tag, frozen: Foreign Matter 1,618 above / 748 below; Fiber 1,324 / 70; Extraneous
Polymer 1,014 / 3; HEMA 337 / 0. Test split: 599 above / 81 below of 680 FM&D pictures.
The workbook carries every split and the object-level counts (13,349 objects measured:
9,071 frozen, 4,278 augmented).

## Verification

- Workbook gate `tools/check_workbook.py`: 1,430 checks, 0 failures.
- Blind cross-check (`blind_verify.py`, independent implementation, reads only raw
  records and the deliverables): 36 check groups, 0 failures. It re-derives every
  workbook table cell by cell, every one of the 21,491 CSV rows (path order and status),
  and the invariants (above plus below equals pictures, splits sum to totals, totals equal
  frozen plus augmented, box totals equal the raw geometry counts).
- Docx against workbook and raw records (`crosscheck_docx_workbook.py`): 165 checks, 0
  failures on the post-ruling build. Every cell of the three comparison tables, the
  headline and callout numbers, and every overlapping workbook cell.
- The draft workbook from the review round stays in place unchanged; the final generator
  applied all eight recorded review changes (see the change log in the working folder).

## Delivery status

| File | Where it stands |
|---|---|
| `frozen_dataset_pass_fail.csv`, `augmented_images_pass_fail.csv` | shared with the team, 14 December |
| `frozen_dataset_fmnd_above_below.csv`, `augmented_images_fmnd_above_below.csv`, `frozen_test_fmnd_above_below.csv` | built and verified, not shared |
| `FMD_Above_Below_Workbook_20261210.xlsx`, `FMND_Size_Comparison_20261210.docx` | built and verified, not shared |

The above/below set goes to the client in the meeting of 14 December with the findings; the
destination and the md5s are recorded here once it is sent. The three CSV md5s are
`d6a21bb6cd694411cb7a382aefe9fe73` (frozen), `ee95755158d4b5d795c32baba9e4c473` (augmented)
and `df6b3372be9c11a526496b30cebfceac` (test extract).

## Rebuild

```bash
cd run/fmnd_study_20261210
env -u PYTHONPATH ../../.venv/Scripts/python.exe build_final_workbook.py
env -u PYTHONPATH ../../.venv/Scripts/python.exe build_final_csvs.py
env -u PYTHONPATH ../../.venv/Scripts/python.exe blind_verify.py
```

A sent artifact is never edited: corrections produce a new file.
