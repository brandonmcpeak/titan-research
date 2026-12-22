#!/usr/bin/env python3
"""Tests for titan_checkpoint.py's stale check. Run: python3 test_titan_checkpoint.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "titan_checkpoint.py")
sys.path.insert(0, HERE)
import titan_checkpoint as tc  # noqa: E402

BRIEF = """---
type: RESEARCH_BRIEF
status: Approved
topic: demo
---

# Demo brief

## Pillars

| ID | Question |
|----|----------|
| P1 | How do bike chains fail? |
| P2 | What do riders skip? |
"""
PILLAR = "# P1 findings\n\nSomething found [1].\n\n## Sources\n[1] Example (https://example.com)\n"


def run(*args, stdin=None):
    r = subprocess.run([sys.executable, SCRIPT, *args], input=stdin, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


class StaleCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = os.path.join(self.tmp.name, "run")
        self.brief = os.path.join(self.tmp.name, "BRIEF_demo.md")
        with open(self.brief, "w") as fh:
            fh.write(BRIEF)
        run("init", "--run-dir", self.run_dir, "--units", "P1:chains,P2:skips", "--brief", self.brief)
        run("write", "--run-dir", self.run_dir, "--unit", "P1", stdin=PILLAR)

    def tearDown(self):
        self.tmp.cleanup()

    def edit_brief(self, old, new):
        with open(self.brief) as fh:
            text = fh.read()
        self.assertIn(old, text)
        with open(self.brief, "w") as fh:
            fh.write(text.replace(old, new))

    def status(self):
        return json.loads(run("status", "--run-dir", self.run_dir, "--json"))

    def test_status_flip_is_not_stale(self):
        self.edit_brief("status: Approved", "status: Research-Complete")
        s = self.status()
        self.assertEqual(s["done"], ["P1"])
        self.assertEqual(s["stale"], [])

    def test_filing_the_report_is_not_stale(self):
        self.edit_brief("status: Approved", "status: Research-Complete\nresearch_completed: true\nresearch_report: RESEARCH_REPORT_demo_v1.md")
        self.assertEqual(self.status()["stale"], [])

    def test_filing_lines_added_last_are_not_stale(self):
        self.edit_brief("topic: demo\n", "topic: demo\nresearch_completed: true\nresearch_report: RESEARCH_REPORT_demo_v1.md\n")
        self.assertEqual(self.status()["stale"], [])

    def test_pillar_question_change_is_stale(self):
        self.edit_brief("status: Approved", "status: Research-Complete")
        self.edit_brief("How do bike chains fail?", "How do bike chains last?")
        self.assertEqual(self.status()["stale"], ["P1"])

    def rename(self, name):
        new = os.path.join(self.tmp.name, name)
        os.rename(self.brief, new)
        self.brief = new

    def test_brief_renamed_for_its_status_is_still_checked(self):
        first = os.path.join(self.tmp.name, "BRIEF_demo_DRAFT_v1.md")
        self.rename("BRIEF_demo_DRAFT_v1.md")
        run("init", "--run-dir", self.run_dir, "--units", "P1:chains,P2:skips", "--brief", first)
        self.rename("BRIEF_demo_TITAN-READY_v1.md")
        self.assertEqual((self.status()["stale"], self.status()["brief_missing"]), ([], False))
        self.edit_brief("How do bike chains fail?", "How do bike chains last?")
        self.assertEqual(self.status()["stale"], ["P1"])

    def test_brief_that_cannot_be_found_is_said_out_loud(self):
        self.rename("another-name.md")
        self.assertTrue(self.status()["brief_missing"])
        self.assertIn("cannot tell which finished units are stale", run("status", "--run-dir", self.run_dir))
        run("init", "--run-dir", self.run_dir, "--units", "P1:chains,P2:skips", "--brief", self.brief)
        self.edit_brief("How do bike chains fail?", "How do bike chains last?")
        s = self.status()
        self.assertEqual((s["stale"], s["brief_missing"], s["done"]), (["P1"], False, ["P1"]))

    def test_legacy_seal_survives_status_flip(self):
        # An older seal hashed the whole brief, status line included.
        path = os.path.join(self.run_dir, "pillars", "P1_chains.md")
        with open(path, "w") as fh:
            fh.write(f"{PILLAR.rstrip()}\n\n<!-- titan:checkpoint unit=P1 sha256={tc._digest(PILLAR)} "
                     f"brief={tc._digest(BRIEF)} -->\n")
        self.edit_brief("status: Approved", "status: Research-Complete")
        self.assertEqual(self.status()["stale"], [])
        self.edit_brief("What do riders skip?", "What do operators read?")
        self.assertEqual(self.status()["stale"], ["P1"])



class DepthTest(unittest.TestCase):
    def test_depth_fields(self):
        with tempfile.TemporaryDirectory() as d:
            ok = os.path.join(d, "a.md"); open(ok, "w").write("---\nsearches_run: 31\nangles_run: 12\nfloor_met: true\n---\nbody\n")
            low = os.path.join(d, "b.md"); open(low, "w").write("---\nsearches_run: 6\nangles_run: 5\n---\nbody\n")
            none = os.path.join(d, "c.md"); open(none, "w").write("# no counts\n")
            self.assertIsNone(tc.pillar_depth(ok)["flag"])
            self.assertEqual(tc.pillar_depth(ok)["searches_run"], 31)
            self.assertIn("floor is 8", tc.pillar_depth(low)["flag"])
            self.assertEqual(tc.pillar_depth(none)["flag"], "no searches_run reported")

if __name__ == "__main__":
    unittest.main(verbosity=2)
