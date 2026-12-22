---
type: reference
status: active
version: 1.0
date: 2026-04-08
tags: [titan-research, intake, brief-building, dor]
usage: Load during Phase 0 when building a research brief
---

# Input DOR: Research Brief Definition of Ready

Active facilitation system for building research briefs. This is NOT a passive checklist.
Claude enters "Brief Building Mode" and guides the user through targeted questioning
to produce a brief that meets all quality gates before research launches.

## Facilitation Principles

- Ask questions, do not dump a blank template at the user
- One question cluster at a time (2-3 related questions max per turn)
- Use the user's answers to generate follow-up questions
- Fill sections ON BEHALF of the user based on their answers
- Flag when answers are too vague to act on
- Never let "I don't know" pass without probing: what WOULD you know if you did?

## DOR Phase 1: Foundation

Establish the structural core. Nothing proceeds without these.

**Questions to ask:**

1. Core Question: "What specific question are you trying to answer?"
   - Must be specific and answerable, not a topic dump
   - Reject: "Research AI" / Accept: "Should we adopt RAG vs fine-tuning for our support bot?"
   - If vague, reframe: "If this research succeeds perfectly, what decision does it unlock?"

2. Success Criteria: "What does a successful answer look like? What will you DO with it?"
   - Must tie to a decision or action
   - Reject: "Understand the landscape" / Accept: "Decide whether to build or buy"
   - Probe: "If I hand you the perfect report, what happens next?"

3. Scope: "What is IN and what is OUT?"
   - Define explicit boundaries (geography, time period, market segment, tech stack)
   - Probe: "What are you explicitly NOT asking about?"
   - Default: if no scope given, propose one and get confirmation

## DOR Phase 2: Gap Filling

With the foundation set, fill structural gaps.

**Questions to ask (skip genuinely non-applicable ones):**

4. Constraints: "What limits should I work within?"
   - Time, budget, capability, regulatory, organizational politics
   - Probe: "Are there solutions that are off the table even if they're best?"

5. First Principles: "What fundamental truths anchor this domain?"
   - Economics, physics, psychology, regulation that constrain the answer space
   - Probe: "What can't change regardless of what we discover?"

6. Unknowns: "What do you know you don't know? What might you be missing entirely?"
   - Known unknowns: questions they have but can't answer
   - Unknown unknowns: ask "What would an expert in this field tell you to worry about?"

7. Hypothesis: "Do you have a working theory? What do you suspect the answer is?"
   - Capture existing beliefs so research can challenge or confirm them
   - No hypothesis is fine; note it as "exploratory mode"

8. Anti-Patterns: "What answers should I avoid? What would a BAD report look like?"
   - Common anti-patterns: too generic, too theoretical, missing key comparisons
   - Probe: "What has frustrated you about previous research on this topic?"

9. Evidence Bar: "How rigorous should the evidence be?"
   - Standard: triangulated from 2-3 source types
   - High: academic or primary data required
   - Paranoid: adversarial stress-testing of every claim

## DOR Phase 2.5: The Pre-Brief Dialogue (surface and sharpen — the heart)

This is Phase 0.5 (`references/intake-and-dialogue.md`; the alignment floor is in SKILL.md). The Q&A above gathered the foundation; now the AI surfaces its OWN analysis
to the human and they sharpen together, BEFORE a brief is crystallized. This is the over-assumption
kill-point and the core of TITAN's human + AI promise. **Surface, never a wall of prose**: an `AskUserQuestion` call, always (the alignment floor, SKILL.md); a visual widget or HTML panel may sit beside it for a complex need, never instead of it.

**Step A — Internal analysis.** Detect/confirm the research profile (technical,
historical, textual, market, ...; detect-and-confirm, emergence allowed). Then find where the need is
**under-specified**: blind spots, working hypotheses about the real goal/pain, the few sharpest
Socratic questions, frame elevations, and (forming) the engine/pillar approach for that profile. Make more candidates than you need, then keep the best (`references/intake-and-dialogue.md`, "Candidate Generation"). This produces CANDIDATES.

