#!/usr/bin/env python3
"""Tests for titan_charts.py and build_report_html.py. Run: python3 test_titan_charts.py

Fixture: a tiny run (two pillar files with fenced JSON rows, one override) and a spec that uses all
five chart types. Asserts the things that go wrong without a check: computed
titles, an unmapped group falling to gray (must warn), an outlier squashing the bars (must clip),
a typed number in a title (must warn), the row contract (check exit code), and the HTML embed.
"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import titan_charts as tc  # noqa: E402
import build_report_html as brh  # noqa: E402

P1 = """# P1 findings

Prose first.

```json
{"name": "Alpha Notes (Pro plan)", "kind": "App", "level": 3, "interval_h": 1, "cost": 100,
 "can": {"sync": "full", "search": "none"}, "reviews": [{"platform": "G2", "rating": 4.5, "count": 10}]}
```

```json
{"name": "Beta Plugin", "kind": "editor add-on", "level": 4, "interval_h": 24, "cost": 9000,
 "can": {"sync": "full", "search": "full"}, "reviews": [{"platform": "G2", "rating": 2.5, "count": 3}]}
```
"""
P2 = """# P2 findings

```json
{"name": "Gamma Clipper", "kind": "browser clipper", "level": 2, "interval_h": 0.5, "cost": 50,
 "can": {"sync": "partial", "search": "none"}, "reviews": []}
```

```json
{"name": "Delta Thing", "kind": "App", "level": 1, "interval_h": null, "cost": 120,
 "can": {"sync": "none", "search": "none"}}
```

```json
{"this": "is not a row"}
```
"""

SPEC = {
    "run_dir": "..",
    "rows": {"sources": ["pillars/P*.md"], "key": "name", "required": ["name", "level"],
             "overrides": "charts/overrides.json",
             "normalize": {"kind": [{"match": "kind", "contains": ["plugin", "add-on"], "value": "plugin"},
                                      {"match": "kind", "contains": ["clipper", "browser"], "value": "clipper"},
                                      {"value": "app"}]},
             "types": {"level": "int", "cost": "number", "can.sync": "enum:full,partial,none"}},
    "groups": {"field": "kind", "order": ["app", "plugin", "clipper"], "highlight": "ours",
               "labels": {"app": "App", "plugin": "Plugin", "clipper": "Clipper", "ours": "Ours"}},
    "charts": [
        {"id": "01_matrix", "type": "dot_matrix", "filter": {"has": "can"},
         "stats": {"sync": {"count_where": {"can.sync": "full"}}},
         "title": "{sync} of {n} sync every device", "columns": [{"field": "can.sync", "label": "Sync"},
                                                           {"field": "can.search", "label": "Search"}],
         "states": {"full": "full", "partial": "half"}, "value_column": {"field": "level", "label": "Level"}},
        {"id": "02_strip", "type": "dot_strip", "points": "reviews", "x": "rating", "series": "platform",
         "series_order": ["G2"], "domain": [1, 5], "stats": {"low": {"min_by": "rating"}},
         "title": "Lowest is {low[name]} at {low[rating]}", "point_label": "{count}"},
        {"id": "03_bar", "type": "bar", "filter": {"numeric": "cost"}, "value": "cost", "value_format": "${v:,.0f}",
         "title": "Price per year"},
        {"id": "04_scatter", "type": "scatter", "filter": {"positive": "interval_h"}, "x": "interval_h",
         "x_scale": "log", "x_domain": [0.25, 48], "y": "level",
         "y_levels": [[0, "0"], [1, "1"], [2, "2"], [3, "3"], [4, "4"]], "title": "Sync delay vs offline support"},
        {"id": "05_heat", "type": "heatmap", "filter": {"has": "can"}, "state": "full",
         "columns": [{"field": "can.search", "label": "Search"}], "title": "Which kinds search well"},
    ],
}

OVERRIDES = {"Gamma Clipper": {"interval_h": 2, "_override_note": "'every few hours', placed at 2 h"},
             "Ours": {"kind": "ours", "level": 3, "interval_h": 24, "_override_note": "our own app"}}

REPORT = """---
type: RESEARCH_REPORT
date: 2026-12-09
version: 1.0
---

# Demo report

## Visuals

![Matrix](run/charts/01_matrix.png)

**Chart 1.** Caption.

