---
title: Tiny-defect YOLO evidence review - feature weighting, attention, Inception blocks and resolution
date: 2026-12-15
type: report
status: active
where: docs/research/yolo_tiny_defect_evidence_20261215.md
---

# Tiny-defect YOLO evidence review

Four parallel literature reviews were run on 2026-12-15 against the problem in
`docs/research/yolo_frozen_audit_20261215.md`: 2448 x 2048 grayscale contact-lens frames, median defect
box about 8 px (64% under 10 px), up to 93 boxes per image, 8 classes, YOLO11m-P2 at 1920 px input as
the current best frozen-arena model (mAP50 0.483, mAP50-95 0.272, matched IoU 0.825, 74.2% boxes
found). Each review opened its cited pages on 2026-12-15; the four raw reports are kept in the
session scratch folder (`yolo_research/task1..4/report.md`) and are not committed.

What the literature says, what it does not say, and what it implies for one run.

## 1. Bottom line

| Lever | Best isolated evidence | Plausible effect on FMD (inference) | Cost / risk | Verdict |
|---|---|---|---|---|
| Learned weighting of existing fusion inputs (BiFPN fast-normalized weights) | +0.45 AP on COCO (EfficientDet Table 5, same topology) | +0.3 to +1.0 mAP50 | a few scalars, no shape change; low | **recommended one run** |
| ASFF per-pixel level weights | +1.1 AP over concat, +1.9 AP on small objects (COCO, YOLOv3) | +1 to +2 mAP50 | medium-high at 1920 (projections on 480x480 maps); medium risk | strong follow-up, too heavy for a first run |
| Attention at P2/P3/P4 | +0.4 to +2.4 mAP50 isolated in YOLO across studies; +0.01 to +0.41 on dense tiny VisDrone | +0.5 to +1.5 mAP50 | cheap; implementation low risk | second-ranked; evidence mixed and placement unstudied |
| Inception / dense multi-branch blocks at P2-P5 | only one-shot comparisons: RFB beats plain Inception (80.1 vs 78.4 VOC07); DCNv2 placement says stride-4 stage adds nothing | negative (team already measured 0.483 -> 0.345; Arena A 0.356 -> 0.310-0.326) | high FLOPs at P2; training instability | not recommended; do not repeat |
| Native-scale tiled training + validation | +6.8 AP sliced inference, +12.7 to +14.5 with fine-tuning (SAHI); Ultralytics tiling +6.2 to +8.2 mAP over 640 | +1 to +4 mAP50, +2 to +6 points recall under 10 px | 2-4x train time, 2-3x val latency; low-medium risk | biggest lever, different hypothesis; next run |
| NWD / RFLA / scale-adaptive loss and assignment | NWD +6.7 AP AI-TOD; RFLA +4.0 AP; RFLA+P2 +2.8 over FCOS P2 | +1 to +3 points if ported | no YOLO/TAL port; MMDetection code; high risk | queue as experiment 2+ |
| IoU-family losses (SIoU, Wise-IoU) | COCO-scale / arXiv-only; no tiny-object validation | flat | low | skip (E1 2464 fine-tune was already flat) |

## 2. Feature weighting and fusion

The direct interpretation of the lead's "give higher dimension feature map more weightage" is a
learnable weight on the existing fusion inputs.

