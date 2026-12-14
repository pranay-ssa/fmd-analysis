---
title: "Map: Task 2 - pass/fail CSV for the whole dataset"
date: 2026-12-09
type: protocol
status: active
where: docs/wayfinder/task2_pass_fail_csv_map_20261209.md
---

# Map: Task 2 - pass/fail CSV for the whole dataset

## Destination

The pass/fail CSV for the whole dataset: every real picture in the frozen store plus every
delivered augmented copy, exactly two columns (image path, pass/fail), built on a rule set the
lead has confirmed, verified row by row, and handed over. The lead write-up and her input are
the gate: nothing is finalized before she has answered the scale, the measuring proxy and the
three-class change. This map carries execution to the delivered CSV (user decision, 9 December).

## Notes

- Truth-side work: annotation labels only. No model outputs anywhere in the verdicts.
- Skills every session consults: `fmd-label-space` (label vocabulary, size gates),
  `fmd-coordination` (session start, verification discipline), `lead-writer` and
  `simple-english` (the lead write-up), `verifier` (closing claims).
- The durable spec of a ticket is its file under `docs/wayfinder/tickets/`; ticket numbers
  continue from 045. One resolution per session per ticket; research tickets run in parallel
  through subagents.
- Counts always carry their population. A published folder is never edited; a rebuild is a new
  folder. The CSV goes to the lead and stays exactly two columns.

## Rule set as grilled (9 December; items marked "lead" wait on the write-up gate)

- One verdict per row, Pass or Fail. Fail dominates: any fail condition fails the picture.
- **Lens (LP) tags:** No Lens (`P1_NL`) fails; Multiple Lens (`P1_ML`) fails; every other LP
  configuration passes, and the remaining LP tags are flags, never verdicts (rule of record).
- **The four gated classes:** Foreign Matter, Fiber, Extraneous Polymer, HEMA. An object carrying
  the class size tag fails the picture; no size tag passes on that class (the client's tag is the
  truth). The deeper gated-size question is deferred by the user ("discuss later").
- **The three non-gated boxed classes (lead to confirm):** Bubble, Bubble Cluster, Wet Package.
  The largest box of the class on the picture is measured; over 300 microns now fails the
  picture, at or under passes. This supersedes the 23 November clarified rule, which passed
  these three classes.
- **Scale (lead to confirm):** 15.3 microns per pixel is the number on record (15.30 to 15.38,
  midpoint 15.337, derived by inverting the client's own gate boundary; not 15.3 px per micron).
  The user verifies it with the lead.
- **Measuring proxy (lead to confirm):** the box diagonal, per the lead's word. The measured
  record disagrees: the client's own gate tags flip on the longer side `max(w, h)` with zero
  misclassifications, while the diagonal misclassifies 39 of 282 Foreign Matter and 4 of 154
  Fiber pictures. That exhibit rides in the write-up either way.
- **Augmented copies:** all 5,642 delivered copies inherit their source picture's verdict; the
  delivery ships no box geometry, so there is nothing to recompute on a copy.
- **Population:** 13,778 real rows plus 5,642 copies, 19,420 rows total (user, 9 December).
- **Shape:** exactly two columns, image path and pass/fail. Path in the 24 November convention:
  `image_full_path` (the VM absolute path), bare file name as key. Lead-facing.

## Decisions so far

- [Ticket 046: augmented delivery inventory](tickets/046-augmented-delivery-inventory.md):
  copies map to sources by the source md5 (authoritative) and a unique reverse name-extension,
  3,906/3,906; transforms never touch verdicts because copies inherit; the 1,736 no-LP-tag
  copies are enumerable only via the VM delivery table, now a build input to the builder.
- [Ticket 047: population census for the CSV](tickets/047-population-census.md):
  13,829 store records -> 13,825 pictures -> 13,778 split rows (9,636/2,071/2,071); 9,199 LP10
  rows; +3,906 copies = 13,105; 3,739 rows carry a gate tag; join keys pinned.
- [Ticket 048: defect size data on the frozen set](tickets/048-defect-size-data.md):
  boxes_v2.csv is the geometry authority (10,172 rows with boxes; the 3,606 boxless rows are all
  LP-tag-only, so the computed branch is vacuous there); side lengths measured as the gate
  record measured them, rotation ignored.
- [Ticket 049: clarified-rule execution status](tickets/049-clarified-rule-execution-status.md):
  the 26 November rework never ran - the workbook code still carries the 20 November rule and
  the lens-only slice has no decision file or tests; the CSV builder writes the first tested
  verdict function.
- [Ticket 050: verdict impact preview, both proxies](tickets/050-verdict-impact-preview.md):
  full dataset 19,420 images (13,778 labelled originals + 5,642 augmented, confirmed dataset
  members): agreed rules fail 8,785 / pass 10,635; the proposal adds 2,860 fails (largest
  dimension) or 3,579 (diagonal); the measuring choice decides 719 verdicts. A real
  worked-example box (18.57 x 19.56 px: 300.0 microns on the side, 413.7 on the diagonal) is
  on file.

## Rule set update (9 December, after charting)

The client confirmed the requirement in writing and the user finalized the intent: fail only
on Missing Lens, Multiple Lenses, or an object of Foreign Matter, Fiber, Extraneous Polymer
or HEMA carrying its size flag; everything else passes; objects without a size flag do not
come under the 300 micron rule; no measured-size branch exists. The proposed computed-size
branch for Bubble, Bubble Cluster and Wet Package is dropped, and the scale
(15.3 microns per pixel = 15.337) and the largest-dimension reading are recorded conventions
for future model work that do not gate either list. Two lists instead of one: list 1 = the
13,778 labelled originals (label-17 scope); list 2 = the 5,642 augmented images (internal
analysis use), verdict method pending the delivery analysis. The earlier "rule set as
grilled" items above stand except where this update supersedes them (the three-class
proposal, the diagonal proxy question, and the scale as a gating question).

