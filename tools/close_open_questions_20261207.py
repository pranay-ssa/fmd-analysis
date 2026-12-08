#!/usr/bin/env python3
"""Close out the open-question lists that the 2026-12-07 answers settled.

Two operations:
  * status flips on the four documents whose whole purpose is now spent
  * a dated closing note inserted under each remaining open-question section,
    immediately before the next section heading

Every write is guarded: if an anchor is missing or already closed, the file is
left alone and reported rather than guessed at.
"""
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

STATUS_FLIPS = {
    "docs/naming_open_question_20260922.md": "superseded",
    "docs/data_presentation_proposal_20261117.md": "superseded",
    "reports/urs_dilemmas_meeting.md": "superseded",
    "docs/next_experiments_20260917.md": "superseded",
}

SECTION_NOTES = {
    "docs/annotations_update_20260923.md": (
        "## 8. Questions for the client, in priority order",
        "**Closed 2026-12-07.** All seven are settled by the frozen annotation or "
        "superseded by it: Low Dose and the Extraneous Polymer task no longer change "
        "what we train on, `P2_BST` folds into Bubble at source, Bubble On Edge and "
        "Bubble Over 123 are not in the LP10 or OOI7 label space, Package Misalignment "
        "and View Obstructed are annotated in the frozen set, the Objects folders were "
        "re-annotated (Clear fell from 2,117 to 42), and the frozen store counts are "
        "authoritative over the 269 against 267 discrepancy. See "
        "`docs/decisions/2026-12-07-exploration-vs-frozen.md`.",
    ),
    "docs/reverse_eda_annotation_coverage_20260923.md": (
        "## 7. Questions this adds",
        "**Superseded 2026-12-07 by the frozen annotation.** The export gap, the named "
        "defects sitting in Objects Clear, the class folders with no task and the "
        "empty-frame pictures are all properties of the pre-frozen drop. The frozen "
        "store re-annotated the set and is the record: 13,682 records, 13,635 labelled, "
        "Clear down to 42. Nothing here changes a current count.",
    ),
    "reports/production_20260925/batch_eda_findings_20261013.md": (
        "## Open questions",
        "**Closed 2026-12-07.** The 647 micron reading is replaced by the client's 300 "
        "micron rule for debris, and the frozen peer review confirms both boundaries at "
        "15.3 microns per pixel. The `P2_DC` count and the `P2_FOV` prefix are settled "
        "by the frozen label space. `P3_HE` carries HEMA as one class with 52 instances "
        "in the frozen detector set, so the region boxes did not carry over. The 9,391 "
        "unannotated images train as background, the over-200 pixel outliers were "
        "re-annotated, and multi-label training was built. Nothing here is open.",
    ),
    "docs/reference/defect_crosswalk.md": (
        "## Open questions for the client",
        "**Closed 2026-12-07.** Every one of the eight is settled: `P3_HE`, `F2_FOV`, "
        "`P2_BST`, Bubble On 123 and Bubble On Edge, Package Misalignment and Low Dose "
        "are all resolved by the frozen label space, Bubble Scatter is not an OOI7 class, "
        "and the 300 micron gate is confirmed by the frozen peer review. The crosswalk "
        "itself stays in force as the mapping of record.",
    ),
    "docs/decisions/2026-10-15-exp-b-label-frame.md": (
        "## Open questions",
        "**Closed 2026-12-07.** The 300 micron gate is pass/fail reporting only: no box "
        "is dropped from training at preprocessing. The 289 cavity-state pictures no "
        "longer raise the out-of-frame question, because the frozen detector trains "
        "every picture and an empty label file marks background. Confirming the `P3_HE` "
        "reading with the client is superseded by the frozen annotation, which carries "
        "HEMA as one class.",
    ),
}

# The Fiber / Extraneous Polymer banner printed at the top of four reports.
BANNER_NOTE = (
    "> **Resolved 2026-12-07.** The frozen annotation counts take precedence over both "
    "folders, so the class boundary does not need a client answer and the per-class "
    "figures below stand as reported.\n"
)
BANNER_FILES = [
    "reports/cnn/CNN_6arch_results_20260915.md",
    "reports/lines/ALL_LINES_class_split_70_30_20260917.md",
    "reports/multilabel/MULTILABEL_STRATEGY_20260921.md",
    "reports/yolo26/yolo26_mc_baseline_and_hypotheses.md",
]


def write(path, text):
    tmp = path.parent / (path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def flip_status():
    for rel, new in STATUS_FLIPS.items():
        path = REPO / rel
        text = path.read_text(encoding="utf-8")
        if re.search(r"^status:\s*%s\s*$" % new, text, re.M):
            print("   %s already %s" % (rel, new))
            continue
        if not re.search(r"^status:\s*active\s*$", text, re.M):
            print("   SKIP %s: status is not active" % rel)
            continue
        text, n = re.subn(r"^status:\s*active\s*$", "status: %s" % new, text, count=1, flags=re.M)
        assert n == 1, rel
        write(path, text)
        print("   %s -> %s" % (rel, new))


def insert_notes():
    for rel, (anchor, note) in SECTION_NOTES.items():
        path = REPO / rel
        text = path.read_text(encoding="utf-8")
        if "Closed 2026-12-07" in text or "Superseded 2026-12-07" in text:
            print("   %s already noted" % rel)
            continue
        idx = text.find(anchor)
        if idx < 0:
            print("   SKIP %s: anchor not found" % rel)
            continue
        # find the next section heading after the anchor
        rest = text[idx + len(anchor):]
        m = re.search(r"^##\s", rest, re.M)
        insert_at = idx + len(anchor) + (m.start() if m else len(rest))
        block = "\n\n" + note + "\n"
        write(path, text[:insert_at] + block + text[insert_at:])
        print("   %s: note inserted" % rel)


def banners():
    for rel in BANNER_FILES:
        path = REPO / rel
        text = path.read_text(encoding="utf-8")
        if "Resolved 2026-12-07" in text:
            print("   %s already noted" % rel)
            continue
        marker = "**Open question, 2026-09-22.**"
        if marker not in text:
            print("   SKIP %s: banner not found" % rel)
            continue
        # append the resolution immediately after the paragraph holding the banner
        pos = text.find(marker)
        end = text.find("\n\n", pos)
        if end < 0:
            end = len(text)
        write(path, text[:end] + "\n\n" + BANNER_NOTE + text[end:])
        print("   %s: resolution appended" % rel)


def main():
    print("=== status flips ===")
    flip_status()
    print("=== section notes ===")
    insert_notes()
    print("=== report banners ===")
    banners()


if __name__ == "__main__":
    main()
