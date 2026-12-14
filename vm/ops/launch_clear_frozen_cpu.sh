#!/usr/bin/env bash
# Launch the Clear-on-frozen arm on CPU. The A100 is busy with Srikanth's YOLO work.
# CUDA is hidden from this process so torch picks CPU; no --mem-fraction on CPU.
set -u

PY=/usr/bin/python3.12
REPO=/home/pranayp/fmd-analysis
T=$REPO/experiments/multilabel_ooi/train_multilabel.py
TABLE=/home/pranayp/frozen_data_experiments/splits/frozen_lp10_70_15_15_clear_frozen_20261214/labels_11.csv
RUN=/home/pranayp/frozen_data_experiments/multilabel_lp10/runs/20261214_resnet50_224_seed42_lp10clear_frozen

mkdir -p "$RUN"
tmux kill-session -t lp10clrfrozen 2>/dev/null || true

tmux new-session -d -s lp10clrfrozen "cd $REPO && CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 $PY $T --columns lp10clear --table $TABLE --image-root /data/FMD_Data_26082026 --out $RUN --epochs 50 --batch 8 --workers 4 --seed 42 > $RUN/run.log 2>&1; echo exit=\$? >> $RUN/run.log"

sleep 3
tmux ls
