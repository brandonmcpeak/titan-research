---
type: reference
skill: titan-research
module: report-visuals
phase: "Phase 0 (Data rows in the brief), Phase 2 exit (row check), Phase 3a (charts), Phase 3b (audit scope), Phase 4 (HTML render)"
date: 2026-12-09
---

# Report visuals: Titan builds its own charts into the report

Every report whose findings are quantitative or comparative carries its own data visuals, built from the run's own evidence, inside the report: one self-contained HTML beside the Markdown, each chart inline with hover detail and a table view. They are never a separate deck, and never another tool's charts pasted in (rebuild those from data). A run with nothing to chart writes one line in its Visuals section, `No charts: <reason>`, and skips the rest.

## The steps, by phase

| Phase | Step | Command / output |
|---|---|---|
| 0 (brief) | If the question compares entities or measures something, the brief gets a `## Data rows` section: the entity, each field (type, allowed values), which pillars emit rows. Unknown = `null`, never guessed. | brief section (template in `assets/research-brief-template.md`) |
| 2 (pillars) | Each pillar the brief names ends its file with one fenced ```json block per entity, matching the schema. | pillar prompt line (`agent-allocation.md`) |
| 2 exit | Write `<run_dir>/charts/charts.json` with its `rows` block (from the brief; `charts` may be empty yet) and run the check. Fix the pillar rows or add an override (with its reason) until it exits 0, **before synthesis**, so the prose and the charts count the same rows. | `python3 scripts/titan_charts.py check <run_dir>/charts/charts.json` |
| **3a** | After the synthesis draft, before 3b: add 1 to 6 charts to the spec (one per comparison the report argues), run the build, then **look at every PNG** (Read the image) for collisions, overflow, a gray mark that should have a colour, a title that wraps badly. Put the Visuals section in the report (below). | `python3 scripts/titan_charts.py build <run_dir>/charts/charts.json` |
| 3b | The claim audit's scope includes every chart title, subtitle and caption (`claim-audit.md`). Any fix to rows, overrides or spec → re-run the 3a build. | `charts/claims.json` + `data.json` are the audit's source |
| **4 (render)** | Render the HTML, screenshot it, look at the screenshot once (the embed, the table views), then file. The render warns if a chart is older than its spec (a 3b fix with no rebuild). | `python3 scripts/build_report_html.py <report.md> --screenshot` |

Scripts live in the skill's `scripts/` folder (`${CLAUDE_PLUGIN_ROOT}/skills/titan-research/scripts/`). Needs: Python 3 with the `markdown` package (`python3 -m pip install markdown`), `rsvg-convert` for PNGs (`brew install librsvg` on a Mac, `apt install librsvg2-bin` on Debian or Ubuntu; without it the build writes SVG only and the HTML still embeds them), Chrome for `--screenshot`. Tests: `python3 scripts/test_titan_charts.py`.

## Choosing charts (the dataviz method)

Pick the form by the data's job, then colour, never colour first:

| The comparison | Type | Example |
|---|---|---|
| Which entity does which of several things | `dot_matrix` | what each note-taking app can do |
| Several measured points per entity on one scale | `dot_strip` | star ratings by review site |
| How much, per entity | `bar` (one outlier is clipped and labelled automatically) | yearly price for a team of 50 |
| Two dimensions per entity | `scatter` (log or linear x; ordinal or linear y) | sync delay vs offline support |
| How common a state is, per group, per field | `heatmap` (one-hue ramp) | what each kind of app leaves out |

A comparison none of these fits: say so, write the numbers as a table in the report, and log the missing type in `LESSONS_<topic>.md`. Add a type to `titan_charts.py` only when a second run needs it. Never a dual axis, never a rainbow, never more than 4 colour groups (fold the rest into "Other").

## The spec (`<run_dir>/charts/charts.json`)

```json
{
 "run_dir": "..",
 "rows": {
  "sources": ["pillars/P*.md"],
  "key": "name",
  "required": ["name", "offline_level"],
  "overrides": "charts/overrides.json",
  "short_names": {"alpha notes for teams": "Alpha Notes"},
  "normalize": {"kind": [{"match": "kind", "contains": ["plugin", "add-on"], "value": "plugin"}, {"value": "app"}]},
  "types": {"offline_level": "int", "price_usd_year": "number", "can.sync": "enum:full,partial,none"}
 },
 "groups": {"field": "kind", "order": ["app", "plugin"], "neutral": ["platform"], "highlight": "ours",
            "labels": {"app": "App", "plugin": "Editor plugin", "ours": "Our app"}},
 "stats": {},
 "charts": [
  {"id": "01_what-each-can-do", "type": "dot_matrix", "filter": {"has": "can"},
   "stats": {"sync": {"count_where": {"can.sync": "full"}}},
   "title": "{sync} of {n} sync every device",
   "subtitle": "...", "note": "...",
   "columns": [{"field": "can.sync", "label": "Sync"}], "states": {"full": "full", "partial": "half"}}
 ]
}
```

- **rows**: which files, which JSON objects count as rows (all `required` keys present), name shortening (prefix map, then a trailing `(...)` is dropped), ordered `normalize` rules (first match wins; a rule with no condition is the default), `types` for the check (`int`, `number`, `string`, `bool`, `list`, `enum:a,b`; `null` always allowed).
- **overrides** (`overrides.json`): `{"<short name>": {"field": value, "_override_note": "why, with the source"}}`. Every hand correction carries its reason (the check fails without one). No corrections? Leave the `overrides` line out of the spec. In a bar or scatter chart, a value patched onto a pillar row is drawn with `*` and the reason goes in the hover and table view. The other chart types draw no mark: say in that chart's `note` which value was corrected by hand, and why. A name that is not in any pillar becomes a new row (for example your own product, sourced from your own docs).
- **groups**: the colour field. Slots go to `order` in the fixed palette order; `neutral` values are gray on purpose; `highlight` (your own entry) is drawn as a ring. A value with no slot is drawn gray **and warns**: fix the order or the normalize rules, never ship the warning.
- **filter** per chart: `has`, `numeric`, `positive`, `where`.
- **Titles are computed.** A title, subtitle or note is a format string over stats: built-ins `n` (rows plotted) and `n_entities`; chart and top-level `stats` of the kinds `count`, `count_where` (equality, a list of values, or `{"gte": 4}` / `gt` / `lte` / `lt` / `ne` / `in`), `share_where` (whole percent), `min_by` / `max_by` (the record: `{low[name]}`), `distinct`. A typed digit in a title warns; when the number is a parameter, not a result ("for a team of 50"), set `title_literal_ok` with that reason.
- Type-specific fields: see the `chart_<type>` functions in `scripts/titan_charts.py`. A small working spec that uses all five types is in `scripts/test_titan_charts.py`.

## What the build writes, and what to check

`<id>.svg` + `<id>.png` per chart · `data.json` (each chart's plotted rows = the table view) · `claims.json` (each chart's resolved title, subtitle and note, the template and every stat value).

Before 3b, check by eye on each PNG:
1. No label overlaps a mark or another label (the build places scatter and strip labels to avoid collisions and warns on any it could not place).
2. No mark is gray unless its group is meant to be neutral.
3. The title says what the chart shows, in the report's words, and the numbers in it come from `claims.json`.
4. The `*` marks and their footnote agree.

## The Visuals section in the report

A numbered section (`## N. Visuals`) after Key Findings: one line on how the charts were built (from which pillars' rows; "Built with titan_charts.py from `<run_dir>/charts/charts.json`; data behind each chart in `charts/data.json`"), then per chart:

```markdown
![<short alt text>](<run_dir>/charts/<id>.png)

**Chart N. <what it shows>.** <One or two sentences: what to see in it, the caveat that matters.>
```

Captions are claims: write their counts from `claims.json`, and they are in the 3b audit's scope.

## Cost

Phase 2 exit check and the build: seconds, no model calls. The model work is writing the spec (one short JSON file) and looking at five or so images. Skipping the step is allowed only with the one-line `No charts:` reason.
