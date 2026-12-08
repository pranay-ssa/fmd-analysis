#!/usr/bin/env bash
# Stage or launch Experiment 2 part 1, augmented-train arm: the multilabel CNN on
# the ten LP tags, trained on the baseline rows plus srikantht's 2,792 augmented
# copies (train side only). One changed variable against launch_lp10_training.sh:
# --table and --image-root point at the trainaug folder and the frozen root;
# every recipe argument is identical.
#
#   bash vm/drivers/launch_lp10_aug_training.sh wait   # after a 10-minute quiet window
#   bash vm/drivers/launch_lp10_aug_training.sh now    # GPU verified idle by hand
#   DRY_RUN=1 bash vm/drivers/launch_lp10_aug_training.sh now
#
# Run as pranayp, detached under tmux so it survives the SSH session:
#   sudo -u pranayp -H tmux new-session -d -s lp10aug \
#     "cd /home/pranayp/fmd-analysis && bash vm/drivers/launch_lp10_aug_training.sh now"
#
# The trainer writes metrics.json, thresholds.json, predictions.npz, final.pt and
# run.log. This launcher then writes the one run.json and closes stage_status.json.
#
# Stop a waiting watcher: touch the watcher.stop file, or kill "$(cat watcher.pid)".
set -euo pipefail
cd /home/pranayp/fmd-analysis

MODE="${1:-wait}"
case "$MODE" in
  wait|now) ;;
  *) echo "usage: $0 <wait|now>" >&2; exit 2 ;;
esac

RUN_ID="${RUN_ID:-20261127_resnet50_224_seed42_lp10augbmp}"
POS_WEIGHT="${POS_WEIGHT:-on}"
OUT="/home/pranayp/frozen_data_experiments/multilabel_lp10/runs/$RUN_ID"
TABLE="/data/FMD_Data_26082026/frozen_data_20261117/splits/frozendata_split_lp10_70_15_15_trainaug_bmp/labels_10.csv"
IMAGES="/data/FMD_Data_26082026/frozen_data_20261117"
PYTHON="/home/pranayp/fmd-analysis/.venv/bin/python"
LOG="$OUT/watcher.log"
RUN_LOG="$OUT/run.log"
STATUS="$OUT/stage_status.json"
PIDFILE="$OUT/watcher.pid"
STOPFILE="$OUT/watcher.stop"
QUIET="${QUIET_SECONDS:-600}"
CHECK="${CHECK_SECONDS:-60}"
MAX_WAIT="${MAX_WAIT_SECONDS:-43200}"

mkdir -p "$OUT"
exec 9>"$OUT/watcher.lock"
flock -n 9 || { echo "$(date -Is) another watcher holds the lock" >> "$LOG"; exit 1; }

STARTED="$(date -Is)"
START_EPOCH="$(date +%s)"
LAST_MEM=""
LAST_UTIL=""
LAST_QUIET=0
echo $$ > "$PIDFILE"

log() { echo "$(date -Is) $*" >> "$LOG"; }

write_status() {
  local status="$1" mem="${2:-}" util="${3:-}" quiet="${4:-0}" launched="${5:-}"
  local mem_json="${mem:-null}" util_json="${util:-null}" launched_json="null"
  [ -n "$launched" ] && launched_json="\"$launched\""
  cat > "$STATUS" <<EOF
{
 "experiment": "multilabel_lp10_trainaug",
 "part": "Experiment 2, part 1 augmented arm - ten LP tags, augmented train rows, no pass/fail",
 "run_id": "$RUN_ID",
 "status": "$status",
 "started_at": "$STARTED",
 "checked_at": "$(date -Is)",
 "mode": "$MODE",
 "policy": {"quiet_seconds": $QUIET, "check_seconds": $CHECK, "max_wait_seconds": $MAX_WAIT, "memory_ceiling_mib": 10000, "utilization_ceiling_pct": 20},
 "gpu": {"memory_used_mib": $mem_json, "utilization_pct": $util_json, "quiet_seconds_so_far": $quiet},
 "launched_at": $launched_json,
 "table": "$TABLE",
 "image_root": "$IMAGES",
 "columns": ["P1_MPP", "P1_ML", "P2_LOC", "P2_DC", "P1_NL", "P1_FL", "P2_LD", "P1_COC", "P2_FOV", "P1_PPM"],
 "recipe": "ResNet50, 224 px, BCEWithLogitsLoss with inverse-frequency pos_weight, SGD 1e-4 momentum 0.9 Nesterov, batch 8, 50 epochs, seed 42; train = baseline 6,446 + 2,792 augmented",
 "pid": $$,
 "pid_running": true,
 "log": "$LOG",
 "run_log": "$RUN_LOG",
 "stop": "touch $STOPFILE or kill \$(cat $PIDFILE)"
}
EOF
}

