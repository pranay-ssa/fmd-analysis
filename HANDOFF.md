---
title: Handoff (state of the work)
date: 2026-12-16
type: state
status: active
where: HANDOFF.md
---

# fmd-analysis - Handoff

State only: where to pick up, what is in flight, what is next. History lives in
`docs/sessions/`. The 15 December handoff is archived at `docs/archive/handoff_20261215.md`
with `status: superseded`.

## Next session starts here

**Two artifacts are out and one waits for a go-ahead, and one set of answers waits to be
written down.** The Clear-tag report is built and checked; it goes to the lead when the user
says so. The eleven-output model package was shared in the group on 15 December and is open
for feedback. The client's answers from the 14 December meeting are not yet in the repo: once
they are known, they go into the session doc and, where they set a rule, into
`docs/decisions/`, before anything is rebuilt.

**The local MLflow mirror resumes today (16 December).** The server is stopped; the store at
`D:/mlflow/` holds the 9 frozen runs and 3 saved views. Start it with
`tools/mlflow_local/.venv/Scripts/python.exe tools/mlflow_local/serve.py`, then read
`docs/reference/mlflow_local_howto.md`. The next build for that work is the live-logging hook
(`log_run.py <run_dir>`) at the end of the next frozen run; exploration rows stay out.

**Read first:** `reports/clear_tag_20261214/README.md` (the report and its numbers),
`reports/clear_model_package_20261215/README.md` (the client package and blind run),
`docs/sessions/2026-W51.md` (14 and 15 December), `docs/sessions/2026-W50.md` (7 to 10
December), and `docs/wayfinder/fmnd_diagonal_study_map_20261210.md`.

## What is built and where

- **Client model package, shared in the group on 15 December; open for feedback.**
  `handover/FMD_Clear_Model_Package_20261215/` holds `final.pt` (94,422,122 bytes),
  `predict.py`, `config.json`, `requirements.txt` and the client README; the zip is
  `handover/FMD_Clear_Model_Package_20261215.zip` (md5 `e95779b0bd44b6abf7f8622e936a595c`).
  Source run `frozen_lp10_clear_frozen_20261214`. Blind run on the VM GPU over the 1,391 test
  pictures matched the saved record (0 flag mismatches, macro F1 0.9321, macro AUPRC 0.9465,
  TAR 98.30 / FRR 1.70 / TRR 97.91 / FAR 2.09). Not yet sent to the client. The weight file
  and the zip are not in git; `build_zip.py` rebuilds the zip from the folder.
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
- **YOLO reading guide and one-run plan, not run.** `docs/research/yolo_p2_weighting_reading_guide_20261215.md`
  (plus `.html` and `.docx`), `docs/research/yolo_frozen_audit_20261215.md`,
  `docs/research/yolo_tiny_defect_evidence_20261215.md`, and the plan
  `docs/design/yolo11m_p2_weighted_fusion_plan_20261215.md` (E4 WConcat). No GPU job and no VM
  file changed.
- **Local MLflow mirror:** 9 frozen-phase runs in 2 experiments (`fmd/frozen/lp10` with 8,
  `fmd/frozen/17col` with 1) on http://127.0.0.1:5000, store `D:/mlflow/`. Run names are the
  registry ids (`frozen_lp10_baseline`, ...). Saved views: "Ten-tag results (comparable)",
  "All lp10 arms (Clear flagged)", "17-column results". `verify.py` passes on all 9. Start
  with `tools/mlflow_local/serve.py`; how-to in `docs/reference/mlflow_local_howto.md`;
  decision in `docs/decisions/2026-12-15-local-mlflow-mirror.md`.
- **Frozen split files, 10 December correction verified 15 December.** Parent split 34 checks,
  LP10 20, OOI7 22, all pass. Parent `labels_17.csv` md5 `45d8682d4f1d2f816d9cb6d748a0979b`,
  `gates_4.csv` `96fd5b1913fe4b121bd366cdacfe7e74`; LP10 `labels_10.csv`
  `bb63394a1b52982ea369ce131da749a8`; OOI7 `labels_7.csv`
  `b293e54df9c7fc489aa40793a12ac387`, `gates_4.csv` `4b36369a900fe8d2f16d6ea3f2d655be`.
  OOI7 holds 10,160 rows (7,108 / 1,528 / 1,524); LP10 9,199 (6,446 / 1,397 / 1,356).

## The numbers to quote

- Clear model on the frozen test pictures (1,391 pictures, 1,056 passing / 335 failing):
  TA 1,038, FR 18, TR 328, FA 7; TAR 98.30, FRR 1.70, TRR 97.91, FAR 2.09. Macro F1 0.9321,
  macro AUPRC 0.9465, exact match 0.8699, hamming 0.0154. Clear 0.902 average precision.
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
  The client package on the VM GPU scored 1,391 pictures in 1 min 39 s (one picture per pass).
