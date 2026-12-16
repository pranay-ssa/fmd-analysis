---
title: YOLO for tiny defects - the complete reading guide (what was tried, what the research says, one recommended run)
date: 2026-12-15
type: report
status: active
where: docs/research/yolo_p2_weighting_reading_guide_20261215.md
---

# YOLO for tiny defects: a complete reading guide

This is a standalone document. You do not need any other file to follow it. It explains the question,
the vocabulary, what the teammate has already run, what the group-chat sketches mean, what the
published research says (with simple examples), the one experiment I recommend, the proofs to run
before any GPU time, and a full glossary and source list.

All factual numbers come from the teammate's JSON/CSV artifacts on the VM (read only, inspected on
15 December 2026) or from the cited papers, opened on 15 December 2026. Where a figure is my own
arithmetic or inference, the text says so.

## The short answer

- A defect in this dataset is tiny: median about 8 px, 64% under 10 px, up to 93 per image. At the
  current 1920 px training input an 8 px defect is only 6.3 px wide, which is less than one grid cell
  at the P3 level (8 px per cell) and about 1.6 cells at the P2 level (4 px per cell).
- The teammate's best frozen-split model is **E1: YOLO11m with an extra P2 detection level**. Test
  mAP50 0.483, mAP50-95 0.272, matched box IoU 0.825, 74.2% of true boxes found, 44 ms per picture.
- He tried Inception blocks several ways; every one scored **worse** than its baseline (E3 on P2/P3:
  0.483 to 0.345; older 7-class set: 0.356 down to 0.310-0.326). No YOLO attention arm exists on
  record. There is no YOLO26n run of any kind.
- The lead's message ("Focus on P2, P3, P4 and P2, P3, P4, P5. The idea is to give higher dimension
  feature map more weightage as the defects are tiny") is implemented most directly by **learning how
  much each existing feature map contributes at the neck fusion points**, not by adding more blocks.
- I recommend one run: **E4**, the E1 architecture with six fused inputs given learnable weights
  (two numbers per join, 12 in total), started 2:1 in favour of the higher-resolution input. Shapes,
  parameter count (plus 12), speed and all pre-trained weights stay the same. It answers the lead's
  sentence directly and reports the learned weights.
- The **largest** published lever for tiny objects is not this: it is native-scale tiled training and
  inference (SAHI/tiling), with gains of +6 to +14 AP on small-object benchmarks. That is a different
  hypothesis and I recommend it as the following run.
- Everything here is a plan. No training was started and no VM file was changed.

---

## 1. The problem in plain words

### 1.1 What the model is looking for

FMD is contact-lens inspection. Each picture is 2448 x 2048 pixels, grayscale. Annotators draw boxes
around defects in 8 object classes (bubble, bubble cluster, foreign matter, wet package, fiber,
extraneous polymer, HEMA, surface groove). A picture can carry many boxes.

On the frozen 8-class detection dataset used for the December runs (the "frozen split"):

| Quantity | Value |
|---|---:|
| Training pictures (before augmentation copies) | 9,636 |
| Validation pictures | 2,071 |
| Test pictures | 2,071 |
| Ground-truth boxes on the test pictures | 18,300 |
| Median defect box | about 8 px |
| Share of boxes smaller than 10 px | 64% |
| Most boxes per picture | up to 93 |

"Frozen split" means a train/validation/test assignment that has been fixed and published; nobody
re-splits it, so every model is scored on the same test pictures. "Arena" is simply the dataset and
rules of a comparison. There are two arenas in the teammate's work:

- **Arena A (older, November)**: 7 classes, an 80/20 train/test split, 1,389 test pictures, 7,545
  boxes, 65 training epochs. Numbers from here cannot be compared with Arena B.
- **Arena B (frozen, December)**: 8 classes, 70/15/15 split, 2,071 test pictures, 18,300 boxes, 50
  epochs. This is the current arena and the one my plan uses.

### 1.2 How YOLO works, in one paragraph

YOLO reads the picture once with a stack of convolution layers ("the network") and outputs boxes
with class labels and confidence scores. The stack is usually described in three parts:

- **Backbone**: pulls out features at five resolutions. Each step halves the picture size and doubles
  the kind of pattern it can see.
- **Neck**: mixes the resolutions. It upsamples deep, coarse features and combines them with shallow,
  fine features (this is a feature pyramid, FPN, plus a bottom-up path, PAN).
- **Head**: turns the mixed features into box predictions at each chosen resolution.

### 1.3 What "P2, P3, P4, P5" means

A feature map is the grid of numbers the network computes at a given scale. "Stride" is how many
input pixels one grid cell covers. YOLO names the levels by stride:

| Name | Stride | Grid at 1920 x 1920 input (approximately) | What it is good at |
|---|---:|---:|---|
| P1 | 2 | 960 x 960 | edges, first filters |
| **P2** | **4** | **480 x 480** | **tiny defects: 8 px is 2 cells** |
| P3 | 8 | 240 x 240 | small objects: 8 px is 1 cell |
| P4 | 16 | 120 x 120 | medium objects: 8 px is half a cell |
| P5 | 32 | 60 x 60 | large objects and context: 8 px is a quarter of a cell |

Two different things are called "dimension" in the lead's sentence. The channel count grows with
depth (P2 has a few dozen channels; P5 has hundreds). The spatial size does the opposite: P2 is the
biggest map. "Higher dimension feature map" in this context means the **spatially larger, earlier
maps (P2/P3)**, because tiny defects survive there. Example: the median 8 px defect at native 2448
becomes 6.3 px at the 1920 input (scale 0.784). That is 1.6 cells at stride 4 (P2) and 0.78 cells at
stride 8 (P3). A defect smaller than one cell is smeared into one cell: the level has no shape left
to learn. That is the physical reason a P2 level helps.

### 1.4 The scores used in every table, with a worked example