| Claim | Number | Source | Caveat |
|---|---|---|---|
| Learnable per-input weights alone, same BiFPN topology | 43.94 -> 44.39 AP (+0.45) | Tan et al., EfficientDet, CVPR 2020, https://arxiv.org/abs/1911.09070 Table 5 | COCO; per-node scalars |
| Whole BiFPN package (topology + depthwise + repeats + weights) | 40.3 -> 44.4 AP; weights are only +0.45 of that | same, Table 4 | do not credit the package to weights |
| Fast-normalized fusion vs softmax | -0.01 to -0.11 AP, 1.26-1.31x faster | same, Table 6 | cheap formula is enough |
| ASFF per-pixel softmax over levels vs concat | 40.6 vs 39.5 AP; AP-small 27.5 vs 25.6; large objects preserved (51.0 vs 50.3) | Liu et al., ASFF, https://arxiv.org/abs/1911.09516 | YOLOv3@608 baseline includes BoF; COCO small = <32 px |
| ASFF on RetinaNet R50 | 35.9 -> 37.4 AP | same, Table 5 | +1.0 to +1.5 AP is the transferable ballpark |
| CARAFE content-aware upsampling in FPN | Faster R-CNN R50 36.9 -> 38.1 AP, AP-small 21.5 -> 22.8 | Wang et al., ICCV 2019, https://arxiv.org/abs/1905.02188 | upsampling quality, not level weight |
| P2 head alone in a PCB defect ablation | mAP50-95 +4.9 | Xia et al., Sci Rep 2023, https://www.nature.com/articles/s41598-023-36854-2 | bundled with later steps; attention's isolated delta not printed |
| P2 added in a 4-component bundle | +3.3 mAP50 (3 seeds) | LAF-YOLOv10, arXiv 2026, https://arxiv.org/abs/2602.13378 | bundled |
| P2 replacing P5 in isolation | -2.5 mAP50, plus -2.5 interaction penalty | stress test, https://arxiv.org/abs/2609.14560 | removes P5; same research line, opposite sign |
| Official P2 config, weight transfer | `yolo26n-p2.yaml` + `yolo26n.pt` loads 360/902 tensors | Ultralytics docs, https://docs.ultralytics.com/guides/model-yaml-config/ | bottom-up path and head start random |

Design notes from the review:

- **Fast-normalized fusion formula** (EfficientDet, verified full text):
  `O = sum_i [w_i / (eps + sum_j w_j)] * I_i`, with `w_i = ReLU(w_i)`; softmax is equivalent in
  accuracy and slower.
- **In YOLO the fusion nodes are Concats with heterogeneous channel counts** (for E1: rows 12, 15,
  18, 21, 24, 27; e.g. row 21 joins 128 and 256 channels). A weighted sum therefore needs 1x1
  projections and changes channel shapes; a cheap alternative is a weighted concat that scales each
  input group by a learned scalar and keeps the existing concat. That preserves all shapes and
  pre-trained tensors. It is the change proposed in the plan.
- **Do not remove P5.** Every P2-only or P2-replaces-P5 row in the evidence is worse than keeping
  the full pyramid; the lead's "P2, P3, P4 and P2, P3, P4, P5" is read as level weighting, not level
  removal.
- **ASFF costs more at 1920 than at COCO scale.** Its published overhead is 2 ms at 608 px input;
  the stride-4 map at 1920 is 480x480 (40x the area of a 76x76 map), so the projection branches are
  a substantial addition, not a scalar.

## 3. Attention

