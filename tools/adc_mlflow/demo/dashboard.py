"""ADC-shaped console over a real MLflow server. Standard library only.

Mirrors the ADC architecture rather than faking it: this process is the console's backend,
it reads MLflow over the tracking REST API, and the page never talks to MLflow directly.

    MLFLOW_TRACKING_URI=http://127.0.0.1:5000 python dashboard.py     # then open :8080
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MLFLOW = os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000").rstrip("/")
PORT = int(os.getenv("DEMO_PORT", "8080"))
HERE = Path(__file__).parent


def _call(req: urllib.request.Request):
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.loads(r.read())


def post(path: str, payload: dict):
    req = urllib.request.Request(
        MLFLOW + path,
        json.dumps(payload).encode(),
        {"Content-Type": "application/json"},
        method="POST",
    )
    return _call(req)


def get(path: str, params: dict | None = None):
    url = MLFLOW + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    return _call(urllib.request.Request(url))


def state() -> dict:
    out = {"mlflow": MLFLOW, "ok": False, "error": None, "runs": [], "models": [], "experiments": [], "totals": {}}
    try:
        exps = [e for e in post("/api/2.0/mlflow/experiments/search", {"max_results": 50})["experiments"]
                if e.get("name") != "Default"]
        out["experiments"] = [{"id": e["experiment_id"], "name": e["name"]} for e in exps]
        out["ok"] = True

        runs = []
        if exps:
            runs = post(
                "/api/2.0/mlflow/runs/search",
                {
                    "experiment_ids": [e["experiment_id"] for e in exps],
                    "max_results": 50,
                    "order_by": ["attributes.start_time DESC"],
                },
            ).get("runs", [])

        for r in runs:
            info = r.get("info", {})
            data = r.get("data", {})
            metrics = {m["key"]: round(m["value"], 4) for m in data.get("metrics", [])}
            params = {p["key"]: p["value"] for p in data.get("params", [])}
            tags = {t["key"]: t["value"] for t in data.get("tags", [])}
            out["runs"].append(
                {
                    "run_id": info.get("run_id", ""),
                    "short": info.get("run_id", "")[:8],
                    "name": info.get("run_name") or "(unnamed)",
                    "experiment": next((e["name"] for e in out["experiments"]
                                        if e["id"] == info.get("experiment_id")), ""),
                    "status": info.get("status", ""),
                    "started": info.get("start_time", 0),
                    "program": tags.get("program", ""),
                    "family": tags.get("model_family", ""),
                    "purpose": tags.get("purpose", ""),
                    "macro_f1": metrics.get("macro_f1"),
                    "auprc": metrics.get("auprc"),
                    "kind": tags.get("metrics_kind", ""),
                    "metrics_n": len(metrics),
                    "params_n": len(params),
                }
            )

        models = []
        try:
            regs = get("/api/2.0/mlflow/registered-models/search", {"max_results": 50})
            for m in regs.get("registered_models", []):
                try:
                    vers = get("/api/2.0/mlflow/model-versions/search",
                               {"filter": f"name='{m['name']}'"}).get("model_versions", [])
                except urllib.error.HTTPError:
                    vers = []
                vers.sort(key=lambda v: int(v.get("version", 0)))
                latest = vers[-1] if vers else None
                models.append(
                    {
                        "name": m["name"],
                        "versions": len(vers),
                        "latest": latest.get("version") if latest else None,
                        "status": latest.get("status") if latest else None,
                        "source": (latest.get("source") or "").split("/")[-3:] if latest else [],
                        "updated": latest.get("last_updated_timestamp") if latest else None,
                        "version_list": [
                            {
                                "version": v.get("version"),
                                "status": v.get("status"),
                                "source": v.get("source") or "",
                                "created": v.get("creation_timestamp"),
                                "run_id": v.get("run_id") or "",
                            }
                            for v in sorted(vers, key=lambda x: int(x.get("version", 0)), reverse=True)
                        ],
                    }
                )
        except urllib.error.HTTPError:
            pass
        out["models"] = models

        out["totals"] = {
            "runs": len(out["runs"]),
            "finished": sum(1 for r in out["runs"] if r["status"] == "FINISHED"),
            "failed": sum(1 for r in out["runs"] if r["status"] == "FAILED"),
            "models": len(models),
            "versions": sum(m["versions"] for m in models),
            "experiments": len(out["experiments"]),
        }
    except Exception as exc:  # noqa: BLE001 - surface anything to the UI
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # quiet, keep the console readable
        pass

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif path == "/api/state":
            self._send(200, json.dumps(state()).encode(), "application/json")
        else:
            self._send(404, b'{"detail":"not found"}', "application/json")


if __name__ == "__main__":
    print(f"console    http://127.0.0.1:{PORT}")
    print(f"mlflow     {MLFLOW}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
