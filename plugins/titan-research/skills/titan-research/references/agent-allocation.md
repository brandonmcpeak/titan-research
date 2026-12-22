---
type: reference
skill: titan-research
module: agent-allocation
phase: "Phase 1: Landscape Scan"
date: 2026-04-08
---

# Multi-Agent Orchestration

How research agents are allocated across pillars during Phase 1.

## Baseline Configuration

One agent per pillar, all pillars in parallel. The pillar count comes from the brief (a typical report runs 3-8); there is no fixed number. Each pillar is a structured object with the following properties:

| Property | Type | Description |
|----------|------|-------------|
| pillar_id | string | Unique identifier (e.g., `P1`, `P2`) |
| pillar_name | string | Human-readable label |
| provenance | enum | `user_specified`, `ai_expanded`, `collaborative` |
| priority | enum | `high`, `medium`, `low`, `emergent` |
| weight_target | percentage | 10-50% of total research capacity |
| depth_vs_breadth | enum | `deep`, `balanced`, `wide` |
| topics | list | Specific search topics assigned to this pillar |
| search_strategy | string | How this pillar should approach sourcing |
| validation_standard | enum | `standard`, `high`, `paranoid` |

## Allocation Protocol

1. Parse the research brief for explicit pillar requests
2. Identify implicit pillars from the problem decomposition
3. Tag each pillar's provenance (user-specified vs AI-expanded)
4. Assign priority weights ensuring user-specified pillars get adequate coverage
5. Reserve emergence capacity (see below)
6. Set each pillar's `search_strategy` to name its **engine assignment** (see "Engine assignment
   per pillar") and its query angles. Make more angles than you need, then keep the best
   (`references/intake-and-dialogue.md` "Candidate Generation"). Goal: widen beyond one framing toward where the
   elite knowledge lives, NOT guess the answer.
7. Confirm allocation with the user before launching

### Priority Weighting

- `high` pillars: 25-50% weight each
- `medium` pillars: 15-25% weight each
- `low` pillars: 10-15% weight each
- `emergent` pillars: allocated dynamically from emergence reserve

User-specified pillars default to `high` priority unless the user explicitly
deprioritizes them. AI-expanded pillars default to `medium`.

### Emergence Allowance

Reserve 10-50% of total research capacity for discoveries that don't fit the
original pillar structure. The reserve percentage scales with topic novelty:

- Well-understood topic: 10% reserve
- Moderately novel: 25% reserve
- Highly novel / exploratory: 50% reserve

Emergent findings that justify their own pillar get promoted from the reserve.

## Platform-Specific Mapping

### Claude Code (Agent tool)

Map each pillar to a subagent via the Agent tool:

```
titan_checkpoint.py status --run-dir <run-dir> --json      # what is already sealed on disk
For each pillar in (pending + partial):
  spawn Agent(
    subagent_type: titan-research:sonnet-reader,                           # pinned; see "Model routing" below
    prompt: pillar.search_strategy + pillar.topics
            + ENGINE ASSIGNMENT for pillar.type (see "Engine assignment per pillar" below)
            + CHECKPOINT WRITE: pipe the finished pillar to
              `titan_checkpoint.py write --run-dir <run-dir> --unit <id>`,
              then return only the file path + a 3-5 line BLUF,
    output: pillar file on disk (structured findings per pillar schema) + short summary
  )
```

Agents run in parallel; the orchestrator waits for all, re-runs `status` (every unit should be `done`), then synthesizes from the pillar files on disk. A pillar that comes back without a sealed file is re-dispatched once; a second miss is reported in the Research Success Report, never silently dropped. See `idempotent-checkpoints.md`.

### Model routing (pinned sub-agent types)