trap 'log "terminated by signal"; write_status "terminated" "$LAST_MEM" "$LAST_UTIL" "$LAST_QUIET"; "$PYTHON" vm/ops/record_run_json.py --out "$OUT" --rc 143 --cmd "launcher terminated" --started "$STARTED" --stage-status "$STATUS" || true; exit 0' INT TERM

log "watcher pid=$$ mode=$MODE host=$(hostname) started=$STARTED"
log "policy: quiet ${QUIET}s, check ${CHECK}s, max wait ${MAX_WAIT}s, mem<10000 MiB, util<20%, new PID resets"
write_status "watching"

if [ "$MODE" = "wait" ]; then
  baseline="$(nvidia-smi --query-compute-apps=pid --format=csv,noheader,nounits | tr -d ' ' | sort | tr '\n' ' ')"
  log "baseline compute pids: ${baseline:-none}"
  free_since=""
  while true; do
    now="$(date +%s)"
    if [ -f "$STOPFILE" ]; then
      log "stop file found: $STOPFILE"
      write_status "stopped" "$LAST_MEM" "$LAST_UTIL" "$LAST_QUIET"
      exit 0
    fi
    if [ "$MAX_WAIT" -gt 0 ] && [ $((now - START_EPOCH)) -ge "$MAX_WAIT" ]; then
      log "max wait ${MAX_WAIT}s reached without a quiet window"
      write_status "timed_out" "$LAST_MEM" "$LAST_UTIL" "$LAST_QUIET"
      exit 0
    fi
    line="$(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader,nounits | head -1 | tr -d ' ')"
    mem="${line%,*}"; util="${line#*,}"
    LAST_MEM="$mem"; LAST_UTIL="$util"
    pids="$(nvidia-smi --query-compute-apps=pid --format=csv,noheader,nounits | tr -d ' ' | sort)"
    new_pid=""
    for pid in $pids; do
      case " $baseline " in *" $pid "*) ;; *) new_pid="$pid" ;; esac
    done
    busy=0
    if [ "$mem" -ge 10000 ]; then busy=1; fi
    if [ "$util" -ge 20 ]; then busy=1; fi
    if [ -n "$new_pid" ]; then busy=1; fi
    if [ "$busy" -eq 0 ]; then
      if [ -z "$free_since" ]; then free_since="$now"; log "GPU quiet, quiet window starts"; fi
      waited=$((now - free_since))
      LAST_QUIET="$waited"
      log "quiet ${waited}s/${QUIET} mem=${mem}MiB util=${util}% new=none"
      write_status "watching" "$mem" "$util" "$waited"
      if [ "$waited" -ge "$QUIET" ]; then log "quiet window complete, launching"; break; fi
    else
      if [ -n "$free_since" ]; then log "busy again, quiet window reset (new=${new_pid:-none})"; fi
      free_since=""
      LAST_QUIET=0
      log "busy mem=${mem}MiB util=${util}% new=${new_pid:-none}"
      write_status "watching" "$mem" "$util" 0
    fi
    sleep "$CHECK"
  done
fi

if [ "${DRY_RUN:-0}" = "1" ]; then
  log "dry run: training not started"
  write_status "dry_run"
  exit 0
fi

LAUNCHED="$(date -Is)"
write_status "launched" "$LAST_MEM" "$LAST_UTIL" "$LAST_QUIET" "$LAUNCHED"
log "launch $LAUNCHED columns=lp10 table=$TABLE"

CMD=("$PYTHON" experiments/multilabel_ooi/train_multilabel.py
  --columns lp10
  --table "$TABLE"
  --image-root "$IMAGES"
  --out "$OUT"
  --arch resnet50
  --imgsz 224
  --batch 8
  --epochs 50
  --lr 1e-4
  --seed 42
  --pos-weight "$POS_WEIGHT"
  --expect-counts on
  --workers 8)

set +e
PYTHONUNBUFFERED=1 "${CMD[@]}" >> "$RUN_LOG" 2>&1
RC=$?
set -e
log "trainer exited rc=$RC"

"$PYTHON" vm/ops/record_run_json.py \
  --out "$OUT" --rc "$RC" --started "$STARTED" --run-id "$RUN_ID" \
  --cmd "${CMD[*]}" --stage-status "$STATUS" >> "$LOG" 2>&1 || log "record_run_json failed"
# The process is over; the stage record must not claim a live PID.
"$PYTHON" - "$STATUS" <<'PY' >> "$LOG" 2>&1 || true
import json, sys
p = sys.argv[1]
d = json.load(open(p))
d["pid_running"] = False
json.dump(d, open(p, "w"), indent=1)
PY
log "done rc=$RC"
