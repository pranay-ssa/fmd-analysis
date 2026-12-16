---
title: Plan - one YOLO run: high-resolution-weighted neck fusion on YOLO11m-P2
date: 2026-12-15
type: protocol
status: active
where: docs/design/yolo11m_p2_weighted_fusion_plan_20261215.md
---

# Plan - one YOLO run: high-resolution-weighted neck fusion on YOLO11m-P2

## The instruction

The lead's message, relayed through the user on 2026-12-15: "Focus on P2, P3, P4 and P2, P3, P4, P5.
The idea is to give higher dimension feature map more weightage as the defects are tiny."

This plan treats "higher dimension" as higher spatial resolution (P2/P3 side) and "weightage" as a
learnable weight on the existing fusion inputs. It is the smallest change that tests that sentence
directly on the current best frozen-arena model.

Context: `docs/research/yolo_frozen_audit_20261215.md` (what the teammate has run, read-only) and
`docs/research/yolo_tiny_defect_evidence_20261215.md` (literature review, 40 sources, accessed
2026-12-15). Nothing in this plan has been run; no VM file was modified.

## What is already done (novelty check)

- E1: YOLO11m with a P2 head, 4 levels P2-P5. Test mAP50 0.483 / mAP50-95 0.272 / matched IoU 0.825 /
  74.2% boxes found at 1920 px. This is the base.
- E2: ConvNeXt-Tiny + P2 0.498 / 0.277 but 142.9 ms/picture (3.3x E1).
- E3: E1 + Inception-ResNet blocks on P2/P3: 0.345 / 0.184, stopped at epoch 18.
- Arena A (older 7-class 80/20 set): plain Inception at P5 or P3/P4/P5 and residual Inception A-B-C
  at P5 all scored below plain YOLO26s (0.356 -> 0.310-0.326).
- OBB variant of E1: 0.652 / 0.451 against rotated labels; boxes score lower than E1 against
  axis-aligned labels (IoU 0.733 against 0.824).
- No YOLO26n model, no YOLO26n-OBB baseline, no YOLO attention arm, no learned fusion weights on
  record, no YOLO11m-without-P2 control. Our BiFPN row was dropped on 2026-12-07 before any build.

Inventoried 2026-12-15 against `/home/srikantht`; see the audit doc.

## What the evidence says (short)

- **Learnable fusion weights**: EfficientDet isolated ablation (same topology) +0.45 AP
  (43.94 -> 44.39); fast-normalized fusion matches softmax at 1.26-1.31x speed. ASFF per-pixel level
  weights: +1.1 AP over concat, small-object AP 27.5 vs 25.6, large objects preserved, but its 2 ms
  overhead is at 608 px; at 1920 the stride-4 map is 480x480 and the projection branches get heavy.
  Sources: arXiv 1911.09070, 1911.09516.
- **Attention**: isolated +0.4 to +2.4 mAP50 across YOLO studies, but +0.01 to +0.41 on dense tiny
  VisDrone objects; CBAM reversed mAP50-95 on YOLOv8 and collapsed YOLOv9 in one controlled study;
  no study isolates attention at P2/P3 against P4/P5. Our only own attention result is pre-frozen:
  C2PSA at backbone rows 6/8 on the crop OBB arena, mAP50 0.2745 -> 0.3339 (exploration).
- **Inception / dense multi-branch**: the same-slot comparison (RFB beats plain Inception, 80.1 vs
  78.4 VOC07) and the DCNv2 placement ablation (stride-4 stage adds nothing) agree with our own
  negative runs. Not recommended. The group's sketched width-preserving block at the spec widths
  would add about 617,616 params and 26.8 GFLOPs across four levels, 13.4 of them from P2 alone.
- **Resolution/tiling**: the largest replicated small-object gains (SAHI +6.8 AP inference, +12.7 to
  +14.5 AP with fine-tuning; Ultralytics tiling +6.2 to +8.2 mAP over 640). At 1920 px a median
  8 px defect is 6.3 px: 1.6 cells at stride 4, 0.78 cells at stride 8. This is a separate
  hypothesis and the recommended next run, not this one.
- **Loss/assignment**: NWD/RFLA strongest on tiny boxes but no YOLO/TAL port (MMDetection code);
  IoU-family losses weak here; E1's 2464 fine-tune was flat.

## The one run: E4 high-resolution-weighted fusion (WConcat)

Base: the E1 architecture, `exp_cfg/yolo11m-p2.yaml` on the VM, copied to our own area.

Change: replace the six two-input `Concat` rows in the head (12, 15, 18, 21, 24, 27) with a new
module `WConcat`. Each keeps the same two inputs and the same output width (concat), but scales each
input group by a learnable scalar before concatenating:

```
w = ReLU(raw)                       # one raw scalar per input, 2 per join
wn_i = n * w_i / (sum_j w_j + eps)  # n = 2; equal raw weights give identity scaling
out = cat([wn_0 * x_0, wn_1 * x_1], dim=1)
```

Initialise 2:1 toward the higher-resolution source at each join:

| Join row | Level | Inputs (from) | Higher-resolution input (prior 1.0 vs 0.5) |
|---|---|---|---|
| 12 | P4 top-down | upsampled P5 (row 11), backbone P4 (row 6) | row 6 |
| 15 | P3 top-down | upsampled P4 (row 14), backbone P3 (row 4) | row 4 |
| 18 | P2 | upsampled P3 (row 17), backbone P2 (row 2) | row 2 |
| 21 | P3 bottom-up | downsampled P2 (row 20), P3 path (row 16) | row 20 |
| 24 | P4 bottom-up | downsampled P3 (row 23), P4 path (row 13) | row 23 |
| 27 | P5 bottom-up | downsampled P4 (row 26), P5 (row 10) | row 26 |