| Claim | Number | Source | Caveat |
|---|---|---|---|
| Controlled module swap in YOLOv5s (COCO) | baseline 56.0/37.2 mAP50/mAP50-95; +CBAM 57.1/37.7; +ECA 57.1/37.6; +CA 57.5/38.1; +EMA 57.8/38.4 | Ouyang et al., EMA, ICASSP 2023, https://arxiv.org/abs/2305.13563 Table 2 | single run, 640 px, attention in backbone |
| Same modules on VisDrone (dense small objects) | tiny-head baseline 49.29/30.0; +CBAM 49.40/30.1; +CA 49.30/30.1; +EMA 49.70/30.4 | same, Table 2 | gains collapse to +0.01..+0.41 mAP50 |
| CBAM in YOLOv8 vs YOLOv9, single-variable | YOLOv8 mAP50 +1.82 but mAP50-95 -2.08; YOLOv9 mAP50 -19.0 | Ghosh & Singh, Discover Computing 2026, https://link.springer.com/article/10.1007/s10791-026-10376-7 | one dataset, single seed |
| CBAM cost when inserted at many stages | YOLOv8 +32% params, +4.5% latency; YOLOv9 +92% params | same | sparse insertion is a small fraction |
| SE-family attention in a neck/head on NEU-DET | YOLOv8n 80.2 -> 82.4 mAP50, 50.5 -> 51.3 mAP50-95 | Wang et al., Sensors 2025, https://www.mdpi.com/1424-8220/25/15/4817 | one ablation row, single seed |
| ECA: larger gain on small objects | Faster R-CNN R50 36.4 -> 38.0 AP, AP-small 21.8 -> 23.4 | Wang et al., ECA-Net, https://arxiv.org/abs/1910.03151 Table 5 | not YOLO |
| Scale-attention fusion (SAF) on VisDrone | YOLOv8n 33.5 -> 35.9 mAP50, 19.5 -> 21.3 mAP50-95 | Wei et al., Sensors 2025, https://www.mdpi.com/1424-8220/25/7/2193 | from-scratch training, 5-row ablation |
| P2 head alone vs +backbone attention (PCB) | P2 alone mAP50-95 +4.9; attention "slight" further change | Xia et al., Sci Rep 2023, https://www.nature.com/articles/s41598-023-36854-2 | table is an image; not isolated |
| P2 branch weight transfer | 360/902 tensors | Ultralytics docs | as above |

Review conclusions:

- Isolated attention in YOLO gives roughly **+0.4 to +2.4 mAP50 and +0.2 to +1.8 mAP50-95**;
  on dense tiny objects the effect shrinks to near zero. Effects are architecture- and
  metric-dependent (one controlled CBAM study reversed on mAP50-95).
- **No controlled study isolates attention at P2/P3 against P4/P5.** The lead's placement question
  is not answered by the literature.
- A GAP-based channel gate at a 480x480 P2 map sees an 8 px defect in about 4 of 230k pooled
  cells; channel-only attention is likely background-driven at this size. Spatial / coordinate /
  scale attention is a better fit, if attention is tried.
- Our own only attention evidence (pre-frozen, not quotable on the frozen set):
  YOLO11n-OBB crop arena, C2PSA in place of C3k2 at backbone rows 6 and 8 gave mAP50 0.2745 ->
  0.3339 (+0.059) and mAP50-95 0.1555 -> 0.1692 at 2.66M -> 3.17M params. It remains an
  exploration prior, not a result.

## 4. Inception, multi-branch and large-receptive-field blocks

| Claim | Number | Source | Caveat |
|---|---|---|---|
| GoogLeNet Inception | ILSVRC'14 classification 6.67% top-5; detection 43.9% (ensemble, external data) | Szegedy et al., CVPR 2015, https://arxiv.org/abs/1409.4842 | 2014 setting |
| GoogLeNet put Inception only at higher layers | qualitative: "beneficial to start at higher layers" | same | memory reason, not an ablation |
| Inception-v4 / Inception-ResNet | residuals train faster; residual scaling 0.1-0.3 prevents "network died" at >1000 filters | Szegedy et al., AAAI 2017, https://arxiv.org/abs/1602.07261 | classification |
| RepLKNet: shortcut required | 13x13 depthwise: 72.53 vs 53.98 top-1 with vs without shortcut | Ding et al., CVPR 2022, https://arxiv.org/abs/2203.06717 | classification |
| RepLKNet: large kernels help dense tasks | COCO FCOS 47.0 vs 42.6 AP | same | backbone swap, not YOLO |
| InceptionNeXt: channel-split depthwise Inception | 82.3 vs 82.1 top-1, 1.6x throughput; removing a band branch -0.4 | Yu et al., CVPR 2024, https://arxiv.org/abs/2303.16900 | classification/segmentation, no detection |
| DCNv2 placement: early stage adds nothing | dconv@c5 37.4, c4-c5 40.0, c3-c5 40.4 AP; adding stride-4 (P2 analogue) "no additional improvement" | Zhu et al., 2018, https://arxiv.org/abs/1811.11168 | two-stage COCO |
| RFB beats plain Inception in the same slot | VOC07 80.1 vs 78.4 mAP; COCO minival 29.7 vs 27.3 | Liu et al., ECCV 2018, https://arxiv.org/abs/1711.07767 | SSD VGG16 |
| RFB swap in a YOLOv7 defect model (bundled) | mAP50 +1.6 | Wang et al., 2025, https://arxiv.org/abs/2502.07179 | RFB + attention + WIoU together |
| FPN: P2-only head worse than full pyramid | RPN AR@1k 56.3 full vs 38.4 P2-only; P2-only AP 33.4 vs 33.9 | Lin et al., CVPR 2017, https://arxiv.org/abs/1612.03144 | two-stage |
| Our own Inception runs | E3 (Inception-ResNet on P2/P3): 0.483 -> 0.345, stopped at epoch 18; Arena A P5-only/P3-P5: 0.356 -> 0.310-0.326 | audit doc / VM | single run, E3 early-stopped |

