---
title: Local MLflow mirror of the frozen-phase experiments
date: 2026-12-15
type: reference
status: active
where: docs/reference/mlflow_local_howto.md
---

# Local MLflow mirror of the frozen-phase experiments

A local MLflow server at http://127.0.0.1:5000 that shows every training run made since the
frozen dataset arrived on 17 November 2026. It is a one-way mirror: the repository is the
source of truth, and MLflow is a view. The decision behind it is
`docs/decisions/2026-12-15-local-mlflow-mirror.md`.

## What is in it

| MLflow experiment | Runs | What the set is |
|---|---:|---|
| `fmd/frozen/lp10` | 8 | ResNet50 224 seed 42, ten lens-presentation tags (LP10), frozen splits |
| `fmd/frozen/17col` | 1 | ResNet50 224 seed 42, 19 November 17-column run (ten tags + seven object classes) |

The 17-column run is not comparable with the LP10 runs, so it sits in its own experiment.
Inside `fmd/frozen/lp10`, the two Clear arms carry `fmd.comparable: false` because their
primary metric is an eleven-output macro on 1,391 pictures; the other six runs carry
`fmd.comparable: true`.

The experiments list shows a one-paragraph description for each experiment. Each runs page
has saved views in the **Views** menu:

| View | Experiment | What it shows |
|---|---|---|
| Ten-tag results (comparable) | `fmd/frozen/lp10` | the 6 comparable runs, sorted by `macro_auprc`, with `macro_auroc`, `macro_f1_0.5`, `macro_f1_chosen` and `fmd.comparable` as columns |
| All lp10 arms (Clear flagged) | `fmd/frozen/lp10` | all 8 runs, with `fmd.comparable` and `fmd.registry_id` as columns |
| 17-column results | `fmd/frozen/17col` | the single run, with `macro_auprc`, `macro_f1_0.5` and `macro_f1_chosen` |

Direct links:
http://127.0.0.1:5000/#/experiments/1/runs?viewStateShareKey=fmd-view-lp10-ten-tag and
http://127.0.0.1:5000/#/experiments/2/runs?viewStateShareKey=fmd-view-17col-results

## Start, stop, re-lock

```bash
cd D:/fmd-analysis
tools/mlflow_local/.venv/Scripts/python.exe tools/mlflow_local/serve.py
# open http://127.0.0.1:5000
# Ctrl+C stops the server
```

Store: `D:/mlflow/mlflow.db` (SQLite) and `D:/mlflow/artifacts/`. Split tables:
`D:/mlflow/datasets/<md5>/`. None of it is in git.

Re-run the mirror (safe to repeat; existing runs are skipped):

```bash
tools/mlflow_local/.venv/Scripts/python.exe tools/mlflow_local/backfill.py
tools/mlflow_local/.venv/Scripts/python.exe tools/mlflow_local/backfill.py --replace   # delete and re-log
tools/mlflow_local/.venv/Scripts/python.exe tools/mlflow_local/views.py                # views and descriptions
tools/mlflow_local/.venv/Scripts/python.exe tools/mlflow_local/verify.py              # must pass before quoting
tools/mlflow_local/.venv/Scripts/python.exe tools/mlflow_local/verify.py --self-test  # proves a wrong value fails
```

`views.py` writes the saved views and the experiment descriptions. It rewrites experiment
tags only and is safe to repeat after a `--replace`. The UI sets "Model training" or "GenAI"
mode at top left; the runs table views live under **Model training**, and the MLflow
Assistant panel can be closed.

`fetch_split_tables.py` pulls the split tables from the VM and keeps a copy only when the
md5 of the bytes equals the md5 in the run record. Run it again if a new split table is
added to the mirror.

## How the data maps

