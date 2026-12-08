#!/usr/bin/env python3
"""Write the one run.json for a training arm, from that arm's own artifacts.

Called by a launcher after the trainer returns, never by hand. The record is the
uniform source the experiment registry is regenerated from, so it carries what
the trainer wrote (status, primary metric, per-class headline) and does not
contain a number that is not in metrics.json.

    python3 record_run_json.py --out DIR --rc 0 --cmd "..." [--started ISO]

status is:
  ok       the trainer exited 0 and metrics.json is readable
  failed   the trainer exited non-zero, or wrote no metrics.json
  crashed  the launcher itself was signalled (rc 128+n), so the trainer was cut
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

HEADLINE = [
    "macro_auprc", "macro_auroc", "macro_f1_0.5", "macro_f1_chosen",
    "macro_precision_0.5", "macro_recall_0.5",
    "macro_precision_chosen", "macro_recall_chosen",
    "exact_match_0.5", "hamming_0.5",
]


def md5_of(path: Path) -> str | None:
    return hashlib.md5(path.read_bytes()).hexdigest() if path.is_file() else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="the arm folder")
    ap.add_argument("--rc", type=int, required=True, help="trainer exit code")
    ap.add_argument("--cmd", default="", help="the command that ran")
    ap.add_argument("--started", default="", help="ISO start time, if known")
    ap.add_argument("--trainer", default="experiments/multilabel_ooi/train_multilabel.py")
    ap.add_argument("--run-id", default="")
    ap.add_argument("--stage-status", default="",
                    help="also refresh this stage_status.json, so the stage record "
                         "never still reads 'watcher armed' after the trainer ends")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    metrics_path = out / "metrics.json"
    thresholds_path = out / "thresholds.json"
    predictions_path = out / "predictions.npz"
    checkpoint_path = out / "final.pt"
    run_log = out / "run.log"

    metrics = None
    if metrics_path.is_file():
        try:
            metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            metrics = None

    if args.rc == 0 and metrics is not None:
        status = "ok"
    elif args.rc >= 128:
        status = "crashed"
    else:
        status = "failed"

    run_id = args.run_id or out.name
    record = {
        "run_id": run_id,
        "experiment": "multilabel_lp10",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "status": status,
        "started_at": args.started or None,
        "completed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "exit_code": args.rc,
        "command": args.cmd,
        "trainer": {"path": args.trainer, "md5": md5_of(Path(args.trainer))},
        "host": os.uname().nodename if hasattr(os, "uname") else None,
        "artifacts": {
            "metrics.json": str(metrics_path) if metrics_path.is_file() else None,
            "thresholds.json": str(thresholds_path) if thresholds_path.is_file() else None,
            "predictions.npz": str(predictions_path) if predictions_path.is_file() else None,
            "final.pt": str(checkpoint_path) if checkpoint_path.is_file() else None,
            "run.log": str(run_log) if run_log.is_file() else None,
            "metrics_md5": md5_of(metrics_path),
            "predictions_md5": md5_of(predictions_path),
        },
    }

    if status == "ok":
        record["columns_mode"] = metrics.get("columns_mode")
        record["split"] = metrics.get("split")
        record["config"] = metrics.get("config")
        record["metrics"] = {
            "primary": metrics.get("primary"),
            "headline": {k: metrics.get(k) for k in HEADLINE if k in metrics},
            "per_class": {
                column: {
                    "name": row.get("name"),
                    "test_pictures_actual": row.get("test_pictures_actual"),
                    "test_pictures_predicted": row.get("test_pictures_predicted"),
                    "auprc": row.get("auprc"),
                    "auroc": row.get("auroc"),
                    "precision_chosen": row.get("precision_chosen"),
                    "recall_chosen": row.get("recall_chosen"),
                    "f1_chosen": row.get("f1_chosen"),
                }
                for column, row in (metrics.get("per_class") or {}).items()
            },
            "timing": metrics.get("timing"),
        }
        record["notes"] = "Trainer exit 0; every number above is from this arm's metrics.json."
    else:
        tail = ""
        if run_log.is_file():
            with open(run_log, "rb") as fh:
                fh.seek(max(0, run_log.stat().st_size - 2000))
                tail = fh.read().decode("utf-8", "replace").strip().splitlines()[-1:] or ""
        record["notes"] = (
            f"Trainer exit {args.rc} ({status}). No usable metrics; see {run_log}. "
            + (f"Last log line: {tail[0]}" if tail else "Log empty.")
        )
        if metrics is not None:
            record["partial_metrics"] = metrics.get("primary")

    (out / "run.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    # Read it back: a truncated or unreadable record must fail here, not later.
    check = json.loads((out / "run.json").read_text(encoding="utf-8"))
    for key in ("run_id", "status", "metrics", "artifacts") if status == "ok" else ("run_id", "status"):
        if key not in check:
            raise SystemExit(f"run.json lost {key} on write")
    print(f"run.json written: {out / 'run.json'} status={status} rc={args.rc}")

    if args.stage_status:
        stage_path = Path(args.stage_status)
        stage = {}
        if stage_path.is_file():
            try:
                stage = json.loads(stage_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                stage = {}
        stage.update({
            "status": status,
            "completed_at": record["completed_at"],
            "run_id": run_id,
            "exit_code": args.rc,
            "run_json": str(out / "run.json"),
        })
        stage["result"] = (record.get("metrics", {}).get("primary") if status == "ok"
                           else {"note": record["notes"]})
        if status == "ok":
            stage["result"] = {
                "primary": record["metrics"]["primary"],
                "headline": record["metrics"]["headline"],
                "test_pictures": (metrics.get("rows") if metrics else None),
            }
        stage_path.write_text(json.dumps(stage, indent=1) + "\n", encoding="utf-8")
        print(f"stage status updated: {stage_path} status={status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
