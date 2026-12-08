---
title: Workbook header vocabulary
date: 2026-11-26
type: reference
status: active
where: docs/reference/workbook_vocabulary.md
---

# Workbook header vocabulary

One rule: the column header carries the field-standard term, and the plain-English explanation lives
on the workbook's definitions sheet. A header is never explained inline, and a substitute word is
never used in place of the standard term.

The single source for both is `experiments/workbook_vocabulary.py`. Every builder takes its headers
from `HEADERS` and prints its definitions sheet from `DEFINITIONS`, so a column called Support in one
experiment is the same word, meaning and scale in the next.

## Why

Two failure modes this removes:

- A reader who meets "Missed" and "False marks" has to translate before comparing with another
  experiment. A reader who meets Support and False negatives (FN) does not.
- A header explained inline makes the table wide and the note long, and the same explanation gets
  rewritten, differently, in the next workbook.

## The canonical headers

| Key | Header | Column carries |
|---|---|---|
| `tag` | Tag | The class or tag name |
| `support` | Support | Pictures that carry the tag (TP + FN) |
| `predicted_positives` | Predicted positives | Pictures the model predicts the tag for (TP + FP) |
| `false_negatives` | False negatives (FN) | Tag present, not predicted |
| `false_positives` | False positives (FP) | Tag absent, predicted |
| `precision_pct` | Precision (percent) | TP / predicted positives |
| `recall_pct` | Recall (percent) | TP / support |
| `f1_pct` | F1 (percent) | Harmonic mean of precision and recall |
| `threshold` | Threshold | Score above which the class is predicted |
| `auprc` | AUPRC | Area under the precision-recall curve |
| `auroc` | AUROC | Area under the receiver operating curve |
| `exact_match` | Exact match | Pictures where every class is right |
| `macro_average` | Macro average | Plain average of a rate across classes |
| `difference` | Difference | Predicted positives minus support |

Rules that go with the list:

- **A rate that is a percentage says so in the header.** A 0 to 1 score (AUPRC, AUROC) does not.
- **Totals and averages are two rows.** `Total across the N tags` carries counts only; `Macro average`
  carries rates only. One row mixing both is the defect this rule exists to prevent.
- **No parenthetical glosses in a header** beyond the standard abbreviation, so `False negatives (FN)`
  is fine and `False negatives (missed)` is not.
- **A new term is added here once**, with its one-sentence definition, and every builder picks it up.

## Using it

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # <repo>/experiments
from workbook_vocabulary import DEFINITIONS, HEADERS, total_row

headers = [HEADERS["tag"], HEADERS["support"], HEADERS["predicted_positives"]]
```

A verifier should look headers up through the same module, so renaming a header fails the check
instead of silently shifting a column.

## Adopters

- `experiments/frozen_data_experiments/multilabel_lp10/results/` builds and verifies from the module.
- The 17-column workbook at `experiments/frozen_data_experiments/multilabel_cnn/results/` predates the
  module. Migrate it the next time that workbook is rebuilt, and do not hand-edit its headers in the
  meantime.
