---
title: Handoff (state of the work)
date: 2026-12-14
type: state
status: active
where: HANDOFF.md
---

# fmd-analysis - Handoff

State only: where to pick up, what is in flight, what is next. History lives in
`docs/sessions/`. The 10 December handoff is archived at `docs/archive/handoff_20261210.md`
with `status: superseded`.

## Next session starts here

**One file waits to be sent, and one set of answers waits to be written down.** The Clear-tag
report is built and checked; it goes to the lead when the user says so. The client's answers from
the 14 December meeting are not yet in the repo: once they are known, they go into the session doc
and, where they set a rule, into `docs/decisions/`, before anything is rebuilt.

**Read first:** `reports/clear_tag_20261214/README.md` (the report and its numbers),
`docs/sessions/2026-W51.md` (14 December), `docs/sessions/2026-W50.md` (7 to 10 December), and
`docs/wayfinder/fmnd_diagonal_study_map_20261210.md`.

## What is built and where

- **Clear-tag report, not sent.** `reports/clear_tag_20261214/` holds the docx and PDF (three
  pages, two figures), the build spec, the chart script, the styling script and a README. Every
  page was rendered and inspected; no split table, no orphan heading, no path or role word.
- **Pass/fail lists, shared with the team 14 December.**
  `reports/passfail_lists_20261209/frozen_dataset_pass_fail.csv` (13,778 rows, 5,269 Fail /
  8,509 Pass, md5 `1b7416fff41a9f09b1bfd4b21b7582a1`) and
  `augmented_images_pass_fail.csv` (5,642 rows, 3,390 Fail / 2,252 Pass, md5
  `27a780afb7a236b1ea535fca1d442e1f`). 124 C copies pass where their donor failed.
- **Above/below CSVs, built and verified, not shared.**
  `frozen_dataset_fmnd_above_below.csv` (13,778 rows; md5 `d6a21bb6cd694411cb7a382aefe9fe73`),
  `augmented_images_fmnd_above_below.csv` (5,642; md5 `ee95755158d4b5d795c32baba9e4c473`),
  `frozen_test_fmnd_above_below.csv` (2,071; md5 `df6b3372be9c11a526496b30cebfceac`).
- **FM&Debris workbook:** `reports/fmnd_study_20261210/FMD_Above_Below_Workbook_20261210.xlsx`;
  1,430 checks and a blind cross-check of 36 groups, both zero failures.
- **Method comparison:** `reports/fmnd_study_20261210/FMND_Size_Comparison_20261210.docx` and its
  PDF; 165 checks, zero failures.
- **Task 2 write-up:** `reports/passfail_writeup_202612/`. The user holds an edited copy; whether
  it went out with the CSVs is unrecorded, so that line stays open.

## The numbers to quote

- FM&Debris pictures carrying at least one of the four tags: frozen 4,494 (3,947 above, 547
  below), augmented 2,491 (2,222, 269), total 6,985 (6,169, 816).
- Test split: 680 FM&Debris pictures, 599 above, 81 below; 1,391 test pictures carry none.
- Method shift, longest side to diagonal: above 5,917 to 6,169 (+252, +4.3 percent), below
  1,068 to 816. Foreign Matter 1,810 to 2,067 (+257, +14.2 percent); HEMA unchanged at 1,281.
- Pass/fail, frozen, tag-based: 5,269 Fail / 8,509 Pass of 13,778. Augmented: 3,390 / 2,252.
- **Clear as an eleventh output, original pictures only:** ten tags 0.952 on the 1,356 tagged
  test pictures, against 0.961 for the same training set without the output. Clear 0.902 average
  precision over 1,391 test pictures; 35 of 35 held-out clean pictures called Clear; 0 of 35
  fired a defect tag; 2 of 1,356 defective pictures called Clear. One run.
- The other two arms of 14 December: negatives 0.9654 against 0.9660, Clear on augmented 0.9625
  against 0.9660 (both on the augmented table).
