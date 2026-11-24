---
title: "Decision: crops on hold, the frozen set stays full-frame"
date: 2026-11-24
type: decision
status: active
where: docs/decisions/2026-11-24-crop-on-hold.md
---

# Decision: crops on hold

## Decision

- **No cropping in the next task.** The frozen set stays full-frame.
- The crop is not finalised and is not the default. It returns only if a controlled comparison on the
  frozen split shows a gain that is larger than the run-to-run band and worth the storage.
- The single-size crop output on the VM was deleted on 2026-11-24. The source images were not touched.

## Why

- The audit found the crop is pixel-safe and box-safe: every one of 6,815 crops matched its pixel md5,
  350 re-sliced crops were identical, 4,953 of 4,974 box-bearing pictures kept every box (99.58 percent),
  and the 21 clips were 20 HEMA annotation boxes and one Bubble box 6 px past the edge.
- The lens body is cut in **40 of 6,574 measurable frames** at above 2 (0.61 percent), 9 over 1 percent,
  1 over 5 percent (View Obstructed at 7.28 percent), and 0 over 10 percent. The 473 / 7.2 percent
  figure in the report is the above-1 upper bound and includes the dim halo.
- The View Obstructed window is too small: 1,496 x 1,296 against a 1,896 x 1,389 lens. The HEMA clips are
  annotation, not crop content. Neither is a reason to crop by default.
- The old 12-class result (ResNet50 95.52 percent, ResNet50-SE 97.51 percent on single-size crops) is from
  a different, smaller dataset. It does not establish a gain on the frozen 23-class split.
- The cost is real: 18.679 GB for the 50 percent sample and about 37.3 GB projected for the full set, for
  a benefit that has not been measured on the frozen data.

## What stays

- The crop code and the fixed-size spec stay in the repository. Nothing is deleted.
- The audit report and the local evidence stay for reference.
- The full Draft 2 class table, the above-2 reread, the HEMA OBB correction and the old 12-class result
  are recorded in `reports/preprocessing/draft2_crop_sizes_20261124.md`.

## Revisit condition

Only after one controlled A/B on the same frozen split, same model and seed, shows a gain larger than the
run-to-run band and worth the storage. Until then, no crop.
