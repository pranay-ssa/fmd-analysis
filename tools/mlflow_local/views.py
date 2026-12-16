"""Write the saved run-table views for the local MLflow mirror.

MLflow 3.18 stores a saved run-table view as an experiment tag named
`mlflow.sharedViewState.<id>` whose value holds a deflated, base64 JSON state. This script
builds those states so a rebuilt store gets the same views, and sets the experiment
description (tag `mlflow.note.content`).

    python tools/mlflow_local/views.py

Views written:
  fmd/frozen/lp10
    Ten-tag results (comparable)   filter comparable=true, columns macro_auprc, macro_auroc,
                                   macro_f1_0.5, macro_f1_chosen, fmd.comparable; sort macro_auprc desc
    All lp10 arms                  no filter, columns include fmd.comparable, fmd.registry_id;
                                   sort macro_auprc desc
  fmd/frozen/17col
    17-column results              columns macro_auprc, macro_f1_0.5, macro_f1_chosen; sort macro_auprc desc

The view state schema is the one the MLflow UI itself writes. If a future MLflow version
changes it, the views are cosmetic and can be re-saved from the UI.
"""
from __future__ import annotations

import base64
import json
import os
import sys
import time
import zlib

from mlflow import MlflowClient

TRACKING_URI = os.environ.get("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")

BASE_STATE = {
    "searchFilter": "",
    "orderByKey": "attributes.start_time",
    "orderByAsc": False,
    "startTime": "ALL",
    "lifecycleFilter": "Active",
    "datasetsFilter": [],
    "modelVersionFilter": "All Runs",
    "selectedColumns": [],
    "columnOrder": [],
    "columnWidths": {},
    "runsHiddenMode": "FIRST_10_RUNS",
    "viewMaximized": False,
    "runListHidden": False,
    "isAccordionReordered": False,
    "useGroupedValuesInCharts": True,
    "hideEmptyCharts": True,
    "groupBy": None,
    "groupsExpanded": {},
    "globalLineChartConfig": {"xAxisKey": "step", "lineSmoothness": 0, "selectedXAxisMetricKey": ""},
}

LP10_DESCRIPTION = (
    "Frozen-phase LP10 experiments: ResNet50 224 seed 42, ten lens-presentation tags, "
    "frozen 70/15/15 splits. 8 runs; the two Clear arms (eleven outputs) are tagged "
    "fmd.comparable=false. Source of truth: experiments/registry.json."
)
COL17_DESCRIPTION = (
    "Frozen-phase 17-column experiment: ResNet50 224 seed 42, ten lens-presentation tags and "
    "seven object classes, 19 November split. 1 run; not comparable with fmd/frozen/lp10. "
    "Source of truth: stage_status.json and results/metrics.json in the run folder."
)


def encode_state(state: dict) -> str:
    raw = json.dumps(state, separators=(",", ":")).encode()
    return "deflate;" + base64.b64encode(zlib.compress(raw)).decode()


def make_view(name: str, search_filter: str, order_key: str, columns: list[str]) -> dict:
    state = dict(BASE_STATE)
    state.update(
        {
            "searchFilter": search_filter,
            "orderByKey": order_key,
            "orderByAsc": False,
            "selectedColumns": columns,
        }
    )
    now = int(time.time() * 1000)
    return {"name": name, "createdAt": now, "updatedAt": now, "state": encode_state(state)}


VIEWS = {
    "fmd/frozen/lp10": (
        LP10_DESCRIPTION,
        {
            "fmd-view-lp10-ten-tag": make_view(
                "Ten-tag results (comparable)",
                "tags.fmd.comparable = 'true'",
                "metrics.`macro_auprc`",
                ["metrics.`macro_auprc`", "metrics.`macro_auroc`", "metrics.`macro_f1_0.5`",
                 "metrics.`macro_f1_chosen`", "tags.`fmd.comparable`"],
            ),
            "fmd-view-lp10-all": make_view(
                "All lp10 arms (Clear flagged)",
                "",
                "metrics.`macro_auprc`",
                ["metrics.`macro_auprc`", "metrics.`macro_auroc`", "metrics.`macro_f1_0.5`",
                 "tags.`fmd.comparable`", "tags.`fmd.registry_id`"],
            ),
        },
    ),
    "fmd/frozen/17col": (
        COL17_DESCRIPTION,
        {
            "fmd-view-17col-results": make_view(
                "17-column results",
                "",
                "metrics.`macro_auprc`",
                ["metrics.`macro_auprc`", "metrics.`macro_f1_0.5`", "metrics.`macro_f1_chosen`"],
            ),
        },
    ),
}


def main() -> int:
    client = MlflowClient(tracking_uri=TRACKING_URI)
    for exp_name, (description, views) in VIEWS.items():
        exp = client.get_experiment_by_name(exp_name)
        if exp is None:
            print(f"missing experiment {exp_name}; run backfill.py first")
            return 1
        client.set_experiment_tag(exp.experiment_id, "mlflow.note.content", description)
        for view_id, view in views.items():
            client.set_experiment_tag(exp.experiment_id, f"mlflow.sharedViewState.{view_id}", json.dumps(view))
            print(f"{exp_name}: view '{view['name']}' written ({view_id})")
        print(f"{exp_name}: description set")
    return 0


if __name__ == "__main__":
    sys.exit(main())
