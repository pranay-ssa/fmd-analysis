---
title: Presentation conventions for every deliverable
date: 2026-11-26
type: decision
status: active
where: docs/decisions/2026-11-26-presentation-conventions.md
---

# Presentation conventions for every deliverable

## Decision

Every workbook, report and deck we send follows one set of conventions, held in code and not in a
prompt. The conventions are:

1. **Headers use the field-standard term; the explanation lives on a definitions sheet.** Support,
   predicted positives, false negatives (FN), false positives (FP), precision, recall, F1, threshold,
   AUPRC, AUROC, exact match, macro average. A header never carries a plain substitute such as
   "missed", "false marks", "carried" or "marked", and it never carries a bracketed gloss beyond the
   standard abbreviation.
2. **One definitions sheet per workbook.** It lists every term the book uses with one plain sentence.
   No table explains its own columns inline; at most it names the population and says which row is
   totals and which is macro average.
3. **A rate column says it is a percent.** A 0 to 1 score (AUPRC, AUROC) does not. A fraction never
   shares a column with a percent.
4. **Totals and averages are two rows.** A totals row carries counts only. A macro average row carries
   rates only.
5. **Two operating points are two tables.** A fixed 0.50 view and the validation-chosen view are
   separate sheets, not sixteen columns in one row.
6. **Every sheet opens with a title and one plain line** saying what it shows and over what population.
7. **No internal names, no role attribution, no em dashes** in a reader-facing file.

## Why

The corrections repeated across experiments were logistical, not analytical: a substitute word in a
header, a metric explained under one table and not the next, one page carrying two thresholds, a
number stored as a fraction where the neighbouring column was a percent. Each cost a review round and
a rebuild. Holding the vocabulary in one module makes the same word mean the same thing in every book,
and a checker catches the rest before the file is sent.

## How it is held

- `experiments/workbook_vocabulary.py` is the single source of headers and definitions. Builders take
  headers from `HEADERS`, print the definitions sheet from `DEFINITIONS`, and label a totals row with
  `total_row(n)`. Verifiers look the same strings up through the module, so a renamed header fails a
  check instead of shifting a column.
- `tools/check_workbook.py` is the pre-send gate for any workbook, not just this experiment's. It
  checks the title and description on every sheet, the width limit, banned header substitutes,
  definitions coverage for every standard term used, internal paths, run ids, file extensions, em
  dashes and role attribution. Non-zero exit blocks the send.
- `docs/reference/workbook_vocabulary.md` holds the rule in prose for whoever writes the next builder.

## Consequence for existing artifacts

The ten-tag workbook follows the conventions. The earlier 17-column workbook predates them and
currently fails the checker on four missing sheet descriptions and two tables wider than twelve
columns. It is migrated when it is next rebuilt, not hand-edited.
