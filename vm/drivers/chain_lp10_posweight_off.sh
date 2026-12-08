#!/usr/bin/env bash
# Run the unweighted lp10 arm the moment the weighted one's trainer exits.
#
# The shared A100 takes one job at a time, and the standard watcher's 10,000 MiB
# ceiling is below this arm's own footprint, so it cannot tell "our run is on the
# card" from "another user's job is on the card". This chain waits on the trainer
# process itself instead of on a memory number.
#
#   sudo -u pranayp -H tmux new-session -d -s lp10_chain \
#     "cd /home/pranayp/fmd-analysis && bash vm/drivers/chain_lp10_posweight_off.sh"
set -euo pipefail
cd /home/pranayp/fmd-analysis

FIRST="/home/pranayp/frozen_data_experiments/multilabel_lp10/runs/20261126_resnet50_224_seed42"
SECOND_ID="20261126_resnet50_224_seed42_posweight_off"
SECOND="/home/pranayp/frozen_data_experiments/multilabel_lp10/runs/$SECOND_ID"
LOG="$FIRST/chain.log"
CHECK="${CHECK_SECONDS:-30}"

log() { echo "$(date -Is) $*" >> "$LOG"; }

if [ -f "$SECOND/stage_status.json" ]; then
  log "refusing: $SECOND_ID already has a stage record; a published run is never overwritten"
  exit 1
fi

log "chain started pid=$$ host=$(hostname); waiting for the weighted trainer to exit"

while pgrep -u pranayp -f "train_multilabel.py --columns lp10" >/dev/null; do
  sleep "$CHECK"
done

first_status="$(python3 - "$FIRST/stage_status.json" <<'PY' 2>/dev/null || echo unknown
import json, sys
try:
    print(json.load(open(sys.argv[1]))["status"])
except Exception:
    print("unknown")
PY
)"
log "weighted trainer gone; arm 1 stage status: $first_status"
nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader | head -1 | \
  while read -r line; do log "gpu at handover: $line"; done

if pgrep -u pranayp -f "train_multilabel.py" >/dev/null; then
  log "another trainer is still running for pranayp; not starting the second arm"
  exit 1
fi

log "starting the unweighted arm"
exec env RUN_ID="$SECOND_ID" POS_WEIGHT=off \
  bash vm/drivers/launch_lp10_training.sh now