## Status 10 December

Both pass/fail lists are built: frozen 13,778 rows (5,269 Fail / 8,509 Pass, md5
`1b7416fff41a9f09b1bfd4b21b7582a1`) and augmented 5,642 rows (3,390 Fail / 2,252 Pass,
each copy's own delivered labels). A blind check of both files passes (16 checks).

The lead's standalone ruling (10 December) is applied to all six split folders: a picture
carrying P1_MPP, P1_PPM, P1_COC or P2_FOV loses every other tag, box and size gate, with
no re-stratification. One frozen verdict changed (the Fiber picture, 876.8 microns, now a
Pass); the augmented list is unchanged. The FM&D study loses that picture (4,494 / 3,947 /
547 frozen; 6,985 / 6,169 / 816 total), so the workbook and comparison with the lead need
a v2.

**Pass/fail is done for now** (user, 10 December): ticket 053 is closed, the files stand
as delivered, and they are reopened only if the lead revises. The FM&Debris chain
(055 to 059) stays open until her green light.

## Not yet specified

- List 2's verdict method: the analysis pass over the augmented delivery (untargeted
  additions and dropped annotation cells) settles how verdicts are assigned; scoped in
  ticket 052.
- The client's promised pass/fail XML: a reconciliation table against the rule verdicts when
  it arrives.
- What a flag triggers downstream (client-side undecided; does not block these lists).

## Out of scope

- Model-predicted verdicts, retraining, threshold work, split changes, crops. The CSV is
  truth-side only.
- The 200-picture pristine batch (parked on the client).
- The Surface Groove fail trigger (standing conflict, raised outside this map).

## The chain

| # | Ticket | Type | Depends on | State |
|---|---|---|---|---|
| 046 | Augmented delivery inventory | research | - | done 2026-12-09 |
| 047 | Population census for the CSV | research | - | done 2026-12-09 |
| 048 | Defect size data on the frozen set | research | - | done 2026-12-09 |
| 049 | Clarified-rule execution status | research | - | done 2026-12-09 |
| 050 | Verdict impact preview, both proxies | task | 047, 048 | done 2026-12-09 |
| 051 | The lead write-up (DOCX) | task | 050 | built; user holds the edited copy |
| 052 | Write-up visibility and list 2 method | grilling | 051 | open: the write-up's own send is not recorded |
| 053 | CSV builder and row-by-row verifier | task | 052 | done 2026-12-11, done for now |
| 054 | Deliver and record | task | 053 | open: the CSVs are shared, the record is partial |

## Status 14 December

**The pass/fail lists went to the team on 14 December.** The frozen file is 13,778 rows
(5,269 Fail / 8,509 Pass, md5 `1b7416fff41a9f09b1bfd4b21b7582a1`) and the augmented file is
5,642 rows (3,390 Fail / 2,252 Pass, md5 `27a780afb7a236b1ea535fca1d442e1f`); both were
re-derived from the files that day.

Two things are unrecorded and keep 051, 052 and 054 open: whether the write-up travelled with
the CSVs, and the board rows for the delivery. The verdict method for list 2 is settled (each
augmented copy takes its own delivered labels) and needs no further scoping, so that half of
052 is closed.


Research tickets 046 to 049 were fired to subagents and resolved on 9 December, the day the map
was charted; their findings live in the ticket files and the index above.

## Follow-on map (10 December)

The lead asked for a second, separate study on the same data: FM&Debris above and below the
300 micron threshold measured by the box diagonal, with its own CSVs. It is charted separately
at `docs/wayfinder/fmnd_diagonal_study_map_20261210.md` (tickets 055 to 059). It does not
change this map: list 1 stands as built, list 2 keeps its own method question, and the
pass/fail verdict stays tag-based.
