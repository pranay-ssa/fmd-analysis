---
title: YOLO on the frozen split - read-only audit of the teammate's runs and the untested proposal
date: 2026-12-15
type: report
status: active
where: docs/research/yolo_frozen_audit_20261215.md
---

# YOLO on the frozen split - read-only audit of the teammate's runs and the untested proposal

Read-only audit of `/home/srikantht` on the VM, 15 December 2026. No file on the VM was written,
moved or renamed. Every number below is copied from the owner's JSON/CSV artifacts, not retyped from
a chat table. The pre-frozen exploration arena is kept apart from the frozen arena because the
2026-12-07 decision makes the two sets of numbers incomparable.

## 1. Where the work lives

| Path on the VM | Holds |
|---|---|
| `/home/srikantht/scripts/models/full_image/ooi_aug_compare_runs/` | Dec runs on the frozen 8-class arena: E1, E2, E3, E1 fine-tune, OBB, inference tuning, OBB analysis |
| `/home/srikantht/train test splits/yolo_ooi_aug_compare/` | 8-class detect dataset (original + augmented train, original val/test) |
| `/home/srikantht/train test splits/yolo_ooi_obb/` | same split with rotated-box labels |
| `/home/srikantht/scripts/models/full_image/exp_cfg/` | the four model YAMLs used in December (`yolo11m-p2`, `convnext_tiny-p2`, `yolo11m-p2-ir`, `yolo11m-p2-obb`) |
| `/home/srikantht/scripts/models/full_image/ir_block.py` | `InceptionRes` + `C3k2IR` patch for E3 |
| `/home/srikantht/scripts/models/full_image/yolo26s_inception_runs/`, `backbone_inception_runs/`, `backoffice_runs_*/` | November runs on the older 7-class arena |
| `/home/srikantht/scripts/models/full_image/report/make_results_docx.py` | the source of the 10-model November table |

## 2. Arena A - older 80/20 set, 7 classes, 65 epochs, 1920 px (November)

Test population: 1,389 pictures, 7,545 ground-truth boxes. All rows from
`report/make_results_docx.py` built from the run JSONs.

| # | Model | mAP50 | mAP50-95 | P | R | Overall IoU | IoU of found boxes | Found |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | YOLO26-s (plain) | 0.356 | 0.191 | 0.437 | 0.384 | 0.603 | 0.800 | 0.744 |
| 2 | ResNet50 + residual Inception A-B-C at P5 (1) | 0.326 | 0.166 | 0.489 | 0.350 | 0.623 | 0.795 | 0.768 |
| 3 | YOLO26-s + residual Inception A-B-C at P5 | 0.326 | 0.174 | 0.389 | 0.383 | 0.566 | 0.795 | 0.702 |
| 4 | YOLO11-n | 0.317 | 0.175 | 0.384 | 0.351 | 0.607 | 0.798 | 0.748 |
| 5 | YOLO26-s + 1 plain Inception at P5 | 0.315 | 0.174 | 0.374 | 0.343 | 0.537 | 0.801 | 0.660 |
| 6 | YOLO26-s + plain Inception at P3, P4, P5 | 0.310 | 0.162 | 0.435 | 0.331 | 0.523 | 0.795 | 0.646 |
| 7 | YOLO26-m (2) | 0.308 | 0.162 | 0.376 | 0.347 | 0.500 | 0.801 | 0.616 |
| 8 | ResNet50 + 1 plain Inception at P5 | 0.281 | 0.135 | 0.316 | 0.319 | 0.458 | 0.790 | 0.569 |
| 9 | ResNet50 + 3 plain Inception at P5 | 0.253 | 0.128 | 0.316 | 0.308 | 0.465 | 0.789 | 0.579 |
| 10 | ResNet50, no Inception | 0.253 | 0.124 | 0.327 | 0.329 | 0.440 | 0.790 | 0.547 |

Footnotes from the source: (1) the A-B-C run overflowed 16-bit BatchNorm statistics (NaN at epoch 48);
its numbers are after recomputing BatchNorm statistics in float32 on 400 training pictures, no
retraining. (2) YOLO26-m was trained on the older split (about 4,997 training pictures). All other
rows: 5,553 train / 1,389 test.

Reading: plain YOLO26-s is the best model on this arena. Every Inception variant placed at P5, or at
P3/P4/P5, scored below it, and the loss was not confined to the box quality: every Inception variant
except row 2 also found fewer boxes (0.646-0.702 against 0.744).

