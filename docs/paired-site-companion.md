# Publish Prep (Optional Phase)

Load when a research artifact transitions from internal/private to publicly
shareable via a paired research site. Goal: catch personalization, context-window
assumptions, and clarity gaps that are correct/normal in an internal artifact
but read poorly to a fresh reader who never saw the brief or the chat context
that produced the report.

This is **separate from Phase 4 (output formatting)**. Phase 4 ensures the
report follows the Titan schema. Publish-prep ensures the report is fit for an
external reader.

## When this phase runs

- Manual trigger only. Invoke when flipping a report's `publish` frontmatter
  from `off` or `private` → `public`.
- Private direct-link sharing (e.g., a `listed: false` page sent to one
  recipient who has the surrounding context) typically does NOT need this
  phase. The recipient already shares the context window.
- Public listing (`listed: true`) always warrants the pass.

## Four lenses, run in parallel

Dispatch four sub-agents concurrently. Each operates in isolated context (no
shared state) and returns structured findings. The orchestrating agent
synthesizes into a single publish-prep report.

| Lens | Looking for | Examples (depersonalized) |
|---|---|---|
| **L1 personalization scrub** | PII, names, person-specific framing, internal artifact references, vault-path leaks | "Kim's commute", "our garage", "the other report covers…", `people/<x>/research/...` paths, "for our client" |
| **L2 context-assumption** | Statements that assume the reader knows the brief, chat context, or surrounding work | "This is the tooling we'll use" without saying who 'we' is; "as discussed earlier"; references to the brief without quoting it |
| **L3 continuity / fresh-eyes** | Dangling references, undefined-yet-used terms, transitions that need a bridge sentence for a cold reader | Section header changes that jolt; concepts introduced in passing then used as if fully defined; abrupt meta-section transitions |
| **L4 light readability** | Clarity-only suggestions where meaning is high-confidence preserved | Passive→active where actor is clear, removing ambiguous pronouns, splitting overlong sentences. **Skip** if the edit would alter meaning even slightly. |

### Lens prompts (template — adapt per artifact)

Each sub-agent is dispatched with a self-contained prompt. The prompt names the
lens, the file path, the severity rubric, and the output format.

**Severity rubric (used by all lenses):**

- **HIGH** — would visibly mislead, confuse, or expose a fresh reader. Must fix
  before public publish.
- **MEDIUM** — degrades public-read quality but does not expose private content
  or block comprehension. Should fix.
- **LOW** — small clarity wins, suggestion-only. Skip if cycle time matters.

**Output format (each lens returns):**

```yaml
findings:
  - id: L1-001
    severity: HIGH
    location:
      section: "§3 Key Findings #3"
      line: 45
    issue: "Speaks to the one person the report on bike chains was written for."
    excerpt: "For Kim's commute, start with the wax lubricant"
    suggested_edit:
      before: "For Kim's commute, start with the wax lubricant"
      after: "For a daily commute in the rain, start with the wax lubricant"
  - id: L1-002
    ...
```

## Synthesis output: publish-prep working artifact

Filename: `PUBLISH_PREP_<slug>_<date>.md`. Located in the same directory as the
source artifact. Contains:

1. **Findings table** — # | severity | lens | location | issue | suggested edit
2. **Judgment-call forks** — items the human must decide (e.g., "keep meta-section
   vs. cut vs. wrap with `<!-- public:hide -->`")
3. **Apply guidance** — categorization of findings:
   - "Auto-apply candidate" (LOW-personalization, generalization-only, no meaning change)
   - "Surface-for-call" (HIGH/MEDIUM, requires explicit human decision)
4. **Diff preview** — proposed before/after for each apply-candidate finding

After human review and application, the prep doc is archived (or deleted —
working artifact, not deliverable).

## Source policy

**Edits land in source. NO public/internal version forking.**

Rationale: generalizations are mostly content quality improvements. "Public-fit"
is a quality property, not a watering-down. The source becomes more durable and
more reusable, not more sanitized.

### Exception: `<!-- public:hide -->` markers

For sections genuinely valuable internally AND inappropriate publicly (e.g., a
"Suggested next actions" subsection with the user's specific personal
applications), use HTML comment markers in source:

```markdown
<!-- public:hide -->
### Suggested next actions (prioritized by leverage)

1. For [specific person] — apply §X to [specific scenario]
2. ...
<!-- /public:hide -->
```

The site builder strips these regions before render. Source keeps full content
for internal reference. Use **sparingly**; default to generalizing rather than
hiding. Hiding is for content that has no honest generalization.

**Marker rules (enforced by build.mjs):**

- Markers must be balanced (every `<!-- public:hide -->` paired with a
  `<!-- /public:hide -->`).
- Unbalanced markers cause the build to fail-closed (refuse to render).
- Nested markers are not supported in v1.

## Versioning

No version bump for publish-prep edits unless meaning materially changes.
Generalizing "Kim's commute" → "a daily commute" is a content fix,
not a new version. Substantively cutting an entire section warrants a note in
the file's status field but not necessarily a version increment. The frontmatter
`publish_status` and `publish_url` track deployed state; that's separate from
content version.

## See also

- Phase 4 of this skill (`references/report-standardization.md`) — the
  Research Success Report / Path Navigation section pattern is canonical
  Titan output. Publish-prep typically wraps this section with
  `<!-- public:hide -->` markers when it contains user-specific suggested
  next actions, while keeping the depersonalized "did the research answer
  the brief?" coverage table public.
