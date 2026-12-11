---
title: "Pass/fail lists 1 and 2 - labelled originals and augmented images"
date: 2026-12-10
type: result
status: active
where: reports/passfail_lists_20261209/README.md
---

# Pass/fail lists 1 and 2

Two files, exactly two columns each, built under the requirement of record (client
confirmation of 9 December): fail only on Missing Lens, Multiple Lenses, or a size-flagged
object of Foreign Matter, Fiber, Extraneous Polymer or HEMA; everything else passes; fail
dominates; one verdict per image.

## List 1 - labelled originals

| What | Value |
|---|---|
| File | `frozen_dataset_pass_fail.csv` |
| Rows | 13,778 (one per labelled original, in frozen-split order) |
| Columns | `image_path` (full path, 24 November convention), `pass_fail` (Pass / Fail) |
| Fail | 5,270 |
| Pass | 8,508 |
| md5 | `49362f59449053a73eaed2c45279c522` |

## List 2 - augmented images

| What | Value |
|---|---|
| File | `augmented_images_pass_fail.csv` |
| Rows | 5,642 (one per delivered copy, delivery order) |
| Columns | `image_path`, `pass_fail` |
| Fail | 3,390 |
| Pass | 2,252 |
| md5 | `27a780afb7a236b1ea535fca1d442e1f` |

Basis: each copy's own delivered label row and gate row, the per-copy record of what the
augmented image contains. Every copy resolves to a source and every source is train-side.

## The rule, as applied

- Missing Lens (P1_NL) or Multiple Lenses (P1_ML) fails.
- A size-flagged object of Foreign Matter, Fiber, Extraneous Polymer or HEMA fails
  (the four gates in `gates_4.csv`).
- Everything else passes. Fail dominates: any fail condition fails the image.
- No measured-size branch: objects without a size flag do not come under the 300 micron
  rule (client confirmation, 9 December).

## Why the copies' own labels, and not the source verdict

The delivery has five augmentation variants. A copies are transforms of the same image
and their rows match the source exactly. C copies are defect transplants: a defect is
pasted and blended onto a clear base picture, so the copy's row carries only the
transplanted class, and the donor's other tags (including Multiple Lens) do not apply to
the copy. Dfull rows behave the same way. B and D differ from the source only by dropping
Bubble tags, which never changes a verdict. Using the copy's own row is therefore the
correct reading of what the augmented image contains.

Measured effect: 1,280 copies carry label rows that differ from their source (A 0,
B 14, C 811, D 81, Dfull 374). The verdict differs for 125 copies, all C: the donor's
failing defect was not transplanted, so the copy passes. Inheriting the source verdict
instead would give 3,515 fail / 2,127 pass and would wrongly carry the donor's tags onto
the composite.

## Verification

- `verify_list1.py` (list 1): 17 checks, all pass. It recomputes every row from the raw
  annotation tables and asserts the row count, the 5,270 / 8,508 split, every per-cause
  count, the unions, the header, the order and the paths; a read-only store check
  confirmed 16 of 16 sampled paths resolve.
- `blind_verify_passfail.py` (both files, independent implementation): 16 checks, 0
  failures. Row counts, order, every verdict recomputed (list 1 from `labels_17` and
  `gates_4`, list 2 from each copy's own row), the counts 5,270 / 8,508 and 3,390 / 2,252,
  the source join total, and the delivery characteristics above (1,280 label differences,
  125 inheritance flips, all variant C).

## Rebuild

```bash
env -u PYTHONPATH .venv/Scripts/python.exe run/passfail_task2_20261209/build_list1.py
env -u PYTHONPATH .venv/Scripts/python.exe run/passfail_task2_20261209/verify_list1.py
env -u PYTHONPATH .venv/Scripts/python.exe run/fmnd_study_20261210/build_augmented_passfail.py
env -u PYTHONPATH .venv/Scripts/python.exe run/fmnd_study_20261210/blind_verify_passfail.py
```

A sent list is never edited: corrections produce a new file and a new md5.
