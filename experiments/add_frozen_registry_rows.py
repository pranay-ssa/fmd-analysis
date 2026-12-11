"""Add the five frozen LP10 runs to experiments/registry.json as phase=frozen rows.

Source of every number: each run's own run.json (the uniform run record). Idempotent: a
row whose id already exists is skipped. The OOI7 detector baseline is not added here
because its run record is on the VM, not in the repository.

Run: env -u PYTHONPATH .venv/Scripts/python.exe experiments/add_frozen_registry_rows.py
"""
import datetime
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "experiments/registry.json"
RUNS = ROOT / "experiments/frozen_data_experiments/multilabel_lp10/runs"

SPEC = [
    ("20261126_resnet50_224_seed42", "frozen_lp10_baseline", "baseline",
     "LP10 multi-label, frozen split, ResNet50 224 seed 42, baseline with positive weighting"),
    ("20261126_resnet50_224_seed42_posweight_off", "frozen_lp10_posweight_off", "control",
     "Same run with positive weighting off (weighting control)"),
    ("20261127_resnet50_224_seed42_lp10aug", "frozen_lp10_aug_20261127", "augmented",
     "First augmented arm (27 November); discarded for comparison, kept as evidence"),
    ("20261127_resnet50_224_seed42_lp10augbmp", "frozen_lp10_augbmp_20261127", "augmented",
     "BMP augmented arm (27 November); discarded for comparison, kept as evidence"),
    ("20261204_resnet50_224_seed42_lp10aug2", "frozen_lp10_aug2_20261204", "augmented",
     "Augmented arm of record (4 December)"),
]


def main():
    reg = json.loads(REG.read_text(encoding="utf-8"))
    have = {r["id"] for r in reg["experiments"]}
    added = []
    for run_id, row_id, axis, summary in SPEC:
        if row_id in have:
            print(f"skip existing {row_id}")
            continue
        run = json.loads((RUNS / run_id / "run.json").read_text(encoding="utf-8"))
        m = run["metrics"]
        timing = m.get("timing", {})
        reg["experiments"].append({
            "id": row_id,
            "phase": "frozen",
            "file": f"experiments/frozen_data_experiments/multilabel_lp10/runs/{run_id}/run.json",
            "summary": summary,
            "axis": axis,
            "status": run["status"],
            "results": {
                "primary": m["primary"],
                "headline": m["headline"],
                "timing": {"seconds_total": timing.get("seconds_total"),
                           "inference_ms_per_image": timing.get("inference_ms_per_image")},
            },
            "results_source": f"experiments/frozen_data_experiments/multilabel_lp10/runs/{run_id}/run.json",
            "model_family": "ResNet50",
            "data_arena": "frozen_70_15_15_20261124",
            "note": run.get("notes", ""),
        })
        added.append(row_id)

    reg["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    frozen = sum(1 for r in reg["experiments"] if r.get("phase") == "frozen")
    reg["data_phase"]["frozen"]["rows_here"] = frozen
    reg["data_phase"]["frozen"]["note"] = (
        "Five frozen LP10 runs are rows here: baseline, the weighting control, the two "
        "27 November augmented arms (discarded for comparison, kept as evidence) and the "
        "4 December arm of record. The OOI7 detector baseline is recorded in its experiment "
        "folder; its row waits on the run record from the VM.")
    REG.write_text(json.dumps(reg, indent=1) + "\n", encoding="utf-8")
    print(f"added {added}; rows {len(reg['experiments'])}; frozen rows {frozen}")


if __name__ == "__main__":
    main()
