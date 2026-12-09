---
title: Build spec - pictures with no label inference workbook
date: 2026-12-09
type: protocol
status: active
where: experiments/frozen_data_experiments/multilabel_lp10/clear_inference/BUILD_SPEC.md
---

# Build spec: pictures with no label inference workbook

The spec for the draft workbook that shows what the two lens-presentation models
say about pictures that carry no label. The main session writes this file; a
workbook worker builds the book from it; an independent agent verifies the built
book against `docs/reference/workbook_rules.md`. Nothing in the book is typed by
hand: every number comes from the two saved result files named below.

## Population and sources

- **Population:** 238 pictures that carry no label. 42 are Clear pictures held in
  the frozen store, 196 are the new pictures received without a label. The 4
  pictures in the 200-picture delivery that the store already holds by content
  fingerprint are excluded, so they are not counted twice.
- **Both models were run over the identical 238 pictures in the identical order.**
  Assert this in the verifier before any comparison is read.
- **Source of every number:**
  - `results_baseline.csv` and `results_augmented.csv`, one row per picture, with
    the probability for each of the ten tags, the tag ranked first, the count of
    tags above the model's own threshold and above 0.50, and which tags fired.
  - `summary_baseline.json` and `summary_augmented.json`, which hold each model's
    own threshold per tag and the aggregates.
- **The two models are named Baseline and Augmented in the book.** No run
  identifier, date-as-identifier, folder, file name or script name appears in any
  cell.

## Rules that bind the build

Read these before writing the builder:

- `docs/reference/workbook_rules.md` - the 32 rules and the 6 build rules.
- `docs/reference/workbook_vocabulary.md` and `experiments/workbook_vocabulary.py`
  - header names, definitions and `SENSE`.
- The xlsx skill's deliverable section.

Non-negotiables, with the rule id:

- W13 every sheet: title in A1, one plain line over 40 characters in A2 saying
  what it shows and over what population.
- W14 no sheet wider than 12 columns. The widest sheet here is 5.
- W15 two operating points are two tables, never side-by-side columns.
- W01, W03 every word in a header or in a row label that has numbers beside it
  must appear on the Definitions sheet, same spelling. `tools/check_workbook.py`
  enforces this and fails the build.
- W02 the Definitions sheet prints three columns: term, sense, meaning. Sense is
  one of count, rate, score, rule, label, set.
- W11 a count written in a sentence must exist as a cell somewhere in the book.
- W24 no path, file extension, run identifier. W25 no role attribution. W26 no
  em dash anywhere.
- W05 field-standard terms. Use `HEADERS` from `workbook_vocabulary.py` for
  Tag, Threshold, Predicted positives, Difference.
- P04 the verifier recomputes every number from the two CSVs and the two JSON
  files, and is proved to fail on a tampered copy.

## Sheet list, in order

Nine sheets. Sheet 1 answers the question; sheets 2 to 5 are the two operating
points for each model as four separate tables; sheet 6 is the comparison; sheets
7 and 8 explain where the difference comes from; sheet 9 defines the words.

### 1. Summary

- A1: `What the model tags on pictures that carry no label`
- A2: `Two models over the same 238 pictures with no label, counted at each
  model's own threshold and at 0.50. Every number is a count of pictures.`
- Table A, header `Model | Pictures that get at least one tag | Pictures that get
  no tag | Pictures examined`
  - `Baseline | 196 | 42 | 238`
  - `Augmented | 199 | 39 | 238`
- Table B, the same four headers, at 0.50
  - `Baseline | 211 | 27 | 238`
  - `Augmented | 221 | 17 | 238`
- Table C, header `Population | Pictures examined | Baseline gets a tag |
  Augmented gets a tag`
  - `Clear pictures | 42 | 32 | 34`
  - `New pictures | 196 | 164 | 165`
  - `Total | 238 | 196 | 199`
- One line under Table C: `Rows are per model; the same pictures are counted
  once for each model.`
- Table A and Table B are separated by a heading row naming the operating point,
  so the two operating points never share a table.

### 2. Baseline at its threshold

- A1: `Baseline: tags the model gives the pictures`
- A2: `The baseline model over the 238 pictures with no label, counting for each
  tag how many pictures receive it at that tag's own threshold.`
- Header `Tag | Threshold | Predicted positives`, ten rows in the model's own tag
  order, then one line: `Rows are not additive: one picture can receive more than
  one tag.`

