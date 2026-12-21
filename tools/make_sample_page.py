#!/usr/bin/env python3
"""Make the full sample HTML review page (made-up checkout-retry PR) that the README and the website link to.

It renders assets/sample-run with the newest version's render_preview.py, removes the run-folder line (a local
path), and adds a short "sample" note at the top. The page is the real renderer output, so it shows everything a
review page has: scorecard (impact, fit, test coverage), the listen-to summary, the flowchart, three animated
maps, the findings with their diff lines, the suggested tests, and the picker.

  python3 tools/make_sample_page.py                 # writes assets/sample-review.html
  python3 tools/make_sample_page.py --out FILE      # write it somewhere else (the website copies it to public/sample.html)
  python3 tools/make_sample_page.py --artifact      # the sample artifact page (assets/sample-artifact.html)

Standard library only; Python 3.8+.
"""
import argparse
import importlib.util
import re
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skill-source" / "adversary"
NOTE = ('<p class="meta" style="margin:0 0 14px;padding:8px 12px;border:1px dashed var(--line);border-radius:8px">'
        'This is a sample page for a made-up pull request. The findings, proofs and dropped list were written by hand to show what a %s review page looks like. It is not the output of a real review. Nothing here was posted, and nothing on this page can post. '
        'Tick boxes, open the maps, press Play on the summary, and try the keyboard. '
        '<a href="https://adversarypr.com">adversarypr.com</a></p>')


def newest_version():
    names = [p.name for p in (SKILL / "versions").iterdir() if p.is_dir()]
    return max(names, key=lambda v: tuple(int(x) for x in v.split(".")))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=None)
    ap.add_argument("--artifact", action="store_true", help="make the sample artifact page instead (assets/sample-artifact.html)")
    args = ap.parse_args()
    version = newest_version()
    spec = importlib.util.spec_from_file_location("render_preview", SKILL / "versions" / version / "scripts" / "render_preview.py")
    rp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rp)
    work = Path(tempfile.mkdtemp(prefix="adversary-sample-"))
    run = work / "run"
    shutil.copytree(ROOT / "assets" / "sample-run", run)
    if args.artifact:
        rp.main([str(run), "101", "--version", version, "--artifact"])
        html = (run / "artifact.html").read_text(encoding="utf-8")
        html = re.sub(r'<p class="meta">Run folder:.*?</p>', "", html)
        html = html.replace('<p class="lede">Generated', '<p class="lede">Sample content, written by hand for a made-up PR. Generated', 1)
    else:
        rp.main([str(run), "101", "--version", version, "--no-pdf"])
        html = (run / "preview.html").read_text(encoding="utf-8")
        html = re.sub(r'<p class="meta">Run folder:.*?</p>', "", html)
        html = html.replace("<main>", "<main>" + NOTE % version, 1)
    out = Path(args.out or ROOT / "assets" / ("sample-artifact.html" if args.artifact else "sample-review.html"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    print(out)


if __name__ == "__main__":
    main()