Everything else is unchanged: backbone, neck C3k2 blocks, Detect inputs [19, 22, 25, 28], loss,
data, augmentation, schedule, seed. P5 stays a detection level. Scope is all P2-P5 joins; the P2-P4
reading of the lead's message is the same fork with row 27 left as stock `Concat`.

Why this design:

- It is the literal "weightage" of the lead's sentence and costs 12 scalars and zero meaningful
  FLOPs; no shape changes; pre-trained tensors for every existing layer still match by name.
- Concatenation inputs in this model have heterogeneous channel counts (e.g. row 21 joins 128 and
  256). A weighted sum (BiFPN/ASFF) needs 1x1 projections and changes channel shapes; a weighted
  concat keeps the shapes and still lets the network change the relative contribution of each
  input. It is a gate on the mixture, not a new block.
- The six learned weight pairs are a direct read on the hypothesis: if the model moves weight
  toward the high-resolution input and metrics rise, the lead's premise is supported; if the
  weights stay near the prior and metrics are flat, the network already had that freedom and did
  not use it.
- It is not an added input (the two failed tap arms) and not more capacity at high resolution
  (E3 and Arena A); it changes processing inside the existing pathway, where our own positive
  evidence (attention, SPPF kernel) sits.

Not chosen for the first run: ASFF per-pixel weights (stronger published small-object evidence but
much heavier at 480x480; a follow-up if weighted concat moves in the right direction), attention at
P2/P3/P4 (mixed evidence and placement unstudied), dense Inception at P2/P3 (three negative runs,
high FLOPs at P2), tiling (largest lever, different variable; queue next).

## Protocol

- **Arena**: the same frozen 8-class arena E1 ran on (P2_BB P2_BC P3_FM P2_WP P3_FIB P3_EP P3_HE
  P1_SG; split `frozendata_split_17labels_70_15_15`; train = original + augmented, val/test =
  original; 2,071 test pictures, 18,300 boxes). Build the dataset under `/home/pranayp` from the
  frozen store with the same class list and split; verify counts and image/label pairing against
  Srikanth's `manifest`/counts. Read his home only; write nothing there.
- **Init**: same as E1 (`YOLO(fork).load("yolo11m.pt")` pattern).
- **Train**: imgsz 1920, 50 epochs, batch 4, seed 42, `hsv_h=0`, `hsv_s=0`, `mosaic=0.5`,
  `close_mosaic=15`, `cos_lr=True`, `workers=8`, `optimizer=auto`.
- **Environment**: pin ultralytics 8.4.208 (the version in Srikanth's YOLO venv). Our user-site is
  8.4.142; do not compare curves across versions.
- **Cost**: about 22 h of A100 time (E1's 50 epochs took 78,371 s on the shared GPU); parameters
  +12; inference unchanged.
- **Evaluation**: test once with the same per-class harness as E1: mAP50, mAP50-95, per-class AP,
  matched IoU, boxes found at conf 0.25; plus the six learned weight pairs, recall/precision binned
  by native box size (<10, 10-20, >20 px), and a paired bootstrap over test images (10,000
  resamples, 95% CI). Re-score E1's `best.pt` with the same script first and require it to
  reproduce 0.4834 / 0.2716 / 0.8248 / 74.2% before training.
- **Baseline**: E1 recorded numbers. A same-session retrain of E1 is not planned because it would
  double the ~22 h; state the cross-session comparison and single-seed caveat in the result.
- **Decision rule**: support the hypothesis only if mAP50 and mAP50-95 rise above E1, no class
  collapses, and the learned weights move toward the high-resolution input. Treat |delta mAP50|
  under about 1.5 points as inconclusive on one seed. A flat result with unchanged weights is a
  negative result for this mechanism, not a failed run.

## Proofs to collect before any GPU training

1. Local fork diff against E1's YAML: only rows 12, 15, 18, 21, 24, 27 change (`Concat` ->
   `WConcat`); top-level keys equal (`nc`, `scales`, no `end2end`/`reg_max`); all `from` indices in
   range; layer count unchanged.
2. Build E1 and the fork with no GPU: params differ by exactly 12; `head.reg_max`, head children
   (`one2one` presence if applicable), Detect inputs [19, 22, 25, 28] and `net.model` type list
   identical.
3. `YOLO(fork).load("yolo11m.pt")`: transfer count equals E1's; only the new scalar keys are
   missing.
4. Smoke: 1 epoch at the real batch; first row of results.csv shows the expected lr/pg0; no NaN.
5. Dataset verifier: every split row resolves, per-class picture/box counts equal the source,
   stems match, no image in two splits.
6. Evaluation parity: the recorded E1 checkpoint reproduces its four headline numbers.

## Open decisions

- Scope: all P2-P5 joins (proposed) or P2-P4 only (row 27 stock).
- Confirm the frozen 8-class arena and E1 recipe rather than our OOI7 arena (YOLO26n at 1280:
  mAP50 0.4958 / mAP50-95 0.2529; different test population).
- OOI is on hold by `docs/decisions/2026-12-14-ooi-on-hold.md`; the lead's request is the
  reopening instruction, but record it in a decision file before launch.
- GPU window: the A100 is Srikanth's for his run (HANDOFF, 14 December).
- Whether to spend a second seed; and whether the next run is native-scale tiling (the bigger
  lever) once this one lands.
