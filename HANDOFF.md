---
title: Handoff (state of the work)
date: 2026-12-09
type: state
status: active
where: HANDOFF.md
---

# fmd-analysis - Handoff

State only: where to pick up, what is in flight, what is next. History lives in
`docs/sessions/` and the topic docs; the previous handoff is archived at
`docs/archive/handoff_20261207.md` with `status: superseded`.

## Next session starts here

**Task 1 (deck sample images) is complete and delivered.** Six deck-ready images
were built and shared with the lead on 9 December: two correctly predicted
two-tagged LP test images (2 of 2 matched), two contradicting test images, and two
clear pictures that the model fired on (Dirty Camera and Lens Off Center). Each
image shows only Actual and Predicted with per-tag confidence, no FP/FN labels,
per the lead's instruction. The samples sit in `decks/samples/deck_ready_final/`;
the lead's modified zip with final file names is beside them for reference.
Changes are only made if the lead asks.

**Task 2 (pass/fail CSV for the whole dataset) is next**, to start once the lead
approves the Task 1 samples.

**The clear-picture inference pass is recorded.** 238 pictures with no label (42
Clear plus 196 new pristine) were scored by both the baseline and the augmented
LP10 arm. Three tags fire on clear pictures at their own thresholds: Lens Off
Center, Dirty Camera and Multiple Lens. Results, summaries, the draft workbook and
its builder are in `experiments/frozen_data_experiments/multilabel_lp10/clear_inference/`;
the inference script is `vm/ops/infer_clear_pristine.py`.

**The working tree carries the 9 December work uncommitted until the housekeeping
pass.** The 7 December docs pass and the work before it were sorted into seven
commits by concern and pushed on 8 December, in the sequence recorded in
`docs/sessions/2026-W50.md`.

## The rules that now govern this work

`docs/decisions/2026-12-07-exploration-vs-frozen.md`.

- Everything run or ideated before the frozen dataset arrived on **2026-11-17 is
  exploration**. Its methods, arenas and pitfalls carry over; its numbers do not. A
  delta from an exploration row is never quoted against a frozen-data run.
- Only work scored on `frozen_data_20261117` or a `frozen_70_15_15_*` split is
  quotable as a project result.
- **A new experiment runs only when the lead asks for it.** Nothing launches on our
  own initiative, including registry rows still marked active.
- Answers settled on 2026-12-07 stand until the user says otherwise.

## In flight

Nothing running. The A100 is idle; the clear inference pass ran on CPU and
finished.

## Next, in order

1. **Task 2: pass/fail CSV for the whole dataset.** Starts when the lead approves
   the Task 1 samples. The lens-only pass/fail rule stands: among the ten LP tags
   only No Lens and Multiple Lens fail a picture.
2. **Verify the teammate's new splits against the 158 standalone-conflict pictures**
   (P1_PPM 95, P1_MPP 51, P1_COC 11, P2_FOV 1; 101 train, 31 validation, 26 test). He
   reports his splits already handled it; that is unverified here.
3. **Registry rows for the frozen runs.** The three LP10 arms, the aug2 arm and the
   OOI7 detector baseline have no rows in `experiments/registry.json`. Deferred by
   the user on 2026-12-07; the LP10 README currently carries the record.
4. **Raise the two streamlit apps with the teammate.** About 7 GB of GPU memory, idle
   and orphaned, confirmed not docker. His to close.

The microns-per-pixel scale and the URS update are **closed on our side** and are not
on this list; see State worth carrying.

## Parked on other people

- **An FMD training set in ADC, blocked at acceptance.** Seven FMD tasks, 41,749
  images, none accepted: `PRODUCTION_20260925` (10,438 images) and
  `PRODUCTION_20261031` (3,247) wait at acceptance, the other five are mid-pipeline,
  and a draft cannot freeze an unaccepted task. Our `ml_engineer` account cannot open
  the acceptance review, so this needs the acceptance role. Those two batches are the
  population our frozen set came from (10,435 + 3,247 kept, plus 147 add-backs); the
  add-backs are in no task and the console builds its own split from fractions and a
  seed, which may not match our 70/15/15 at seed 42.
- **Part 2's augmented arm.** No owner, no staging, not launched. It runs when the
  lead asks for part 2. The baseline it mirrors is measured.
- **The 200-picture unlabelled batch.** Staged and parked on the client at
  `/data/FMD_Data_26082026/frozen_data_20261117/PRISTINE_CONFIRMED/` (200 files,
  1.0 GB, MD5-verified, 4 content repeats of pictures we already hold). Three
  questions wait on the client; the name's Pass/Fail stays a triage signal only and
  the folder is never promoted into `images/`. Record:
  `docs/pristine_batch_20261201.md`.
- **Excel timesheets.** Parked behind the new ESS portal. No sheet is due unless the
  requester asks for the Excel flow.

## State worth carrying

