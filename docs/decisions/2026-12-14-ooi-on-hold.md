---
title: OOI is on hold by instruction
date: 2026-12-14
type: decision
status: active
where: docs/decisions/2026-12-14-ooi-on-hold.md
---

# OOI is on hold by instruction

## The instruction

OOI work is on hold from our side. We have not been instructed to work on it, so we do not
work on it. This covers new OOI experiments, new OOI label tables, any OOI arm on the VM, and
the OOI rows in `experiments/registry.json` that are still open.

## What already exists stays where it is

The OOI results are not being used by the team, so they are kept, not deleted and not pulled:

| Location | What it holds |
|---|---|
| `/home/pranayp/frozen_data_experiments/detector_ooi7` | the OOI7 detector experiment and its runs |
| `/data/FMD_Data_26082026/fmd_detector_frozen_ooi7_20261201` | the OOI7 freeze dataset |
| `run/ooi_matrix_20261104`, `run/multilabel_ooi_20261104` | local matrix and label-table evidence |
| `experiments/multilabel_ooi`, `src/yolo_ooi` | local readers and the detector source |

Nothing on the VM is deleted, moved or archived while the hold stands, and no OOI result is
quoted in a lead artifact.

## What this closes

The OOI7 detector baseline row in the registry stays unwritten. It was waiting on a run record
from the VM; with the hold in force there is nothing to pull for it.

## Reopen

On an instruction to work on OOI from the lead or the client. The hold is not a judgement on
the results; it is a scope decision, so reopening it does not require re-verifying the earlier
runs first.
