---
title: How to build a working prompt
date: 2026-11-26
type: reference
status: active
where: prompts/GUIDE.md
---

# How to build a working prompt

A prompt is a contract for one piece of work. It does three jobs: it bounds the work, it carries
the evidence, and it makes done checkable. A prompt that only names the topic gets a summary. A
prompt that states the outcome, the evidence and the done test gets work.

## The five inputs

Every prompt is built from five things. If one is missing, the worker fills the gap by guessing.

1. **The ask.** One sentence: what must be true when the session ends.
2. **The authority.** The newest source that actually decides it: a client message, a decision file,
   a run record. Quote it, do not paraphrase it.
3. **The current state.** What the repository does today, in the area being changed.
4. **The boundary.** What is already settled and must not be reopened.
5. **The done test.** The output that proves the ask was met, stated as observable behaviour.

## The build

**1. Dump first, structure later.** Write every idea, quote and worry in one list, in the order it
arrives. Do not organise while dumping. The mess is the raw material.

**2. Separate decided, believed and unknown.** Mark each line:

- decided: a client message, a decision file, a measured result;
- believed: your reading of a source, or the team's working assumption;
- unknown: a question only the lead or the client can answer.

Only the first group goes in the requirement. The second group goes in "the reading I built on" if
it shapes the work. The third group goes in "Open, do not guess".

**3. Find the authority and quote it.** If two sources disagree, the newer client statement wins on
the requirement, and the older decision is superseded by a new decision file. Never edit the old
file: the audit trail is the point. Put the disagreement in the prompt, because the worker will
meet it in the repository.

**4. Write the delta.** A prompt with no delta produces a summary. State what the current
implementation does, what it must do instead, and why. If the change touches four behaviours, list
the four.

**5. Name the hard part.** There is usually one place where the obvious approach does not satisfy
the requirement. Say where it is and what a wrong answer looks like. Hiding it produces a confident
wrong answer, which costs more than a slow one.

**6. Write done as behaviour.** "Each of the eight tags returns Pass plus a flag" is a done test.
"Improve the pass/fail block" is not. Name the test cases, the acceptance behaviour and the numbers
that must be reported beside every result.

**7. Cut.** Delete anything the worker can read in the cited document. The prompt carries the
decision and the pointer, not a copy of the repository.

## Keep the rules, drop the counts

The user reads a prompt weeks later, after the data has moved. Two kinds of number behave
differently:

- **Keep the constants that change behaviour:** a 300 micrometre threshold, a 200 picture cut, a
  70/15/15 split, a class code. Without them the prompt is not executable.
- **Drop the population counts:** how many pictures are in the split, how many carry a class, how
  many rows moved. They go stale, and they bury the rule. Cite the document that holds them.

The test: if the number changes tomorrow, does the instruction change with it? If yes, keep it. If
no, link it.

## Four tests before you send

1. **Stranger test.** Could someone with the repository and no chat history take the same first
   step?
2. **Two-reader test.** Would two readers disagree about what "done" means?
3. **Delta test.** Does the prompt say what must change, or only what the topic is?
4. **Boundary test.** Does it say what must not change, so the worker does not reopen settled work?

## Smells and fixes

| Smell | What it causes | Fix |
|---|---|---|
| "Improve", "handle better", "look into" | No stopping point | Write the observable check |
| "As discussed", "the usual" | The worker cannot resolve it | Name and quote the source |
| A wall of facts | The rule disappears | Keep the rule, link the evidence |
| "Use your judgement" on a client decision | A silent guess | Move it to open questions |
| Population counts throughout | Stale, unreadable | Keep behaviour constants only |
| The answer written into the prompt | The worker stops thinking | Keep the constraint, drop the reasoning |
| Run, report and decision in one prompt | Three half-done outputs | Split by deliverable |
| No mention of the current behaviour | A summary instead of a change | Add the delta |

## Worked example

Raw notes from one session:

- "we have to focus more on the fail conditions"
- "flag of what idk yet"
- "nothing will change and that's relief"
- a client message defining Pass and Fail, and a reply narrowing the Fail list
- a repository rule that fails on any lens tag

How those lines become a prompt:

| Raw line | Section it becomes | Why |
|---|---|---|
| Focus on the fail conditions | Task, definition of done | It is the outcome, so it must be checkable |
| The flag meaning is unknown | Open, do not guess | It blocks the flag deliverable, not the verdict |
| Nothing else changes | What must not change | It protects settled decisions from being reopened |
| The client message | The requirement, quoted | It is the authority for the rule |
| The repository rule it contradicts | What changes against the current state | It is the delta the worker must implement |

The line "nothing will change and that's relief" is the most useful one in the list. It is a
boundary, and boundaries are what stop a prompt from turning into a rewrite.

## Maintenance

- One prompt per piece of work, dated in the filename.
- `status: active` while live, `done` when the work closes, `superseded` when a later prompt
  replaces it. Never edit a used prompt.
- `python tools/index_docs.py` after adding or renaming a prompt, so the route stays current.
- The prompt is the input. The decision, the run record and `HANDOFF.md` are the output.
