---
title: ADC MLflow integration
date: 2026-12-03
type: reference
status: active
where: tools/adc_mlflow/README.md
---

# ADC MLflow integration

Status (2026-12-08): **the push works.** An MLflow account exists (`armor-service`) and
the smoke test landed on their server: experiment `FMD_Model_Development` (id 80), run
`6d728589a6af40b3936bc960f7915240`, status FINISHED, tags `program:FMD`,
`model_family:FM3`, `metrics_kind:placeholder-smoke-test`, model `FMD_FM3_Dummy`
version 1 READY. The verifier loaded `models:/FMD_FM3_Dummy/1` back from their server
and predicted four classes, and the artifact `reports/fm3_dummy_report.json` is on the
run.

The endpoint is `https://mlflow.politesky-d58cb904.westus.azurecontainerapps.io`,
MLflow 3.x (`uvicorn`) behind `mlflow.server.auth`. It was dead on 3 December (TLS
completed, no HTTP answer) and came back by 8 December.

Credentials are read from `MLFLOW_TRACKING_USERNAME` and `MLFLOW_TRACKING_PASSWORD`.
They are never written into this repository:

```bash
export MLFLOW_TRACKING_URI=https://mlflow.politesky-d58cb904.westus.azurecontainerapps.io
export MLFLOW_TRACKING_USERNAME=...
export MLFLOW_TRACKING_PASSWORD=...
python log_dummy_fmd.py && python verify_dummy_fmd.py
```

The client does not fail fast on a bad or missing credential: a `search_experiments`
call hung for over three minutes instead of raising, so classify the endpoint with
`mlflow_preflight.py` first rather than waiting on it.

Open points with their side: an approved FMD training set with its name and digest
before any run can be linked, the exact meaning of their "fmd" tag, and who links,
reviews and accepts runs. The registration question is answered: not the client, the
console registers on accept (see the lineage section below).

ADC console (sandbox, in use): `https://armor-adc-sandbox.intuceo.com/`. That host is the
console (Next.js, v1.5.0-dev.6), not an MLflow tracking server. It calls
`backend.jollyfield-14c43d38.westus.azurecontainerapps.io` ("ARMOR AVP Pipeline API", 169 routes),
which reads MLflow server side. `/api/2.0/mlflow/*` returns 404 on both hosts. The real
tracking URI is returned by `GET /api/system/settings`, and the console page that shows it
(`/settings`) is restricted to the `pipeline_admin` role; by 8 December the MLflow host itself
answers directly, so the console is not needed to reach it.

## Lineage workflow, decoded 2026-12-08

The console is release-centric. A "training set" is a dataset release built from
accepted CVAT tasks (`POST /api/datasets/releases`, then `freeze`, then `approve`), and
every run is linked to one (`POST /api/datasets/releases/{name}/runs` with `run_id`).
The Lineage view (`/handoff`) then compares each linked run against the release and
flags a digest mismatch. So an unlinked run appears nowhere in the console, whatever
its tags say. The API contract is readable without a session at
`https://backend.jollyfield-14c43d38.westus.azurecontainerapps.io/api/openapi.json`.

The validated ARMOR run (`bc95fb3a...`, experiment `ARMOR-Training-Lineage-Test`) shows
the required shape:

- tags `adc.release.name` and `adc.release.digest` (64 lowercase hex), plus their own
  `purpose`, `training_type` and `environment`;
- params `model_name` and `dataset_release`;
- the model as a RUN ARTIFACT at `model/` with `MLmodel`, `conda.yaml`,
  `python_env.yaml`, `python_model.pkl`, `requirements.txt` and the input examples;
- status `FINISHED`.

Two traps this exposed in our first push:

- `mlflow.pyfunc.log_model` under MLflow 3 records a logged-model entity, not a run
  artifact, so the run showed only `reports`. The model is now saved to a directory
  and uploaded with `mlflow.log_artifacts(..., artifact_path="model")`.
- Client-side registration is wrong for this flow: ARMOR registers the version when a
  reviewer accepts the run. `FMD_REGISTER=1` is now opt-in and off by default.