## 3. Arena B - frozen split, 8 classes, 1920 px, 50 epochs (December)

Dataset: `frozen_data_20261117` split `frozendata_split_17labels_70_15_15`; train = original train +
augmented copies, val/test = original. Eight classes: `P2_BB P2_BC P3_FM P2_WP P3_FIB P3_EP P3_HE
P1_SG`. Test population: 2,071 pictures, 18,300 ground-truth boxes (sum of per-class `boxes`).
Training protocol shared by E1/E2/E3/E1-ft: imgsz 1920, 50 epochs (E3: 35 cap, stopped at 18),
batch 4, seed 42, `hsv_h=0`, `hsv_s=0`, `mosaic=0.5`, `close_mosaic=15`, `cos_lr=True`, `workers=8`,
`optimizer=auto` except where noted. E1's driver explicitly loads `yolo11m.pt`; the YAML-built arms
(E3, OBB) record `pretrained: true` without naming the checkpoint in `args.yaml` (the harness loads
the `PRETRAIN` path when one is set). E2's `args.yaml` shows `resume:` pointing at its own `last.pt`.
All test numbers are from the per-run test metric JSONs unless marked.

| Model | Change | mAP50 | mAP50-95 | Matched IoU | Boxes found | Latency (ms/pic) |
|---|---|---:|---:|---:|---:|---:|
| `orig` YOLO11n | no augmentation in train | 0.426 | 0.211 | 0.783 | 68.9% | 34.2 |
| `aug` YOLO11n | original + augmented train | 0.442 | 0.226 | 0.787 | 67.3% | 20.5 |
| E1 YOLO11m-P2 | extra P2 head (4 levels P2-P5) | 0.483 | 0.272 | 0.825 | 74.2% | 43.8 |
| E2 ConvNeXt-T-P2 | ConvNeXt-Tiny backbone, same P2 neck/head | 0.498 | 0.277 | 0.821 | 77.4% | 142.9 |
| E3 YOLO11m-P2-IR | E1 + Inception-ResNet on P2/P3 backbone and neck blocks | 0.345 | 0.184 | 0.818 | 67.7% | 94.0 |
| E1 fine-tune 2464 | E1 resumed at 2464 px, 15 epochs, SGD | 0.482 | 0.262 | 0.829 | 73.1% | 99.8 |
| E1 inference-tuned | best val setting 1920, NMS 0.6, per-class cuts | 0.492 | 0.273 | 0.825 | 71.7% | 37.6 |
| YOLO11m-P2-OBB | E1 architecture with oriented-box head | see below | see below | see below | see below | 38.8 |

Notes on the rows:

- **E1** best validation epoch 45 (val mAP50 0.47574); test 0.4834 / 0.2716. Its operations are
  `YOLO(exp_cfg/yolo11m-p2.yaml).load("yolo11m.pt")` in `E1_yolo11m_p2_complete.py`.
- **E2** recorded `args.yaml` says `model: ooi_aug_compare_runs/aug_convnext_tiny-p2/weights/last.pt`
  and `optimizer: MuSGD`; i.e. that run resumed from its own last checkpoint, so it is not a
  from-scratch 50-epoch arm and its optimizer differs from the other rows. Best validation epoch 32
  (val mAP50 0.50298), test 0.4979 / 0.2771.
- **E3** is the E1 architecture plus `InceptionRes` blocks (4 branches: 1x1; 1x1-3x3; 1x1-3x3-3x3;
  1x1-1x7-7x1; channels per branch `max(c/4,16)`; 1x1 projection back to c; residual scale 0.2)
  attached after C3k2 on backbone rows 2 and 4 and neck rows 19 and 22. The run had `epochs=35`,
  `patience=10`, stopped at epoch 18; best = epoch 18 (val mAP50 0.35275). Its test mAP is 0.138
  below E1. It changes four blocks at once and was not run to convergence, so the loss cannot be
  attributed to one branch design.
- **E1 fine-tune 2464** resumed E1's `best.pt` at 2464 px, 15 epochs, SGD lr 0.002, batch 3, no
  mosaic, and wrote `aug_yolo11m-p2_iouft2464`. It moved matched IoU from 0.825 to 0.829 while mAP50
  stayed flat and mAP50-95 fell 0.010. IoU by box size: 0-16 px 0.828, 16-32 0.837, 32-64 0.839,
  64-128 0.862, 128+ 0.806.
