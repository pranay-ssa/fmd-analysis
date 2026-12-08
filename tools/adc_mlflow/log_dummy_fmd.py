"""Log a dummy FM3 head to MLflow.

Same script hits the local test server today and the ADC console when it is back.
Everything that differs between the two lives in environment variables:

    MLFLOW_TRACKING_URI   tracking server (also used as registry server)
    MLFLOW_TRACKING_TOKEN bearer token, only needed if the server requires auth
    FMD_EXPERIMENT        experiment name, default FMD_Model_Development
    FMD_MODEL_NAME        registered model name, default FMD_FM3_Dummy

The model is a deterministic linear head over a 64-dim embedding. It stands in
for the real FM3 classifier so the plumbing (run, params, metrics, artifacts,
signature, registry entry) can be proven before the endpoint is reachable.
No real evaluation happens here: metrics are zeros tagged as placeholders.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import mlflow
import mlflow.pyfunc
import numpy as np
import pandas as pd
from mlflow.models import infer_signature

CLASSES = ["FM1", "FM2", "FM3", "FM4"]
N_FEATURES = 64
SEED = 7
DEFAULT_URI = "http://127.0.0.1:5000"

EXPERIMENT = os.getenv("FMD_EXPERIMENT", "FMD_Model_Development")
MODEL_NAME = os.getenv("FMD_MODEL_NAME", "FMD_FM3_Dummy")


class FM3DummyHead(mlflow.pyfunc.PythonModel):
    """Linear head over an embedding. Deterministic for a given seed."""

    def __init__(self, weights, bias, classes):
        self.weights = np.asarray(weights, dtype=float)
        self.bias = np.asarray(bias, dtype=float)
        self.classes = list(classes)

    def predict(
        self, context, model_input: pd.DataFrame, params: dict | None = None
    ) -> pd.DataFrame:
        x = model_input.to_numpy(dtype=float)
        logits = x @ self.weights + self.bias
        logits = logits - logits.max(axis=1, keepdims=True)
        p = np.exp(logits)
        p = p / p.sum(axis=1, keepdims=True)

        out = pd.DataFrame(p, columns=[f"p_{c}" for c in self.classes])
        out.insert(0, "predicted_class", [self.classes[i] for i in p.argmax(axis=1)])
        out.insert(1, "confidence", p.max(axis=1))
        return out


def main() -> None:
    uri = os.getenv("MLFLOW_TRACKING_URI", DEFAULT_URI)
    mlflow.set_tracking_uri(uri)
    mlflow.set_registry_uri(uri)
    mlflow.set_experiment(EXPERIMENT)

    rng = np.random.default_rng(SEED)
    weights = rng.normal(0.0, 0.1, size=(N_FEATURES, len(CLASSES)))
    bias = np.zeros(len(CLASSES))
    head = FM3DummyHead(weights, bias, CLASSES)

    columns = [f"e{i}" for i in range(N_FEATURES)]
    sample = pd.DataFrame(rng.normal(size=(5, N_FEATURES)), columns=columns)
    signature = infer_signature(sample, head.predict(None, sample))

    report = {
        "note": "synthetic smoke test, not a real evaluation",
        "classes": CLASSES,
        "embedding_dim": N_FEATURES,
        "seed": SEED,
    }
    out_dir = Path("out")
    out_dir.mkdir(exist_ok=True)
    report_path = out_dir / "fm3_dummy_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    with mlflow.start_run(run_name="fm3-dummy-smoke") as run:
        mlflow.set_tags(
            {
                "program": "FMD",
                "model_family": "FM3",
                "purpose": "smoke-test",
                "metrics_kind": "placeholder-smoke-test",
            }
        )
        mlflow.log_params(
            {
                "embedding_dim": N_FEATURES,
                "n_classes": len(CLASSES),
                "head": "linear",
                "seed": SEED,
            }
        )
        mlflow.log_metrics({"macro_f1": 0.0, "auprc": 0.0})
        mlflow.log_artifact(str(report_path), artifact_path="reports")

        kwargs = {
            "python_model": head,
            "signature": signature,
            "input_example": sample,
            "registered_model_name": MODEL_NAME,
            "pip_requirements": [
                f"mlflow=={mlflow.__version__}",
                "numpy",
                "pandas",
            ],
        }
        if int(mlflow.__version__.split(".")[0]) >= 3:
            kwargs["name"] = "model"
        else:
            kwargs["artifact_path"] = "model"

        info = mlflow.pyfunc.log_model(**kwargs)

    print(f"server           {uri}")
    print(f"experiment       {EXPERIMENT}")
    print(f"run_id           {run.info.run_id}")
    print(f"model_uri        {info.model_uri}")
    print(f"registered as    {MODEL_NAME} version {info.registered_model_version}")


if __name__ == "__main__":
    main()
