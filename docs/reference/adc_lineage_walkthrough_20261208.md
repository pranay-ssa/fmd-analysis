---
title: Logging FMD training runs to ADC
date: 2026-12-08
type: reference
status: active
where: docs/reference/adc_lineage_walkthrough_20261208.md
---

# Logging FMD training runs to ADC

How every FMD training run is logged so its lineage is traceable in the ADC console,
what has already been checked on the shared server, and what is still needed before
the first real run can be linked.

## Where our runs live

- Tracking server: https://mlflow.politesky-d58cb904.westus.azurecontainerapps.io,
  MLflow 3.x with basic authentication.
- Experiment: `FMD_Model_Development`.
- Run tag: `program = FMD`.
- Every run carries the proposed registered model name in a `model_name` parameter.

## The six steps and where we stand

1. **Approved training set.** Waiting on this. A training set is a frozen selection of
   accepted annotation tasks with a train, validation and test split, created in the
   console and identified by a name and a 64-character SHA-256 digest. We cannot
   create one ourselves: it is built from accepted CVAT tasks and needs a console
   role. Until an FMD training set exists, no FMD run can be linked to anything.
2. **The two lineage tags.** Ready. Our client takes `adc.release.name` and
   `adc.release.digest` as inputs, refuses a digest that is not 64 hexadecimal
   characters, and writes both exactly as given.
3. **Log the trained model.** Done in shape. The model is written as a run artifact
   at `model/` holding `MLmodel`, `conda.yaml`, `python_env.yaml`,
   `python_model.pkl`, `requirements.txt` and the input examples, which is the same
   file set as the validated ARMOR run. `model_name` is set as a parameter and the run
   ends `FINISHED`.
4. **Link the run.** Needs the training set from step 1. The run ID is entered against
   the training set; we are happy to do it if we are given the role, otherwise it is
   your team's action.
5. **Review and register.** We no longer register from the client, because the console
   registers the model version when a reviewer accepts the run. If we are to review,
   we need the reviewer role.
6. **Verify the lineage.** Accepted annotation tasks, then the approved training set,
   then the linked run, then the registered model version.

## What has already been checked on the shared server

- Two smoke runs exist in `FMD_Model_Development`. The second one,
  `e931b31dbe55434aa9dc6f043f1149c1`, has the corrected shape: `FINISHED`, a `model/`
  artifact with `MLmodel`, the `model_name` parameter, no client-side registration,
  and it loads back and predicts through `runs:/e931b31dbe55434aa9dc6f043f1149c1/model`.
- The first one, `6d728589a6af40b3936bc960f7915240`, was logged before the steps above
  were known: it has no `model_name` parameter, no `model/` artifact, and it
  registered a model version from the client. It can be ignored or removed.
- Neither run can appear against a training set yet, because no FMD training set
  exists. That is the reason nothing of ours showed in the console, not a
  connectivity fault.

## What we need from your side

1. Create an FMD training set, or tell us to create it ourselves and with which role,
   and send us its exact name and 64-character digest. Tell us which accepted tasks or
   project it should be built from.
2. Confirm the tag: we set `program = FMD`. If the console filters on a different key
   or a lowercase value, tell us the exact key and value to use.
3. Confirm what the digest is computed over, so we can check our value before linking
   rather than after a mismatch.
4. Tell us whether linking and accepting are ours to do, and with which role, or your
   team's.
5. Confirm the run does not need to live in a particular experiment. Ours is
   `FMD_Model_Development`.

## What the smoke runs do and do not show

The two dummy runs carry zeros as metrics, tagged `metrics_kind =
placeholder-smoke-test`. They prove the path, not the model: a run is created, the
model artifact uploads with its `MLmodel`, the parameter and tags are readable, and
the artifact loads back and predicts. Real FMD runs will log macro AUPRC, macro F1 and
exact match on the FMD test split, with the training population named in the run.