- **E1 inference tuning** (`E1_inference_tuning.json`): a validation grid over imgsz {1920, 2240,
  2464} x TTA {off, on} and NMS IoU 0.5/0.6/0.7 found the best validation mAP50-95 at 1920, no TTA,
  NMS 0.6 (val 0.4998 / 0.2807). On test that setting gave 0.4920 / 0.2725 against 0.4834 / 0.2716
  for the default. Bigger input and TTA were both worse on validation.
- **OBB** (`aug_yolo11m-p2-obb`, 50 epochs): validation at epoch 50 was mAP50 0.641 / mAP50-95 0.442.
  Ultralytics test evaluation: 0.6514 / 0.4510 (P 0.6195, R 0.6232). The owner's custom NMS matched
  evaluation against the rotated labels gives mAP50 0.6017 / mAP50-95 0.3075, matched IoU 0.7839,
  found 79.1% at default cuts (0.6157 / 0.3158, IoU 0.7854, found 75.5% at cuts chosen on
  validation). These are against rotated ground-truth boxes; they are not comparable with E1's
  axis-aligned mAP. When the same OBB predictions are scored against the axis-aligned boxes,
  `iou_unrotated_gt.json` gives mean IoU 0.7335, found 73.1%, precision 0.6767, against 0.8242,
  74.4%, 0.7277 for E1. The OBB boxes are better against rotated labels and worse against the
  axis-aligned labels.

### Per-class finding rates on E1 (the weak classes)

From `per_class_iou_aug_E1.json` (matched boxes at IoU >= 0.5, conf 0.25):

| Class | Boxes | Found | Mean IoU |
|---|---:|---:|---:|
| P2_BB | 13,941 | 81.0% | 0.836 |
| P2_BC | 2,305 | 55.3% | 0.772 |
| P3_FM | 857 | 52.6% | 0.767 |
| P2_WP | 544 | 54.2% | 0.799 |
| P3_FIB | 420 | 38.1% | 0.716 |
| P3_EP | 158 | 43.7% | 0.737 |
| P3_HE | 52 | 82.7% | 0.825 |
| P1_SG | 23 | 0.0% | 0.0 |

The model finds Bubble well. The hard classes are the rare ones: Fiber, Extraneous Polymer, Foreign
Matter, Wet Package, Bubble Cluster. Matched IoU is 0.83 for Bubble and 0.72-0.80 for the rest.

## 4. Decoding the group-chat material

### 4.1 The handwritten block diagrams

Two diagrams describe an Inception-style four-branch block that preserves both spatial size and
channel width:

- **P3 / P4 / P5 units (one diagram)**: inputs 80x80x128, 40x40x256, 20x20x512. Each has four
  stride-1 branches: a 1x1; a 1x1 then 3x3; a 1x1 then 5x5; a 3x3 max-pool then 1x1. The branches go
  to a depth concatenation whose widths add back to the input width: P3 16+24+43+43 = 126 (drawn
  128), P4 32+52+86+82 = 252 (drawn 256), P5 64+104+172+172 = 512. No fusion convolution is drawn.
- **P2 units (second diagram)**: two widths, C=32 and C=64, at 160x160:
  C=32: 4, 7, 10, 11 (sum 32); C=64: 8, 14, 21, 21 (sum 64). Same four-branch pattern with stride-1
  max-pool. Again no fusion convolution; the concatenation is the block output.

These are **width-preserving** blocks: unlike the Inception block used in the November runs (fixed
64/104/172/172 branches concatenated to 512, then fused to C), the December sketch scales the branch
widths to the level's channel count so the block can be dropped between layers without changing
shape.

### 4.2 The "YOLO26n Inception OBB" text

The text is a spec for a model that has never been run on this machine (no YAML, no run folder, no
test JSON): OBB model, P2 scale, plain Inception blocks at P2, P3, P4 and P5. At a 2464x2048 input
the shapes are P2 512x616x32, P3 256x308x64, P4 128x154x128, P5 64x77x256. The four scale outputs
feed separate branches of one OBB head; features from different scales are not concatenated here.
Inside the block the text gives branch widths P2/P3 16 / 24-26 / 8-43 / 43 (sum 128), P4
32/48-52/16-86/86 (sum 256), P5 64/96-104/32-172/172 (sum 512), then a 1x1+BN+SiLU fusion back to C.
Training spec in the text: existing frozen split, trained frozen nano weights, P2 and Inception
layers start new, 50 additional epochs, AdamW, LR 0.0001, batch 1 with effective batch 8, validate
every epoch, select the highest validation mAP50; test does not select the model.

