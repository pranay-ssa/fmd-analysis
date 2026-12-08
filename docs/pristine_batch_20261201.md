---
title: The 200-picture unlabelled batch, filename anatomy, and the parked line-verdict question
date: 2026-12-01
type: reference
status: active
where: docs/pristine_batch_20261201.md
---

# The 200-picture unlabelled batch

Received from the client on 1 December 2026 as `fmd-temp/PRISTINE_CONFIRMED`, described as 200 pictures
with no assignable tags or objects. Verified and staged; **nothing further is done with it until the
client answers the three questions at the end of this document.**

## Where it is staged

`/data/FMD_Data_26082026/frozen_data_20261117/PRISTINE_CONFIRMED/` on the VM, its own folder beside
`images/`, not merged into the image set. 200 `.bmp` plus the downloader's `manifest.csv`. The store's
`manifest.csv`, `labels/`, `splits/` and `checksums/` are untouched, so no split or label count moves.
A recursive walk of the store would now see 200 extra files; anything that counts pictures must name
`images/` explicitly.

## Verified counts

| Check | Result |
|---|---|
| Blobs under the prefix | 200, matching the client's claim |
| Bytes | 1,002,916,400 (1.0 GB), identical on disk |
| Files written | 200, 0 failed, 0 already present |
| MD5 re-read against the service hashes | 200 OK, `md5sum -c` exit 0 |
| Non-image files in the upload | 0, so no label file, index or CSV came with it |
| Distinct content fingerprints | 200, no duplicate inside the batch |
| Geometry | all 2448 x 2048, 8 bpp, 5,014,582 bytes, the same frame as the corpus |
| Upload window | 2026-12-01 04:45:15 to 04:45:34 UTC |

## Four of the 200 are already held

Checked by content fingerprint against the library inventory (10,614 pictures) and the detector set
(7,470). Four match byte for byte. Their current annotation, not their library folder:

| Picture | Library folder | Current annotation | Multi-label split | Detector frame list |
|---|---|---|---|---|
| `20260805_091430_L24_...Cavity8_D009G9W_Pass1_Score(0.01518118)` | Lens Off Center | P2_LOC tag, 0 boxes | train | yes |
| `20260808_191844_L27_...Cavity1_B01BH57_Fail5_Score(0.9603344)` | Clear | 1 Bubble box | train | yes |
| `20260908_125620_L27_...Cavity3_B01BMCX_Pass1_Score(0.0009721518)` | Clear | 3 Bubble boxes | val | yes |
| `20260810_125551_L31_...Cavity8_B01BHK4_Pass1_Score(0.001008809)` | Clear | no marks, still Clear | not in the split | yes |

The library folder is provenance, not a label: a Clear-folder picture that a later annotation marks has
left Clear. Only one of the four is still clean, and it is not a row in the multi-label split, which
requires at least one class label. All four sit in the detector's frame list, where an empty label file
marks a frame as background.

## Filename anatomy

```
20260805 _ 091430 _ L24 _ PalletGHC0805133024 _ Cavity8 _ D009G9W _ Pass1 _ Score(0.01518118) .bmp
   date     time    line        pallet            cavity   article   verdict      score
```

| Field | Width | Content in the 200 | Meaning |
|---|---|---|---|
| date | 8 | 33 days, 29 Jul to 26 Oct 2026 | capture date |
| time | 6 | 185 distinct | capture clock, second resolution |
| line | 3 | L24 66, L27 87, L26 27, L25 13, L31 5, L29 2 | production line |
| Pallet | 13 | 182 distinct, 20 third letters A to U | `GH` + letter + MMDD + HHMMSS |
| Cavity | 1 to 2 | all 15 used | cavity in the mould |
| article | 7 | 65 distinct | product code, families `B01B…` and `D009…` |
| verdict | 5 to 6 | Pass1 175, Fail4 3, Fail5 3, Fail6 3, Fail7 16 | line system verdict |
| score | 1 to 10 decimals | 0.0001379 to 1.0 | confidence behind the verdict |

Observations from the 200:

- The pallet label carries its own date and time. Its date equals the capture date in 199 of 200; the
  exception is a 22:08 capture whose pallet is stamped the next day, a midnight crossing.
- The pallet clock runs ahead of the camera clock by a fixed amount per line: L27 3 h 26 m, L24 4 h 16 m,
  L26 4 h 19 m, L25 4 h 25 m, L31 4 h 35 m, L29 4 h 00 m. The offset is stable within a line to about
  3 minutes across 33 days, so the two timestamps come from different clocks and cannot be read as a
  sequence.