Route by cognitive load, and pin by sub-agent type, never by a bare `model` (a bare model inherits the parent's effort, so `model: sonnet` under an Opus-xhigh parent runs Sonnet xhigh). The helpers in the table ship with this plugin, which is why their full names start with `titan-research:`. If one is not available, use `general-purpose` with a model named (`haiku` or `sonnet` for the readers, `opus` for the reviewer and the auditor) and put the role in the prompt.

| Role | Pin (`subagent_type` / workflow `agentType`) | Why |
|---|---|---|
| Pillar miner (search, extract, pillar write-up) | `titan-research:sonnet-reader` | High volume, bounded judgment; breadth is the work |
| Harvest an already-finished file (BLUF, key findings) | `titan-research:haiku-reader` | Checkable extraction; cheapest reader |
| Fresh-context audit: delegated Phase-3 red team, publication-grade pass, verifiers | `titan-research:opus-reviewer` | Must out-think the writer; must not have done the work |
| Phase-3b claim audit (each cite vs its claim, D1 + D3) | `titan-research:claim-auditor` | Opus high, read-only, quotes claim and source verbatim; `claim-audit.md` |
| Synthesis + report writing (Agent-tool lane) | the orchestrator itself | Holds the brief and the dialogue; writes the deliverable |
| Report writer inside a workflow (program lane) | `general-purpose` with `model: 'opus'` | Needs Write plus judgment |

**What the helpers have for the web (say it in every miner prompt).** `titan-research:sonnet-reader` and `titan-research:haiku-reader` carry built-in `WebSearch` and `WebFetch` plus Bash. They have no Write tool and no MCP tools. So a miner can search, read pages, and call any command-line tool that is installed (for example `firecrawl`), and it saves its pillar file through Bash with the checkpoint script. **Anything behind an MCP server is the orchestrator's job:** run those searches before dispatch, save the results as `<run-dir>/prefetch/<P#>.json`, and name that file in the miner's prompt. If every engine for a pillar is down, the miner returns `ENGINE_DOWN: <error>` instead of guessing; the orchestrator runs those searches itself or re-dispatches.

#### Engine assignment per pillar (profile-driven)

Engine choice is **profile-driven** (`search-engine-selection.md` → "Engine selection is
profile-driven") and only works if the choice reaches the subagent that does the discovery. **Each
subagent prompt MUST name the engine(s) for its pillar** — a top-level matrix the subagent never sees
is a no-op. The table below is the **technical / implementation profile**; for other profiles
(historical, textual, market, ...) pull the engine set from that profile's row in
`search-engine-selection.md` and assign per pillar the same way. Technical-profile assignment:

| Pillar type | Primary engine(s) | Subagent-prompt instruction |
|---|---|---|
| Academic / mechanism / scientific | built-in `WebSearch` aimed at arXiv, Semantic Scholar, PubMed or the field's own index; a paper index if you have one | "Search for papers first (`site:arxiv.org`, the field's journals), then read the abstract page and the paper itself with WebFetch. Cite the paper, not a blog about it. If `<run-dir>/prefetch/<P#>.json` exists, start there." |
| Implementation / design-discussion | built-in `WebSearch` aimed at GitHub and official docs; the `gh` CLI or a library-docs MCP server if you have one | "Find the repository, then read the README, the issues and the design discussions. Prefer a maintainer's words over a tutorial's." |
| Practitioner / community / sentiment | built-in `WebSearch` with the community named in the query; an outside search engine if you have one | "Find threads and first-hand accounts. Built-in search can miss forums and very recent posts, so 'nothing found' is not proof that nothing exists: say which engines you used." |
| Any pillar: general discovery | built-in `WebSearch`, then `WebFetch` on the pages that matter | "Search broadly, then open the primary source. When the date matters, check the date on the page itself: search results may not show one." |

> ⚠️ **Name the exact tool and how to call it in every subagent prompt.** "Use Firecrawl" is not enough. A helper may look for a command-line tool among MCP tools, not find it, and quietly fall back to basic search. Write the command (`firecrawl search "<query>"`, in Bash), and say plainly when a tool is not an MCP tool.

**Graceful degradation (pass through to every subagent):** if the assigned engine is unavailable
(no key, rate limit, out of credits, error, timeout), fall back to the next one the user has; built-in
`WebSearch` is always the last rung. **Never hard-fail a pillar because an optional engine is missing.**

**Paid and capped tools belong to the ORCHESTRATOR, not the subagent.** Some tools have a small daily
allowance or bill per run (`firecrawl agent` is one). The orchestrator gives those runs to the
highest-stakes pillars. **Subagent prompts MUST say: do not start a paid or capped run on your own; ask
the orchestrator.** Otherwise a handful of parallel subagents can spend the whole allowance on one report.

#### Subagent Output Schema (Citation Discipline)

Every subagent prompt MUST encode the following output discipline:

- **Every claim gets an inline named cite** at the pillar level. Format: `[Source Title]`. NOT numbered at the pillar level — numbering happens at the orchestrator synthesis pass (see `report-standardization.md` Phase 2 → Citation Format Mapping).
- **Pillar file ends with a `## Sources` numbered list** with URLs + dates, using the source-quality indicators from `report-standardization.md` Phase 2.
- **Data rows (when the brief has a `## Data rows` section naming this pillar):** end the pillar file with one fenced ```json block per entity, exactly the brief's fields, `null` for unknown (never guessed), numbers as numbers (not "$1,500"), each value's source URL where the schema asks for one. These rows become the report's charts (`references/report-visuals.md`); the orchestrator checks them at Phase 2 exit.
- **Search-angle floor:** at least **8 distinct query angles per pillar, 10 for a high-priority pillar**. Distinct means a different question or different vocabulary, not the same query reworded. It is a floor, not a cap: a pillar that is still under-covered keeps going and says why. The pillar file's front matter reports `searches_run` (every search call, all engines), `angles_run`, `engines_used`, and `floor_met: true|false`; a shortfall carries a one-line reason.
- **Second opinion on the highest-stakes angles:** on the pillar's 2-3 highest-stakes angles, run two independent search engines when the user has a second one, and record `engine_divergence` (agreement, or what one engine found that the other missed). Two tools built on the same index do not count as two. With built-in search only, word the question two different ways and write `engine_divergence: one engine`. An all-"none observed" divergence across a run is a sign the rule was skipped.
- **Minimum source floor per pillar**: N specified in the brief; default N=5 for STANDARD validation, N=8 for HIGH, N=12 for PARANOID.
- **Triangulation requirement**: claims marked HIGH-confidence must triangulate across ≥3 distinct source types (e.g., Academic + Industry + Practitioner) per the source-quality indicators.

#### Wikilink Discipline (At Write-Time)

When the output folder is inside an Obsidian vault, subagent prompts MUST also instruct the agent: when writing markdown files that reference OTHER markdown files in the vault, use Obsidian wikilink form `[[basename]]` or `[[path/to/basename]]`, NOT `[text](path.md)`. Vaults with `alwaysUpdateLinks: true` keep wikilinks intact across renames; markdown-style links break. Exceptions: external URLs (`https://...`) and targets outside the vault. See `references/output-and-filing.md` → Wikilink Discipline for the full rule.

### Claude.ai (Extended Search)

Map pillars to sequential extended search allocations:

```
For each pillar in priority order:
  execute extended_search(
    queries: pillar.topics,
    target: 100+ links per pillar,
    filter: pillar.validation_standard
  )
```

Sequential execution within a single context window. Higher-priority pillars
run first to ensure coverage if context limits are reached.

## Provenance Tracking

Every finding in the final report must trace back to its source pillar:

- `[P1]` tags on findings from Pillar 1
- Provenance column in the Decision Matrix
- Emergence findings tagged `[E]` with the pillar they were discovered under

This lets the user distinguish "I asked for this" from "the system found this."

## Orchestration Handoff Protocol

The search tool orchestrator (whether Claude Code's Agent tool or Claude.ai's extended
search) is not omniscient. It receives a brief and attempts to interpret intent, but
without explicit structure it often reallocates pillars arbitrarily, treats all pillars
equally, or tries to "research" context that's already known.

### Context vs. Research Targets

**Context** (background): Information that informs HOW research is done, not WHAT to research.
User's situation, strategic goals, constraints, team composition, budget.

**Research Targets**: Explicit topics/questions that need investigation.
Best practices, frameworks, case studies, implementation mechanics, failure modes.

**Rule**: Never allocate research capacity to validate or expand context. Use context to
filter and prioritize findings in the research targets. In the brief, label the Context
section with: "Orchestrator Instruction: Background only. Do not research."

### Provenance Pass-Through

When handing off pillars to agents, communicate provenance explicitly:

- `user_specified` → "This pillar is user-specified. Coverage is mandatory. Do not
  reinterpret intent."
- `ai_expanded` → "This pillar is AI-expanded. Coverage is flexible. Adjust based on
  discovery."
- `collaborative` → "This pillar was jointly specified. Coverage is expected but scope
  can flex."

### MECE with Hedging

Pillars should be Mutually Exclusive, Collectively Exhaustive where feasible, but:

- Some topics span multiple pillars. Keep core content in the primary pillar, cross-reference
  from the secondary. Aim for <10% overlap.
- Collective Exhaustiveness is aspirational. The emergence buffer handles discoveries.
- Comparison baselines may need cross-pillar presence (e.g., a benchmark product referenced
  in multiple pillars). Explicitly note these in the brief.
- Acknowledge overlaps: "P2 and P4 both touch on X; P2 covers framework, P4 covers implementation."

### Pre-Search Validation Checklist

Before launching research, verify:

- [ ] All user-specified pillars have `provenance: user_specified` and `priority: high`
- [ ] Weight targets sum to ≤90% (leaving emergence buffer)
- [ ] Context section is clearly separated from research targets
- [ ] Each pillar has at least 1 specific topic assigned
- [ ] Orchestrator pass-through instructions are present for high-priority pillars
- [ ] Emergence allowance percentage is justified (10-50% based on novelty)
