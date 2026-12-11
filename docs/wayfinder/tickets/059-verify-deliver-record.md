---
title: "Ticket 059: verify, deliver and record"
date: 2026-12-10
type: task
status: active
where: docs/wayfinder/tickets/059-verify-deliver-record.md
---

# Ticket 059: verify, deliver and record

Type: `wayfinder:task` (HITL: the user delivers). Map: FM&Debris diagonal study. Depends on
057 and 058.

## Question

How does the study reach the lead, and what does the record need?

## Steps

1. Verification: independent second implementation over the same inputs, every count and
   every CSV row; sample paths checked to exist on the image store; disagreeing cells fixed
   or explained, never averaged.
2. Handover: the user sends the workbook and the CSVs; the message uses plain terms, states
   each count with its population, and keeps the client-tagged comparison as exploratory.
3. Record: decision file for the diagonal convention and the augmented basis, session doc
   section, HANDOFF rewrite, map tickets closed, `docs/INDEX.md` regenerated.

## Done when

The lead has the workbook and the CSVs, the verifier passes on a full recomputation, and the
map and handoff name the delivered folder and the open comparison items.

## Status (10 December)

- Verification: complete. Workbook gate 1,430 checks and blind cross-check 36 groups, zero
  failures; all 21,491 CSV rows re-derived from the raw records.
- Handover: the workbook and the two-page comparison went to the lead. The three CSVs stay
  local pending her answer; on approval they are pushed to the VM and this ticket closes.
- Record: session doc section written, HANDOFF rewritten, tickets 055 to 058 closed, map
  updated, index regenerated.

Remaining: her answer, then the VM push.
