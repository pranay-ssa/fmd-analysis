---
title: What the size-tag split rule does to the three heads, before any build
date: 2026-12-02
type: result
status: active
where: docs/size_tag_split_impact_20261202.md
---

# Size-tag split rule: impact on 17-column, LP10 and OOI7

**Outcome: declined.** The lead declined this rule on 3 December. This document stays as a measurement
and an idea, not a plan. Nothing was built, the frozen split stands, and the rule is not raised again
unless it is asked for.

Read-only analysis. Nothing was built. The rule comes from the user on 2 December: a picture carrying at
least one size-tagged instance of Foreign Matter, Fiber, Extraneous Polymer or HEMA belongs in train; a
picture whose debris is entirely untagged belongs in validation or test; Bubble, Bubble Cluster and Wet
Package keep the parent assignment.

## Headline

All three heads change, because they share one picture-level assignment. **1,760 of 13,778 pictures
move, 12.8%.** The split stops being 70/15/15 and becomes 74.3 / 12.9 / 12.9. Two of the four gated
classes become unmeasurable in test without a tagged guard.

## Pictures that move

| Move | Pictures |
|---|---:|
| Validation to train (tagged debris) | 560 |
| Test to train (tagged debris) | 566 |
| Train to validation (untagged debris) | 260 |
| Train to test (untagged debris) | 268 |
| Validation to test (untagged, re-paired) | 51 |
| Test to validation (untagged, re-paired) | 55 |
| Total moved | 1,760 |
| Staying put | 12,018 |

Groups on the parent rows: tagged debris (A) 3,739, untagged-only debris (B) 756, no debris box (C) 9,283.

## Split sizes per head

| Split | 17 columns before | after | LP10 before | after | OOI7 before | after |
|---|---:|---:|---:|---:|---:|---:|
| Train | 9,636 | 10,234 | 6,446 | 6,649 | 7,117 | 7,715 |
| Validation | 2,071 | 1,775 | 1,397 | 1,309 | 1,529 | 1,233 |
| Test | 2,071 | 1,769 | 1,356 | 1,241 | 1,526 | 1,224 |

Shares after the rule: parent 74.3 / 12.9 / 12.9; LP10 72.3 / 14.2 / 13.5; OOI7 75.8 / 12.1 / 12.0.

## Per-class pictures, before and after

| Class | Train | Validation | Test |
|---|---|---|---|
| P1_MPP | 999 to 999 | 214 to 214 | 214 to 214 |
| P1_ML | 1,060 to 1,086 | 227 to 216 | 227 to 212 |
| P2_LOC | 1,099 to 1,120 | 235 to 226 | 236 to 224 |
| P2_DC | 1,393 to 1,528 | 299 to 239 | 299 to 224 |
| P1_NL | 505 to 522 | 108 to 100 | 108 to 99 |
| P1_FL | 410 to 393 | 88 to 98 | 88 to 95 |
| P2_LD | 1,486 to 1,510 | 319 to 320 | 319 to 294 |
| P1_COC | 572 to 572 | 122 to 122 | 122 to 122 |
| P2_FOV | 156 to 156 | 33 to 33 | 33 to 33 |
| P1_PPM | 739 to 739 | 158 to 158 | 158 to 158 |
| P2_BB | 6,908 to 7,483 | 1,480 to 1,198 | 1,481 to 1,188 |
| P2_BC | 3,507 to 3,761 | 751 to 624 | 752 to 625 |
| P3_FM | 1,656 to 1,658 | 355 to 349 | 355 to 359 |
| P3_FIB | 977 to 1,331 | 209 to 39 | 209 to 25 |
| P2_WP | 586 to 598 | 125 to 122 | 126 to 117 |
| P3_HE | 236 to 337 | 50 to 0 | 51 to 0 |
| P3_EP | 712 to 1,015 | 152 to 1 | 153 to 1 |

## Reading

- **Foreign Matter holds** because 708 of its pictures are in the untagged group, which lands in
  validation and test.
- **Fiber, Extraneous Polymer and HEMA collapse** in test: 209 to 25, 153 to 1, 51 to 0. Untagged
  instances available in the whole store are Fiber 78, Extraneous Polymer 2, HEMA 0.
- **The packaging classes lose 15 to 20 percent of test** because tagged-debris pictures also carry them.
- **LP10 moves even though no lens column has a size tag**, because lens pictures are the same pictures
  as debris pictures. P2_DC loses a quarter of its test support (299 to 224).
- The two heads' test sets stop being the same pictures if the rule is applied to the object head only.

## Decision needed

1. One shared assignment across all heads, or the object head only. Shared keeps heads comparable and
   shrinks all three; head-only keeps the lens numbers as frozen and ends the shared test set.
2. If shared, the tagged guard: untagged instances are Foreign Matter 958, Fiber 78, Extraneous Polymer 2,
   HEMA 0, so a guard is the only way to score HEMA and Extraneous Polymer at all. Options put so far: up
   to 40 pictures per gated class half val half test, no guard, or 10% of each class's tagged pictures.

## Evidence

| What | Where |
|---|---|
| Analysis script, read-only | `vm/ops/analyse_size_tag_split_effect.py` |
| Population groups and moves | recomputed from the parent split, `labels_17.csv`, and the v2 gate and box tables |
| Builder prepared but not run | `vm/ops/build_gated_ooi7_split.py --guard N`, writes a new OOI folder only |
