---
title: Prompts - session start prompts for this repository
date: 2026-11-26
type: reference
status: active
where: prompts/README.md
---

# Prompts

One file per piece of work, written before the work starts. A prompt is the input; `HANDOFF.md`
is the output. Keeping them in one folder makes the start of every session findable, and makes a
bad start visible after the fact.

## What lives here

| File | What it is |
|---|---|
| `TEMPLATE.md` | The copy-paste skeleton. Start here. |
| `GUIDE.md` | How to turn scattered session ideas into the skeleton. |
| `YYYY-MM-DD-<slug>.md` | One saved prompt per piece of work. |

## Naming and status

- Name it `2026-11-26-pass-fail-clarified.md`. Date first, so the folder sorts by time.
- Use the usual five line header with `type: prompt`.
- `status: active` while the work is live, `done` when it closes, `superseded` when a later prompt
  replaces it. Never edit a prompt that has been used: write the next one and mark the old one.
- The index hides `superseded` rows by default, so a retired prompt stops competing with the current
  one.

## What a prompt is not

- Not a transcript. The chat stays in the chat.
- Not a decision record. If the prompt settles something, that is a `docs/decisions/` file, and the
  prompt points at it.
- Not a report. Numbers belong in the run record and the readout.
- Not a place for secrets, credentials or environment values.

## The loop

1. Capture the idea, the client message and the blockers in a scratch list.
2. Build the prompt with `TEMPLATE.md`, following `GUIDE.md`.
3. Run the work.
4. Close the loop: write the decision, the run record and `HANDOFF.md`, then set the prompt to
   `done`.
