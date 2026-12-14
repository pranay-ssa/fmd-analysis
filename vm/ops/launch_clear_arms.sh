#!/usr/bin/env bash
# Launch the two Clear arms side by side, each capped at 40 percent of the A100.
# Read-only on /data; every output lands in the pranayp tree.
set -u

PY=/usr/bin/python3.12
REPO=/home/pranayp/fmd-analysis
T=$REPO/experiments/multilabel_ooi/train_multilabel.py
ROOT=/data/FMD_Data_26082026
S=/home/pranayp/frozen_data_experiments/splits
R=/home/pranayp/frozen_data_experiments/multilabel_lp10/runs

NEG_TABLE=$S/frozen_lp10_70_15_15_trainaug2_negs_20261214/labels_10.csv
CLR_TABLE=$S/frozen_lp10_70_15_15_trainaug2_clear_20261214/labels_11.csv
NEG_RUN=$R/20261214_resnet50_224_seed42_lp10aug2_negs
CLR_RUN=$R/20261214_resnet50_224_seed42_lp10aug2_clear11

mkdir -p "$NEG_RUN" "$CLR_RUN"
tmux kill-session -t lp10neg 2>/dev/null || true
tmux kill-session -t lp10clr 2>/dev/null || true

COMMON="--epochs 50 --batch 8 --workers 4 --seed 42 --mem-fraction 0.40"

tmux new-session -d -s lp10neg "cd $REPO && $PY $T --columns lp10 --table $NEG_TABLE --image-root $ROOT --out $NEG_RUN $COMMON > $NEG_RUN/run.log 2>&1; echo exit=\$? >> $NEG_RUN/run.log"
tmux new-session -d -s lp10clr "cd $REPO && $PY $T --columns lp10clear --table $CLR_TABLE --image-root $ROOT --out $CLR_RUN $COMMON > $CLR_RUN/run.log 2>&1; echo exit=\$? >> $CLR_RUN/run.log"

sleep 3
tmux ls