- One article code per pallet, none shared across lines. The last three characters are a base-36
  counter allocated in order (`B01BH56`, `BH57`, `BH58`, `BH59` appear side by side).
- 200 pictures over 182 pallets: 171 pallets once, 7 twice, 3 three times, 1 six times. A pallet's
  cavities are captured in the same second.
- All 25 fails sit on `B01B` articles; none of the 59 `D009` pictures failed.

## What the verdict digit encodes

Across the frozen store's 10,385 named pictures, the digit is a score band and the bands sit on a fixed
grid of 1/60 from 0.90:

| Verdict | n | score range |
|---|---|---|
| Pass1 | 1,901 | 0.0003 to 0.8998 |
| Fail2 | 292 | 0.9000 to 0.9166 |
| Fail3 | 353 | 0.9167 to 0.9333 |
| Fail4 | 455 | 0.9333 to 0.9500 |
| Fail5 | 511 | 0.9501 to 0.9667 |
| Fail6 | 822 | 0.9667 to 0.9833 |
| Fail7 | 6,051 | 0.9833 to 1.0000 |

No band overlaps its neighbour. So the label is one threshold on the line's own score: fail above 0.90,
banded in sixths of the top tenth. The number is not a defect class, not a defect count, and adds
nothing beyond the score.

## How far the frozen data follows this naming

13,682 records, by name shape:

| Shape | Records | Share | Capture dates |
|---|---|---|---|
| Current shape with Pass/Fail | 9,130 | 66.7% | Nov 2024 to Oct 2026 |
| Current shape plus our appended scores, still with Pass/Fail | 1,255 | 9.2% | Nov 2024 to Sep 2026 |
| Older serial plus score, no verdict | 1,746 | 12.8% | Nov to Dec 2024 |
| Oldest serial, no verdict | 1,415 | 10.3% | Nov to Dec 2024 |
| Other | 136 | 1.0% | Nov to Dec 2024 |

10,385 of 13,682 (75.9%) carry a verdict. Every one of the 3,297 without is a 2024 capture: 374 of the
3,671 2024 pictures carry one, against 10,011 of 10,011 in 2026. The earliest verdict name is dated
1 November 2024. The convention is not new and it is universal for 2026 data; the older serial names are
a 2024 vintage.

## Their pass is not the settled rule

On the same pictures, their verdict against the lead's settled rule:

| Verdict | n | Pass under the settled rule |
|---|---|---|
| Pass1 | 1,901 | 415 (21.8%) |
| Fail2 | 292 | 12 (4.1%) |
| Fail3 | 353 | 15 (4.2%) |
| Fail4 | 455 | 10 (2.2%) |
| Fail5 | 511 | 16 (3.1%) |
| Fail6 | 822 | 17 (2.1%) |
| Fail7 | 6,051 | 111 (1.8%) |

The direction is real, about twelve to one between Pass1 and Fail7, but the absolute rates are low for
both because the store is a curated defect library, not a production sample. Of the 1,901 Pass1
pictures, 1,280 carry a box other than Bubble, mostly Bubble Cluster, and 408 carry a presentation tag,
so their pass and the lead's pass are different rules.

## Parked pending the client

The client said they will keep putting pass/fail in the names and did not state the criteria. Nothing
uses this label until these are answered:

1. Is the cut at 0.90 fixed, and is it the same for every line and every product family?
2. What is the score a score of, and what does a band mean operationally?
3. Is the verdict per cavity picture, per pallet, or per product?

Until then the label is a sampling and triage signal only. It is not a training target for pass/fail.

## Evidence

| What | Where |
|---|---|
| The batch as delivered, with per-file hashes | VM `/data/FMD_Data_26082026/frozen_data_20261117/PRISTINE_CONFIRMED/manifest.csv` |
| The storage listing of the prefix | `fmd-temp` container, prefix `PRISTINE_CONFIRMED`, 200 blobs |
| Annotation and split membership for the four repeats | VM `/data/FMD_Data_26082026/frozen_data_20261117/manifest.csv` and `splits/frozendata_split_17labels_70_15_15/split.csv` |
| Detector frame list and empty-label counts | VM `/data/FMD_Data_26082026/fmd_detector_20261110/counts.json` |
| Name-shape and band tables | computed from the frozen store manifest, 13,682 records |
