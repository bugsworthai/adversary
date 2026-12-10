"""2.29.0: the artifact page has the HTML page's content, read-only, in the site look. Offline only."""
import subprocess
import sys
import unittest
from pathlib import Path

import test_render_preview as base
import test_render_preview_coverage as cov

SCRIPT = Path(base.ROOT) / "skill-source" / "adversary" / "versions" / "2.29.0" / "scripts" / "render_preview.py"


def run(root, *extra):
    return subprocess.run([sys.executable, str(SCRIPT), str(root), "--version", "2.29.0", *extra],
                          capture_output=True, text=True)


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = cov.make({"basis": "estimated", "paths": cov.PATHS, "notCounted": []})
        self.addCleanup(self.tmp.cleanup)

    def test_writes_artifact_only(self):
        r = run(self.root, "--artifact")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.root / "artifact.html").exists())
        self.assertFalse((self.root / "preview.html").exists())
        self.assertFalse((self.root / "preview.pdf").exists())

    def test_read_only_and_branded(self):
        run(self.root, "--artifact")
        a = (self.root / "artifact.html").read_text(encoding="utf-8")
        self.assertIn("Read-only artifact", a)
        self.assertIn('name="claude:search"', a)
        self.assertIn("fonts.googleapis.com", a)
        self.assertIn("Unbounded", a)
        self.assertNotIn("Content-Security-Policy", a)
        self.assertNotIn('id="reply"', a)
        self.assertNotIn('id="copy"', a)
        self.assertNotIn("Download PDF", a)
        self.assertNotIn("Untick", a)
        self.assertNotIn("\\n", a.split("<style>")[0])

    def test_light_and_dark(self):
        run(self.root, "--artifact")
        a = (self.root / "artifact.html").read_text(encoding="utf-8")
        css = a[a.index("Artifact mode"):]
        self.assertIn("--bg:#f7f8fa", css.split("@media")[0])  # light palette in the bare :root block
        self.assertIn("prefers-color-scheme:dark", css)
        self.assertIn(':root[data-theme="dark"]', css)
        self.assertNotIn("#10141b,#0b0e13", css.split("body{")[1])  # card gradient comes from tokens

    def test_same_content_as_html_page(self):
        run(self.root, "--artifact")
        run(self.root, "--no-pdf")
        a = (self.root / "artifact.html").read_text(encoding="utf-8")
        h = (self.root / "preview.html").read_text(encoding="utf-8")
        for needle in ('class="finding"', "class=\"scorecard\"", "covsec", "mtabs", "figure class=\"flow\""):
            self.assertEqual(a.count(needle), h.count(needle), needle)
        self.assertIn("window.__ADV_LOGO", a)

    def test_html_page_keeps_its_controls(self):
        run(self.root, "--no-pdf")
        h = (self.root / "preview.html").read_text(encoding="utf-8")
        self.assertIn("Content-Security-Policy", h)
        self.assertIn('id="reply"', h)
        self.assertIn("Untick what you don", h)
        self.assertNotIn("Read-only artifact", h)

    def test_comments_never_carry_artifact_text(self):
        import json
        doc = json.loads((self.root / "PR-1" / "findings.json").read_text(encoding="utf-8"))
        for f in doc["findings"]:
            self.assertNotIn("artifact", f.get("content", "").lower())


if __name__ == "__main__":
    unittest.main()
