"""Log a dummy FM3 head to MLflow in the shape the ADC portal accepts.

What the ADC owner's walkthrough requires, and what this script therefore does:

  * tags ``adc.release.name`` and ``adc.release.digest`` naming an approved
    training set, exactly as the portal shows them (optional here, so the
    artifact shape can be tested before a training set exists);
  * the trained model written as a RUN ARTIFACT at ``model/`` containing an
    ``MLmodel`` file, not only as an MLflow 3 logged-model entity;
  * a ``model_name`` parameter on the run, so the portal's run picker can show it;
  * the run left FINISHED.

Registration is off by default: ARMOR registers the model version itself when a
reviewer accepts the run. Set ``FMD_REGISTER=1`` only for a deliberate local test.

Environment:

    MLFLOW_TRACKING_URI        tracking server (also the registry URI)
    MLFLOW_TRACKING_USERNAME   basic-auth user, never committed
    MLFLOW_TRACKING_PASSWORD   basic-auth password, never committed
    ADC_RELEASE_NAME           approved training-set name (optional)
    ADC_RELEASE_DIGEST         its 64-character SHA-256 digest (optional)
    FMD_EXPERIMENT             default FMD_Model_Development
    FMD_MODEL_NAME             default FMD_FM3_Dummy
    FMD_REGISTER               "1" to also register a version (default off)

Without the two ADC_* variables the run is a shape check: it proves the artifact,
tag and parameter layout, but it cannot be linked to a training set.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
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
DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")

EXPERIMENT = os.getenv("FMD_EXPERIMENT", "FMD_Model_Development")
MODEL_NAME = os.getenv("FMD_MODEL_NAME", "FMD_FM3_Dummy")
RELEASE_NAME = os.getenv("ADC_RELEASE_NAME", "").strip()
RELEASE_DIGEST = os.getenv("ADC_RELEASE_DIGEST", "").strip().lower()
REGISTER = os.getenv("FMD_REGISTER", "0") == "1"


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
    if bool(RELEASE_NAME) != bool(RELEASE_DIGEST):
        raise SystemExit(
            "ADC_RELEASE_NAME and ADC_RELEASE_DIGEST must be set together, or neither."
        )
    if RELEASE_DIGEST and not DIGEST_RE.match(RELEASE_DIGEST):
        raise SystemExit(
            "ADC_RELEASE_DIGEST must be 64 lowercase hex characters, got "
            f"{len(RELEASE_DIGEST)} characters instead."
        )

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

    stage = Path(tempfile.mkdtemp(prefix="fm3-dummy-"))
    model_dir = stage / "model"
    mlflow.pyfunc.save_model(
        path=str(model_dir),
        python_model=head,
        signature=signature,
        input_example=sample,
        pip_requirements=[
            f"mlflow=={mlflow.__version__}",
            "numpy",
            "pandas",
        ],
    )

    report = {
        "note": "synthetic smoke test, not a real evaluation",
        "classes": CLASSES,
        "embedding_dim": N_FEATURES,
        "seed": SEED,
        "artifact_path": "model",
        "registered_client_side": REGISTER,
    }
    report_path = stage / "fm3_dummy_report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    tags = {
        "program": "FMD",
        "model_family": "FM3",
        "purpose": "smoke-test",
        "metrics_kind": "placeholder-smoke-test",
    }
    if RELEASE_NAME:
        tags["adc.release.name"] = RELEASE_NAME
        tags["adc.release.digest"] = RELEASE_DIGEST

    params = {
        "model_name": MODEL_NAME,
        "embedding_dim": N_FEATURES,
        "n_classes": len(CLASSES),
        "head": "linear",
        "seed": SEED,
    }
    if RELEASE_NAME:
        params["dataset_release"] = RELEASE_NAME

    with mlflow.start_run(run_name="fm3-dummy-smoke") as run:
        mlflow.set_tags(tags)
        mlflow.log_params(params)
        mlflow.log_metrics({"macro_f1": 0.0, "auprc": 0.0})
        mlflow.log_artifact(str(report_path), artifact_path="reports")
        mlflow.log_artifacts(str(model_dir), artifact_path="model")

        if REGISTER:
            mlflow.register_model(f"runs:/{run.info.run_id}/model", MODEL_NAME)

    print(f"server             {uri}")
    print(f"experiment         {EXPERIMENT}")
    print(f"run_id             {run.info.run_id}")
    print(f"model artifact     runs:/{run.info.run_id}/model")
    print(f"adc.release.name   {RELEASE_NAME or '(not set: shape check only)'}")
    print(f"adc.release.digest {RELEASE_DIGEST or '(not set)'}")
    print(
        "registered         "
        + ("yes, client side" if REGISTER else "no, ARMOR registers on accept")
    )


if __name__ == "__main__":
    main()
