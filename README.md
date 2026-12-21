<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-horizontal-white.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/logo-horizontal-black.svg">
    <img alt="AdversaryPR" src="assets/logo-horizontal-black.svg" width="360">
  </picture>
</p>

<h1 align="center">Light speed PR reviews.</h1>

<p align="center">
  <strong>Built for AI PR's that keep coming.</strong><br>
  AI writes PR's faster than anyone can review them. AdversaryPR is a Claude skill for Azure DevOps and GitHub that drafts the review, fixes included. You approve what posts.
</p>

<p align="center">
  <a href="https://github.com/bugsworthai/adversary/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/bugsworthai/adversary?style=flat-square&color=d60f2c&labelColor=0b0e13"></a>
  <a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-d60f2c?style=flat-square&labelColor=0b0e13"></a>
  <img alt="Works with Claude Code and GitHub Copilot" src="https://img.shields.io/badge/works%20with-Claude%20Code%20%C2%B7%20GitHub%20Copilot-d60f2c?style=flat-square&labelColor=0b0e13">
  <img alt="Azure DevOps and GitHub" src="https://img.shields.io/badge/reviews-Azure%20DevOps%20%C2%B7%20GitHub-d60f2c?style=flat-square&labelColor=0b0e13">
</p>

<p align="center">
  <a href="#install-and-use">Download</a> ·
  <a href="#what-a-comment-looks-like">See a sample comment</a> ·
  <a href="#how-a-review-runs">How it works</a> ·
  <a href="#free-and-open-source">Support</a>
</p>

<p align="center">
  <sub>Latest version <strong>2.31.1</strong> · package <code>adversary.skill</code> · command <code>/adversary</code> · free and open source</sub>
</p>

<p align="center">
  <img alt="Reads the whole PR. Shows the fix as code. You stay in control." src="assets/features-ai.svg" width="900">
</p>

---

## The problem

AI coding tools mean developers now open far more pull requests than before, and teams create them faster than people can review them.

- Some PR's can't be reviewed in time. They sit for days and go stale.
- The longer a PR waits, the more likely it is to collide in a merge conflict.
- Work that depends on it stalls downstream.
- Reading a large AI-written PR closely takes real effort, and the reviewer is the bottleneck.

## The fix

AdversaryPR helps you keep up with the velocity of AI-written PR's. It gives you a faster, more confident way to review: it reads the whole pull request (the diff, the callers and what is missing), drafts inline comments that each name a failure or cost and show the fix as code, and shows the change visually (severity charts, a flowchart with findings pinned to steps, a PDF) so a PR is quick to understand. It can review several PR's at the same time. You pick what posts.

**What it doesn't do:** it never approves or merges a PR, never posts without your approval, doesn't run your code or tests, and doesn't replace human review or tests. It can't catch everything. It makes each review quicker and more confident so fewer PR's sit; it doesn't manage your queue or fix merge conflicts.

## What it is

AdversaryPR is a careful reviewer for both sides of the code, on the author's side as well as yours.

- **It checks every change.** It asks "what if" about empty input, error paths, retries, concurrency, partial failure, upgrade and rollback. It compares the title, description, names, comments and passing tests with what the code does. It reads whole files and the callers (from a copy of your repo that it only reads, when it can make one), and it looks for what the diff is missing.
- **Every comment has a proof (in the default mode).** A comment has to name a failure or a cost, and a proof sits behind it (the input that breaks, the lines read, what was checked that could have made the code right). The proof shows in the preview and is never posted. A concern it can't prove, or that doesn't matter, is dropped, and every dropped one is listed with its reason.
- **A clear reason and a fix in every comment.** Each comment sits on the exact line, gets to the point in plain words, asks the author a short question when it helps, names the failure scenario or cost, and shows one recommended fix as a code snippet.
- **Several PR's at once.** In Claude Code each PR gets its own background review agent, all running at the same time, and you approve from one combined preview.
- **Your languages and your repo's conventions.** Swift, Kotlin, Java, Python, Go and TypeScript, with design checks for SOLID (SRP in depth), DRY, YAGNI and an anti-pattern catalog. It also reads `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md` and Copilot instruction files from the PR's repo.
- **You stay in control.** You see a preview of every comment, then pick which ones go to the PR. Nothing posts until you approve it, and `dry run` posts nothing.

