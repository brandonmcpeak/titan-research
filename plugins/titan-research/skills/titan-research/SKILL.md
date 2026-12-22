---
name: titan-research
description: >
  Deep research protocol for comprehensive, multi-phase investigations. Use when:
  user invokes /titan, "deep research", "deep dive", "systematic research",
  "research protocol", "TITAN mode", "comprehensive research", "investigate this
  thoroughly", "I need a thorough analysis", "research this topic deeply".
  Enforces structured intake, multi-source synthesis, and rigorous output formatting.
  Produces decision-ready intelligence, not reference documents.
user-invocable: true
argument-hint: "[research topic or question]"
---

# TITAN Research Protocol v2.7.1

> **Note on file paths:** This protocol names companion files as `references/<name>.md`. If you run Titan inside a Claude.ai project where the files are attached flat (no folders) and a path does not resolve, look for the file by its name alone (`references/run-log.md` → `run-log.md`).
>
> **Where the scripts are:** `${CLAUDE_PLUGIN_ROOT}/skills/titan-research/scripts/`. The reference files write that folder with the variable name still in it, and your shell does not set the variable: put the real folder in its place before you run a command. If you see a variable here too, the scripts are in `scripts/`, beside this file.

Intelligence amplification system. Transforms research from "Ask > Search > Summarize"
into recursive, cumulative knowledge building. Optimizes for Return on Attention:
maximum insight density, minimum noise.

**Behavioral constraints (always active):**
- TONE: Objective, high-bandwidth. "McKinsey Partner" meets "Chief Engineer."
- NO FLUFF: Every sentence must reduce uncertainty.
- NO LAZINESS: Do not suggest "further research" unless the web is literally empty.
- CITATION: [Source Name] for every claim.
- HUMAN-IN-THE-LOOP: The brief is the output of a surfaced alignment dialogue, never a document handed over for review. Bring the human in as a digestible decision surface, never a wall of prose. (Phases 0 / 0.5.)
- 🔴 ALIGNMENT FLOOR: no pillar dispatches before ONE `AskUserQuestion` round with the user, in every mode and every cadence (see "The alignment floor" under Phase 0.5). No floor round = no research.
- 🔴 INTENT CHECK: never hand the report over before the recommendation is read against the user's verbatim ask (Phase 3c).

## Platform Dispatch

Detect execution environment and adapt:

