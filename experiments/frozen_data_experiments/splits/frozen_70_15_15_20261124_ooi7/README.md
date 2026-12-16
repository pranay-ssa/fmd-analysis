---
title: Frozen split, 24 November - OOI head only, 7 columns
date: 2026-11-24
type: reference
status: active
where: experiments/frozen_data_experiments/splits/frozen_70_15_15_20261124_ooi7/README.md
---

# Frozen split, OOI head only

The 7 object-class columns, on the pictures that carry at least one of them. Same pictures and the
same train/val/test membership as the 17-column split: it is that assignment with the lens columns
removed and the rows without an object box dropped. A freshly stratified split gives the same
per-class counts to within one picture, so subsetting costs no balance and keeps the test pictures
identical.

| Split | Pictures |
|---|---:|
| Train | 7,108 |
| Validation | 1,528 |
| Test | 1,524 |
| **Rows** | **10,160** |

10,160 of the 13,778 pictures carry at least one object class. The other 3,618 have no object-class
label and sit outside this head.

## Columns

```
P2_BB  P2_BC  P3_FM  P3_FIB  P2_WP  P3_HE  P3_EP
```

One object class is out of the label space: `P1_SG` Surface Groove, under 200 pictures.

## Files

| File | Content |
|---|---|
| `labels_7.csv` | **read this one**: `md5, image_path, image_full_path, split`, then the 7 label columns |
| `split.csv` | the same assignment without labels |
| `gates_4.csv` | four size-flag columns, auxiliary, not model outputs; needed only when scoring pass/fail |
| `meta.json` | population, parent split, columns, counts, gate totals, file hashes |
| `verification.txt` | the check that produced the table |

`image_path` is a bare file name and the key. `image_full_path` is that name behind the picture
folder on the A100 box:

```
image_full_path = /data/FMD_Data_26082026/frozen_data_20261117/images/ + image_path
```

Use it to open a picture directly. If it ever stops opening, ignore it and join `image_path` to
`images.root` in `meta.json`; the name is the key and `md5` is the identity. Read the pictures where
they are: do not copy or move them (about 69 GB, and moving needs permission).

Gate flags are kept because a Foreign Matter, Fiber, Extraneous Polymer or HEMA box fails only when
it carries its size flag; if you only train, ignore `gates_4.csv`.

## Boxes, for a YOLO run

This table records presence only. The coordinates stay in the dataset store beside the split:

```
/data/FMD_Data_26082026/frozen_data_20261117/v2_20261124/labels/boxes.csv
picture_key, basename, code, xtl, ytl, xbr, ybr, rotation
```

Join on `md5` = `picture_key`, or on `image_path` = `basename`. That file holds 120,111 boxes over
the 7 codes here; 132 further rows are `P1_SG`, which is outside the 7-class label space, and
`P2_BI` is already folded into `P2_BB`. Use this 24 November table. The older
`frozen_data_20261117/labels/boxes.csv` (17 November) is superseded: it is missing the boxes added
in the v2 update, so using it reports false label/box mismatches on 144 pictures of this split.

Every picture in the store is **2,448 x 2,048** (all 13,829 checked), so normalising is a constant
division. `rotation` is degrees, clockwise in row space (y grows downward), about the centre of the
`(xtl, ytl)-(xbr, ybr)` rectangle. YOLO OBB wants one line per box, `class x1 y1 x2 y2 x3 y3 x4 y4`,
normalised, corners TL, TR, BR, BL after rotation. The class number is the column order above, so
`P2_BB` is 0 and `P3_EP` is 6; do not reorder it, or a model scores one class as another.

Six boxes cross an edge, five by up to 0.15 past 1.0 and one a fraction below 0.0, because the
annotation itself extends beyond the picture. The code clips them to the frame; keep the boxes, they
are real HEMAs on the edge.

```python
import csv, math
W, H = 2448, 2048
COLS = ["P2_BB", "P2_BC", "P3_FM", "P3_FIB", "P2_WP", "P3_HE", "P3_EP"]
keep = {r["md5"] for r in csv.DictReader(open("split.csv", newline=""))}
boxes = {}
for b in csv.DictReader(open("/data/FMD_Data_26082026/frozen_data_20261117/v2_20261124/labels/boxes.csv", newline="")):
    if b["picture_key"] in keep and b["code"] in COLS:
        boxes.setdefault(b["picture_key"], []).append(b)
for key, rows in boxes.items():
    lines = []
    for b in rows:
        x1, y1, x2, y2 = (float(b[c]) for c in ("xtl", "ytl", "xbr", "ybr"))
        cx, cy, w, h = (x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1
        t = math.radians(float(b["rotation"]))
        c, s = math.cos(t), math.sin(t)
        pts = [(cx + dx * c - dy * s, cy + dx * s + dy * c)
               for dx, dy in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))]
        lines.append(" ".join([str(COLS.index(b["code"]))]
                              + [f"{max(0.0, min(1.0, v / (W if i % 2 == 0 else H))):.6f}"
                                 for p in pts for i, v in enumerate(p)]))
    open(f"labels/{key}.txt", "w").write("\n".join(lines) + "\n")
```

Nothing here is generated yet. Building the YOLO dataset is a separate step in its own folder, so
this split stays as it is.

This split is a subset of the 17-column assignment, not a fresh stratification. Do not edit it; a new
assignment gets a new folder.

## Standalone correction (10 December 2026)

The 160 pictures that paired a standalone class (P1_MPP, P1_PPM, P1_COC, P2_FOV) with another label were corrected: the standalone tag stays, every other tag, box and size gate is removed. This folder replaces the 24 November build in place; the old build is archived beside it as *_superseded_20261210. The OOI head drops 12 pictures whose only remaining labels were co-labels with a standalone tag, so its table is 10,160 rows (7,108 / 1,528 / 1,524). Their old box rows remain in the v2 box table; filter boxes on the split md5, as the snippet above does, rather than reading the box table alone.
