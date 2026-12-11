---
title: "Ticket 048: defect size data on the frozen set"
date: 2026-12-09
type: task
status: done
where: docs/wayfinder/tickets/048-defect-size-data.md
---

# Ticket 048: defect size data on the frozen set

Type: `wayfinder:research` (AFK). Map: Task 2 pass/fail CSV. Fired to a subagent 2026-12-09.

## Question

What per-box and per-picture defect-size data already exists for the frozen set, and what must
the builder compute fresh?

1. Does `run/eda_full_20261015/box_sizes.csv` (or a sibling) carry per-box width and height in
   native pixels, and keyed how (md5 or path)? Which annotation vintage does it cover - the
   2026-10-15 exports, or the frozen store with the 147 add-backs of 24 November?
2. Coverage: how many of the frozen split's real rows have at least one object-class box with
   computable width and height in existing artifacts, and which subsets are missing sizes?
3. The scale records, restated with sources: 18.1165, 18.25, the 15.30 to 15.38 inversion, and
   the measured gate boundary (about 19.5 px on the longer side).
4. Whether current frozen-set artifacts carry oriented-box polygons or plain rectangles, and
   which annotation files a fresh largest-box computation would read.

## Why it matters

The computed-size branch (Bubble, Bubble Cluster, Wet Package over 300 microns) needs the
largest box of the class per picture in native pixels. If sizes are not on the shelf for all
13,778 real rows, ticket 050 computes them from the annotation of record first; this ticket
names where from.

## Done when

Coverage counts per class and per split exist with file names; the fresh-computation source is
named; the scale numbers are restated with their sources. Resolution comment here, index line
on the map.

## Resolution (2026-12-09, closed)

- **Geometry authority:** `run/frozen_store_20261124/labels/boxes_v2.csv` - 120,243 boxes over
  10,172 distinct picture keys, every row with coordinates and rotation, zero zero-dimension
  boxes. The split rows carrying at least one box are exactly 10,172; **the 3,606 boxless rows
  are all LP-tag-only and none is positive for any boxed class**, so the computed-size branch is
  vacuous there - no imputation anywhere.
- The older `run/eda_full_20261015/box_sizes.csv` is 2026-10-15-vintage, covers only 1,103 split
  rows, and disagrees with the store's geometry for 232-243 shared md5s (different winning
  annotation file). boxes_v2 wins everywhere.
- **Measurement convention:** the boxes are rotated CVAT rectangles. The gate record measured
  side lengths as `abs(xbr - xtl)` / `abs(ybr - ytl)`, ignoring rotation, and its boundary
  (19.41, 19.61] px was measured that way - the builder must measure the same way.
- **Scale records, with sources:** 18.1165 (derived; the 14,200 micron lens nominal was
  hardcoded by us), 18.25 (spoken by the lead, written in no document), inversion
  **15.298-15.376 microns per pixel, midpoint 15.337** (agreement: "neither"),
  gate boundary about 19.5 px on the longer side, which reads as 300 microns exactly at 15.337.
- Fresh computation source, if ever needed: the 92 frozen CVAT exports under
  `data/Frozen Annotation Dataset/`, add-back boxes from the two library XMLs only.
