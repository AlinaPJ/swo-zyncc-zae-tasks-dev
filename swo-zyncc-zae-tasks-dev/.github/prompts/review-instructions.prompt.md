---
description: "Audit ZAE Copilot instruction files against the current codebase for accuracy, duplication and freshness"
argument-hint: "Instruction files to audit (default: all files under .github/ in this repository)"
agent: agent
---
Audit the Copilot instruction files given in the arguments (default: `.github/copilot-instructions.md`,
`.github/instructions/**` and `.github/prompts/**`) against the current code. Follow
`.github/instructions/instruction-maintenance.instructions.md`. Do not edit files unless asked.

1. Run `make unittests tests=tests.test_copilot_instructions` if a terminal is available and record
   the result. It checks frontmatter, `applyTo` matches, referenced paths, size budgets and (in
   zae-tasks) that the shared files match zae-taskrunner.
2. For each file, verify against code, not other prose:
   - every path, module, class, function, setting, catalog key and command it names exists and
     behaves as described (search for it; read the definition);
   - its `applyTo` covers the directory it describes and nothing unrelated;
   - each rule is still true: find the code, test or config that enforces or demonstrates it.
3. Look across files for rules that are duplicated, contradict each other, or sit at the wrong
   layer (component detail in the repository or core layer, or the reverse).
4. Look for important behavior with no guidance: recent changes in `git log` for the covered
   directories, enforced config (ruff per-file ignores, banned APIs, tests) without a matching rule.
5. Report a table: category | file:line | evidence (code `path:line` or command output) | proposed
   edit. Categories:
   - Required: Incorrect (wrong path, symbol or command), Stale (no longer true), Contradictory.
   - Recommended: Duplicate, Misplaced scope, Ambiguous, Bloat (text that adds tokens but no rule).
   - Missing: an invariant demonstrated by code or config with no instruction.
6. Never propose a rule without code or config evidence. Mark anything you could not confirm as
   Unverified and say what would confirm it.
