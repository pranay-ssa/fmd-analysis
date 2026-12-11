---
title: "Ticket 049: clarified-rule execution status"
date: 2026-12-09
type: task
status: done
where: docs/wayfinder/tickets/049-clarified-rule-execution-status.md
---

# Ticket 049: clarified-rule execution status

Type: `wayfinder:research` (AFK). Map: Task 2 pass/fail CSV. Fired to a subagent 2026-12-09.

## Question

Was the 26 November pass/fail rework (the clarified client rule) ever executed, and what can
the CSV builder reuse?

1. Is there a decision file dated 26 November 2026 or later recording the clarified rule?
2. What does the verdict code in
   `experiments/frozen_data_experiments/multilabel_cnn/results/workbook_data.py`
   (`pass_fail_verdicts`, `compute_pass_fail`, `PASS_CLASS`) implement today: the clarified
   rule or the older 20 November rule? Quote the fail conditions it encodes.
3. Is there a truth-side verdict function with tests anywhere in the repo?
4. Does any pass/fail CSV (picture, verdict) artifact already exist?
5. What do the W48 to W50 session docs record about whether that rework ran?

## Why it matters

The CSV builder should reuse a proven verdict function rather than write a third one. If the
rework never ran, that is itself a finding: the workbook still carries the superseded rule,
and the write-up to the lead should say so in one line.

## Done when

A verdict (executed / partially executed / not executed) with file paths and quoted fail
conditions lands as a resolution comment, and the map gets its index line.

## Resolution (2026-12-09, closed)

**Partially executed - the 26 November prompt never ran.**

- No decision file dated 26 November or later records the clarified rule; `docs/decisions/`
  holds only presentation-conventions and exploration-vs-frozen after that date, and
  `2026-11-20-pass-fail-rule.md` is still `status: active`.
- `experiments/frozen_data_experiments/multilabel_cnn/results/workbook_data.py` still implements
  the **20 November rule**: `truth_fail` fires on ANY of the ten LP tags, on Bubble Cluster, on
  Wet Package, and on a gated Foreign Matter/Fiber/Extraneous Polymer/HEMA object with its tag
  (only the last condition matches the clarified rule). `PASS_CLASS` is binary - no flag value.
- The lens-only slice of the clarified rule is live only in
  `experiments/frozen_data_experiments/multilabel_lp10/results/workbook_data.py`
  (`FAIL_CODES = ("P1_NL", "P1_ML")`), from the 27 November lead ruling, with no decision file
  and no standalone tests (indirect coverage via the workbook verifier).
- The only tested verdict function in the repo
  (`experiments/multilabel_ooi/pass_fail_block.py`, 10 self-checks) encodes the superseded
  clear-or-bubble-only rule.
- No (picture, verdict) CSV exists under any current rule. W48 records: "Pass/fail parked ...
  nothing in it was actioned. The 20 and 16 November rules stand."

Consequences for this map: the CSV builder writes the first tested truth-side verdict function
under the new rule, and the decision file in ticket 054 is the first to record the clarified
rule - it must state the supersession chain (16 November order, 20 November fail set, 23
November clarified rule never executed, the lead's ruling here).
