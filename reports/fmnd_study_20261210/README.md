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
| Frozen (labelled originals) | 4,495 | 3,948 | 547 |
| Augmented (copies, training only) | 2,491 | 2,222 | 269 |
| Total | 6,986 | 6,170 | 816 |

These are the pre-ruling numbers. After the standalone ruling of 10 December one Fiber
picture leaves the set: frozen 4,494 / 3,947 / 547, total 6,985 / 6,169 / 816; Fiber
1,324 / 70. The comparison docx carries the post-ruling numbers; the workbook and the CSVs
stay as delivered.

Per tag, frozen: Foreign Matter 1,618 above / 748 below; Fiber 1,325 / 70; Extraneous
Polymer 1,014 / 3; HEMA 337 / 0. Test split: 599 above / 81 below of 680 FM&D pictures.
The workbook carries every split and the object-level counts (13,350 objects measured:
9,072 frozen, 4,278 augmented).

## Verification

- Workbook gate `tools/check_workbook.py`: 1,430 checks, 0 failures.
- Blind cross-check (`blind_verify.py`, independent implementation, reads only raw
  records and the deliverables): 36 check groups, 0 failures. It re-derives every
  workbook table cell by cell, every one of the 21,491 CSV rows (path order and status),
  and the invariants (above plus below equals pictures, splits sum to totals, totals equal
  frozen plus augmented, box totals equal the raw geometry counts).
- Docx against workbook and raw records (`crosscheck_docx_workbook.py`): 165 checks, 0
  failures on the pre-ruling build. The docx was then updated for the standalone ruling
  (one Fiber picture leaves), so it is now one picture below the workbook by design; the
  delta is the Fiber and combined rows only.
- The draft workbook from the review round stays in place unchanged; the final generator
  applied all eight recorded review changes (see the change log in the working folder).

## Rebuild

```bash
cd run/fmnd_study_20261210
env -u PYTHONPATH ../../.venv/Scripts/python.exe build_final_workbook.py
env -u PYTHONPATH ../../.venv/Scripts/python.exe build_final_csvs.py
env -u PYTHONPATH ../../.venv/Scripts/python.exe blind_verify.py
```

A sent artifact is never edited: corrections produce a new file.
