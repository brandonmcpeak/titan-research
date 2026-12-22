---
type: reference
status: active
version: 1.0
date: 2026-04-08
tags: [titan-research, brief, scaffolding, template]
usage: Load during Phase 0 when creating or updating a research brief file
---

# Brief Scaffolding: File Creation Protocol

Defines the structure, naming, and lifecycle of research brief files.

## Auto-Creation Trigger

Create a brief file automatically when:
- User invokes /titan with a research topic
- User says "deep research", "research this", or equivalent triggers
- Phase 0 begins and no existing brief matches the topic

## File Naming

```
BRIEF_topic-kebab-case_DRAFT_v1_YYYY-MM-DD.md
```

Examples:
- `BRIEF_rag-vs-fine-tuning_DRAFT_v1_2026-04-08.md`
- `BRIEF_market-entry-japan_DRAFT_v1_2026-04-08.md`

Status transitions reflected in filename:
- `DRAFT`: initial creation, sections being filled
- `VALIDATED`: all DOR quality gates passed
- `TITAN-READY`: approved by user, research launching
- `RESEARCH-COMPLETE`: associated report delivered

On status change, rename file: `BRIEF_topic_VALIDATED_v1_YYYY-MM-DD.md`

## File Location

Save briefs to: `research/briefs/`

Create the directory if it does not exist.

## YAML Front Matter

```yaml
---
type: RESEARCH_BRIEF
status: Draft
topic: topic-kebab-case
topic_area: [spirituality | business | technology | operations | career | finance | health]
date: YYYY-MM-DD
version: 1.0
titan_ready: false
dor_quality_gates_passed: false
research_completed: false
research_report: null
tags: [tag1, tag2]
source: titan-research
---
```

Update lifecycle fields as the brief progresses:
- `titan_ready: true` when user approves launch
- `dor_quality_gates_passed: true` when all gates clear
- `research_completed: true` when report is delivered
- `research_report: RESEARCH_REPORT_topic_v1_YYYY-MM-DD.md` when report exists

## Brief Template

**Provenance tags:** end each decision line (Core Question, Success Criteria, each Scope line, Constraints, each pillar) with `[U]`, `[AI]`, or `[U-rev]`; default `[AI]`. Rules: `references/provenance-tags.md`. If an earlier report on the topic exists, seed Anti-Patterns and Constraints from its `LESSONS_<topic>.md` (`references/lessons-sidecar.md`).

```markdown
# Research Brief: [Topic Title]

## Core Question
[The specific, answerable question this research addresses]

## Success Criteria
[What decision or action this research will inform. What "done" looks like.]

## Context
[Background information. Why this question matters now. What prompted it.]

## Scope
**IN scope:**
- [Explicit inclusions]

**OUT of scope:**
- [Explicit exclusions]

## Specific Questions
1. [Sub-question derived from core question]
2. [Sub-question]
3. [Sub-question]

## Constraints
- [Time, budget, capability, regulatory, political constraints]
- [Solutions that are off the table]

## First Principles
- [Fundamental truths that bound the answer space]
- [Physics, economics, regulation that can't change]

## Known Unknowns
- [Questions we know we can't answer yet]

## Unknown Unknowns (Anticipated)
- [Blind spots an expert might flag]
- [Domains we might not be considering]

## Hypothesis
[Working theory, if any. "None" is valid for exploratory research.]

## Anti-Patterns
- [What a BAD answer looks like]
- [Past research frustrations to avoid]

## Divergence Requirements
- [Specific counter-arguments or alternatives to seek]
- [Perspectives that must be represented]

## Source Preferences
- [Preferred source types: academic, industry, practitioner]
- [Any specific sources to include or exclude]

## Search Strategy
_Developed in DOR Phase 2.5 (the pre-brief dialogue). The durable record of HOW the run is aimed —
sharpened WITH the human before launch to fight over-assumption._
- **Research profile** [technical / historical / textual / market / scientific / ... — detect-and-confirm; drives engine + question selection. See `search-engine-selection.md`.]
- **Engine assignment by pillar** [per the profile's engine set; e.g. technical → papers + repositories and issues + community discussion. Non-technical profiles use their own engines.]
- **Query angles** [the curated set — widened beyond one framing; make more than you need, keep the best]
- **Where the elite knowledge lives** [hypothesized venues / authors / vocabularies to target]

## Validation Standard
[Standard | High | Paranoid]

## Output Format
[Report structure preferences, if any. Defaults to standard TITAN report.]

---

## Data rows
[Optional; include when the question compares entities or measures something. The pillars below end their files with one fenced ```json block per entity in this shape, and the report's charts are built from these rows (`references/report-visuals.md`).]
- Entity: [what one row is, e.g. one note-taking app]
- Emitted by: [pillar IDs]
- Fields: [field: type and allowed values, e.g. `offline_level: int 0-4`, `price_usd_year: number`, `can.sync: full|partial|none`]; unknown = null, never guessed
- Charts this should support: [the comparisons the report will argue, e.g. "which app can do what", "price for a team of 50"]