| Score | Plain meaning | How it is computed |
|---|---|---|
| **Precision** | Of the boxes the model says are there, how many are right. | right predicted boxes / all predicted boxes |
| **Recall** | Of the real defects, how many did the model find. | right predicted boxes / all real boxes |
| **IoU** (Intersection over Union) | How much a predicted box overlaps the real box. 1 is exact, 0 is no overlap. | overlap area / (area A + area B - overlap) |
| **mAP50** | Average detection quality when a hit needs IoU at least 0.50. | For each class: area under the precision-recall curve as confidence is swept; then average over classes. |
| **mAP50-95** | Same thing averaged over 10 IoU thresholds: 0.50, 0.55, ..., 0.95. Harder. | mean of the 10 mAP values. |
| **Matched IoU** (team's number) | Average IoU of the boxes the model actually found. | only matched boxes counted: same class, IoU at least 0.5, confidence at least 0.25 |
| **Boxes found** (team's number) | Share of real boxes that get a same-class prediction at IoU 0.5 or more, confidence 0.25 or more. | matched real boxes / all real boxes |
| **Latency** | Milliseconds per picture on the GPU. | measured per picture, batch 1 |

The team's "boxes found" and "matched IoU" are **not** the same as the recall that Ultralytics prints
in `val()`. For E1 the printed recall is 0.515 and "boxes found" is 0.742, both in the same JSON:
one is the recall at the model's best-F1 confidence, the other is a fixed-confidence (0.25) box
coverage count. Keep the two apart.

**IoU worked example (why tiny boxes are hard).** Two boxes are 8 x 8 px.

| Shift between the two boxes | Overlap | Union | IoU |
|---|---:|---:|---:|
| 0 px | 64 | 64 | 1.00 |
| 1 px sideways | 7 x 8 = 56 | 128 - 56 = 72 | 0.78 |
| 2 px sideways | 6 x 8 = 48 | 128 - 48 = 80 | 0.60 |
| 3 px sideways | 5 x 8 = 40 | 88 | 0.45 |
| 4 px sideways | 4 x 8 = 32 | 96 | 0.33 |
| 1 px diagonally (both directions) | 7 x 7 = 49 | 79 | 0.62 |

A one-pixel annotation disagreement moves IoU from 1.00 to 0.78. A two-pixel disagreement takes it to
0.60. At this size, an annotator's 4-5 px uncertainty makes IoU values above 0.85 almost impossible
to reach no matter how good the model is. That is why "mAP50" is the trustworthy headline here and the
0.85-0.95 part of mAP50-95 mostly measures label agreement. Also, "matched IoU" only averages over
boxes that crossed the 0.5 match: it hides the hard cases on purpose.

### 1.5 What "give higher dimension feature map more weightage" could mean

Three concrete mechanisms fit the sentence:

1. **Fusion weighting**: when the neck combines two feature maps, let the network learn how much each
   contributes. Example: output = 0.7 x fine map + 0.3 x coarse map instead of an equal mix.
2. **Attention**: multiply each feature map, channel by channel or place by place, by a learned 0 to
   1 factor, so useful parts are kept and background is suppressed.
3. **Loss weighting**: weight the error from the P2 level more than the error from P5 during
   training. (There is no ready knob for this in YOLO11; it needs a loss edit.)

The recommended run is mechanism 1, because it is the cheapest direct test and the evidence for it is
the cleanest (section 4).

---

## 2. What the teammate has already run

Everything here comes from his `test_metrics_*.json`, `results.csv`, `args.yaml` and `per_class_iou`
files, read on 15 December 2026. Nothing was typed by hand from a chat.

### 2.1 Arena B: frozen split, 8 classes, 1920 px input

Training recipe for these runs: 50 epochs, batch 4, seed 42, `hsv_h=0` and `hsv_s=0` (no colour
shifts), mosaic 0.5 during training and off for the last 15 epochs, cosine learning rate, automatic
optimizer. Train set = original training pictures plus augmented copies; validation and test =
original pictures only.

| Model | What changed | mAP50 | mAP50-95 | Matched IoU | Boxes found | ms/pic |
|---|---|---:|---:|---:|---:|---:|
| `orig` YOLO11n | train on original pictures only | 0.426 | 0.211 | 0.783 | 68.9% | 34.2 |
| `aug` YOLO11n | train on original + augmented | 0.442 | 0.226 | 0.787 | 67.3% | 20.5 |
| **E1** YOLO11m-P2 | YOLO11m + extra P2 detection level (P2-P5) | **0.483** | **0.272** | **0.825** | **74.2%** | 43.8 |
| E2 ConvNeXt-T-P2 | ConvNeXt-Tiny backbone + same P2 neck/head | 0.498 | 0.277 | 0.821 | 77.4% | 142.9 |
| E3 YOLO11m-P2-IR | E1 + 4 Inception-ResNet blocks on P2/P3 | 0.345 | 0.184 | 0.818 | 67.7% | 94.0 |
| E1 fine-tune | E1 resumed at 2464 px, 15 epochs | 0.482 | 0.262 | 0.829 | 73.1% | 99.8 |
| E1 inference-tuned | best val setting (1920, NMS 0.6, per-class cuts) | 0.492 | 0.273 | 0.825 | 71.7% | 37.6 |
| E1 + OBB head | same backbone/neck, oriented boxes, rotated labels | 0.651 | 0.451 | 0.784 | 79.1% | 38.8 |

How to read the OBB row: those mAP numbers are scored against rotated boxes, so they are not the
same task as the E1 row. The teammate's own NMS evaluation against the rotated labels gives 0.602 /
0.307; Ultralytics' test evaluation gives the 0.651 / 0.451 shown above. Scored against ordinary
upright boxes, the OBB model's boxes have mean IoU 0.733, below E1's 0.824. It is a different label
geometry, not a straight improvement.

What each "change" actually was:

- **E1**: one extra detection slot at stride 4. The neck upsamples one more step to P2, joins the
  backbone's P2 feature, and the detection head now reads four levels `[P2, P3, P4, P5]` instead of
  three. Best validation epoch 45.
- **E2**: the whole YOLO11m backbone is replaced by ConvNeXt-Tiny (a modern image classifier backbone)
  and the same P2 head is attached. The recorded args show the run was **resumed from its own
  `last.pt`** with the MuSGD optimizer, so it is not a from-scratch 50-epoch arm, and its latency is
  3.3 times E1's. The mAP gain is +0.015 for +99 ms.
- **E3**: E1 plus four Inception-ResNet blocks, placed after the C3k2 blocks at backbone rows 2 and
  4 and neck rows 19 and 22. Each block has four branches (1x1; 1x1->3x3; 1x1->3x3->3x3;
  1x1->1x7->7x1), a projection back to the original channels and a scaled residual add (scale 0.2).
  The run had a 35-epoch cap and patience 10, and **stopped at epoch 18 with best = last**. So it is
  both a new block and a shorter schedule.
- **E1 fine-tune 2464**: restarts from E1's best checkpoint, 15 epochs at 2464 px, SGD with learning
  rate 0.002, batch 3, no mosaic. The result is flat mAP50 and slightly lower mAP50-95; matched IoU
  rises 0.004. A short fine-tune at one larger size, not a native-scale training regime.
- **Inference tuning**: a validation grid over input size (1920, 2240, 2464), test-time augmentation
  on/off and NMS IoU (0.5, 0.6, 0.7). The best validation setting was 1920, no augmentation, NMS 0.6.
  Bigger inputs and TTA were both worse on validation.
- **OBB**: E1's architecture with an oriented-box head, trained on 50 epochs on the rotated-label
  version of the same split.

### 2.2 Arena B per-class: where E1 is weak

| Class | Boxes in test | Found by E1 | Mean IoU of found |
|---|---:|---:|---:|
| P2_BB (bubble) | 13,941 | 81.0% | 0.836 |
| P2_BC (bubble cluster) | 2,305 | 55.3% | 0.772 |
| P3_FM (foreign matter) | 857 | 52.6% | 0.767 |
| P2_WP (wet package) | 544 | 54.2% | 0.799 |
| P3_FIB (fiber) | 420 | 38.1% | 0.716 |
| P3_EP (extraneous polymer) | 158 | 43.7% | 0.737 |
| P3_HE (HEMA) | 52 | 82.7% | 0.825 |
| P1_SG (surface groove) | 23 | 0.0% | 0 |

The model finds bubbles well and the rare classes badly. Surface Groove is effectively not learned
(0 of 23 found). Any change that lifts rare-class recall matters to the pass/fail rule, which fails a
picture on foreign matter, fiber, extraneous polymer, HEMA and size-flagged objects.

### 2.3 Arena A: older 7-class 80/20 set (November)

Test population: 1,389 pictures, 7,545 boxes. Every model was trained 65 epochs at 1920 px.

| Model | mAP50 | mAP50-95 | IoU (found) | Boxes found |
|---|---:|---:|---:|---:|
| **YOLO26-s plain** | **0.356** | **0.191** | 0.800 | 74.4% |
| YOLO26-s + residual Inception A-B-C at P5 | 0.326 | 0.174 | 0.795 | 70.2% |
| YOLO26-s + 1 plain Inception at P5 | 0.315 | 0.174 | 0.801 | 66.0% |
| YOLO26-s + plain Inception at P3, P4, P5 | 0.310 | 0.162 | 0.795 | 64.6% |
| YOLO11-n | 0.317 | 0.175 | 0.798 | 74.8% |
| ResNet50 + 1 Inception at P5 | 0.281 | 0.135 | 0.790 | 56.9% |
| ResNet50 + 3 Inception at P5 | 0.253 | 0.128 | 0.789 | 57.9% |
| ResNet50, no Inception | 0.253 | 0.124 | 0.790 | 54.7% |

Plain YOLO26-s is the best model on this arena. Every Inception variant that was tried scored below
its own baseline, and the loss is visible in coverage as well: fewer boxes found (64.6% to 70.2%
against 74.4%). The one ResNet50 + A-B-C row (0.326) needed a BatchNorm repair after the run
overflowed and is marked as repaired in the source.

### 2.4 What has NOT been done (so the plan is not a repeat)

| Idea | Status on the VM |
|---|---|
| YOLO26n, any task | not run; no config exists |
| YOLO26n-OBB baseline (needed to judge the "YOLO26n Inception OBB" note) | not run |
| Inception at all four levels with the sketched width-preserving block | not run |
| Inception at P2-P4 or P2-P5 | not run (only P2/P3 via E3, and P5 / P3-P5 on the older arena) |
| Attention in any YOLO model | not run; no code on disk |
| Learned weights on the neck fusions | not run |
| Weighted fusion (BiFPN, ASFF) | not run; our old BiFPN row was dropped before it was built |
| YOLO11m + P2 head against the same YOLO11m **without** P2 | no such control exists; E1's gain is compared with YOLO11n, so model size and the P2 head are mixed together |
| Second seed / measured run-to-run noise | none |

---

## 3. Decoding the sketches and the group-chat note

### 3.1 What an Inception block is

The classic Inception block runs several filter sizes side by side on the same input and joins the
results. Each branch sees a different amount of context:

- a 1x1 branch looks at one pixel (channel mixing only),
- a 3x3 branch looks at a 3-pixel neighbourhood,
- a 5x5 branch looks at a 5-pixel neighbourhood,
- a max-pool branch keeps the strongest response in a 3x3 patch.

The branch outputs are concatenated along channels: for example 16 + 24 + 43 + 43 = 126 channels.
Modern versions put a 1x1 convolution before each 3x3 or 5x5 branch to make it cheaper (the "bottleneck").
The idea is old (GoogLeNet won ImageNet in 2014 with it) and it appeals for tiny defects because a
5x5 branch sees more context than a 3x3 branch without a separate downsampling step.

### 3.2 Reading the handwritten diagrams

Both sketches describe the same four-branch block, with all convolutions at stride 1, so the spatial
size never changes. The only difference between levels is the channel widths. The drawings end at
"DC" (depth concatenation), and the branch outputs add up to the input width:

| Level | Input shape (H x W x C) | 1x1 | 1x1 -> 3x3 | 1x1 -> 5x5 | 3x3 max-pool -> 1x1 | Total |
|---|---|---|---:|---:|---:|---:|---:|
| P2 (small) | 160 x 160 x 32 | 4 | 6 -> 7 | 2 -> 10 | 11 | 4 + 7 + 10 + 11 = 32 |
| P2 (large) | 160 x 160 x 64 | 8 | 12 -> 14 | 4 -> 21 | 21 | 8 + 14 + 21 + 21 = 64 |
| P3 | 80 x 80 x 128 | 16 | 24 -> 24 | 8 -> 43 | 43 | 126 (drawn as 128) |
| P4 | 40 x 40 x 256 | 32 | 48 -> 52 | 16 -> 86 | 82 | 252 (drawn as 256) |
| P5 | 20 x 20 x 512 | 64 | 96 -> 104 | 32 -> 172 | 172 | 512 |

Every row keeps the block shape-preserving: in = out width. That makes it possible to bolt the block
between two layers without changing the rest of the network. This is a different block from the one
used in the November runs, which had fixed 64/104/172/172 branches (total 512) no matter the level,
and then a fusion convolution to get back to the level's channel count.

### 3.3 Reading the text note "YOLO26n Inception OBB Architecture"

This text is a written proposal. It is not on the VM: there is no YAML file, no run folder and no
result for it anywhere under `/home/srikantht`. Treat it as a design idea, not a result.

Its content:

- An oriented-box (OBB) model at nano scale with a P2 level and plain Inception blocks at P2, P3, P4
  and P5. Each block preserves its input shape.
- Shapes at a 2464 x 2048 input (2448 padded to a multiple of 32):
  P2 512 x 616 x 32, P3 256 x 308 x 64, P4 128 x 154 x 128, P5 64 x 77 x 256.
- Branch widths: P2 and P3 16 / 24->26 / 8->43 / 43 (internal concat 128), P4 32 / 48->52 / 16->86 /
  86 (256), P5 64 / 96->104 / 32->172 / 172 (512), then a 1x1 + BatchNorm + SiLU fusion from the concat
  back to C channels. "Fusion" here means a small 1x1 convolution that squeezes the 128/256/512
  concat back down to the level's channel count.
- Four scale outputs feed four separate branches of one OBB head; features from different scales are
  not concatenated at the head.
- Training note: existing frozen split; start from the trained frozen nano weights; the P2 and
  Inception layers start new; 50 further epochs; AdamW; learning rate 0.0001; batch 1 with effective
  batch 8; validate every epoch; choose the best validation mAP50; test never selects the model.

Two contradictions need settling before anyone builds this:

1. **The sketch and the text disagree about the P2/P3 block.** The sketch has channel totals of 32
   (for a 32-channel input) and 64 (for a 64-channel input), with no fusion convolution. The text
   says P2 and P3 both use the same 128-wide internal concat and then a fusion to C. Those are two
   different blocks with different costs.
2. **The text does not say whether a block replaces an existing C3k2 block or sits beside it.** That
   decides the layer numbering, the parameter count and where pre-trained weights go.

### 3.4 What the proposed block costs, in arithmetic you can check

Cost of a convolution = kernel height x kernel width x input channels x output channels, counted per
output position. Multiply by the number of positions to get multiply-adds (MACs). 1 GMAC = 2 GFLOPs.

Example: the P2 5x5 branch in the text is 8 input channels -> 43 output channels. Its weight count is
5 x 5 x 8 x 43 = 8,600. On a P2 map of 512 x 616 = 315,392 positions, that branch alone does
8,600 x 315,392 = 2.71 billion MACs = 5.4 GFLOPs.

Adding every branch plus the fusion for the four text blocks:

| Block (spec widths) | Parameters | GFLOPs |
|---|---:|---:|
| P2 (512 x 616 x 32, concat 128, fusion to 32) | 21,608 | 13.4 |
| P3 (256 x 308 x 64, concat 128, fusion to 64) | 28,680 | 4.5 |
| P4 (128 x 154 x 128, concat 256, fusion to 128) | 113,824 | 4.5 |
| P5 (64 x 77 x 256, concat 512, fusion to 256) | 453,504 | 4.5 |
| **All four** | **617,616** | **26.8** |
| Width-preserving sketch variants (P2 32, P3 128, P4 256, P5 512) | 1,694 + 25,748 + 103,064 + 415,104 | 1.0 + 4.0 + 4.0 + 4.1 |

Why P2 dominates: its map has 4 times the area of P3 and 16 times the area of P4, while the
channels are only 2 times fewer per level. For scale, Ultralytics' official `yolo26n` with a P2
level is 9.6 GFLOPs at 640 px. The 2464 x 2048 input area is about 12.3 times the 640 x 640 area
(2464 x 2048 / 640 / 640), so a rough estimate of the baseline is about 118 GFLOPs. The four spec
blocks add about 27 GFLOPs, roughly 23%, half of it at P2. These are my arithmetic from the
published widths, not a measured runtime.

### 3.5 The attention question

No attention module appears in any YOLO script or YAML under the teammate's `full_image` folder. A
search for CBAM, SE, ECA, coordinate attention, SimAM and similar finds only the September CNN files
(`resnet50_attention.py`, `resnet50_inception_se.py`), not the detector. If the group chat proposed
attention variants, they were not built or run on this VM. The stock YOLO11 backbone does contain
one `C2PSA` attention block at its deepest stage, which is part of the baseline.

---

## 4. What the research says, with examples

Four reviews were run in parallel on 15 December 2026 (model: `mimo-v2.6-flash`). Each opened its
sources on that date. The raw reports are in the session scratch folder
(`yolo_research/task1..4/report.md`). The sections below summarise them; section 8 lists every
source.

### 4.1 Weighted fusion and feature pyramids (the recommendation)

**The idea in one example.** The neck has two maps of the same scene: a fine P2 map (480 x 480) and a
coarser P4 map (120 x 120) that has been upsampled to match. A plain YOLO neck either concatenates
them or adds them with equal weight. A weighted fusion learns a number for each input, for example
"0.7 of the fine map plus 0.3 of the coarse map", and lets training change those numbers.

**Results from primary sources:**

- **EfficientDet (CVPR 2020), the cleanest isolated test.** Same BiFPN topology with and without
  learnable input weights: 43.94 AP -> 44.39 AP, a gain of **+0.45 AP**. The whole BiFPN package
  (which also changes topology, depthwise convolutions and repeats) is +4.1 AP (40.3 -> 44.4), but
  that is a bundle; the weighting alone is the +0.45. The fast-normalised formula
  `O = sum_i (w_i / (eps + sum_j w_j)) * I_i`, with `w_i = ReLU(w_i)`, matches softmax in accuracy
  and runs 1.26 to 1.31 times faster. Source: arXiv 1911.09070, Tables 4, 5, 6.
- **ASFF (arXiv 2019), weighting levels per pixel.** For every output position it computes softmax
  weights across the levels and mixes them. Example: at a pixel in the middle of a tiny defect the
  weights might be 0.15 for P5, 0.25 for P4 and 0.60 for P3; at an empty pixel they could be close to
  equal. With a YOLOv3 baseline at 608 px it gives 40.6 AP against 39.5 AP for concat and 39.3 for a
  plain sum. The small-object slice rises 27.5 vs 25.6 (concat), and large objects do not regress
  (51.0 vs 50.3). It adds about 2 ms at 608 px. Source: arXiv 1911.09516.
- **CARAFE (ICCV 2019)** is a content-aware upsampling operator: instead of repeating the nearest
  value when enlarging a feature map, it predicts a small kernel for each location. Faster R-CNN
  ResNet-50 goes 36.9 -> 38.1 AP (small objects 21.5 -> 22.8) at negligible overhead.

**Caveats.** These are COCO-scale results. COCO "small" means under 32 px at the network input, not
under 10 px. COCO is much larger and visually different from grayscale lens frames. ASFF's 2 ms is at
608 px; a P2 map at 1920 is 480 x 480 (40 times the area of a 76 x 76 map), so its projections are
much heavier here.

**Why my plan uses a weighted concat instead of plain BiFPN or ASFF.** YOLO's fusion nodes are
concats of inputs that do not have the same channel count: in E1, row 21 joins a 128-channel map and
a 256-channel map into 384 channels; row 24 joins 256 and 512 into 768. A weighted *sum* needs a
projection convolution on every input to make the channel counts equal, and that changes every
downstream shape and parameter count. That is what BiFPN and ASFF do. A weighted *concat* simply
multiplies each input group by one learned number and keeps the existing concat: `[1.33*A, 0.67*B]`
instead of `[A, B]`. Same 384 channels, same layers, 12 new scalars, all existing pretrained weights
still load. It is a smaller, less expressive version of the same idea, and it is the cheapest way to
see whether the model wants the fine map to dominate.

### 4.2 Attention mechanisms

**What they do, with one example.** SE (Squeeze-and-Excitation) takes a feature map, averages each
channel over all positions, runs two small dense layers, applies a sigmoid, and multiplies each
channel by its 0 to 1 number. If the "fiber texture" channel is helpful it may get 0.9; an
"unrelated background" channel gets 0.1. ECA does the same with a tiny 1D convolution over channels
(about 80 parameters on ResNet-50). CBAM adds a second, spatial mask: pool the whole map into two
single-channel maps, run a 7x7 convolution and output a per-location 0 to 1 weight. Coordinate
Attention pools rows and columns separately so the mask keeps some position information.

**What the evidence says:**

| Claim | Number | Source |
|---|---|---:|
| Controlled module swap in YOLOv5s on COCO | baseline 56.0/37.2; +CBAM 57.1/37.7; +CA 57.5/38.1; +ECA 57.1/37.6; +EMA 57.8/38.4 (mAP50/mAP50-95) | arXiv 2305.13563, Table 2 |
| Same modules on VisDrone, dense tiny objects | baseline 49.29/30.0; +CBAM 49.40/30.1; +CA 49.30/30.1; +EMA 49.70/30.4 | same table |
| Single-variable CBAM study | YOLOv8 mAP50 +1.82 but mAP50-95 -2.08; YOLOv9 mAP50 -19.0 | Discover Computing 2026, DOI 10.1007/s10791-026-10376-7 |
| SE-family attention in a steel-defect head | NEU-DET YOLOv8n 80.2 -> 82.4 mAP50; 50.5 -> 51.3 mAP50-95 | Sensors 2025, mdpi 25/15/4817 |
| ECA says specifically "more gains for small objects" | Faster R-CNN AP 36.4 -> 38.0, small-object AP 21.8 -> 23.4 | arXiv 1910.03151, Table 5 |
| Scale attention fusion (SAF) on VisDrone, from scratch | YOLOv8n 33.5 -> 35.9 mAP50, 19.5 -> 21.3 mAP50-95 | Sensors 2025, mdpi 25/7/2193 |
| P2 head alone vs plus backbone attention (PCB) | P2 alone mAP50-95 +4.9; attention adds a "slight" further change | Scientific Reports 2023, s41598-023-36854-2 |

**Why it is not the first choice here.** Pooling a 480 x 480 P2 map to one number per channel lets
the background dominate: an 8 px defect covers about 4 of the 230,000 positions. Channel-only gates
will learn "lens texture" channels, not "defect" channels. The tests above also show gains shrinking
on dense tiny-object sets and one architecture where mAP50 went up while mAP50-95 went down. No
study isolates attention at P2/P3 against P4/P5, so the lead's exact placement question is open.

**Our own prior (exploration, not frozen).** In the old crop arena, replacing the C3k2 blocks at
backbone rows 6 and 8 with C2PSA attention lifted mAP50 from 0.2745 to 0.3339 (+0.059) and mAP50-95
from 0.1555 to 0.1692, at 2.66M -> 3.17M parameters. That is a September crop dataset, so it is
history, not a current result. It is a reason to keep attention as a second experiment, not a
promise for the frozen split.

### 4.3 Inception, multi-branch and large-kernel blocks

**The appeal for tiny defects.** A 5x5 branch sees a 5-pixel context and a 3x3 branch a 3-pixel
context on the same high-resolution map, with no pooling step. That sounds exactly right for 8 px
defects.

**What the evidence says:**

- GoogLeNet (CVPR 2015) placed Inception blocks mainly in the higher layers, not at the earliest
  high-resolution layers. The authors gave a memory-efficiency reason and admitted it is not a hard
  rule. Inception-v3 (2016) and Inception-v4/ResNet (2017) added factorised convolutions and
  residual connections. Inception-ResNet found that residual scaling of 0.1 to 0.3 prevents very wide
  residual networks from "dying" during training. arXiv 1409.4842, 1512.00567, 1602.07261.
- Large kernels need an identity shortcut: RepLKNet's 13x13 depthwise convolution reaches 72.53%
  top-1 with a shortcut and 53.98% without. It gains more on dense tasks than classification (COCO
  FCOS 47.0 vs 42.6 AP). arXiv 2203.06717.
- InceptionNeXt (CVPR 2024) rebuilds Inception from channel-split depthwise convolutions: split
  channels, apply 3x3, 1x11 and 11x1 on small groups, keep the rest as identity, add a residual. It
  matches ConvNeXt's accuracy (82.3 vs 82.1 top-1) at 1.6x throughput. arXiv 2303.16900.
- Placement: a clean DCNv2 study on COCO puts deformable conv at c5 = 37.4 AP, c4-c5 = 40.0,
  c3-c5 = 40.4, and finds "no additional improvement" from also changing the stride-4 stage (the P2
  analogue). arXiv 1811.11168.
- The only same-slot comparison found: RFB beats a plain Inception block (80.1 vs 78.4 VOC07 mAP,
  29.7 vs 27.3 COCO minival). RFB uses different dilation rates. arXiv 1711.07767.
- A pyramid matters more than a P2 head alone: FPN's P2-only head is worse than the full pyramid
  (RPN average recall 38.4 vs 56.3). arXiv 1612.03144.

**What happened here.** E3 (Inception-ResNet at P2/P3) fell from 0.483 to 0.345, but stopped at
epoch 18 of 35, so the design and the short schedule are mixed. The older Arena A tried plain
Inception at P5, at P3-P5 and residual A-B-C at P5; all scored below plain YOLO26s (0.356 -> 0.310 to
0.326) with fewer boxes found. The one honest sentence: "this dense design, at this schedule, hurt".
The cost table in 3.4 explains part of why: a dense four-branch block at P2 is expensive and hard to
train at this batch size.

If a multi-branch block is ever tried, the literature favours a depthwise, channel-split,
residual-wrapped form at P3 or P4, not dense Inception at P2. It is not my first run.

### 4.4 Resolution and tiling (the largest lever)

**The geometry.** At 1920 px input the frame is scaled by 0.784, so an 8 px defect becomes 6.3 px.
At stride 4 (P2) that is 1.6 cells; at stride 8 (P3) it is 0.78 cells. A tile cut at native
resolution and fed at native scale keeps the defect at 8 px: 2 cells at P2 and 1 cell at P3. The
defect's area in pixels grows from 40 to 64, an increase of 61%. If the hypothesis "P2/P3 are
signal-starved" is right, tiling is the direct fix.

**How tiling works with an example.** Cut a 2448 x 2048 frame into 1024 x 1024 windows with 20%
overlap (205 px). That gives 3 x 3 = 9 windows (fewer after any black border is cropped). Run the
detector on each window, map the boxes back to the full frame, and merge overlapping detections.
Training does the same: windows at native scale, boxes cropped to the window, and a window with no
box kept as a negative example. The same `tile` argument at training, validation and prediction keeps
the comparison fair. (Ultralytics ships this: docs "High Resolution Tiling".)

**Evidence:**

- SAHI (ICIP 2022): sliced inference alone adds +6.8 AP (FCOS), +5.1 (VFNet), +5.3 (TOOD) on VisDrone
  and xView; adding sliced fine-tuning takes the cumulative gain to +12.7, +13.4 and +14.5 AP.
  arXiv 2202.06934.
- Ultralytics' own benchmarks: tiling beats imgsz=640 by +6.2 to +8.2 mAP across YOLO26 models on
  VisDrone; on DOTA, tile=1024 beats imgsz=4096 by +2.7 to +3.3 mAP at lower time and memory.
  docs.ultralytics.com/guides/high-resolution-tiling/.
- Costs: training roughly 2 to 4 times longer (more windows per picture); validation and prediction
  roughly 2 to 3 times the 44 ms per picture unless tiles are batched.
- In-house: E1's 2464 px fine-tune was flat (mAP50 0.482 vs 0.483; matched IoU +0.004). That run
  started from a 1920-trained checkpoint, trained 15 epochs with no mosaic, and saw one size. It
  tests "a short fine-tune at a larger size", not native-scale tiled sampling with the same recipe.

**Verdict.** This is the biggest expected effect of anything in the literature: roughly +1 to +4
mAP50 and +2 to +6 points of recall on sub-10 px boxes in my reading, with matched IoU expected to
stay flat (it is noise-limited). It does not literally implement "weight the feature maps more"; it
tests the premise underneath. I recommend it as the next run after the weighting test.

### 4.5 Losses and label assignment

**What assignment means, with an example.** The detector proposes thousands of boxes at many
positions. The loss only trains on the ones "assigned" to real defects. Most YOLO versions assign a
prediction when its IoU with the true box is high. For an 8 px box, a 2 px shift drops IoU to 0.60:
the correct prediction can fall below the assignment threshold and receive no training signal. This
is the tiny-box problem in the loss, separate from the architecture.

**Evidence:**

- **NWD (Normalized Wasserstein Distance)** models each box as a 2D Gaussian and measures a smooth
  distance between the two distributions instead of hard IoU. Because the distance changes slowly
  for small boxes, it is less brittle. Reported: +6.7 AP over a standard fine-tuning baseline on
  AI-TOD (mean object size 12.8 px). arXiv 2110.13389. NWD plus ranking assignment: +4.3 AP on
  AI-TOD-v2, ISPRS 2022, arXiv 2206.13996.
- **RFLA** (ECCV 2022) assigns positives by receptive-field distance: FCOS 12.0 -> 13.3 mAP, Faster
  R-CNN 11.1 -> 21.1, DetectoRS 14.8 -> 24.8 on AI-TOD. arXiv 2208.08738. The authors say their
  code is not generic and warn against other datasets.
- P2 and assignment add: FCOS with a P2 head 12.6 -> 15.4 mAP; with P2 plus RFLA 16.3. (RFLA repo
  results table.)
- Both NWD and RFLA are MMDetection implementations for anchor-based detectors. YOLO11 uses
  task-aligned assignment (TAL); porting is a code project, not a config flag. YOLO26 already has a
  small-target-aware assignment (STAL), but our base is YOLO11m. Ultralytics loss code pools the
  levels before applying the loss: there is no per-level knob for "weight P2 more".
- The IoU-family losses are weak bets: CIoU is already the loss, DFL is already in YOLO11 (removed
  in YOLO26 for L1), SIoU and Wise-IoU are arXiv-only with no tiny-object results, and E1's
  fine-tune at 2464 px was flat.

**Verdict.** Queue NWD/RFLA as a later experiment if the resolution test shows the level is
signal-limited but not enough. Not the first run.

### 4.6 The label-noise ceiling, and why "better IoU" is hard

The arithmetic in section 1.4 is the whole argument. With 4-5 px of annotator noise on an 8 px box,
two correct drawings of the same defect can disagree at IoU 0.5 or below. The high-IoU half of
mAP50-95 (0.75 to 0.95) asks the model to be more precise than the labels. This does not mean
accuracy is hopeless; it means:

- Quote mAP50 as the headline and treat mAP50-95 as secondary.
- Matched IoU of 0.825 is already near what the labels support on matched boxes; a change of +0.01 in
  matched IoU is not a meaningful target.
- A cheap future measurement: have a second annotator draw about 150-200 test boxes and report the
  mean overlap between the two humans. That gives the ceiling directly, with no GPU time.

### 4.7 What the literature cannot answer

- No published study isolates "weight P2/P3/P4 more in a YOLO for sub-10 px defects". All transfer
  evidence is from COCO, VOC and aerial datasets where "small" means 20 to 40 px.
- No controlled study isolates attention at P2/P3 against P4/P5.
- No clean published ablation of "add P2, keep P3-P5, change nothing else" on industrial defects.
  The two VisDrone papers from one group disagree in sign (+3.3 bundled, -2.5 when P5 is removed).
- No seed-variance measurement exists for this detector line.
- Contact-lens tiny-defect detection has almost no learned-detector literature with public numbers.

---

## 5. The one run I recommend: E4 high-resolution-weighted fusion

### 5.1 The change in one picture

E1's neck has six points where two maps are concatenated:

| Row | Level | Two inputs | Which one comes from the higher-resolution source |
|---|---|---|---|
| 12 | P4 top-down | upsampled P5, backbone P4 | backbone P4 |
| 15 | P3 top-down | upsampled P4, backbone P3 | backbone P3 |
| 18 | P2 top-down | upsampled P3, backbone P2 | backbone P2 |
| 21 | P3 bottom-up | downsampled P2 (from the P2 head), P3 path | the P2 path |
| 24 | P4 bottom-up | downsampled P3, P4 path | the P3 path |
| 27 | P5 bottom-up | downsampled P4, P5 | the P4 path |

A plain concat writes `out = [A, B]` (channels add). My change is a `WConcat` module:

```
w = ReLU(raw)                     # one raw number per input, 2 numbers per join
wn = 2 * w / (sum(w) + 1e-4)      # normalised so that equal numbers give 1.0 each
out = concat(wn[0] * A, wn[1] * B, dim=1)
```

Initialise the high-resolution input's raw weight at 1.0 and the other at 0.5. At start that is
`[1.33*A, 0.67*B]`: the fine map contributes twice as much as the coarse one. Training then moves the
12 numbers (2 per join x 6 joins). Example: if after training the P2 join's weights are 0.8 (fine)
and 0.2 (coarse), the model has chosen a 4:1 emphasis on the P2 lateral; if they settle at 0.5/0.5,
it chose to ignore the prior.

### 5.2 What stays exactly the same

- The backbone, the C3k2 blocks, the neck layers, the number of layers, the channel counts and the
  detection head inputs `[19, 22, 25, 28]`.
- P5 stays a detection level. Nothing is removed. The lead's "P2, P3, P4 and P2, P3, P4, P5" is read
  as level weighting, not as dropping P5. A P2-only or P2-replaces-P5 head is worse in the evidence.
- Loss, labels, data split, augmentation, schedule, seed, input size: identical to E1.
- Parameters: +12. FLOPs: effectively unchanged (12 extra scalar multiplies). Speed: unchanged.
- Pre-trained COCO weights for every existing layer still match by name; only the 12 new numbers
  start fresh.

### 5.3 Why this and not the other candidates

| Option | Expected effect on this dataset | Cost and risk | Decision |
|---|---|---|---|
| **WConcat (this plan)** | +0.3 to +1.0 mAP50 (BiFPN isolated +0.45 AP, ASFF +1.1 AP over concat) | 12 scalars, no shape change, 22 h train | **run now** |
| Tiling at native scale | +1 to +4 mAP50, +2 to +6 recall under 10 px | 2-4x train time, 2-3x inference, different hypothesis | next run |
| Attention at P2/P3/P4 | +0.5 to +1.5 mAP50, uncertain; dense tiny-object studies show near-zero | cheap; evidence mixed, placement unstudied | second candidate |
| ASFF per-pixel fusion | +1 to +2 mAP50; strongest small-object evidence | projections at 480 x 480, heavier; medium risk | follow-up if WConcat moves |
| Inception P2-P4 / P2-P5 | likely negative here; three prior negatives | P2 block alone 13.4 GFLOPs; needs control | not recommended |
| NWD / RFLA assignment | +1 to +3 points if it ports | MMDetection code, no YOLO/TAL port | later |

### 5.4 Protocol (same as E1, so the result is comparable)

| Item | Setting |
|---|---|
| Arena | frozen 8-class split, same as E1: `P2_BB P2_BC P3_FM P2_WP P3_FIB P3_EP P3_HE P1_SG` |
| Train / validation / test | original + augmented train / original val / original test (2,071 test pictures) |
| Input size | 1920 |
| Epochs / batch / seed | 50 / 4 / 42 |
| Augmentation | `hsv_h=0`, `hsv_s=0`, `mosaic=0.5`, `close_mosaic=15` |
| Learning rate | cosine, automatic optimizer (same as E1) |
| Initialisation | `yolo11m.pt` the same way E1 did it |
| Library | pin ultralytics 8.4.208, the version in the YOLO virtualenv used for E1 |
| Hardware | the A100; about 22 hours (E1's 50 epochs took 78,371 s) |
| Data location | build our own copy under `/home/pranayp` from the frozen store; read the teammate's home only |

The team's arena is not the same as our OOI7 detector arena (YOLO26n at 1280 gave mAP50 0.4958 /
mAP50-95 0.2529 on a different test population). Do not mix the two.

### 5.5 Evaluation and what would count as an answer

- Re-score E1's saved best checkpoint with the evaluation script first and require it to reproduce
  0.4834 / 0.2716 / 0.8248 / 74.2% exactly. The same script then scores the new model.
- Report for E4: mAP50, mAP50-95, per-class AP, matched IoU, boxes found, the six learned weight
  pairs, recall by native box size (<10, 10-20, >20 px), and a paired bootstrap over test pictures
  (10,000 resamples, 95% confidence interval).
- **Success** means mAP50 and mAP50-95 rise above E1, no class collapses, and the learned weights
  move toward the high-resolution input.
- **Flat with unchanged weights** means the model already had the freedom to reweight these inputs
  and chose not to. That is a real answer about the lead's premise, not a failed run.
- **Weights moving the opposite way** is also a finding: the data prefers the coarse input.
- Single seed. Treat a change smaller than about 1.5 mAP50 points as inconclusive until a second
  seed exists. The dataset has not had a noise-floor measurement.

---

## 6. Proofs to collect before any GPU training

These gates are cheap (minutes, no GPU for most) and each catches a known failure.

1. **YAML diff against E1.** Only rows 12, 15, 18, 21, 24, 27 change (`Concat` -> `WConcat`). Top-level
   keys (`nc`, `scales`) are identical, all layer references point inside the model, the layer count
   is unchanged.
2. **Build both models without training.** Parameters differ by exactly 12. The detection head
   (its `reg_max`, children and inputs `[19, 22, 25, 28]`) and the layer type list are identical to
   E1. In Ultralytics 8.4, read the head object and its children, not just the YAML text.
3. **Load the pretrained weights.** `YOLO(fork).load("yolo11m.pt")` must transfer the same number of
   tensors as E1 did; only the 12 new scalars are new. A change that silently rebuilds a different
   head would show up here.
4. **One-epoch smoke test** at the real batch size. No NaN, and the first row of `results.csv` shows
   the expected learning rate (auto optimizer is known to discard a stated lr0, so read the actual
   value).
5. **Dataset verifier.** Every split row resolves to an image. Every label file has five fields and
   in-range boxes. Per-class picture and box counts equal the frozen source. Image and label stems
   match. No image is in two splits. Record the md5 of the split and label tables.
6. **Evaluation parity.** The E1 checkpoint reproduces its four published numbers on our evaluation
   path before training starts. If it does not, fix the harness first.

---

## 7. Glossary

| Term | Plain meaning |
|---|---|
| **Arena** | One dataset plus one set of rules (split, epochs, input size) used for a comparison. Numbers from different arenas are not comparable. |
| **Frozen split** | A train/validation/test assignment that has been fixed and published; nobody re-splits it. |
| **Exploration vs frozen** | Everything before 17 November 2026 was exploration; its numbers describe the method but are not quoted as results on the frozen split. |
| **Backbone / neck / head** | The feature extractor; the part that mixes resolutions; the part that outputs boxes and classes. |
| **Feature map** | The grid of numbers a layer produces. Size is height x width x channels. |
| **Stride / P2-P5** | How many input pixels one grid cell covers: P2 = 4, P3 = 8, P4 = 16, P5 = 32. |
| **Channels** | The number of feature "kinds" at a position (colour-like responses the model learned). P2 has few, P5 has many. |
| **mAP50** | Detection score: a hit needs the right class and IoU of at least 0.50; averaged over classes and confidence. |
| **mAP50-95** | The same averaged over IoU thresholds 0.50, 0.55, ..., 0.95. Sensitive to label noise on tiny boxes. |
| **AP** | Average precision for one class: area under the precision-recall curve. mAP is the mean over classes. |
| **IoU** | Overlap between a predicted box and the true box: intersection / union. |
| **Matched IoU** | Average IoU of true boxes that got a matched box (same class, IoU >= 0.5, confidence >= 0.25). It hides misses. |
| **Boxes found** | Share of true boxes that have a same-class predicted box at IoU >= 0.5 and confidence >= 0.25. |
| **Precision / recall / F1** | Of predicted boxes, how many are right; of true boxes, how many were found; their harmonic mean. |
| **NMS** | Non-maximum suppression: remove duplicate overlapping boxes by keeping the most confident. The IoU threshold is a tuning knob. |
| **Confidence** | The model's score for a box; a cut filters low scores. |
| **Latency** | Time per picture, milliseconds. |
| **Parameters** | Number of learned numbers in the model (millions, M). |
| **GFLOPs / GMAC** | Compute per forward pass: billions of floating-point operations / multiply-adds. 1 GMAC = 2 GFLOPs. |
| **Epoch** | One full pass over the training pictures. |
| **Batch** | Number of pictures processed before one weight update. |
| **Seed** | Random number seed; a second seed repeats the experiment with different randomness to estimate noise. |
| **Noise floor** | The size of the random variation between two identical runs with different seeds; deltas smaller than this are not findings. |
| **Mosaic** | An augmentation that pastes four pictures into one. It makes objects smaller, and it is turned off for the final N epochs (`close_mosaic`). |
| **COCO pre-trained** | Weights learned on a large general image dataset; the starting point that makes small-data training work. |
| **YOLO11n / s / m** | Size tiers of the YOLO11 family: nano, small, medium (more parameters, slower, stronger). |
| **OBB / AABB** | Oriented (rotated) boxes with an angle / axis-aligned boxes. Different labels, different score. |
| **FPN / PAN** | Feature pyramid network (top-down mixing) / path aggregation network (adds a bottom-up path). The YOLO neck is FPN plus PAN. |
| **Concat** | Join two feature maps along the channel axis; channel counts add. |
| **Weighted fusion** | Combining inputs with learned weights instead of equally. BiFPN uses a weighted sum, ASFF uses per-pixel softmax weights. |
| **Attention** | Learned 0 to 1 multipliers on channels (SE, ECA) or positions (CBAM spatial, Coordinate Attention), so useful parts are amplified. |
| **Inception block** | Parallel 1x1, 3x3, 5x5, and pool branches concatenated; sees several context sizes at the same position. |
| **SAHI / tiling** | Cut a large picture into native-resolution windows, detect on each, merge boxes back. Restores small-defect size at the cost of more windows. |
| **NWD / RFLA** | Alternative ways to assign predicted boxes to tiny true boxes, using a smooth Gaussian distance / receptive-field distance instead of strict IoU. |
| **TAL / STAL / DFL** | Task-aligned label assignment (YOLO11), small-target-aware assignment (YOLO26), Distribution Focal Loss (box-bin loss in YOLO11; removed in YOLO26). |
| **Optimizer auto** | Ultralytics chooses AdamW or MuSGD and the learning rate itself; a stated `lr0` may be ignored. Always read the `lr` column of `results.csv`. |
| **Single seed** | One training run per configuration. Every frozen YOLO arm so far is single seed. |

---

## 8. Sources

Every URL was opened on 15 December 2026. Peer-reviewed or official documentation unless marked
preprint or docs.

**Feature weighting and fusion**
1. Tan, Pang, Le. EfficientDet, CVPR 2020. https://arxiv.org/abs/1911.09070
2. Liu, Huang, Wang. ASFF, arXiv 2019. https://arxiv.org/abs/1911.09516
3. Wang et al. CARAFE, ICCV 2019. https://arxiv.org/abs/1905.02188
4. Liu et al. PANet, CVPR 2018. https://arxiv.org/abs/1803.01534
5. Dai et al. Dynamic Head, CVPR 2021. https://arxiv.org/abs/2106.08322
6. Ultralytics model YAML guide. https://docs.ultralytics.com/guides/model-yaml-config/

**Attention**
7. Hu et al. Squeeze-and-Excitation, CVPR 2018. https://arxiv.org/abs/1709.01507
8. Woo et al. CBAM, ECCV 2018. https://arxiv.org/abs/1807.06521
9. Wang et al. ECA-Net, CVPR 2020. https://arxiv.org/abs/1910.03151
10. Hou et al. Coordinate Attention, CVPR 2021. https://arxiv.org/abs/2103.02907
11. Ouyang et al. EMA, ICASSP 2023. https://arxiv.org/abs/2305.13563
12. Ghosh & Singh, CBAM ablation in YOLOv8/v9, Discover Computing 2026.
    https://link.springer.com/article/10.1007/s10791-026-10376-7
13. Xia et al. GCC-YOLO, Scientific Reports 2023. https://www.nature.com/articles/s41598-023-36854-2
14. Wang et al. MBDNet-Attention-YOLO, Sensors 2025. https://www.mdpi.com/1424-8220/25/15/4817
15. Wei et al. RFAG-YOLO, Sensors 2025. https://www.mdpi.com/1424-8220/25/7/2193
16. Xu et al. SRTSOD-YOLO, Remote Sensing 2025. https://www.mdpi.com/2072-4292/17/20/3414

**Inception, multi-branch, large kernels**
17. Szegedy et al. GoogLeNet, CVPR 2015. https://arxiv.org/abs/1409.4842
18. Szegedy et al. Inception-v3, CVPR 2016. https://arxiv.org/abs/1512.00567
19. Szegedy et al. Inception-v4 / Inception-ResNet, AAAI 2017. https://arxiv.org/abs/1602.07261
20. He et al. Deep Residual Learning, CVPR 2016. https://arxiv.org/abs/1512.03385
21. Ding et al. RepLKNet, CVPR 2022. https://arxiv.org/abs/2203.06717
22. Yu et al. InceptionNeXt, CVPR 2024. https://arxiv.org/abs/2303.16900
23. Chen et al. DeepLabv3, arXiv 2017. https://arxiv.org/abs/1706.05587
24. Zhu et al. DCNv2, arXiv 2018. https://arxiv.org/abs/1811.11168
25. Liu et al. RFBNet, ECCV 2018. https://arxiv.org/abs/1711.07767
26. Lin et al. FPN, CVPR 2017. https://arxiv.org/abs/1612.03144
27. Wang et al. YOLOv7, CVPR 2023. https://arxiv.org/abs/2207.02696

**Resolution, tiling, loss and labels**
28. Akyon et al. SAHI, ICIP 2022. https://arxiv.org/abs/2202.06934
29. Ultralytics High Resolution Tiling. https://docs.ultralytics.com/guides/high-resolution-tiling/
30. Wang et al. Normalized Gaussian Wasserstein Distance (NWD), arXiv 2021.
    https://arxiv.org/abs/2110.13389
31. Xu et al. NWD / AI-TOD-v2, ISPRS 2022. https://arxiv.org/abs/2206.13996
32. Xu et al. RFLA, ECCV 2022. https://arxiv.org/abs/2208.08738
33. Ultralytics YOLO Performance Metrics. https://docs.ultralytics.com/guides/yolo-performance-metrics/
34. Ultralytics YOLO Data Augmentation. https://docs.ultralytics.com/guides/yolo-data-augmentation/
35. Gao et al. YOLO11 weld defects (P2, SIoU), Sensors 2026. https://doi.org/10.3390/s26134144
36. LAF-YOLOv10 (preprint 2026). https://arxiv.org/abs/2602.13378
37. LAF-YOLOv10 stress test (preprint 2026). https://arxiv.org/abs/2609.14560
38. Wang et al. YOLO26-p2 official config.
    https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/cfg/models/26/yolo26-p2.yaml

**In-house sources (read only, VM)**
39. Teammate's JSON/CSV outputs under `/home/srikantht/scripts/models/full_image/ooi_aug_compare_runs/`
    (`test_metrics_*.json`, `per_class_iou_*.json`, `E1_inference_tuning.json`, `OBB_eval_nms.json`).
40. `/home/srikantht/scripts/models/full_image/report/make_results_docx.py` (Arena A table).

---

## Appendix A: every result number in one place

### A.1 Frozen 8-class arena (test = 2,071 pictures, 18,300 boxes, 1920 px, 50 epochs)

| Model | mAP50 | mAP50-95 | Matched IoU | Boxes found | ms/pic |
|---|---:|---:|---:|---:|---:|
| orig YOLO11n | 0.4263 | 0.2114 | 0.7832 | 68.9% | 34.2 |
| aug YOLO11n | 0.4424 | 0.2262 | 0.7870 | 67.3% | 20.5 |
| E1 YOLO11m-P2 | 0.4834 | 0.2716 | 0.8248 | 74.2% | 43.8 |
| E2 ConvNeXt-T-P2 | 0.4979 | 0.2771 | 0.8210 | 77.4% | 142.9 |
| E3 YOLO11m-P2-IR | 0.3452 | 0.1844 | 0.8181 | 67.7% | 94.0 |
| E1 fine-tune 2464 | 0.4817 | 0.2621 | 0.8292 | 73.1% | 99.8 |
| E1 inference-tuned | 0.4920 | 0.2725 | 0.8251 | 71.7% | 37.6 |
| E1 + OBB | 0.6514 | 0.4510 | 0.7839 | 79.1% | 38.8 |

Notes: "Boxes found" and "Matched IoU" are the teammate's matched-box counts at confidence 0.25,
not the Ultralytics precision/recall at the best-F1 confidence. The OBB row is scored against
rotated labels; its custom NMS evaluation gives 0.6017 / 0.3075. Against upright labels the OBB
boxes give mean IoU 0.7335 (E1: 0.8242). The "E1 inference-tuned" row is the tuned operating point
(its boxes-found figure is lower because the per-class cuts favour precision).

### A.2 Older 7-class arena (test = 1,389 pictures, 7,545 boxes, 1920 px, 65 epochs)

| Model | mAP50 | mAP50-95 | P | R | IoU of found | Found |
|---|---:|---:|---:|---:|---:|---:|
| YOLO26-s plain | 0.356 | 0.191 | 0.437 | 0.384 | 0.800 | 74.4% |
| ResNet50 + A-B-C at P5 (repaired) | 0.326 | 0.166 | 0.489 | 0.350 | 0.795 | 76.8% |
| YOLO26-s + A-B-C at P5 | 0.326 | 0.174 | 0.389 | 0.383 | 0.795 | 70.2% |
| YOLO11-n | 0.317 | 0.175 | 0.384 | 0.351 | 0.798 | 74.8% |
| YOLO26-s + 1 Inception at P5 | 0.315 | 0.174 | 0.374 | 0.343 | 0.801 | 66.0% |
| YOLO26-s + Inception at P3, P4, P5 | 0.310 | 0.162 | 0.435 | 0.331 | 0.795 | 64.6% |
| YOLO26-m (older split) | 0.308 | 0.162 | 0.376 | 0.347 | 0.801 | 61.6% |
| ResNet50 + 1 Inception at P5 | 0.281 | 0.135 | 0.316 | 0.319 | 0.790 | 56.9% |
| ResNet50 + 3 Inception at P5 | 0.253 | 0.128 | 0.316 | 0.308 | 0.789 | 57.9% |
| ResNet50, no Inception | 0.253 | 0.124 | 0.327 | 0.329 | 0.790 | 54.7% |

### A.3 Key in-house numbers

- E1 matched IoU 0.8248, boxes found 74.2%, 43.8 ms/pic, best validation epoch 45.
- E1 weak classes: P3_FIB 38.1% found, P3_EP 43.7%, P3_FM 52.6%, P2_BC 55.3%, P1_SG 0%.
- E1 fine-tune at 2464: mAP50 0.4817 vs 0.4834, mAP50-95 0.2621 vs 0.2716, IoU 0.8292 vs 0.8248.
- Exploration attention prior (crop arena, not frozen): mAP50 0.2745 -> 0.3339, params 2.66M ->
  3.17M.
- E3 cost: four Inception-ResNet blocks, 35-epoch cap, stopped at epoch 18.

### A.4 Cheat sheet of the literature numbers quoted most often

| Finding | Number |
|---|---|
| BiFPN weighted fusion only (same topology) | +0.45 AP (43.94 -> 44.39) |
| ASFF vs concat | +1.1 AP; small-object AP +1.9 |
| Attention isolated in YOLO | +0.4 to +2.4 mAP50; dense tiny objects +0.01 to +0.41 |
| CBAM controlled study | YOLOv8 +1.82 mAP50, -2.08 mAP50-95; YOLOv9 -19.0 mAP50 |
| RFB vs plain Inception (same slot) | 80.1 vs 78.4 VOC07 mAP |
| DCNv2 placement | c5 37.4, c4-c5 40.0, c3-c5 40.4 AP; stride-4 adds nothing |
| SAHI sliced inference / fine-tuning | +6.8 AP / +12.7 to +14.5 AP |
| Ultralytics tiling vs imgsz 640 | +6.2 to +8.2 mAP |
| NWD / RFLA on AI-TOD | +6.7 AP / +4.0 AP |
| Official P2 weight transfer | 360 of 902 tensors |
| Official YOLO26n-P2 compute at 640 | 9.6 GFLOPs (vs 6.2 without P2) |
| Our spec Inception blocks (four levels) | 617,616 params, 26.8 GFLOPs |
