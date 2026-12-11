---
title: "Workbook generator change log - FM&D above/below study"
date: 2026-12-10
type: reference
status: active
where: run/fmnd_study_20261210/workbook_change_log.md
---

# Workbook generator change log

Standing instruction (10 December): the user states changes one by one; every change is
recorded here; **nothing is applied to the workbook until the user has finished and asks
for the final versions**. Then the generator is updated with the whole list and the final
workbook is rebuilt and re-verified.

| # | Date | Change requested | Status |
|---|---|---|---|
| 1 | 2026-12-10 | Frozen sheet: every row must carry its tag name. Blank group cells (name written once per block) read as missing names and are a defect. Generator fix: repeat the tag label on every row; readability wins over the write-once rule. | applied |
| 2 | 2026-12-10 | Summary page: three separate tables, one each for frozen, augmented and total, instead of one wide table mixing the three populations. Each table carries its own title naming its population, because tables get copied into decks and client presentations on their own and must stay self-explanatory. | applied |
| 3 | 2026-12-10 | Definitions sheet: drop the Sense column; keep term and meaning only, simpler to read. | applied |
| 4 | 2026-12-10 | Every sheet carries a short, simple explanation of what it shows; every table carries a to-the-point reading point underneath. | applied |
| 5 | 2026-12-10 | Boxes sheet: make the object-versus-picture difference explicit, because the counts are easy to confuse with picture counts. | applied |
| 6 | 2026-12-10 | Extra sheet: state that these are the previous size-gate tags (set on the longest side) and explain how the diagonal reading differs from them. | applied |
| 7 | 2026-12-10 | Tables separated by population throughout: frozen, augmented, total. Tagged/untagged comparison given for frozen (complete) and augmented. | applied |
| 8 | 2026-12-10 | Final build: workbook per the list above; per-image CSVs in the same convention as the existing pass/fail files; finish with a blind test cross-verifying every number across all deliverables. | applied |

## Open questions from the review

- Summary table naming: whether the third table is labelled "Total" or "Whole set", and that "Total" means frozen plus augmented pictures together (to confirm with the user before the final build).
- Pending the user's remaining points.
