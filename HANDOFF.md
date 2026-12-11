---
title: Handoff (state of the work)
date: 2026-12-10
type: state
status: active
where: HANDOFF.md
---

# fmd-analysis - Handoff

State only: where to pick up, what is in flight, what is next. History lives in
`docs/sessions/` and the topic docs; the mid-session handoff of 10 December is archived
at `docs/archive/session_handoff_20261210_fmd_study_superseded.md` with
`status: superseded`.

## Next session starts here

**Waiting on the lead, then one push.** The FM&Debris workbook and the two-page
comparison went to the lead on 10 December. The three per-image CSVs are built and
verified but stay local until she answers. On a yes: push the CSVs to the VM and record
where they landed. On changes: rebuild through the generators, never hand-edit, and treat
a sent file as never overwritten.

**Read first:** `docs/wayfinder/fmnd_diagonal_study_map_20261210.md` (the study and its
chain), `docs/sessions/2026-W50.md` (the 9 and 10 December records), and the deliverables
README at `reports/fmnd_study_20261210/README.md`.

## What is built and where

- **FM&Debris workbook:** `reports/fmnd_study_20261210/FMD_Above_Below_Workbook_20261210.xlsx`.
  Diagonal measure, three summary tables (frozen, augmented, total), per-split tables,
  boxes sheet, extra tag-comparison sheet. Gate 1,430 checks and a blind cross-check,
  36 groups, both zero failures.
- **FM&Debris CSVs (local, not pushed):** `frozen_dataset_fmnd_above_below.csv` (13,778),
  `augmented_images_fmnd_above_below.csv` (5,642), `frozen_test_fmnd_above_below.csv`
  (2,071). Columns `image_path`, `fmnd_status` (Above, Below, None).
- **Method comparison:** `reports/fmnd_study_20261210/FMND_Size_Comparison_20261210.docx`
  and its PDF.
- **Task 2 pass/fail lists (done for now):** `reports/passfail_lists_20261209/frozen_dataset_pass_fail.csv`
  (13,778 rows, 5,270 Fail / 8,508 Pass) and `augmented_images_pass_fail.csv` (5,642 rows,
  3,390 Fail / 2,252 Pass, each copy's own delivered labels; md5
  `27a780afb7a236b1ea535fca1d442e1f`). Blind check of both: 16 checks, zero failures.
  The C variant is a defect transplant onto a clear base, so 125 C copies pass where their
  donor failed; inheritance (3,515 / 2,127) is the rejected alternative. Ticket 053 is
  closed; reopen only if the lead revises.
- **Task 2 write-up:** `reports/passfail_writeup_202612/`; the user holds an edited copy
  and is sending it. Do not touch their copy.

## The numbers to quote

- FM&Debris pictures carrying at least one of the four tags: frozen 4,495 (3,948 above,
  547 below), augmented 2,491 (2,222, 269), total 6,986 (6,170, 816).
- Test split: 680 FM&Debris pictures, 599 above, 81 below; 1,391 test pictures carry none.
- Method shift (longest side to diagonal): above 5,918 to 6,170 (+252, +4.3 percent),
  below 1,068 to 816. Foreign Matter +257 (+14.2 percent); HEMA unchanged.
- Pass/fail (frozen, tag-based): 5,270 Fail / 8,508 Pass of 13,778. Full population with
  inherited copy verdicts: 8,785 Fail / 10,635 Pass of 19,420.

## In flight

Nothing running. The A100 is idle.

## Next, in order

1. **Lead input on the FM&Debris workbook and comparison.** Then deliver the four CSVs
   (two pass/fail, two FM&Debris) to the location she decides, and record the destination
   and md5s. Tickets 055 to 059 stay open until that green light; 053 (pass/fail) is closed
   as done for now.
2. **Task 2 list 2 basis is settled.** Built from each copy's own delivered labels
   (3,390 / 2,252); C is a defect transplant onto a clear base, which explains the 125
   copies that pass where their donor failed. No open question remains here.
3. **Task 2 write-up: send and record (ticket 054).** The user's edited copy goes out; the
   decision file and the map closure follow once it is sent.
4. **Registry: frozen LP10 rows added 10 December** (five runs, `phase: frozen`). The OOI7
   detector baseline row waits until its run record is pulled from the VM.
5. **Standalone rule applied (lead, 10 December).** All six local split folders and the
   three frozen folders on the VM carry the fix (same names; old builds archived as
   `*_superseded_20261210`; VM md5s match local). Pass/fail frozen is now 5,269 / 8,509
   (md5 `1b7416fff41a9f09b1bfd4b21b7582a1`), augmented 3,390 / 2,252. The FM&D study loses
   the one Fiber picture (4,494 / 3,947 / 547 frozen); the workbook, the four CSVs and the
   comparison docx all carry the post-ruling numbers, with pre-ruling copies archived as
   `*_pre_standalone`. Decision file: `docs/decisions/2026-12-10-standalone-rule.md`.

## Parked on other people

- **An FMD training set in ADC - on hold until a KT with the other team.** Seven tasks,
  41,749 images, none accepted; `PRODUCTION_20260925` and `PRODUCTION_20261031` wait at
  acceptance and our `ml_engineer` account cannot review them. The 147 add-backs sit in no
  task, and the console's split may not match our 70/15/15 at seed 42.
- **The 200-picture pristine batch.** Staged, parked on the client, three questions open.
- **Excel timesheets.** Parked behind the ESS portal.

## Dropped or closed (10 December)

- **Part 2's augmented arm is dropped.** Srikanth owns the YOLO work; nothing runs here.
- **The streamlit GPU-memory issue is closed.** It was shared with the teammate and is fine
  to close.
- **ADC waits on a knowledge transfer** with the other team; no action from us until then.

## State worth carrying

- **Requirement of record:** fail only on Missing Lens, Multiple Lenses, or a size-flagged
  object of Foreign Matter, Fiber, Extraneous Polymer or HEMA; everything else passes.
  Pass is not limited to any class list. The measured-size proposal stays dropped.
- **Two measures, never mixed:** the client size flag was set on the longest side; the
  study measures the diagonal. The size flag appears only as a comparison.
- **Scale:** 15.337 microns per pixel; 300 microns = 19.5605 px. The diagonal is
  corner-to-corner, rotation-invariant.
- **Populations:** 13,778 labelled originals (9,636 / 2,071 / 2,071) and 5,642 augmented
  copies, every copy train-side, every source train-side.
- **Publication rules:** a sent artifact is never overwritten; a rebuild is a new file;
  `docs/INDEX.md` is generated, never hand-edited.
- **Environment:** `env -u PYTHONPATH .venv/Scripts/python.exe`; Windows files piped to the
  VM need `tr -d '\r'`; MSYS ssh cannot authenticate, use
  `/c/Windows/System32/OpenSSH/ssh.exe -o BatchMode=yes amd-a100-vm`.

## Where the history lives

`docs/sessions/2026-W50.md` covers 7 to 10 December. `docs/sessions/2026-W49.md` covers
1 to 4 December. Decisions are one file each under `docs/decisions/`. The FM&Debris map
is `docs/wayfinder/fmnd_diagonal_study_map_20261210.md`; the Task 2 map is
`docs/wayfinder/task2_pass_fail_csv_map_20261209.md`.
