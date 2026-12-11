---
title: "Ticket 047: population census for the CSV"
date: 2026-12-09
type: task
status: done
where: docs/wayfinder/tickets/047-population-census.md
---

# Ticket 047: population census for the CSV

Type: `wayfinder:research` (AFK). Map: Task 2 pass/fail CSV. Fired to a subagent 2026-12-09.

## Question

What are the exact row counts and join keys for every population the CSV touches, re-derived
from the current artifacts?

1. The 24 November frozen split family under
   `experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124/` (`split.csv`,
   `labels_17.csv`, `gates_4.csv`, `meta.json`): row count, columns, md5s.
2. The store manifest (`manifest.csv`): `picture_key`, `has_marks`, `content_duplicate` pairs;
   unique real pictures against duplicate records.
3. The LP10 baseline split and the train-augmented head: rows, and which copies sit in which.
4. The delivered augmented files: how many, and how many sit in no split at all.
5. Rows with no label set at all, and Clear rows inside the store and the split.
6. Which rows carry `gates_4` size columns.

## Why it matters

The 19,420-row population decision needs its two halves pinned to files: the real rows from the
split family, the copies from the delivery. Every count the CSV verifier later asserts comes
from this census.

## Done when

A census table (population, source file, md5, rows, notes) exists as a resolution comment,
every count re-derived with its file named, and disagreements between docs resolved by naming
the file that wins. Then an index line lands on the map.

## Resolution (2026-12-09, closed)

Census chain, every count re-derived from files (subagent pass plus an independent map-session
pass over the same CSVs; all agreed):

13,682 (17 November store) + 147 add-backs = **13,829 records** in
`run/frozen_store_20261124/manifest_v2.csv` → 4 content-duplicate pairs (8 records) →
**13,825 pictures** → 47 unmarked records not in the split → **13,778 split rows**
(train 9,636 / validation 2,071 / test 2,071; `split.csv` = `labels_17.csv` = `gates_4.csv`).
LP10 baseline **9,199** = 13,778 - 4,579 rows with no LP tag (6,446/1,397/1,356).
Train-augmented head **13,105** = 9,199 + 3,906 copies; **1,736** delivered copies sit in no split.

- Store: 13,829 records / 13,825 unique `picture_key`; `has_marks` 13,782 yes, 47 no; Clear
  sources 2,333 in store, 2,291 of them in the split carrying marks (Clear is not a label
  column, but clear-source pictures are ordinary rows here).
- No row has an empty label vector in any label table (0 all-empty rows).
- `gates_4.csv` covers all 13,778 rows; **3,739 rows carry at least one gate tag**
  (Foreign Matter 1,400 / Fiber 1,304 / Extraneous Polymer 1,013 / HEMA 337).
- Join keys pinned: `split.md5 == store.picture_key`, `image_path` is the bare name, copies
  carry their source's md5. Docs quoting 13,682/13,635 describe the superseded 17 November
  store and lose against `manifest_v2.csv`.
