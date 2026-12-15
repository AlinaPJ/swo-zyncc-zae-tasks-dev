---
description: "Use when creating, editing, reviewing or auditing Copilot instruction, prompt, skill or review-criteria files in the ZAE repositories — hierarchy, naming, size budgets, ownership, freshness review."
applyTo: ".github/copilot-instructions.md, .github/instructions/**, .github/prompts/**, REVIEW.md"
---
# Copilot instructions — maintenance guide

Shared file: identical in zae-taskrunner and zae-tasks. Edit it in zae-taskrunner first and copy it
verbatim; `tests/test_copilot_instructions.py` in zae-tasks fails when the copies differ.

## Hierarchy

| Layer | Location | Loaded | Contains |
| --- | --- | --- | --- |
| ZAE core | `<!-- zae-core -->` block in `.github/copilot-instructions.md` (shared) | Always, including every review surface | Cross-repo architecture, invariants, working method, pointer to the review criteria |
| Repository | Rest of `.github/copilot-instructions.md` | Always | Purpose, layout, commands, repo-only conventions |
| Component rules | `.github/instructions/<path>.instructions.md` with `applyTo` | When a matching file is edited; on demand via `description`; GitHub code review | Rules, key modules, gotchas, validation for one directory |
| Authoring guide | `.github/instructions/<path>.authoring.instructions.md`, no `applyTo`, `excludeAgent: "code-review"` | On demand via `description` | Step-by-step walkthroughs, worked examples, templates |
| Review criteria | `REVIEW.md` (shared, repository root) | GitHub code review and the CI review job; explicitly by the review prompt | What to check, severity (High, Medium, Low), evidence rules |
| Review skill | `zae-code-review` skill in plugin `zae` of swo-zyncc-copilot_skills; not in this repository | CI review job and Copilot code review, fetched by profile `zae` of swo-zyncc-cicd-workflows and written into the checkout by the review setup | Context-gathering procedure: graphify, then `git grep` |
| Prompts | `.github/prompts/*.prompt.md` (shared) | Manually (`/name`), VS Code local chat only | IDE-only procedure around `REVIEW.md`: verification, report format |
| CI review | `.github/workflows/ai-review.yml` (caller), `.github/workflows/copilot-code-review.yml` (shared) | Pull request CI | Calls the review workflow and setup action of swo-zyncc-cicd-workflows, whose profile for this repository names the other repositories to review against |

Review criteria live only in `REVIEW.md` and in the component rules files, because those are what
GitHub pull request review reads (with the repo-wide file, from the head branch). Prompt files and the
central CI review prompt may add procedure but never criteria.

Put each rule in the narrowest layer where it is true. State it once; elsewhere refer to the file by
its backticked path.

## Naming and format

- Name component files after the code path: `raw_data_loading/transactions/**` →
  `.github/instructions/raw_data_loading/transactions.instructions.md`. Use a topic name only when
  the globs span several directories (e.g. `sdd-report-technologies.instructions.md`).
- Frontmatter: `description: "Use when …"` is required. Rules files add a quoted, comma-separated
  `applyTo` relative to the repository root. Authoring guides have no `applyTo` and set
  `excludeAgent: "code-review"`.
- Title `# <Component> — <scope>`. Sections in this order, omitting empty ones: `## Rules`,
  `## Key modules`, `## Gotchas`, `## Validate`, `## Examples`.
- Reference files with backticked repo-relative paths (`shared/raw_paths.py`). Prefix paths in the
  other repository with the repo name (`zae-taskrunner: taskrunner/paths.py`). Do not use Markdown
  links: linked instruction files can be pulled into context, and links do not resolve across
  repositories or in GitHub code review.
- Names: repositories `zae-taskrunner`, `zae-tasks`; packages `zae-data-models` / `zae-database`,
  imported as `zae_data_models` / `zae_database`.
- No tables of contents, emoji, "getting help" sections or generic best practice.

## Size budgets

Checked by `tests/test_copilot_instructions.py`:

- Core block ≤ 75 lines; `copilot-instructions.md` ≤ 150 lines.
- Rules file ≤ 400 lines and ≤ 12,000 characters; authoring guide ≤ 1,000 lines.
- Always-on set for any one file (repo-wide file plus every rules file whose `applyTo` matches it)
  ≤ 32,000 characters (about 8k tokens).

## Writing rules

- One imperative statement per rule. Give the reason when it is not obvious, and state exceptions.
- Back every rule with code, enforced config (ruff, tests, CI) or a recorded decision. Point to the
  authoritative file instead of copying it; use real names in examples.
- Never delete a rule that encodes an invariant, exception or past regression just to save space —
  move detail to the authoring guide instead.

## Ownership and change process

- Shared files (core block, every path in `SHARED_FILES`, and every path in `SHARED_ASSETS` of
  zae-taskrunner `taskrunner/test/copilot_instructions.py`: this file, `REVIEW.md`, the review
  prompts, `.github/workflows/copilot-code-review.yml`): change
  zae-taskrunner first, then copy to zae-tasks; approval by `@software-one/swo-zyncc-team-owners`.
  Merge the zae-taskrunner pull request first: zae-tasks CI compares against the zae-taskrunner
  default branch.
  `SHARED_FILES` are instruction/prompt/criteria files (a subset of `instruction_files()`);
  `SHARED_ASSETS` are the non-instruction workflow copies.
- The review tooling (graph build, prompt, `safe_git.sh`, posting script) and the per-repository review
  profile (context repositories, focus, the central copy of `REVIEW.md` and which skills the review setup
  fetches into the checkout) are maintained in the `profiles` directory of swo-zyncc-cicd-workflows and
  referenced by version. The only copy of the review skill (`zae-code-review`) is in
  `swo-zyncc-copilot_skills: plugins/zae/skills/zae-code-review/`, fetched from its `v1` tag. They are not copied
  between the repositories.
- Repository layer: the repository's CODEOWNERS. Component files: the owners of the component path
  (zae-tasks `.github/CONTENTOWNERS.json`, otherwise CODEOWNERS).
- A pull request that changes a component's contract, API or layout updates the matching
  instruction file in the same pull request.
- Add a component file only for a demonstrated invariant or a repeated mistake. Merge or remove files
  whose rules are duplicated elsewhere or obsolete.
- When instructions conflict with code or enforced config, the code wins: fix the instruction. Never
  rely on load order to resolve conflicts.

## Freshness review

Follow `.github/prompts/review-instructions.prompt.md` (`/review-instructions` in VS Code). Required
fixes: Incorrect (wrong path, symbol or command), Stale, Contradictory. Recommended: Duplicate,
Misplaced scope, Ambiguous, Bloat. Automated checks: `make unittests tests=tests.test_copilot_instructions`.

## Verify loading after changes

Open the multi-root workspace described in zae-taskrunner `README.md` ("GitHub Copilot"), edit a
file matching the changed `applyTo`, then check the response's References list and
Chat view → … → Diagnostics.
