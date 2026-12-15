---
title: Clear model pass and fail rates workbook
date: 2026-12-15
type: result
status: active
where: reports/clear_tag_rates_20261215/README.md
---

# Clear model pass and fail rates on frozen test pictures

## What this workbook answers

The pass and fail rates of the eleven-output model (the ten defect tags plus Clear) on its
1,391 frozen test pictures, under the lens-only fail rule: a picture fails when No Lens or
Multiple Lens is called at the model's validation-chosen threshold.

## The numbers

1,391 frozen test pictures: 1,056 pass, 335 fail.

| Measure | Value |
|---|---:|
| True accept rate (TAR) | 98.30% |
| False reject rate (FRR) | 1.70% |
| True reject rate (TRR) | 97.91% |
| False accept rate (FAR) | 2.09% |

Counts: TA 1,038, FR 18, TR 328, FA 7. Of the 1,021 tagged pictures that pass: 1,003 called
pass, 18 called fail. Of the 35 clean test pictures: 35 called pass, 0 called fail. Of the 335
failing pictures: 328 called fail, 7 called pass.

The comparison against the ten-tag model is deliberately not in the workbook. For the record:
ten tags TAR 96.96, FRR 3.04, TRR 100.00, FAR 0.00 (same 1,356 pictures); eleven outputs TAR
98.30, FRR 1.70, TRR 97.91, FAR 2.09 (1,391 pictures).

## The file

`FMD_Clear_Pass_Fail_Rates_20261215.xlsx`: Summary, Rule and thresholds, Definitions, Method.
Built by `build_workbook.py`, verified by `verify_workbook.py`.

## How it was checked

- `tools/check_workbook.py`: exit 0, 1,139 checks, 0 failures.
- `verify_workbook.py`: exit 0, 1,831 checks, 0 failures, recomputing every number from the saved
  prediction file and the run record.
- Tamper test: one summary cell changed from 1,038 to 1,039 makes the verifier exit 1.
- An independent review found wording and structure defects on the first build (a banned term,
  a wrong training count in one definition, rate denominators missing). All were fixed and the
  workbook rebuilt through the builder, never hand edited.
- Every sheet rendered and read as an image after the final build.

## Status

Not sent. A sent artifact is never overwritten; a revision is a new file.
