---
title: Split columns carry class codes, not class_* names
date: 2026-11-24
type: decision
status: active
where: docs/decisions/2026-11-24-split-column-codes.md
---

# Split columns carry class codes

## Decision

- **All 17 columns of a frozen split are class codes**: ten lens-presentation codes
  (`P1_MPP` through `P1_PPM`) and seven object codes (`P2_BB`, `P2_BC`, `P3_FM`,
  `P3_FIB`, `P2_WP`, `P3_HE`, `P3_EP`).
- **`P2_FOV` is the column for the export's `F2_FOV`**, as in the previous split. The
  guide code wins over the export code.
- **The trainer and the workbook read either naming.** A legacy `class_bubble` column is
  mapped to `P2_BB` when the file is read, so the 19 November split and the prediction
  files produced from it keep working unchanged.
- **The trainer stays pointed at the 19 November split.** A run moves to the 24 November
  split only when that is asked for.

## Why

Two vocabularies for one class is how a column gets silently dropped or double-counted.
The rest of the repository, the annotation guide and the store label tables already use
codes, so the split table was the last place holding a second naming. The previous
split's header mixed ten codes with seven `class_*` names, which is why the workbook
could only tell a lens condition from an object class by testing a name prefix.

The read-time mapping is what makes the rename safe: no model that was trained on the
19 November split has to be re-scored, and no prediction file has to be rewritten.

## Consequences

- New tables are written with codes; the 19 November table is left as it is, because it
  is the record for the runs already trained on it.
- A table whose folder carries a `meta.json` is validated against that file's counts, so
  the trainer no longer needs a hardcoded count block for a new split.
- Any external consumer that keyed on `class_bubble` must map the name to `P2_BB`. The
  two in-repo consumers (trainer, workbook) are already updated.