Cost estimate of the sketched Inception blocks (computed here from the branch widths and the
2464 x 2048 shapes in the group-chat spec; k^2 * Cin * Cout per pixel, BN params included):

| Block | Params | GFLOPs (2 x MACs) |
|---|---:|---:|
| Spec P2 512x616x32, internal 128 -> fusion 32 | 21,608 | 13.4 |
| Spec P3 256x308x64, internal 128 -> fusion 64 | 28,680 | 4.5 |
| Spec P4 128x154x128, internal 256 -> fusion 128 | 113,824 | 4.5 |
| Spec P5 64x77x256, internal 512 -> fusion 256 | 453,504 | 4.5 |
| All four (spec) | 617,616 | 26.8 |
| Width-preserving sketch variants (P2 32, P3 128, P4 256, P5 512) | 1,694 + 25,748 + 103,064 + 415,104 | 1.0 + 4.0 + 4.0 + 4.1 |

Assumptions: every branch is a standard dense convolution; the P2 block dominates because the map has
4x the area of P3 and 16x P4. The baseline YOLO26n-with-P2 is about 9.6 GFLOPs at 640 px
(Ultralytics docs); at 2464 px the input area is 14.8x larger, so 26.8 GFLOPs is a large addition
concentrated at the highest-resolution level. The earlier November Inception block used fixed
512-wide branches regardless of level, which explains why it was so costly at P3/P4.

Review conclusions:

- Dense standard-conv Inception blocks at P2/P3 are optimization- and memory-hostile; the team's
  three negative results agree with the only clean same-slot comparison (RFB beats plain Inception).
- If a multi-branch block is ever tried, use **depthwise, channel-split, residual-wrapped** forms
  (InceptionNeXt) at **P4 or P3**, not P2-first, not P5-only.
- The DCNv2 placement ablation and FPN's "pyramid, not P2 alone" result both argue against putting
  more raw capacity at P2; the model already has a P2 detection level.

## 5. Loss, assignment and resolution

