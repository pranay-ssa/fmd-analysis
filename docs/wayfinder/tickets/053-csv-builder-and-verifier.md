---
title: "Ticket 053: CSV builder and row-by-row verifier"
date: 2026-12-09
type: task
status: done
where: docs/wayfinder/tickets/053-csv-builder-and-verifier.md
---

# Ticket 053: CSV builder and row-by-row verifier

Type: `wayfinder:task` (AFK). Depends on: 052 (locked rule), and the findings of 046, 047, 048.

## Question

Build TWO two-column CSVs and prove every row, under the requirement of record (client
email, 9 December): fail only on Missing Lens, Multiple Lenses, or a size-flagged object of
Foreign Matter, Fiber, Extraneous Polymer or HEMA.

- **List 1 - labelled originals (13,778 rows, built and verified 9 December):** verdict from
  the LP columns and the `gates_4` size columns; no measured-size branch. Built split:
  5,270 fail / 8,508 pass; independent verifier passed all 17 checks (every row recomputed,
  per-cause totals, unions, header, order, paths); 16 of 16 sampled paths resolve on the
  image store. Delivered artifact (named per the user, 9 December):
  `reports/passfail_lists_20261209/frozen_dataset_pass_fail.csv`
  (md5 `49362f59449053a73eaed2c45279c522`). List 2 will be
  `augmented_images_pass_fail.csv`.
- **List 2 - augmented images (5,642 rows, built 10 December from each copy's own delivered
  labels):** 3,390 Fail / 2,252 Pass (`augmented_images_pass_fail.csv`, md5
  `27a780afb7a236b1ea535fca1d442e1f`). Blind check covers both pass/fail files: 16 checks,
  zero failures. The C variant is a defect transplant onto a clear base, so its row carries
  only the transplanted class; 125 C copies pass where the donor failed. Source-verdict
  inheritance (3,515 / 2,127) is recorded as the rejected alternative because it would
  carry donor tags onto the composite.
- Output: exactly two columns, `image_path` full path (24 November convention) and
  `pass/fail`, each list in its own new published folder.
- Verifier: a second implementation recomputes every row, asserts the per-cause totals
  against ticket 050's verified numbers, asserts every path resolves, and checks the
  copy-to-source join is total.

## Notes

Build inputs confirmed on 9 December (tickets 046-048):

- Geometry from `run/frozen_store_20261124/labels/boxes_v2.csv` (the authority; 10,172 rows have
  boxes, the 3,606 boxless rows are all LP-tag-only, so the computed branch passes them with no
  measurement). Measure side lengths as `abs(xbr - xtl)` / `abs(ybr - ytl)`, ignoring rotation -
  the same convention the gate record measured with.
- Gates from `gates_4.csv` (3,739 rows carry at least one tag; HEMA is 337 rows, effectively all
  production HEMA).
- The 1,736 no-split copies are enumerable only through the VM delivery table
  `labels_lp10_aug.csv` (md5 recorded in trainaug2 `meta.json`); the orchestrator does that
  read-only pull, not a dispatched worker, and md5-checks it before the build.
- No verdict function is reusable (ticket 049): write a fresh truth-side function with the test
  set the 26 November prompt specified, and make the verifier a second implementation that
  recomputes every row.

HEMA caveat to carry: every production HEMA object carries the size tag, so untagged HEMA means
unassessed, not small - one line in the folder README. Any copy whose source cannot be
resolved (ticket 046) gets its named bucket decision here, with its count.

## Done when

The CSV exists, the verifier exits 0 on a full recomputation, and a spot-check of rows in each
verdict class reads correct by hand.
