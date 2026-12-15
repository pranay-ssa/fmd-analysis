---
title: Clear tag on the original pictures - lead report
date: 2026-12-14
type: result
status: active
where: reports/clear_tag_20261214/README.md
---

# Clear tag on the original pictures: the report

`Clear_Tag_Frozen_Arm_20261214.docx` and its PDF. Three pages, two figures.

| Page | Holds |
|---|---|
| 1 | title, verdict, the clean-picture callout, the at-a-glance table, training and the loss curve |
| 2 | the Clear output, the ten tags and the per-tag average precision chart, what the report does not claim |
| 3 | the per-class table, method and definitions |

## What it reports

The instruction of 14 December: clear tag in training, original training set only, no augmented
data. The arm is `frozen_lp10_clear_frozen_20261214` (registry row of the same name).

| Measure | Value |
|---|---|
| Ten defect tags, macro AUPRC, 1,356 tagged test pictures | 0.952 |
| Same, without the Clear output (26 Nov baseline re-scored on the post-ruling labels) | 0.961 |
| Clear, AUPRC over 1,391 test pictures | 0.902 |
| Held-out clean pictures above the Clear threshold of 0.95 | 35 of 35 |
| Held-out clean pictures firing any defect tag | 0 of 35 |
| Tagged pictures called Clear | 2 of 1,356 |
| Training loss, first and last epoch | 1.13 to 0.05 |
| Seconds per epoch, and per picture at scoring | 38 s, 5.96 ms |

## How it was built

Four steps, all scripts beside this file.

```bash
env -u PYTHONPATH .venv/Scripts/python.exe make_charts.py
env -u PYTHONPATH .venv/Scripts/python.exe <docx skill>/scripts/docx_create.py build_spec.json Clear_Tag_Frozen_Arm_20261214.docx
env -u PYTHONPATH .venv/Scripts/python.exe style_report.py Clear_Tag_Frozen_Arm_20261214.docx
```

Then Word COM renders the PDF. No substitute renderer is used.

- `make_charts.py` draws both figures from the run's own `metrics.json`: the 50-epoch loss
  history and the per-tag average precision table.
- `build_spec.json` is the content, written in plain English with the result first.
- `style_report.py` applies what the spec format cannot carry: heading colours, the shaded
  callout with its accent bar, table header fill with banding and right-aligned numbers, muted
  grey italic for "not measured", figure centring with the caption held to its figure, repeating
  table headers, and no row splitting.

## Verified

- Package check: `docx_validate.py` returns ok with no issues.
- PDF is 3 pages. Every page inspected as an image: table headers repeat, no table splits, no
  orphan heading, no clipped column, no blank page, the callout holds two full lines.
- Text scan: no em dash, no local path, no script or run name, no role attribution.
- Every number on both figures matches the per-class table and the run record.


## The two pictures called Clear

`false_clear/` holds the two defective test pictures the model called Clear, as PNG, with
`false_clear_sheet.png` placing them side by side with their labels and scores.

| File | True tag | Model |
|---|---|---|
| `false_clear_lens_off_center.png` | Lens Off Center | Clear 1.000, Lens Off Center 0.016 |
| `false_clear_dirty_camera.png` | Dirty Camera | Clear 1.000, Dirty Camera 0.039 |

Both labels were checked against the pixels before these were used as evidence. The lens in the
first sits 102 px right and 121 px low of the frame centre (bottom margin 304 px against 599 px at
the top), so the off-centre condition is real. The second carries visible dust on the lens and its
top housing. Neither is a label error.

The originals are the store BMPs: `frozen_data_20261117/images/20260907_023651_..._Fail7_Score(1).bmp`
and `..._20260909_132457_..._Fail7_Score(0.9859522).bmp`. The PNGs here are lossless conversions;
the BMPs are not kept in the repo.

## Status

Not sent. A sent artifact is never overwritten; a revision is a new file.
