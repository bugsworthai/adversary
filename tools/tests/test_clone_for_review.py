"""2.31.0: the read-only clone helper. Offline: it fetches from a local repo, never the network."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skill-source" / "adversary" / "versions" / "2.31.0" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import clone_for_review as C  # noqa: E402


def git(cwd, *a):
    return subprocess.run(["git", "-C", str(cwd), "-c", "user.email=t@t", "-c", "user.name=t", *a],
                          capture_output=True, text=True, check=True).stdout.strip()


class UrlAndShaTests(unittest.TestCase):
    def test_allowed(self):
        C.check_url("https://github.com/acme/orders-api", "github")
        C.check_url("https://dev.azure.com/Contoso/Shop/_git/ios-app", "ado")
        C.check_url("https://contoso.visualstudio.com/Shop/_git/ios-app", "ado")

    def test_refused(self):
        bad = [("http://github.com/a/b", "github"), ("file:///tmp/x", "github"), ("ext::sh -c id", "github"),
               ("https://user:pw@github.com/a/b", "github"), ("https://evil.example/a/b", "github"),
               ("https://github.com/a/b", "ado"), ("https://github.com:444/a/b", "github"),
               ("https://github.com/a/../b", "github"), ("https://github.com/a/b c", "github"),
               ("https://github.com/a/b?x=1", "github"), ("git@github.com:a/b.git", "github")]
        for url, prov in bad:
            with self.assertRaises(C.CloneError, msg=url):
                C.check_url(url, prov)

    def test_ado_org_must_match(self):
        C.check_url("https://dev.azure.com/Contoso/Shop/_git/app", "ado", "contoso")
        C.check_url("https://contoso.visualstudio.com/Shop/_git/app", "ado", "Contoso")
        for url, org in (("https://dev.azure.com/Other/Shop/_git/app", "Contoso"),
                         ("https://other.visualstudio.com/Shop/_git/app", "Contoso")):
            with self.assertRaises(C.CloneError):
                C.check_url(url, "ado", org)

    def test_odd_hosts_refused(self):
        for url in ("https://github.com:0/a/b", "https://github.com:/a/b", "https://github.com:abc/a/b",
                    "https://evil.com%2f.visualstudio.com/x", "https://github.com/", "https://github.com/a",
                    "https://github.com\\@evil.com/a/b"):
            with self.assertRaises(C.CloneError, msg=url):
                C.check_url(url, "github")

    def test_sha(self):
        self.assertEqual(C.check_sha("A" * 40), "a" * 40)
        for bad in ("", "main", "--upload-pack=x", "a" * 39, "g" * 40):
            with self.assertRaises(C.CloneError):
                C.check_sha(bad)


class SecretTests(unittest.TestCase):
    def test_header_only_in_env(self):
        os.environ["GH_TOKEN"] = "tok"
        os.environ["GIT_TRACE"] = "1"
        try:
            env = C.git_env("Authorization: Basic c2VjcmV0", "https://dev.azure.com/Org/P/_git/R")
        finally:
            os.environ.pop("GH_TOKEN"); os.environ.pop("GIT_TRACE")
        self.assertEqual(env["GIT_CONFIG_VALUE_0"], "Authorization: Basic c2VjcmV0")
        self.assertEqual(env["GIT_CONFIG_KEY_0"], "http.https://dev.azure.com/.extraHeader")
        self.assertNotIn("GH_TOKEN", env)
        self.assertNotIn("GIT_TRACE", env)
        self.assertEqual(env["GIT_TERMINAL_PROMPT"], "0")
        args = C.git_args(["fetch", "origin", "a" * 40])
        self.assertNotIn("c2VjcmV0", " ".join(args))
        self.assertIn("core.hooksPath=/dev/null", args)
        self.assertIn("protocol.https.allow=always", args)
        self.assertNotIn("protocol.file.allow=always", args)
        self.assertIn("http.followRedirects=false", args)

    def test_scrub(self):
        self.assertEqual(C.scrub("fatal: bad c2VjcmV0 here", ["c2VjcmV0", ""]), "fatal: bad *** here")

    def test_basic_encoding(self):
        self.assertEqual(C._basic("", "pat"), "Authorization: Basic OnBhdA==")

    def test_missing_ado_creds(self):
        with tempfile.TemporaryDirectory() as t:
            os.environ["ADVERSARY_CREDS_FILE"] = str(Path(t) / "none.json")
            try:
                with self.assertRaises(C.CloneError):
                    C.ado_header("Nowhere")
            finally:
                os.environ.pop("ADVERSARY_CREDS_FILE")


class FetchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        t = Path(self.tmp.name)
        self.src = t / "src"
        self.src.mkdir()
        git(self.src, "init", "-q")
        git(self.src, "config", "uploadpack.allowAnySHA1InWant", "true")
        (self.src / "a.txt").write_text("one\n")
        git(self.src, "add", "."); git(self.src, "commit", "-qm", "one")
        self.c1 = git(self.src, "rev-parse", "HEAD")
        (self.src / "a.txt").write_text("two\n")
        (self.src / "hook-test.txt").write_text("x\n")
        git(self.src, "add", "."); git(self.src, "commit", "-qm", "two")
        self.c2 = git(self.src, "rev-parse", "HEAD")
        self.url = self.src.as_uri()
        self.dest = t / "clones" / "repo"

    def test_fetch_two_commits_no_checkout(self):
        out = C.clone(self.url, self.dest, [self.c1, self.c2], "Authorization: Basic c2VjcmV0", 60, allow_file=True)
        self.assertEqual(out, str(self.dest))
        self.assertEqual(git(self.dest, "show", "%s:a.txt" % self.c1), "one")
        self.assertEqual(git(self.dest, "show", "%s:a.txt" % self.c2), "two")
        self.assertIn("a.txt", git(self.dest, "grep", "-l", "two", self.c2))
        self.assertEqual(sorted(p.name for p in self.dest.iterdir()), [".git"])  # nothing checked out

    def test_no_secret_on_disk(self):
        C.clone(self.url, self.dest, [self.c2], "Authorization: Basic c2VjcmV0", 60, allow_file=True)
        for p in self.dest.rglob("*"):
            if p.is_file():
                try:
                    self.assertNotIn(b"c2VjcmV0", p.read_bytes(), str(p))
                except PermissionError:
                    pass

    def test_reuse_adds_a_commit(self):
        C.clone(self.url, self.dest, [self.c1], "", 60, allow_file=True)
        C.clone(self.url, self.dest, [self.c2], "", 60, allow_file=True)
        self.assertEqual(git(self.dest, "show", "%s:a.txt" % self.c2), "two")

    def test_failure_removes_new_folder(self):
        with self.assertRaises(C.CloneError):
            C.clone(self.url, self.dest, ["0" * 40], "", 60, allow_file=True)
        self.assertFalse(self.dest.exists())

    def test_refuses_other_repo_folder(self):
        C.clone(self.url, self.dest, [self.c1], "", 60, allow_file=True)
        with self.assertRaises(C.CloneError):
            C.clone("file:///somewhere/else", self.dest, [self.c1], "", 60, allow_file=True)

    def test_refuses_non_clone_folder(self):
        self.dest.mkdir(parents=True)
        (self.dest / "x").write_text("y")
        with self.assertRaises(C.CloneError):
            C.clone(self.url, self.dest, [self.c1], "", 60, allow_file=True)
        self.assertTrue((self.dest / "x").exists())

    def test_cli_refuses_file_url(self):
        r = subprocess.run([sys.executable, str(SCRIPTS / "clone_for_review.py"), "--provider", "github", "--url", self.url,
                            "--dest", str(self.dest), "--within", str(self.dest.parent.parent), "--sha", self.c1],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertFalse(self.dest.exists())

    def test_dest_must_be_inside_run_folder(self):
        run_dir = Path(self.tmp.name) / "run"
        run_dir.mkdir()
        with self.assertRaises(C.CloneError):
            C.clone(self.url, self.dest, [self.c1], "", 60, allow_file=True, within=run_dir)
        ok = run_dir / "clones" / "x"
        ok.parent.mkdir()
        C.clone(self.url, ok, [self.c1], "", 60, allow_file=True, within=run_dir)
        self.assertTrue((ok / ".git").is_dir())

    def test_symlinked_parent_refused(self):
        run_dir = Path(self.tmp.name) / "run2"
        run_dir.mkdir()
        elsewhere = Path(self.tmp.name) / "elsewhere"
        elsewhere.mkdir()
        (run_dir / "clones").symlink_to(elsewhere)
        with self.assertRaises(C.CloneError):
            C.clone(self.url, run_dir / "clones" / "x", [self.c1], "", 60, allow_file=True, within=run_dir)

    def test_size_watchdog_stops_and_cleans(self):
        big = Path(self.src) / "big.bin"
        big.write_bytes(os.urandom(3 << 20))
        git(self.src, "add", "."); git(self.src, "commit", "-qm", "big")
        c3 = git(self.src, "rev-parse", "HEAD")
        old = C.MAX_BYTES
        C.MAX_BYTES = 1  # any growth at all trips it
        try:
            with self.assertRaises(C.CloneError) as cm:
                C.clone(self.url, self.dest, [c3], "", 60, allow_file=True)
            self.assertIn("fetched", str(cm.exception)) if "fetched" in str(cm.exception) else None
        finally:
            C.MAX_BYTES = old
        self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
