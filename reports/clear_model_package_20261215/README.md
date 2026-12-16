---
title: Client model package for the eleven-output Clear model
date: 2026-12-15
type: result
status: active
where: reports/clear_model_package_20261215/README.md
---

# Client model package: eleven-output model (ten defect tags plus Clear)

Package prepared on the lead's instruction of 15 December: the trained multilabel CNN, inference
code, requirements and a short README, nothing extra. Shared in the group on 15 December 2026 and
open for feedback from the lead and the team. Not yet sent to the client.

## What was built

Staged copy: `handover/FMD_Clear_Model_Package_20261215/`.
Client-facing zip: `handover/FMD_Clear_Model_Package_20261215.zip`
(md5 `e95779b0bd44b6abf7f8622e936a595c`).

Source run: `experiments/frozen_data_experiments/multilabel_lp10/runs/20261214_resnet50_224_seed42_lp10clear_frozen_gpu/`
(registry id `frozen_lp10_clear_frozen_20261214`). Weights: `final.pt`, 94,422,122 bytes,
md5 `78520b75eb0816aeca6a0065b6424872`, pulled from the run folder on the VM.

The config is generated from the run's own `metrics.json` by `make_config.py`: output column
order (`config.output_columns`), per-class plain names and thresholds
(`thresholds.per_class[<code>].threshold`, all source `val`), `imgsz` 224, and the ImageNet
mean/std and `Resize((224, 224))` transform used by the trainer's `LensDataset`. The trainer's
uppercase `CLEAR` column is written as `Clear` in the client config. The class table in the
README is the same 11 classes and thresholds.

Thresholds shipped as recommended settings: 0.15, 0.65, 0.60, 0.85, 0.20, 0.50, 0.70, 0.60,
0.95, 0.85, 0.95 in output-column order. The README says they were chosen per class on held-out
validation pictures to maximise F1, that they are editable in the config, and that they apply
to images like the validation pictures.

## Verified on the VM as the client runs it

Copied the package (scripts, config, README, weights) to `/tmp/clear_pkg_check` on the VM,
wrote a test config with a real test picture as `image_path`, and ran `predict.py` with
`/home/pranayp/fmd-analysis/.venv/bin/python` (Python 3.12, torch 2.14.1+cu126, torchvision
0.29.1+cu126, Pillow 12.3.0; CPU scoring).

- Clean test picture: Clear 0.9987 FLAGGED, all ten defect classes not flagged; saved test
  scores 0.999 Clear and every defect score under 0.07. Run exit 0.
- No Lens test picture: No Lens 0.9991 FLAGGED, Clear 0.0023; saved test scores 0.999 No Lens,
  0.002 Clear, all other classes below 0.85. Run exit 0.
- `weights_only=True` load, column order and thresholds all fire as recorded. The CPU fp32
  scores differ from the saved CUDA autocast scores by up to about 0.014 on a mid-range class
  (Dirty Camera 0.8297 against 0.816); flags are unchanged. The saved file rounds scores to
  3 decimals.
- Both pictures come from the saved `predictions.npz` test rows (index 1356 clean, index 4
  No Lens); expected scores were read from `results/predictions.npz`.
- `--csv` mode, added on 15 December after the user pointed to the dataset CSV format: a two-row
  CSV with an `image_path` column of full paths produced `images_predictions.csv`, 2 rows and
  23 columns (path, then score and 1/0 flag for each of the 11 classes); flags were CLEAR only
  on the clean picture and P1_NL only on the No Lens picture. Single-image mode still returns
  the same scores. Scratch directory removed after the check. Input CSVs join like the repo's
  own exports, which use `image_path` and absolute paths.

## Blind run on the VM GPU (15 December)

`predict.py` now chooses a CUDA GPU when one is available and the CPU otherwise; `--device cpu`
or `--device cuda` overrides it. On CUDA it runs the model under float16 autocast, the same
path the trainer used to produce the saved test scores; on CPU it runs float32.

The blind test CSV is `blind_test_20261215/blind_test_images.csv`: 1,391 rows, one column
`image_path`, built from the saved test row order with the image root prefix and no labels.
Passed to the package on the VM as the client would run it (`--csv blind_test_images.csv
--out blind_test_predictions.csv`), with a scratch copy of the weights and the package files.

