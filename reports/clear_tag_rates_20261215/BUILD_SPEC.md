---
title: Build spec, Clear model pass and fail rates workbook
date: 2026-12-15
type: protocol
status: active
where: reports/clear_tag_rates_20261215/BUILD_SPEC.md
---

# Build spec: pass and fail rates on the frozen test pictures, Clear model

Workbook: `reports/clear_tag_rates_20261215/FMD_Clear_Pass_Fail_Rates_20261215.xlsx`

Source of every number: `reports/clear_tag_rates_20261215/rates.json` (`clear11_all_1391`,
`clear11_clean35`) and the run record's split counts (train 6,613, validation 1,433, test 1,391),
computed from the Clear model's saved prediction file. Recompute, do not hand-type. Add the
validation count 1,433 to `rates.json` if it is not already there.

This workbook reports ONE model: the eleven-output model (ten defect tags plus Clear), on the
frozen test pictures, no augmented data. It carries NO comparison against the ten-tag model.

Use the field-standard word **threshold** everywhere; the word "cut" is not allowed.

## Populations

- Test pictures: 1,391 (1,356 tagged plus 35 clean). The clean pictures are IN the test split: of
  the 238 pictures that carry no label, 167 training, 36 validation, 35 test.
- Passing pictures: 1,056. Failing pictures: 335.
- Validation pictures: 1,433 (the whole validation split, used to choose thresholds).

## Rule of record

A picture fails when No Lens or Multiple Lens is called at the model's validation-chosen
threshold. Every other tag passes the picture. Clear is an eleventh output and does not change
which tags fail a picture.

## Sheets

### 1. Summary (result first)

Title; one plain line naming the population and the rule. Then:

Table A, header `Rate | Value (percent)`:

| Rate | Value (percent) |
|---|---:|
| True accept rate, 1,056 passing pictures | 98.30 |
| False reject rate, 1,056 passing pictures | 1.70 |
| True reject rate, 335 failing pictures | 97.91 |
| False accept rate, 335 failing pictures | 2.09 |

Table B, `Outcome | Count`:

| Outcome | Count |
|---|---:|
| Passing pictures called pass (1,056 pictures) | 1038 |
| Passing pictures called fail (1,056 pictures) | 18 |
| Failing pictures called pass (335 pictures) | 7 |
| Failing pictures called fail (335 pictures) | 328 |

Table C, `Picture group | Called pass | Called fail`:

| Picture group | Called pass | Called fail |
|---|---:|---:|
| Tagged test pictures that pass (1,021 pictures) | 1003 | 18 |
| Clean test pictures, in the test split (35 pictures) | 35 | 0 |
| Tagged test pictures that fail (335 pictures) | 7 | 328 |

Table D, `Population | Pictures`: test 1391, tagged test 1356, passing 1056, failing 335, tagged
test that pass 1021, clean test 35, validation 1433.

### 2. Rule and thresholds (renamed from Rule and cuts)

Title and one line naming the population. Table `Tag | Threshold`: No Lens 0.20, Multiple Lens
0.65. One line: each threshold is chosen on the validation pictures. A second single-row table or
line: `Clear output threshold, not used in the pass or fail decision | 0.95`. No "and per model"
wording.

### 3. Definitions

Every term used, with sense (count, rate, score, rule, label or set). No numerals in definition
prose: numbers live on the sheets that have cells for them.

- Pass (rule), Fail (rule), True accept (TA), False reject (FR), True reject (TR), False accept
  (FA): counts.
- True accept rate (TAR), False reject rate (FRR), True reject rate (TRR), False accept rate
  (FAR): rates in percent.
- Threshold (score): the score at or above which a tag is called for a picture.
- Frozen test pictures (set), Tagged (set), Clean picture (set), Clean test pictures (set): the
  pictures that carry no label and sit in the test split.
- Held out (set): not used for training or for choosing a threshold; a held-out picture is still
  inside the test split.
- Clear (label): the eleventh output, trained on the training pictures that carry no label.
- No Lens, Multiple Lens (labels).
- Clear model (label).
- Tag, Measure, Rate, Outcome, Picture group, Population (labels).
- Test pictures, Passing pictures, Failing pictures, Tagged test pictures, Tagged test pictures
  that pass, Tagged test pictures that fail, Validation pictures, Training pictures (sets).
- Pictures with no label (set), Pictures with no label in training and validation (set), Training
  pictures with no label, Validation pictures with no label (sets).
- Rule, Lens-only fail rule, Augmented copy, Content hash (rules or sets): define each in one line.

### 4. Method (last)

The opening line must name the population ("on the 1,391 frozen test pictures").
Then: eleven questions per picture; training used 6,613 original pictures with no augmented copy;
238 pictures carry no label split into 167 training, 36 validation, 35 test; thresholds chosen on
the 1,433 validation pictures; one run, one fixed seed, no second seed; frozen data only.
Population table: test pictures 1391, passing 1056, failing 335, tagged test 1356, clean test 35,
tagged test that pass 1021, training pictures 6613, validation pictures 1433, pictures with no
label 238, those in training and validation 203, training with no label 167, validation with no
label 36.

## Layout

- Set every sheet to print one page wide (fitToWidth 1).
- Row heights must fit wrapped text: recompute for the longest wrapped cell in the row; no clipped
  text on any sheet.

## Hard rules to honour

`docs/reference/workbook_rules.md` in full, and `tools/check_workbook.py` must exit 0. No internal
paths, run ids, file names, em dashes or role attribution anywhere. No sheet may name the ten-tag
comparison.
