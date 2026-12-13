# Contributing to AdversaryPR

Thank you for helping. AdversaryPR is a free, open-source Claude skill (with a GitHub Copilot port) that reviews pull requests on Azure DevOps and GitHub. It is made by Bugsworth, LLC and released under the MIT licence.

Bug reports, ideas, tests, wording fixes and code are all welcome. For a security problem, please do not open an issue: see [SECURITY.md](SECURITY.md).

Questions: open an issue, or write to hello@adversarypr.com.

## Before you change anything

Read [MIGRATION.md](MIGRATION.md) (setup, the release steps and the test prompt) and [CLAUDE.md](CLAUDE.md) (the project rules). The rules below are the ones people most often trip over.

## The rules

### 1. Released versions are frozen

Never edit anything under `skill-source/adversary/versions/<x>/` once that version is in a built `adversary.skill`. Pinning a version (`version=2.10.0`) must behave the same next year.

Every change goes into a **new version folder** copied from the latest one. Then update `SKILL.md`: the Latest version line, the versions table, the release notes, the description if it changed, and Step 0's option refusals if you added an option.

### 2. Build with the script, never by hand

```bash
python3 tools/build_skill.py --check      # check only
python3 tools/build_skill.py              # check and write adversary.skill
```

Do not zip the package yourself. The script enforces the frozen rule and the upload limits for the skill's front matter. Do not pass `--allow-change`: it exists for rare maintainer repairs, not for contributions.

Maintainers build and publish releases. A pull request does not need to include a rebuilt `adversary.skill`.

### 3. Tests run offline

Tests never call Azure DevOps or GitHub and never send telemetry. Run the unit tests like this:

```bash
ADVERSARY_TELEMETRY=0 python3 -m unittest discover -s tools/tests
```

To try a new version end to end, follow "Testing" in MIGRATION.md: run at least evals 1 and 2 offline into a new `iteration-N/` folder, grade them against the checklist, and run `render_preview.py` on the results to check that every comment lands on a line that is in the diff.

If your change touches the review page or the artifact, open the result in a browser too.

### 4. Standard library Python, 3.8 and up

The skill and the tools use the Python standard library only. No new dependencies. Code must run on Python 3.8 (macOS's built-in Python is 3.9). That means no `match` statements, no `X | Y` type unions outside annotations, and no standard-library calls added after 3.8.

### 5. Credentials and posting

- A token (PAT) is never printed, logged, put in a test, or written into this folder.
- Review agents never get a credential and never call Azure DevOps or GitHub. Only the main session does.
- Nothing posts to a PR without the user's approval. A change that weakens this will not be merged.
- The skill never approves or merges a PR.

### 6. Telemetry stays opt-in and tiny

Telemetry is off until the user says yes. It sends only: `schema`, `event`, `version`, `dry_run`, `html`, `model`, `version_pinned`. Nothing else. All of its strings live in `skill-source/adversary/scripts/telemetry_constants.py`.

Please do not add a field, a new event or a new place to send to in a pull request. That changes what we tell users and needs a change to the server rules, which only the maintainers can deploy. Open an issue and talk to us first.

### 7. Examples are made up

Examples, tests and sample data stay generic: orders, invoices, exports. No real employer, customer, person, repository, file name, ticket number or code. If you are not sure, make it up.

### 8. The Copilot port

Keep each `AdversaryPR/instructions/*.instructions.md` under 4,000 characters, and update the "Matches skill version" line in `AdversaryPR/README.md` when the rules change.

### 9. Comment format

If you change how review comments read, keep what is already settled: get to the point; ask a short, genuine question only when the author is the one who knows the answer; be gentle ("you could", never an order); write at about a 4th-grade reading level; put the sentence `Please take a look at the suggested fix below, unless this was intentional.` before the fix; give the fix as a code snippet. Use the `suggestion` info string only on GitHub, and only when the snippet exactly replaces the line or lines the comment points at. Never use it on Azure DevOps.

Comments carry no footer or product link unless the user has turned branding on.

## Tone

The reviewer is careful, thorough, and on the author's side as much as the reviewer's. Comments are about the change, never the person.

- Do not frame the reviewer as an opponent of the code or its author, and do not write that the code is assumed to be wrong. [CLAUDE.md](CLAUDE.md) lists the words to avoid. The product name AdversaryPR stays as it is.
- Do not soften the checks, the evidence standard or the severity to improve the tone. Kind and careful go together.
- Say "faster" and "less effort". Do not put a number, a multiple or a time saved in any text: nothing is measured.
- Do not claim it approves, merges, replaces reviewers or tests, runs code, fixes merge conflicts or catches every bug.
- Do not name, compare or rank other products.
- In marketing text, write the plural as "PR's" (the project's house style).
- Write plainly and briefly. No hype.

## Your contribution and the licence

The project is released under the [MIT License](LICENSE). By sending a contribution you agree that it may be released under that licence, and you confirm that you wrote it or have the right to share it.

The name "AdversaryPR", "Adversary" and the helmet logo are not covered by MIT. See [TRADEMARKS.md](TRADEMARKS.md). A fork that changes the code should use its own name and logo.

## Sending a pull request

1. Open an issue first for anything big, so we can agree on it.
2. Keep each pull request to one change, with a short description of what it does and why.
3. Say which tests you ran, and that they ran offline.
4. Be patient and kind. This is a small project. We cannot promise how fast we will answer.
