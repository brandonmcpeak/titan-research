---
type: reference
skill: titan-research
module: idempotent-checkpoints
phase: "Phase 2 onward, every run in Claude Code (single report and program lane)"
date: 2026-10-29
---

# Idempotent Disk Checkpoints

A Titan run in Claude Code can die mid-run: the session crashes, the user stops it, usage runs out. The workflow runtime's own resume (`resumeFromRunId`) only works inside the same session, and the Agent-tool path has no resume at all. **Disk is the recovery layer. The file IS the checkpoint.** An in-memory variable or a pillar result that lives only in the orchestrator's context is lost on a crash.

## The rule

1. **Every pillar writes its own checkpoint before it returns.** The pillar agent pipes its finished pillar markdown to the script, which writes it atomically and appends a completion marker:
   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/titan-research/scripts/titan_checkpoint.py write \
     --run-dir "<run-dir>" --unit P2 <<'PILLAR'
   ...pillar body, ending with its ## Sources list...
   PILLAR
   ```
   The agent then returns a SHORT summary (file path + 3-5 line BLUF) to the orchestrator, not the full pillar. Synthesis reads the pillar files from disk. This also keeps the orchestrator's context small.
2. **Before dispatching, ask the disk what is done.**
   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/titan-research/scripts/titan_checkpoint.py status --run-dir "<run-dir>" --json
   ```
   Dispatch only `pending` and `partial` units. `done` units are read from disk, never re-run.
3. **Done means marker, not existence.** A unit is done only when its file ends with a valid `<!-- titan:checkpoint unit=… sha256=… -->` line whose hash matches the body. A file without it (a killed writer, a half-written hand edit, a body edited after sealing) is `partial` and gets re-run.
4. **Stage artifacts other than pillars** (a program-lane report, a harvest summary) are sealed once finished: `titan_checkpoint.py seal <file>`; tested with `check <file>` (exit 0 complete, 1 partial, 2 missing). The single-report deliverable is not sealed: it is filed as usual.
5. **A pillar's only durable side effect is its own checkpoint file.** No commits, no writes elsewhere, no messages from inside a pillar. A pillar killed before sealing is re-run from the start, so anything it did besides writing its file happens twice (the duplicated-side-effect failure every durable engine documents). Re-run search spend is the accepted cost.
6. **Intact is not current.** Pass `--brief <brief file>` to `init`: each sealed pillar then records the brief hash it was written under, and `status` lists pillars sealed under an older brief as `stale`. A stale pillar is not re-run automatically; the orchestrator decides (a typo fix in the brief: keep; a changed pillar scope: re-run with `write --force`) and says which in the Research Success Report. The front-matter lines that filing changes (`status:`, `research_completed:`, `research_report:`) are left out of the hash, so filing the report never marks pillars stale. The brief may be renamed for its new status: `status` finds it by itself, and says so if it cannot.

## Run-dir layout

Single report (the default lane) keeps the report flat in `research/reports/`, unchanged, and puts the checkpoint state beside it in a run-dir:

```
research/reports/
├── RESEARCH_REPORT_<topic>_v1_<date>.md      # the deliverable
└── <topic>_run_<date>/
    ├── RUN_STATE.json                         # unit list (written once by `init`)
    └── pillars/
        ├── P1_<slug>.md                       # each ends with the checkpoint marker
        └── P2_<slug>.md
```

Multi-phase and program runs already use `<topic>_run_<date>/` (`report-standardization.md` → Location); the same `RUN_STATE.json` + `pillars/` pair goes inside it (per phase subdir for multi-phase runs).

Initialize once, right after the Research Execution Plan is final (Phase 0 step 5):

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/titan-research/scripts/titan_checkpoint.py init \
  --run-dir "research/reports/<topic>_run_<date>" \
  --units P1:<slug>,P2:<slug>,P3:<slug> --brief "research/briefs/BRIEF_<topic>_TITAN-READY_v1_<date>.md" \
  --topic <topic> --date <date>
```

Re-running `init` with the same unit list is a no-op, so a resumed run can call it blindly. A different list refuses without `--force` (a changed plan is a decision, not a resume).

## Resume procedure (after a crash or a stop)

1. Find the run-dir (the brief names the topic and date).
2. `status --json`. Re-dispatch `pending` + `partial` only, with the same pillar prompts. If `stale` is non-empty, decide keep or re-run per rule 6 before synthesis.
3. When every unit is `done`, continue to Phase 3 synthesis from the pillar files.
4. Note the resume in the Research Success Report (which units were reused, which re-ran).

## Why markers and not the runtime's resume

| Layer | Survives | Does not survive |
|---|---|---|
| Workflow `resumeFromRunId` | a pause, a kill, or a script edit **in the same session** (cached prefix of `agent()` calls) | the session dying; any edit to an early `agent()` call re-runs everything after it |
| Disk checkpoints (this module) | session death, a new chat, a different lane, any re-ordering | nothing on disk is lost; only unsealed work re-runs |

Use both in the workflow lane: native resume for a cheap same-session restart, disk checkpoints for everything else. Workflow scripts have no filesystem access, so the orchestrator runs `status` before launching and passes the done-list in through `args` (`workflow-lane.md`).

## Anti-patterns

- **The in-memory checkpoint.** "I have P1-P3 in context, I'll write them at synthesis." A crash loses all three. Write each pillar the moment it finishes.
- **The model as disk scanner.** Do not spend an agent on listing files. Use the script: it is free, deterministic, and checks the marker.
- **Trusting a filename.** Existence is not completion. Only `status` / `check` decide.
- **Overwriting a done pillar on resume.** `write` refuses to replace a complete checkpoint unless `--force`; a deliberate redo of one pillar is the only reason to pass it.