| Tag | Threshold | Predicted positives |
|---|---|---|
| Missing Primary Package | 0.40 | 0 |
| Multiple Lens | 0.40 | 38 |
| Lens Off Center | 0.60 | 45 |
| Dirty Camera | 0.60 | 149 |
| No Lens | 0.65 | 0 |
| Folded Lens | 0.60 | 1 |
| Low Dose | 0.90 | 0 |
| Cavity Off Center | 0.65 | 0 |
| View Obstructed | 0.90 | 0 |
| Primary Package Misalignment | 0.90 | 0 |

### 3. Baseline at 0.50

- A1: `Baseline: tags the model gives at threshold 0.50`
- A2: `The baseline model over the same 238 pictures with no label, counting for
  each tag how many pictures receive it when the threshold is 0.50 for every
  tag.`
- Header `Tag | Predicted positives`, same tag order: 0, 19, 54, 163, 0, 1, 3,
  0, 0, 0. Same non-additive line.

### 4. Augmented at its threshold

- A1: `Augmented: tags the model gives the pictures`
- A2: `The augmented model over the 238 pictures with no label, counting for each
  tag how many pictures receive it at that tag's own threshold.`
- Header `Tag | Threshold | Predicted positives`, same tag order:

| Tag | Threshold | Predicted positives |
|---|---|---|
| Missing Primary Package | 0.80 | 0 |
| Multiple Lens | 0.40 | 17 |
| Lens Off Center | 0.65 | 110 |
| Dirty Camera | 0.75 | 95 |
| No Lens | 0.20 | 1 |
| Folded Lens | 0.60 | 1 |
| Low Dose | 0.90 | 0 |
| Cavity Off Center | 0.90 | 0 |
| View Obstructed | 0.65 | 0 |
| Primary Package Misalignment | 0.35 | 0 |

### 5. Augmented at 0.50

- A1: `Augmented: tags the model gives at threshold 0.50`
- A2: `The augmented model over the same 238 pictures with no label, counting for
  each tag how many pictures receive it when the threshold is 0.50 for every
  tag.`
- Header `Tag | Predicted positives`, same tag order: 0, 8, 125, 124, 0, 2, 1,
  0, 0, 0. Same non-additive line.

### 6. Baseline against augmented

- A1: `Baseline against augmented`
- A2: `The same 238 pictures with no label counted for both models, first at each
  model's own threshold, then at 0.50, then tag by tag.`
- Table A, header `Count | Baseline | Augmented`
  - `Pictures that get at least one tag at the chosen threshold | 196 | 199`
  - `Pictures that get no tag at the chosen threshold | 42 | 39`
- Table B, the same three headers
  - `Pictures that get at least one tag at threshold 0.50 | 211 | 221`
  - `Pictures that get no tag at threshold 0.50 | 27 | 17`
- Table C, header `Tag | Baseline | Augmented | Difference`, ten rows in tag
  order. Difference is the augmented count minus the baseline count.

| Tag | Baseline | Augmented | Difference |
|---|---|---|---|
| Missing Primary Package | 0 | 0 | 0 |
| Multiple Lens | 38 | 17 | -21 |
| Lens Off Center | 45 | 110 | 65 |
| Dirty Camera | 149 | 95 | -54 |
| No Lens | 0 | 1 | 1 |
| Folded Lens | 1 | 1 | 0 |
| Low Dose | 0 | 0 | 0 |
| Cavity Off Center | 0 | 0 | 0 |
| View Obstructed | 0 | 0 | 0 |
| Primary Package Misalignment | 0 | 0 | 0 |

- One line under Table C: `Difference is the augmented count minus the baseline
  count.`

### 7. Top tag

- A1: `The tag that comes first on each picture`
- A2: `Each of the 238 pictures with no label grouped by the tag the model gives
  the highest probability, for both models. The ten tags are listed whether or
  not they come first.`
- Header `Top tag | Baseline pictures | Augmented pictures`, ten rows in tag
  order, then `Total | 238 | 238`.