- **The ADC MLflow push works, and the lineage shape is now correct (8 December).**
  Experiment `FMD_Model_Development` (id 80) holds two smoke runs. `e931b31d...` is the
  corrected one: FINISHED, `model/` artifact with `MLmodel`, `model_name` parameter, no
  client-side registration, loadable through `runs:/e931b31d.../model`. `6d728589...`
  was logged before their steps were known and registered a version client side. The
  console matches a program by an **experiment-level** `program` tag, so nothing showed
  until `program=FMD` was set on experiment 80; both runs now appear under Experiments
  with Decide actions. The console is release-centric: a training set is a frozen
  release of accepted CVAT tasks with a split and a 64-character digest, runs are
  linked to one, and the Lineage view compares the run's `adc.release.*` tags against
  it. Walkthrough for their side and the question list:
  `docs/reference/adc_lineage_walkthrough_20261208.md`; technical record:
  `tools/adc_mlflow/README.md`.

- **Experiment 2 part 2 baseline is measured.** Stock `yolo26n` on the frozen OOI7
  split, 100 epochs, test 1,526 pictures and 18,277 instances: mAP50-95 0.2529,
  mAP50 0.4958, precision 0.5640, recall 0.5129. Per-image wall clock 27.14 ms at
  batch 1 and 20.86 ms at batch 8, no warmup trimmed. The augmented arm is next and
  uses the same split.
- **Part 1's arms are delivered.** Baseline macro AUPRC 0.9618, unweighted 0.9418
  (weighting stays, it is worth 0.0200). The augmented arm of record is the 4 December
  run at 0.9660; the 27 November run's 0.9603 is discarded for comparison.
- **The aug2 run is read for the first time.** Finished 4 December, status ok, macro
  AUPRC 0.9660, a wash against 0.9603 by the pre-registered 0.01 rule. **Not
  confirmed**, because Folded Lens reached 0.8015 against a sealed ceiling of 0.785;
  **not refuted**, because none of the four triggers fired; no leakage signal at
  0.9660 against the 0.972 flag. Exact match 87.61 beat its range. Full result and
  the per-class table are in `docs/lp10_aug2_prereg_20261204.md`, now `status: done`.
- **The microns-per-pixel scale and the URS update are closed on our side.** Both were
  raised in the meeting. The answers will reach the clients, but from the director's
  side rather than the lead's, so it is not ours to carry. We use the figures we are
  given and answer what is asked of us, and the item is not raised again.
- **The LP10 workbook now compares baseline against the newer augmented run only.** The
  27 November augmented arm is discarded for comparison and kept as evidence. The book
  was rebuilt from the 4 December run, both checkers pass (verifier 1,036, hygiene
  1,862), and the prose that still quoted 9,238 rows and 2,792 copies was corrected to
  10,352 and 3,906, with those counts threaded from the split so they cannot drift again.
- **Lens-only pass/fail rule stands:** among the ten LP tags only No Lens and
  Multiple Lens fail a picture. Baseline 990/31/335/0, newer augmented 1009/12/334/1
  (TA/FR/TR/FA) over the 1,356 test pictures. The discarded 27 November arm read
  999/22/329/6.
- **Registry at `schema_version` 3.** All 58 rows and 4 pending reruns carry
  `phase: exploration`. The backlog resolved to 7 active, 5 parked, 19 dropped with
  a reason, 27 done untouched.
- **Nine wayfinder tickets closed** (037 to 045, the exp3-1 chain, whose run artifacts
  are on disk). Five left open because their work has not run: 004, 005 and 006 (the
  bubble-merge 2x2 is still `ideated`), 013b blocked on the client, and 022 with
  three named checks open.
- **Presentation block approved** into `AGENTS.md` with the six open points folded
  in: counts are primary, a share column appears only when the population is too
  small for a count to stand alone, the population is named in every header, extra
  findings are not sent until asked for, workbooks only, and the earlier
  share-leading workbooks are superseded as a class.

## Carried forward, unchanged

- Crop stays on hold; oriented boxes everywhere; Clear stays out of the label space;
  classes under 200 pictures stay out as columns only.
- Counts first, not percentages. A published folder is never edited; a new state is a
  new folder.
- The size-tag split rule was declined by the lead on 3 December and stays dormant as
  an idea, not a todo. Its measured impact is in
  `docs/size_tag_split_impact_20261202.md`; the prepared builder
  `vm/ops/build_gated_ooi7_split.py` has never been run and is unproven if it returns.
- `docs/INDEX.md` is generated by `tools/index_docs.py`, never edited by hand.

## Where the history lives

`docs/sessions/2026-W49.md` covers 1 to 4 December; `docs/sessions/2026-W50.md`
covers 7 December, the open-item review, the exploration ruling and the docs pass.
Decisions are one file each under `docs/decisions/`. Split and run records are under
`experiments/frozen_data_experiments/`.
