---
title: "Draft 2 crop sizes and the final crop-audit read"
date: 2026-11-24
type: result
status: active
where: reports/preprocessing/draft2_crop_sizes_20261124.md
---

# Draft 2 crop sizes and the final crop-audit read

This note closes the crop question. The 23 November audit report
(`reports/preprocessing/frozen_crop_audit_20261123.docx` and `.pdf`) is the audit evidence; this note
records the corrections that came after it, the full 23-class size table, and the prior 12-class result.
The decision itself is in `docs/decisions/2026-11-24-crop-on-hold.md`: crops are on hold, and the frozen
set stays full-frame for the next task.

## 1. The lens-body number is 40, not 473

The report leads with 473 pictures (7.2 percent) having part of the lens outside the crop. That is the
**above-1** count. Above 1 includes the dim halo and the solution, not just the lens body.

| Measure | Pictures | Share | What it is |
|---|---:|---:|---|
| Above 1, any cut | 473 | 7.21% of 6,562 | lens plus dim halo, the upper bound |
| Above 1, over 1% | 55 | 0.84% | |
| Above 1, over 5% | 9 | 0.14% | |
| Above 1, over 10% | 4 | 0.06% | three View Obstructed and one Bubble |
| Above 2, any cut | 40 | 0.61% of 6,574 | lens body, the usable number |
| Above 2, over 1% | 9 | 0.14% | |
| Above 2, over 5% | 1 | 0.02% | View Obstructed at 7.28% |
| Above 2, over 10% | 0 | 0 | |

The four over-10 percent pictures at above 1 shrink at above 2. The 25.5 percent View Obstructed frame
is 0.53 percent of its above-2 body; the 13.3 percent Bubble frame is 0.01 percent (139 pixels). The one
real severe body cut is a different View Obstructed frame at 7.28 percent. The eight minor body cuts are
Cavity 4.92, Missing Primary Package 4.18 and 1.70, Package Misalignment 3.01, View Obstructed 1.52 and
1.03, Bubble 1.51 and Dirty Camera 1.47 percent.

Read the report's 473 as the outer bound and quote 40 (0.61 percent) for the lens body. The report's
conclusion, that View Obstructed is the class-level problem, stands.

## 2. The HEMA box is an OBB; the audit uses its corners

The 20 HEMA box clips are real at the corner level. The boxes are oriented, not upright. The example in
the explainer is one P3_HE box:

- Raw annotation: `697.69, 191.35` to `1,786.33, 1,256.16`, rotation `352.31` degrees, which is -7.7
  degrees.
- OBB size 1,089 x 1,065; upright bounding box 1,221 x 1,201.
- The crop is `448, 152` to `2,007, 1,683`. The OBB's top corner is at y = 123.3, so it is 29 px above
  the crop top. The outside part is a small triangle, not a horizontal strip.
- The first explainer drew the upright bounding box. That was a drawing error; the corrected figure
  draws the OBB, shades only the outside triangle, and zooms the top-right corner.
- The audit tests the four rotated corners against the crop. For a convex OBB and a convex crop, if a
  corner is outside then the box is outside; if all corners are inside, the box is inside. The 20 HEMA
  clip count therefore stands.
- The crop engine does not use annotation boxes. It uses the bright content mask. The HEMA OBB is an
  audit and figure object only.

The one Bubble box clip is 6 px past the left edge; the lens body is 0.0 percent outside.

## 3. The Draft 2 class table is 23 classes, not 17

The 17-column split is not the Draft 2 label space. Draft 2 has 15 lens-presentation classes and 8 object
classes, 23 in total. Six were missing from the 17-column table: Edge Bottle-Capped, Torn Lens, Lens
Rupture, Dirty Strobe, Bubble Scatter and Surface Groove. Folded Lens was in the 17 but had no current
size.

The table below gives the current size and the size from the frozen data at **99th percentile content
plus 120 px each side**, the same 120 px rule. The picture count is the full frozen annotation; sizes
come from the 50 percent sample.