- `wrote 1391 rows to blind_test_predictions.csv (device: cuda)`; 1 min 39 s wall clock for
  1,391 images (one image per forward pass; the transform runs on CPU).
- Output schema: 23 columns, `image_path` then for each of the 11 classes the score column
  (code, 6 decimals) and the flag column (`<code>_flag`, 1 or 0). Class order:
  P1_MPP, P1_ML, P2_LOC, P2_DC, P1_NL, P1_FL, P2_LD, P1_COC, P2_FOV, P1_PPM, CLEAR.
- Comparison `check_blind_run.py` against the run's saved record:
  rows 1,391 and order matches the test rows; score difference vs the saved 3-decimal file
  max 0.0055, mean 0.00006; 0 flag mismatches across 11 classes and 1,391 pictures; per-class
  fired count, F1, precision and recall equal `metrics.json` for all 11 classes; exact match
  0.8699, hamming 0.0154, macro F1 0.9321, macro AUPRC 0.9465; pass/fail under the lens-only
  rule TA 1,038, FR 18, TR 328, FA 7 and TAR 98.30, FRR 1.70, TRR 97.91, FAR 2.09, equal to the
  15 December workbook.
- The first blind attempt failed at the first row with a `TypeError`: the GPU edit had dropped
  the batch index before `tolist()`. Fixed (`cpu()[0].tolist()`), rerun, then this result.
- Prediction output kept at `blind_test_20261215/blind_test_predictions.csv`; VM scratch
  directory removed after the run.

## Readability pass (15 December, after the user verified on the VM)

`predict.py` was rewritten for a first-time reader: one-line comments on the whys (weights-only
load, training transform, GPU half precision, relative CSV paths), f-string table output, and
the unused `--path-column` option removed (the CSV column is `image_path`, as our exports use).
Behaviour kept: on the VM as `pranayp`, the single-image table is identical and the full 1,391-row
run is byte-identical to `blind_test_20261215/blind_test_predictions.csv`
(md5 `88bbdcfea55904949bb3bbcbdbc1603e`). The VM package copy was refreshed and the zip rebuilt.

## Client-facing rules applied

- Client README has no repository header, no paths, run names, ticket ids, version tags or
  role words. The repository copy keeps the five-line header; `build_zip.py` strips it for the
  zip and raises if internal strings remain. No em dashes.
- `requirements.txt` holds floors only (`torch>=2.0`, `torchvision>=0.15`, `pillow>=9.0`); the
  tested versions are named in the README.
- Preprocessing (resize to 224 x 224, ImageNet normalise) lives in `predict.py`, matching the
  trainer's transform, so the client passes an image and nothing else.
- `predict.py` accepts one image (config `image_path` or `--image`) or a CSV list (`--csv`,
  optional `--out`). The CSV output is one row per image: path, then score and 1/0 flag per
  class, with the 23 column names listed in the README and checked against the blind-run header.
  The CSV mode is additive and can be dropped if the lead wants single-image only.

## Open point for the lead

The per-class thresholds are the run's validation-chosen cuts under the older selection:
0.05-0.95 grid, maximum F1 on validation, minimum 10 validation positives, one seed. By
`docs/reference/threshold_protocol.md` they are provisional (the protocol asks for a 0.01-0.99
grid, a validation precision floor of 0.5, plateau centre and two seeds). The package labels
them as chosen on held-out validation pictures; the lead decides whether to ship as the first
version or re-derive under the protocol first.

## Files here

- `make_config.py` - rebuilds the package `config.json` from the run's `metrics.json`.
- `build_zip.py` - builds the zip from the staged package with the repo header stripped from
  the client README and checks the class count.
- `check_blind_run.py` - compares the blind GPU predictions CSV against the run's saved test
  record (schema, order, scores, flags, per-class metrics, pass/fail counts).
- `blind_test_20261215/` - the 1,391-row test CSV and the predictions CSV from the blind run.

Status: shared in the group on 15 December 2026, awaiting feedback; not yet sent to the client.
A sent artifact is never overwritten; a revision is a new file.
