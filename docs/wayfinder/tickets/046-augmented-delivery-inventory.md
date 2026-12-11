---
title: "Ticket 046: augmented delivery inventory"
date: 2026-12-09
type: task
status: done
where: docs/wayfinder/tickets/046-augmented-delivery-inventory.md
---

# Ticket 046: augmented delivery inventory

Type: `wayfinder:research` (AFK). Map: Task 2 pass/fail CSV. Fired to a subagent 2026-12-09.

## Question

What exactly are the 5,642 delivered augmented copies, and can every one be tied back to its
source picture? Specifically:

1. The naming convention, and how each copy maps to its source picture (longest-prefix match on
   basenames against the frozen label tables).
2. The transform set: is any transform geometric (flip, rotate, scale, crop) rather than
   photometric? A geometric transform would move a defect's pixel size between source and copy;
   photometric-only means copy pixels carry the same geometry as the source.
3. Per-class copy counts and the total: 5,642 delivered, 3,906 LP-carrying copies in the LP10
   train-augmented head, 1,736 in no split. Verify from files, do not trust the README numbers.
4. Whether any copy's source cannot be identified from local artifacts.

## Why it matters

The CSV inherits verdicts onto copies. If any transform is geometric, the inherit decision
needs a sentence in the decision file; if a copy has no identifiable source, it needs a row
decision (include with no verdict is not an option - fail closed to a named bucket or exclude
with a count).

## Inputs

`experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124_lp10_trainaug2/`
(README, `labels_10.csv`, `images_md5.csv`, `meta.json`); the delivery's own tables and intake
docs (search for `8class_20261202`).

## Done when

Every count re-derived from files with the source named; the transform question answered with
evidence; unknown-source copies counted or shown to be zero. Findings land as a resolution
comment here and an index line on the map.

## Resolution (2026-12-09, closed)

Subagent findings; every load-bearing count re-derived by the map session and agreed.

- **Mapping.** Copies are `augmented_bmp/8class_20261202/<CLS>/<source_stem>_<CLS>_<VARIANT>_<SERIAL>.bmp`,
  serials delivery-global 1..5,642. The stated longest-prefix rule fails as written for 2,952 of
  3,906 copies (the generator dropped the source's trailing `_Score(<float>)`). The mapping still
  resolves two independent ways: each copy row's md5 column carries the SOURCE md5 (authoritative,
  3,906/3,906 to exactly one baseline train row), and reverse name-extension (the source is the
  unique frozen basename extending the copy's pre-suffix stem, 3,906/3,906, zero ambiguous). The
  two routes never conflict. Verified: 3,906 copies, 2,098 distinct source md5s, serials fill
  3,906 of 1..5,642 leaving exactly 1,736 missing.
- **Transforms.** December per-variant transforms are recorded in no local artifact
  (`meta.json` states the names do not encode them). The November lineage of the same generator:
  photometric (brightness, contrast, gamma, noise, vignette) plus hflip and rot180 (isometries -
  defect pixel size preserved exactly) plus LaMa erase-fill; the one size-changing op
  (scale_zoom 1.05-1.15x) exists only in the September preview library and is excluded from the
  delivered pool. December's C/Dfull variants dropped 2,691 label cells over 1,280 rows per the
  intake docs, implying box-editing ops. **Moot for the CSV: copies inherit the source verdict,
  so copy pixels never enter the rule.** One sentence goes in the decision file.
- **Counts.** `labels_10.csv`: 13,105 = 9,199 baseline (byte-checked row-for-row against the
  parent LP10 split) + 3,906 copies, all train; per-class copy positives match `meta.json` exactly.
- **Gap, handed to ticket 053.** The 1,736 no-LP-tag copies are enumerable only through the VM
  delivery table `labels_lp10_aug.csv` (5,642 rows; md5 recorded in trainaug2 `meta.json`); no
  local file names them. The build needs a read-only VM pull of that table, md5-checked.
