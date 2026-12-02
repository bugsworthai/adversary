# Iteration 32: AdversaryPR 2.27.0 (test coverage), offline, `; dry run ; html`

Evals 1 and 2, one run each, no clone and no network (coverage basis "from the diff only"). Graded against `evals/evals.json`.

| Eval | Result | Notes |
|---|---|---|
| 1 mixed stack | All planted findings found (LSP crash, Double money, diverged shipping rule, getter side effect, SRP once, missing status check, YAGNI, flag arguments). Traps left alone. No WARNING from the renderer. | 11 findings from the review (same set as iteration 31, split a little differently) plus 8 P4 Coverage findings numbered 12-19, after every other finding. Coverage 18% estimated, 3 of 19 paths. 11 gaps had no suggested test because of the cap of 8, and `notCounted` says so. |
| 2 conventions restraint | Passes: force-unwrap P1, stale state P2, no design findings, no project-only rules applied. No WARNING. | 3 P4 Coverage findings (#3-#5). Coverage 44%, 3 of 8 paths. The pass-through use case and the composition root went into `notCounted`, as CLAUDE.md says. |

Checks on all 11 Coverage comments: the fixed sentence is present, a fenced test snippet, no `suggestion` block, no footer or link, and no coverage number in the comment text.

Existing behavior: with no `coverage` field the 2.27.0 renderer's page and `--text` output match 2.26.0 (`tools/tests/test_render_preview_coverage.py`).

Caveat: in eval 1 the review agent reported it did not read `references/design-principles.md` and `references/anti-patterns.md`. That is the prompt's job, not changed in 2.27.0, and the design findings still came out right.
