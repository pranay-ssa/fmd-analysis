#!/usr/bin/env bash
# Single-variable continuation arm: frozen17 with pos_weight off.
#
#   bash vm/drivers/launch_frozen17_posweight_off.sh now
#   DRY_RUN=1 bash vm/drivers/launch_frozen17_posweight_off.sh now
#
# Everything except --pos-weight matches
# vm/drivers/launch_frozen17_training.sh, so the only changed variable is the loss weighting.
# The shared A100 is checked first; the script refuses to start on a busy GPU.
#
# To survive the SSH session:
#   ssh <host> 'setsid nohup <this script> now >> ... 2>&1 < /dev/null &'
# or run the trainer directly over SSH, which is what we did on 23 November.
set -euo pipefail
cd /home/pranayp/fmd-analysis

OUT="/home/pranayp/frozen_data_experiments/multilabel_cnn/runs/20261123_resnet50_224_seed42_posweight_off"
TABLE="/home/pranayp/frozen_data_experiments/splits/frozen_70_15_15_20261119/labels_17.csv"
IMAGES="/data/FMD_Data_26082026/frozen_data_20261117/images"
PYTHON="/home/pranayp/fmd-analysis/.venv/bin/python"

mkdir -p "$OUT"

read -r mem util <<< "$(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader,nounits \
  | head -1 | tr -d ' ' | tr ',' ' ')"
if [ "${DRY_RUN:-0}" != "1" ] && { [ "$util" -ge 20 ] || [ "$mem" -ge 10000 ]; }; then
  echo "GPU busy: ${mem} MiB used, ${util}% utilisation; refusing to start" >&2
  exit 3
fi

cat > "$OUT/stage_status.json" <<EOF
{
 "stage": "launched",
 "at": "$(date -Is)",
 "mode": "pos_weight_off",
 "gpu_at_launch": {"memory_used_mib": $mem, "utilization_pct": $util},
 "table": "$TABLE",
 "table_md5": "$(md5sum "$TABLE" | cut -d' ' -f1)",
 "images": "$IMAGES",
 "trainer_md5": "$(md5sum experiments/multilabel_ooi/train_multilabel.py | cut -d' ' -f1)"
}
EOF

if [ "${DRY_RUN:-0}" = "1" ]; then
  echo "dry run: would train into $OUT"; exit 0
fi

exec env PYTHONUNBUFFERED=1 "$PYTHON" experiments/multilabel_ooi/train_multilabel.py \
  --columns frozen17 \
  --table "$TABLE" \
  --image-root "$IMAGES" \
  --out "$OUT" \
  --arch resnet50 \
  --imgsz 224 \
  --batch 8 \
  --epochs 50 \
  --lr 1e-4 \
  --seed 42 \
  --pos-weight off \
  --expect-counts on \
  --workers 8 >> "$OUT/run.log" 2>&1
