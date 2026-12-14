---
title: "Ticket 051: the lead write-up (DOCX)"
date: 2026-12-09
type: task
status: active
where: docs/wayfinder/tickets/051-lead-write-up.md
---

# Ticket 051: the lead write-up (DOCX)

Type: `wayfinder:task` (HITL: the agent builds and verifies, the user reviews and shares).
Depends on: 050 (done). Deliverable format set by the user on 9 December: a Word document,
self-sufficient, no internal tool names, vocabulary aligned with the URS and the annotation
guide, with figures and a worked box calculation. This plan supersedes the earlier
"short message draft first" shape.

## The plan

### Deliverable

One Word document, A4, 8 to 10 pages, figures embedded; client-safe wording throughout so it
can be forwarded unchanged. Working title: "Pass/Fail Rules for the Inspection Image Set".
Built in `reports/passfail_writeup_202612/` with the build script and figure sources beside it.
A version shared outside the team is never edited; a revision is a new file.

### Audience, tone, vocabulary

Lead first, client-safe throughout. Simple English: short sentences, active voice, no hedging,
no filler. No em dashes, no local paths, no script names, no ticket ids, no role words ("the
lead said" never appears). Terms are the URS and annotation guide terms only: Missing Lens,
Multiple Lenses, Foreign Matter, Fiber, Extraneous Polymer, HEMA, Bubble, Bubble Cluster, Wet
Package, bounding box, size flag, micron, microns per pixel, largest dimension, diagonal. No
internal codes anywhere in the document. Every count names its population. Result first, method
last. Each term is defined in one line at first use, and the full definitions list sits in
Appendix A.

### Structure (meeting-brief shape)

1. **Title block.** Label, title, subtitle ("the proposed pass/fail rules, what the labelled
   images show, and the points that need a decision"), date.
2. **Verdict callout.** One box: the pass/fail list can be built and delivered within one
   working day of three confirmations. On the 13,778 labelled images the current rules fail
   5,270 and pass 8,508; the proposed size addition adds 2,414 to 3,044 fail verdicts depending
   on the measuring method chosen.
3. **What this document answers.** Five bullets: what fails and what passes today; what is
   proposed to change; how defect size would be measured on a bounding box; what the labelled
   images show; the steps to the two-column list.
4. **At a glance.** One table: each fail condition, its count on the 13,778 images, and whether
   it is agreed or proposed.
5. **The pass/fail rules.** The agreed rules first (Missing Lens fails; Multiple Lenses fails;
   a size-flagged Foreign Matter, Fiber, Extraneous Polymer or HEMA object fails; everything
   else passes). Then the fail-dominates statement as named content, worded plainly and given
   its own line: **if an image carries any one of the fail conditions above, it fails, no
   matter how many pass conditions it also has** (one verdict per image; there is no third
   verdict). Then the proposed addition: Bubble, Bubble Cluster and Wet Package objects larger
   than 300 microns fail, measured on their bounding box. Rule-flow figure F1. A case table
   walks seven image contents to their verdicts (clean image; Missing Lens; small bubble;
   size-flagged Foreign Matter; unflagged Foreign Matter; bubble cluster above 300 microns
   under each reading; and a mixed image - Missing Lens together with small bubbles and an
   unflagged Foreign Matter object - which fails on the lens condition regardless of the
   conditions that pass beside it).
6. **What the labelled images show.** Counts table on the 13,778 images: current fail causes
   (non-exclusive), the proposed addition's effect at both measuring options, and the 630
   verdicts the measuring choice alone decides. One paragraph: the 5,642 augmented copies
   inherit the original image's verdict, so the final list covers 19,420 rows.
7. **How defect size is measured.** The scale: 15.3 microns per pixel (to be confirmed), so the
   300 micron limit sits at about 19.6 pixels. How the existing size flags behave: they flip
   exactly at the bounding box's largest dimension, which matches the URS wording ("diameter or
   length, that is the largest dimension"). The proposed measurement in five steps: take the
   largest box of that class on the image; read its width and height in pixels; measure the
   chosen length; convert to microns at the scale; compare with 300. The open choice, with the
   consequence of each option: largest dimension (matches the existing flags) or box diagonal
   (reads a square box about 41 percent larger; moves 630 verdicts on this set).
8. **Worked example on a real image.** Figure F2: a real inspection image with the object boxed
   and a zoom inset; beside it, the step-by-step numbers for the example box (18.57 by 19.56
   pixels: largest dimension 300.0 microns, Pass; diagonal 413.7 microns, Fail). Figure F3: the
   same rectangle drawn once with the largest dimension and once with the diagonal, both micron
   readings under it.
9. **What the list will look like.** Two columns, image path and pass/fail; one row per image,
   19,420 rows; copies repeat the original's verdict.
10. **Steps to prepare the list.** Five numbered steps: confirm the three points; compute the
    verdicts for the original images; carry them onto the copies; verify (a second independent
    recomputation of every row, totals by cause); deliver the list. One working day after
    confirmation.
11. **Open decisions.** The three points, each phrased as a question with its options and what
    changes if it goes the other way: the scale (15.3 microns per pixel); the measuring method
    (largest dimension or diagonal); the three-class addition (or keep the three classes as
    notes on a Pass).
12. **Appendix A.** Definitions, one line each.
13. **Appendix B.** Full counts by cause and by class, both measuring options; and a short
    "what this document does not claim" list (truth-side rules only, no model outputs; the
    scale is unconfirmed; copies inherit by construction).

### Figures

- **F1** rule-flow diagram: image in, three checks (lens tags, size flags, measured size),
  verdict out. Plain boxes and arrows, no decoration (matplotlib).
- **F2** the real example image with its bounding box, zoom inset, dimension labels, and the
  numbers (image pulled read-only from the image store; deck-sample procedure).
- **F3** geometry sketch of one rectangle with both measures drawn and both micron readings.

### Verification (two tiers)

- Content: the docx audit script (em dashes zero, paths zero, internal codes zero, role words
  zero, table rows kept together), the docx package validator, and every number recomputed from
  `run/passfail_task2_20261209/impact_summary.json` (not from this ticket).
- Layout: one PDF render at the end, every page inspected: no split tables, no blank pages, no
  orphaned headings.

### Choices locked (user, 9 December)

- One self-contained document (no cover message, no separate annex file).
- The worked example uses a real inspection image from the labelled set, box drawn and zoomed.
- Length: 8 to 10 pages including appendices.
- The measuring method is presented neutrally: both options and their consequences, no
  recommendation in the document.

### User addition (9 December)

The fail-dominates statement is named content, not a footnote: the document must state that an
image carrying any fail condition above fails irrespective of how many pass conditions are
present, and the case table demonstrates it with a mixed image.

### Build log (9 December)

The draft is built and verified; the user's review is the remaining step before it is sent.

- Deliverables: `reports/passfail_writeup_202612/Pass_Fail_Rules_Inspection_Image_Set.docx`
  and its PDF render (7 pages, A4).
- Content: the 13-section plan above, including the fail-dominates statement as named content
  and the mixed case in the walkthrough table.
- Figures: F1 rule flow, F2 geometry sketch, F3 the real example image (single-object Bubble,
  19.26 px square, 295.4 microns on the side against 417.7 on the diagonal); the box was
  verified to sit on the segmented bubble, and the flip-zone exhibit is real.
- Added on build: the flags-at-the-boundary exhibit - on single-object Foreign Matter images
  the size flag flips between 19.60 px (not set) and 19.61 px (set), within 0.3 percent of
  the 300 micron limit at the working scale.
- Editable figures (user request, 9 December): Figure 1 (rule flow) and Figure 2 (geometry)
  are now NATIVE Word shape groups (inline wpg groups: boxes, connectors, text), not PNGs -
  every box, arrow and label is individually editable in Word. Figure 3 stays a photograph
  (pixels cannot become shapes). DrawingML y-down caused one vertical flip, caught and fixed
  by render review. Verification after the change: package validator ok, Word COM opens and
  renders (shape text present in the PDF text layer), 8 pages, figure pages inspected
  visually (top-to-bottom flow, all yes arrows on Fail, no overlaps).
- Full-dataset reframe (user, 9 December): the augmented images are confirmed dataset
  members, so every number in the document derives from the full image set of 19,420
  (13,778 labelled originals + 5,642 augmented). Source: the md5-verified delivery table
  (labels_lp10_aug.csv, pulled read-only from the VM) joins every copy to its source; all
  5,642 sources resolve, zero unresolved. Full-dataset results: agreed rules fail 8,785 /
  pass 10,635; the proposal adds 2,860 fails (largest dimension) or 3,579 (diagonal); the
  measuring choice decides 719 verdicts (630 labelled originals + 89 augmented of those
  originals). Second implementation matched after a defect in the first check formula was
  found and fixed (it omitted the side_only/diag_only original counts; the primary numbers
  were correct throughout).
- Overhaul (user, 9 December, after the client's written confirmation): the requirement of
  record is the client email - fail only on Missing Lens, Multiple Lenses, or a size-flagged
  FM/Debris (Foreign Matter/Extraneous Polymer/HEMA/Fiber) object; everything else passes;
  Pass is not limited to any class list. The measured-size proposal for Bubble/Bubble
  Cluster/Wet Package is DROPPED, and with it the diagonal-vs-largest-dimension decision and
  the scale as gating questions - both remain as recorded conventions for future model work.
  Two lists instead of one: list 1 = the 13,778 labelled originals (label-17 scope, ready
  now; fail 5,270 / pass 8,508); list 2 = the 5,642 augmented images (internal analysis use,
  verdict method pending the delivery analysis; preliminary inherited split 3,515 / 2,127).
  The document was rewritten around this shape; audits and the render are green.
- Every number in the document is injected from
  `run/passfail_task2_20261209/impact_summary.json` at build time.
- Rebuild command: `env -u PYTHONPATH .venv/Scripts/python.exe run/passfail_task2_20261209/build_docx.py`.

### Done when

The user has a draft they are willing to send unchanged; every number in it recomputed from the
impact preview artifacts; both audit tiers pass; the three questions are unambiguous. Sending
it is the user's move; the answers come back through ticket 052.

## Status (14 December)

The write-up is built and the user holds an edited copy. Whether it went out with the pass/fail
CSVs is not recorded, so the ticket stays open on that one line.
