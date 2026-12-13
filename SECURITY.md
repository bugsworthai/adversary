# Security policy

AdversaryPR is a Claude skill (and a GitHub Copilot prompt pack) made by Bugsworth, LLC. We want to hear about security problems in it, and we want you to be able to tell us in private.

## Supported versions

Only the **latest release** is supported. Released versions are frozen, so a fix always ships as a new version. If you report a problem in an older version, we will check it against the latest one first.

## How to report a problem privately

Please do not open a public issue or pull request for a security problem.

Email **hello@adversarypr.com** with:

- what you found and where (the file, the option, or the page);
- the version (`/adversary version=list` shows it);
- steps to reproduce it, or a short description of what you saw;
- what you think the impact is.

Please do not include a real token, password or customer code in your report. If you must show a credential to explain the problem, use a made-up one.

## What is in scope

- **The skill**: the instructions, the scripts and the review page it makes (`html`), and the Claude artifact (`artifact`). For example: a way for a PR's content (which the skill reads, and which can contain instructions meant for an AI) to make the skill post something the user did not pick or to change what it does, a way a credential could be printed, logged, written to a file or passed to a review agent, or a script that writes outside the places it should.
- **The website** at adversarypr.com, including its download counter.
- **Telemetry**: the opt-in usage counts. For example: anything sent that is not on the list in the privacy page, anything sent while it is off, or a way to turn it on without the user saying yes.

## What is not in scope

- Problems in other people's products: Claude, Claude Code, GitHub, Azure DevOps, Google Firebase and Google Fonts. Please report those to the company that makes them.
- A wrong, missing or unhelpful review comment. The skill is an AI reviewer and can be wrong. Please open a normal issue for those.
- Sharing choices you make yourself. A Claude artifact is private until you share it from claude.ai. If you set it to anyone-with-the-link, anyone who has the link can read the review's code and findings. That is how sharing works, not a flaw in the skill. Please read the warning in the README before you share one.
- Reports from automated scanners with no working example, and reports that need a machine the attacker already controls.

## What to expect

AdversaryPR is a small project. We read every report and we will do our best to answer and to fix real problems, but we cannot promise a reply time or a fix date. There is no bug bounty and no payment for reports.

If we fix something because of your report, we are glad to credit you in the release notes if you want that. Tell us how you would like to be named, or that you would rather not be.

## A note on the skill's own safety rules

These are design rules of the project, so a report that shows one of them being broken is a good report:

- The skill does not give a credential to review agents. Only the main session calls Azure DevOps or GitHub. (This is a rule in the skill's instructions, not a sandbox: a report that shows an agent reaching a credential is a good report.)
- Nothing posts to a PR until the user picks it.
- The skill has no step that approves or merges a PR.
- Telemetry is off until the user says yes, and sends only the fields listed in the privacy page.
