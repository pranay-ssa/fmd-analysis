---
title: "Ticket 058: lead workbook"
date: 2026-12-10
type: task
status: active
where: docs/wayfinder/tickets/058-lead-workbook.md
---

# Ticket 058: lead workbook

Type: `wayfinder:task` (AFK). Map: FM&Debris diagonal study. Depends on 055 and 056.

## Question

Build the workbook that answers the lead's questions in the order she asked them: how many
FM&Debris images are above and below threshold, whole dataset and per class, per split, with
frozen and augmented kept separate.

## Sheets

1. Counts, frozen: per class per split, above and below, counts primary.
2. Counts, augmented: same shape, on the chosen basis, with the basis named.
3. Union and overlap: images carrying more than one of the four classes, so the union row
   reconciles.
4. Box-level detail: every FM&Debris object with its diagonal and above/below.
5. Tag comparison (exploratory, kept apart from the asked numbers): tagged against measured,
   including the untagged-over-cut group.
6. Definitions: every term with its sense, the scale, the cut and the populations.

## Rules

`docs/reference/workbook_rules.md` and the presentation block in `AGENTS.md`: field-standard
terms, counts primary, population in every header, result first, no internal names, no em
dash. Built by a delegated workbook worker and verified by a second agent.

## Done when

The workbook opens clean on both checkers, every headline count matches ticket 055's verified
block, and no cell states a number that is not also a row or column total in the same sheet.

## Resolution (10 December)

Done: `FMD_Above_Below_Workbook_20261210.xlsx` in `reports/fmnd_study_20261210/`, built
from `build_final_workbook.py` after the review round's eight changes (three summary
tables by population, the tag on every row, definitions without a sense column, a short
explanation and a reading point on every sheet, the boxes sheet clarified as objects
versus pictures, the extra sheet explaining the earlier size-gate tags against the
diagonal, populations separated throughout, tagged/untagged tables for frozen and
augmented).

- Gate `tools/check_workbook.py`: 1,430 checks, zero failures.
- Blind cross-check: 36 check groups, zero failures; every table compared cell by cell.
- The union row counts each picture once (frozen 4,495 of 5,115 tag-row appearances;
  augmented 2,491 of 2,957).

**Kept open** until the lead's green light (user instruction, 10 December): the workbook is
built and passes both checks, but the ticket closes only when she confirms it.

## Status (14 December)

The workbook and the comparison are built and verified (1,430 gate checks, 36 blind-check
groups, 165 docx checks, all zero failures) and have not been shared. They go to the client
meeting of 14 December with the findings.