`ADC_RELEASE_NAME` and `ADC_RELEASE_DIGEST` are threaded into the tags and the
`dataset_release` param when set, and the script refuses a digest that is not 64 hex
characters. Without them it produces a shape check that cannot be linked.

Runs so far: `6d728589...` (wrong shape, registered client side) and `e931b31d...`
(correct shape, no registration), both in experiment `FMD_Model_Development` (id 80).

### Why the console showed nothing, and the training-set gate

The console matches a program by an **experiment-level** tag, not a run tag. Its own
wording: "Experiments of FMD: those tagged program = FMD in MLflow. Case doesn't
matter. Untagged experiments belong to no program and don't show here." Experiment 80
had no tags, so it was invisible; `program=FMD` is now set on the experiment and both
runs appear under Experiments with a Decide action.

Training sets are still blocked. The console holds 7 FMD tasks and 41,749 images, and
0 are accepted: `PRODUCTION_20260925` (10,438 images) and `PRODUCTION_20261031` (3,247)
wait at acceptance, the other five are mid-pipeline. A draft cannot select or freeze
any task, the Save and Freeze buttons stay disabled, and the Review action returns to
the overview for an `ml_engineer` account, so acceptance is a different role's call.

Population note: the frozen store's `source_batch` column shows our dataset is exactly
`PRODUCTION-20260925` (10,435 kept) plus `PRODUCTION-20261031` (3,247) plus 147
add-backs, 13,825 pictures. So those two tasks are the ones whose acceptance would let
a training set cover our data. The 147 add-backs are in no task, and the console builds
its own split from fractions and a seed, which may differ from our stratified 70/15/15
at seed 42 (9,636 / 2,071 / 2,071).

## Files

| File | Purpose |
|---|---|
| `log_dummy_fmd.py` | Logs a dummy FM3 head in the ADC shape: `model/` artifact with `MLmodel`, `model_name` param, optional `adc.release.*` tags, no client-side registration by default |
| `verify_dummy_fmd.py` | Reads the run back and loads the model from the registry or, when nothing is registered, from `runs:/<id>/model` |
| `mlflow_preflight.py` | Classifies any candidate tracking URI in one command, standard library only |

## Check the URI before writing or running anything

```bash
python mlflow_preflight.py <candidate-uri> --experiment FMD_Model_Development --tag program:FMD
```

Exit code 0 means the URL answered as a tracking server. The verdict line is one of:

| Verdict | Meaning |
|---|---|
| `tracking server, reachable and authorizing this client` | usable now, run the logger |
| `tracking server, auth required` | add `MLFLOW_TRACKING_TOKEN` or username/password |
| `NOT a tracking server` | it is a console or frontend; ask for the MLflow URI itself |
| `front door is up but nothing behind it is answering` | dead replica, not an auth problem |
| `unreachable` | name does not resolve, or the port is closed |

Verified against four targets: a live local server (200, experiment found, 2 tagged runs), the sandbox
console (404 on the MLflow path), and the dead politesky host (TLS completes, no HTTP response).


The model is a deterministic linear head over a 64-dim embedding. It is a stand-in for the real FM3
classifier, not an evaluation. Metrics are zeros and are tagged `metrics_kind:placeholder-smoke-test`.

## Demo console

`demo/start.py` runs a real MLflow server and an ADC-shaped console against it, one command:

```bash
python demo/start.py                 # console on :8080, mlflow on :5000
MLFLOW_TRACKING_URI=http://127.0.0.1:5000 python log_dummy_fmd.py
```

The page polls `/api/state` every three seconds, and that endpoint reads MLflow server side, so the
demo has the same shape as ADC: console, then backend, then MLflow. Nothing is mocked and no real
deployment is touched. Data lives in `demo/mlflow.db` and `demo/mlartifacts`.

## Client and server versions must match

MLflow 3 logs models as logged-model entities through `/api/2.0/mlflow/logged-models`, which MLflow 2
does not serve. A 3.x client against a 2.x server passes every tracking call and then fails at
`log_model` with a 404, after it has already written the run, params and metrics, leaving a FAILED run
in the experiment. Pin the client to the server's major: `mlflow>=2.20,<3` for 2.x.

