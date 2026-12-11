---
title: "Ticket 050: verdict impact preview, both proxies"
date: 2026-12-09
type: task
status: done
where: docs/wayfinder/tickets/050-verdict-impact-preview.md
---

# Ticket 050: verdict impact preview, both proxies

Type: `wayfinder:task` (AFK). Map: Task 2 pass/fail CSV. Depends on: 047 (census), 048 (size
data).

## Question

On the 13,778 real rows, how many pictures take each verdict, and from which cause, under the
rule set as grilled on 9 December? Computed at both proxies so the delta is visible:

- LP fails: No Lens, Multiple Lens.
- Gate-tag fails: an object of Foreign Matter, Fiber, Extraneous Polymer or HEMA carrying the
  class size tag.
- Computed-size fails (the new branch): Bubble, Bubble Cluster, Wet Package, largest box of the
  class on the picture, size in microns = pixels x 15.337, over the 300 micron cut. Once with
  the diagonal `sqrt(w^2 + h^2)` (the lead's word), once with the longer side `max(w, h)` (the
  measured gate).

The diagonal-against-longer-side delta on the three classes is the disagreement exhibit the
write-up carries. Copy rows inherit, so the 19,420 totals follow from the real-row counts plus
the copy-to-source mapping.

## Notes

If largest-box sizes are not on the shelf for the whole frozen set, compute them from the
annotation of record first (ticket 048 names where). Artifacts under
`run/passfail_task2_20261209/`. Every count carries its population; the verifier recomputes the
headline counts a second way.

## Done when

A counts table per cause and per proxy exists as run artifacts, the two proxies' disagreeing
pictures are counted and listed, and the numbers are re-derived by a second implementation
before they enter the write-up.

## Resolution (2026-12-09, closed)

Run artifacts: `run/passfail_task2_20261209/` (`impact_preview.py`, `impact_summary.json`,
`example_candidates_computed.csv`, `example_candidates_gated.csv`). Scale 15.337 microns per
pixel (the record's midpoint), cut 300 microns = 19.561 px. A second implementation recomputed
the headline sets and matched. On the 13,778 labelled images:

| Measure | Images |
|---|---:|
| Fail under the current rules (Missing Lens, Multiple Lenses, size-flagged gated object) | 5,270 |
| Pass under the current rules | 8,508 |
| Fail with the proposed addition, longest side | 7,684 (adds 2,414) |
| Fail with the proposed addition, diagonal | 8,314 (adds 3,044) |
| Verdicts the measuring choice alone decides | 630 |
| Boxes in the flip zone (verdict changes with the method) | 1,704 |

- Proposed classes (pictures carrying the class box / over cut on the side / on the diagonal):
  Bubble 9,869 / 3,475 / 4,685; Bubble Cluster 5,010 / 2,182 / 2,657; Wet Package 837 / 791 /
  810 - Wet Package sits over the cut on 94.5 percent of its pictures either way.
- Copies: 3,906 inherit their source verdict (2,277 Fail, 1,629 Pass on the side proxy); zero
  unresolved sources. The 1,736 no-split copies stay deferred to the build (VM table).
- Worked example on file: a Bubble box of 18.57 x 19.56 px reads 300.0 microns on its longest
  side (Pass) and 413.7 microns on the diagonal (Fail).
- Cause counts (non-exclusive, both proxies) are in `impact_summary.json`.

## Resolution, extended (9 December): the full dataset

The user confirmed the augmented images as dataset members, so the numbers were re-derived
on all 19,420 images (13,778 originals + 5,642 delivered copies). Source: the md5-verified
delivery table `labels_lp10_aug.csv` (pulled read-only from the VM); every copy's source
resolves, 0 unresolved. Second implementation matched (after fixing a defect in the first
check's formula). Full-dataset results:

| Measure | Images (of 19,420) |
|---|---:|
| Fail under the agreed rules | 8,785 |
| Pass under the agreed rules | 10,635 |
| Fail with the proposal, largest dimension | 11,645 (adds 2,860) |
| Fail with the proposal, diagonal | 12,364 (adds 3,579) |
| Verdicts the measuring choice decides | 719 (630 originals + 89 augmented) |

Agreed fail causes on the full set: Missing Lens 1,467; Multiple Lenses 2,571; size-flagged
Foreign Matter 1,871; Fiber 1,909; Extraneous Polymer 1,619; HEMA 1,323 (gate union 6,023).
Measured-size class counts remain originals-only (object boxes are annotated there); copies
inherit classes and verdict. Written to `impact_summary.json` under `full_dataset`.
