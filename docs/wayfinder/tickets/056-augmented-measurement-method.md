---
title: "Ticket 056: augmented population and measurement method"
date: 2026-12-10
type: task
status: active
where: docs/wayfinder/tickets/056-augmented-measurement-method.md
---

# Ticket 056: augmented population and measurement method

Type: `wayfinder:task` (AFK). Map: FM&Debris diagonal study. Depends on: the user's answer
to open point 4.

## Question

What is measured, and how, on the 5,642 augmented copies, which ship no box geometry?

## Facts

- Delivery table `run/passfail_task2_20261209/labels_lp10_aug.csv`: 5,642 rows, LP columns
  only, all `split=train`, 2,976 distinct sources, every source resolves in `split.csv`
  and every source is train-side.
- 2,603 copies come from 1,380 source images carrying an FM&Debris box.
- Variant tokens: A 2,113, B 1,162, D 1,132, C 825, Dfull 410. The C/Dfull variants are the
  box-editing ones (2,691 dropped label cells over 1,280 rows, per the intake docs), so
  their geometry is not provably the source's.

## Options as put to the user

- (a) Inherit the source diagonals for every copy. Simple, complete, wrong wherever a
  variant moved or resized a box.
- (b) Inherit only where geometry is provably unchanged (A and B variants, 3,275 copies) and
  mark the rest unmeasured with their count.
- (c) Report augmented counts without a measured above/below split (state the population and
  its sources, no diagonal classification).

## Done when

The chosen method is written here as a resolution, the augmented per-image table exists, and
its totals are checked against the source-level counts of ticket 055.

## Resolution (10 December)

Resolved on new evidence, outside the three options. The delivery does ship per-copy box
geometry after all: the teammate's `boxes.csv` under the augmented root holds **34,967
boxes over 3,858 copies** (Foreign Matter 1,354, Fiber 1,334, Extraneous Polymer 621, HEMA
969 boxes). Copies are therefore measured on their own boxes, with no inheritance.

- Picture level, augmented: 2,491 copies carry at least one of the four classes, 2,222
  above and 269 below. Every copy is train-side and every source is train-side; the join is
  total with zero mismatches.
- Four Foreign Matter copies carry the inherited size flag with no above-threshold box left
  after editing; the workbook's extra sheet names them.
- The three options above are moot and stay recorded only as history.

**Kept open** until the lead's green light (user instruction, 10 December): the augmented
measurement stands, but the ticket closes only with her confirmation.

## Status (14 December)

Work state unchanged: copies are measured on their own delivered box geometry. The delivery is
now gated on the client meeting of 14 December; the above/below files have not been shared.