![Missing](run/charts/nope.png)
"""


class ChartsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        run = self.tmp / "run"
        (run / "pillars").mkdir(parents=True)
        (run / "charts").mkdir()
        (run / "pillars" / "P1_a.md").write_text(P1)
        (run / "pillars" / "P2_b.md").write_text(P2)
        (run / "charts" / "overrides.json").write_text(json.dumps(OVERRIDES))
        self.spec = run / "charts" / "charts.json"
        self.spec.write_text(json.dumps(SPEC))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def build(self, spec=None):
        if spec is not None:
            self.spec.write_text(json.dumps(spec))
        return tc.build(self.spec, png=False)

    def claims(self):
        return json.loads((self.spec.parent / "claims.json").read_text())

    def test_rows_load_normalize_override(self):
        rows = tc.load_rows(SPEC, self.spec.parent.parent)
        names = [r["name"] for r in rows]
        self.assertEqual(names, ["Alpha Notes", "Beta Plugin", "Delta Thing", "Gamma Clipper", "Ours"])  # parenthetical stripped
        fam = {r["name"]: r["kind"] for r in rows}
        self.assertEqual(fam["Beta Plugin"], "plugin")
        self.assertEqual(fam["Gamma Clipper"], "clipper")
        gamma = next(r for r in rows if r["name"] == "Gamma Clipper")
        self.assertEqual(gamma["interval_h"], 2)
        self.assertEqual(gamma["_overridden"], ["interval_h"])

    def test_titles_are_computed(self):
        res = self.build()
        self.assertEqual(res["warnings"], [])
        c = self.claims()
        self.assertEqual(c["01_matrix"]["title"], "2 of 4 sync every device")  # Ours has no can -> filtered out
        self.assertEqual(c["02_strip"]["title"], "Lowest is Beta Plugin at 2.5")
        self.assertEqual(c["01_matrix"]["stats"]["sync"], 2)
        for cid in ("01_matrix", "02_strip", "03_bar", "04_scatter", "05_heat"):
            svg = (self.spec.parent / f"{cid}.svg").read_text()
            self.assertIn("<svg", svg)
            self.assertIn("<title>", svg, f"{cid} has no hover text")
        data = json.loads((self.spec.parent / "data.json").read_text())
        self.assertEqual(len(data["03_bar"]), 4)  # Ours has no cost

    def test_unmapped_group_warns_instead_of_silent_gray(self):
        spec = json.loads(json.dumps(SPEC))
        spec["groups"]["order"] = ["app", "plugin"]  # clipper has no slot
        res = self.build(spec)
        self.assertTrue(any("'clipper'" in w and "gray" in w for w in res["warnings"]), res["warnings"])

    def test_outlier_bar_is_clipped_and_labelled(self):
        self.build()
        svg = (self.spec.parent / "03_bar.svg").read_text()
        self.assertIn("bar cut, off scale", svg)  # 9000 vs 120: clipped

    def test_override_marks_plotted_value(self):
        self.build()
        svg = (self.spec.parent / "04_scatter.svg").read_text()
        self.assertIn("Gamma Clipper *", svg)
        self.assertNotIn("Ours *", svg)  # a row declared wholly in overrides carries its own note, no star

    def test_corrected_bar_carries_its_reason(self):
        ov = json.loads(json.dumps(OVERRIDES))
        ov["Gamma Clipper"] = {"cost": 60, "_override_note": "the page says 'about sixty'"}
        (self.spec.parent / "overrides.json").write_text(json.dumps(ov))
        self.build()
        svg = (self.spec.parent / "03_bar.svg").read_text()
        self.assertIn("Gamma Clipper *", svg)
        self.assertIn("about sixty", svg)
        row = next(r for r in json.loads((self.spec.parent / "data.json").read_text())["03_bar"] if r["name"] == "Gamma Clipper")
        self.assertEqual(row["override_note"], "the page says 'about sixty'")
        (self.spec.parent / "overrides.json").write_text(json.dumps(OVERRIDES))      # another value of the row was corrected
        self.build()
        row = next(r for r in json.loads((self.spec.parent / "data.json").read_text())["03_bar"] if r["name"] == "Gamma Clipper")
        self.assertNotIn("override_note", row)

    def test_image_path_with_a_space_warns(self):
        md = self.tmp / "SPACE.md"
        md.write_text("# Demo\n\n![Matrix](my run/charts/01_matrix.png)\n")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            brh.render(md, self.tmp / "SPACE.html", None)
        self.assertIn("has a space", err.getvalue())

    def test_typed_number_in_title_warns(self):
        spec = json.loads(json.dumps(SPEC))
        spec["charts"][2]["title"] = "Most cost under 200"
        res = self.build(spec)
        self.assertTrue(any("03_bar" in w and "typed number" in w for w in res["warnings"]), res["warnings"])
        spec["charts"][2]["title_literal_ok"] = "200 is the scenario threshold"
        self.assertFalse(any("typed number" in w for w in self.build(spec)["warnings"]))

    def test_check_exit_codes(self):
        cmd = [sys.executable, str(HERE / "titan_charts.py"), "check", str(self.spec)]
        ok = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        bad = P2.replace('"level": 2', '"level": "two"').replace('"cost": 50', '"cost": "$50"')
        (self.spec.parent.parent / "pillars" / "P2_b.md").write_text(bad)
        res = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(res.returncode, 1)
        probs = json.loads(res.stdout)["problems"]
        self.assertTrue(any("level" in p and "int" in p for p in probs), probs)
        self.assertTrue(any("cost" in p and "number" in p for p in probs), probs)

    def test_broken_json_row_warns(self):
        (self.spec.parent.parent / "pillars" / "P3_c.md").write_text('```json\n{"name": "Broken", "level": 2,}\n```\n')
        res = self.build()
        self.assertTrue(any("P3_c.md" in w and "does not parse" in w for w in res["warnings"]), res["warnings"])

    def test_too_many_groups_is_an_error(self):
        spec = json.loads(json.dumps(SPEC))
        spec["groups"]["order"] = ["a", "b", "c", "d", "e"]
        with self.assertRaises(tc.SpecError):
            self.build(spec)

    def test_html_embeds_svg_and_table_view(self):
        self.build()
        md = self.tmp / "REPORT.md"
        md.write_text(REPORT)
        out, n = brh.render(md, self.tmp / "REPORT.html", None)
        page = Path(out).read_text()
        self.assertEqual(n, 1)
        self.assertIn("<figure class='chart'", page)
        self.assertIn("Table view (4 rows)", page)
        self.assertIn("<title>Demo report</title>", page)
        self.assertNotIn("type: RESEARCH_REPORT", page)  # front matter stripped
        self.assertIn("nope.png", page)  # a missing image stays an image, never a crash
        self.assertNotIn("width='", page.split("<figure")[1].split("viewBox")[0])  # fixed size removed

    def test_lists_and_sources_stay_apart_in_the_page(self):
        md = self.tmp / "LISTS.md"
        md.write_text("# R\n\n**Direction: DEEPEN**: one line why\n1. First action\n2. Second action\n\n- **Next steps**:\n  1. Inner one\n  2. Inner two\n"
                      "- Last point\n  that wraps\n\nIn all\n12. of them count\n\n```\ntext\n- not a list\n```\n\n## Sources\n[1] [A](https://a.example)\n[2] [B](https://b.example)\n")
        page = Path(brh.render(md, self.tmp / "LISTS.html", None)[0]).read_text()
        flat = "".join(page.split("</style>")[1].split())
        self.assertIn("<ol><li>Firstaction</li><li>Secondaction</li></ol>", flat)
        self.assertIn("<ol><li>Innerone</li><li>Innertwo</li></ol></li><li>Lastpointthatwraps</li></ul>", flat)
        self.assertIn("<p>Inall12.ofthemcount</p>", flat)
        self.assertIn("text-notalist", flat)
        self.assertRegex(page, r'a\.example">A</a><br />')


    def test_rarer_list_shapes(self):
        import markdown

        def page(md):
            return markdown.markdown(brh.tidy_lists(md), extensions=["tables", "fenced_code", "sane_lists"])

        def flat(md):
            return "".join(page(md).split())
        self.assertEqual(flat("- a\n\n  second part\n- b"), "<ul><li><p>a</p><p>secondpart</p></li><li><p>b</p></li></ul>")
        self.assertEqual(flat("- a\n - b"), "<ul><li>a</li><li>b</li></ul>")
        self.assertIn("```\n- x\n```\n- y\n````", brh.tidy_lists("text\n````\n```\n- x\n```\n- y\n````\n"))
        self.assertRegex(page("[1] A long title\nthat wraps\n[2] B"), r"wraps<br />\s*\[2\]")


if __name__ == "__main__":
    unittest.main(verbosity=1)
