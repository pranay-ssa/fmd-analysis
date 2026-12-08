---
title: Design and presentation session, agenda
date: 2026-11-26
type: protocol
status: active
where: docs/design/presentation_conventions_session.md
---

# Design and presentation session

The next session in this project is this one, unless the user says otherwise. It exists because the
presentation work has been repaired three times by hand, and each repair cost a round trip. The aim is
to settle the design once, in writing, and leave the builder and the checker enforcing it.

## What to bring

- The hand-edited workbook: `C:/Users/Abcom/Desktop/Experiment2_LP_MultilabelCNN.xlsx`. The repository
  copy is the same file with an internal name; the desktop copy is the one the user shaped by hand.
- `experiments/workbook_vocabulary.py`, `tools/check_workbook.py`,
  `docs/reference/workbook_vocabulary.md`, `docs/decisions/2026-11-26-presentation-conventions.md`.
- The frozen 17-column workbook, as the counter-example that fails the checker.

## What to settle

1. **The sheet set.** Today: Summary, Per class at 0.50, Per class at chosen threshold, Actual vs
   predicted, Class split, Thresholds, Tags per picture, Tags and terms. Decide whether eight is right
   for a lead, or whether Thresholds folds into the per-class cut sheet and Class split becomes an
   appendix. Fix the order, since it now drifts.
2. **Table shape.** One row per class, or measures as rows and classes as columns, as the Tags per
   picture sheet now does. Decide which shape each table takes, and whether a difference column is
   mandatory wherever two populations sit side by side.
3. **Where plain English lives.** Current rule: header is the standard term, one definitions sheet,
   and a note under a table only for population and row structure. Decide whether the note is allowed
   at all, or whether everything moves to the definitions sheet.
4. **The four headline numbers.** Confirm the four on the Summary stay the four, and what the
   threshold-free one is when a model has no natural threshold.
5. **Visual template.** Fonts, sizes, header fill, number formats, column widths, chart type and
   placement, and whether the first sheet is a fixed cover. Produce one template workbook and make the
   builder start from it.
6. **Report and deck.** Structure and length for a lead, the order of sections, where the method goes,
   and the docx equivalent of a definitions sheet. Decide whether the deck is generated from the same
   data module or written by hand from it.
7. **The gate.** Which checks block a send, which warn, and whether the checker should verify the sheet
   set and order as well as the headers. Decide where the check count is recorded.
8. **Deliverable names.** The file sent out should not carry the repository name. Decide a naming
   pattern from what the user did by hand (`Experiment2_LP_MultilabelCNN.xlsx`), and whether the repo
   keeps its internal name beside it.
9. **Scope of the rules.** Which of these apply to every experiment, and which only to classification
   work with thresholds.
10. **Where the outcome goes.** Update the decision doc, the two skills, and the `AGENTS.md` block that
    is still awaiting approval. Then bring `build_workbook.py` and `verify_workbook.py` to the agreed
    layout so a rebuild reproduces the hand-built sheet rather than undoing it.

## Done when

- One decision doc states the design, with no open questions left in this file.
- The builder produces the agreed sheet set and order from a template, and the verifier checks it.
- The checker blocks on the agreed list, and one run on the ten-tag workbook passes from a clean build.
- The report and deck templates exist, or the decision says explicitly that they are hand-written.
- The `AGENTS.md` block is applied, so the rule survives without the user restating it.