| Claim | Number | Source | Caveat |
|---|---|---|---|
| NWD in assignment/NMS/loss | +6.7 AP over fine-tuning baseline on AI-TOD (mean object 12.8 px) | Wang et al., https://arxiv.org/abs/2110.13389 | anchor-based; no YOLO/TAL port |
| NWD-RKA | +4.3 AP on AI-TOD-v2 | Xu et al., ISPRS 2022, https://arxiv.org/abs/2206.13996 | part from relabeling |
| RFLA | FCOS 12.0 -> 13.3, Faster R-CNN 11.1 -> 21.1 mAP on AI-TOD | Xu et al., ECCV 2022, https://arxiv.org/abs/2208.08738 | MMDetection; authors say not generic |
| FCOS(P2) vs FCOS(P2)+RFLA | 12.6 -> 15.4 (P2), 16.3 (+RFLA) mAP | RFLA repo table | same tiny benchmark |
| SAHI sliced inference / fine-tuning | +6.8 AP inference; +12.7..14.5 with sliced fine-tuning | Akyon et al., ICIP 2022, https://arxiv.org/abs/2202.06934 | aerial, non-YOLO detectors |
| Ultralytics tiling benchmarks | +6.2..8.2 mAP over imgsz 640; tile 1024 beats imgsz 4096 by +2.7..3.3 mAP | https://docs.ultralytics.com/guides/high-resolution-tiling/ | docs, COCO/VisDrone/DOTA |
| Native-scale geometry at 1920 | median 8 px box -> 6.3 px: 1.6 cells at stride 4, 0.78 cells at stride 8; at native 8 px -> 2.0 / 1.0 | arithmetic in the review | pure-translation model |
| IoU sensitivity for 8 px box | IoU 0.50 at 1.5 px offset; 0.78 at 0.5 px; 0.85 needs about 0.3 px | arithmetic; noise 4-5 px in the record | simplified square model |
| The benchmark itself had noisy boxes | relabeling AI-TOD -> AI-TOD-v2 moved leaderboard; NWD-RKA +4.3 AP | Xu et al., ISPRS 2022 | dataset-specific |
| Contact-lens tiny-defect learned-detector evidence | no public benchmark number found; one classical-CV Sensors paper 0.937 AP on 180 images; one small YOLOv9 study without numbers | Chunhachatrachai & Lin 2023, https://doi.org/10.3390/s23239610 ; Kim & Hwang 2024 | sparse literature |

Review conclusions:

- The largest replicated gains on small objects come from **resolution/tiling** (SAHI and
  Ultralytics tiling); at 1920 px most sub-10 px defects occupy under one stride-8 cell.
- The team's one high-resolution fine-tune (E1 at 2464, 15 epochs, no mosaic, SGD) was flat
  (mAP50 0.482 vs 0.483; matched IoU +0.004), but that tests a short fine-tune, not native-scale
  tiled sampling with the same protocol.
- NWD/RFLA have the strongest tiny-object assignment evidence but no YOLO/TAL port; they are a code
  project, not a config change.
- IoU losses are weak bets here; YOLO11 already uses CIoU/DFL and the data is noise-limited.
- **The matched-IoU ceiling is partly label noise.** With 4-5 px annotation noise on an 8 px box,
  IoU >= 0.85 is unreachable; mAP50 is the trustworthy headline. A ~200-box double-annotation
  sample would measure the ceiling.

## 6. Gaps

- No controlled study answers "weight P2/P3/P4 more in YOLO for sub-10 px defects". The evidence is
  COCO/VOC/VisDrone scale, bundled, and often single-seed.
- No clean isolated published measurement of "P2 added, P3-P5 kept, nothing else changed"; the two
  VisDrone papers from one group disagree (+3.3 bundled, -2.5 when P5 is removed).
- Attention placement P2/P3 vs P4/P5 is unstudied in isolation.
- There is no seed-variance/noise-floor measurement on this detector line.
- The team's negative Inception arm (E3) stopped at epoch 18; design and training length are
  confounded, so "Inception cannot work here" is stronger than the run itself supports. The
  correct statement is "this dense design, at this schedule, hurt".

## 7. Sources (all opened 2026-12-15)