- Inference: 5.96 ms per picture over 1,391 pictures, on the A100; training 37.8 s per epoch.

## In flight

Nothing running. The A100 is Srikanth's for his YOLO run; our GPU jobs touched it only long enough
to finish, under a 10 GiB cap.

## Next, in order

1. **Send the Clear-tag report** when the user says so, and record where it went. A sent artifact
   is never overwritten; a revision is a new file.
2. **Write down the client's answers** from the 14 December meeting. Two questions were put: the
   diagonal reading as the measure of record, and Clear as a training tag. The Clear tag has since
   been run on the original pictures; the diagonal answer still gates tickets 055 to 059.
3. **Deliver the above/below files** once the destination is confirmed; record the md5s here.
4. **Second seed on the two Clear arms** if the 0.008 is to be quoted. One run each is all we have.
5. **The lead's feature-layer idea, not started:** P2, P3, P4 and P2, P3, P4, P5, "to give higher
   dimension feature maps more weightage as the defects are tiny". It is an architecture change on
   the CNN and needs its own arm and ticket, framed against the Folded Lens weakness.
6. **ADC: no action until the lead decides.** The knowledge-transfer request was conveyed on
   14 December; the admin team and the people working in Armor hold the access. Seven tasks,
   41,749 images, none accepted.
7. **OOI is on hold by instruction:** `docs/decisions/2026-12-14-ooi-on-hold.md`.

## Parked on other people

- **The client:** the diagonal reading; the three questions behind the 200-picture pristine batch.
- **The lead:** whether the admin team can support the ADC training set, and whether the Clear
  output becomes a permanent part of the label space.
- **Nobody here:** the Excel timesheets, replaced by the ESS portal (parked 7 December).

## State worth carrying

- **Requirement of record:** fail only on Missing Lens, Multiple Lenses, or a size-flagged object
  of Foreign Matter, Fiber, Extraneous Polymer or HEMA; everything else passes.
- **Two measures, never mixed:** the client size flag was set on the longest side; the study
  measures the diagonal.
- **Scale:** 15.337 microns per pixel; 300 microns = 19.5605 px.
- **Populations:** 13,778 labelled originals (9,636 / 2,071 / 2,071) and 5,642 augmented copies,
  every copy train-side, every source train-side. 238 pictures carry no label: 42 in the store,
  196 from the pristine delivery.
- **Clear is not a class in the frozen label space**; a Clear column exists only in the two arms
  built for it, and it is not yet a rule.
- **The published frozen split has two defects.** Its `meta.json` keeps pre-ruling class totals
  (P2_DC 1,991 against 1,841 on disk), and its `image_path` column holds bare filenames. Any new
  table built on it must normalise the paths; the Clear-on-frozen table does, and says so in its
  README. The folder itself is read-only.
- **OOI is out of scope by instruction.**
- **Published split folders are read-only** (`docs/decisions/2026-12-14-split-isolation.md`).
- **Publication rules:** a sent artifact is never overwritten; a rebuild is a new file;
  `docs/INDEX.md` is generated, never hand-edited.
- **Environment:** `env -u PYTHONPATH .venv/Scripts/python.exe`; MSYS ssh cannot authenticate, use
  `/c/Windows/System32/OpenSSH/ssh.exe -o BatchMode=yes amd-a100-vm`; `nvidia-smi` is dead on this
  box (NVML driver mismatch) while CUDA works, so read memory through `torch.cuda.mem_get_info()`.

## Where the history lives

`docs/sessions/2026-W51.md` covers 14 December; `2026-W50.md` covers 7 to 10 December; `2026-W49.md`
covers 1 to 4 December. Decisions are one file each under `docs/decisions/`. The FM&Debris map is
`docs/wayfinder/fmnd_diagonal_study_map_20261210.md`; the Task 2 map is
`docs/wayfinder/task2_pass_fail_csv_map_20261209.md`.
