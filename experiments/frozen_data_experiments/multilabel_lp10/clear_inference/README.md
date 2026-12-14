---
title: Reading - what the two models say about pictures with no label
date: 2026-12-14
type: result
status: active
where: experiments/frozen_data_experiments/multilabel_lp10/clear_inference/README.md
---

# Reading: pictures with no label

The workbook this spec builds, `clear_picture_inference_draft_20261209.xlsx`, was never sent.
This note records what the saved per-picture results say, because the reading is now an input to
an open client question: whether pictures that carry no label join training under a Clear tag.

## Population

238 pictures that carry no label: 42 Clear pictures held in the frozen store and 196 from the
200-picture delivery. The 4 pictures the store already holds by content fingerprint are
excluded, so nothing is counted twice. Both arms scored the identical 238 pictures in the
identical order (`read_failures: 0`).

## What fires

Counts are pictures on which the tag sits above that tag's own chosen cut, re-derived from
`results_baseline.csv` and `results_augmented.csv`:

| Population | Pictures | Baseline, any tag | Augmented, any tag | Baseline at 0.50 | Augmented at 0.50 |
|---|---:|---:|---:|---:|---:|
| Clear pictures in the store | 42 | 32 | 34 | 37 | 39 |
| Pictures from the delivery | 196 | 164 | 165 | 174 | 182 |
| All | 238 | 196 | 199 | 211 | 221 |

Per tag over all 238 pictures:

| Tag | Baseline | Augmented |
|---|---:|---:|
| Dirty Camera | 149 | 95 |
| Lens Off Center | 45 | 110 |
| Multiple Lens | 38 | 17 |
| Foreign Matter | 1 | 1 |
| Non-uniform Lighting | 0 | 1 |
| Every other tag | 0 | 0 |

## Reading

A picture with nothing on it should score low everywhere. Instead four in five clear pictures
clear at least one tag on one of the two arms, and the tags that fire are the lens-condition
tags: Dirty Camera, Lens Off Center and Multiple Lens. The two arms split their preference
(the baseline prefers Dirty Camera, the augmented arm Lens Off Center), but neither stays
silent.

The structural reason is in the label space: Clear is not one of the trained classes
(`docs/decisions/2026-11-19-clear-excluded-frozen.md`), so a clean picture has no correct answer
available to it and the nearest lens-condition tag takes the mass. That is a statement about the
class list, not about image quality, and it is why the same pictures cannot be read as evidence
that the capture was dirty.

## Where these pixels already train

They are not absent from training. 825 of the 5,642 training copies are the C variant, and a C
copy is a defect cut from its source picture and pasted onto one of these pristine pictures: four
sampled copies each match a pristine picture at 0.9999 on a coarse correlation, where the best
store picture in a 407-picture sample reaches 0.9955. The pixels therefore train, but always
under a transplanted defect label and never as an example of a clean picture.

The variant split over the 5,642 copies: A 2,113, B 1,162, C 825, D 1,132, Dfull 410. Of the five
variants, C is the one built on a pristine base; B and D keep their own source picture, and the
Dfull base was not settled by the probe.

## What it does not show

- It does not measure accuracy: 196 of these 238 pictures carry no label, so there is no
  ground truth for them beyond "nothing is annotated".
- It does not separate a clean picture the model doubts from a picture the annotators skipped.
- It says nothing about the 13,778 labelled originals, where these tags do have labels.

## Rebuild and check

```bash
cd experiments/frozen_data_experiments/multilabel_lp10/clear_inference
env -u PYTHONPATH ../../../../.venv/Scripts/python.exe build_clear_inference_workbook.py
env -u PYTHONPATH ../../../../.venv/Scripts/python.exe verify_clear_inference_workbook.py
```

The counts above were recomputed from the CSVs on 14 December; they reproduce
`summary_baseline.json` and `summary_augmented.json` exactly.
