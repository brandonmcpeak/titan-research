---
type: reference
skill: titan-research
module: provenance-tags
phase: "Phase 0 step 5 (brief) + Phase 4 (Decision Matrix)"
date: 2026-11-11
---

# Provenance tags: who decided this line

**Summary.** Every decision line in a brief, and every row of a report's Decision Matrix, carries one tag saying who decided it: `[U]` the user decided or confirmed it, `[AI]` the AI suggested it and the user did not confirm, `[U-rev]` the AI suggested it and the user changed it. When unsure, the tag is `[AI]`. The point: a brief is the output of an alignment dialogue, and an untagged AI inference later reads as the user's decision.

Borrowed from the provenance markers of `ara-research-manager`, `Orchestra-Research/AI-Research-SKILLs@773a529` (MIT), paraphrased, not copied. Upstream has four tags; Titan drops `ai-executed` because the brief records decisions, not actions.

**Not the pillar tags.** `[P1]` / `[E]` say which pillar found a claim. These say who decided a line. A line can carry both.

## The tags

| Tag | Use when | Example |
|---|---|---|
| `[U]` | The user said it, picked it on the Phase 0.5 surface, or confirmed it | Scope OUT: client data `[U]` |
| `[AI]` | The AI proposed it and the user did not confirm it (the default) | Pillar 3: practitioner forums `[AI]` |
| `[U-rev]` | The AI proposed it and the user changed it; keep the changed version | Core question narrowed to self-hosted engines `[U-rev]` |

Rules:

1. **Default `[AI]`.** Never mark a line `[U]` because it sounds like them, because it came from another session's handoff, or because nobody objected. Silence on the surface is not confirmation; express mode, with one fast round, produces mostly `[AI]` lines, and that is honest.
2. **Tag at the line, not the section.** Put the tag at the end of the line it covers.
3. **A handoff is not the user.** A brief seeded from another chat's text is `[AI]` unless the source quotes the user; then `[U]` with the quote's location.
4. **Carry the tag forward.** A lesson carried from `LESSONS_<topic>.md` (`references/lessons-sidecar.md`) enters as `[AI]`.

## Where they go

- **The brief**: Core Question, Success Criteria, each Scope IN/OUT line, Constraints, and the Research Execution Plan's pillar list.
- **The report**: one tag per Decision Matrix row, after the option name. The row the report recommends is `[AI]` unless the user picked it before the run. Example: `| **Keep the current vendor (chosen)** [AI] | ...`
- **The digest handoff** (Phase 0 step 6): if any load-bearing line is still `[AI]`, say so in one line ("3 scope lines are our guesses; confirm or change"). Do not list every tag.
