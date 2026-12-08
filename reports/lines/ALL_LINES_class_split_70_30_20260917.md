---
title: Class-wise 70:30 split for all five lines, revised 2026-09-17
date: 2026-09-17
type: report
status: active
where: reports/lines/ALL_LINES_class_split_70_30_20260917.md
---

# Class-wise 70:30 split for all five lines, revised 2026-09-17

> **Open question, 2026-09-22.** 33 pictures are named Extraneous Polymer in the newer folder and Fiber
> in the older library. Every model here takes the older library's name, so the Fiber and Extraneous
> Polymer per-class figures in this document are stated on that naming and are provisional until the
> client rules which folder is authoritative. The pictures, the boxes and the other classes are not
> affected. Detail: `docs/naming_open_question_20260922.md`.

> **Resolved 2026-12-07.** The frozen annotation counts take precedence over both folders, so
> the class boundary does not need a client answer and the per-class figures below stand as
> reported.


Pooled defect-class dataset from the three folders, one row per unique picture, under the
rules agreed with the client on 2026-09-17: Clear and duplicates are not classes (a picture
that carries a defect label elsewhere keeps that label), HEMA in the Updated Objects folder
reads as HEMA Fragment, and a picture carrying two labels takes the class the older ICube
Defects Library assigns. The pool is 8409 pictures, against 8,401 in the 2026-09-16
revision; the 8 added pictures are the ones the Updated Objects folder files under HEMA and
that carry no other label, which now read as HEMA Fragment.

The split rule is unchanged from the 2026-09-16 revision: inside each class inside each line,
test = round-half-up(pictures x ratio) and train = pictures - test. A class with a single
picture produces no test picture, so it trains and is never scored.

## Summary

| Line | Classes present | Classes scorable | Pictures | Train (70%) | Test (30%) | Thin cells |
|---|---|---|---|---|---|---|
| L24 | 21 | 19 | 2853 | 1995 | 858 | 4 |
| L25 | 19 | 17 | 952 | 665 | 287 | 7 |
| L26 | 19 | 17 | 1220 | 855 | 365 | 8 |
| L27 | 16 | 15 | 1365 | 956 | 409 | 7 |
| L31 | 19 | 19 | 2019 | 1411 | 608 | 9 |
| **All lines** | **94** | **87** | **8409** | **5882** | **2527** | **35** |

## L24

21 classes, 2853 pictures, 1995 train and 858 test. 19 classes can be scored.

| Class | Pictures | Train (70%) | Test (30%) | Note |
|---|---|---|---|---|
| Missing Primary Package | 1147 | 803 | 344 |  |
| Multiple Lenses | 335 | 234 | 101 |  |
| Foreign Matter | 287 | 201 | 86 |  |
| Lens Off Center | 195 | 136 | 59 |  |
| Missing Lens | 183 | 128 | 55 |  |
| HEMA Obstruction | 151 | 106 | 45 |  |
| Low Dose Obstructing Region of Interest | 108 | 76 | 32 |  |
| Cavity Off Center | 93 | 65 | 28 |  |
| Fiber | 86 | 60 | 26 |  |
| Bubble | 82 | 57 | 25 |  |
| Extraneous Polymer | 59 | 41 | 18 |  |
| Package Misalignment | 32 | 22 | 10 |  |
| Dirty Camera | 25 | 17 | 8 |  |
| View Obstructed | 19 | 13 | 6 |  |
| Bubble Cluster | 18 | 13 | 5 |  |
| Bubble Irregular | 13 | 9 | 4 | thin test set |
| Wet Package | 10 | 7 | 3 | thin test set |
| HEMA Fragment | 5 | 3 | 2 | thin test set |
| Bubble On Edge | 3 | 2 | 1 | thin test set |
| Bubble On 123 | 1 | 1 | 0 | one picture only |
| Bubble Scatter | 1 | 1 | 0 | one picture only |
| **Total** | **2853** | **1995** | **858** | **21 classes** |

## L25

19 classes, 952 pictures, 665 train and 287 test. 17 classes can be scored.

| Class | Pictures | Train (70%) | Test (30%) | Note |
|---|---|---|---|---|
| Multiple Lenses | 276 | 193 | 83 |  |
| Missing Primary Package | 189 | 132 | 57 |  |
| Package Misalignment | 176 | 123 | 53 |  |
| Foreign Matter | 84 | 59 | 25 |  |
| Low Dose Obstructing Region of Interest | 57 | 40 | 17 |  |
| Cavity Off Center | 40 | 28 | 12 |  |
| Fiber | 37 | 26 | 11 |  |
| Bubble | 18 | 13 | 5 |  |
| HEMA Obstruction | 18 | 13 | 5 |  |
| View Obstructed | 16 | 11 | 5 |  |
| Dirty Strobe | 12 | 8 | 4 | thin test set |
| Extraneous Polymer | 9 | 6 | 3 | thin test set |
| Missing Lens | 6 | 4 | 2 | thin test set |
| Lens Off Center | 5 | 3 | 2 | thin test set |
| Bubble On Edge | 3 | 2 | 1 | thin test set |
| Bubble Cluster | 2 | 1 | 1 | thin test set |
| Wet Package | 2 | 1 | 1 | thin test set |
| Bubble Irregular | 1 | 1 | 0 | one picture only |
| HEMA Fragment | 1 | 1 | 0 | one picture only |
| **Total** | **952** | **665** | **287** | **19 classes** |

