---
title: Local MLflow dashboard of the frozen-phase experiments - plan
date: 2026-12-15
type: method
status: done
where: docs/design/mlflow_local_dashboard_plan_20261215.md
---

# Local MLflow dashboard of the frozen-phase experiments

## The ask

We want one local place to see every experiment run since the frozen dataset arrived on
17 November 2026: what was run, with which settings, what it scored, and which split table
it trained on. The build is also our way to learn how MLflow works, using our own data.
This doc is the plan; the build follows after the open points are settled.

## Outcome (15 December)

Built and checked. The server runs at http://127.0.0.1:5000 with its store at `D:/mlflow/`.
Nine runs are logged in two experiments: `fmd/frozen/lp10` (8 runs) and `fmd/frozen/17col`
(1 run). `tools/mlflow_local/verify.py` passes on all nine: params, metrics, tags, the
`train/loss` history, the dataset digest and the artifact list all equal their source
files. The how-to is `docs/reference/mlflow_local_howto.md`; the decision is
`docs/decisions/2026-12-15-local-mlflow-mirror.md`. Open points: frozen scope was kept,
live logging waits for the next frozen run, and experiment names use the slash form
(`fmd/frozen/lp10`).

## What exists on 15 December (re-derived from the files)

| Item | Count | Where |
|---|---:|---|
| Runs with a run.json record | 8 | `experiments/frozen_data_experiments/multilabel_lp10/runs/<run>/run.json` |
| Earlier frozen run with no run.json | 1 | `experiments/frozen_data_experiments/multilabel_cnn/runs/20261119_resnet50_224_seed42` (stage_status.json and results only) |
| Frozen rows in registry.json | 8 | all eight are the lp10 runs; the 19 November run is in INDEX.csv, not in the registry |
| Live frozen split folders | 7 | `experiments/frozen_data_experiments/splits/` (6 more are superseded copies) |
| Distinct split tables used by the 9 runs | 8 | 7 tables for the 8 lp10 runs, 1 table for the 17-column run; path and md5 in each run record |
| Exploration rows in registry.json (out of scope) | 58 | phase = exploration; 27 measured, the rest ideated, dropped or parked |

Details that matter for the build:

- Each lp10 run folder holds `results/metrics.json`, `thresholds.json` and `predictions.npz`
  (about 300 KB per run). Three runs also hold `run.log`; two hold `watcher.log`.
- The frozen pictures are on the VM only (`/data/FMD_Data_26082026/frozen_data_20261117/images`).
  The dashboard links to the split tables and their md5 digests, not to images.
- The run records name VM split paths (for example `frozendata_split_lp10_70_15_15`). Local
  split folders use the name `frozen_70_15_15_20261124_lp10`. The md5 of the local
  `labels_10.csv` is `bb63394a...`, which is the newer export now at the VM path; the two
  26 November runs trained on table md5 `3a6b04ee...`, kept in the VM's
  `frozendata_split_lp10_70_15_15_superseded_20261210` folder. Log the digest the run record
  carries and copy the table whose bytes match it.
- The 14 December Clear and negatives arms use split tables that exist on the VM only.
- MLflow 3.18.0 is installed in `tools/adc_mlflow/.venv` (Python 3.12). That env was built
  for the ADC push. A demo server script exists at `tools/adc_mlflow/demo/start.py`.
  No server runs now.
- The 19 November run scored 17 columns (macro AUROC 0.9624, macro F1 0.8040) on the
  earlier split, so it is not comparable with the ten-tag runs.

## Recommendation

Run an MLflow 3.18.0 server on 127.0.0.1:5000 with a local SQLite backend store and a local
artifact folder. Backfill the nine frozen runs from their run records, one way. Use the
MLflow UI as the dashboard. Keep registry.json as the source of truth. Names follow the
industry-standard slash hierarchy: `fmd/frozen/lp10` and `fmd/frozen/17col`.

One way means the repo feeds MLflow and nothing is written back. A number that disagrees
with the run record is a logging bug, fixed by re-running the backfill.

## Decisions that shape the build

### D1. MLflow is a mirror, not a source of truth

registry.json stays the record of what a result means. MLflow holds a view for finding
and comparing runs. The backfill reads run.json and metrics.json and never writes into the
repo. A logged metric is never quoted unless it equals the source file.

### D2. One MLflow experiment per comparable set

A delta is valid only within the same model family, data arena, image size and task. The
compare view in MLflow does not know this rule. So the experiment name carries the boundary:

| MLflow experiment | Runs | Why it is one set |
|---|---:|---|
| `fmd/frozen/lp10` | 8 | ResNet50, 224, seed 42, ten-tag macro on the frozen lp10 splits |
| `fmd/frozen/17col` | 1 | 19 November ResNet50 224 on the 17-column split: different label space and split |

Experiment-level tags: `program:FMD`, `phase:frozen`, `fmd.mirror`, `fmd.experiment_scope`.

Two of the eight lp10 runs carry a warning in the registry: the two Clear arms (eleven
outputs, test population 1,391). They stay in `fmd/frozen/lp10` because they share the ten
tags, but they carry the run tag `fmd.comparable: false`, against `fmd.comparable: true` on
the other six, plus `fmd.metrics_scope` naming the difference. The negatives arm is
comparable: its test population is the published 1,356 pictures. The UI shows the tag; the
reader decides.

### D3. What is logged per run

- params: the run config flattened (arch, imgsz, batch, epochs, lr, seed, pos_weight,
  columns, gated_target, split_shape, table_md5, recipe).
