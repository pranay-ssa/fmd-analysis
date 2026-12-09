"""Canonical header names and plain-English definitions for reader-facing workbooks.

Every result workbook in this repository takes its column headers from here, so a
column called Support in one experiment is the same word, the same meaning and the
same scale in the next one. A header is never explained inline: the explanation
lives in the workbook's definitions sheet, built from DEFINITIONS below.

Rules this file encodes:

  - The header carries the field-standard term. No invented substitutes: support,
    predicted positives, false negatives, precision, recall, F1, threshold, AUPRC.
  - A percentage column says so in the header, so a fraction never shares a column
    with a percent.
  - The plain-English explanation is a single sentence in DEFINITIONS, not a note
    under the table and not a parenthetical in the header.
  - Row labels are separate from header labels: a totals row and a macro average
    row are different things and are always two rows.

Usage in a builder:

    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from workbook_vocabulary import HEADERS, DEFINITIONS, total_row

    headers = [HEADERS["tag"], HEADERS["support"], HEADERS["predicted_positives"]]
    ...
    for term, meaning in DEFINITIONS.items():
        sheet.append([term, meaning])
"""
from __future__ import annotations

HEADERS: dict[str, str] = {
    "tag": "Tag",
    "support": "Support",
    "predicted_positives": "Predicted positives",
    "true_positives": "True positives",
    "true_negatives": "True negatives",
    "false_negatives": "False negatives (FN)",
    "false_positives": "False positives (FP)",
    "precision_pct": "Precision (percent)",
    "recall_pct": "Recall (percent)",
    "f1_pct": "F1 (percent)",
    "threshold": "Threshold",
    "auprc": "AUPRC",
    "auroc": "AUROC",
    "exact_match": "Exact match",
    "macro_average": "Macro average",
    "difference": "Difference",
}

#: Terms as a reader meets them, with one plain sentence each. The definitions
#: sheet prints these in this order.
DEFINITIONS: dict[str, str] = {
    "Test pictures": "Pictures the model never saw during training. Every score in this book "
                     "comes from these pictures.",
    "Tag": "A condition marked on a picture in the annotation guide, such as No Lens.",
    "Support": "The number of test pictures that carry the tag. Equal to true positives plus "
               "false negatives.",
    "Predicted positives": "The number of test pictures the model predicts the tag for. Equal to "
                           "true positives plus false positives.",
    "True positives (TP)": "The picture carries the tag and the model predicts it.",
    "True negatives (TN)": "The picture does not carry the tag and the model does not predict it.",
    "False negatives (FN)": "The picture carries the tag and the model does not predict it. The "
                            "costly error when a missed tag matters.",
    "False positives (FP)": "The model predicts the tag and the picture does not carry it. The "
                            "costly error when a prediction leads to a rejection.",
    "Precision": "True positives divided by predicted positives: of the pictures predicted to "
                 "carry the tag, the share that do.",
    "Recall": "True positives divided by support: of the pictures that carry the tag, the share "
              "the model predicts.",
    "F1": "One number for precision and recall together. It is low when either one is low.",
    "Macro average": "The plain average of a metric across the classes. A rare class counts as "
                     "much as a common one.",
    "Exact match": "The share of pictures where every class is right.",
    "Threshold": "The score above which the model predicts the class. It is chosen per class on "
                 "the validation pictures.",
    "Difference": "Predicted positives minus support. Positive means the model predicts the class "
                  "on more pictures than carry it; negative means on fewer.",
    "AUPRC": "Area under the precision-recall curve for one class. It says how well the model "
             "puts the pictures that carry the class above those that do not, across all "
             "thresholds. 1.0 is perfect.",
    "AUROC": "Area under the receiver operating curve. It stays high when a class is rare, so "
             "read it beside AUPRC rather than instead of it.",
    "Total row": "Adds the counts across the classes. It is not a metric and never carries a "
                 "rate; the macro average row carries the rates.",
    "Clean picture": "A picture that carries neither No Lens nor Multiple Lens, the two tags "
                     "that fail a picture here. It may carry other tags: every clean test "
                     "picture in this book does, and no test picture carries no tag at all.",
}

#: What kind of quantity each term is. A reader must be able to tell a count from a
#: rate from a score without reading the neighbours; a term with no sense is a defect.
SENSE: dict[str, str] = {
    "Test pictures": "count",
    "Tag": "label",
    "Support": "count",
    "Predicted positives": "count",
    "True positives (TP)": "count",
    "True negatives (TN)": "count",
    "False negatives (FN)": "count",
    "False positives (FP)": "count",
    "Precision": "rate",
    "Recall": "rate",
    "F1": "rate",
    "Macro average": "rate",
    "Exact match": "rate",
    "Threshold": "score",
    "Difference": "count",
    "AUPRC": "score",
    "AUROC": "score",
    "Total row": "count",
    "Clean picture": "set",
}


def definition_rows() -> list[tuple[str, str, str]]:
    """Term, sense and meaning, in the order the definitions sheet prints them."""
    return [(term, SENSE[term], meaning) for term, meaning in DEFINITIONS.items()]


def header(*keys: str) -> list[str]:
    """Return the canonical headers for the given keys, in the order asked."""
    return [HEADERS[key] for key in keys]


_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven",
          8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve"}


def total_row(count: int) -> str:
    """Label for a totals row across `count` classes, in words to match the prose."""
    return f"Total across the {_WORDS.get(count, count)} tags" if count != 1 else "Total"
