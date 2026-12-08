---
title: Session prompt - pass/fail rework under the clarified client rule
date: 2026-11-26
type: prompt
status: active
where: prompts/2026-11-26-pass-fail-clarified.md
---

# Working prompt: redo the pass/fail block under the clarified client rule

**Role.** You are the modelling lead on the FMD lens-inspection project. Work in this repository.
Read `HANDOFF.md`, `docs/decisions/2026-11-20-pass-fail-rule.md`,
`docs/decisions/2026-11-23-fm-debris-scope.md`, `docs/frozen_split_20261124.md`,
`docs/reference/threshold_protocol.md`, and the current block in
`experiments/frozen_data_experiments/multilabel_cnn/results/workbook_data.py` before changing
anything.

**Task.** The client has clarified the pass/fail requirement after the 23 November minutes. Rebuild
the picture-level verdict on the clarified rule, leave the dataset and split work as it stands, and
make the model better at catching the cases that still fail. Do not re-open items the client has
already agreed.

## The rule in full

Each picture gets exactly one verdict, Pass or Fail. Fail dominates: a picture fails if any fail
condition is present, and passes only when none is. There is no third verdict.

A picture is a **Fail** for one of three reasons only:

1. Missing Lens / No Lens (`P1_NL`).
2. Multiple Lenses (`P1_ML`).
3. A Foreign Matter, Fiber, Extraneous Polymer or HEMA object above 300 micrometres (`P3_FM`,
   `P3_FIB`, `P3_EP`, `P3_HE`, with the object's size tag as truth).

A picture is a **Pass** in every other case. That includes Wet Package, Bubble, Bubble Cluster, any
other LP tag, and an untagged box of one of the four debris classes.

**A flag is not a verdict.** Every other LP tag the model can see is reported as a flag on a Pass.
The client confirmed the flagging statement as written, but the downstream action of a flag is
undecided, so a flag must never change the verdict. This follows the same pattern as the OOI flag:
it is scored by fire rate, not by average precision.

**Coverage check.** All six fail inputs are in the truth labels: two LP columns, and four OOI
columns with their size gates. The gates are truth only, not model outputs, so the rule is fully
representable on the truth side. No fail cause depends on a class that is out of scope.

## What changes against the current implementation

| Case | Current rule | Clarified rule |
|---|---|---|
| Any LP tag | Fail | Fail only for `P1_NL` and `P1_ML`; the other eight modelled LP tags are flags on a Pass |
| Wet Package | Fail | Pass |
| Bubble Cluster | Fail | Pass |
| Debris class, untagged | Pass | Pass, unchanged |
| Debris class, tagged | Fail | Fail, unchanged |

The 20 November rule and the 16 November rule order are therefore wrong on the fail set. Do not edit
those files. Write a new decision file dated today, state which rows it supersedes, give it the five
line header, and regenerate `docs/INDEX.md`.

One consequence to raise rather than implement: the standing Surface Groove trigger says the class
becomes a fail class when augmentation clears the 200 picture cut. Under the clarified rule that no
longer follows, because Surface Groove is not one of the three conditions. Leave the trigger dormant
and put the conflict to the lead.

## Where the block is now

The verdict lives in `experiments/frozen_data_experiments/multilabel_cnn/results/workbook_data.py`.
`pass_fail_verdicts` builds the truth and predicted verdict, and `compute_pass_fail` builds the
counts, rates and cause rows. The same module labels every class as pass or fail in `PASS_CLASS`, so
the per-class table carries the old rule too. That column is binary today, and the eight flagged LP
classes would still read as fail. It needs a third value. The `Pass fail` sheet in
`build_workbook.py` prints the rule text and the cause list.

The block can be recomputed from the saved `predictions.npz` on the 19 November test pictures without
a new training run. Label that population when you quote it. Do not hand-edit the workbook: rebuild
it from the builder and run its verifier.

## What has not changed

- The 17 model columns and their codes, and the four size gates as separate truth columns.
- The 24 November split, 70/15/15, seed 42. Models trained on the older split are not comparable.
- The trainer still points at the 19 November split. Repoint it only when a run is agreed, and
  prepare the training changes without launching a run.
- Items 1 to 3 of the minutes are already applied: the six below-cut classes are out as columns only,
  the four duplicate keepers are chosen by highest box count, and the 147 add-backs are in the
  24 November dataset. Do not redo any of it.
- No crop. Oriented boxes everywhere. Fail dominates. One verdict per picture.
- The threshold protocol governs every cut: choose on validation, freeze before test, precision
  floor, plateau centre, two seeds.

## Size decides the third fail condition

On the truth side the size call is already there: the gate tag is the truth. On the model side there
is no size output today, so a predicted debris class cannot become a Fail without a size decision.
Choose one and record it:

- a size output or a second head trained on the four gates,
- a two stage path that measures the predicted box against a stated pixel-to-micron scale,
- or the current presence proxy, where any predicted gated class counts as a predicted Fail.

The proxy is allowed only if every reported verdict says it is a presence proxy, not a size verdict.
Before any size path is trained, settle the pixel scale: two measurements of the same scene disagree,
and the 300 micrometre boundary moves with the choice.

HEMA currently carries its size tag on every picture in our data, so it behaves as an unconditional
Fail. A broken HEMA gate mapping would therefore be invisible in the truth counts. Test that one
explicitly.

## Train for the fail cases, not for accuracy

Only three conditions fail, and the pass side now dominates. On the current test pictures most pass,
while most failed under the old rule, so the old pass/fail rates do not carry over. Do not report
accuracy as a headline: a model that predicts Pass for everything gets the majority right and catches
nothing. The numbers that matter are, on validation and once on test:

- recall for each fail cause separately,
- the count of good lenses wrongly failed, and its rate,
- the fail causes behind every wrong failure.

Weight or oversample the fail classes only if it improves fail recall without inflating the wrongly
failed count, and choose the operating point on validation under the protocol's precision-first
picture-level rule. The pass/fail reader cares far more about a good lens being failed than about
macro F1.

## Clear

A clean frame must come out Pass with an empty flag list. The current split excludes Clear, so every
training row carries a mark and the model has never seen an all-zero frame. Whether Clear rows enter
training is the modelling lead's decision; record it either way. Additional Clear images are expected
from the client.

## Ground truth

A separate pass/fail XML for the frozen pictures is promised by the client. When it arrives, build a
reconciliation table of picture, XML verdict, rule verdict and cause. The rule stays authoritative
until the lead rules otherwise, and every disagreement is listed, not averaged away.

## Definition of done

1. New decision file, and the old rows marked as superseded by reference only.
2. A truth-side verdict function with tests that cover: each modelled LP tag alone, `P1_NL` alone,
   `P1_ML` alone, each of the four debris classes untagged and tagged, a mixed picture where a fail
   outranks several passes, and a clean frame.
3. Acceptance behaviour: each of the eight non-fail LP tags gives Pass plus a flag; Wet Package,
   Bubble and Bubble Cluster give Pass with no flag; every untagged debris box gives Pass; every
   tagged one gives Fail with a named cause.
4. The workbook is rebuilt from its builder, its verifier passes, and the per-class table shows the
   eight flagged LP classes as flags rather than fail.
5. Training changes prepared, with the run record naming the split, the rule version and the size
   basis. No run until the lead agrees.
6. A short readout for the lead: fail recall per cause, wrongly failed count, and the open points
   below. Reader-facing rules apply: no internal paths, no role attribution, every count names its
   population.

## Open, do not guess

1. What a flag triggers downstream. It does not block the verdict work, only the flag deliverable.
2. The five LP tags below the 200 picture cut have no column, so they cannot be flagged: Edge
   Bottle-Capped, Torn Lens, Lens Rupture, Dirty Strobe, Bubble Scatter. Add them back as columns, or
   declare them out of scope for flags. The "all LP tags are flagged" statement is not met until
   this is decided.
3. The Surface Groove fail trigger, which conflicts with the narrow fail set.
4. Whether Clear enters training.
5. The pixel scale, and which size path to build.
6. Whether the client's pass/fail XML is truth or a cross-check.

---

## Sources

- The client minutes of 23 November 2026 and the client reply, quoted in the requirement above.
- `docs/decisions/2026-11-20-pass-fail-rule.md` (superseded on the fail set).
- `docs/decisions/2026-11-23-fm-debris-scope.md` (the four-class scope, still stands).
- `docs/decisions/2026-11-23-surface-groove-threshold.md` (its trigger is now in conflict).
- `docs/decisions/2026-11-19-clear-excluded-frozen.md` (Clear is now open for training).
- `docs/frozen_split_20261124.md` and
  `experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124/README.md`.
- `docs/reference/threshold_protocol.md`.