| Code | Draft 2 class | Pictures | Current | New (p99 + 120) |
|---|---|---:|---|---|
| P1_MPP | Missing Primary Package | 1,427 | 1,520 x 1,516 | 1,644 x 1,712 |
| P1_PPM | Primary Package Misalignment | 1,055 | 2,020 x 2,048 | 1,972 x 1,994 |
| P1_COC | Cavity Off Center | 816 | 1,704 x 1,564 | 1,714 x 1,524 |
| P2_FOV | Field of View Obstructed | 222 | 1,496 x 1,296 | 2,158 x 2,048 |
| P2_LOC | Lens Off Center | 1,570 | 1,580 x 1,560 | 1,796 x 1,678 |
| P1_NL | No Lens | 721 | 1,544 x 1,524 | 1,814 x 1,900 |
| P1_ML | Multiple Lens | 1,511 | 1,592 x 1,592 | 1,660 x 1,678 |
| P1_FL | Folded Lens | 586 | none | 1,800 x 1,722 |
| P1_EBC | Edge Bottle-Capped | 24 | none | 1,610 x 1,580* |
| P1_TL | Torn Lens | 117 | none | 1,706 x 1,646 |
| P1_LR | Lens Rupture | 36 | none | 1,562 x 1,520* |
| P2_DS | Dirty Strobe | 33 | 1,572 x 1,788 | 1,540 x 1,518 |
| P2_DC | Dirty Camera | 1,992 | 1,876 x 1,716 | 1,848 x 1,886 |
| P2_BSC | Bubble Scatter | 12 | 1,548 x 1,516 | 1,688 x 1,632* |
| P2_LD | Low Dose | 2,124 | 1,548 x 1,528 | 1,776 x 1,706 |
| P2_BB | Bubble | 9,775 | 1,560 x 1,532 | 1,808 x 1,742 |
| P2_BC | Bubble Cluster | 4,991 | 1,596 x 1,584 | 1,794 x 1,692 |
| P2_WP | Wet Package | 813 | 1,552 x 1,540 | 1,808 x 1,776 |
| P1_SG | Surface Groove | 88 | none | 1,576 x 1,632 |
| P3_FIB | Fiber | 1,396 | 1,560 x 1,528 | 1,758 x 1,724 |
| P3_EP | Extraneous Polymer | 1,018 | 1,576 x 1,524 | 1,674 x 1,672 |
| P3_HE | HEMA | 340 | 1,544 x 1,520 | 1,590 x 1,640 |
| P3_FM | Foreign Matter | 2,367 | 1,556 x 1,784 | 1,804 x 1,830 |

`*` fewer than 30 sized pictures in the half sample: Edge Bottle-Capped 12, Lens Rupture 17, Bubble
Scatter 10.

### What the table changes

- **Five new entries:** Folded Lens, Edge Bottle-Capped, Torn Lens, Lens Rupture and Surface Groove. Without
  a class entry the engine has no size for a picture whose only class is one of these.
- **Dirty Strobe and Bubble Scatter** already had current sizes; they were left out of the 17-column
  table, not out of the engine.
- **Where the current is larger, keep it.** Primary Package Misalignment (2,020 x 2,048), Cavity height
  (1,564), Dirty Strobe (1,572 x 1,788) and Dirty Camera width (1,876) are already larger than the 120
  rule. Take the larger of the two per dimension.
- **The old names in the code:** No Lens is `Missing Lens`, Multiple Lens is `Multiple Lenses`, Field of
  View Obstructed is `View Obstructed`, Primary Package Misalignment is `Package Misalignment`, HEMA is
  `HEMA Fragment`, and Low Dose is `Low Dose Obstructing Region of Interest`.
- **Legacy classes stay out:** Bubble Irregular, Bubble On 123, Bubble On Edge and HEMA Obstruction are not
  Draft 2 classes. Bubble Irregular and Stretched Bubble fold into Bubble; the other three are legacy.

