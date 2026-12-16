---
title: "Map: FM&Debris diagonal above/below-threshold study"
date: 2026-12-10
type: protocol
status: active
where: docs/wayfinder/fmnd_diagonal_study_map_20261210.md
---

# Map: FM&Debris diagonal above/below-threshold study

## Destination

Counts of the four size-gated classes (Foreign Matter, Fiber, Extraneous Polymer, HEMA -
"FM&Debris") above and below the 300 micron threshold, measured by the **diagonal of each
defect box**, for the whole dataset: frozen and augmented kept separate, per split
(train / val / test), per class and combined. Delivered as two per-image CSVs (frozen,
augmented), a test-set extract for YOLO evaluation, and one lead workbook. Truth-side only:
no model output enters the counts.

## The requirement (lead, Slack 10 December; transcribed in the session handoff)

- Whole OOI data: frozen **and** augmented, the four classes in both.
- Augmented is internal; the client-facing population stays the frozen set.
- Size measured by the **box diagonal**, deliberately not the longest side the client used.
- Pass/fail stays a separate CSV; FM&Debris above/below is its own CSV.
- Counts for the whole dataset and for each of the four tags, **per split**.
- Per-image CSV separated frozen / augmented, plus a **test-set** extract that marks
  below-threshold images so a YOLO miss on them is not a miss of a failing defect.

## Measurement spec (as consolidated with the user)

- `diagonal_px = hypot(abs(xbr - xtl), abs(ybr - ytl))`; rotation-invariant, so the box
  rotation column is not used.
- `microns = diagonal_px x 15.337` (recorded scale). `cut_px = 300 / 15.337 = 19.5605`.
- Above threshold means **greater than** 19.5605 px; at or below passes.
- Counting unit: **images, once per class**. An image holding several boxes of one class is
  measured by its **largest** diagonal. Box-level detail goes to a secondary sheet.
- Population: every image carrying at least one FM&Debris annotation, frozen and augmented
  kept separate, splits preserved.

## What the data supports (first pass, re-derived 2026-12-10)

From `boxes_v2.csv` (codes `P3_FM`, `P3_FIB`, `P3_EP`, `P3_HE`), `split.csv` (splits are
labelled `train` / `val` / `test`) and `gates_4.csv`. The builder recomputes these; the
verifier checks them against a second implementation before anything is delivered.

| Class | Images (frozen) | Above | Below | Client-tagged | Tagged & above | Untagged & above |
|---|---|---|---|---|---|---|
| Foreign Matter | 2,366 | 1,618 | 748 | 1,400 | 1,400 | 218 |
| Fiber | 1,395 | 1,325 | 70 | 1,304 | 1,304 | 21 |
| Extraneous Polymer | 1,017 | 1,014 | 3 | 1,013 | 1,013 | 1 |
| HEMA | 337 | 337 | 0 | 337 | 337 | 0 |
| Any of the four (union) | 4,495 | 3,948 | 547 | 3,739 | - | - |

Per split, union of the four classes: train 3,141 (2,753 above / 388 below), val 674
(596 / 78), test 680 (599 / 81).

Two structural facts the study has to state, both from this pass:

1. **No client size tag sits below the diagonal cut.** Every tagged image is above on its
   largest diagonal, so the diagonal debate is not about tagged images. It surfaces **240
   untagged images** (218 FM, 21 Fiber, 1 EP) whose largest diagonal is over the cut: under
   the client's tag rule they pass; measured by the diagonal they are above.
2. **Every tagged image has a box of its class**, so no tag needs a "no geometry" bucket.

Augmented delivery (5,642 rows, all `split=train`, every source train-side): the
teammate's tables carry per-copy box geometry after all - `boxes.csv` under the augmented
root holds 34,967 boxes over 3,858 copies (Foreign Matter 1,354, Fiber 1,334, Extraneous
Polymer 621, HEMA 969 boxes). Copies are measured on their own boxes, no inheritance.
Picture level: 2,491 copies carry at least one of the four classes, 2,222 above, 269
below. Four Foreign Matter copies carry the inherited size flag with no above-threshold
box left after editing.

