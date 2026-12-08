"""One-line status for the running detector baseline.

Exit codes: 0 still training, 3 finished (run.json status is ok/crashed/failed).
"""
import csv
import datetime
import json
import subprocess
import sys
from pathlib import Path

RUN = Path("/home/pranayp/frozen_data_experiments/detector_ooi7/yolo26n_frozen_ooi7_baseline")
RESULTS = RUN / "results.csv"
RUN_JSON = RUN / "run.json"
TOTAL = 100


def gpu():
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=10).stdout.strip()
        return out.replace(", ", "/").replace(" MiB", "M")
    except Exception:
        return "gpu?"


try:
    status = json.loads(RUN_JSON.read_text()).get("status", "unknown")
except Exception:
    status = "missing"

if status in ("ok", "crashed", "failed"):
    metrics = {}
    try:
        metrics = json.loads(RUN_JSON.read_text()).get("metrics", {})
    except Exception:
        pass
    line = "DONE {0}".format(status)
    if metrics:
        line += " | mAP50 {0} | mAP50-95 {1} | P {2} | R {3}".format(
            metrics.get("mAP50"), metrics.get("mAP50-95"),
            metrics.get("precision"), metrics.get("recall"))
    print("{0} | {1} | {2}".format(datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%SZ"),
                                   line, gpu()))
    sys.exit(3)

try:
    rows = list(csv.DictReader(RESULTS.open()))
except Exception:
    print("{0} | waiting for results.csv | {1}".format(
        datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%SZ"), gpu()))
    sys.exit(0)

if not rows:
    print("{0} | epoch 0/{1} | {2}".format(
        datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%SZ"), TOTAL, gpu()))
    sys.exit(0)

best = max(rows, key=lambda r: float(r["metrics/mAP50-95(B)"]))
last = rows[-1]
done = int(float(last["epoch"]))
elapsed = float(last["time"])
per_epoch = elapsed / done if done else 0
remaining = max(0.0, (TOTAL - done) * per_epoch)
eta = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=remaining)
print("{0} | ep {1}/{2} | mAP50-95 {3} (best {4} @ep{5}) | mAP50 {6} | "
      "{7:.0f}s/ep | ETA {8} | {9}".format(
          datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%SZ"),
          done, TOTAL,
          last["metrics/mAP50-95(B)"], best["metrics/mAP50-95(B)"], best["epoch"],
          last["metrics/mAP50(B)"],
          per_epoch, eta.strftime("%H:%MZ"), gpu()))
sys.exit(0)
