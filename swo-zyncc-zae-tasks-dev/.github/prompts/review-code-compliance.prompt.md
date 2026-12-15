---
description: "Review code against REVIEW.md — same criteria as GitHub pull request review and the CI review job, plus local verification"
argument-hint: "Files, directory, diff or PR to review (default: uncommitted changes)"
agent: agent
---
Review the code given in the arguments (default: the uncommitted changes, `git diff HEAD`). Use the
same criteria as GitHub pull request review, so both give the same findings. Do not edit files
unless asked.

1. List the changed files. Read the same guidance GitHub review loads for them:
   `.github/copilot-instructions.md` and every `.github/instructions/*.instructions.md` whose
   `applyTo` matches a changed file. Open each matching rules file explicitly; do not rely on it
   having been attached.
2. Apply `REVIEW.md` to the change and gather context as it describes
   (graphify if `graphify-out/` exists, always confirmed with `git grep`). Do not add criteria of your
   own, apart from clear bugs.
3. Confirm each suspected finding in the code before you report it: read the changed file, its
   callers, the code it calls and its tests. For state keys, search every task's `INPUT` and `OUTPUT`.
4. Run the narrowest relevant checks if a terminal is available (`ruff check <paths>`,
   `make unittests tests=<dotted.test.module>`, and `tests.test_tasks` in zae-tasks after state-key
   changes). Record the exact commands and results.
5. Report a table: severity | `path:line` | rule (instruction file or enforced config) | finding |
   impact | suggested fix.
   Use the High, Medium and Low levels of `REVIEW.md`. List suspected issues you could not confirm
   separately as Unverified, naming the missing evidence; GitHub review does not report those.
6. List instruction defects (a rule the code shows to be wrong or stale) separately; they are not
   code violations.
7. End with the checks you did not run and why.
