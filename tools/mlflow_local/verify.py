"""Verify the local MLflow mirror against the frozen-phase source files.

Reads every mirrored run back through the MLflow client and compares, value by value:
params, metrics (including per-class, timing and the train/loss history), the governance
tags, the dataset input digest, and the artifact list. Exact float equality is required
for metrics: a rounded or re-typed value fails the check.

    python tools/mlflow_local/verify.py
    python tools/mlflow_local/verify.py --self-test    # proves a wrong value fails

Exit code 0 means every run equals its source. Nothing is written to the repository.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from mlflow import MlflowClient

REPO = Path(__file__).resolve().parents[2]
TRACKING_URI = os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")

EXP_LP10 = "fmd/frozen/lp10"
EXP_17COL = "fmd/frozen/17col"
RUNS_LP10 = REPO / "experiments/frozen_data_experiments/multilabel_lp10/runs"
RUN_17COL = REPO / "experiments/frozen_data_experiments/multilabel_cnn/runs/20261119_resnet50_224_seed42"

TAG_CHECKS = ["fmd.mirror", "fmd.registry_id", "fmd.phase", "fmd.axis", "fmd.comparable", "fmd.primary_metric"]


def is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v


def as_param(v) -> str | None:
    if v is None:
        return None
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return ",".join(str(x) for x in v)
    return str(v)


def collect_expected_class(per_class: dict) -> dict:
    out = {}
    for code, values in per_class.items():
        if isinstance(values, dict):
            for key, value in values.items():
                if is_num(value):
                    out[f"class/{code}/{key}"] = float(value)
    return out


def collect_expected_history(history: list) -> dict:
    return {
        int(row["epoch"]): float(row["train_loss"])
        for row in (history or [])
        if isinstance(row, dict) and is_num(row.get("train_loss")) and "epoch" in row
    }


class Failures:
    def __init__(self) -> None:
        self.items: list[str] = []

    def check(self, ok: bool, message: str) -> None:
        if not ok:
            self.items.append(message)

    def equal(self, got, want, message: str) -> None:
        if got != want:
            self.items.append(f"{message}: got {got!r}, want {want!r}")


def compare_metrics(fail: Failures, where: str, got: dict, want: dict) -> None:
    missing = sorted(set(want) - set(got))
    extra = sorted(set(got) - set(want))
    fail.check(not missing, f"{where}: {len(missing)} source metrics missing in MLflow, e.g. {missing[:5]}")
    fail.check(not extra, f"{where}: {len(extra)} metrics in MLflow not in source, e.g. {extra[:5]}")
    for key in sorted(set(want) & set(got)):
        got_v, want_v = got[key], want[key]
        if got_v != want_v:
            fail.items.append(f"{where}: metric {key} got {got_v!r}, want {want_v!r}")


def compare_params(fail: Failures, where: str, got: dict, want: dict) -> None:
    missing = sorted(set(want) - set(got))
    extra = sorted(set(got) - set(want))
    fail.check(not missing, f"{where}: {len(missing)} source params missing in MLflow, e.g. {missing[:5]}")
    fail.check(not extra, f"{where}: {len(extra)} params in MLflow not in source, e.g. {extra[:5]}")
    for key in sorted(set(want) & set(got)):
        if got[key] != want[key]:
            fail.items.append(f"{where}: param {key} got {got[key]!r}, want {want[key]!r}")


def expected_lp10(record_path: Path, registry_row: dict) -> dict:
    d = json.loads(record_path.read_text())
    m = json.loads((record_path.parent / "results" / "metrics.json").read_text())
    cfg, split = d.get("config", {}), d.get("split", {})
    row = registry_row
    warning = (row.get("results") or {}).get("warning")
    params = {k: as_param(v) for k, v in cfg.items() if as_param(v) is not None}
    params.update({f"{k}_pictures": str(v) for k, v in (split.get("counts") or {}).items()})
    params.update({f"frozen_{k}_pictures": str(v) for k, v in (split.get("frozen") or {}).items()})
    params["split_table_name"] = Path(cfg.get("table", "")).parent.name
    metrics = {}
    if is_num((d.get("metrics", {}).get("primary") or {}).get("value")):
        metrics["primary"] = float(d["metrics"]["primary"]["value"])
    for k, v in (d.get("metrics", {}).get("headline") or {}).items():
        if is_num(v):
            metrics[k] = float(v)
    metrics.update(collect_expected_class(m.get("per_class") or {}))
    for k, v in (d.get("metrics", {}).get("timing") or {}).items():
        if is_num(v):
            metrics[f"timing/{k}"] = float(v)
    tags = {
        "fmd.mirror": "true",
        "fmd.registry_id": row.get("id", ""),
        "fmd.phase": "frozen",
        "fmd.axis": row.get("axis", ""),
        "fmd.comparable": "false" if warning else "true",
        "fmd.primary_metric": d["metrics"]["primary"]["name"],
    }
    results = record_path.parent / "results"
    artifacts = {"record/run.json", "results/metrics.json", "results/thresholds.json", "results/predictions.npz"}
    if (record_path.parent / "stage_status.json").exists():
        artifacts.add("record/stage_status.json")
    for name in ("run.log", "watcher.log", "watcher_status.json"):
        if (results / name).exists():
            artifacts.add(f"logs/{name}")
    return {
        "run_name": row.get("id") or d["run_id"],
        "source_run_id": d["run_id"],
        "params": params, "metrics": metrics, "tags": tags,
        "history": collect_expected_history(m.get("history")),
        "dataset_md5": cfg.get("table_md5", ""), "dataset_name": f"{Path(cfg.get('table', '')).parent.name}/{Path(cfg.get('table', '')).name}",
        "artifacts": artifacts,
    }


def expected_17col() -> dict:
    ss = json.loads((RUN_17COL / "stage_status.json").read_text())
    m = json.loads((RUN_17COL / "results" / "metrics.json").read_text())
    cfg, split = m.get("config", {}), m.get("split", {})
    params = {k: as_param(v) for k, v in cfg.items() if as_param(v) is not None}
    params.update({f"{k}_pictures": str(v) for k, v in (split.get("counts") or {}).items()})
    params["split_table_name"] = Path(split.get("path", "")).parent.name
    params["split_table_md5"] = split.get("md5", "")
    params["split_file_md5"] = split.get("split_file_md5", "")
    if is_num(m.get("rows")):
        params["test_pictures"] = str(m["rows"])
    metrics = {}
    if is_num((m.get("primary") or {}).get("value")):
        metrics["primary"] = float(m["primary"]["value"])
    for k, v in m.items():
        if k != "rows" and is_num(v):
            metrics[k] = float(v)
    metrics.update(collect_expected_class(m.get("per_class") or {}))
    for k, v in (m.get("timing") or {}).items():
        if is_num(v):
            metrics[f"timing/{k}"] = float(v)
    tags = {
        "fmd.mirror": "true", "fmd.registry_id": "not-in-registry", "fmd.phase": "frozen",
        "fmd.axis": "17-column multilabel", "fmd.comparable": "true",
        "fmd.primary_metric": m["primary"]["name"],
    }
    results = RUN_17COL / "results"
    artifacts = {"record/stage_status.json", "results/metrics.json", "results/thresholds.json", "results/predictions.npz"}
    for name in ("run.log", "watcher.log", "watcher_status.json"):
        if (results / name).exists():
            artifacts.add(f"logs/{name}")
    return {
        "run_name": "frozen_17col_20261119",
        "source_run_id": ss["run_id"],
        "params": params, "metrics": metrics, "tags": tags,
        "history": collect_expected_history(m.get("history")),
        "dataset_md5": split.get("md5", ""), "dataset_name": f"{Path(split.get('path', '')).parent.name}/{Path(split.get('path', '')).name}",
        "artifacts": artifacts,
    }


def verify_run(client: MlflowClient, exp_id: str, exp_name: str, expected: dict, fail: Failures) -> int:
    name = expected["run_name"]
    where = f"{exp_name} / {name}"
    found = client.search_runs([exp_id], f"tags.`fmd.run_id` = '{expected['source_run_id']}'", max_results=5)
    if len(found) != 1:
        fail.items.append(f"{where}: expected 1 run with fmd.run_id {expected['source_run_id']}, found {len(found)}")
        return 0
    run = found[0]
    fail.equal(run.info.run_name, name, f"{where}: run name")
    if run.info.status != "FINISHED":
        fail.items.append(f"{where}: run status is {run.info.status}, want FINISHED")
    compare_params(fail, where, run.data.params, expected["params"])
    # train/loss is a stepped series and is checked step by step below
    compare_metrics(fail, where, {k: v for k, v in run.data.metrics.items() if k != "train/loss"}, expected["metrics"])
    for key, want in expected["tags"].items():
        fail.equal(run.data.tags.get(key), want, f"{where}: tag {key}")

    # history: one MLflow point per source epoch, same step and value
    got_hist = {int(p.step): float(p.value) for p in client.get_metric_history(run.info.run_id, "train/loss")}
    fail.equal(len(got_hist), len(expected["history"]), f"{where}: train/loss point count")
    for step, want in expected["history"].items():
        if got_hist.get(step) != want:
            fail.items.append(f"{where}: train/loss step {step} got {got_hist.get(step)!r}, want {want!r}")

    # dataset input: name, digest and context
    inputs = run.inputs.dataset_inputs
    if not inputs:
        fail.items.append(f"{where}: no dataset input recorded")
    else:
        ds = inputs[0].dataset
        fail.equal(ds.digest, expected["dataset_md5"], f"{where}: dataset digest")
        fail.equal(ds.name, expected["dataset_name"], f"{where}: dataset name")
        input_tags = getattr(inputs[0], "tags", None) or []
        context = None
        for t in input_tags:
            key = t.get("key") if isinstance(t, dict) else t.key
            value = t.get("value") if isinstance(t, dict) else t.value
            if key == "mlflow.data.context":
                context = value
        fail.equal(context, "split-table", f"{where}: dataset context")

    # artifacts: the full file list must equal the source files that exist
    got_files = set()
    for entry in client.list_artifacts(run.info.run_id):
        if entry.is_dir:
            for child in client.list_artifacts(run.info.run_id, entry.path):
                got_files.add(child.path)
        else:
            got_files.add(entry.path)
    fail.check(got_files == expected["artifacts"], f"{where}: artifacts got {sorted(got_files)}, want {sorted(expected['artifacts'])}")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify the local MLflow mirror")
    parser.add_argument("--self-test", action="store_true", help="prove that a wrong value fails the comparison")
    args = parser.parse_args()

    if args.self_test:
        fail = Failures()
        compare_metrics(fail, "self-test", {"macro_f1": 0.5}, {"macro_f1": 0.5000001})
        print("self-test:", "FAILS AS EXPECTED" if fail.items else "DID NOT CATCH THE WRONG VALUE")
        return 0 if fail.items else 1

    client = MlflowClient(tracking_uri=TRACKING_URI)
    registry = json.loads((REPO / "experiments/registry.json").read_text())
    by_file = {r.get("file"): r for r in registry["experiments"] if r.get("phase") == "frozen"}
    fail = Failures()
    checked = 0

    for exp_name, getter in (("lp10", lambda: [expected_lp10(p, by_file[p.relative_to(REPO).as_posix()]) for p in sorted(RUNS_LP10.glob("*/run.json"))]),
                              ("17col", lambda: [expected_17col()])):
        exp_id = exp_name == "lp10" and client.get_experiment_by_name(EXP_LP10).experiment_id or client.get_experiment_by_name(EXP_17COL).experiment_id
        name = EXP_LP10 if exp_name == "lp10" else EXP_17COL
        expected_runs = getter()
        for expected in expected_runs:
            checked += verify_run(client, exp_id, name, expected, fail)
        total = len(client.search_runs([exp_id], max_results=100))
        fail.equal(total, len(expected_runs), f"{name}: run count in experiment")

    # experiment-level tags
    for name, scope_contains in ((EXP_LP10, "LP10"), (EXP_17COL, "seventeen")):
        exp = client.get_experiment_by_name(name)
        tags = exp.tags if isinstance(exp.tags, dict) else {t.key: t.value for t in exp.tags}
        fail.equal(tags.get("program"), "FMD", f"{name}: experiment tag program")
        fail.equal(tags.get("phase"), "frozen", f"{name}: experiment tag phase")
        fail.check(scope_contains in (tags.get("fmd.experiment_scope") or ""), f"{name}: experiment scope tag missing")

    print(f"runs verified: {checked}")
    if fail.items:
        print(f"FAILURES ({len(fail.items)}):")
        for item in fail.items[:60]:
            print("  -", item)
        return 1
    print("all checks passed: params, metrics, tags, history, dataset digest, artifacts, experiment tags")
    return 0


if __name__ == "__main__":
    sys.exit(main())
