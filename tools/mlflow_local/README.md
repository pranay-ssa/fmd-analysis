---
title: Local MLflow mirror tools
date: 2026-12-15
type: reference
status: active
where: tools/mlflow_local/README.md
---

# tools/mlflow_local - local MLflow mirror

A local MLflow tracking server (3.18.0) that mirrors the runs trained on the frozen data,
starting 17 November 2026. The repository is the source of truth; MLflow is a read-only view.
How-to: `docs/reference/mlflow_local_howto.md`. Decision:
`docs/decisions/2026-12-15-local-mlflow-mirror.md`.

## Quick start

```bash
# 1. start the server (binds 127.0.0.1:5000; store D:/mlflow)
tools/mlflow_local/.venv/Scripts/python.exe tools/mlflow_local/serve.py

# 2. in another terminal, log or refresh the nine frozen runs, then verify
tools/mlflow_local/.venv/Scripts/python.exe tools/mlflow_local/backfill.py
tools/mlflow_local/.venv/Scripts/python.exe tools/mlflow_local/views.py
tools/mlflow_local/.venv/Scripts/python.exe tools/mlflow_local/verify.py
```

Open http://127.0.0.1:5000. The server stops on Ctrl+C.

## Files

| File | Purpose |
|---|---|
| `serve.py` | start the local tracking server |
| `fetch_split_tables.py` | copy the split tables named by the run records from the VM and check md5 |
| `backfill.py` | log the nine frozen-phase runs from their run records (`--replace` re-logs) |
| `views.py` | write the saved table views and the experiment descriptions |
| `verify.py` | compare every logged value, tag, dataset digest and artifact with its source file |

## Environment

`tools/mlflow_local/.venv` holds `mlflow==3.18.0` on Python 3.12. It is ignored by git (`.venv/`).
The ADC environment under `tools/adc_mlflow/` is separate and is not used here.

## Store

Outside the repository: `D:/mlflow/mlflow.db`, `D:/mlflow/artifacts/`, `D:/mlflow/datasets/<md5>/`.
Nothing under `D:/mlflow` is committed.
