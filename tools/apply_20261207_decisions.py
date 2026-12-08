#!/usr/bin/env python3
"""Apply the 2026-12-07 registry backlog decision and close the exp3-1 tickets.

Part 1: registry.json rows -> kept / parked / dropped, per the decision doc.
Part 2: the nine exp3-1 wayfinder tickets whose work ran are marked done.

Both parts are idempotent and refuse to run against unexpected input.
Run from the repo root with the repo interpreter.
"""
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REGISTRY = REPO / "experiments" / "registry.json"
TICKETS = REPO / "docs" / "wayfinder" / "tickets"

# Kept active: nothing to change unless the row is currently parked.
KEEP = [
    "consolidated_obb",
    "consolidated_s_obb",
    "armC_p6_scale",
    "data_iou_ceiling",
    "detect_two_class_picture",
    "cascade_detector_plus_tags",
]
UNPARK = ["imgsz_1280"]  # the 2026-12-02 baseline already trains at 1280
STAY_PARKED = [
    "scale_m_obb",
    "scale_deeper_only_obb",
    "p2_small_head",
    "neck_bifpn",
    "freeze_backbone",
]
DROP = [
    "mc_bifpn", "mc_tap_points", "mc_fpn_widths", "mc_noise_floor",
    "mc_attention_port", "mc_sppf_k7", "mc_p4_conv", "mc_consolidated",
    "mc_raw_p3_tap",
    "res_input_size_native_crops", "res_crop_margin_tight",
    "res_two_stage_cascade", "res_seed_ensemble",
    "data_missing_box_noise", "aug_small_object", "model_scale_s",
    "tag_manifest_multihot", "tag_head_multilabel", "debris_family_merge",
]
DROP_REASON = (
    "Dropped 2026-12-07: pre-frozen exploration, and the detector line now runs "
    "on the frozen split. No experiment runs unless the lead asks "
    "(docs/decisions/2026-12-07-exploration-vs-frozen.md)."
)

TICKETS_TO_CLOSE = [
    "037-exp3-1-split-label-table",
    "038-exp3-1-stage-on-vm",
    "039-exp3-1-trainer-mode",
    "040-exp3-1-stage0-score",
    "041-exp3-1-train-224",
    "042-exp3-1-train-448",
    "043-exp3-1-score",
    "044-exp3-1-workbook",
    "045-exp3-1-record",
]
TICKET_NOTE = (
    "\n## Resolution (2026-12-07)\n\n"
    "Closed as stale-header cleanup. The work ran and its artifacts are on disk: "
    "`run/exp3_1_gate4_224_20261117/` and `run/exp3_1_gate4_448_20261117/` each "
    "hold `run.json`, `metrics.json`, `predictions.npz` and `thresholds.json`, "
    "with `run/exp3_1_scores_20261117/` and `run/exp3_1_stage0_20261117/` "
    "beside them. The readout is `docs/wayfinder/exp3_1_size_gate_20261116.md` "
    "and the workbooks are `reports/multilabel_production/size_gate_pilot_20261116.xlsx` "
    "and `size_gate_redo_20261116.xlsx`.\n"
)


def apply_registry():
    raw = REGISTRY.read_text(encoding="utf-8")
    reg = json.loads(raw)
    if reg.get("schema_version") != 3:
        raise SystemExit("refusing: registry schema_version is %r, expected 3" % reg.get("schema_version"))

    rows = {r.get("id"): r for r in reg["experiments"]}
    wanted = set(KEEP) | set(UNPARK) | set(STAY_PARKED) | set(DROP)
    missing = wanted - set(rows)
    if missing:
        raise SystemExit("refusing: ids not in registry: %s" % sorted(missing))
    overlap = (set(KEEP) | set(UNPARK)) & set(DROP)
    if overlap:
        raise SystemExit("refusing: ids both kept and dropped: %s" % sorted(overlap))

    changed = []
    for rid in KEEP:
        row = rows[rid]
        if row.get("status") not in ("ideated", "done"):
            raise SystemExit("refusing: %s has status %r, expected ideated" % (rid, row.get("status")))
        row.pop("drop_note", None)
    for rid in UNPARK:
        row = rows[rid]
        if row.get("status") != "parked":
            raise SystemExit("refusing: %s is %r, expected parked" % (rid, row.get("status")))
        row["status"] = "ideated"
        row["unparked"] = "2026-12-07: the 2026-12-02 frozen OOI7 baseline already trains at imgsz 1280"
        changed.append("%s parked -> ideated" % rid)
    for rid in STAY_PARKED:
        row = rows[rid]
        if row.get("status") != "parked":
            raise SystemExit("refusing: %s is %r, expected parked" % (rid, row.get("status")))
    for rid in DROP:
        row = rows[rid]
        if row.get("status") == "dropped":
            continue
        row["status"] = "dropped"
        row["drop_note"] = DROP_REASON
        changed.append("%s -> dropped" % rid)

    reg["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    tmp = REGISTRY.parent / (REGISTRY.name + ".tmp")
    tmp.write_text(json.dumps(reg, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, REGISTRY)

    back = json.loads(REGISTRY.read_text(encoding="utf-8"))
    ids = [r["id"] for r in back["experiments"]]
    assert len(ids) == 58, len(ids)
    assert all(r["phase"] == "exploration" for r in back["experiments"])
    by_id = {r["id"]: r for r in back["experiments"]}
    assert all(by_id[i]["status"] == "ideated" for i in KEEP + UNPARK)
    assert all(by_id[i]["status"] == "parked" for i in STAY_PARKED)
    assert all(by_id[i]["status"] == "dropped" for i in DROP)
    assert all("drop_note" in by_id[i] for i in DROP)
    # the 27 that were already done must be untouched
    done = [r for r in back["experiments"] if r["status"] == "done"]
    assert len(done) == 27, len(done)

    print("registry: %d kept, %d parked, %d dropped, 27 done untouched"
          % (len(KEEP) + len(UNPARK), len(STAY_PARKED), len(DROP)))
    for line in changed:
        print("   ", line)
    return back


def apply_tickets():
    closed = []
    for stem in TICKETS_TO_CLOSE:
        path = TICKETS / (stem + ".md")
        if not path.exists():
            raise SystemExit("refusing: missing ticket %s" % path)
        text = path.read_text(encoding="utf-8")
        if re.search(r"^status:\s*done\s*$", text, re.M):
            print("   %s already done" % stem)
            continue
        if not re.search(r"^status:\s*active\s*$", text, re.M):
            raise SystemExit("refusing: %s status is not active" % stem)
        new, n = re.subn(r"^status:\s*active\s*$", "status: done", text, count=1, flags=re.M)
        if n != 1:
            raise SystemExit("refusing: could not flip status on %s" % stem)
        if not new.endswith("\n"):
            new += "\n"
        new += TICKET_NOTE
        tmp = path.parent / (path.name + ".tmp")
        tmp.write_text(new, encoding="utf-8")
        os.replace(tmp, path)
        closed.append(stem)
    return closed


def main():
    print("=== registry ===")
    apply_registry()
    print("=== wayfinder tickets ===")
    closed = apply_tickets()
    print("closed %d tickets: %s" % (len(closed), ", ".join(c.split("-")[0] for c in closed)))


if __name__ == "__main__":
    main()
