# ZAE code review criteria

Shared by zae-taskrunner and zae-tasks: edit it in zae-taskrunner first and copy it verbatim
(zae-tasks `tests/test_copilot_instructions.py` fails on drift). It applies to Copilot code review on
GitHub, the CI review job (`.github/workflows/ai-review.yml`) and `/review-code-compliance` in VS Code.
AI findings are advisory: a human reviewer verifies them and owns approval and merge.

## How to review

- Review the changed lines and the code they affect. Do not review unchanged code unless the change
  breaks it.
- Apply the ZAE core and repository sections of `.github/copilot-instructions.md` and the `## Rules`
  and `## Gotchas` of every `.github/instructions/*.instructions.md` whose `applyTo` matches a changed
  file. When an instruction contradicts the code, report the instruction, not the code.
- Gather context with graphify (`graphify-out/graph.json`, when present) to find definitions and
  callers, then `git grep` to confirm; the review jobs add the `zae-code-review` skill with the detailed
  procedure. The graph does not contain catalog wiring (functions used as dict values or inside
  `partial(...)`), large data modules or the other repository, so never conclude "unused" or
  "no impact" from the graph alone.
- Every finding needs evidence: the changed line, plus the code, test, config or rule that shows the
  problem. If you cannot point to evidence, do not comment.

## Severity

| Level | Use for | Expected action |
| --- | --- | --- |
| High | Breaks an enforced invariant, CI, data correctness, security, or backward compatibility of zae-taskrunner modules that zae-tasks imports | Fix before merge |
| Medium | Contradicts a documented rule, or fails on realistic input | Fix, or reply with the reason |
| Low | Convention deviation, missing test or maintainability issue with limited impact | Optional; the author decides |

Do not comment on: formatting, import order, spelling (ruff and typos run in CI); naming or style
preferences; hypothetical problems without a realistic trigger; restating what the code does.
Report a repeated problem once and list the other locations.

## ZAE domain criteria

- Task contracts: a renamed, removed or new `INPUT`/`OUTPUT` key has every producer and consumer
  updated (`tests/test_tasks.py` in zae-tasks); `run()` returns a dict keyed by `OUTPUT`; later stages
  depend on `<stage>_done`, not on another stage's internals.
- Catalogs: entries use only keys accepted by the stage's `CatalogTestMixin` (update the mixin when a
  key is added); callables are passed, not called (`partial(...)`); section order is deliberate where
  the component rules say it matters.
- Data handling: raw data loading stores values as extracted; transformations normalize, and
  normalized values written to the database are lowercase. `ConstrainedStrLower` enforces this on only
  some fields and the exceptions are not catalogued: report a non-lowercase value only where it is
  used for matching, filtering or identity, or the field is `ConstrainedStrLower`; when unsure, name
  the field you could not classify instead of reporting it. Missing and `None` values from source
  files are handled explicitly. Records keep their provenance (the stage's save helpers) and are
  written in batches. A new source stores every column it provides, even if no stage uses it yet; a
  column left in `ignored_columns` needs a reason in the pull request.
- Unrecognized input is reported with the stage's exception, an `Impact` and a message an analyst can
  act on (source file, section, record) — never silently skipped, guessed or defaulted.
- Messages: every new or changed exception, warning, log line or UI message says what happened, where
  (source file, section, record, report or screen), why, and what the analyst can do next. A new edge
  case gets its own message. A message that only says something failed while the code knows the cause
  (e.g. the same UPN mapped twice to one component in license allocation) is Medium.
- Graph and models: paths come from the repository's registry; new relations are allowed by the model
  graph; fields and models exist in the installed `zae_data_models`. Model fields stay in alphabetical
  order (`model_public_fields()`); zae-taskrunner `tests/test_models.py` checks it only after the
  zae-data-models pin is bumped, so check it in the data-models change itself.
- Traceability: a new report column or value can be traced back to the raw data and evidence set it
  came from (through the consolidated object and its relations, or a source column); check that the
  link points to the right source.
- Repeatability: rerunning an analysis in the current delivery, from any stage, gives the same or
  better results and keeps all analyst input; identical output to an old branch is not required. Manual
  augmentations and decisions live in `settings.decision_path` files and are re-applied, never only in
  tables a re-run clears. Changing what a saved augmentation is matched on (stored fields of an
  augmentable model, its related paths), or dropping an augmentation that did not apply, is High
  (`.github/instructions/augmentation.instructions.md`).
- Cross-repository: modules zae-tasks imports (`taskrunner.util`, `taskrunner.test`,
  `taskrunner.graphdb`, `taskrunner.task_utils`, `taskrunner.exceptions`, `taskrunner.consts`) stay
  backward compatible; zae-taskrunner never imports zae-tasks at module load.
- Licensing, identification and consolidation results: apply the component rules (metric groupers,
  section order, conditional licensing); flag changes to expected regression results that the pull
  request does not explain.

## Platform and engineering criteria

- Correctness: conversions of source strings (`int()`, `float()`, dates, IP addresses) cannot raise
  unhandled on realistic input; no off-by-one or inverted conditions; exceptions are not swallowed.
- Error handling: raise specific exceptions (`taskrunner/exceptions.py`, `<stage>/exceptions.py`),
  never bare `Exception`/`ValueError`; no broad `except` that hides failures.
- Architecture and dependencies: dependency direction above; absolute imports only; paths from
  `taskrunner.consts.settings`, not hard-coded. New third-party packages only through the pinned files
  in zae-taskrunner `deps/`; zae-tasks code can use only what zae-taskrunner installs.
- Security: no credentials or client data in code, tests or logs; no `shell=True`, `eval` or `exec`;
  pickle only where ruff `S301` is already ignored; file access stays under `settings` paths; do not
  remove or weaken existing handler authentication (`WithUserMixin`, `@authenticated`); workflows use
  least-privilege `permissions` and never run pull request code with secrets.
- Tests: changed behaviour has a `unittest` test (`ZaeTestCase`) that sets every field it asserts on;
  fake data only; regression expectations change only with a stated reason.
- Performance: no per-record database calls inside loops over large collections when a batch or bulk
  query exists; no full-collection loads where a filter is available.
- User interface: new or changed screens, report columns and handler responses (`frontend/`,
  `query-console/`, `taskrunner/handlers/`, report tasks) follow the existing layout, naming and
  interaction patterns, and a new option or column is labelled so a user can tell what it shows or does.
- Readability (Low): business logic and catalog code stay plain enough to follow without the author;
  no clever abstractions, deep indirection or dense one-liners where plain code works. Platform code may
  be more complex where it has to be.
- Scope: no unrelated refactors or behaviour changes; a change to a contract, API or layout described
  in `.github/` instructions updates them in the same pull request. New code follows the structure of
  the surrounding component; when the code it copies breaks a rule here, report that instead of
  accepting the copy because a precedent exists.

## Comment format

One issue per comment, on the changed line: what is wrong, its impact, the fix, and the rule or file
that requires it.