## What a comment looks like

This is a made-up export example. It is what lands on the line in your pull request.

> **Sam commented on line 6 of `/src/orders/export.ts`**
>
> **Possible crash on a missing order**
>
> `order.total` is read before checking that `db.orders.find` found the order. Can the order ever be missing?
>
> If an order is deleted after the export is queued, `find` returns `undefined`. Then `order.total` throws, and the export stops halfway through the file.
>
> Please take a look at the suggested fix below, unless this was intentional.
>
> ```ts
> const order = await db.orders.find(id);
> if (!order) { log.warn("order " + id + " not found, skipped"); continue; }
> await csv.write(order.total.toFixed(2));
> ```

Every comment has the same shape:

| Part | What it does |
|---|---|
| Title | Says the problem in a few words |
| Question (when it helps) | A short question, only when the author is the one who knows the answer, so they can say it was intentional |
| Failure | A concrete scenario or a named cost, never a vague "consider refactoring" |
| Lead-in | "Please take a look at the suggested fix below, unless this was intentional." |
| Fix | One recommended fix as a code snippet with the exact changed lines, or a pointer to a pattern already in your repo |

It is fair to both sides: it considers the author's side before it comments, and looks again if you disagree.

## More passes, with proof for every comment

New in 2.31.0. A careful review takes more than one read:

- **Several passes.** The main pass, a separate security and supply-chain pass (secrets, injection, access control, crypto, dependencies, CI workflows, containers, infrastructure code, code that calls an AI model), then three re-attack rounds. Each round has its own lens, and with Claude Code agents each round is a fresh reader (without agents the main session does the rounds itself, which is less independent): **Breaker** (how the change fails), **Caller and contract** (what the removed lines guaranteed, and the callers it finds by name), then **Maintainer** (clean code, SOLID, DRY and YAGNI, with a named cost). `reattack=4` and `5` add an **Operator** lens (rollouts, migrations, timeouts) and an **Attacker** lens.
- **More than the diff.** It uses your clone when it finds one (`clone=<path>`, the current folder, its neighbours). Otherwise it fetches just the PR's commits into a folder in the run folder, with your saved sign-in, reads whole files and finds the callers by name from it, and deletes it at the end. Nothing is checked out or run, and the review agents never get your token. `noclone` turns it off. If it can't, it carries on from the diff and says why.
- **A proof for every comment, and a reason for every drop** (in the default mode; `quick` has neither). The preview shows each proof, and a table of what was considered and dropped, where, by which pass, and why.
- **More Clean Code recommendations**, beside SOLID, DRY and YAGNI, each with a named cost, and no cap on how many. Rules for C#, Ruby, PHP, Rust, C and C++, SQL, shell, Dockerfile, Terraform, CI workflows, and build and dependency files, on top of Swift, Kotlin, Java, Python, Go and TypeScript.
- **Reviews run on `fable` by default** when you use Claude Code with agents. `model=` picks another, `model=session` uses the chat's model, and `quick` gives back the shorter 2.30.0 review.

