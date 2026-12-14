#!/usr/bin/env bash
# Launch the Clear-on-frozen GPU arm as a detached process, capped at 10 GiB.
#
# No tmux here on purpose: a tmux server inherits the argv of the client that
# started it, so a pattern match on the command line can hit the server and take
# every session with it. A setsid process has a pidfile and nothing else.
set -u

PY=/usr/bin/python3.12
REPO=/home/pranayp/fmd-analysis
T=$REPO/experiments/multilabel_ooi/train_multilabel.py
TABLE=/home/pranayp/frozen_data_experiments/splits/frozen_lp10_70_15_15_clear_frozen_20261214/labels_11.csv
RUN=/home/pranayp/frozen_data_experiments/multilabel_lp10/runs/20261214_resnet50_224_seed42_lp10clear_frozen_gpu

mkdir -p "$RUN"
if [ -f "$RUN/run.log" ]; then mv "$RUN/run.log" "$RUN/run.attempt1.log"; fi
rm -f "$RUN/pid" "$RUN/exit"

cd "$REPO" || exit 1
setsid nohup env CUDA_VISIBLE_DEVICES=0 "$PY" "$T" \
  --columns lp10clear \
  --table "$TABLE" \
  --image-root /data/FMD_Data_26082026 \
  --out "$RUN" \
  --epochs 50 --batch 8 --workers 4 --seed 42 \
  --mem-fraction 0.1172 \
  > "$RUN/run.log" 2>&1 &
echo $! > "$RUN/pid"
sleep 2
echo "launched pid $(cat "$RUN/pid")"
ps -o pid,ppid,etime,args -p "$(cat "$RUN/pid")" | cut -c1-120