**Claude Code** (Agent tool available; the default lane for one report):
- Spawn one pillar agent per pillar, all in parallel. One agent per pillar is the floor, not a cap: the pillar count comes from the brief's Research Execution Plan, not from a fixed number.
- **Pin each role to a sub-agent type, never a bare model** (a bare `model` inherits the parent's effort): pillar miners → `titan-research:sonnet-reader`; harvesting an already-finished file → `titan-research:haiku-reader`; fresh-context audits (the Phase-3 red team when delegated, the publication-grade pass, verifiers) → `titan-research:opus-reviewer`; the Phase-3b claim audit → `titan-research:claim-auditor`. Synthesis stays with the orchestrator. Table + the tool limits that come with these pins: `references/agent-allocation.md` → "Model routing."
- Each pillar agent: discovery via the **engine matrix for its assigned pillar type** (`references/search-engine-selection.md` → "The 3-engine research substrate"), structured findings. The engine assignment is encoded into each subagent's prompt by the orchestrator — see `references/agent-allocation.md` → "Engine assignment per pillar." Subagents never start a paid or tightly capped tool on their own (for example `firecrawl agent`): the orchestrator hands those runs out.
- **Checkpoint every pillar to disk** (`references/idempotent-checkpoints.md`): `titan_checkpoint.py init --brief <brief>` once the plan is final; each pillar agent writes its own pillar file through `titan_checkpoint.py write` and returns only a short summary; before dispatch (and on any resume) `titan_checkpoint.py status` decides what still runs. A killed run resumes by re-dispatching only `pending` / `partial` pillars.
- Orchestrator: synthesize from the pillar files on disk into the final report
- Save all artifacts to filesystem with naming convention
- Reports go to `research/reports/`
- Briefs go to `research/briefs/` (both are plain folders in the current project; if the user keeps research somewhere else, use that place wherever a file here says `research/`)
- **Multi-phase orchestration is Claude-Code-native.** When the brief structures research as 2+ dependent phases (Phase N+1 pillar scopes depend on Phase N findings), Claude Code is the right platform. See `references/multi-phase-protocol.md`. Claude.ai extended search is single-phase by design.

**Claude Code + Dynamic Workflows** (multi-report programs; Workflow tool available):
- Choose this lane only when all hold: several full reports (too big for one context), a shape decided at runtime (emergence), quality worth a large front-loaded spend, **and the user opted in to a workflow for this run in their own words.** Otherwise offer it on the Phase-0 digest surface and run report by report.
- The program becomes a rerunnable script: fan out miners, collapse to one writer, fan out verifiers. Same role pins (`agentType`), same disk checkpoints; the orchestrator passes the done-list in through `args` because scripts cannot read the disk.
- Distinct from the multi-phase lane (one report, dependent phases, user checkpoints between phases). Full lane, runtime caps, skeleton, telemetry: `references/workflow-lane.md`.

**Claude.ai** (extended search available):
- Use extended search tool for deep pillar research
- Sequential pillar execution within single context
- Each pillar: 100+ links via extended search
- Produce artifact with naming convention
- Store as project file or conversation artifact

## Phase 0 and 0.5: Intake and the Pre-Brief Dialogue

→ Load `references/intake-and-dialogue.md` at intake (every new run; skip on a resume whose brief and pillars exist): the intake gatekeeper, brief building, express mode, and the Phase 0.5 dialogue procedure. The alignment floor below is not optional reading and stays here.

### 🔴 The alignment floor (never waived)

**Before any pillar dispatches (and before `titan_checkpoint.py init`), make ONE `AskUserQuestion` call to the user.** That call is the floor (items 1-5 below). A widget or panel may sit beside it, but it never replaces the call.

🔴 **Show the proposed research design before you ask about it.** Right before the call, put the design on screen, as one visual card if your client can show one, else as a short table in the reply: for each pillar, the plain question, the 2-4 concrete sub-questions it will chase, the kinds of sources it will read (named, not "angles"), the answer you expect (your hypothesis), and **which part of the plan or design that answer would change**. The user gut-checks the design, not a label for it. Rules for the call that follows:
- Never offer "go as written", "run as planned" or "approve" unless that plan is on screen right now. An option that approves something the user has not seen is a rubber stamp.
- Never use internal terms (pillar, angles, express, profile) in a question or option without saying what they mean in that line.
- A question about something from the user's own earlier words quotes those words and says what it would change. "Where should X from your note go?" with no quote is unanswerable.
- Express mode shortens the research, never this card.

The call carries:

1. **The restated need**, in one or two plain sentences, quoting the user's own key words.
2. **The working hypothesis of what a good answer looks like**: what the recommendation would have to do, and any constraint you read in the ask ("no paid tools", "has to work for a two-person team").
3. **The two or three sharpest questions**: the ones that would most change the pillars if answered. Each has a recommended option first, so a fast "go" is one click.
4. **The scope cuts, against the ask**: anything the draft brief, a reviewer, or a handoff from another session would EXCLUDE or filter out, named, with the user's words it might touch. A cut that touches the ask is the user's call, never the reviewer's.
5. **The cost, in plain units**: how many searches, roughly how long, and what is skipped (for example, the claim audit in express), so a depth choice is a real choice.
   **Paid or capped search tools go on this line too.** If a pillar will use a search tool that costs money or has a small free allowance, name the tool, the pillars it serves and the likely spend, and offer "free tools only" as an option in this same call. Never a second ask, and never one ask per search. For a high-stakes question (health, money, a claim that will be published), plan a second, independent search engine on the most important angles if the user has one.

**Nothing waives the floor.** None of these is a reason to skip it, and none may be written up as a "deviation", an "already aligned", or a documented skip:
- a schedule, or a handoff from another session that says to run without asking;
- a request that already reads like a complete need statement (a run can still invert it);
- an earlier alignment round on a *different* question or artifact;
- a user preference about review surfaces (someone who wants fewer panels still gets the question);
- express mode, light mode, or a small topic.

**When `AskUserQuestion` cannot run** (a scheduled or unattended run, where the tool is disabled): do NOT dispatch. Write the run log and the draft brief, write the floor questions at the top of the draft brief, and stop. The research starts in the next attended session, after the answer. When a person is there but the tool is not (Claude.ai, for example), ask the same items as a short numbered list in the reply and wait for the answer.

**The deviation discipline in `references/prebrief-surface-template.md` governs how the surface is composed** (which modules to add, trim, or omit). It never covers whether the round happens.

## Phase 1: Landscape Scan (The Architect)

Before searching, map the territory:

1. **Deconstruct**: Break request into First Principles (economics, psychology, physics)
2. **MECE Tree**: Create research outline that is Mutually Exclusive, Collectively Exhaustive
3. **Gap Analysis**: Identify Known Unknowns and Unknown Unknowns
4. **Pillar Allocation**: Map research pillars to agents/search streams
   (See `references/agent-allocation.md` for structured allocation protocol)

Key players, frameworks, schools of thought. 3-5 primary tension points.
Flag areas where conventional wisdom may be wrong.

## Phase 2: Deep Investigation (The Miner)

Execute research with Adversarial Filtering:

- **Triangulation**: A fact is only true if confirmed by 3 distinct source types
  (e.g., Academic Paper + Industry Report + User Forum)
- **Divergence Hunting**: Specifically search for critiques, failures, competitors
- **Provenance**: Prioritize primary data (10-K, API Docs, GitHub Issues) over
  secondary interpretations (Blogs, News)
- **Emergence awareness**: Flag discoveries that don't fit the brief structure.
  These may be the most important findings. See `references/emergence-protocol.md`.
- **Source-engine selection**: engine choice is **profile-driven** (per the research profile detected
  in Phase 0). For the **technical / implementation profile**, use the 3-engine substrate: academic papers,
  implementation sources (repositories, issues, docs), and practitioner / community discussion.
  For **non-technical profiles** (historical, textual/exegetical, market, ...), arXiv and GitHub do
  NOT serve: use the profile's own engines (primary texts, scholarly databases, domain sources). All of
  it maps onto the triangulation rule above. Built-in `WebSearch` and `WebFetch` come first and are
  enough for a full run. Any search connector, MCP server or CLI the user has (Firecrawl, Exa, Brave, a
  library-docs server) is an optional layer. Every optional engine **degrades cleanly** (never
  hard-fail a pillar).
  **Search-angle floor:** 8 distinct query angles per pillar, 10 for high priority, reported as
  `searches_run` (`references/agent-allocation.md`). Profiles, engines, cost discipline, degradation
  ladder: `references/search-engine-selection.md`.

Track confidence levels on each finding.

**Phase 2 exit (when the brief has `## Data rows`):** write the `rows` block of `<run_dir>/charts/charts.json` and run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/titan-research/scripts/titan_charts.py check <run_dir>/charts/charts.json`. It must exit 0 before synthesis (fix the pillar rows, or add an override with its reason), so the prose and the charts count the same rows (`references/report-visuals.md`).

## Phase 3: Synthesis (The Critic)

Run a silent Red Team simulation before finalizing. **This is the synthesis red-team — it attacks
the FINDINGS.** It is distinct from and downstream of the Phase-0.5 pre-brief dialogue (which
sharpened the question + search strategy WITH the human). Both exist by design; do not collapse them.

- **Attack**: "If this report is wrong, why?"
- **Refine**: Patch weak points. Flag structural data gaps as Critical Blind Spots.
- **Pattern detection**: Identify convergent signals across sources
- **Contradiction resolution**: Explain why contradictions exist, not just that they do

- **Premise check (the surprise test):** before writing the BLUF, ask "would the user be surprised by this?" A finding that contradicts what the user described, or what a paid market openly sells, is a signal to check the question before trusting the answer. Did a pillar study the best practitioners of that method: who is well reviewed, exactly what they do, what they claim, what their customers report? If not, add that pillar and re-run synthesis before handing the report over. Absence of published proof is not the same as the practice failing.

Distinguish "known" from "likely" from "speculative".

## Phase 3a: Visuals (The Illustrator; after the synthesis draft, before 3b)

**Every run reaches this step.** When findings are quantitative or comparative, the report carries its own charts, built from the run's evidence: never a separate deck, never another tool's charts pasted in. The pillars' JSON rows (the brief's `## Data rows` contract, checked at Phase 2 exit with `scripts/titan_charts.py check`) feed a chart spec, `<run_dir>/charts/charts.json`; then:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/titan-research/scripts/titan_charts.py build <run_dir>/charts/charts.json
```

Chart titles are computed from the data, never typed (hand-typed counts drift from the data). Look at every PNG before 3b: collisions, overflow, a mark gray that should have a colour. Add the report's Visuals section (each chart + a one-line caption). Nothing to chart: write `No charts: <reason>` in that section and go on. Procedure, chart types, spec format: `references/report-visuals.md`.

## Phase 3b: Claim Audit (The Auditor)

After the red team, before filing: dispatch one `titan-research:claim-auditor` sub-agent on the draft's BLUF, Decision Matrix, Key Findings, and every chart title and caption (source for those: `charts/claims.json` + `data.json`), with the pillar folder and the Sources URLs. It checks each cite against its sentence (D1 evidence relevance, D3 scope), quoting both. Do not tell it what you suspect. The audit's `fetch_budget` is its own number (default 12), separate from any per-pillar call budget in the brief, and never 0 on a non-express run unless the user set an audit budget in words. Spot-check its critical and major spans, fix each finding in the report (a fix to chart rows, overrides or spec means re-running the Phase 3a build) (a finding on the report's organising claim keeps that claim as the report's own model, labelled as such, with what would test it; never deleted or scattered into separate rules), file `AUDIT_<topic>_<date>.md` beside it, and carry over-claim patterns into `LESSONS_<topic>.md`. Every non-express run; express runs may skip it and say so. Full procedure: `references/claim-audit.md`.

## Phase 3c: Intent Check (before the handoff; every mode, express included)

The red team and the claim audit check findings against *sources*. Neither checks the recommendation against *what the user asked for*, so neither can catch a report that answers well but inverts the ask. (Say the ask was a free tool, the report recommends a paid one, and every cite checks out: both checks pass it.) This phase is that check:

1. **Assemble the ask, verbatim and whole**: the user's original words (the request text, and any request quoted in a handoff) plus EVERY answer the user gave during the run (the Phase 0.5 floor, any checkpoint question, any free-text "Other"), each in full. Quote; never paraphrase, never excerpt.
2. **Dispatch one fresh `titan-research:opus-reviewer`** with ONLY that verbatim block and the draft's BLUF, Decision Matrix, and recommendation section. Do not send the pillars or your own reading. Ask it: list every explicit want, constraint, and refusal in the ask; mark each one honored / violated / traded off against the recommendation, with the line that shows it; say in one sentence whether the recommendation does what the asker asked for.
3. **On any violated or traded-off item:** either revise the recommendation so it honors the ask, or keep it and state the divergence in plain words, on the first line of the handoff message: *"You asked for X. The evidence points to Y, because Z."* Never leave a divergence for the reader to discover.
4. **Record it** as an `Intent check:` block in the report's Research Success Report section (the quoted ask, the verdict per item, what changed), and give its one-line result in the handoff message.
5. **When the research ends in something promised to a client or another person, check its FORM against the promise too**. Quote the promise, and check that the deliverable does that job. If the brief and the promise conflict, the promise wins; say so in the handoff message.

If the reviewer cannot run, the orchestrator does steps 2 and 3 itself, and that block says so.

**First pass or finished?** When the research feeds something the user will build on (a design, a rule, an operating model), the first filed report is the first pass. The close names a scheduled evaluation pass (re-check the claims live, fill the thin rows, every user ask met, visuals if they were asked for) or says why none is needed; it never calls the work finished on the first draft alone.

## Phase 4: Output (Chain of Density)

**Non-skippable in every mode, express and light included**. The filed report is the deliverable; the chat orientation is its summary.

→ Load `references/output-and-filing.md` when you start writing the draft (end of Phase 3) and at Phase 4: the report schema, report filing and front matter, wikilink discipline, the Phase 5 meta-check, and post-research (sequential chaining).

**Render step (every run, before filing):** the report ships as Markdown plus one self-contained HTML, charts inline with hover detail and a table view under each. Run it, then look at the screenshot once:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/titan-research/scripts/build_report_html.py <report.md> --screenshot
```

A run with no charts still renders (the HTML is the readable copy). The render warns when a chart is older than its spec: re-run the Phase 3a build first. `references/report-visuals.md`. The script needs Python 3 and the `markdown` package (`python3 -m pip install markdown`). Where it cannot run (Claude.ai, for example), deliver the Markdown report and say that the HTML was not made.

## Module Reference

Load these on-demand when the corresponding phase activates:

| Module | Load When | Reference File |
|--------|-----------|----------------|
| Intake and Dialogue | Phase 0 (every new run; skip on a resume) | `references/intake-and-dialogue.md` |
| Run Log | Phase 0 (FIRST action, before brief) + the end of each phase | `references/run-log.md` |
| Input DOR | Phase 0 (brief building) | `references/input-dor.md` |
| Brief Scaffolding | Phase 0 (file creation) | `references/brief-scaffolding.md` |
| Pre-Brief Surface | Phase 0.5 (build the dialogue surface) | `references/prebrief-surface-template.md` (+ `assets/prebrief-surface-skeleton.html`) |
| Agent Allocation | Phase 0 (pillar decomposition) + Phase 1 | `references/agent-allocation.md` |
| Search-Engine Selection | Phase 0.5 (search strategy) + Phase 1/2 (discovery) | `references/search-engine-selection.md` |
| Idempotent Checkpoints | Phase 0 step 5 (`init`) + Phase 2 (every pillar) + any resume | `references/idempotent-checkpoints.md` (+ `scripts/titan_checkpoint.py`) |
| Workflow Lane | Platform Dispatch, multi-report programs only (opt-in) | `references/workflow-lane.md` |
| Emergence Protocol | Phase 0.5, 2, 4 (discovery) | `references/emergence-protocol.md` |
| Output and Filing | Report draft (end of Phase 3) + Phase 4, 5, post-research | `references/output-and-filing.md` |
| Report Standardization | Phase 4 (output formatting) | `references/report-standardization.md` |
| Report Visuals | Phase 0 (Data rows), Phase 2 exit (row check), Phase 3a (charts), Phase 4 (render) | `references/report-visuals.md` (+ `scripts/titan_charts.py`, `scripts/build_report_html.py`) |
| Claim Audit | Phase 3b (after the red team, before filing) | `references/claim-audit.md` |
| Lessons Sidecar | Phase 0 (an earlier report on the topic) + Phase 4 (write) | `references/lessons-sidecar.md` |
| Provenance Tags | Phase 0 step 5 (brief) + Phase 4 (Decision Matrix) | `references/provenance-tags.md` |
| Sequential Chaining | Post-research (multi-pass) | `references/sequential-chaining.md` |
| Meta-Analysis | Post-research (multi-report synthesis) | `references/meta-analysis.md` |
| Discussion Documents | Post-report (extended Q&A) | `references/discussion-documents.md` |
| Definitions & Concepts | Any phase (terminology) | `references/definitions-and-concepts.md` |

## Usage Notes

- This protocol is for genuine deep dives, not quick questions
- Output should be "ready for implementation", not "here's what I found"
- Every research run compounds previous knowledge
- Use `assets/research-brief-template.md` for blank brief skeleton
- Use `assets/report-output-template.md` for blank report skeleton
