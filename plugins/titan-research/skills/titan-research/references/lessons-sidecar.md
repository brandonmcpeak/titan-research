---
type: reference
skill: titan-research
module: lessons-sidecar
phase: "Phase 4 (write) + Phase 0 (read when an earlier report on the topic exists)"
date: 2026-11-11
---

# Lessons sidecar: what the next run on this topic must not repeat

**Summary.** Each report gets one companion file, `LESSONS_<topic>.md`, beside it. It holds dead ends and constraints, not findings: what was tried and failed, and why; what an engine or source could not do; what the next run should do differently. Phase 4 writes it. Phase 0 reads it whenever your reports folder already holds a report on the same topic. The run log records one run and sequential chaining carries open questions forward, and neither carries lessons forward. This file does.

Borrowed from the "Lessons and Constraints" section of the autoresearch `findings.md` template, `Orchestra-Research/AI-Research-SKILLs@773a529` (MIT), paraphrased, not copied. Changed for Titan: one file per topic that every run appends to, instead of one living file a single long run rewrites.

## Where it lives and what it is called

- Beside the report it came from: `research/reports/LESSONS_<topic-kebab-case>.md`.
- One file per topic, not per version. Run 2 on the same topic appends a dated section; it never starts a second file.
- It is not a research report. It carries `type: LESSONS`.

## Phase 4: write it (every mode, express included)

After the report is filed, append one section. Keep it to what changes the next run; an empty run writes "No new lessons" with the date, so the next reader knows the run happened.

```markdown
---
type: LESSONS
topic: <topic-kebab-case>
reports: ["[[RESEARCH_REPORT_<topic>_v1_<date>]]"]
---

# Lessons: <topic>

## <YYYY-MM-DD> run ([[RESEARCH_REPORT_<topic>_v<n>_<date>]])

### Dead ends (tried, failed, why)
- <approach or query angle> → <what happened> → <why, if known>

### Constraints discovered
- <an engine, source, paywall, rate limit, or tool limit that shaped the run>

### Do differently next time
- <one concrete instruction for the next brief or pillar plan>

### Claim-audit corrections (if Phase 3b found any)
- <the over-claim pattern and the fix, so the next synthesis avoids it>
```

What belongs here: a search angle that returned nothing useful; a source that scraped as navigation only; a pillar split that overlapped; a claim the audit caught and the shape of the mistake. What does not: findings (the report), open questions (the Research Success Report, which chaining already harvests), the record of the run (the run log).

## Phase 0: read it

When Phase 0 accepts a request, check the reports folder for the topic before building the brief:

```bash
ls research/reports/ 2>/dev/null | grep -i "<topic keyword>"
```

When a lessons file exists, read it and carry each live lesson into the new brief: dead ends into **Anti-Patterns**, constraints into **Constraints** or **Search Strategy**, "do differently" into the Research Execution Plan. Tag each carried line `[AI]` (`references/provenance-tags.md`) unless the user confirms it on the Phase 0.5 surface. Show the carried lessons on that surface as one short module ("Last run on this topic taught us"), so the user can drop a lesson that no longer holds.

An earlier report with no lessons file is normal: read that report's Blind Spots section instead and note the gap in the run log.
