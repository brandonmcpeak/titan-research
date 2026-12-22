---
type: reference
skill: titan-research
module: run-log
phase: "Phase 0 (creation) through Phase 4 (completion)"
date: 2026-12-21
---

# Run log: what was done, what was decided, what is still open

One short file per run, for the user and for whoever runs this topic next. It holds facts a reader can check later: the question as asked, the choices and who made them, what the research could not settle.

🔴 **Work and decisions only.** Every line is one of the four kinds of entry below. Nothing else goes in this file, and later edits keep it that way.

## Name and place

`_RUNLOG_topic-kebab-case_v1_YYYY-MM-DD.md`, beside the brief in `research/briefs/`. The topic matches the brief's. Use v2 for a run from scratch; add to the same file when a run continues.

Older runs have a `_THINKING_*` file instead. They keep their names. When you look for an earlier run's log, accept either name.

## The four kinds of entry

| Entry | Example |
|---|---|
| **Done** | "Part 2: 14 searches, 12 pages read, 3 sources rejected (reviews paid for by the maker)" |
| **Decided, and by whom** | "Apps without a Linux version left out (user, alignment round)" |
| **Uncertain** | "The sync figure rests on one source" · "Assumes a team of 10 at most; above that the pick changes" |
| **Open** | "Nobody has tested how either app exports a large notebook" |

## When to update it

Create it when Phase 0 accepts a request, before the brief. Add a row at the end of each phase. Add an extra row when the run changes direction: what changed, and why. Keep each cell to one or two lines, and link to a source instead of copying it. A small run still gets a log, with shorter rows.

## Template

```markdown
---
type: RUN_LOG
status: Active
version: 1.0
date: YYYY-MM-DD
associated_brief: BRIEF_topic_v1_date.md
associated_report: [filled after the report is created]
tags: [run-log, topic-keywords]
---

# Run log: [topic]

**Question, as asked:** [exact words]

| Phase | Done | Decided, and by whom | Uncertain | Open |
|---|---|---|---|---|
| 0 Intake | question logged; reports folder checked for earlier work | scope, what was left out, answers from the alignment round | what the brief assumes, and what changes if that is wrong | |
| 1 Plan | parts of the research and their tools | why these parts | | |
| 2 Research | searches run, sources read, sources rejected and why | changes of direction | claims with one source; sources that disagree | gaps no search filled |
| 3 Check | what the red team, the claim check and the intent check found | what was fixed, what was kept and why | claims that stayed uncertain | |
| 4 Report | file name | overall confidence, main risk | | follow-up, if any |
```

## Chained research

Each run in a chain gets its own log. Above its table, name the earlier log, the findings it builds on, and what this run covers that the last one did not (`references/sequential-chaining.md`).
