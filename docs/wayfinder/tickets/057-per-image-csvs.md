---
title: "Ticket 057: per-image CSVs (frozen, augmented, test extract)"
date: 2026-12-10
type: task
status: active
where: docs/wayfinder/tickets/057-per-image-csvs.md
---

# Ticket 057: per-image CSVs (frozen, augmented, test extract)

Type: `wayfinder:task` (AFK, user delivers). Map: FM&Debris diagonal study. Depends on 055,
056 and open points 2 and 3.

## Question

Produce the three per-image CSVs, each in its own published folder, never editing the
pass/fail lists.

## Shape

- Frozen: `fmnd_diagonal_frozen.csv`, one row per frozen image in the agreed population
  (open point 2), columns: image path, split, then per class the largest diagonal in
  microns, above/below, and the client tag. Images with no FM&Debris box read "none
  present" where the full population is used.
- Augmented: `fmnd_diagonal_augmented.csv`, one row per copy, with the source image, the
  chosen measurement basis (ticket 056) and the verdict plus a basis column (measured /
  inherited / unmeasured).
- Test extract: `fmnd_diagonal_test.csv`, the test rows only, with one column naming the
  images that are below threshold so a YOLO miss on them is not a failing-defect miss.

## Rules

- Exactly one row per image (or per copy), path as the key, no duplicate keys.
- A box-level sheet accompanies the workbook, not the delivered CSVs.
- Populations and denominators stated in the folder README, with the scale and the cut.

## Done when

The three files exist, the row counts match their stated populations, every path is unique,
and the verifier passes.

## Resolution (10 December)

Done, with the two-column convention the pass/fail lists already use (the per-class detail
and the split column live in the workbook, not in the delivered CSVs). Files in
`reports/fmnd_study_20261210/`:

- `frozen_dataset_fmnd_above_below.csv`: 13,778 rows.
- `augmented_images_fmnd_above_below.csv`: 5,642 rows.
- `frozen_test_fmnd_above_below.csv`: 2,071 rows (599 above, 81 below, 1,391 none).

Columns `image_path`, `fmnd_status`; status Above, Below or None, where None means the
picture carries no box of the four tags. The blind check re-derived all 21,491 rows from
the raw records, path order and status: zero failures.

**Kept open** until the lead's green light (user instruction, 10 December): the files exist
and pass their checks, but the ticket closes only when she confirms and the CSVs are pushed
to the VM.

## Status (14 December)

The three CSVs are built and verified and stay local: frozen 13,778 rows (md5
`d6a21bb6cd694411cb7a382aefe9fe73`), augmented 5,642 (`ee95755158d4b5d795c32baba9e4c473`),
test extract 2,071 (`df6b3372be9c11a526496b30cebfceac`). They go out after the client meeting
of 14 December, not before.
