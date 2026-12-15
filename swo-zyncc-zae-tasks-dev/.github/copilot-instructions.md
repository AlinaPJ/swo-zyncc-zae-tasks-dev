# ZAE Tasks — Copilot instructions

<!-- zae-core:start — shared with zae-tasks; edit in zae-taskrunner first and copy verbatim (zae-tasks tests/test_copilot_instructions.py fails on drift) -->
## ZAE core

ZAE (Zyncc Analysis Engine) is a task pipeline for software licensing and inventory analysis:
init → prepare_runset → discovery → raw_data_loading → transformations → consolidation →
identification → augmentation → licensing → done (reports).

| Part | Role |
| --- | --- |
| zae-taskrunner (repo) | Orchestration: task discovery and execution, state between tasks, database access (`taskrunner.graphdb`), web UI, shared test utilities and factories |
| zae-tasks (repo) | Pipeline business logic: one top-level directory per stage, catalog-driven |
| zae-data-models (package `zae_data_models`) | Pydantic `Record` (document) and `Relation` (edge) models |
| zae-database (package `zae_database`) | Package database backend, selectable instead of the built-in `taskrunner.database` |

Both packages are pinned in zae-taskrunner `deps/private/requirements-private.txt`; read their
installed source as the API contract. They are not checked out in the workspace.

### Invariants
- zae-tasks imports zae-taskrunner. zae-taskrunner imports zae-tasks modules only inside functions,
  never at module load: zae-taskrunner CI runs without a zae-tasks checkout.
- zae-tasks CI tests against the zae-taskrunner default branch. Keep zae-taskrunner changes backward
  compatible with zae-tasks, and merge zae-taskrunner first when a change spans both.
- A task module declares `INPUT` and `OUTPUT` state keys; `run()` returns a dict keyed by `OUTPUT`.
  Keys are contracts that build the task graph: never rename or drop one without updating every consumer.
- Access the database through `taskrunner.graphdb` (`db`, `aql`, `model_graph`, `ModelGraph`,
  `IgnoredMode`), which resolves the selected backend.
- Normalized values written to the database (transformations onward) are lowercase; reporting
  re-capitalizes for display. Raw source models keep values as extracted.
- Build graph-traversal paths from the repository's registry (zae-taskrunner `taskrunner/paths.py`;
  zae-tasks `shared/raw_paths.py`, `shared/consolidated_paths.py`). `path_creator` is banned
  elsewhere (ruff TID251). Never import the other repository's registry.
- Surface what is not understood instead of skipping or guessing: raise the stage's specific
  exception with an `Impact` and a message that says what happened, where (source file, section,
  record) and what the analyst can do, and keep processing the data that is understood.
- Tests use `unittest` (not pytest), subclass `ZaeTestCase` (`taskrunner.test.utils`), and use
  factories or fake data — never client-identifiable data.
- Never commit credentials; they come from `.env` and CI secrets.

### Working method
- Before changing a file, read the `.github/instructions/*.instructions.md` files whose `applyTo`
  matches it and the nearest `README.md`. Code and enforced config (`pyproject.toml`, tests, CI)
  override prose; report any conflict you find.
- Make focused changes. No unrelated refactors, renames or behaviour changes. Preserve public
  contracts (state keys, catalog keys, model fields, settings, imports used by the other repository).
- Follow the structure of the surrounding code, but do not copy a pattern that breaks an instruction
  just because existing code uses it. Verify review and agent suggestions against the code before
  applying them.
- Verify with the narrowest relevant command (`make unittests tests=<dotted.test.module>`,
  `make linttest`). Report what you ran, the result, and what you could not run.

### Reviewing
- Review criteria, severity levels (High, Medium, Low) and evidence rules are in `REVIEW.md`. They
  apply to GitHub pull request review, the CI review job and `/review-code-compliance`. The review
  jobs add the `zae-code-review` skill (graphify, then `git grep`) from swo-zyncc-copilot_skills.
- Report only findings backed by the diff or the code it touches, citing the rule and the impact.
  When an instruction contradicts the code, report the instruction as the defect and follow the code.
- Instruction maintenance: `.github/instructions/instruction-maintenance.instructions.md`.
<!-- zae-core:end -->

## zae-tasks

Each top-level directory is a pipeline stage or shared library; most have a `README.md`.