- YOLO on the frozen split (teammate's runs): E1 YOLO11m-P2 mAP50 0.483 / mAP50-95 0.272,
  74.2% boxes found, 44 ms per picture; E2 ConvNeXt-Tiny-P2 0.498 / 0.277 at 142.9 ms.

## In flight

No job is running. The local MLflow server is stopped; restart it with
`tools/mlflow_local/serve.py`. The A100 is Srikanth's for his YOLO run; our GPU jobs touched it
only long enough to finish, under a 10 GiB cap.

## Next, in order

1. **Send the Clear-tag report** when the user says so, and record where it went. A sent artifact
   is never overwritten; a revision is a new file.
2. **Watch for feedback on the model package.** A revision is a new file. The per-class
   thresholds are provisional under `docs/reference/threshold_protocol.md`; the lead decides
   whether to ship as a first version or re-derive them first.
3. **Write down the client's answers** from the 14 December meeting. Two questions were put: the
   diagonal reading as the measure of record, and Clear as a training tag. The Clear tag has since
   been run on the original pictures; the diagonal answer still gates tickets 055 to 059.
4. **Deliver the above/below files** once the destination is confirmed; record the md5s here.
5. **Second seed on the two Clear arms** if the 0.008 is to be quoted. One run each is all we have.
6. **YOLO E4 WConcat, designed not run.** The plan is
   `docs/design/yolo11m_p2_weighted_fusion_plan_20261215.md`: about 22 h of A100 time, and the
   card is Srikanth's for his run, so it needs the lead's go-ahead and a free window.
7. **ADC: no action until the lead decides.** The knowledge-transfer request was conveyed on
   14 December; the admin team and the people working in Armor hold the access. Seven tasks,
   41,749 images, none accepted.
8. **OOI is on hold by instruction:** `docs/decisions/2026-12-14-ooi-on-hold.md`.
9. **MLflow mirror (resumes 16 December):** restart the server and continue from the how-to. The
   next build is `log_run.py <run_dir>` so the ml-runner logs a frozen run when it finishes; the
   exploration rows still stay out, and nothing is logged to the ADC server from this tool.
10. **Stale references outside the split fix:** `vm/ops/build_lp10_*.py` and the trainaug
    `meta.json` files still name the old LP10 base md5 `3a6b04eed104dc40ee16f6a8cfd20236`. The
    published splits are not affected.

## Parked on other people

- **The client:** the diagonal reading; the three questions behind the 200-picture pristine batch.
- **The lead:** feedback on the model package; whether the admin team can support the ADC training
  set; whether the Clear output becomes a permanent part of the label space.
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
- **The published frozen split has one defect.** Its `image_path` column holds bare filenames;
  the full path is in `image_full_path`. Any new table built on it must use the full-path column
  (or prefix the picture folder); the Clear-on-frozen table does, and says so in its README. The
  folder itself is read-only. The per-split `meta.json` totals were re-synced to the tables on
  15 December and now match them on disk.
- **Split populations after the 10 December correction:** parent 13,778 (9,636 / 2,071 / 2,071),
  LP10 9,199 (6,446 / 1,397 / 1,356), OOI7 10,160 (7,108 / 1,528 / 1,524); 5,581 pictures sit in
  both heads. Gate totals: Foreign Matter 1,400, Fiber 1,303, Extraneous Polymer 1,013, HEMA 337.
- **The frozen box table of record is `frozen_data_20261117/v2_20261124/labels/boxes.csv`**
  (120,111 boxes over the 7 object codes). The 17 November `labels/boxes.csv` is superseded; a
  label/box check against it reports 156 false mismatches.
- **OOI is out of scope by instruction.**
- **Published split folders are read-only** (`docs/decisions/2026-12-14-split-isolation.md`).
- **Publication rules:** a sent artifact is never overwritten; a rebuild is a new file;
  `docs/INDEX.md` is generated, never hand-edited.
- **Environment:** `env -u PYTHONPATH .venv/Scripts/python.exe`; MSYS ssh cannot authenticate, use
  `/c/Windows/System32/OpenSSH/ssh.exe -o BatchMode=yes amd-a100-vm`; `nvidia-smi` is dead on this
  box (NVML driver mismatch) while CUDA works, so read memory through `torch.cuda.mem_get_info()`.

## Where the history lives

`docs/sessions/2026-W51.md` covers 14 and 15 December; `2026-W50.md` covers 7 to 10 December; `2026-W49.md`
covers 1 to 4 December. Decisions are one file each under `docs/decisions/`. The FM&Debris map is
`docs/wayfinder/fmnd_diagonal_study_map_20261210.md`; the Task 2 map is
`docs/wayfinder/task2_pass_fail_csv_map_20261209.md`.
