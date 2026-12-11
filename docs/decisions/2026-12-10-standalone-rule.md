---
title: Standalone classes exclude every other label (lead ruling)
date: 2026-12-10
type: decision
status: active
where: docs/decisions/2026-12-10-standalone-rule.md
---

# Standalone classes exclude every other label

## Decision

A picture carrying P1_MPP (Missing Primary Package), P1_PPM (Package Misalignment),
P1_COC (Cavity Off Center) or P2_FOV (View Obstructed; F2_FOV is the same class) carries
no other tag, no box and no size gate. The lead confirmed on 10 December that the rule
applies to the data as delivered: the other labels are removed from the CSV, not kept.

## Applied to the frozen splits (10 December)

160 pictures carried a standalone class with another label (102 train / 31 val / 27 test).
The correction keeps the standalone tag and removes:

- every other tag column in `labels_17` and `labels_10` (co-tags: Dirty Camera 150, Bubble
  12, Bubble Cluster 3, Wet Package 2, Lens Off Center 1, Fiber 1);
- the boxes those pictures carried, at the label level (`labels_7` object columns);
- the one size gate that belonged to a removed box (`gate_fiber` on
  `20241206_211701_L25_C1_9610.bmp`);
- the 12 OOI7 rows that held no object class after the removal (7,117 / 1,529 / 1,526
  becomes 7,108 / 1,528 / 1,524; 10,160 rows).

The split assignment is unchanged: no re-stratification. The previous builds are archived
beside the live folders as `*_superseded_20261210`.

## Effect on pass/fail

One verdict changes: `20241206_211701_L25_C1_9610.bmp` carried P1_PPM and a Fiber box whose
longest side is 876.8 microns (diagonal 897.2), so it failed on the size flag. With the box
removed it passes. Frozen list: 5,270 Fail / 8,508 Pass becomes **5,269 / 8,509** (md5
`1b7416fff41a9f09b1bfd4b21b7582a1`). The augmented list is unchanged at **3,390 / 2,252**,
because the one copy of that picture carries only its transplanted Wet Package label.

## Effect on the FM&D above/below study

The picture leaves the FM&D set: frozen 4,495 carrying / 3,948 above / 547 below becomes
**4,494 / 3,947 / 547**; Fiber 1,395 / 1,325 / 70 becomes 1,394 / 1,324 / 70; total 6,986 /
6,170 / 816 becomes 6,985 / 6,169 / 816. The workbook and comparison already with the lead
show the pre-ruling numbers; a v2 is required if they are to carry the rule.

## Standing

This rule applies to every experiment and analysis from 10 December until the lead says
otherwise. Any future build that reads the box store must exclude boxes on standalone
pictures. `boxes_v2` still holds those 212 box rows; the split tables and the pass/fail
lists apply the rule, and an FM&D rebuild must filter them or read a corrected box table.
