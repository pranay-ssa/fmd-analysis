---
title: Add-backs approved - 147 in, one record per duplicate pair
date: 2026-11-24
type: decision
status: active
where: docs/decisions/2026-11-24-addback-approval.md
---

# Add-backs approved

## Decision

- **The 147 held add-backs enter the frozen dataset.** The client confirmed them on 24 November.
  The scope decision of 17 November (`docs/decisions/2026-11-17-addback-scope.md`) held them back
  until that confirmation arrived; the condition is now met. The 27 legacy reference pictures
  (Bubble On Edge, Bubble On 123) stay discarded.
- **The dataset carries one record per content-duplicate pair**, the same rule the frozen split
  already applies: the copy with the most boxes is kept, and on a tie the plain name (no `_0.xxxx`
  score suffix). The 8 records in the 4 pairs become 4 kept and 4 flagged.

## Why

The 147 map to current classes, so nothing new has to be decided about their labels: 121 map
directly and 26 Bubble Irregular fold into Bubble under the standing fold rule. Adding them
changes the dataset size, which is why the client was asked first.

The duplicate rule was already settled and applied in the split: it is recorded as
`duplicate_rule` in the split `meta.json` (one copy per pair, most boxes, tie keeps the plain
name). The dataset had not applied it and carried both copies. Two definitions of the same
picture set is the thing to avoid, so the dataset now uses the split's rule, and the builder
asserts that the two agree.

## Numbers

| Measure | Before | After |
|---|---:|---:|
| Records named | 13,682 | 13,829 |
| Records dropped as duplicate copies | 0 | 4 |
| **Pictures kept** | **13,682** | **13,825** |
| Tag rows | 16,306 | 16,301 |
| Box rows | 119,292 | 120,243 |

The 147 add 997 label rows: 994 boxes and 3 Multiple Lens tags. The 4 dropped records take 8 tag
rows and 43 box rows out. Add-back pixels are 737,143,554 bytes (737 MB).

## Consequences

- The store keeps every pixel: the 4 dropped copies stay in `images/` and are excluded by
  `record_status` in the manifest. Nothing was deleted.
- The 19 November split is **not** rebuilt. It holds 13,631 rows and does not contain the 147, so
  a run on the new dataset needs a new split first, and its numbers are not comparable with the
  17-column run.
- Add-backs are appended to the manifest with `source_batch=addback_20261124`, never edited into
  the 17 November rows. The 17 November files are unchanged.
