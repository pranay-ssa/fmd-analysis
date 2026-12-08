---
title: Exploration against frozen, and the lead-only run gate
date: 2026-12-07
type: decision
status: active
where: docs/decisions/2026-12-07-exploration-vs-frozen.md
---

# Exploration against frozen, and the lead-only run gate

## Decision

1. Every experiment run or ideated before the frozen dataset was received on
   2026-11-17 is **exploration**. Its methods, arenas and pitfalls carry into
   the frozen work; its numbers do not. A delta measured on an exploration row
   is never quoted against a frozen-data run, and an exploration verdict is not
   a result on the frozen set.
2. Only work trained or scored on `frozen_data_20261117` or on a
   `frozen_70_15_15_*` split is quotable as a project result.
3. **A new experiment runs only when the lead asks for it.** Nothing is
   launched on our own initiative, including arms already ideated in the
   registry.
4. Answers settled before this decision stand until the user says otherwise.

## Why

The pre-frozen work ran against splits that no longer exist: the crop 346/88
arena, the 10-class AABB conversion, the per-line splits and the exp3 pilot
splits. The frozen annotation also replaced the label space those runs were
scored in. An exploration number placed beside a frozen number implies a
comparison the data cannot support, which is how a method finding becomes a
quoted result.

The run gate follows from the same point. Twenty-five arms are ideated and
never run; without a gate the registry reads as a queue rather than a backlog.

## What changed

`experiments/registry.json` moved to `schema_version` 3. It carries a
`data_phase` block third in the file and a `phase` field on all 58 experiment
rows and all 4 pending reruns. The block records the 2026-11-17 cutoff, the
limit on exploration numbers, and the run gate. The change was written by
`experiments/mark_exploration_phase.py`, which refuses to run unless the schema
is still 2, so re-running it is a no-op rather than a second apply. Row order,
ids and every `results` block were asserted unchanged across the write.

## The registry backlog, decided 2026-12-07

Of the 31 rows that were neither done nor closed:

| Outcome | Rows |
|---|---|
| Kept, active | `consolidated_obb`, `consolidated_s_obb`, `armC_p6_scale`, `imgsz_1280` (unparked), `data_iou_ceiling`, `detect_two_class_picture`, `cascade_detector_plus_tags` |
| Stay parked | `scale_m_obb`, `scale_deeper_only_obb`, `p2_small_head`, `neck_bifpn`, `freeze_backbone` |
| Dropped | the 9 `mc_*` arms, the 4 `res_*` arms, `data_missing_box_noise`, `aug_small_object`, `model_scale_s`, `tag_manifest_multihot`, `tag_head_multilabel`, `debris_family_merge` |

Dropped rows are kept in the registry with `status: dropped`, not deleted. They
are the record of what was considered and on what grounds.

## What this does not change

- Exploration rows keep their numbers. They are history, not evidence for the
  frozen set.
- The frozen runs already on record (the three LP10 arms, the aug2 arm and the
  OOI7 detector baseline) stay where they are, in their own experiment folders
  and READMEs. Giving them registry rows is a separate open decision.
- Nothing here authorises a run. The gate in decision 3 is the only route to
  GPU time.
