---
type: reference
skill: titan-research
module: intake-and-dialogue
phase: "Phase 0 and Phase 0.5 (once per new run; skipped on a resume)"
date: 2026-12-02
---

# Phase 0 and 0.5: intake and the pre-brief dialogue

Load at intake, once per new run. The alignment floor is NOT here: it stays in `SKILL.md` ("The alignment floor") and governs step 4 below.

## Phase 0: Intake Gatekeeper (Mandatory)

Before researching, validate the request.

**Reject if:**
- Too vague ("research AI" without scope)
- Better answered with a quick search
- No clear decision or action the research will inform

**If rejected:** Ask for 3 targeted Constraint Questions to narrow scope.

**If accepted:**
0. **Check your reports folder for this topic** (`research/reports/`). On a same-topic hit, read its `LESSONS_<topic>.md` and carry the live lessons into the brief (`references/lessons-sidecar.md`).
1. Start the run log IMMEDIATELY (see `references/run-log.md`)
   - `_RUNLOG_topic_v1_YYYY-MM-DD.md` in `research/briefs/`
   - Record the question as asked, the scope and who set it, what the brief assumes, what is open
   - Add a row at the end of each phase
2. Enter Brief Building Mode

### Brief Building Mode → the pre-brief dialogue

Load `references/input-dor.md` for the full facilitation protocol. **Governing principle: the brief is
the OUTPUT of a human-AI alignment dialogue, never the input to one.** TITAN does not build a brief and
hand it over for review. It sharpens the *need* with the human first, then crystallizes the brief from
that alignment. Two intake paths feed the same dialogue:

**Path A — Dialogue** (default): interactive facilitation.
**Path B — Ingest** (raw inputs provided): extract from transcripts / notes / docs first, then
dialogue only the gaps. See "Ingest Mode" in input-dor.md.

**The surface rule (load-bearing): bring the human in as a digestible surface, never a wall.** Every human touchpoint below starts with an `AskUserQuestion` call: short, per-item, with a recommended option first (that call is the alignment floor, Phase 0.5). A visual widget, or an HTML decision panel for a genuinely complex case, may sit beside it as context, never instead of it. Never a wall of prose, and never "here's the brief, how's it look?". Handing over a long document guarantees blind rubber-stamping and frustration.

Core flow:

1. **Capture the raw need** + create the brief file (`BRIEF_topic_DRAFT_v1_YYYY-MM-DD.md`; see
   `references/brief-scaffolding.md`). Voice-to-text, half-formed, assumption-laden is expected.
2. **Detect the research profile** — technical/implementation, historical, textual/exegetical,
   market/business, scientific, etc. **Detect-and-confirm** (propose, let the user correct); a seeded
   fixed set that **allows emergence** (a run may not fit a named profile). Profile drives BOTH engine
   selection AND the kind of Socratic questions asked. See `references/search-engine-selection.md`.
3. **Internal analysis pass**: find where the need is
   **under-specified** — blind spots, working hypotheses, the few sharpest Socratic questions, frame
   elevations. Target = the gaps in the *need*, not the answer. Produces CANDIDATE material for the
   dialogue; does not resolve it.
4. **Surface and sharpen — the dialogue (Phase 0.5).** Surface the candidates to the human in an
   `AskUserQuestion` call (the floor; never skipped, see "The alignment floor"): what we're hearing / our hypotheses / where it's not clear enough / our Socratic
   questions / reframes. The human reacts on discrete points. **Loop with forward momentum:** one round
   is the default; if the need is still murky, loop, but by round two start offering "good enough, run
   with it" options + an open field + a recommended default. Drive to closure — a partner moving the
   ball, not a Socratic machine. Re-run the analysis on the user's new input each round.
5. **Crystallize the brief** from the alignment + generate the Research Execution Plan (pillars, per-pillar engine assignment per the profile, query angles). See `references/agent-allocation.md` for the pillar schema and `references/brief-scaffolding.md` for the execution-plan template. In Claude Code, run `titan_checkpoint.py init` with the final pillar list (`references/idempotent-checkpoints.md`).
6. **Digest handoff — NOT the full brief.** Run a final internal review, then surface a SHORT
   digestible summary of ONLY what's meaningful: FYIs that genuinely matter, gaps the final review
   caught, and high-value final questions (only if they legitimately add value). The thin plan-confirm
   folds in here ("here's how we'll research it, are we good?"). If nothing material surfaced, this is
   near-silent ("aligned, launching"). The full brief is NEVER the review object. Titrate depth to how
   much the user has been correcting and where the value is.
7. **Launch** Phase 1 on approval.

**Express mode** ("skip brief" / "express mode"): capture the core question + detect profile, run ONE fast surfaced round (this round IS the alignment floor, an `AskUserQuestion` call, never skipped, and it still opens with the proposed-design card the floor requires in `SKILL.md`: express shortens the research, never the card), generate a minimal 3-pillar plan, one quick digest-confirm, launch. Express trades dialogue depth for speed, not the over-assumption check or the no-wall rule. **It does not trade away the report:** every mode, express and light included, ends with a filed `RESEARCH_REPORT_*`. The chat summary is never the deliverable.

## Phase 0.5: The Pre-Brief Dialogue (Socratic + blind-spot, WITH the human)

The heart of TITAN's promise: **human and AI sharpening each other toward clarity before any research
runs.** This is steps 2-4 of Brief Building, not a separate later gate, and it happens BEFORE a brief
exists — because the most common failure is that the need itself was never stated clearly enough to
build a good strategy from.

**What gets surfaced to the human** (as an interactive surface, never prose):
- What we're hearing (restated need) + working hypotheses about the real goal / pain underneath.
- Where it's not clear enough yet — under-specified spots, unstated assumptions, ambiguous scope.
- The few sharpest Socratic questions (the ones that most change the research if answered).
- Frame elevations — reframes that may serve the user better than their original framing.
- The proposed research profile + (once strategy forms) the engine / pillar approach.

**Build the surface** from `references/prebrief-surface-template.md` — a core scaffold (the 5 modules
above) + a growing module library + a deviation discipline (compose / extend / omit freely, but every
deviation must be justifiable). It's a starting point, not a box.
Copy-from skeleton: `assets/prebrief-surface-skeleton.html`.

**The anti-runaway discipline.** The danger this prevents: the AI runs its adversarial / Socratic pass
autonomously, decides it has "a better plan than the user," and diverges from a need that was
under-stated. The fix is that the human is IN the loop, on a surface, here. The blind-spot work's first
job is to locate *what is not stated clearly enough*, then ask — not to answer it.

**Forward momentum (no infinite loop).** One round is the default. Loop only if real murkiness remains,
and by round two shift the surface toward closure: "run with it" options, an open field, a recommended
default. Diminishing returns are real; the partner moves the ball.

This is **distinct from the Phase-3 synthesis red-team**, which attacks the FINDINGS after research. Both exist: one aims the run with the human, the other audits the conclusions.

## Candidate Generation (before you surface anything)

The orchestrator makes more candidates than it needs, then keeps the best. The user is the authority on
alignment; nothing here settles a question without them. Two passes:

1. **Variation.** Write 15 to 25 candidate Socratic questions, query angles, and guesses about where the
   best knowledge in this field lives (venues, authors, vocabularies) for the detected profile. Keep the
   few that would most change the research.
2. **Blind spots.** Attack the need, the scope and (once it exists) the strategy: where is this
   under-specified, what would invalidate the inquiry, what is assumed? What you find goes on the
   dialogue surface as a question. It is never patched silently.
