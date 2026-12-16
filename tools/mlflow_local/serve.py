"""Start the local MLflow tracking server for the frozen-phase mirror.

    python tools/mlflow_local/serve.py [--port 5000]

Backend store: SQLite at D:/mlflow/mlflow.db (override with MLFLOW_LOCAL_STORE).
Artifact store: D:/mlflow/artifacts (override with MLFLOW_LOCAL_ARTIFACTS).
The server binds 127.0.0.1 only. Ctrl+C stops it.
"""
from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
from pathlib import Path

DEFAULT_STORE = Path(os.environ.get("MLFLOW_LOCAL_STORE", "D:/mlflow/mlflow.db"))
DEFAULT_ARTIFACTS = Path(os.environ.get("MLFLOW_LOCAL_ARTIFACTS", "D:/mlflow/artifacts"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Local MLflow tracking server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.environ.get("MLFLOW_LOCAL_PORT", "5000")))
    args = parser.parse_args()

    DEFAULT_STORE.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_ARTIFACTS.mkdir(parents=True, exist_ok=True)

    with socket.socket() as probe:
        if probe.connect_ex((args.host, args.port)) == 0:
            print(f"port {args.port} is already in use on {args.host}.")
            print(f"if the server is running, open http://{args.host}:{args.port}")
            return 1

    uri = "sqlite:///" + DEFAULT_STORE.as_posix()
    command = [
        sys.executable, "-m", "mlflow", "server",
        "--backend-store-uri", uri,
        "--default-artifact-root", str(DEFAULT_ARTIFACTS),
        "--host", args.host,
        "--port", str(args.port),
    ]
    print(f"backend store : {DEFAULT_STORE}")
    print(f"artifact root : {DEFAULT_ARTIFACTS}")
    print(f"tracking URI  : http://{args.host}:{args.port}")
    print("Ctrl+C stops the server.")
    try:
        return subprocess.call(command)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