| Directory | Purpose | Guidance |
| --- | --- | --- |
| `init/`, `prepare_runset/` | Start a run; extract received data into the input directory | README |
| `discovery/` | Find input files, group them into `EvidenceSet` / `EvidenceFile` records | `.github/instructions/discovery.instructions.md` |
| `raw_data_loading/` | Parse evidence files into source models, as-is | `.github/instructions/raw_data_loading.instructions.md` |
| `transformations/` | Normalize source models into infrastructure / tangible models | `.github/instructions/transformations.instructions.md` |
| `consolidation/` | Merge records that prove the same object | `.github/instructions/consolidation.instructions.md` |
| `identification/` | Recognize `SoftwareProduct` records and link them to machines and individuals | `.github/instructions/identification.instructions.md` |
| `augmentation/` | Enrich consolidated models | `.github/instructions/augmentation.instructions.md` |
| `licensing/` | Licence metrics and quantities | `.github/instructions/licensing.instructions.md` |
| `done/` | Completion and final reports | `done/README.md` |
| `inventory/` | Reference enums of normalized products, licences, CPUs, … used by catalogs | `inventory/README.md` |
| `shared/` | Graph-path registries, report formulas | `.github/instructions/shared.instructions.md` |
| `tests/` | Tests mirroring the stage tree | `.github/instructions/tests.instructions.md` |

Step-by-step guides for adding sources, transformations, recognition rules and licences are in
`.github/instructions/*.authoring.instructions.md` (loaded on demand).

### Task modules
```python
# %%
from taskrunner.util import load_state

INPUT = ['upstream_key']
OUTPUT = ['downstream_key']


# %%
def run(upstream_value):
    return {'downstream_key': result}


# %%
if __name__ == '__main__':
    run(*load_state(INPUT))
```
- Task files are jupytext percent notebooks: keep the `# %%` cell markers.
- Each stage finishes with `<stage>/done.py` producing `<stage>_done`; later stages depend on that
  key, not on another stage's internals. A stage's `clear.py` removes what that stage and later
  stages stored, so a run can restart from any stage.
- Stages are catalog-driven: a new source or rule is a catalog entry, not new machinery. Keep catalog
  entries, field names and messages readable by analysts; prefer plain code over clever abstractions.
- Source data is often incomplete: handle missing and `None` values explicitly; never assume an
  optional field is present.
- Raise the stage's exceptions (`<stage>/exceptions.py`); each class has a `code` and an `impact`
  (`Impact.SUCCESS`, `WARNING`, `ERROR` from `taskrunner.task_utils.impacts`), never bare
  `Exception` or `ValueError`.
- Optional behaviour chosen by the analyst is a decision file: `decision_state('<name>')`
  (`taskrunner.task_utils.decision_state`) is true when the file exists in `settings.decision_path`.
- Keep provenance: records link back to the `EvidenceFile` they came from through relations.
- Use paths from `taskrunner.consts.settings`, never hard-coded paths.

### Data models
- Import as `from zae_data_models import <module>`. Source models (e.g. `fnms.InventoryDevice`) hold
  data as extracted; `infrastructure` and `tangible` models hold ZAE's normalized view.
- Overview of collections and relations: `.github/data-models.md` (read when needed). The installed
  `zae_data_models` source and `model_graph` (via `taskrunner.graphdb`) are authoritative.
- A new source typically needs: models in zae-data-models (release, then bump the pin in
  zae-taskrunner), then discovery, raw_data_loading and transformations entries here, then factories
  in zae-taskrunner `taskrunner/test/factories/`.
- Keep each model's fields in alphabetical order: zae-taskrunner `tests/test_models.py`
  (`test_model_fields_are_sorted`) fails on the pin bump otherwise, so verify before releasing
  zae-data-models.

### Commands
- `make unittests tests=tests.test_<stage>.test_<module>` — sets `DATABASE_NAME=testing` and puts
  `/taskrunner` on `PYTHONPATH`. Options: `skip_database=true`, `skip_regression=true`,
  `backend=package`.
- `make linttest` (ruff check, ruff format check, typos); `make lintfix` to fix.

### Conventions
- Python: ruff targets 3.12; CI and the container run 3.13. Single quotes, 120-character lines,
  absolute imports only.
- Reviewers are requested automatically per path from `.github/CONTENTOWNERS.json`.
