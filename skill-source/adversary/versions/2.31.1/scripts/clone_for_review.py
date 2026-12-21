#!/usr/bin/env python3
"""Make a read-only copy of a repo at one or two commits, so a review can read whole files and callers.

Standard library only, Python 3.8+. It runs in the main session, because it needs credentials, and
the review agents never get them. What it does and does not do:

  * It fetches exactly the commits asked for (depth 1, no tags, no submodules) into a new folder.
    It never checks anything out, so no file from the repo is created in the working tree, and
    nothing from the repo is ever run.
  * The remote is an https address on github.com or Azure DevOps with no credentials in it.
  * The credential is passed to git only in the environment of the one child process, as an
    Authorization header (GIT_CONFIG_* variables), never in the command line, never in .git/config,
    never in a file, and never printed. Anything printed is scrubbed of it first.
  * Git is run with hooks off, credential helpers off, and only the https protocol allowed.

Usage:
  clone_for_review.py --provider ado|github --url URL --dest DIR --sha SHA [--sha SHA2]
                      [--org O --project P --repo R]        (ado: picks the saved PAT)
                      [--gh-user NAME] [--pull N]           (github: gh account; PR number fallback)
                      --within RUN_DIR [--timeout SECONDS]
Prints the folder on success. On failure prints a short reason to stderr and exits 1, and removes a
folder it made.
"""
import argparse
import base64
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import creds  # noqa: E402

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
MIN_FREE_BYTES = 1 << 30  # stop before starting if the disk has under 1 GiB free
MAX_BYTES = 2 << 30  # stop a fetch that has written more than 2 GiB into the clone
HOST_RE = re.compile(r"[a-z0-9.-]+")


class CloneError(Exception):
    pass


def check_url(url: str, provider: str, org=None) -> str:
    """Return the url when it is a plain https address on an allowed host, else raise.
    For Azure DevOps, `org` (when given) must be the organization named in the address."""
    if not isinstance(url, str) or not url or any(c.isspace() for c in url) or ".." in url or "%" in url or "\\" in url:
        raise CloneError("the repo address is not valid")
    try:
        u = urlparse(url)
        port = u.port
    except ValueError:
        raise CloneError("the repo address is not valid")
    host = (u.hostname or "").lower()
    if (u.scheme != "https" or u.username is not None or u.password is not None or port is not None
            or ":" in u.netloc or "@" in u.netloc or u.query or u.fragment or not HOST_RE.fullmatch(host)):
        raise CloneError("the repo address must be a plain https address with no login, port or query")
    parts = [x for x in u.path.split("/") if x]
    if provider == "github":
        ok = host == "github.com" and len(parts) >= 2
    elif provider == "ado":
        if host == "dev.azure.com":
            ok = len(parts) >= 3 and (org is None or parts[0].lower() == org.lower())
        elif host.endswith(".visualstudio.com") and host.count(".") == 2:
            ok = len(parts) >= 2 and (org is None or host.split(".")[0] == org.lower())
        else:
            ok = False
    else:
        raise CloneError("provider must be ado or github")
    if not ok:
        raise CloneError("the address is not allowed for %s%s" % (provider, " in this organization" if org else ""))
    return url


def check_sha(sha: str) -> str:
    if not SHA_RE.match(str(sha or "").lower()):
        raise CloneError("a commit id must be 40 hex characters")
    return sha.lower()


def _basic(user: str, secret: str) -> str:
    return "Authorization: Basic " + base64.b64encode(("%s:%s" % (user, secret)).encode()).decode()


def ado_header(org: str, project=None, repo=None) -> str:
    prof = creds.match(creds.load(), org, project, repo)
    if not prof or not prof.get("pat"):
        raise CloneError("no saved Azure DevOps credentials for this organization")
    return _basic("", prof["pat"])


def github_header(gh_user=None) -> str:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    if not token:
        cmd = ["gh", "auth", "token"] + (["--user", gh_user] if gh_user else [])
        try:
            token = subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            token = ""
    if not token:
        raise CloneError("no GitHub sign-in found (gh auth login, or set GH_TOKEN)")
    return _basic("x-access-token", token)


def git_env(header: str, url: str = "https://github.com/") -> dict:
    """The environment for one git child: the header only here, scoped to the host, prompts off, no helpers."""
    drop = ("GIT_CONFIG_", "GIT_TRACE", "GIT_CURL_VERBOSE")
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(drop) and k not in ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN")}
    u = urlparse(url)
    env.update({
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_ASKPASS": "true",
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "http.%s://%s/.extraHeader" % (u.scheme, u.hostname),
        "GIT_CONFIG_VALUE_0": header,
    })
    return env


def git_args(extra: list, allow_file: bool = False) -> list:
    proto = ["-c", "protocol.allow=never", "-c", "protocol.https.allow=always"]
    if allow_file:  # tests only; the command line never sets this
        proto = ["-c", "protocol.allow=never", "-c", "protocol.file.allow=always"]
    return ["git", "-c", "core.hooksPath=/dev/null", "-c", "credential.helper=", "-c", "core.fsmonitor=false",
            "-c", "transfer.fsckObjects=true", "-c", "fetch.recurseSubmodules=false", "-c", "http.followRedirects=false", "-c", "gc.auto=0", "-c", "maintenance.auto=false", *proto, *extra]


def scrub(text: str, secrets: list) -> str:
    for s in secrets:
        if s:
            text = text.replace(s, "***")
    return text


