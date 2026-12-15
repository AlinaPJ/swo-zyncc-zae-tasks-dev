---
description: "Use when writing or changing zae-tasks tests in tests/ — test layout, test case base classes, catalog test mixins, the task-tree test, regression scenarios and how to run them."
applyTo: "tests/**"
---
# zae-tasks tests — rules

Applies to the zae-tasks `tests/` tree. Base classes, factories and settings overrides come from
zae-taskrunner `taskrunner/test/` (zae-taskrunner `.github/instructions/test.instructions.md`);
conventions are in `tests/README.md`.

## Rules

- Mirror the stage tree with a `test_` prefix: `transformations/oracle_db/validators.py` is tested in
  `tests/test_transformations/test_oracle_db/test_validators.py`.
- Subclass `ZaeTestCase`; use `SimpleArangoZaeTestCase` or `ArangoZaeTestCase` (clears the database)
  when the test touches the database. Call `super().setUp()`.
- Calling a factory saves to the database; use `<Factory>.build()` for unsaved instances. Set every
  field an assertion depends on — unset fields are random and may be `None`.
- No client-identifiable data. Use factories or fake values; manual names follow the Star Trek
  convention in `tests/README.md`.
- Catalog changes must keep the stage's catalog test passing. Each catalog-driven stage has a
  `CatalogTestMixin` in `tests/test_<stage>/utils.py` (raw_data_loading, transformations,
  consolidation, identification, licensing) that checks allowed keys and value types; update it in
  the same pull request when you add a catalog key.
- `tests/test_tasks.py` requires every `INPUT` key to be some task's `OUTPUT` and every `OUTPUT` to be
  unique. Run it after adding, renaming or removing a task or state key.
- Regression tests (`tests/test_regression.py`, `RegressionTestCase` in `tests/utils.py`) run the whole
  pipeline on anonymized runsets from the `zae-testdata` package (`scenario` attribute) and compare
  counts, licence quantities and report values. When an intended change alters those results,
  update the scenario's expected values in the same pull request and explain why.
- `tests/test_github_workflows.py` validates `.github/CONTENTOWNERS.json` (paths exist, end in `/` or
  `.py`, sorted). Keep it valid when changing ownership.

## Validate

- `make unittests tests=tests.test_<stage>.test_<module>` — pass a module, not a package (unittest
  does not recurse into a package given by name). `skip_database=true` skips database tests.
- `make unittests tests=tests.test_tasks` for the task graph.
- Regression: `make unittests tests=tests.test_regression.Scenario001Test skip_regression=false`
  (slow; CI runs one job per scenario).
- `make linttest`.
