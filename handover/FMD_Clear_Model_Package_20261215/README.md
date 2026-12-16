---
title: Presentation defect classifier inference package
date: 2026-12-15
type: reference
status: active
where: handover/FMD_Clear_Model_Package_20261215/README.md
---

# Presentation Defect Classifier: model and inference package

This package scores images with the trained model and prints or writes a score and a flag for each of eleven classes: ten presentation defect classes and Clear. The model is a ResNet-50 image classifier with eleven independent outputs.

## Contents

- `final.pt` - the trained model weights.
- `predict.py` - the scoring script. It loads the model, scores one image or a CSV list of images, and returns the predictions.
- `config.json` - settings: which weights file to use, which image to score, and each class's name and threshold.
- `requirements.txt` - the Python packages needed.
- `README.md` - this file.

## Setup

Python 3.10 or newer is required. Tested with Python 3.12, PyTorch 2.14, torchvision 0.29 and Pillow 12.3 on CPU and on an NVIDIA A100 GPU.

```
pip install -r requirements.txt
```

A GPU is optional. The script uses a CUDA GPU when one is available and the CPU otherwise. Pass `--device cpu` or `--device cuda` to choose.

## Scoring an image

Open `config.json` and set two paths:

- `checkpoint`: path to the weights file (by default `final.pt`).
- `image_path`: path to the image to score.

Then run:

```
python predict.py
```

To score an image without editing the config, pass its path on the command line:

```
python predict.py --image path/to/image.bmp
```

A different config file can be passed with `python predict.py --config other_config.json`.

## Scoring a list of images

To score every image in a CSV file:

```
python predict.py --csv images.csv
```

The CSV needs a column named `image_path` holding the path of each image. Full paths are used as given; relative paths are resolved from the CSV file's folder.

Predictions are written to `images_predictions.csv` beside the input CSV, or to the path given with `--out`:

```
python predict.py --csv images.csv --out predictions.csv
```

The output has one row per image and 23 columns in this order:

`image_path`, `P1_MPP`, `P1_MPP_flag`, `P1_ML`, `P1_ML_flag`, `P2_LOC`, `P2_LOC_flag`, `P2_DC`, `P2_DC_flag`, `P1_NL`, `P1_NL_flag`, `P1_FL`, `P1_FL_flag`, `P2_LD`, `P2_LD_flag`, `P1_COC`, `P1_COC_flag`, `P2_FOV`, `P2_FOV_flag`, `P1_PPM`, `P1_PPM_flag`, `CLEAR`, `CLEAR_flag`.

`image_path` repeats the path from the input row. Each score column holds the model's score (0 to 1) for that class, and its `_flag` column holds 1 when the score is at or above the class threshold and 0 otherwise.

## Reading the output

Each row shows one class: its name, code, threshold, score and flag. The score is the model's confidence, from 0 to 1, that the class is present. A class is `FLAGGED` when its score is at or above that class's threshold, and a picture can have more than one class flagged.

| Code | Class | Threshold |
|---|---|---:|
| P1_MPP | Missing Primary Package | 0.15 |
| P1_ML | Multiple Lens | 0.65 |
| P2_LOC | Lens Off Center | 0.60 |
| P2_DC | Dirty Camera | 0.85 |
| P1_NL | No Lens | 0.20 |
| P1_FL | Folded Lens | 0.50 |
| P2_LD | Low Dose | 0.70 |
| P1_COC | Cavity Off Center | 0.60 |
| P2_FOV | View Obstructed | 0.95 |
| P1_PPM | Package Misalignment | 0.85 |
| CLEAR | Clear | 0.95 |

Clear is the eleventh class: a high Clear score means the picture shows none of the ten presentation defects.

## Notes

- Images are resized to 224 x 224 and normalized inside the script; no separate preprocessing is needed. Images in BMP, JPEG or PNG format of any size are accepted.
- Thresholds were chosen for each class on held-out validation pictures to maximise F1 for that class. They are settings, not part of the weights: change them in `config.json` without changing the model.
- The thresholds describe images like the validation pictures. If the images you score differ in appearance or mix, select the thresholds again on your own labelled pictures.
