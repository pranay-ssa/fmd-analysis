---
title: "Ticket 055: diagonal measurement core, frozen"
date: 2026-12-10
type: task
status: active
where: docs/wayfinder/tickets/055-diagonal-measurement-core-frozen.md
---

# Ticket 055: diagonal measurement core, frozen

Type: `wayfinder:task` (AFK). Map: FM&Debris diagonal study. Depends on: nothing.

## Question

Build the frozen-side measurement: every FM&Debris object measured by the box diagonal, and
every frozen image classified per class by its largest diagonal.

## Build

1. Object table: from `run/frozen_store_20261124/labels/boxes_v2.csv`, rows whose code is
   `P3_FM`, `P3_FIB`, `P3_EP` or `P3_HE`. Columns: picture_key, basename, class, box width,
   box height, `diagonal_px`, `diagonal_um`, above/below at `cut_px = 300 / 15.337`.
   Width and height are `abs(xbr - xtl)` and `abs(ybr - ytl)`; rotation is not used.
2. Image x class table: one row per (picture_key, class) with the count of boxes of that
   class, the largest diagonal, its microns, above/below, and the client tag from
   `gates_4.csv`. Join split from `split.csv` on md5 (split values are `train`, `val`,
   `test`).
3. Counts: images, above and below, per class per split and for the four-class union, with
   the client-tag comparison (`tagged & above`, `tagged & below`, `untagged & above`,
   `untagged & below`).
4. Carry the caveats in the output: an untagged HEMA object means unassessed, not small;
   the client's tag is set by the largest box only, so a tagged image can hold smaller
   below-threshold boxes of the same class; the untagged-over-cut group is a diagonal
   finding, not a client verdict change.

## Inputs

- `run/frozen_store_20261124/labels/boxes_v2.csv` (120,243 boxes; 4,812 FM, 2,829 Fiber,
  1,083 EP, 348 HEMA).
- `experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124/split.csv`
  (13,778 rows; 9,636 / 2,071 / 2,071).
- `experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124/gates_4.csv`.

## Done when

The two tables and the count block exist under `run/fmnd_diagonal_20261210/`, and a second
implementation (different join direction, e.g. iterate the split rows and look boxes up)
reproduces every count exactly.

## Resolution (10 December)

Done. The frozen tables and the count block live in `run/fmnd_diagonal_20261210/`
(`objects_fmnd.csv`, `images_class.csv`, `images_wide.csv`, `counts_fmnd.json`, with its
own `verify_fmnd.py`); the consolidated core and the deliverable builders live in
`run/fmnd_study_20261210/` (`fmnd_core.py`, `counts_diagonal.json`).

- Object totals re-derived: Foreign Matter 4,812, Fiber 2,829, Extraneous Polymer 1,083,
  HEMA 348.
- Picture level, frozen: 2,366 / 1,395 / 1,017 / 337 per class; union 4,495, of which
  3,948 above and 547 below. Per split (union): train 3,141 (2,753 / 388), val 674
  (596 / 78), test 680 (599 / 81).
- Tag cross-tab, frozen: every tagged picture is also above on the diagonal; the untagged
  over-cut group is 240 picture-tag instances (FM 218, Fiber 21, EP 1, HEMA 0).
- The second implementation (`blind_verify.py`, different join direction) re-derived every
  table cell and the object totals from the raw records: zero failures.

**Kept open** until the lead's green light (user instruction, 10 December): the frozen
measurement and its verification stand, but the ticket closes only with her confirmation.

## Status (14 December)

Work state unchanged: the measurement core is frozen, verified and carries the standalone
ruling. The delivery is now gated on the client meeting of 14 December rather than a lead green
light; the above/below files have not been shared.