- metrics: `primary` (from `metrics.primary`), every headline key, per-class values as
  `class/<code>/<metric>` from `results/metrics.json`, timing as `timing/<key>`, and
  `train/loss` by epoch step from the 50-epoch `history`.
- tags: registry_id, phase, status, axis, comparable, metrics_scope, source (relative
  path to run.json), one-line summary.
- artifacts: run.json, stage_status.json, `results/metrics.json`, `results/thresholds.json`,
  `results/predictions.npz`, and the logs where present. Model weights stay on the VM and
  are not logged. Each run folder is about 300 KB, so the store stays small.

The 19 November run has no run.json. Its metrics come from `results/metrics.json` (and its
status from `stage_status.json`). It is logged with the keys that file has (`macro_auprc`,
`macro_f1_0.5`, `macro_f1_chosen`, per-class values) and a tag saying it has no registry
row.

### D4. Dataset lineage by digest, not by upload

Log the split table as an MLflow dataset input with the name, VM path and md5 from the run
record (`mlflow.log_input`). Copy the table locally into `D:/mlflow/datasets/<md5>/` only
when its bytes hash to that md5, and read it from there. Do not upload the 63 MB repository
split folder into the artifact store. The images stay on the VM.

### D5. Storage outside the repo

Store at `D:/mlflow/` (`mlflow.db` plus `artifacts/`). It is outside git, so nothing can be
pushed by accident. Code and the start script live in `tools/mlflow_local/`. The start
script prints the URL and stops on Ctrl+C.

### D6. A dedicated environment

Built as planned: `tools/mlflow_local/.venv` with only `mlflow==3.18.0` (Python 3.12). The
`.venv/` pattern is already ignored. The ADC env stays untouched.

## Build stages (each with a check)

| Stage | Work | Check |
|---|---|---|
| 0 | Create the venv, add `tools/mlflow_local/serve.py`, start the server | http://127.0.0.1:5000 answers; the experiments search returns an empty list |
| 1 | Write `tools/mlflow_local/backfill.py`: log the 8 lp10 runs into `fmd/frozen/lp10` | run count = 8 |
| 2 | Add the 19 November run into `fmd/frozen/17col` | run count = 1 |
| 3 | Write `tools/mlflow_local/verify.py`: read every run back through the client and compare every metric, param and tag to its source file | 0 mismatches over 9 runs; artifact lists equal; a deliberately wrong value fails the check |
| 4 | Open the UI: compare the 8 runs, check the per-class table and the comparable tag | read-back listing plus a screenshot; the eight dataset digests are visible in the run list |
| 5 | Write `docs/reference/mlflow_local_howto.md` and `docs/decisions/2026-12-15-local-mlflow-mirror.md`; regenerate `docs/INDEX.md` | `tools/index_docs.py --check` passes |

After this session, a live path is the natural next step: the ml-runner calls
`tools/mlflow_local/log_run.py <run_dir>` at the end of a run, so a new run appears in the
same place with no manual step. Not in this session.

## What we learn along the way (the syllabus)

1. The tracking model: an experiment holds runs; a run holds params, metrics, tags and
   artifacts. One run, four ways to read it: UI, Python client, REST, files.
2. Two stores: the backend store holds metadata; the artifact store holds files. A run can
   exist with its artifacts missing. Stage 3 checks both.
3. Why the experiment boundary matters: MLflow lets any two runs be compared. Our
   comparability rule lives in the experiment name and the tags, not in the tool.
4. Dataset inputs: how `mlflow.log_input` stores a name and digest, and why a local hash
   that does not match the run record must be reported, not hidden.
5. Search: `mlflow.search_runs` with a filter on tags and params (for example,
   `tags.fmd.comparable = 'true'`) returns a table.
6. What we skip on purpose and why: model logging and the registry. The weights are on the
   VM, and an 11 MB checkpoint per run does not belong in a local mirror. If we want to
   learn it, one demo model in a separate experiment is enough and must not mix with the
   results.

## Open points (settled on 15 December)

1. Scope: frozen only, 9 runs. The 27 measured exploration rows stay out.
2. Live logging: waits for the next frozen run; the ml-runner will call
   `tools/mlflow_local/log_run.py <run_dir>` at the end of a run.
3. Name style: the slash form, `fmd/frozen/lp10` and `fmd/frozen/17col`, as the user asked
   for the industry-standard convention.

## Risks and pitfalls

- Windows paths in SQLite URIs need forward slashes. Keep the store on a local disk, not a
  network share.
- MLflow 3 client against a 3.18.0 server is fine. Do not point this client at a 2.x
  server: the earlier walkthrough documents the `log_model` 404 failure.
- One writer at a time: local single user, one server process. The backfill must not
  duplicate runs on a second pass. Recommend: skip when the run name exists, `--replace`
  to rewrite.
- Metric floats are stored as double. Compare with exact equality against the JSON value;
  a difference means the logger rounded, which is a bug.
- NaN: the Clear arms may carry NaN in per-class values. Skip NaN values and record the
  skip in a run tag.
- Do not log the local split CSV md5 as if it were the table the run trained on. Log
  run.json's `table_md5`.

## Done means

- The server runs on 127.0.0.1:5000, the store at `D:/mlflow`.
- 9 runs in 2 experiments, verified equal to the source files by `tools/mlflow_local/verify.py`.
- `docs/reference/mlflow_local_howto.md` and `docs/decisions/2026-12-15-local-mlflow-mirror.md`
  exist, and `docs/INDEX.md` is regenerated.
