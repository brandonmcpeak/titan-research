---
type: reference
skill: titan-research
module: workflow-lane
phase: "Platform Dispatch (lane choice) + Phase 1-4 when the program lane is chosen"
date: 2026-10-29
---

# Dynamic Workflows Lane (multi-report programs)

The third dispatch lane, beside the Agent-tool lane (one report) and Claude.ai extended search. In this lane the research program becomes a workflow script: the script holds the control flow (fan out, collapse, verify), intermediate results live in script variables and on disk, and no single agent's context has to hold the whole program.

## When to choose it (all three, plus the opt-in)

1. **Too big for one context:** several full reports, not one report with many pillars.
2. **Shape decided at runtime:** later stages depend on what earlier stages find (emergence, gates).
3. **Quality dominates token cost:** the program is worth a large, front-loaded spend.
4. **The user opted in, in their own words, for this run.** The Workflow tool runs only on an explicit opt-in ("run it as a workflow", "fan this out"). A Titan brief alone does not authorize it. Offer the lane on the Phase-0 digest surface with a rough token estimate; on no, run the Agent-tool lane report by report.

One report with 4-8 pillars is NOT this lane. The Agent-tool lane already runs those pillars in parallel and checkpoints them (`idempotent-checkpoints.md`).

## Runtime facts (checked 2026-10-29 against the workflow-authoring reference; re-check when the runtime changes)

| Fact | Value | Consequence for Titan |
|---|---|---|
| Concurrent `agent()` calls | min(16, CPUs - 2) per workflow; excess queues | Budget dispatched work freely; it serializes, it does not fail |
| Total agents per workflow | 1,000 (runaway backstop) | far more than a run needs |
| Filesystem access from the script | none | Agents write files; the done-list comes in through `args` |
| `Date.now()` / `new Date()` / `Math.random()` | throw (they break resume) | Wall-clock is stamped by the orchestrator before and after, not inside |
| Native resume | `resumeFromRunId`, same session only, replays the unchanged prefix of `agent()` calls | Good for a same-session restart; disk checkpoints cover session death |
| Agent pinning | `agentType: '<subagent type>'` uses the same registry as the Agent tool | Pin by type (`titan-research:sonnet-reader`), never a bare `model` (a bare model inherits the parent's effort) |

`agentCount` in telemetry counts work dispatched, not concurrency reached. Say which one a number is.

## Routing (same pins as the Agent-tool lane; table in `agent-allocation.md` → Model routing)

- Pillar miners: `agentType: 'titan-research:sonnet-reader'`. They write their own checkpoint through `titan_checkpoint.py write` (Bash) and return a short summary.
- Harvest of an already-finished artifact: `agentType: 'titan-research:haiku-reader'` (checkable extraction).
- Report writer: `agentType: 'general-purpose'` with `model: 'opus'` (needs Write; judgment-heavy synthesis).
- Verifiers, red team, gates: `agentType: 'titan-research:opus-reviewer'`, 2+ with distinct lenses per report.

## Script skeleton (one report shown; a program maps this over its reports with `pipeline()`)

The orchestrator first runs `titan_checkpoint.py status --json` for each run-dir and passes the result in as `args.done` (a map of run-dir to done unit ids). Then:

```js
export const meta = { name: 'titan-program', description: 'Titan multi-report program, resumable from disk',
  phases: [{ title: 'Mine' }, { title: 'Synthesize' }, { title: 'Verify' }] }

const { runDir, pillars, done } = args            // done = ids already sealed on disk
const todo = pillars.filter(p => !done.includes(p.id))
log(`${done.length} pillar(s) reused from disk, ${todo.length} to mine`)   // no silent skips

const summaries = await pipeline(todo, p => agent(minerPrompt(p, runDir),
  { label: `mine:${p.id}`, phase: 'Mine', agentType: 'titan-research:sonnet-reader', schema: PILLAR_SUMMARY }))

// Synthesis reads ALL pillar files from disk (reused + new), so it needs the barrier.
const report = await agent(writerPrompt(runDir, pillars),
  { phase: 'Synthesize', agentType: 'general-purpose', model: 'opus', schema: REPORT_RESULT })

const verdicts = await parallel(['triangulation', 'scope'].map(lens => () => agent(verifyPrompt(report, lens),
  { phase: 'Verify', agentType: 'titan-research:opus-reviewer', schema: VERDICT })))
return { report, verdicts: verdicts.filter(Boolean), reused: done, mined: summaries.filter(Boolean).length }
```

Miner prompts carry the full pillar contract from `agent-allocation.md` (engine assignment, results the orchestrator fetched in advance, citation discipline, wikilink discipline, the checkpoint write). Every writer prompt (report, verifier revision, gate doc, capstone) carries the Writer Discipline block from `multi-phase-protocol.md` verbatim. Subagents do not inherit the parent's hooks, so name the rules the prompt depends on.

## Telemetry (minimum record, per stage boundary)

`{ stage, tokensAtBoundary, agentsDispatched, reused, revised }` from inside the script (`budget.spent()` for tokens), plus `wallClockStart` / `wallClockEnd` stamped by the orchestrator around the Workflow call (the script cannot read the clock). Record it in the run-dir README so the next program is planned from measurements, not memory.