It costs more: more passes and the default model `fable` mean a longer run and more model use. The read-only copy has only been tested against a local repo so far. Open the [sample page](https://adversarypr.com/sample) to see the proof and the dropped list on a made-up PR.

## Fix it in one click on GitHub

On GitHub, a fix can turn into a commit with one click. When the suggested fix replaces **exactly the lines the comment points at**, the skill posts it as a GitHub suggested change. GitHub then shows a **Commit suggestion** button on the comment, and **Add suggestion to batch** so you can put several fixes into one commit.

1. **Review.** Run `/adversary` on a GitHub PR and approve the comments you want. They post as one review with inline comments.
2. **Click.** Someone who can push to the PR branch opens the comment and clicks **Commit suggestion**, or **Add suggestion to batch** on several and then commits the batch.
3. **Done.** GitHub makes the commit on the PR branch.

How GitHub shows it:

```diff
@@ src/orders/export.ts @@
-    const order = await db.orders.find(id);
-    await csv.write(order.total.toFixed(2));
+    const order = await db.orders.find(id);
+    if (!order) { log.warn("order " + id + " not found, skipped"); continue; }
+    await csv.write(order.total.toFixed(2));
```

**[ Commit suggestion ]** **[ Add suggestion to batch ]**

The limits, so there are no surprises:

- If the fix doesn't replace exactly the lines the comment points at, it is posted as a normal code block, not a suggested change.
- On Azure DevOps there is no equivalent. The fix is a code block.
- The skill itself never commits or pushes code. The one-click commit is GitHub's own feature, done by the person who clicks the button.

## See every comment before it posts

Add `html` to a run (`/adversary 38842 ; html`) and the review opens as a web page. The chat also prints a link to it that you can click in your terminal. It is a calm place to read, change your mind, and choose. Click an image to see it full size.

<p align="center">
  <a href="assets/html-flow-v2.png"><img alt="The top of the page for a sample review: an impact score of 3 out of 5, the fit with the main branch and its next step, and a flowchart of how a checkout retry works, with findings pinned to steps as badges." src="assets/html-flow-v2.png" width="720"></a>
</p>

<p align="center">
  <a href="assets/html-preview-v2.png"><img alt="The HTML preview of a sample review: charts, a table of four findings, and the first comment with the diff lines it points at, the comment as it will appear on the pull request, and a bar to copy your selection." src="assets/html-preview-v2.png" width="720"></a>
</p>

<p align="center">
  <a href="assets/html-maps-v1.png"><img alt="The animated architecture map for a sample review: the callers of a checkout service, what it calls, the changed parts marked, and findings pinned as badges, with the AdversaryPR logo in the corner." src="assets/html-maps-v1.png" width="720"></a>
</p>

- **Branded and visual.** The page opens with the AdversaryPR logo, name and version, and shows findings by severity and by file as charts.
- **Does it still fit, and how far does it reach?** Before it reads any lines, each PR is checked for whether it is up to date with its target branch, behind it, touching files that changed there, no longer merging cleanly, or built on files the target branch has since moved or removed (it names them up front, and says its line comments may not apply after a rebase). Each PR also gets an impact score from 1 to 5, a judgment (not a measurement) of how much of the codebase the change can touch, with the reasons. Both show in the chat and the page, never in a comment, and the review runs either way.
- **A flowchart of how the code works.** Every run explains the changed code as a flowchart, drawn from the code that was read. Each finding is pinned to the step where it happens, as a badge you can click. Findings with a failure path can get their own small chart. They work offline and are never part of a comment.
- **The changed code in motion.** Three animated maps of the code in the PR: how its parts fit together (architecture), how a request or piece of data moves through the change (data flow), and what the data looks like (data model). They play one step at a time, mark what the PR changes, and pin each finding where it applies. Save any map as a GIF to drop into the PR. They use the page's colors, so your browser's light or dark mode applies. Like the flowchart, they're never part of a comment.
- **A summary you can listen to.** A short summary of what the PR does, its impact, its fit and its findings, with Play and Pause, a speed setting, and a voice picker. It uses a voice from your own device, and it only uses an online voice if you pick one. Each map also has a text version for screen readers.
- **Click to enlarge.** On the page, a click on a flowchart opens it large, and Escape closes it.
- **Save it.** The skill saves `preview.pdf` next to the page, and the page's **Download PDF** button downloads it as a real PDF, with no print dialog. Each flowchart has a Save PNG button, and `--png` saves the whole page as one image. The logo is on the flowcharts, the maps, and every PDF page.
- **Each comment next to its code.** The diff lines around the comment are highlighted, so you can judge it in context.
- **The comment as the pull request will show it,** and the exact markdown that will be posted.
- **A checkbox for every comment.** Untick what you don't want, then copy the reply (such as `1 3-5`) back into the chat.
- **Placement checks.** It flags a comment whose line isn't in the diff before anything is posted.
- **Safe.** The `html` page loads nothing from the network and can't post.

## Test coverage, and ways to read and listen

Every review now estimates how much of the changed code your tests reach. AdversaryPR lists each path through the change (each function, branch and error case), looks for a test that reaches it, and shows the percent on the scorecard and in a `Coverage` line in the chat. For the gaps that matter most it suggests tests as normal P4 comments, numbered after your other comments, and the page shows the percent after each one, so you can see what each test would add.

It is an estimate from reading the code and the tests. No code or test is ever run. Use `coverage=path/to/lcov.info` (lcov, JaCoCo, Cobertura or coverage.py) to use the numbers from your own report, or `coverage=off` to leave it out. With no coverage result, the chat and the page are the same as in 2.26.0.

<p align="center">
  <a href="assets/html-coverage-v1.png"><img alt="The test coverage part of a sample review: a card showing 40 percent of the changed code covered, a bar that shows what three suggested tests would add, a table of coverage by file, and a table of every path marked covered or missing, with a link from each missing path to its suggested test." src="assets/html-coverage-v1.png" width="720"></a>
</p>

What's on the page for reading and listening:

- A summary of the PR, its impact, its coverage and its findings can be read aloud with a voice from your own device, with play, stop and speed controls. The sentences are also written out.
- Every animated map has a plain text version, step by step, for screen readers and for anyone who prefers to read.
- Charts, scores and meters carry text labels, and a status such as covered or missing is a word, not only a color.
- The page follows your light or dark setting, and the maps start paused if your system asks for less motion.
- It hasn't had a full accessibility test with a screen reader, and we know of gaps we haven't fixed yet.

<p align="center">
  <a href="assets/html-access-v1.png"><img alt="The listen-to part of a sample review: a Play button, a Stop button and a speed menu above the written summary, then the architecture map written out as numbered steps." src="assets/html-access-v1.png" width="720"></a>
</p>

**Try the whole page.** [`assets/sample-review.html`](assets/sample-review.html) is a full sample review of a made-up PR, made by the real renderer. Download it and open it in a browser, or see it at [adversarypr.com/sample](https://adversarypr.com/sample). It loads nothing from the network and can't post anything.

## Share the review as a Claude artifact

Add `artifact` (`/adversary 38842 ; artifact`) and the review is also made as a read-only Claude artifact: a page on claude.ai that opens with one link. It has the same content and animations as the `html` page (scorecards, the summary you can listen to, flowcharts, animated maps, test coverage, every comment next to its code) in the AdversaryPR look, in a **light mode and a dark mode** that follow your system setting. An artifact can't post or download, so it has no checkboxes or PDF button.

<p>
  <img src="assets/artifact-light-v1.png" alt="A sample review as a light-mode Claude artifact" width="49%">
  <img src="assets/artifact-dark-v1.png" alt="The same sample review as a dark-mode Claude artifact" width="49%">
</p>

It starts private to you, and you decide on claude.ai who can open it. The page holds the review's code and findings, so share it with care. After you approve your comments, you are asked whether to also post **one summary comment with the artifact's link** (finding counts, estimated coverage and the link, nothing else). It posts only if you say yes, and never inside a finding's comment.

**Before you post the link:** only post it if you are happy for those who see it to read the review's code. Anyone with the link can open the page and read the code and findings. In a PR comment, that is everyone who can see the PR, and anyone they pass the link to. On a public repository, posting the link makes that code public. If readers cannot open it, set sharing to anyone with the link on claude.ai; the skill can't change that for you.

The `html` page and the sample page load nothing from the network. The artifact page loads its fonts from Google Fonts, so Google sees a request when someone opens it. A sample is in [`assets/sample-artifact.html`](assets/sample-artifact.html).

## Works with

| Group | What | Notes |
|---|---|---|
| **Git hosts it reviews and posts to** | Azure DevOps<br><picture><source media="(prefers-color-scheme: dark)" srcset="assets/brands/github.svg"><img src="assets/brands/dark/github.svg" alt="" height="18"></picture> GitHub | Full flow: it fetches the pull request, reviews it, and posts inline comments after you approve. |
| **Where you run it** | <picture><source media="(prefers-color-scheme: dark)" srcset="assets/brands/claudecode.svg"><img src="assets/brands/dark/claudecode.svg" alt="" height="18"></picture> Claude Code<br><picture><source media="(prefers-color-scheme: dark)" srcset="assets/brands/claude.svg"><img src="assets/brands/dark/claude.svg" alt="" height="18"></picture> Claude apps | Claude Code in the terminal, and the Claude apps that accept skills. |
| **In your IDE** | <img src="assets/brands/vscode.svg" alt="" height="18"> VS Code<br>Visual Studio<br><picture><source media="(prefers-color-scheme: dark)" srcset="assets/brands/jetbrains.svg"><img src="assets/brands/dark/jetbrains.svg" alt="" height="18"></picture> JetBrains | VS Code and JetBrains through Claude Code's IDE extensions. VS Code, Visual Studio and JetBrains through the GitHub Copilot port. |

The review rules also ship as one plain-text prompt for any tool that takes text. Posting to the pull request is Azure DevOps and GitHub only.

<sub>Product names and logos are trademarks of their owners, shown only to say what AdversaryPR works with. No endorsement or affiliation is implied.</sub>

## Install and use

### Claude Code

[Download `adversary.skill`](https://github.com/bugsworthai/adversary/releases/latest/download/adversary.skill) from the latest release, unzip it into your skills folder, then type `/adversary` with a PR number or link (Azure DevOps or GitHub).

```bash
unzip adversary.skill -d ~/.claude/skills/
```

```text
/adversary 38842
```

### Claude apps

Upload `adversary.skill` where your organization manages Claude skills.

### GitHub Copilot

The Copilot port is separate from the skill. Copy the instruction and prompt files into your repo:

| From | To |
|---|---|
| `AdversaryPR/instructions/` | `.github/instructions/` |
| `AdversaryPR/prompts/adversary.prompt.md` | `.github/prompts/` |

`AdversaryPR/universal-prompt.md` is the same review rules as one prompt, for any tool that takes text.

### Commands

Options go after the first `;` and combine freely.

| Command | What it does |
|---|---|
| `/adversary 38842` | Review one PR with the latest version (2.31.1). |
| `/adversary 38842 ; html` | Latest, plus a web-page preview with each comment next to the code it points at. |
| `/adversary 38842 ; artifact` | Latest, plus a read-only Claude artifact of the review: the same content and animations as `html`, in the AdversaryPR look, light or dark. It starts private; you decide on claude.ai who can open it. It holds the review's code, so share it with care. After you approve, you can also post one summary comment with its link. |
| `/adversary 38842 ; coverage=off` | Latest, without the test-coverage estimate. (`coverage=path/to/lcov.info` uses your own report.) |
| `/adversary 38842 ; model=haiku` | Latest, reviewed by Haiku. Also `sonnet`, `opus`, `fable` (the default, with agents), or `session` for the chat's model. |
| `/adversary 38842 ; quick` | The shorter 2.30.0 review: one pass, the diff only, and the old limits. |
| `/adversary 38842 ; reattack=5` | Five re-attack rounds instead of three (`0` to `5`). |
| `/adversary 38842 ; clone=~/dev/orders-api` | Read whole files and callers from this clone. (`noclone` skips the read-only copy.) |
| `/adversary 38842 38901 39010 ; dry run` | Three PR's reviewed at the same time. Nothing is posted. |
| `/adversary https://github.com/acme/orders-api/pull/101 ; dry run` | A GitHub pull request, reviewed without posting. |

Together: `/adversary 38842 38901 ; dry run ; html ; model=sonnet`

### How a review runs

<p align="center">
  <img alt="Install, point it at a PR, it checks each change, you read the preview, you pick what posts." src="assets/flow.svg" width="900">
</p>

1. Install the skill in Claude Code or your Claude app.
2. Point it at a PR: `/adversary 38842`.
3. It checks every change and drafts the comments, each with a clear reason and a suggested fix.
4. You review the preview.
5. You pick what posts, like `1 3-5` or `all`. `dry run` posts nothing.

| You type | What happens |
|---|---|
| `1 3-5` | Posts comments 1, 3, 4 and 5. |
| `all` | Posts every comment in the preview. |
| `dry run` (as an option) | Review only. Nothing is posted. |

The `html` preview loads nothing from the network and can't post. On GitHub the comments post as one review with inline comments, as the signed-in user.

## Safe and predictable

- **Your token stays home.** All Azure DevOps and GitHub calls happen up front, in your session. The skill never hands your token to the review agents, and they are told not to call either service. On GitHub it can use your `gh` CLI login, so there may be no token handling at all.
- **Several organizations?** Save one Azure DevOps token per organization, project or repo in `~/.ado-pr-review-creds.json` (owner-only), and each PR uses the right one. Add one with a hidden prompt, so the token never shows in the chat: `! python3 ~/.claude/skills/adversary/versions/2.15.0/scripts/creds.py add --org Contoso`. With several `gh` accounts, map an owner to one with `creds.py github-map --owner acme --gh-user alice`.
- **The read-only copy stays local and short-lived.** When it makes one, it fetches only the PR's commits (no checkout, no hooks, no code run, no submodules) into the run folder, from github.com or Azure DevOps over https only, with your saved sign-in handed to git for that one process and never written to a file. It is removed at the end of the run, including when you cancel it. `noclone` skips it. The skill never changes your own clone's files, but when it uses your clone it runs `git fetch` there, which updates its remote branches. Making the copy runs in your session: git gets your sign-in for that one process, and the review agents never do.
- **Nothing posts until you approve it.** You pick the comments. `dry run` posts nothing.

**Usage counts are opt-in.** Anonymous usage counts are off until you say yes. The skill asks once. If you agree, it builds its count from only these fields and nothing else: schema, event, skill version, dry run, html, model and whether you pinned a version. No code, no PR content, no repo or org names, no token. In practice the count is one daily counter, named from the date, version, model and three yes-or-no options. Turn it off any time: `telemetry.py set off`, `ADVERSARY_TELEMETRY=0` or `DO_NOT_TRACK=1`. Full details are on the [privacy page](https://adversarypr.com/privacy). The counts go to a daily counter hosted on Google Firebase, so Google's servers see the connection like any website. The website also keeps a daily count of clicks on its download buttons, with no cookies and no IDs, and it stays off if your browser sends Do Not Track.

## Built for engineers

**Kind to people, careful with code.** Comments are clear and professional, about the change and never the person. The author can always say it was intentional. No sarcasm, no blame.

**See the change, stay in step with the code.** Each comment explains what could go wrong and why, then shows the fix. The flowchart and maps show how the change works and where it reaches. We have no measured data on learning, so we make no claim about results.

**Who builds it:** AdversaryPR is made by Bugsworth, LLC. It is free and open source under the MIT licence, and it was built with help from Claude, Anthropic's AI. Questions or ideas: [hello@adversarypr.com](mailto:hello@adversarypr.com).

**Questions, bugs, ideas?** [Open an issue on GitHub](https://github.com/bugsworthai/adversary/issues) or write to [hello@adversarypr.com](mailto:hello@adversarypr.com).

## Free and open source

AdversaryPR and its GitHub Copilot port are free and open source. Nobody pays to use them.

- **Licence:** code under the [MIT](LICENSE) licence, copyright Bugsworth, LLC. The name and logos are covered separately in [TRADEMARKS.md](TRADEMARKS.md).
- **Support:** questions, bugs or ideas are welcome at [hello@adversarypr.com](mailto:hello@adversarypr.com).
- **Hosted team endpoint:** coming. It isn't live, and details and any pricing aren't decided. Questions or news: [hello@adversarypr.com](mailto:hello@adversarypr.com).

## The Adversary difference

AI makes PR's arrive faster than people can read them. Here's how AdversaryPR helps you keep up, and what it leaves to you.

- **In your own session.** There's no AdversaryPR server in the middle. It runs in your own Claude session, with your access. Your token stays in that session, and the skill never hands it to the review agents.
- **You approve every comment.** Nothing posts until you pick it. `dry run` posts nothing at all.
- **Azure DevOps and GitHub.** One review for both, and a whole stack of PR's in a single run, with one combined preview.
- **It checks the fit first.** Before it reads a line, it checks whether the PR still fits its target branch, and scores how far the change reaches.
- **It shows you the change.** A flowchart, plus animated architecture, data-flow and data-model maps with each finding pinned to its place. Save a map as a GIF.
- **Each comment cites the code it is about.** Each comment names a failure or cost and carries the fix as code. What it considered and dropped is listed, so you see what it held back.
- **Open and repeatable.** Free, MIT licensed, and every released version is frozen. Pin a version and it uses the same instructions next year.
- **For the whole team.** A summary you can listen to, text versions of every map, and an `html` page that loads nothing from the network.

## Latest release

| Version | Released | Highlights |
|---|---|---|
| **2.31.1** | 2026-12-21 | Wording and usage-count fixes for 2.31.0: `model=session` is counted as the default model, and the notes say proofs are for the default mode |
| 2.31.0 | 2026-12-21 | Reads whole files and callers when it can reach your repo, not just the diff. Every comment carries a proof in the default mode, checked by a security pass and re-attack rounds. No caps, more languages. `quick` is the old short review |
| 2.30.0 | 2026-12-13 | The question about posting the artifact link now warns that anyone with the link sees the review's code and findings, and that a link on a public repo's PR makes that code public; the package now includes the LICENSE, NOTICE and TRADEMARKS.md files |
| 2.29.0 | 2026-12-10 | The artifact gets a light and a dark mode, and an optional summary comment with its link |
| 2.28.0 | 2026-12-10 | A read-only Claude artifact of the review (`artifact`), with the same content and animations as the HTML page |
| 2.27.0 | 2026-11-25 | Test coverage of the changed code, with suggested tests that raise it |
| 2.26.0 | 2026-11-24 | A smarter check of whether the PR still fits its target branch |
| 2.25.0 | 2026-11-23 | Animated architecture, data-flow and data-model maps, a summary you can listen to, and accessibility and branding upgrades on the HTML page |
| 2.24.0 | 2026-11-20 | UI improvements on the HTML page |
| 2.23.0 | 2026-11-20 | Next steps for the fit check |
| 2.22.0 | 2026-11-20 | Wording and scorecard improvements |
| 2.21.0 | 2026-11-20 | The fit check says so when GitHub caps the list of files changed on the target, instead of claiming no overlap |
| 2.20.0 | 2026-11-20 | Checks the PR still fits its target branch, an impact score, and the flowchart on every run (as text, or a picture with `html`) |
| 2.19.0 | 2026-11-17 | The HTML page downloads a real PDF (no print dialog) |
| 2.18.0 | 2026-11-17 | Every HTML page explains how the code works in a flowchart with findings pinned to steps; export to PDF or PNG |
| 2.17.0 | 2026-11-17 | Visual HTML preview: charts, flowcharts, AdversaryPR branding on the page |
| 2.16.0 | 2026-11-16 | Comments carry no footer or link by default |

## The story behind the helmet

Far from Earth, the Adavi world is under siege. The Bankuli hordes pour through every crack in its defenses, and its shield code can't keep up. So the Adversary, the Adavi leader, went looking for Earth's sharpest eyes: the coders who read someone else's code and ask "what if this is empty?" He shows you the fix, and never acts without your word. Every careful review is practice for the day he calls.

> *Coder. My world needs you. Will you stand at the gate?*

## Contributing

Tests run offline and never call Azure DevOps or GitHub. See [MIGRATION.md](MIGRATION.md) for setup, the release steps and the test prompt. Released versions are frozen: every change goes into a new version folder copied from the latest.

See [CONTRIBUTING.md](CONTRIBUTING.md). Security problems: [SECURITY.md](SECURITY.md).

---

<p align="center"><sub>Open a pull request. Ship with confidence.</sub></p>