Two inconsistencies to settle before anything is built:

1. The sketch has P2 branch widths of 32 or 64 total (width-preserving, no fusion) while the text
   says P2 and P3 both use the same 128-wide internal design plus a fusion convolution. That is a
   different block and a different cost.
2. The text says "P2 and Inception layers start new" while the sketches replace/insert full blocks on
   existing feature maps. Whether the block sits in place of an existing C3k2 or beside it is not
   written down.

### 4.3 Attention

No attention module appears in any YOLO script or YAML under
`/home/srikantht/scripts/models/full_image`: no CBAM, SE, ECA, Coordinate Attention, BiFormer or
SimAM; the stock YOLO11 `C2PSA` blocks are the only attention in the models. The `attention` hits on
the VM are `resnet50_attention.py` / `resnet50_inception_se.py` in the CNN line (September), not the
YOLO detector. No YOLO attention arm exists on record.

## 5. What is not on record (novelty map)

| Question | Status |
|---|---|
| YOLO26n (any task) on the frozen split | not run; no config exists |
| YOLO26n-OBB baseline (to make the text's OBB proposal attributable) | not run |
| Inception block at P2-P4 only, or at P2-P5, width-preserving | not run |
| Inception at P2/P3 | run only as E3's Inception-ResNet (worse), not the plain block of the sketch |
| Inception at P5, or P3-P5 | run on Arena A (worse); not on the frozen arena |
| Attention on P2/P3/P4 in a YOLO detector | not run on this VM; our own pre-frozen attention arm is the only attention evidence in the team |
| Weighted feature fusion (BiFPN, ASFF, learnable level weights) | not run; our BiFPN row was dropped on 2026-12-07 before any build |
| YOLO11m-P2 control without P2 (a clean P2 ablation) | no run. E1 is compared with YOLO11n, which changes model size as well as the head |
| Second seed / measured noise floor for a frozen YOLO arm | none |

## 6. Reading cautions

- **E1 against YOLO11n is not a P2 ablation.** The two differ in scale (YOLO11m vs n, about 20M
  against 3M params), head depth and training batch. The gain belongs to the bundle.
- **E2 resumed from its own checkpoint and ran MuSGD.** Its 0.498 / 0.277 is the best mAP on the
  frozen arena to date but at about 3.3x E1's per-picture latency (143 against 44 ms).
- **E3 has a second difference besides the blocks:** it ran 18 epochs and stopped (best = last), not
  50. A longer run might change the number, though the size of the drop makes a rescue unlikely.
- **Arena A and Arena B are not comparable.** Different class set (7 against 8), test population
  (1,389 against 2,071 pictures), epoch count (65 against 50) and preprocessing.
- **OBB mAP and axis-aligned mAP are not the same task.** Against the rotated labels the OBB head
  scores 0.652 / 0.451; against the axis-aligned labels its boxes give lower IoU than E1's. Quote the
  label geometry with any OBB number.
- **Single seed everywhere.** No arm on the frozen arena has a second seed; no noise floor was
  measured.

## 7. Files read (read-only)

- `/home/srikantht/scripts/models/full_image/ooi_aug_compare_runs/*.json` (test metrics, per-class
  IoU, inference tuning, OBB NMS eval, IoU loss analysis, capped thresholds).
- `/home/srikantht/scripts/models/full_image/ooi_aug_compare_runs/*/results.csv` and `args.yaml`.
- `/home/srikantht/scripts/models/full_image/exp_cfg/*.yaml`.
- `/home/srikantht/scripts/models/full_image/{E1_yolo11m_p2_complete,ir_block,obb_eval_nms,obb_train}.py`.
- `/home/srikantht/scripts/models/full_image/{yolo26s_inception_exps,yolo26s_inception_full,custom_blocks}.py`.
- `/home/srikantht/scripts/models/full_image/report/make_results_docx.py`.
- `/home/srikantht/scripts/models/full_image/yolo26s_inception_runs/*/test_metrics.json`,
  `backbone_inception_runs/logs/*`, `backoffice_runs_*/test_metrics.json`.
- `/home/srikantht/E1_E2_E3_epoch_compare.txt`, `/home/srikantht/OBB_epoch_log.txt`.
