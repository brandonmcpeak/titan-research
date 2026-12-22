---
type: reference
skill: titan-research
module: claim-audit
phase: "Phase 3b (after the synthesis red team, before Phase 4 filing)"
date: 2026-11-11
---

# Phase 3b: the claim audit

**Summary.** After the Phase 3 red team and before the report is filed, a fresh-context `titan-research:claim-auditor` sub-agent checks each cited claim in the BLUF, Decision Matrix, and Key Findings against the source it cites. It scores two things only: D1, does the cited source actually say this; D3, does the claim reach further than the source. Every finding quotes the claim and the source verbatim. The orchestrator fixes or re-scopes each finding in the report before filing and writes the audit beside the report. The red team asks "if this report is wrong, why?"; the audit asks "does each cite carry its sentence?" Both run.

Pattern from `ara-rigor-reviewer` D1 and D3, `Orchestra-Research/AI-Research-SKILLs@773a529` (MIT), paraphrased. The helper `titan-research:claim-auditor` ships with the plugin.

## Why it exists

The defect class it catches: a sentence that is the author's (or a miner's) own inference, with a source cite attached, so it reads as sourced. The red team works at the level of the argument and misses this; the publication-grade pass critiques prose.

## How to run it

1. Report draft is complete; Phase 3 red team done; the pillar files are sealed on disk.
2. Dispatch one sub-agent, `subagent_type: titan-research:claim-auditor` (Opus high, read-only). It is pinned like the other audit roles; never a bare `model`. If the helper is not available in the session, give the same job to a fresh general-purpose sub-agent on a strong model, with this file as its instructions.
3. Prompt: the report path, the pillar folder, "the URLs in the Sources list", scope default plus **the Visuals section (every chart title, subtitle and caption; their source is `<run_dir>/charts/claims.json` and `data.json`, so a count in a title is checked against the rows it was computed from)**, `fetch_budget: 12` (lower it for express runs; 6 is enough for a 3-pillar report). Do not tell it what you suspect; a hinted audit proves nothing.
   **The audit's `fetch_budget` is its own number, separate from any per-pillar call budget in the brief.** A brief that caps each pillar at N web calls does not cap the audit, and a pillar that spent its cap leaves the audit's budget untouched. It is never 0 on a non-express run unless the user set an audit budget in words.
4. It returns findings; it writes nothing (the pillar side-effect rule: its only output is its message).

## What the orchestrator does with the findings

- **Verify before acting.** Spot-check each `critical` and `major` finding: `grep -F` the `claim_span` in the report, and open the `source_span` location. A finding whose spans do not check out is dropped, and the drop is noted.
- **Chart claims.** A finding on a chart title or caption is fixed in the data or the spec (the title is computed), then the Phase 3a build is re-run; a typed title is never hand-edited in the SVG.
- **Fix in the report, before filing.** Per finding: rewrite to what the source says, move the cite to the source that does say it, or keep the sentence and mark it as analysis (`[P1 inference]` or "Titan's reading:") with the cite removed from the inferred part.
- **Keep the organising claim; label it.** When a finding hits the report's organising claim (the argument that ties the findings together, usually carried by the BLUF), do not delete it and do not scatter it into separate rules. Keep it as the report's own model, marked as such ("Titan's model:"), with the cite taken off the inferred part and one line on what evidence would confirm or break it. The audit fixes how the claim is labelled, never whether the report has an argument.
- **File the audit** beside the report as `AUDIT_<topic>_<YYYY-MM-DD>.md` (`type: AUDIT`, linking the report). Not a research report.
- **Carry the lesson.** Each confirmed over-claim pattern gets one line in `LESSONS_<topic>.md` under "Claim-audit corrections" (`references/lessons-sidecar.md`).
- **Check what you changed.** After the fixes, run two checks on the report. Read each rewritten sentence against its source again: a fix is a new claim. Search for each quotation in the pillar files or in the page as it was fetched: a quote that is not there word for word loses its quotation marks.
- **Report scores honestly.** D1 and D3 scores go in the Research Success Report. A low score that you fixed is fine to report; a low score you did not fix blocks filing unless the user accepts it.

## Cost and when to skip

About one Opus reviewer run plus up to 12 page fetches. Run it on every non-express report. On express runs it is recommended, and skipping it is noted in the Research Success Report ("claim audit: skipped, express"). Never skip it on a report whose numbers or claims will reach a client or the public.
