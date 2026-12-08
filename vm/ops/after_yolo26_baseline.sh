#!/bin/bash
# Wait for the baseline run to finish, then measure per-image inference on its best.pt.
# Launched under tmux so it survives the SSH session. Bounded to 6 hours of waiting.
set -u
ROOT=/home/pranayp/frozen_data_experiments/detector_ooi7
RUN="$ROOT/yolo26n_frozen_ooi7_baseline"
PY=/usr/bin/python3.12
LOG="$ROOT/after_run.log"

echo "armed $(date -u +%FT%TZ) waiting for $RUN/run.json" >> "$LOG"

for i in $(seq 1 720); do
  status=$("$PY" - "$RUN/run.json" <<'EOF' 2>/dev/null || echo missing
import json, sys
print(json.load(open(sys.argv[1])).get("status", "unknown"))
EOF
)
  if [ "$status" = "ok" ]; then
    echo "run ok at $(date -u +%FT%TZ), measuring inference" >> "$LOG"
    "$PY" -u "$ROOT/measure_inference_per_image.py" \
      --ckpt "$RUN/weights/best.pt" \
      --out "$RUN/inference_per_image.json" >> "$LOG" 2>&1
    echo "measurement exit=$? at $(date -u +%FT%TZ)" >> "$LOG"
    exit 0
  fi
  if [ "$status" = "crashed" ] || [ "$status" = "failed" ]; then
    echo "run status $status at $(date -u +%FT%TZ); measurement skipped, traceback in $RUN/traceback.txt" >> "$LOG"
    exit 1
  fi
  sleep 30
done

echo "gave up after 6h at $(date -u +%FT%TZ), last status $status" >> "$LOG"
exit 2
