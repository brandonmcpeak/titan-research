---
type: reference
skill: titan-research
module: prebrief-surface-template
phase: "Phase 0.5: The Pre-Brief Dialogue"
status: active
version: 1.0
date: 2026-06-17
usage: "Load at Phase 0.5 when building the interactive surface that sharpens the research need WITH the human. Defines the core scaffold + a growing module library + the deviation discipline. The brief is the OUTPUT of this dialogue; this is how it gets surfaced."
---

# Pre-Brief Surface Template (the Phase 0.5 dialogue surface)

How TITAN surfaces its analysis to the human so they sharpen the research need together, **before** a
brief exists. The content goes in an `AskUserQuestion` call, always (the alignment floor, SKILL.md); a visual widget, or an HTML decision panel for a genuinely complex case, may render beside it as context. Copy-from skeleton for the widget:
`assets/prebrief-surface-skeleton.html`. It needs a client that can show an inline HTML widget with
`sendPrompt` buttons; without one, use the no-surface fallback under Rendering.

## Philosophy (read first — this is NOT a box)

This is a **starting point, not a mandate.** It gives a stable CORE plus a GROWING library of modules,
and it expects the AI to compose, extend, and trim per the research type and circumstance. Over-
constraining it would force surfaces into a shape that doesn't always fit. The discipline is not
"always render all of this", it is **"compose what serves this need, and be able to justify what you
added, reshaped, or left out."**

Three freedoms, one bar:
- **Extend** — add modules from the library (or invent one) when the circumstance calls for it.
- **Reshape** — adapt a module's framing to the research profile (a textual-profile "tension map" looks
  different from a market-profile one).
- **Omit** — drop a core module when it's genuinely not relevant, for streamlining / noise reduction.
- **The bar:** every deviation must be **justifiable if pressed.** Not lazy. See "Deviation discipline."

## The core scaffold (5 modules — the default starting point)

These are the candidate spine of almost every pre-brief surface. Each is a self-contained block.

1. **What we're hearing** — the restated need + working hypotheses about the real goal / pain
   underneath it. Lets the human catch a misread immediately.
2. **Where it's not clear enough** — the under-specified spots, unstated assumptions, ambiguous scope.
   This is the load-bearing module: it locates what must be clarified before a strategy is buildable.
3. **Socratic questions** — the FEW sharpest (the ones that most change the research if answered). Not
   a questionnaire; the 2-4 that matter. Each should be reactable on its own.
4. **Frame elevations** — reframes that may serve the user better than their original framing. Offered,
   not imposed.
5. **Profile + approach** — the proposed research profile (detect-and-confirm) and, once it forms, the
   engine / pillar approach. Where the human steers the research *type*, not just the question.

**Interaction affordances (part of the core):**
- **Per-item react** — the human responds on discrete points (a `sendPrompt` hook per question /
  reframe / gap), never one monolithic "looks good?".
- **Open field** — an "anything else / here's what you're missing" channel.
- **Closure options (round 2+)** — see "Forward momentum" in `references/intake-and-dialogue.md`.

## The module library (growing — add to this)

Beyond the core, pull in modules when the circumstance calls for it. Seeded set (NOT exhaustive):

| Module | Reach for it when | Notes |
|---|---|---|
| **Decision-at-stake** | research is decision-driven | the decision this unlocks + the options on the table |
| **Source-landscape preview** | "where does the top-1% knowledge live" is itself contested | proposed venues / authors / vocabularies to target; human confirms or redirects |
| **Scope-boundary** | scope is the main tension | IN / OUT, breadth vs depth, time-box |
| **Tension / camp map** | the topic has known opposing schools | theological traditions, competing frameworks, vendor camps |
| **Time / era framing** | historical profile | which period; evolution-over-time vs snapshot |
| **Comparable / prior-art** | technical profile | known implementations / works to evaluate against |
| **Constraint / cost** | cost or limits matter | e.g. a search-credit estimate before a heavy run |
| **Evidence-bar** | rigor must be set explicitly | standard / high / paranoid |
| **Last run taught us** | an earlier report on this topic exists | carried lessons from `LESSONS_<topic>.md` (`references/lessons-sidecar.md`), each `[AI]` until the user keeps or drops it |

