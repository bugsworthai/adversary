"""2.31.0: confidence tiers render, and the instructions carry the hard-look rules. Offline only."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

import test_render_preview as base
import test_render_preview_coverage as cov

VDIR = Path(base.ROOT) / "skill-source" / "adversary" / "versions" / "2.31.0"
SCRIPT = VDIR / "scripts" / "render_preview.py"
INSTR = (VDIR / "instructions.md").read_text(encoding="utf-8")


def run(root, *extra):
    return subprocess.run([sys.executable, str(SCRIPT), str(root), "--version", "2.31.0", *extra],
                          capture_output=True, text=True)


class ProofRenderTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = cov.make({"basis": "estimated", "paths": cov.PATHS, "notCounted": []})
        self.addCleanup(self.tmp.cleanup)
        for f in self.root.rglob("findings.json"):
            d = json.loads(f.read_text(encoding="utf-8"))
            if d.get("findings"):
                d["findings"][0]["proof"] = "Trace: empty list. Evidence: a.kt:5. Checked: no guard."
                f.write_text(json.dumps(d), encoding="utf-8")

    def test_page_shows_proof_not_in_comment(self):
        r = run(self.root)
        self.assertEqual(r.returncode, 0, r.stderr)
        page = (self.root / "preview.html").read_text(encoding="utf-8")
        self.assertIn("Proof (not posted)", page)
        self.assertIn("Checked: no guard.", page)


class DroppedTests(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = cov.make({"basis": "estimated", "paths": cov.PATHS, "notCounted": []})
        self.addCleanup(self.tmp.cleanup)
        self.fj = list(self.root.rglob("findings.json"))[0]
        self.pid = self.fj.parent.name[3:]

    def set_held(self, held):
        d = json.loads(self.fj.read_text(encoding="utf-8"))
        d["heldBack"] = held
        self.fj.write_text(json.dumps(d), encoding="utf-8")

    def test_structured_in_page_and_text(self):
        self.set_held([{"what": "Unused enum", "where": "A.kt:3", "by": "round 2 (Caller and contract)",
                        "why": "No caller visible, so no harm can be shown."}])
        r = run(self.root)
        page = (self.root / "preview.html").read_text(encoding="utf-8")
        self.assertIn("with the reason for each", page)
        self.assertIn("No caller visible, so no harm can be shown.", page)
        r = run(self.root, self.pid, "--text")
        self.assertIn("Considered and dropped (1)", r.stdout)
        self.assertIn("round 2 (Caller and contract)", r.stdout)
        self.assertIn("No caller visible", r.stdout)

    def test_missing_reason_warns(self):
        self.set_held([{"what": "Odd thing", "where": "A.kt:3", "by": "main pass", "why": ""}])
        r = run(self.root, self.pid, "--text")
        self.assertIn("WARNING", r.stdout)

    def test_old_string_entries_still_render(self):
        self.set_held(["Dropped: look-alike DTOs, different endpoints."])
        run(self.root)
        page = (self.root / "preview.html").read_text(encoding="utf-8")
        self.assertIn("look-alike DTOs", page)


class InstructionTests(unittest.TestCase):
    def test_rules_present(self):
        for needle in ("### Passes (hard look, the default)", "Security and supply chain",
                       "Other languages and infrastructure rules", 
                       "`reattack=<n>`", "`quick`", "Re-attack prompt"):
            self.assertIn(needle, INSTR, needle)

    def test_caps_only_in_quick(self):
        self.assertNotIn("most important first and at most 8", INSTR)
        self.assertIn("With `quick`, propose at most five P3", INSTR)

    def test_no_stale_version(self):
        self.assertNotIn("2.30.0", INSTR.replace("review the way 2.30.0 did", "").replace("2.30.0 did: one", ""))

    def test_no_guesses_posted(self):
        self.assertNotIn("needs confirmation", INSTR)
        self.assertIn("provable and important", INSTR)

    def test_tone_rules_kept(self):
        low = INSTR.lower()
        for bad in ("adversarial", "hostile", "assume the code is wrong"):
            self.assertNotIn(bad, low)


if __name__ == "__main__":
    unittest.main()


class PatchReleaseTests(unittest.TestCase):
    def test_2_31_1_only_changes_the_version(self):
        a = INSTR
        b = (VDIR.parent / "2.31.1" / "instructions.md").read_text(encoding="utf-8")
        self.assertEqual(a.replace("v2.31.0", "v2.31.1").replace("--version 2.31.0", "--version 2.31.1"), b)