def dir_size(path) -> int:
    total = 0
    for root, _dirs, files in os.walk(str(path)):
        for f in files:
            try:
                total += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    return total


def run_git(args, cwd, env, timeout, secrets, watch=None):
    """Run git without a shell. With `watch`, stop it if that folder grows past MAX_BYTES."""
    try:
        p = subprocess.Popen(args, cwd=str(cwd) if cwd else None, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, start_new_session=True)
    except OSError as e:
        raise CloneError("could not run git: %s" % scrub(str(e), secrets))
    deadline = time.time() + timeout
    while True:
        try:
            out, err = p.communicate(timeout=1)
            break
        except subprocess.TimeoutExpired:
            why = None
            if watch is not None and dir_size(watch) > MAX_BYTES:
                why = "more than %d GiB was fetched" % (MAX_BYTES >> 30)
            elif time.time() > deadline:
                why = "git took longer than %d seconds" % timeout
            if why:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except OSError:
                    p.kill()
                p.communicate()
                raise CloneError(why)
    if p.returncode != 0:
        text = (err or out or "").strip()
        raise CloneError("git failed: %s" % scrub(text.splitlines()[-1] if text else "no message", secrets))
    return out


def clone(url, dest, shas, header, timeout=300, pull=None, allow_file=False, within=None):
    """Fetch each sha (depth 1) into dest. Reuses dest if it is already a clone made by this script."""
    secrets = [header, header.split("Basic ", 1)[-1]]
    if header and "Basic " in header:
        try:
            secrets.append(base64.b64decode(header.split("Basic ", 1)[1]).decode().split(":", 1)[-1])
        except Exception:
            pass
    dest = Path(dest)
    if within is not None:
        base = Path(within).resolve()
        parent = dest.parent
        if parent.is_symlink() or dest.is_symlink() or not parent.exists() and not parent.parent.exists():
            raise CloneError("the destination is not safe")
        real = (parent.resolve() / dest.name)
        if base != real and base not in real.parents:
            raise CloneError("the destination is outside the run folder")
    made = False
    free = shutil.disk_usage(str(dest.parent if dest.parent.exists() else Path.cwd())).free
    if free < MIN_FREE_BYTES:
        raise CloneError("less than 1 GiB of disk is free")
    if dest.exists() and any(dest.iterdir()):
        if not (dest / ".git").is_dir():
            raise CloneError("the folder exists and is not a clone")
        have = run_git(["git", "-C", str(dest), "remote", "get-url", "origin"], None, os.environ.copy(), 30, secrets).strip()
        if have != url:
            raise CloneError("the folder is a clone of a different repo")
    else:
        dest.mkdir(parents=True, exist_ok=True)
        made = True
    env = git_env(header, url) if header else dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        if made:
            run_git(git_args(["init", "-q"], allow_file), dest, env, 60, secrets)
            run_git(git_args(["remote", "add", "origin", url], allow_file), dest, env, 60, secrets)
        for sha in shas:
            have = subprocess.run(["git", "-C", str(dest), "cat-file", "-e", sha + "^{commit}"], capture_output=True)
            if have.returncode == 0:
                continue
            try:
                run_git(git_args(["fetch", "--depth=1", "--no-tags", "--no-recurse-submodules", "--quiet", "origin", sha], allow_file),
                        dest, env, timeout, secrets, watch=dest / ".git")
            except CloneError:
                if not pull:  # a fork's commit is reachable through the pull request's own ref
                    raise
                run_git(git_args(["fetch", "--depth=1", "--no-tags", "--no-recurse-submodules", "--quiet", "origin",
                                  "refs/pull/%d/head" % int(pull)], allow_file), dest, env, timeout, secrets, watch=dest / ".git")
            if dir_size(dest / ".git") > MAX_BYTES:
                raise CloneError("more than %d GiB was fetched" % (MAX_BYTES >> 30))
            ok = subprocess.run(["git", "-C", str(dest), "cat-file", "-e", sha + "^{commit}"], capture_output=True)
            if ok.returncode != 0:
                raise CloneError("the commit %s could not be fetched" % sha[:10])
    except CloneError:
        if made:
            shutil.rmtree(str(dest), ignore_errors=True)
        raise
    return str(dest)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--provider", required=True, choices=["ado", "github"])
    ap.add_argument("--url", required=True)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--sha", action="append", required=True)
    ap.add_argument("--org")
    ap.add_argument("--project")
    ap.add_argument("--repo")
    ap.add_argument("--gh-user")
    ap.add_argument("--pull", type=int)
    ap.add_argument("--within", required=True, help="the run folder; --dest must be inside it")
    ap.add_argument("--timeout", type=int, default=300)
    a = ap.parse_args(argv)
    try:
        url = check_url(a.url, a.provider, a.org if a.provider == "ado" else None)
        shas = [check_sha(s) for s in a.sha]
        if a.provider == "ado":
            if not a.org:
                raise CloneError("--org is needed for Azure DevOps")
            header = ado_header(a.org, a.project, a.repo)
        else:
            header = github_header(a.gh_user)
        print(clone(url, a.dest, shas, header, a.timeout, a.pull, within=a.within))
        return 0
    except CloneError as e:
        print("clone failed: %s" % e, file=sys.stderr)
        return 1
    except Exception as e:  # a bad creds file, an odd address: one line, no traceback
        print("clone failed: %s" % type(e).__name__, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
