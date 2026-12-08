---
title: Prompt template
date: 2026-11-26
type: method
status: active
where: prompts/TEMPLATE.md
---

# Prompt template

Copy the block below into a new file named `YYYY-MM-DD-<slug>.md`, replace every `<...>`, and
delete the lines that do not apply. The order is deliberate: role, task, evidence, rule, delta,
boundary, hard part, done test, open points. Do not reorder it to look tidier.

```markdown
---
title: Session prompt - <what this session must settle>
date: <YYYY-MM-DD>
type: prompt
status: active
where: prompts/<YYYY-MM-DD-slug>.md
---

# <Working prompt: the outcome, not the topic>

**Role.** You are <the role that owns this work>. Work in this repository. Read <three to six exact
documents> before changing anything.

**Task.** <One paragraph. The decision or artifact this session must produce.>

## The requirement

<The rule or outcome as agreed, stated in full so the prompt stands alone. Quote the client or the
decision, and name the document that is authoritative.>

**Decided:** <the facts that are not up for discussion>

**Open:** <the questions that are genuinely unanswered>

## What changes against the current state

<A short table or list: current behaviour, required behaviour, why. A prompt with no delta produces
a summary instead of work.>

## What must not change

<The settled decisions and boundaries a worker is likely to reopen: split, thresholds, scope,
naming. One line each, with the decision file that holds it.>

## The hard part

<The one place where the obvious approach does not satisfy the requirement. Say why, and say what a
wrong answer looks like.>

## Definition of done

<Observable checks, not effort. "Each of these eight inputs returns X" beats "improve the handling".
Include the test cases, the acceptance behaviour, and the numbers that must be reported.>

## Deliverables

1. <File, decision, run record, readout.>
2. <...>

## Open, do not guess

1. <Question. Say which deliverable it blocks.>
2. <...>

## Guardrails

- <Repository rules that apply here: no commit, no crop, one writer per file, reader-facing rules.>
```