---

## Research Execution Plan

_Mandatory. Generated by Claude after brief sections are complete. Bridges the
brief to the research execution phase. Do not skip this section._

### Pillar Allocation

| Pillar | Name | Priority | Weight | Depth | Topics | Source Strategy | Validation |
|--------|------|----------|--------|-------|--------|-----------------|------------|
| P1 | [name] | [high/medium/low] | [%] | [deep/balanced/wide] | [topics] | [strategy] | [standard/high/paranoid] |
| P2 | ... | | | | | | |

_Provenance: Mark each pillar as `user_specified`, `ai_expanded`, or `collaborative`.
User-specified pillars default to high priority and cannot be eliminated by emergence._

### Emergence Allowance
[X]% reserved. Justification: [well-understood=10%, moderate=25%, novel=50%]

### Execution Notes
- Platform: [Claude Code subagents | Claude.ai extended search]
- Sequencing: [priority order for sequential execution]
- Batching: [max 5-6 pillars before timeout risk on Claude.ai]
- Dependencies: [any pillar sequencing requirements]

---

## Setup Notes
_What was settled while the brief was built. The user can read it; nothing in it is private commentary._

### Hypotheses to Test
- [Hypotheses the research will test, each stated as a claim]

### Questions for User
- [Unresolved questions flagged during facilitation]

### Red Flags
- [Potential issues with scope, feasibility, or framing]

### Pre-Brief Dialogue (DOR Phase 2.5) + Digest Handoff (Phase 3)
- [Dialogue: what was surfaced, what the human sharpened / corrected, number of rounds, how closure was reached]
- [Digest handoff: meaningful FYIs / caught gaps / final questions surfaced (or "near-silent, nothing material")]

### Emergent Notes
- [Facts found during brief building that fit no section above]
```

## Lifecycle Flow

```
Draft -> Validated -> Titan-Ready -> Research-Complete
  |         |            |              |
  |         |            |              +-- Report delivered, brief archived
  |         |            +-- User approved, research launching
  |         +-- All DOR quality gates passed
  +-- Sections being filled via facilitation
```

## Section Rules

- "Optional" sections (Hypothesis, Source Preferences, Divergence Requirements) are
  only optional if genuinely not applicable. The facilitator should still ask.
- Setup Notes: always populated: hypotheses to test, questions still open, red flags, and what the alignment round settled.
- Core Question and Success Criteria are NEVER optional.

## Edge Cases

**Vague topic, no clear question:**
- Create brief with topic in title, leave Core Question blank
- Enter full facilitation mode to extract the real question
- Do not proceed past Draft until Core Question is filled

**User provides a complete brief:**
- Map their content to the template sections
- Validate against DOR quality gates
- Skip to Validated status if gates pass
- Ask only about missing sections

**Express mode:**
- Create brief with Core Question filled, all other sections marked "[Express mode]"
- Set `titan_ready: true`, `dor_quality_gates_passed: false`
- Note in Setup Notes: "Express mode; abbreviated brief"

**Existing brief for same topic:**
- Check for existing briefs before creating
- If found, ask user: update existing or create new version?
- New version: increment version number in filename