### Is 120 px still a working number?

Yes, for the current class table. The boxes are 99.58 percent inside and the measured median margin is
147 px. The 120 rule at the 99th percentile gives sizes within about 100 to 250 px of the current table
for most classes. Field of View Obstructed is the exception: the current 1,496 x 1,296 is too small for
its 1,896 x 1,389 lens. The 120 rule gives 2,158 x 2,048; the minimum demonstrated window is 1,920 x
1,750. The report's provisional Folded Lens 1,560 x 1,416 is below the 99th percentile content height;
the 120 rule gives 1,800 x 1,722.

The 180 px alternative is larger for every class and is not recommended for a one-off. If the crop is
ever revisited, either keep the current table and fix the five new entries, or use content plus 180 px
per picture, not a new 180 px table for every class.

## 4. The prior 12-class single-size result

This is the old ICube 12-class lens set, not the frozen 23-class set. Dataset 1,465 pictures, 802 train /
201 test, fixed single-size crops, batch 8, seed 42, 50 epochs.

| Model | Single-size | Multi-train / single-test, best |
|---|---:|---:|
| ResNet50 | 95.52% | 88.06% at 30 epochs |
| ResNet50-SE | **97.51%** | **91.54%** at 20 epochs |
| Difference | **+1.99 pp** | **+3.48 pp** |

Single-size per-class recall, ResNet50 to ResNet50-SE:

| Class | ResNet50 | ResNet50-SE | Change |
|---|---:|---:|---:|
| Bubble Scatter | 0.00 | 100.00 | +100.00 |
| Cavity Off Center | 95.00 | 100.00 | +5.00 |
| Dirty Camera | 80.00 | 80.00 | 0 |
| Dirty Strobe | 100.00 | 88.89 | -11.11 |
| HEMA Obstruction | 100.00 | 100.00 | 0 |
| Lens Off Center | 66.67 | 66.67 | 0 |
| Low Dose | 94.74 | 100.00 | +5.26 |
| Missing Lens | 100.00 | 100.00 | 0 |
| Missing Primary Package | 98.41 | 98.41 | 0 |
| Multiple Lenses | 97.62 | 100.00 | +2.38 |
| Package Misalignment | 85.71 | 100.00 | +14.29 |
| View Obstructed | 100.00 | 100.00 | 0 |

The +1.99 points is 4 net pictures out of 201 (9 errors down to 5). It is a single seed and about 1.8
standard errors, so it is a direction, not a guaranteed margin. SE fixes Bubble Scatter, Package
Misalignment, Cavity Off Center, Low Dose and Multiple Lenses; it gives back 11.11 points on Dirty
Strobe. Lens Off Center and Dirty Camera do not move; they are data-limited. SE costs 27.78 s more
training and 1.33 ms more per image (266.29 s and 13.27 ms against 238.51 s and 11.94 ms).

The multi-train / single-test matrix:

| Epoch | ResNet50 | ResNet50-SE |
|---|---:|---:|
| 20 | 85.07 | **91.54** |
| 30 | **88.06** | 91.04 |
| 50 | 87.56 | 88.56 |

This old result is why the single-size crop was taken seriously. It is not evidence for the frozen
23-class set: different pictures, different class space, and no full-frame arm on the same split.

## 5. What was done on 24 November

- The VM crop output folder was deleted: `/data/FMD_Data_26082026/frozen_data_20261117/crops`,
  6,815 BMPs plus the manifest and run summary, **18.679 GB**. The folder is gone; `/data` has 269 GB
  free.
- The source images were not touched: 13,682 files remain in `frozen_data_20261117/images`, and every
  other sibling folder is unchanged.
- The local copies of the manifest and run summary stay in `run/frozen_crop_eda_20261123/`, with the
  audit CSVs, figures and the report.
- The crop code and the fixed-size spec stay in the repository. Nothing was deleted from the code.