Tell the generation from the `Server` response header: `uvicorn` means 3.x, `mlflow` means 2.x.
`/api/2.0/mlflow/versions` is 404 on both, so it is not a version probe; `preflight.py` prints the
generation instead.

## Running it

Local test server (what was used to validate this):

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe mlflow
.venv/Scripts/mlflow.exe server --backend-store-uri sqlite:///mlflow.db \
    --default-artifact-root ./mlartifacts --host 127.0.0.1 --port 5000
export MLFLOW_TRACKING_URI=http://127.0.0.1:5000
.venv/Scripts/python.exe log_dummy_fmd.py
.venv/Scripts/python.exe verify_dummy_fmd.py
```

Against ADC, only the environment changes:

```bash
export MLFLOW_TRACKING_URI=https://mlflow.politesky-d58cb904.westus.azurecontainerapps.io
export MLFLOW_TRACKING_TOKEN=<bearer token>   # only if their front door enforces auth
python log_dummy_fmd.py
```

The script already does what Swetha asked for: tracking URI and registry URI set to the same URL,
experiment `FMD_Model_Development`, tag `program:FMD`. Model name and experiment name are env
overrides (`FMD_MODEL_NAME`, `FMD_EXPERIMENT`) so the FMD and FM3 work can share the script.

## What the call chain actually does

- **Experiment**: a named namespace for runs. Created on first use.
- **Run**: one execution record. Holds params (inputs), metrics (numbers over time), tags (labels)
  and references to artifacts.
- **Artifact store**: where the model files and reports physically live. The tracking database holds
  only metadata and URIs, so a run can exist while its artifacts fail to upload.
- **Logged model**: the serialized model plus the `MLmodel` descriptor, signature and environment.
  MLflow 3 returns a `models:/m-<id>` URI for it.
- **Model registry**: named, versioned pointers to logged models (`FMD_FM3_Dummy` v1, v2, ...).
  That is what `models:/<name>/<version>` resolves against.
- **model_uri**: an address, not a credential. `runs:/<run_id>/model`, `models:/m-<id>` and
  `models:/<name>/<version>` are three ways to name the same artifact, all resolved server side.

## Auth: can we push without login or membership?

Short answer: no. `model_uri` cannot substitute for credentials. It is resolved by the tracking
server, so the HTTP request has to be authorized before the server ever looks at the URI. The URL
redirecting to "ARMOR MLflow" in a browser means the container app sits behind Microsoft Entra ID,
so unauthenticated requests fail at the front door, not in MLflow.

What the client can do instead of a browser login, verified in mlflow 3.18.0
(`mlflow/environment_variables.py` defines both):

1. **Bearer token**, when the app uses Entra Easy Auth. Get one non-interactively:
   `az account get-access-token --resource <app-client-id> --query accessToken -o tsv`
   then `export MLFLOW_TRACKING_TOKEN=...`. Needs our tenant identity to be permitted on the app.
   Expires hourly, fine for a script, not for a multi-hour job.
2. **Service principal**, same token but with client credentials and no interactive sign-in. Needs
   an app registration plus an assignment or role grant from Intuceo. This is the durable option.
3. **MLflow native basic auth**, if the deployment enabled `mlflow.server.auth`:
   `MLFLOW_TRACKING_USERNAME` plus `MLFLOW_TRACKING_PASSWORD`, account created by their admin.
   This is the "membership" reading of the question.

Two other gates can block a push even with valid credentials:

- **Network**: if the container app has a private endpoint or IP allowlist, our egress must be
  allowed. Check this before spending time on tokens.
- **Artifact storage**: if the artifact root is Azure Blob, the server usually brokers uploads. If
  clients are expected to write to the storage account directly, we need storage credentials too.

## Questions for Intuceo

1. Which auth mechanism does the app enforce: Entra Easy Auth, MLflow basic auth, or none?
2. If Entra: what is the app client id (token audience), and does our identity need an assignment?
3. If a service principal is preferred, create one and grant it access to the app.
4. Is there an IP allowlist or private endpoint on the container app?
5. What artifact root is configured, and does the client need storage credentials?