| Top tag | Baseline pictures | Augmented pictures |
|---|---|---|
| Missing Primary Package | 0 | 1 |
| Multiple Lens | 10 | 2 |
| Lens Off Center | 50 | 114 |
| Dirty Camera | 175 | 120 |
| No Lens | 0 | 0 |
| Folded Lens | 0 | 1 |
| Low Dose | 3 | 0 |
| Cavity Off Center | 0 | 0 |
| View Obstructed | 0 | 0 |
| Primary Package Misalignment | 0 | 0 |
| Total | 238 | 238 |

Both columns must add to 238. This table is additive, unlike sheets 2 to 5.

### 8. Confidence distribution

- A1: `How high the top probability is`
- A2: `The 238 pictures with no label grouped by the highest probability the
  model gives any tag, for both models. Every picture falls in exactly one band.`
- Header `Top predicted probability | Baseline pictures | Augmented pictures`,
  then `Total | 238 | 238`.

| Top predicted probability | Baseline pictures | Augmented pictures |
|---|---|---|
| Below 0.50 | 27 | 17 |
| 0.50 to 0.75 | 65 | 32 |
| 0.75 to 0.90 | 79 | 53 |
| 0.90 and above | 67 | 136 |
| Total | 238 | 238 |

Both columns must add to 238.

### 9. Definitions

- A1: `Words used in this book`
- A2: `Every word that appears as a header or a row label, with what kind of
  quantity it is and what it means.`
- Header `Term | Sense | Meaning`, three columns. Sense is one of count, rate,
  score, rule, label, set.

Rows, in this order, meanings to be written by the builder in one plain sentence
each (no numbers in a meaning):

| Term | Sense |
|---|---|
| Pictures examined | count |
| Clear picture | set |
| New pictures | set |
| Population | set |
| Baseline | label |
| Augmented | label |
| Model | label |
| Tag | label |
| Label | label |
| Top tag | label |
| Threshold | score |
| Predicted positives | count |
| Difference | count |
| Top predicted probability | score |
| Count | count |
| Total | count |
| Missing Primary Package | label |
| Multiple Lens | label |
| Lens Off Center | label |
| Dirty Camera | label |
| No Lens | label |
| Folded Lens | label |
| Low Dose | label |
| Cavity Off Center | label |
| View Obstructed | label |
| Primary Package Misalignment | label |

Sense notes for the three that are easy to get wrong:

- `Clear picture` is a set: a picture from the labelled set with no mark at all.
  It is not the same set as a picture with no label, and the meaning must say so
  (W12).
- `New pictures` is a set: pictures received without a label, outside the
  labelled set.
- `Threshold` is a score, and the meaning must say one table uses 0.50 for every
  tag while the others use the tag's own value.

## Expected values, for the verifier

The verifier recomputes these from the CSV and JSON sources and fails on any
disagreement. They are given here so a wrong build cannot define its own truth.

- Population: 238 pictures, 42 Clear, 196 new, identical in both files and in the
  same order.
- Summary Table A: baseline 196 / 42 / 238, augmented 199 / 39 / 238.
- Summary Table B: baseline 211 / 27 / 238, augmented 221 / 17 / 238.
- Summary Table C: 42 / 32 / 34, 196 / 164 / 165, total 238 / 196 / 199.
- Sheets 2 to 5 per-tag counts and thresholds: as tabulated above.
- Sheet 6 Tables A and B as tabulated; Table C differences -21, 65, -54, 1 and
  zero elsewhere.
- Sheet 7 columns add to 238 each.
- Sheet 8 columns add to 238 each.

## Build conventions

- Build through a JSON or Python spec so a correction is a rebuild, never a hand
  edit (P06).
- `wb.properties.creator` and `wb.properties.lastModifiedBy` are `Pranay`.
- Every sheet: landscape, A3, `fitToWidth=1`, `fitToHeight=0`, freeze the header
  row of each table, column widths set so no label clips.
- No charts in this draft. The reader will edit the file, and a rebuild drops
  charts, so a chart is added only when the sheet list is final.
- Two tables on one sheet share column widths: set the widths once to the widest
  need on that sheet.
- Long note rows are merged across the table's columns with the row height
  computed, so nothing clips on export.

## Verification the build must pass

1. `uv run python tools/check_workbook.py <book>` - zero failures. Quote the
   check count.
2. The book's own verifier - recomputes every number from the four source
   files, zero failures. Quote the check count.
3. Tamper test - copy the book, change one cell, run the verifier on the copy's
   own path, require exit 1 naming that cell.
4. Author check - reload and require `Pranay` on both properties.
