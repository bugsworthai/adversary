"""2.27.0: test coverage is additive. Without a coverage field, output is identical to 2.26.0. Offline only."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import test_render_preview as base

V = Path(base.ROOT) / "skill-source" / "adversary" / "versions"
NEW, OLD = V / "2.27.0" / "scripts" / "render_preview.py", V / "2.26.0" / "scripts" / "render_preview.py"

IMPACT = {"score": 2, "reasons": ["Changes Invoice.total() in src/orders/Invoice.kt"], "basis": "from the diff only"}
OVERVIEW = {"title": "t", "nodes": [{"id": "a", "text": "start", "kind": "start"}], "edges": []}
PATHS = [
    {"file": "src/orders/Invoice.kt", "path": "total() empty list", "status": "covered", "test": "InvoiceTest.total_empty"},
    {"file": "src/orders/Invoice.kt", "path": "total() rounds", "status": "missing", "finding": 3},
    {"file": "src/orders/Invoice.kt", "path": "discount over total", "status": "missing", "finding": 4},
    {"file": "src/orders/Export.kt", "path": "retry works", "status": "partial", "test": "ExportTest.run", "finding": 5},
]


def make(coverage, extra_findings=2):
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    pr = root / "PR-1"
    pr.mkdir()
    (pr / "diff.patch").write_text(base.DIFF, encoding="utf-8")
    (pr / "pr.json").write_text(json.dumps({"provider": "ado", "prId": 1, "title": "t", "targetBranch": "main"}), encoding="utf-8")
    fs = [base.finding(i + 1, 12, filePath="/src/orders/Invoice.kt", severity="P1" if i == 0 else "P3", summary="s%d" % i, ruleSet="r")
          for i in range(extra_findings)]
    for n in (3, 4, 5):
        fs.append(base.finding(n, 12, filePath="/src/orders/Invoice.kt", severity="P4", summary="No test %d" % n, ruleSet="Coverage"))
    doc = {"prId": 1, "status": "ok", "findings": fs, "impact": IMPACT, "overview": OVERVIEW, "summary": "It does a thing.", "maps": {}}
    if coverage is not None:
        doc["coverage"] = coverage
    (pr / "findings.json").write_text(json.dumps(doc), encoding="utf-8")
    return tmp, root


def go(script, root, *args):
    r = subprocess.run([sys.executable, str(script), str(root), "1", "--version", "2.26.0", "--no-pdf", *args], capture_output=True, text=True)
    page = root / "preview.html"
    return r.stdout + r.stderr, page.read_text(encoding="utf-8") if page.exists() else ""


class Additive(unittest.TestCase):
    def test_no_coverage_field_is_identical_to_2_26_0(self):
        tmp, root = make(None)
        with tmp:
            out_old, page_old = go(OLD, root)
            out_new, page_new = go(NEW, root)
            self.assertEqual(out_old.replace(str(OLD), ""), out_new.replace(str(NEW), ""))
            self.assertNotIn("WARNING", out_new.replace("WARNING PDF", ""))
            # the new CSS is the only difference, and nothing coverage-shaped is drawn
            self.assertNotIn("cov-card", page_new.split("</style>")[1])
            self.assertNotIn("Test coverage", page_new.split("</style>")[1])
            self.assertEqual(go(OLD, root, "--text")[0], go(NEW, root, "--text")[0])


class Coverage(unittest.TestCase):
    def test_percent_and_projection_are_worked_out_from_paths(self):
        tmp, root = make({"basis": "estimated", "paths": PATHS})
        with tmp:
            out, page = go(NEW, root)
            self.assertNotIn("WARNING PR", out)
            body = page.split("</style>")[1]
            self.assertIn("<b>38%</b>", body)  # (1 + 0 + 0 + .5) / 4
            self.assertIn("coverage 38% &rarr; 63%", body)   # +1 of 4
            self.assertIn("coverage 63% &rarr; 88%", body)
            self.assertIn("coverage 88% &rarr; 100%", body)
            self.assertIn('role="img" aria-label="Test coverage 38 percent, 100 percent with the suggested tests"', body)
            self.assertIn("<caption>Every path, and the test that reaches it</caption>", body)
            self.assertIn('href="#f-1-3"', body)
            self.assertIn("Estimated by reading the code and the tests. No tests were run.", body)

    def test_text_line(self):
        tmp, root = make({"basis": "estimated", "paths": PATHS, "notCounted": ["toString() (no behavior)"]})
        with tmp:
            out, _ = go(NEW, root, "--text")
            self.assertIn("Coverage 38% (estimated, 1 of 4 paths; no tests were run)", out)
            self.assertIn("Next step: Add the 3 suggested tests (#3 to #5) to reach about 100%.", out)
            self.assertIn("Not counted: toString() (no behavior)", out)

    def test_report_basis_uses_its_own_numbers(self):
        tmp, root = make({"basis": "report: lcov.info", "percent": 81, "covered": 17, "total": 21, "unit": "lines", "paths": []})
        with tmp:
            out, page = go(NEW, root)
            self.assertNotIn("WARNING PR", out)
            self.assertIn("<b>81%</b>", page.split("</style>")[1])
            self.assertIn("From the coverage report lcov.info.", page)
            self.assertIn("Coverage 81% (from a report, 17 of 21 lines)", go(NEW, root, "--text")[0])

    def test_bad_input_warns_and_never_crashes(self):
        for cov, msg in [({"basis": "estimated", "paths": []}, "no usable paths"),
                         ({"paths": [{"path": "x", "status": "maybe"}]}, "covered, partial or missing"),
                         ({"paths": [dict(PATHS[1], finding=99)]}, "finding 99, which does not exist"),
                         ({"basis": "report: x"}, "needs percent")]:
            tmp, root = make(cov)
            with tmp:
                out, page = go(NEW, root)
                self.assertIn(msg, out)
                self.assertTrue(page)

    def test_coverage_never_enters_a_comment(self):
        tmp, root = make({"basis": "estimated", "paths": PATHS})
        with tmp:
            _out, page = go(NEW, root)
            for raw in page.split("Exact text that will be posted")[1:]:
                self.assertNotIn("coverage 38", raw.split("</pre>")[0])


if __name__ == "__main__":
    unittest.main()