## L26

19 classes, 1220 pictures, 855 train and 365 test. 17 classes can be scored.

| Class | Pictures | Train (70%) | Test (30%) | Note |
|---|---|---|---|---|
| Multiple Lenses | 674 | 472 | 202 |  |
| Foreign Matter | 162 | 113 | 49 |  |
| Extraneous Polymer | 134 | 94 | 40 |  |
| Wet Package | 52 | 36 | 16 |  |
| View Obstructed | 33 | 23 | 10 |  |
| Dirty Strobe | 31 | 22 | 9 |  |
| Fiber | 26 | 18 | 8 |  |
| Cavity Off Center | 24 | 17 | 7 |  |
| Package Misalignment | 24 | 17 | 7 |  |
| Low Dose Obstructing Region of Interest | 14 | 10 | 4 | thin test set |
| Bubble | 13 | 9 | 4 | thin test set |
| Lens Off Center | 8 | 6 | 2 | thin test set |
| Bubble Irregular | 7 | 5 | 2 | thin test set |
| Missing Primary Package | 7 | 5 | 2 | thin test set |
| Bubble Cluster | 4 | 3 | 1 | thin test set |
| Missing Lens | 3 | 2 | 1 | thin test set |
| HEMA Obstruction | 2 | 1 | 1 | thin test set |
| Bubble On Edge | 1 | 1 | 0 | one picture only |
| Bubble Scatter | 1 | 1 | 0 | one picture only |
| **Total** | **1220** | **855** | **365** | **19 classes** |

## L27

16 classes, 1365 pictures, 956 train and 409 test. 15 classes can be scored.

| Class | Pictures | Train (70%) | Test (30%) | Note |
|---|---|---|---|---|
| Foreign Matter | 549 | 384 | 165 |  |
| Low Dose Obstructing Region of Interest | 464 | 325 | 139 |  |
| Fiber | 90 | 63 | 27 |  |
| Missing Lens | 81 | 57 | 24 |  |
| Multiple Lenses | 54 | 38 | 16 |  |
| Lens Off Center | 27 | 19 | 8 |  |
| Bubble Irregular | 21 | 15 | 6 |  |
| Extraneous Polymer | 16 | 11 | 5 |  |
| Cavity Off Center | 13 | 9 | 4 | thin test set |
| Missing Primary Package | 12 | 8 | 4 | thin test set |
| Package Misalignment | 11 | 8 | 3 | thin test set |
| View Obstructed | 11 | 8 | 3 | thin test set |
| Bubble Cluster | 10 | 7 | 3 | thin test set |
| Bubble Scatter | 3 | 2 | 1 | thin test set |
| HEMA Obstruction | 2 | 1 | 1 | thin test set |
| Bubble On Edge | 1 | 1 | 0 | one picture only |
| **Total** | **1365** | **956** | **409** | **16 classes** |

## L31

19 classes, 2019 pictures, 1411 train and 608 test. 19 classes can be scored.

| Class | Pictures | Train (70%) | Test (30%) | Note |
|---|---|---|---|---|
| Low Dose Obstructing Region of Interest | 1307 | 915 | 392 |  |
| Foreign Matter | 196 | 137 | 59 |  |
| Fiber | 120 | 84 | 36 |  |
| Multiple Lenses | 97 | 68 | 29 |  |
| Missing Primary Package | 72 | 50 | 22 |  |
| Missing Lens | 51 | 36 | 15 |  |
| Package Misalignment | 50 | 35 | 15 |  |
| View Obstructed | 38 | 27 | 11 |  |
| Lens Off Center | 20 | 14 | 6 |  |
| Extraneous Polymer | 16 | 11 | 5 |  |
| Bubble On 123 | 13 | 9 | 4 | thin test set |
| Cavity Off Center | 13 | 9 | 4 | thin test set |
| HEMA Fragment | 10 | 7 | 3 | thin test set |
| Bubble On Edge | 6 | 4 | 2 | thin test set |
| Bubble Cluster | 2 | 1 | 1 | thin test set |
| Bubble Irregular | 2 | 1 | 1 | thin test set |
| Bubble Scatter | 2 | 1 | 1 | thin test set |
| HEMA Obstruction | 2 | 1 | 1 | thin test set |
| Wet Package | 2 | 1 | 1 | thin test set |
| **Total** | **2019** | **1411** | **608** | **19 classes** |

