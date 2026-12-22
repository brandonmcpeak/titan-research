---
type: reference
skill: titan-research
module: output-and-filing
phase: "Report drafting (end of Phase 3) through Phase 4, Phase 5 and post-research"
date: 2026-12-02
---

# Phase 4 and after: report schema, filing, meta-check, post-research

Load when you start writing the report draft (the end of Phase 3), and in any case at Phase 4.

Structure all research output using the standard report schema.
See `references/report-standardization.md` for full protocol.

### Report Structure

```
# [Topic]: Strategic Deep Dive

## 1. Executive BLUF (2 sentences max)
The Alpha: single most high-leverage insight.
Confidence Score: (0-100%) & Primary Risk Factor.

## 2. Decision Matrix
| Option [U/AI/U-rev] | Evidence Strength | Risk | Effort vs Impact | The "Catch" |

## 3. Key Findings (Executive Summary)
Bullet points. No fluff. What matters.

## 4. Visuals (Phase 3a)
The report's own charts, each `![alt](<run_dir>/charts/<id>.png)` + a one-line caption
(`references/report-visuals.md`). Nothing to chart: `No charts: <reason>`.

## 5. [Content Sections - adapted to topic]
Full analysis with numbered citations [1][2][3].

## 6. Blind Spots & Conflicts
Consensus vs Reality. The "Undiscussables."

## 7. Compounding Heuristics
1-3 "Golden Rules" from this research domain.

## 8. Research Success Report & Path Navigation
- BLUF assessment vs original brief
- Intent check (Phase 3c): the quoted ask, honored / violated / traded off per item, what changed
- Remaining questions & hypotheses
- Emergent research targets (new discoveries)
- Next action labelled DEEPEN / BROADEN / PIVOT / CONCLUDE, then actions by leverage

## Sources & Citations
[1] Source Title (URL)
[2] Source Title (URL)
```

Provenance: tag each Decision Matrix row and each brief decision line `[U]` / `[AI]` / `[U-rev]`, default `[AI]` (`references/provenance-tags.md`).

### Report Filing

**File naming**: `RESEARCH_REPORT_topic-kebab-case_v1_YYYY-MM-DD.md`

**Location**: `research/reports/` (canonical home)

**YAML front matter** (required):
```yaml
---
type: RESEARCH_REPORT
status: Active
topic: topic-kebab-case
topic_area: [spirituality | business | technology | operations | career | finance | health]
destination: [path to wiki-link stub]
date: YYYY-MM-DD
version: 1.0
associated_brief: BRIEF_topic_v1_YYYY-MM-DD.md
tags: [tag1, tag2]
source: titan-research
---
```

**HTML copy (every run)**: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/titan-research/scripts/build_report_html.py <report.md> --screenshot` writes `<report>.html` beside the Markdown (charts inline, hover detail, a table view per chart) and a screenshot of the charts as embedded (in the temp dir, never committed) to look at once before filing. Add `html: <report>.html` to the front matter.

**Post-report**: Update associated brief status to Research-Complete, then append this run's section to `LESSONS_<topic>.md` beside the report: dead ends, constraints, do-differently (`references/lessons-sidecar.md`; every mode, express included).

See `references/report-standardization.md` Phase 4.

### Wikilink Discipline

When writing markdown files that reference OTHER markdown files inside an Obsidian vault, use Obsidian wikilink form `[[basename]]` or `[[path/to/basename]]`, NOT `[text](path.md)`. Vaults with `alwaysUpdateLinks: true` keep wikilinks intact across renames; markdown-style links break. This applies only when the writing file and its target live in the same Obsidian vault; anywhere else, normal Markdown links are fine.

Exceptions: external URLs (`https://...`), targets outside the vault, and explicitly-broken targets (a broken `[[wikilink]]` is invisible failure; keep the markdown form so the broken intent is visible).

Applies at write-time, not post-write. Subagent prompts must include this discipline (see `references/agent-allocation.md` Platform-Specific Mapping → Claude Code → Wikilink Discipline).

## Phase 5: Meta-Check

Before delivering:
- Did the alignment floor run (one `AskUserQuestion` round before dispatch)? If not, the run is not deliverable: say so on the first line of the handoff message.
- Did I actually answer the question asked? Did Phase 3c run, and does the handoff message's first line state any divergence from the ask?
- Am I presenting the most effective answer or the most obvious one?
- Where would this analysis fail?
- What assumption, if wrong, would invalidate the conclusion?
- Did emergence surface anything that should restructure the report?
- **Conflicts explained:** does every conflict in Blind Spots & Conflicts say why the sources differ (scope, method, population, date, incentive), or say plainly that no explanation was found? A conflict listed without a reason is logging, not synthesis.
- **BLUF test (pass/fail):** could the user write the BLUF from Key Findings alone? If not, Key Findings are logging, not synthesis; rewrite them before delivering. (Adapted from the autoresearch quality test, `Orchestra-Research/AI-Research-SKILLs@773a529`, MIT.)

## Post-Research: Sequential Chaining

When a report identifies remaining questions or emergent targets, and the user
wants to continue researching:

1. Load `references/sequential-chaining.md`
2. Harvest gaps/targets from Report N's Research Success Report
3. Auto-generate Brief N+1 with inherited context and narrowed scope
4. Execute Run N+1 with standard Titan phases

Chain depth > 3 requires explicit user confirmation (diminishing returns likely).