| MLflow item | Source |
|---|---|
| run name | the registry id for the eight LP10 runs (`frozen_lp10_baseline`, `frozen_lp10_aug2_20261204`, ...); `frozen_17col_20261119` for the 17-column run; the source folder id is in the `fmd.run_id` tag |
| params | `config` flattened, plus `train_pictures`, `val_pictures`, `test_pictures`, `frozen_*_pictures`, `split_table_name` |
| metrics | `primary`; the headline keys (`macro_auprc`, `macro_auroc`, `macro_f1_0.5`, ...); `class/<code>/<metric>` from `per_class`; `timing/<key>`; `train/loss` by epoch step from `history` |
| tags | `fmd.registry_id`, `fmd.phase`, `fmd.axis`, `fmd.comparable`, `fmd.metrics_scope`, `fmd.primary_metric`, `fmd.source`, plus the run description in `mlflow.note.content` |
| artifacts | `record/run.json`, `record/stage_status.json`, `results/metrics.json`, `results/thresholds.json`, `results/predictions.npz`, `logs/*.log` where present |
| dataset input | the split table: name, VM source path, and the md5 the run record carries (context `split-table`) |

Weights stay on the VM and are not logged. The 17-column run has no `run.json`: its metrics
come from `results/metrics.json` and its status from `stage_status.json`. It also has no
registry row, so its tags say `fmd.registry_id: not-in-registry` and `fmd.in_registry: false`.

## Split tables: 8 tables for 9 runs

The baseline and the weighting-control run share one table; the other seven runs each use
theirs (the two Clear arms use a `labels_11.csv`, the negatives arm a `labels_10.csv`).

One finding from the pull: the two 26 November runs trained on table md5 `3a6b04ee`. The VM
path in their run record now holds a newer export, `bb63394a`, which is the same file as the
local repository mirror's `labels_10.csv`. The bytes they trained on are kept in the VM's
`frozendata_split_lp10_70_15_15_superseded_20261210` folder. `fetch_split_tables.py` found
that copy by md5 and logged it. The local repository mirror's `trainaug2` table is known to
differ from the published table (a P2_LOC total of 2,756 against 2,757), so dataset digests
for the mirror are taken from the VM tables, never from the repository mirror.

## Read it in the UI

- **Compare runs**: open `fmd/frozen/lp10`, tick two or more runs, click Compare. The column
  `macro_auprc` is the decision metric.
- **Only comparable runs**: in the filter box, `tags.fmd.comparable = 'true'` gives the six
  ten-tag arms.
- **Per class**: add the columns under `class/` (230 class metrics for a ten-tag run, 253
  for an eleven-output Clear run, 340 for the 17-column run).
- **History**: open a run, the Chart view of `train/loss` shows the 50 epochs.
- **Dataset view**: the run list has a Datasets column with the table name and md5.

Or from Python (`mlflow.search_runs` does not return stepped-history only metrics, the rest
is in the client):

```python
import mlflow
mlflow.set_tracking_uri("http://127.0.0.1:5000")
mlflow.search_runs(experiment_names=["fmd/frozen/lp10"],
                   filter_string="tags.fmd.comparable = 'true'",
                   order_by=["metrics.macro_auprc DESC"])
```

## What is out of scope on purpose

- Exploration-phase experiments (58 registry rows, 27 measured): their numbers do not carry
  into the frozen data. Adding them means a separate experiment with `phase: exploration`.
- Ideated, dropped and parked rows: no run exists to log.
- Model logging and the model registry: weights live on the VM.
- The ADC MLflow integration in `tools/adc_mlflow/`: a separate client for the shared
  server, with its own env. This local mirror does not touch it.

## Files

| File | Purpose |
|---|---|
| `tools/mlflow_local/serve.py` | starts the local tracking server on 127.0.0.1:5000 |
| `tools/mlflow_local/fetch_split_tables.py` | pulls the split tables named by the run records and checks md5 |
| `tools/mlflow_local/backfill.py` | logs the nine runs from the run records (skip, or `--replace`) |
| `tools/mlflow_local/views.py` | writes the saved table views and the experiment descriptions |
| `tools/mlflow_local/verify.py` | compares every logged value, tag, dataset digest and artifact with the source |
