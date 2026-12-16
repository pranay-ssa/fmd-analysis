---
title: Local MLflow mirror of the frozen-phase runs
date: 2026-12-15
type: decision
status: active
where: docs/decisions/2026-12-15-local-mlflow-mirror.md
---

# Local MLflow mirror of the frozen-phase runs

## Decision

1. MLflow is a **local, one-way mirror** of the runs trained on the frozen data (from
   17 November 2026). `experiments/registry.json` stays the record of what a result means;
   nothing flows from MLflow back into the repository.
2. **One MLflow experiment per comparable set.** A set is one model family, data arena,
   image size and task. The experiments are `fmd/frozen/lp10` (8 runs) and `fmd/frozen/17col`
   (1 run). An arm that shares a set but not its metric scope stays in the experiment with
   the run tag `fmd.comparable: false` and `fmd.metrics_scope` naming the difference.
3. A logged number may be quoted only after `tools/mlflow_local/verify.py` passes. The
   verifier requires exact float equality between the logged metric and its source file.
4. **Dataset lineage is the md5 the run record carries.** A split table is copied locally
   only when the md5 of the copied bytes equals that value. The tables live in
   `D:/mlflow/datasets/<md5>/`; images stay on the VM and no split table is uploaded into the
   artifact store.
5. The store is outside the repo (`D:/mlflow/`): SQLite database, artifact folder, dataset
   copies. The tool lives in `tools/mlflow_local/` with its own virtual environment and
   `mlflow==3.18.0` pinned.
6. No model logging and no model registry. Weights are on the VM.

## Why

This is standard MLflow practice: experiments as namespaces, runs carrying params, metrics,
tags and artifacts, dataset inputs recorded with a digest, and a client and server of the
same major version.

The repository's rules need two extra guards because MLflow does not enforce them:

- MLflow will compare any two runs. The comparability rule lives in the experiment name and
  the `fmd.comparable` tag.
- A run record and its metrics file are the evidence. The verifier makes a mistyped or
  rounded number visible instead of letting it sit in a chart.

## What it adds

- `tools/mlflow_local/` with `serve.py`, `fetch_split_tables.py`, `backfill.py`, `views.py`,
  `verify.py`.
- `docs/reference/mlflow_local_howto.md` for the day-to-day use.
- Saved views on the runs tables ("Ten-tag results (comparable)", "All lp10 arms (Clear
  flagged)", "17-column results") and one-paragraph experiment descriptions. `views.py`
  writes them as experiment tags in the format the MLflow UI itself uses; they are layout
  only and carry no numbers.
- The 19 November 17-column run is in the mirror although it has no `registry.json` row: the
  registry's eight frozen rows are all LP10. The mirror reports it with
  `fmd.registry_id: not-in-registry` and `fmd.in_registry: false`.

## What it does not change

- `registry.json`, the frozen split folders, and the ADC integration under `tools/adc_mlflow/`.
- No experiment was run.
