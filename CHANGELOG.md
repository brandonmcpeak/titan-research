# Changelog

Versioning: CalVer (`vYYYY.MM`) for repo releases; per-skill SemVer in `plugin.json`.

## v2026.12 (plugin 0.2.0), 2026-12-21

Titan now checks the question with you before it searches, and checks its own report before you read it.

### Before the search

- **It starts.** In 0.1.0, Claude's safety filter often stopped a run at its first step. That step is new, and in our test 20 of 20 starts went through.
- **You see the plan first.** Titan shows the questions it will chase, where it will look and what it expects to find. Then it asks you one short round of questions. No search starts before you answer.
- **It searches wider.** Each part of the research runs at least 8 different searches, or 10 for the most important parts.
- **It works with what you have.** Claude Code's own web search is enough for a full run. If you also use Firecrawl, Exa or Brave, the guide says what each one is good for.

### During a long run

- **A run that is cut off picks up where it stopped.** Finished parts are saved to disk and are not done again.
- **Work done under an old plan is flagged.** If you change the plan, Titan tells you which finished parts were written before the change.

### Before you read it

- **Main claims are checked against their sources.** A fresh reader compares them with the research notes, opens up to 12 of the cited pages, and quotes both sides of any mismatch. An express run may skip this.
- **Fixes and quotes are checked again.** A corrected sentence is read against its source once more. A quote that is not in the source word for word loses its quotation marks.
- **The answer is checked against your own words.** If the report recommends something you did not ask for, the first line of Titan's message to you says so.
- **A surprising answer gets a second look.** If a finding goes against what you described, Titan checks the question again before it trusts the answer.
- **You can see who decided what.** Each line of the plan says if you decided it or the AI did.

### The report

- **Charts from the evidence.** When there are numbers to compare, the report carries its own charts. Their titles are worked out from the data.
- **One file to share.** Every report also comes as a single web page that opens anywhere.
- **Lessons carry over.** What went wrong in one run is written down for the next run on the same topic.

### If you already use it

- Reports and plans now go to `research/reports/` and `research/briefs/` in your project. Before, it was `resources/research/`. Tell Titan if you want to keep the old folder. If not, move your old reports to the new one: that is where it looks for earlier work.
- You no longer get the full brief to approve. You see the plan as a short card and answer the questions. The brief is still saved as a file.
- The short round of questions cannot be turned off, even in express mode. A scheduled run now stops at the questions and does no research until you answer them.
- Titan now needs Python 3: the helpers save their work through a small script. The web page also needs Python's `markdown` package (`python3 -m pip install markdown`, in a virtual environment if your Python refuses). Two more tools are optional: `rsvg-convert` for charts as PNG files, and Chrome for a screenshot of the finished page.
- A run uses more of your plan than 0.1.0 did: it searches more, and fresh readers check the result. Express mode uses the least.
- The limit of six helpers at a time is gone: each part of the plan gets its own helper, all at once.
- Four helper agents come with the plugin. Their names start with `titan-research:`. Each one has a fixed model: two use Opus, one Sonnet, one Haiku.
- The thinking file is now a run log: a short table of what was done, what was decided and by whom, and what is still open. `references/run-log.md` takes the place of `references/thinking-file.md`, and "Claude Working Notes" in the brief is now "Setup Notes". Your old `_THINKING_` files can stay as they are.
- Using Titan in a Claude.ai project? Delete the old files there, upload the new ones, and paste `SKILL.md` again.

## v2026.05 — Initial public release

- Orchestrator skill: `titan-research` v0.1.0
- Sub-skill protocols: multi-phase, publication-grade, humanizing patterns
- MIT licensed
- Methodology-first README with three customization seams (source-quality, output-schema, phase definitions)
- Paired-site companion documented as optional standalone integration (`docs/paired-site-companion.md`)
- Acceptance gate script ships in `plugins/titan-research/skills/titan-research/scripts/acceptance-gates.sh`

Inspired by `companion-inc/feynman` (Verifier sub-agent pattern). See `plugins/titan-research/skills/titan-research/references/upstreams.md` for the full attribution.