## Open points (all settled, 10 December)

1. Pass/fail CSV basis: stays tag-based (the client requirement); `frozen_dataset_pass_fail.csv`
   already is it, and the diagonal measure lives only in the FM&Debris files.
2. Frozen FM&Debris per-image CSV population: settled as all 13,778 rows, with None where a
   picture carries no box of the four tags.
3. Test-set extract population: settled as all 2,071 test rows.
4. Augmented measurement: settled - the delivery ships per-copy box geometry (`boxes.csv`),
   so copies are measured on their own boxes; the earlier three options are moot.

## Status 14 December

**The above/below files have not been shared.** They go to the client in the meeting of
14 December, together with the workbook and the comparison; the input from that meeting decides
whether the work is delivered as built. The pass/fail lists are a separate delivery and went to
the team on 14 December.

Two questions are with the client and both touch this study: whether the diagonal reading is
accepted as the measure of record, and whether pictures that carry no label enter training under
a Clear tag. The second is what the no-label inference reading speaks to: of 238 pictures with
no label, 196 clear the baseline's tags and 199 the augmented arm's, almost all on Dirty Camera,
Lens Off Center or Multiple Lens, and the frozen label space has no Clear class to answer with.

## The chain (state, 14 December)

| # | Ticket | Type | State |
|---|---|---|---|
| 055 | Diagonal measurement core, frozen | task | work done and verified; open pending the client meeting of 14 December |
| 056 | Augmented population and measurement method | task | work done and verified; open pending the meeting |
| 057 | Per-image CSVs (frozen, augmented, test extract) | task | built and verified; not shared; open pending the meeting |
| 058 | Lead workbook | task | built and verified; not shared; open pending the meeting |
| 059 | Verify, deliver and record | task | verification done; delivery and the VM push follow the meeting |

**Closure rule (user, 10 December): nothing in this chain closes until the lead confirms
the CSV, the workbook and the above/below analysis.** The work and its verification are
complete; waiting is the only open item.

## Delivered state (10 December)

| Item | Location |
|---|---|
| Workbook | `reports/fmnd_study_20261210/FMD_Above_Below_Workbook_20261210.xlsx` |
| Frozen CSV | `reports/fmnd_study_20261210/frozen_dataset_fmnd_above_below.csv` (13,778 rows) |
| Augmented CSV | `reports/fmnd_study_20261210/augmented_images_fmnd_above_below.csv` (5,642 rows) |
| Test extract | `reports/fmnd_study_20261210/frozen_test_fmnd_above_below.csv` (2,071 rows) |
| Comparison | `reports/fmnd_study_20261210/FMND_Size_Comparison_20261210.docx` (two pages) |

Counts: frozen 4,495 carrying (3,948 above, 547 below); augmented 2,491 (2,222, 269);
total 6,986 (6,170, 816). Verification: workbook gate 1,430 checks and blind cross-check
36 groups, zero failures; 21,491 CSV rows re-derived from the raw records.

These counts are the pre-ruling build. The 10 December standalone correction removed one
Fiber picture from the set: the post-ruling numbers are frozen 4,494 (3,947 above, 547
below), augmented 2,491 (2,222, 269), total 6,985 (6,169, 816), and the pre-ruling files
are archived beside the deliverables as `*_pre_standalone`
(`reports/fmnd_study_20261210/README.md`).

## Out of scope

- Model scoring, YOLO miss-splitting, threshold tuning. The test extract is a join input for
  that follow-up, not part of it.
- Re-deciding the pass/fail rule. The tag-based verdict of record stands.
- Editing the client's own longest-side tags; they appear only as a comparison column.
- The 200-picture pristine batch and the parked augmented arm.
