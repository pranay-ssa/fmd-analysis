---
title: Check of the deck sample the client called Multiple Lens
date: 2026-12-15
type: result
status: active
where: reports/deck_sample_check_20261215/README.md
---

# Sample 1a_Wrong_1: is the annotation consistent with the picture?

The client, on the 9 December deck samples, said `1a_Wrong_1.png` looks like Multiple Lens rather
than Folded Lens. This folder holds the check.

## The picture and its labels

`1a_Wrong_1.png` is `20260815_050342_L26_PalletGHJ0815092454_Cavity15_B01BH3F_Fail6_Score(0.9783475).bmp`,
matched by the caption's model scores (Multiple Lens 0.960, Lens Off Center 0.944, the 4 December
arm). It is a test picture.

| Source | Label |
|---|---|
| Frozen annotation, 17 November (the label space the models use) | P2_LOC, P2_LD, P1_FL. Eleven P2_BB boxes. No P1_ML |
| `Updated Annotations 20260922` (the 15 September categorical export) | P1_ML only, folder `Multiple Lenses` |
| Model, 4 December arm | Multiple Lens 0.960, Lens Off Center 0.944 |
| Production model annotation in the same batch | HEMA 0.995, Multiple Lens 0.99999 |

So the deck printed the frozen tags exactly. The contradiction the client sees is between the
September categorical annotation and the November multi-label annotation.

## What the September export could say

It has no Folded Lens folder at all: 6,097 pictures, 1,437 in Multiple Lenses, 0 in Folded Lens.
A folded lens had to be filed under the nearest single class, and Multiple Lenses was it. Folded
Lens as its own tag arrives with the multi-label guide (rule 4.8).

## Where the 1,437 September Multiple Lenses pictures ended up in the frozen set

1,423 of them are in the frozen set (14 are not). Their frozen tags:

| Frozen outcome | Count |
|---|---:|
| Multiple Lens only | 888 |
| Multiple Lens and Folded Lens | 499 |
| Folded Lens only | **6** |
| Neither | 30 |

The picture in the deck is one of the 6. Across the whole frozen set, Folded Lens appears on 586
pictures: 571 with Multiple Lens, 15 without. So Folded Lens without Multiple Lens is rare (15
pictures), and only 6 of the 1,423 that were once called Multiple Lenses became that.

## What the pixels show

Checked at native resolution, brightness-stretched because the frame is genuinely low dose
(brightest pixel 86 of 255, mean 20.7). The lens is one lens folded over onto itself: the flap's
edge runs continuously into the main lens outline, with no second outline and no gap. Under guide
4.7 ("Do not apply this tag if only a single intact or connected lens is present") and 4.8
(folding is defined by overlapping portions), the frozen tags are defensible and Multiple Lens is
a false positive caused by the overlap.

## Reading

The deck was faithful and the annotation of record matches the guide's wording. But the client is
not misreading: their own September annotation said Multiple Lens, the model and the older
production model both said Multiple Lens, and only 6 of 1,423 such pictures were re-tagged Folded
Lens only in November. It is a borderline annotation where the single-connected-lens exception of
4.7 was applied.

**Ruling, 15 December:** the frozen annotation is the label of record. The sample was printed with
the right tags; Multiple Lens is the model's false positive on this picture. The September vintage,
the 6 flips and the 15 Folded-Lens-only pictures stay here as internal evidence. They are not put
to the client and are not reported. See
`docs/decisions/2026-12-15-frozen-labels-are-of-record.md`.

## Why it stays here

The exploration is useful for the next annotation question we get asked, so it is kept with the
crops and the join. It is not a deliverable: the client accepted the deck, and the frozen set is
what every model is trained and scored on.

## Files

`sample_crop.png`, `fold_native.png`, `fold_bright.png` (the picture and the fold at native
resolution), `frozen_tags.csv` (the frozen tag join), `sept_ml_names.json`, `join_sept_ml.py`.
