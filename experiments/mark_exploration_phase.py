#!/usr/bin/env python3
"""Mark every pre-frozen experiment as exploration in experiments/registry.json.

Decision, 2026-12-07: work done before the frozen dataset was received
(2026-11-17) is exploration. Its numbers do not carry into the frozen data, so
the registry has to show which phase a row belongs to before anyone quotes it.

schema_version 2 -> 3. Idempotent guard: refuses to run if the version is not 2.

Run from the repo root with the repo interpreter:
    .venv/Scripts/python.exe experiments/mark_exploration_phase.py
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REGISTRY = REPO / "experiments" / "registry.json"

FROM_SCHEMA = 2
TO_SCHEMA = 3
PHASE = "exploration"

DATA_PHASE = {
    "cutoff": "2026-11-17",
    "frozen_dataset": (
        "frozen_data_20261117, consolidated 2026-11-17; "
        "frozen splits frozen_70_15_15_20261124_*"
    ),
    "exploration": {
        "applies_to": "every row under experiments and every entry under pending_reruns",
        "meaning": (
            "Run or ideated before the cutoff, on pre-frozen splits (crop 346/88, "
            "10-class AABB, line splits, the exp3 pilot splits). Exploration "
            "established the methods, the arenas and the pitfalls."
        ),
        "limit": (
            "Its numbers do not carry into the frozen data. A delta measured on an "
            "exploration row is never quoted against a frozen-data run, and an "
            "exploration verdict is not a result on the frozen set."
        ),
    },
    "frozen": {
        "applies_to": (
            "rows trained or scored on frozen_data_20261117 or on a "
            "frozen_70_15_15_* split"
        ),
        "rows_here": 0,
        "note": (
            "The frozen runs so far (three LP10 arms, the aug2 arm, the OOI7 "
            "detector baseline) are recorded in their own experiment folders, "
            "not yet as rows here."
        ),
    },
    "run_gate": "A new experiment is run only when the lead asks for it.",
}

COMPARABILITY_ADDENDUM = (
    " All rows in this registry are pre-frozen exploration (see data_phase): their "
    "deltas are never quoted against a frozen-data run."
)


def tag_row(row):
    """Put phase directly after id so the phase is visible without scrolling."""
    if not isinstance(row, dict):
        return
    if row.get("phase") == PHASE:
        return
    rebuilt = {}
    inserted = False
    for key, value in row.items():
        if key == "phase":
            continue
        rebuilt[key] = value
        if key == "id":
            rebuilt["phase"] = PHASE
            inserted = True
    if not inserted:
        rebuilt = dict(rebuilt)
        rebuilt = {"phase": PHASE, **rebuilt}
    row.clear()
    row.update(rebuilt)


def main():
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))

    found = reg.get("schema_version")
    if found == TO_SCHEMA:
        raise SystemExit("already applied: schema_version is %d" % TO_SCHEMA)
    if found != FROM_SCHEMA:
        raise SystemExit("refusing: schema_version is %r, expected %d" % (found, FROM_SCHEMA))

    experiments = reg.get("experiments")
    if not isinstance(experiments, list) or not experiments:
        raise SystemExit("refusing: experiments is not a non-empty list")

    results_before = [row.get("results") for row in experiments]
    ids_before = [row.get("id") for row in experiments]

    reg["schema_version"] = TO_SCHEMA
    reg["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # data_phase sits third, right after updated, so a reader meets it immediately.
    out = {}
    for key, value in reg.items():
        if key == "data_phase":
            continue
        out[key] = value
        if key == "updated":
            out["data_phase"] = DATA_PHASE
    reg = out

    for row in experiments:
        tag_row(row)

    reruns = reg.get("pending_reruns") or []
    for entry in reruns:
        if isinstance(entry, dict) and entry.get("phase") != PHASE:
            entry["phase"] = PHASE

    note = reg.get("comparability_note") or ""
    if "pre-frozen exploration" not in note:
        reg["comparability_note"] = note + COMPARABILITY_ADDENDUM

    tmp = REGISTRY.parent / (REGISTRY.name + ".tmp")
    tmp.write_text(json.dumps(reg, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, REGISTRY)

    # Read back and prove nothing but the phase moved.
    back = json.loads(REGISTRY.read_text(encoding="utf-8"))
    rows = back["experiments"]
    assert back["schema_version"] == TO_SCHEMA, back["schema_version"]
    assert len(rows) == len(experiments), (len(rows), len(experiments))
    assert [r.get("id") for r in rows] == ids_before, "row order or ids changed"
    assert [r.get("results") for r in rows] == results_before, "results changed"
    assert all(r.get("phase") == PHASE for r in rows), "a row is untagged"
    assert all(e.get("phase") == PHASE for e in back["pending_reruns"]), "a rerun is untagged"
    assert back["data_phase"]["frozen"]["rows_here"] == 0
    assert "data_phase" in back["comparability_note"]

    print("schema_version   %d -> %d" % (FROM_SCHEMA, TO_SCHEMA))
    print("updated          %s" % back["updated"])
    print("rows             %d, all phase=%s" % (len(rows), PHASE))
    print("pending_reruns   %d, all phase=%s" % (len(back["pending_reruns"]), PHASE))
    print("data_phase keys  %s" % list(back["data_phase"]))
    print("first row        %s" % {k: rows[0][k] for k in list(rows[0])[:4]})
    print("results intact   yes (%d rows compared)" % len(rows))


if __name__ == "__main__":
    main()
