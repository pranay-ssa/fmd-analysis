#!/usr/bin/env bash
# Launch the same Clear-on-frozen arm on the GPU, capped at 10 GiB of the 85.3 GiB card.
# The CPU run keeps going until this one proves its epoch time.
set -u

PY=/usr/bin/python3.12
REPO=/home/pranayp/fmd-analysis
T=$REPO/experiments/multilabel_ooi/train_multilabel.py
TABLE=/home/pranayp/frozen_data_experiments/splits/frozen_lp10_70_15_15_clear_frozen_20261214/labels_11.csv
RUN=/home/pranayp/frozen_data_experiments/multilabel_lp10/runs/20261214_resnet50_224_seed42_lp10clear_frozen_gpu

mkdir -p "$RUN"
tmux kill-session -t lp10clrgpu 2>/dev/null || true

# 10 GiB of 85.3 GiB is a fraction of 0.1172
tmux new-session -d -s lp10clrgpu "cd $REPO && $PY $T --columns lp10clear --table $TABLE --image-root /data/FMD_Data_26082026 --out $RUN --epochs 50 --batch 8 --workers 4 --seed 42 --mem-fraction 0.1172 > $RUN/run.log 2>&1; echo exit=\$? >> $RUN/run.log"

sleep 3
tmux ls
