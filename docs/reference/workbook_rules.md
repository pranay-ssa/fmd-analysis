---
title: Workbook rules
date: 2026-12-09
type: reference
status: active
where: docs/reference/workbook_rules.md
---

# Workbook rules

Every rule this project has for a reader-facing workbook, one per line, with the
source and where it is enforced. A rule with no automatic check is enforced by the
verifier and by review, and a workbook is not delivered until both pass.

Enforcement codes: **CHECK** `tools/check_workbook.py`, **BUILD** the builder,
**VERIFY** the workbook's own verifier, **AGENT** the independent reviewer.

## Words, definitions and sense

| ID | Rule | Source | Enforced |
|---|---|---|---|
| W01 | Every word used in a sheet is defined on the definitions sheet. | 2026-11-26 decision | CHECK (extend) |
| W02 | A definition states the meaning and the sense: whether the word is a count, a rate, a score or a rule. | new, 2026-12-09 | AGENT |
| W03 | A label may not use a word the definitions sheet does not carry, and the spelling must match. | xlsx skill | CHECK (extend) |
| W04 | One definition may not cover two different sets. A word carries one meaning in the book. | new, 2026-12-09 | AGENT |
| W05 | Headers and labels use the field-standard machine-learning term. No invented substitute: not teach, tune, cut, lens score, average class score, fully right, time per picture. | 2026-11-05 decision | CHECK |
| W06 | No parenthetical gloss in a header beyond the standard abbreviation. | 2026-11-26 decision | AGENT |
| W07 | A genuinely new term is defined once, in one line, where it first appears. | 2026-11-05 decision | AGENT |
| W08 | A rate column says percent in the header; a 0 to 1 score does not; a fraction never shares a column with a percent. | 2026-11-26 decision | CHECK |
| W09 | Totals and averages are two rows. A totals row carries counts only; a macro average row carries rates only. | AGENTS.md | CHECK |
| W10 | Every count names its population, and which population it is (for example labelled pictures or all records). | AGENTS.md | AGENT |
| W11 | A number named in a sentence must exist as a cell in the same sheet. If a reader can only get it by adding two rows, the complement gets its own row. | xlsx skill, new failure 2026-12-09 | CHECK (extend) |
| W12 | A definition that only names a set is not enough when the set is counter-intuitive: say what it excludes. | xlsx skill | AGENT |

## Structure

| ID | Rule | Source | Enforced |
|---|---|---|---|
| W13 | Every sheet opens with a title and one plain line saying what it shows and over what population. | 2026-11-26 decision | CHECK |
| W14 | No sheet is wider than 12 columns. | 2026-11-26 decision | CHECK |
| W15 | Two operating points are two tables, never sixteen columns in one row. | 2026-11-26 decision | AGENT |
| W16 | Counts are primary. A share column appears only when the population is too small for a count to stand alone, and never without the two counts that produced it. | AGENTS.md | AGENT |
| W17 | Result first, method last. The detailed method stays in the internal doc. | AGENTS.md | AGENT |
| W18 | Extra findings are not sent until asked for; they go to a separate note that names itself as extra. | AGENTS.md | AGENT |
| W19 | Workbooks carry numbers; decks and messages follow the prose rules. | AGENTS.md | AGENT |
| W20 | A group label is shown once per group, not repeated on every row, and the model's code column is dropped from a reader-facing table. | xlsx skill | AGENT |
| W21 | A share uses one population in numerator and denominator. A union row must add up. | xlsx skill | VERIFY |
| W22 | A zero denominator is a dash, never 0 percent. | xlsx skill | AGENT |
| W23 | A split table lists non-zero splits and says in one line that the omitted split is zero. | xlsx skill | AGENT |

## Reader-facing prose inside a workbook

| ID | Rule | Source | Enforced |
|---|---|---|---|
| W24 | No internal names, file paths, script names, run ids, file extensions, ticket ids, branch names or version tags. | AGENTS.md | CHECK |
| W25 | No role attribution: not "the lead said", "the client wants", "our side". | AGENTS.md | CHECK |
| W26 | No em dash. Use a hyphen, comma, colon or parentheses. | user rule | CHECK |
| W27 | Define unavoidable terms once, on the definitions sheet or the first note where they appear. | AGENTS.md | AGENT |

## Claims and evidence

| ID | Rule | Source | Enforced |
|---|---|---|---|
| W28 | Every claim, recommendation and finding carries its evidence in the same sentence or bullet. No cross-section references. | user rule | AGENT |
| W29 | A figure without its population or arena is a defect. | user rule, vault rule | AGENT |
| W30 | A number from an exploration run is never quoted against a frozen run. | 2026-12-07 decision | AGENT |

## Artifacts

| ID | Rule | Source | Enforced |
|---|---|---|---|
| W31 | A sent artifact is never overwritten. A new state is a new file. | AGENTS.md | AGENT |
| W32 | Workbooks delivered before 2026-12-07 that lead with a share column are superseded as a class, not edited. A metric printed as a percent is not part of the class. | AGENTS.md | AGENT |

## Build and verification

| ID | Rule | Source | Enforced |
|---|---|---|---|
| P01 | A deliverable workbook is never built inline in the main session. The main session writes the build spec; a workbook worker with the xlsx skill builds it. | new, 2026-12-09 | AGENT |
| P02 | An independent verifier checks the built workbook against this list before it leaves. | new, 2026-12-09 | AGENT |
| P03 | The build spec names the population and the source of every number. | new, 2026-12-09 | AGENT |
| P04 | The workbook verifier recomputes every number from the saved artifacts and fails on any disagreement. It is proved to fail on a tampered copy. | xlsx skill | VERIFY |
| P05 | The handoff quotes the checker's and verifier's check counts and failures. | xlsx skill | AGENT |
| P06 | A correction is a rebuild through the builder, never a hand edit. | xlsx skill | AGENT |

## What the gate now enforces, and what it found

The 2026-12-09 failure came from three gaps. Two are now closed in
`tools/check_workbook.py`; the third is held in code but not yet printed on the sheet.

1. **Row labels are scanned (W03).** Every header and every row label with values beside it
   is tokenised; a content word not on the definitions sheet fails the gate. Proved both
   ways: the delivered book fails twice on "clean" (`TA: clean pictures accepted` and
   `FR: clean pictures wrongly failed`), and the corrected book passes that check.
2. **A count in a sentence must exist as a cell (W11).** Every count written in prose is
   looked up against the numbers held anywhere in the book. The corrected book still fails
   20 pre-existing spots, all older than the clean row: exact-match counts 1,155 and 1,188,
   the 3,906 augmented copies, the 1,173 in the tags-per-picture note, and the 200-picture
   cut named in a definition. Each is either given a cell or dropped from the prose in the
   next build.
3. **Sense is held in code, not yet printed (W02).** `workbook_vocabulary.SENSE` gives every
   term one of count, rate, score, rule, label or set, and `definition_rows()` returns term,
   sense and meaning. The definitions sheet still prints two columns; the third is a
   builder change for the next workbook, and the rules workbook carries the full table.