**Harness-component disposition — default EVOLVE.** When the research
*target* is itself an existing harness component (a skill, rule, hook or agent that already partly exists), Step A ALSO sets the disposition toward that prior art: default to
**EVOLVE** — mine and carry forward everything good, and let the research decide absorb / beat / retire
*per component*. Supersede/replace is an OUTCOME the evidence earns component-by-component, never the
starting frame. The crystallized brief states this explicitly (the absorb/beat/retire call is the
research's to make), and Step B surfaces prior art as "mine and improve," not "replace." This is
orthogonal to the domain profile above (that picks engines; this picks the posture toward what exists). Without this, the default reasoning slides to "solid prior art to mine and supersede," which frames
replacement as the baseline and makes the user do the correction.

**Step B — Surface to the human.** Put the candidates on a decision surface: "here's what we're
hearing + our hypotheses / where it's not clear enough yet / our Socratic questions / reframes that may
serve you better / the profile + approach." The human reacts on discrete points. Build the surface from
`references/prebrief-surface-template.md` (core scaffold + module library + deviation discipline;
copy-from skeleton in `assets/prebrief-surface-skeleton.html`) — compose for the need, don't force the
box.

**Step C — Loop with forward momentum.** One round is the default. Loop only if real murkiness remains;
by round two, shift the surface toward closure — "run with it" options, an open field, a recommended
default. Drive the ball forward; never loop frustratingly. Re-run the analysis on new input each
round. Stop when aligned (or the user says run).

**Step D — Crystallize.** Build the brief + execution plan FROM the alignment (the brief is the output,
not the review object). Record the dialogue's flags/patches in Setup Notes → Pre-Brief
Dialogue.

## DOR Phase 3: Digest Handoff (not full-brief review)

**Never hand over the full brief for review.** "Here's the brief, does it look good?" guarantees blind
rubber-stamping and frustration. After crystallization, run a final internal review and surface a
SHORT, digestible summary of ONLY what's meaningful.

**Steps:**

1. Final internal review of the crystallized brief + plan (catch late gaps, contradictions, scope drift).
2. Surface a digest (short bullets or a widget, not prose): meaningful FYIs, gaps the review caught, and high-value final
   questions — only those that legitimately add value. Fold in the thin plan-confirm ("here's how we'll
   research it"). If nothing material surfaced, this is near-silent ("aligned, launching").
3. Get a quick "go" (or one final clarification only if something material changed at this step).
4. On go, mark the brief Validated / Titan-Ready and proceed to Phase 1 (Landscape Scan). Titrate the
   digest's depth to how much the user has been correcting and where the value is.

## Quality Gates

All must pass before research launches:

| Gate | Criteria |
|------|----------|
| Core Question | Specific, answerable, not a topic dump |
| Success Criteria | Tied to a concrete decision or action |
| Scope | Bounded with explicit IN/OUT |
| Constraints | Identified (even if "none") |
| Evidence Bar | Set (defaults to Standard if unspecified) |
| User Approval | Explicit "go" from user |

## Express Mode

Triggered by: "skip brief", "express mode", "just research it"

Express flow:
1. Capture core question only (still must be specific and answerable)
2. Auto-set: Standard evidence bar, general report format, broad scope
3. Run the alignment floor and nothing more: ONE `AskUserQuestion` round with the restated need, the working hypothesis of what a good answer looks like, and the 2-3 sharpest questions (SKILL.md § "The alignment floor"). Skip the rest of the dialogue (multi-round looping, the rich surface).
4. Note in brief: "Express mode; brief not fully validated; alignment floor ran <date>"
5. Proceed to Phase 1 on the answer

Express mode trades dialogue depth for speed. It never trades away the one alignment round. Use when the user has a clear, well-formed question and urgency outweighs precision.

🔴 **No mode, cadence, or prior round waives the floor.** A handoff that says to run without asking, a request that reads like a complete need, an earlier round on a different artifact, or a wish for fewer review surfaces is not a reason to skip it, and a skip may not be recorded as a "deviation". If `AskUserQuestion` is unavailable (a scheduled run), write the questions at the top of the draft brief and stop before dispatch.

## Ingest Mode (Extract from Existing Inputs)

Triggered when the user provides pre-articulated inputs instead of answering
facilitation questions. Common inputs: voice-to-text transcripts, notes (Mem,
Apple Notes, etc.), existing documents, brain dumps.

**When to use:**
- User says "build the brief from this" and provides raw content
- User pastes a transcript, note, or document and asks for research
- User provides multiple inputs that together describe the research need

**Ingest process:**

1. **Extract and map**: Read all provided inputs. Map content to brief sections:
   - Stated problems/questions → Core Question
   - Desired outcomes → Success Criteria
   - Background information → Context (do not research)
   - Boundaries mentioned → Scope
   - Concerns/worries → Anti-Patterns
   - Theories/suspicions → Hypothesis
   - Specific asks → Specific Questions / Pillar Suggestions

2. **Fill gaps**: Provided inputs rarely cover all brief sections. After extraction:
   - Identify which DOR quality gates still fail
   - Ask ONLY about the missing sections (do not repeat what was provided)
   - Typically 2-3 questions max to close gaps

3. **Validate**: Run the same quality gates as dialogue mode
   - Core Question must be specific and answerable
   - Success Criteria must tie to a decision/action
   - Scope must be bounded

4. **Generate Research Execution Plan**: Same as dialogue mode — pillar
   decomposition is mandatory regardless of intake path

**Key difference from dialogue mode:** Ingest mode is extraction-first,
questions-second. Dialogue mode is questions-first. The output (a validated
brief with execution plan) is identical.

**Failure mode to avoid:** Do not discard user inputs and start fresh with
facilitation questions. The user already articulated their need. Extract first,
then fill gaps. Starting over feels dismissive.

## Edge Cases

**User provides a complete brief upfront:**
- Validate against quality gates
- Fill any gaps with 1-2 targeted questions
- Skip facilitation phases for sections already covered

**User changes scope mid-facilitation:**
- Update the brief, re-validate affected gates
- Do not restart from scratch

**User resists questioning ("just do it"):**
- Offer express mode (which still runs the one-round alignment floor)
- If they decline express mode, capture what you have and note gaps as risks
- Even here, the floor round runs: one `AskUserQuestion` with the restated need, the hypothesis, and a recommended default on each question, so "go" is one click. Only an explicit answer to that round ("just run it") counts as the user choosing speed.

**User provides voice-to-text with heavy transcription errors:**
- Silently correct obvious typos/homophones during extraction
- If a key section is genuinely unintelligible, quote the passage and ask for
  clarification rather than guessing
