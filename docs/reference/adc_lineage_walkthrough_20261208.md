---
title: Logging FMD training runs to ADC
date: 2026-12-08
type: reference
status: active
where: docs/reference/adc_lineage_walkthrough_20261208.md
---

# Logging FMD training runs to ADC

How every FMD training run is logged so its lineage is traceable in the ADC console,
what has already been checked on the shared server, and the one thing blocking the
first linkable run.

## Where our runs live

- Tracking server: https://mlflow.politesky-d58cb904.westus.azurecontainerapps.io,
  MLflow 3.x with basic authentication.
- Experiment: `FMD_Model_Development`, tagged `program = FMD` at the experiment level.
  The console matches a program by that experiment tag, in any case; an untagged
  experiment belongs to no program and does not appear.
- Every run carries the proposed registered model name in a `model_name` parameter.

## The six steps and where we stand

1. **Approved training set.** Blocked at acceptance. The console holds seven FMD tasks
   and 41,749 images, and none is accepted yet: two are waiting at acceptance
   (`PRODUCTION_20260925`, 10,438 images, 26 days; `PRODUCTION_20261031`, 3,247 images,
   17 days) and five are still in the pipeline. A training set pins accepted tasks
   only, so nothing can be frozen and no run can be linked until those two are
   accepted. Our account has the `ml_engineer` role; the Review action returns to the
   overview instead of opening a review, so the acceptance decision is not ours.
2. **The two lineage tags.** Ready. Our client takes `adc.release.name` and
   `adc.release.digest` as inputs, refuses a digest that is not 64 hexadecimal
   characters, and writes both exactly as given.
3. **Log the trained model.** Done in shape. The model is written as a run artifact
   at `model/` holding `MLmodel`, `conda.yaml`, `python_env.yaml`, `python_model.pkl`,
   `requirements.txt` and the input examples, the same file set as the validated ARMOR
   run. `model_name` is set as a parameter and the run ends `FINISHED`.
4. **Link the run.** Needs the frozen training set from step 1.
5. **Review and register.** We no longer register from the client, because the console
   registers the model version when a reviewer accepts the run. The console now lists
   both of our runs with a Decide action, so this part is reachable.
6. **Verify the lineage.** Accepted annotation tasks, then the approved training set,
   then the linked run, then the registered model version.

## What has already been checked on the shared server

- Two smoke runs exist in `FMD_Model_Development`. The second,
  `e931b31dbe55434aa9dc6f043f1149c1`, has the required shape: `FINISHED`, a `model/`
  artifact with `MLmodel`, the `model_name` parameter, no client-side registration,
  and it loads back and predicts through
  `runs:/e931b31dbe55434aa9dc6f043f1149c1/model`.
- The first, `6d728589a6af40b3936bc960f7915240`, was logged before the steps above were
  known: no `model_name`, no `model/` artifact, and it registered a model version from
  the client. It can be ignored or removed.
- Until the experiment-level `program = FMD` tag was added, the console showed no FMD
  experiments at all. It now lists the experiment and both runs.

## What the FMD population looks like on our side

Our frozen training set is built from exactly the two batches that are waiting at
acceptance: `PRODUCTION-20260925` with 10,435 kept records and `PRODUCTION-20261031`
with 3,247, plus 147 add-backs the client approved, for 13,825 pictures in total. So
accepting those two tasks is what would let a training set cover our training
population.

Two details have to be settled for that claim to be exact:

- **The add-backs.** The 147 approved additions are in our dataset but not in any CVAT
  task, so a set built from the two tasks alone would not cover them. They need either
  their own accepted task, or an agreed way to record them against the set.
- **The split.** Our frozen split is a stratified 70 / 15 / 15 at seed 42, giving 9,636
  training, 2,071 validation and 2,071 test pictures. The console builds a split from
  the fractions and a seed it is given; if its assignment differs, a run tagged with
  the set would be claiming a split it did not train on.

## What we need from your side

1. Accept the two tasks waiting at acceptance, or grant our account the acceptance
   role so we can take them through review.
2. Say how the 147 approved add-backs should enter the training set, since they are in
   our data and not in any task.
3. Confirm what the digest is computed over, so we can check our tag before linking
   rather than after a mismatch.
4. Confirm whether the released split will follow a stratified 70 / 15 / 15 at seed 42,
   or whether the run should be retrained on the split the console produces.
5. Confirm that linking, deciding and accepting runs are ours to do once the set is
   frozen.

## What the smoke runs do and do not show

The two dummy runs carry zeros as metrics, tagged `metrics_kind =
placeholder-smoke-test`. They prove the path, not the model: a run is created, the
model artifact uploads with its `MLmodel`, the parameter and tags are readable, and
the artifact loads back and predicts. Real FMD runs will log macro AUPRC, macro F1 and
exact match on the FMD test split, with the training population named in the run.