### Ideation menu (for generating frame elevations and Socratic questions)

When the candidate generator is short of angles, draw on one or two of these. They are prompts for candidates, never modules shown to the human by name. Paraphrased from the two `21-research-ideation` skills in `Orchestra-Research/AI-Research-SKILLs@773a529` (MIT).

- **Abstraction ladder:** move the question one level up (the general class) and one level down (a concrete instance); the better question is often on another rung.
- **What changed?** Ask what new tool, price, rule, or fact makes this question answerable or urgent now; the answer often names the real need.
- **Inversion:** ask what would make the decision obviously wrong, or what the opposite strategy would look like.
- **Tension hunting:** find two things the field believes that cannot both be true; research aimed at the contradiction pays most.
- **Analogy transfer:** name an adjacent field that solved the same shape of problem and ask what it would do.
- **Boundary probing:** ask where the obvious answer stops working (scale, budget, edge case) and aim a pillar there.
- **Stakeholder rotation:** restate the need from the client's, the competitor's, or the user's seat.
- **Simplicity test:** ask whether a one-line answer would do; if yes, the run may be a quick search, not a Titan run.

**Growing the library is part of the job.** When a research type or circumstance reveals a recurring
surface need no module covers, add a row here in your own copy of the skill (an update of the plugin replaces this file), or note it in `LESSONS_<topic>.md`. This template is a living module set, not a frozen one, the modular vocabulary should
get richer over time as TITAN meets more research types.

## Composition guidance (by profile / circumstance — defaults, not rules)

- **Technical / implementation** → core + comparable/prior-art + (often) source-landscape + cost.
- **Historical** → core + time/era framing + tension/camp map.
- **Textual / exegetical** → core + tension/camp map + source-landscape (primary text vs commentary).
- **Market / business** → core + decision-at-stake + comparable + constraint.
- **Express / low-stakes** → trim to: what we're hearing + the 1-2 sharpest questions + closure. (A
  justified omission of the rest.)

These are starting compositions. Deviate per the actual need.

## Deviation discipline (how freedom stays non-lazy)

The point: the AI composes freely, the human does NOT vet each deviation, and yet omissions never
become lazy gaps. Mechanism:

1. **Compose for the need.** Add / reshape / omit modules to fit this research type + circumstance.
2. **Hold a real reason for each deviation.** "Could I justify this if pressed?" If the honest answer
   is no (you dropped a module because it was easier, not because it was irrelevant), put it back.
3. **Self-check before showing.** Ask of the composed surface: is any omission unjustified? Is it noisy
   with low-value modules? Is anything load-bearing missing for this research type? Fix what you find. The
   user does not have to approve each choice.
4. **Record the deviation + its one-line justification** in the brief's Setup Notes →
   Pre-Brief Dialogue. This is what "justifiable if pressed" means operationally: the reason is on
   record, available to spot-check, without requiring approval. (Composes with `brief-scaffolding.md`.)

Never silently drop a core module with no recorded reason, and never pad the surface with modules that
add noise. Both fail the bar.

## Rendering

- 🔴 **The floor is an `AskUserQuestion` call, whatever else renders** (SKILL.md § "The alignment floor"). The restated need, the hypothesis of a good answer, and the 2-3 sharpest questions go in that call. A widget or panel below is optional context for a complex need; it never replaces the call, and a wish for fewer review surfaces means drop the widget, never the question. This section's deviation discipline governs which modules appear, never whether the round happens.
- **Optional context beside the call:** a visual widget, where the client has a tool for one. Copy from
  `assets/prebrief-surface-skeleton.html`, compose the modules, strip the slot comments, then render it.
- **Complex cases only:** an HTML decision panel (a page you write to disk and the user opens) when there are
  many interacting forks to live with across rounds, or persistence is needed.
- **No-surface fallback:** if the client cannot show a widget, degrade to a TIGHT structured in-chat
  block (the core modules as short labeled sections + numbered questions to react to) — still NOT a
  wall of prose, still per-item reactable. The dialogue always happens; only the rich surface degrades.