1. Tan, Pang, Le. EfficientDet, CVPR 2020. https://arxiv.org/abs/1911.09070
2. Liu, Huang, Wang. ASFF, arXiv 2019. https://arxiv.org/abs/1911.09516
3. Wang et al. CARAFE, ICCV 2019. https://arxiv.org/abs/1905.02188
4. Liu et al. PANet, CVPR 2018. https://arxiv.org/abs/1803.01534
5. Dai et al. Dynamic Head, CVPR 2021. https://arxiv.org/abs/2106.08322
6. Szegedy et al. GoogLeNet, CVPR 2015. https://arxiv.org/abs/1409.4842
7. Szegedy et al. Inception-v3, CVPR 2016. https://arxiv.org/abs/1512.00567
8. Szegedy et al. Inception-v4 / Inception-ResNet, AAAI 2017. https://arxiv.org/abs/1602.07261
9. He et al. Deep Residual Learning, CVPR 2016. https://arxiv.org/abs/1512.03385
10. Ding et al. RepLKNet, CVPR 2022. https://arxiv.org/abs/2203.06717
11. Yu et al. InceptionNeXt, CVPR 2024. https://arxiv.org/abs/2303.16900
12. Chen et al. DeepLabv3, arXiv 2017. https://arxiv.org/abs/1706.05587
13. Zhu et al. DCNv2, arXiv 2018. https://arxiv.org/abs/1811.11168
14. Liu et al. RFBNet, ECCV 2018. https://arxiv.org/abs/1711.07767
15. Lin et al. FPN, CVPR 2017. https://arxiv.org/abs/1612.03144
16. Woo et al. CBAM, ECCV 2018. https://arxiv.org/abs/1807.06521
17. Hu et al. SE-Net, CVPR 2018. https://arxiv.org/abs/1709.01507
18. Wang et al. ECA-Net, CVPR 2020. https://arxiv.org/abs/1910.03151
19. Hou et al. Coordinate Attention, CVPR 2021. https://arxiv.org/abs/2103.02907
20. Ouyang et al. EMA, ICASSP 2023. https://arxiv.org/abs/2305.13563
21. Ghosh & Singh, CBAM ablation in YOLOv8/v9, Discover Computing 2026. https://link.springer.com/article/10.1007/s10791-026-10376-7
22. Xia et al. GCC-YOLO, Sci Rep 2023. https://www.nature.com/articles/s41598-023-36854-2
23. Wang et al. MBDNet-Attention-YOLO, Sensors 2025. https://www.mdpi.com/1424-8220/25/15/4817
24. Wei et al. RFAG-YOLO, Sensors 2025. https://www.mdpi.com/1424-8220/25/7/2193
25. Wang et al. NWD, arXiv 2021. https://arxiv.org/abs/2110.13389
26. Xu et al. NWD / AI-TOD-v2, ISPRS 2022. https://arxiv.org/abs/2206.13996
27. Xu et al. RFLA, ECCV 2022. https://arxiv.org/abs/2208.08738
28. Akyon et al. SAHI, ICIP 2022. https://arxiv.org/abs/2202.06934
29. Ultralytics high-resolution tiling guide. https://docs.ultralytics.com/guides/high-resolution-tiling/
30. Ultralytics model YAML guide. https://docs.ultralytics.com/guides/model-yaml-config/
31. Ultralytics YOLO performance metrics guide. https://docs.ultralytics.com/guides/yolo-performance-metrics/
32. Ultralytics yolo26-p2.yaml. https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/cfg/models/26/yolo26-p2.yaml
33. LAF-YOLOv10, arXiv 2026. https://arxiv.org/abs/2602.13378
34. LAF-YOLOv10 stress test, arXiv 2026. https://arxiv.org/abs/2609.14560
35. Wang et al. YOLOv7, CVPR 2023. https://arxiv.org/abs/2207.02696
36. Gao et al. weld YOLO11 (P2+SIoU), Sensors 2026. https://doi.org/10.3390/s26134144
37. Chunhachatrachai & Lin, contact-lens rim defects, Sensors 2023. https://doi.org/10.3390/s23239610
38. Wang et al. insulator defect YOLOv7 RFB, 2025. https://arxiv.org/abs/2502.07179
39. Zhang et al. Bag of Freebies, arXiv 2019. https://arxiv.org/abs/1902.04103
40. Ultralytics trainer source. https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/engine/trainer.py
