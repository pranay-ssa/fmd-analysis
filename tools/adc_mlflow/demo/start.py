"""Start the demo: MLflow tracking server plus the ADC-shaped console, one command.

    python demo/start.py            # from tools/adc_mlflow
    python start.py                 # from the demo folder

Stops both processes on Ctrl+C. Data lives in demo/mlflow.db and demo/mlartifacts, so a
demo run is self-contained and does not touch any real deployment.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

HERE = Path(__file__).parent
MLFLOW_PORT = int(os.getenv("MLFLOW_PORT", "5000"))
CONSOLE_PORT = int(os.getenv("DEMO_PORT", "8080"))
MLFLOW_URI = f"http://127.0.0.1:{MLFLOW_PORT}"


def wait_for(url: str, seconds: int = 60) -> bool:
    for _ in range(seconds * 2):
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except Exception:  # noqa: BLE001 - any failure means not ready yet
            time.sleep(0.5)
    return False


def main() -> int:
    print(f"starting MLflow on {MLFLOW_PORT} ...")
    server = subprocess.Popen(
        [
            sys.executable, "-m", "mlflow", "server",
            "--backend-store-uri", "sqlite:///mlflow.db",
            "--default-artifact-root", "./mlartifacts",
            "--host", "127.0.0.1",
            "--port", str(MLFLOW_PORT),
        ],
        cwd=HERE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if not wait_for(MLFLOW_URI + "/health"):
        server.terminate()
        print("MLflow did not come up. Is it installed in this environment?")
        return 1

    print(f"starting console on {CONSOLE_PORT} ...")
    env = dict(os.environ, MLFLOW_TRACKING_URI=MLFLOW_URI, DEMO_PORT=str(CONSOLE_PORT))
    console = subprocess.Popen([sys.executable, "dashboard.py"], cwd=HERE, env=env)
    if not wait_for(f"http://127.0.0.1:{CONSOLE_PORT}/api/state"):
        console.terminate()
        server.terminate()
        print("console did not come up.")
        return 1

    print()
    print(f"  console   http://127.0.0.1:{CONSOLE_PORT}")
    print(f"  mlflow    {MLFLOW_URI}")
    print()
    print("  now log a run, in another terminal, from tools/adc_mlflow:")
    print(f"    MLFLOW_TRACKING_URI={MLFLOW_URI} python log_dummy_fmd.py")
    print()
    try:
        webbrowser.open(f"http://127.0.0.1:{CONSOLE_PORT}")
        console.wait()
    except KeyboardInterrupt:
        print("\nstopping.")
    finally:
        for p in (console, server):
            if p.poll() is None:
                p.terminate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
