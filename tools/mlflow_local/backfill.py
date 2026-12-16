"""Backfill the local MLflow mirror from the frozen-phase run records.

One way: the repository is the source of truth and MLflow is a read-only view. This script
reads run records and result files and writes them into the local tracking server. It never
writes into the repository.

    python tools/mlflow_local/backfill.py                 # log all 9 frozen-phase runs
    python tools/mlflow_local/backfill.py --experiment lp10
    python tools/mlflow_local/backfill.py --replace       # delete and re-log mirrored runs

Tracked experiments (one per comparable set):
    fmd/frozen/lp10    8 runs, ResNet50 224 seed 42, ten lens-presentation tags
    fmd/frozen/17col   1 run,  ResNet50 224 seed 42, ten tags + seven object classes

Tracking URI: MLFLOW_TRACKING_URI, default http://127.0.0.1:5000 (start it with serve.py).
Local split-table store: MLFLOW_LOCAL_DATA, default D:/mlflow/datasets (see fetch_split_tables.py).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import mlflow
import pandas as pd
from mlflow import MlflowClient

REPO = Path(__file__).resolve().parents[2]
TRACKING_URI = os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
DATASET_ROOT = Path(os.environ.get("MLFLOW_LOCAL_DATA", "D:/mlflow/datasets"))

EXP_LP10 = "fmd/frozen/lp10"
EXP_17COL = "fmd/frozen/17col"
EXPERIMENT_TAGS = {
    "program": "FMD",
    "phase": "frozen",
    "fmd.mirror": "true",
    "fmd.experiment_scope": "",  # filled per experiment
}
SCOPE_LP10 = (
    "ResNet50 224 seed 42, ten lens-presentation tags (LP10), frozen 70/15/15 split; "
    "deltas are valid only inside this experiment."
)
SCOPE_17COL = (
    "ResNet50 224 seed 42, seventeen outputs (ten lens-presentation tags + seven object "
    "classes), 19 November frozen split; not comparable with the LP10 experiment."
)

RUNS_LP10 = REPO / "experiments/frozen_data_experiments/multilabel_lp10/runs"
RUN_17COL = REPO / "experiments/frozen_data_experiments/multilabel_cnn/runs/20261119_resnet50_224_seed42"

SAFE_KEY = re.compile(r"^[A-Za-z0-9_\-./ :]+$")


# ----------------------------------------------------------------------------- helpers
def is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v  # NaN is dropped


def as_param(v) -> str | None:
    if v is None:
        return None
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return ",".join(str(x) for x in v)
    return str(v)


def metric_key(key: str) -> str:
    if not SAFE_KEY.match(key) or len(key) > 250:
        raise ValueError(f"unsafe metric name: {key!r}")
    return key


def log_dataset(table_md5: str, table_path: str, context: str = "split-table") -> str:
    """Register the split table as an MLflow dataset input when a verified local copy exists."""
    if not table_md5:
        return "no table md5 in record"
    local = DATASET_ROOT / table_md5 / Path(table_path).name
    if not local.exists():
        return f"no local copy for md5 {table_md5}"
    if hashlib.md5(local.read_bytes()).hexdigest() != table_md5:
        return f"local copy md5 mismatch for {table_md5}"
    df = pd.read_csv(local, low_memory=False)
    name = f"{Path(table_path).parent.name}/{Path(table_path).name}"
    dataset = mlflow.data.from_pandas(df, source=table_path, name=name, digest=table_md5)
    mlflow.log_input(dataset, context=context)
    return f"{name} ({len(df):,} rows, md5 {table_md5[:8]})"


def log_class_metrics(per_class: dict) -> int:
    count = 0
    for code, values in per_class.items():
        if not isinstance(values, dict):
            continue
        for key, value in values.items():
            if is_num(value):
                mlflow.log_metric(metric_key(f"class/{code}/{key}"), float(value))
                count += 1
    return count


def log_history(history: list) -> int:
    count = 0
    for row in history or []:
        if isinstance(row, dict) and "epoch" in row and "train_loss" in row and is_num(row["train_loss"]):
            mlflow.log_metric("train/loss", float(row["train_loss"]), step=int(row["epoch"]))
            count += 1
    return count


def log_logs(results_dir: Path, artifact_path: str = "logs") -> list[str]:
    names = []
    for name in ("run.log", "watcher.log", "watcher_status.json"):
        src = results_dir / name
        if src.exists():
            mlflow.log_artifact(str(src), artifact_path=artifact_path)
            names.append(name)
    return names


def existing_run(client: MlflowClient, experiment_id: str, run_name: str, source_run_id: str):
    """Find a mirrored run by its source run_id tag, else by run name (handles a rename)."""
    for filt in (f"tags.`fmd.run_id` = '{source_run_id}'", f"tags.`mlflow.runName` = '{run_name}'"):
        found = client.search_runs([experiment_id], filter_string=filt, max_results=5)
        if found:
            return found[0]
    return None


def ensure_experiment(client: MlflowClient, name: str, scope: str) -> str:
    exp = client.get_experiment_by_name(name)
    tags = dict(EXPERIMENT_TAGS, **{"fmd.experiment_scope": scope})
    if exp is None:
        exp_id = client.create_experiment(name, tags=tags)
        print(f"created experiment {name} (id {exp_id})")
    else:
        exp_id = exp.experiment_id
        for key, value in tags.items():
            client.set_experiment_tag(exp_id, key, value)
    return exp_id


# ------------------------------------------------------------------------------- lp10
def log_lp10(client: MlflowClient, record_path: Path, registry_row: dict | None, replace: bool) -> bool:
    d = json.loads(record_path.read_text())
    run_id = d["run_id"]
    metrics_path = record_path.parent / "results" / "metrics.json"
    m = json.loads(metrics_path.read_text())
    rel = lambda p: p.relative_to(REPO).as_posix()
    row = registry_row or {}
    # readable run name: the registry id where one exists, else the folder run_id
    run_name = row.get("id") or run_id

    exp_id = ensure_experiment(client, EXP_LP10, SCOPE_LP10)
    prior = existing_run(client, exp_id, run_name, run_id)
    if prior is not None:
        if not replace:
            print(f"skip   {run_name} (already logged, run {prior.info.run_id[:8]}...; --replace to re-log)")
            return False
        client.delete_run(prior.info.run_id)

    cfg = d.get("config", {})
    split = d.get("split", {})
    warning = (row.get("results") or {}).get("warning")

    params = {k: as_param(v) for k, v in cfg.items() if as_param(v) is not None}
    counts = split.get("counts") or {}
    for split_name, n in counts.items():
        params[f"{split_name}_pictures"] = str(n)
    frozen_counts = split.get("frozen") or {}
    for split_name, n in frozen_counts.items():
        params[f"frozen_{split_name}_pictures"] = str(n)
    params["split_table_name"] = Path(cfg.get("table", "")).parent.name

    tags = {
        "fmd.mirror": "true",
        "fmd.registry_id": row.get("id", "not-in-registry"),
        "fmd.phase": row.get("phase", "frozen"),
        "fmd.status": d.get("status", ""),
        "fmd.axis": row.get("axis", ""),
        "fmd.model_family": row.get("model_family", ""),
        "fmd.data_arena": row.get("data_arena", ""),
        "fmd.comparable": "false" if warning else "true",
        "fmd.metrics_scope": warning or "ten lens-presentation tags; test population from split counts",
        "fmd.primary_metric": d.get("metrics", {}).get("primary", {}).get("name", ""),
        "fmd.run_id": run_id,
        "fmd.source": rel(record_path),
        "fmd.metrics_source": rel(metrics_path),
        "fmd.host": d.get("host", ""),
        "fmd.trainer_md5": d.get("trainer", {}).get("md5", ""),
        "fmd.command": (d.get("command") or "")[:7900],
        "mlflow.note.content": ((row.get("summary") or "") + "\n\n" + (d.get("notes") or "")).strip()[:7900],
    }
    for key in ("summary",):
        if row.get(key):
            tags["fmd.summary"] = str(row[key])[:7900]

    with mlflow.start_run(run_name=run_name, experiment_id=exp_id, tags=tags) as run:
        mlflow.log_params(params)

        primary = d.get("metrics", {}).get("primary", {})
        if is_num(primary.get("value")):
            mlflow.log_metric("primary", float(primary["value"]))

        n_head = 0
        for key, value in (d.get("metrics", {}).get("headline") or {}).items():
            if is_num(value):
                mlflow.log_metric(metric_key(key), float(value))
                n_head += 1

        n_class = log_class_metrics(m.get("per_class") or {})
        n_timing = 0
        for key, value in (d.get("metrics", {}).get("timing") or {}).items():
            if is_num(value):
                mlflow.log_metric(metric_key(f"timing/{key}"), float(value))
                n_timing += 1
        n_hist = log_history(m.get("history"))

        dataset_note = log_dataset(cfg.get("table_md5", ""), cfg.get("table", ""))

        mlflow.log_artifact(str(record_path), artifact_path="record")
        stage_status = record_path.parent / "stage_status.json"
        if stage_status.exists():
            mlflow.log_artifact(str(stage_status), artifact_path="record")
        for name in ("metrics.json", "thresholds.json", "predictions.npz"):
            src = record_path.parent / "results" / name
            if src.exists():
                mlflow.log_artifact(str(src), artifact_path="results")
        logs = log_logs(record_path.parent / "results")

        print(
            f"logged {run_name} (run_id {run_id}) -> {run.info.run_id[:12]} | metrics: 1 primary, {n_head} headline, "
            f"{n_class} class, {n_timing} timing, {n_hist} train/loss steps | artifacts: record, results, logs={logs} | "
            f"dataset: {dataset_note}"
        )
    return True


# ------------------------------------------------------------------------------ 17col
def log_17col(client: MlflowClient, run_dir: Path, replace: bool) -> bool:
    ss_path = run_dir / "stage_status.json"
    metrics_path = run_dir / "results" / "metrics.json"
    ss = json.loads(ss_path.read_text())
    m = json.loads(metrics_path.read_text())
    run_id = ss["run_id"]
    # readable run name: the arm name, since the registry has no row for this run
    run_name = "frozen_17col_20261119"
    rel = lambda p: p.relative_to(REPO).as_posix()

    exp_id = ensure_experiment(client, EXP_17COL, SCOPE_17COL)
    prior = existing_run(client, exp_id, run_name, run_id)
    if prior is not None:
        if not replace:
            print(f"skip   {run_name} (already logged, run {prior.info.run_id[:8]}...; --replace to re-log)")
            return False
        client.delete_run(prior.info.run_id)

    cfg = m.get("config", {})
    split = m.get("split", {})
    params = {k: as_param(v) for k, v in cfg.items() if as_param(v) is not None}
    for split_name, n in (split.get("counts") or {}).items():
        params[f"{split_name}_pictures"] = str(n)
    params["split_table_name"] = Path(split.get("path", "")).parent.name
    params["split_table_md5"] = split.get("md5", "")
    params["split_file_md5"] = split.get("split_file_md5", "")

    tags = {
        "fmd.mirror": "true",
        "fmd.registry_id": "not-in-registry",
        "fmd.in_registry": "false",
        "fmd.phase": "frozen",
        "fmd.status": ss.get("status", ""),
        "fmd.axis": "17-column multilabel",
        "fmd.model_family": "ResNet50",
        "fmd.data_arena": "frozen_70_15_15_20261119",
        "fmd.comparable": "true",
        "fmd.metrics_scope": "seventeen outputs: ten lens-presentation tags and seven object classes; not comparable with LP10",
        "fmd.primary_metric": m.get("primary", {}).get("name", ""),
        "fmd.run_id": run_id,
        "fmd.experiment": ss.get("experiment", ""),
        "fmd.source": rel(ss_path),
        "fmd.metrics_source": rel(metrics_path),
        "fmd.trainer_md5": (ss.get("trainer") or {}).get("md5", ""),
        "fmd.command": (ss.get("launch_command") or "")[:7900],
        "fmd.summary": "Frozen 17-column multilabel run (ten LP tags and seven object classes), 19 November split",
        "mlflow.note.content": (ss.get("readout") or "")[:7900],
    }

    with mlflow.start_run(run_name=run_name, experiment_id=exp_id, tags=tags) as run:
        mlflow.log_params(params)

        primary = m.get("primary", {})
        if is_num(primary.get("value")):
            mlflow.log_metric("primary", float(primary["value"]))

        n_head = 0
        skip_scalar = {"rows"}
        for key, value in m.items():
            if key in skip_scalar or not is_num(value):
                continue
            mlflow.log_metric(metric_key(key), float(value))
            n_head += 1
        if is_num(m.get("rows")):
            params["test_pictures"] = str(m["rows"])
            mlflow.log_param("test_pictures", str(m["rows"]))

        n_class = log_class_metrics(m.get("per_class") or {})
        n_timing = 0
        for key, value in (m.get("timing") or {}).items():
            if is_num(value):
                mlflow.log_metric(metric_key(f"timing/{key}"), float(value))
                n_timing += 1
        n_hist = log_history(m.get("history"))

        dataset_note = log_dataset(split.get("md5", ""), split.get("path", ""))

        mlflow.log_artifact(str(ss_path), artifact_path="record")
        for name in ("metrics.json", "thresholds.json", "predictions.npz"):
            src = run_dir / "results" / name
            if src.exists():
                mlflow.log_artifact(str(src), artifact_path="results")
        logs = log_logs(run_dir / "results")

        print(
            f"logged {run_name} (run_id {run_id}) -> {run.info.run_id[:12]} | metrics: 1 primary, {n_head} headline, "
            f"{n_class} class, {n_timing} timing, {n_hist} train/loss steps | artifacts: record, results, logs={logs} | "
            f"dataset: {dataset_note}"
        )
    return True


# -------------------------------------------------------------------------------- main
def main() -> int:
    parser = argparse.ArgumentParser(description="Backfill the local MLflow mirror")
    parser.add_argument("--experiment", choices=["lp10", "17col", "all"], default="all")
    parser.add_argument("--replace", action="store_true", help="delete an existing mirrored run and re-log it")
    args = parser.parse_args()

    mlflow.set_tracking_uri(TRACKING_URI)
    client = MlflowClient(tracking_uri=TRACKING_URI)
    whoami = client.get_experiment_by_name("Default")
    if whoami is None:
        print(f"tracking server at {TRACKING_URI} did not answer as expected", file=sys.stderr)
        return 1

    registry = json.loads((REPO / "experiments/registry.json").read_text())
    by_file = {r.get("file"): r for r in registry["experiments"] if r.get("phase") == "frozen"}

    did = 0
    if args.experiment in ("lp10", "all"):
        records = sorted(RUNS_LP10.glob("*/run.json"))
        print(f"lp10: {len(records)} run records")
        for record in records:
            rel = record.relative_to(REPO).as_posix()
            if by_file.get(rel) is None:
                print(f"WARNING: {rel} has no frozen registry row")
            did += bool(log_lp10(client, record, by_file.get(rel), args.replace))
    if args.experiment in ("17col", "all"):
        did += bool(log_17col(client, RUN_17COL, args.replace))
    print(f"done: {did} run(s) written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
