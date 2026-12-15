---
title: Frozen labels are the annotation of record
date: 2026-12-15
type: decision
status: active
where: docs/decisions/2026-12-15-frozen-labels-are-of-record.md
---

# Frozen labels are the annotation of record

Ruling of 15 December: the frozen annotation dataset (17 November) is the label of record for
everything we train, score and show. Where an earlier annotation vintage disagrees with it, the
frozen label stands and the earlier vintage is history.

## What it settles

The 9 December deck sample `1a_Wrong_1` carries Lens Off Center, Low Dose and Folded Lens. The
frozen annotation says exactly that. The September categorical export filed the same picture under
Multiple Lenses, but that export had no Folded Lens class at all and is superseded by the
multi-label guide. The sample was printed correctly and no correction is raised with the client.

## What stays internal

Exploration of the earlier vintage, including the count of Folded Lens without Multiple Lens in
the frozen set (15 pictures, 6 of them from the September Multiple Lenses folder), is kept in
`reports/deck_sample_check_20261215/`. It is evidence for us, not a question for the client, and it
is not reported unless the user asks.

## The rule for later

If a frozen label ever looks inconsistent with the guide, record the finding in a repo note. Raise
it outside the repo only when the user says so. Frozen stays the label of record until a later
frozen release changes it.
