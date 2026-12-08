"""Read the dummy FM3 model back from the registry and predict with it.

Proves the round trip: what the reviewer sees in the UI is what the client can
load by model URI. Run against the same server that log_dummy_fmd.py wrote to.

    MLFLOW_TRACKING_URI=http://127.0.0.1:5000 python verify_dummy_fmd.py
"""

from __future__ import annotations

import os

import mlflow
import mlflow.pyfunc
import numpy as np
import pandas as pd

DEFAULT_URI = "http://127.0.0.1:5000"
MODEL_NAME = os.getenv("FMD_MODEL_NAME", "FMD_FM3_Dummy")
EXPERIMENT = os.getenv("FMD_EXPERIMENT", "FMD_Model_Development")
N_FEATURES = 64


def main() -> None:
    uri = os.getenv("MLFLOW_TRACKING_URI", DEFAULT_URI)
    mlflow.set_tracking_uri(uri)
    mlflow.set_registry_uri(uri)

    client = mlflow.MlflowClient()
    experiment = client.get_experiment_by_name(EXPERIMENT)
    if experiment is None:
        raise SystemExit(f"experiment not found: {EXPERIMENT}")

    runs = client.search_runs(
        experiment_ids=[experiment.experiment_id],
        order_by=["attributes.start_time DESC"],
        max_results=5,
    )
    print(f"experiment {EXPERIMENT} id={experiment.experiment_id} runs_found={len(runs)}")
    for r in runs:
        print(
            f"  run {r.info.run_id[:8]} status={r.info.status} "
            f"program={r.data.tags.get('program')} family={r.data.tags.get('model_family')}"
        )
    if not runs:
        raise SystemExit(f"no runs in experiment {EXPERIMENT}")

    versions = client.search_model_versions(f"name='{MODEL_NAME}'")
    if versions:
        latest = max(versions, key=lambda v: int(v.version))
        model_uri = f"models:/{MODEL_NAME}/{latest.version}"
        print(f"registry    {MODEL_NAME} has {len(versions)} version(s), latest={latest.version}")
    else:
        latest_run = runs[0].info.run_id
        model_uri = f"runs:/{latest_run}/model"
        print(f"registry    no versions for {MODEL_NAME}; loading the run artifact instead")

    model = mlflow.pyfunc.load_model(model_uri)
    rng = np.random.default_rng(11)
    sample = pd.DataFrame(
        rng.normal(size=(3, N_FEATURES)), columns=[f"e{i}" for i in range(N_FEATURES)]
    )
    preds = model.predict(sample)
    print(f"loaded      {model_uri}")
    print(preds.to_string(index=False))


if __name__ == "__main__":
    main()
