---
description: "Use when defining or reusing graph-traversal paths — shared/consolidated_paths.py and shared/raw_paths.py registries, path_creator rule, origin-enum naming, TID251 enforcement and ratchet."
applyTo: "shared/**"
---
# Shared — path registries and report formulas

Graph-traversal paths (`path_creator(...)`) are defined in exactly two modules,
`shared/consolidated_paths.py` and `shared/raw_paths.py`. Everywhere else — catalogs, reports,
loaders, validators, tests, ad-hoc scripts — import a registry member or helper. Overview:
`shared/README.md`.

## Rules

- Pick the registry by stage. `shared/consolidated_paths.py`: paths traversed after
  consolidation (consolidation, identification, augmentation, licensing, reporting).
  `shared/raw_paths.py`: paths traversed before consolidation (discovery, raw_data_loading,
  transformations, source-specific loaders/validators). Do not put a path in the other registry.
- Import as `from shared import consolidated_paths as paths` or `from shared import raw_paths as paths`,
  then use members such as `paths.ConsolidatedAbstractMachine.to_software_component` or `paths.TO_TAG`.
- Never call or import `path_creator` outside the two registries. Do not add TID251 ignores for
  other production files.
- Search before adding a path; reuse an existing StrEnum member or module-level constant. Do not
  add a second name for an existing path string — alias it at the call site
  (`path_to_tag = paths.TO_TAG`).
- Add a new path as a member of the StrEnum named after the **origin** model of the traversal (where
  the path starts, not where it ends). Use a module-level `TO_*` constant only when the origin is
  generic.
- Use a helper only when an argument (model class, field, relation, direction) is known only at
  runtime. Callers must never wrap `path_creator` themselves; add a helper to the registry instead.
- Paths that start with `EACH` need a dedicated StrEnum member: `compose_field` only appends fields
  and operators, it cannot prefix `EACH`.
- Add every new `raw_paths` StrEnum to `RAW_PATH_ORIGINS` in `tests/test_shared/test_paths.py` with
  the model the path actually starts from (a dict per member when members start from different
  models).
- Name members in lowercase `snake_case` built from the model and relation class names, splitting
  PascalCase words: `PhysicalMachine` → `physical_machine`, `BelongsTo` → `belongs_to`
  (`to_physical_machine_via_vmware`, not `to_physicalmachine_via_vmware`;
  `to_software_products_via_belongs_to`). Keep acronyms used as one token by the model as one
  lowercase token (`ldom`). Check ambiguous names in `zae_data_models` instead of guessing.
- Module-level path constants use `SCREAMING_SNAKE_CASE` (`TO_RAW_DATA`, `TO_TAG`).
- A rename changes only the identifier: keep the traversal, relation directions, target models and
  filters, and update all references in the same change.

## Key modules

| Path | Role |
| --- | --- |
| `shared/consolidated_paths.py` | Post-consolidation StrEnums (incl. `GhostTo<Model>` ghostbuster paths) and helpers |
| `shared/raw_paths.py` | Pre-consolidation StrEnums and helpers |
| `shared/report_formulas.py` | `Formula` StrEnum of Excel formulas for `ReportField`; only `{start_row}`, `{end_row}`, `{start}`, `{end}` placeholders (tested) |
| `shared/business_units.py` | `get_business_unit_values` / `join_business_units`: combine `business_unit` tags into sorted `A, B` text for reports (provided tags win) |
| `tests/test_shared/test_path_centralization.py` | Ratchet on `path_creator(...)` calls outside the registries |
| `tests/test_shared/test_paths.py` | `model_graph.verify_paths` over registry members; smoke tests for helpers |

Helpers (`paths` = `shared/consolidated_paths.py` unless prefixed with `raw_paths.`):

| Helper | When |
| --- | --- |
| `compose_field(path, field)` / `compose_field(path, field, operator)` | Append a field, optionally with a lookup operator (`like`, `in`, `ne`, …); exists in both registries |
| `related(relation, direction, model)` | Three-part path whose relation/direction/model vary at runtime |
| `consolidates_chain(consolidated_model, raw_model)` | Consolidated model → raw source via `Consolidates` |
| `ghost_joined_to_abstract_machine(source, direction, joined_model)` / `ghost_proves_from_source(source, target)` | Ghostbuster paths with runtime source/target |
| `raw_proves_from(model_class)` | Consolidated model back to raw records of a runtime class |
| `is_allocated_to(target)` | `IsAllocatedTo TO target` |
| `virtualconfig_via_vmhost_from(origin_source)` | VirtualConfiguration via `vmw_pcli.Vmhost` |
| `raw_paths.evidence_set_to_model(model_class)` | EvidenceSet → raw records of a runtime class |
| `raw_paths.found_in_from(model)` | EvidenceFile → raw records of a runtime class |
| `raw_paths.proves_from(model_class)` | Transformed model back to raw records of a runtime class |

## Gotchas

- Enforcement: (1) the ratchet fails when a file outside the registries gains `path_creator(...)`
  calls; `BASELINE` is empty. If you remove inline calls from a baselined file, lower its
  `BASELINE` entry as the test instructs. (2) Ruff `TID251` bans `zae_data_models.utils.path_creator`
  except in the two registries (`pyproject.toml`). (3) `tests/test_shared/test_paths.py` runs
  `model_graph.verify_paths(..., allow_field=True)` on every `raw_paths` StrEnum and on the
  `ConsolidatedAbstractMachine`, `AbstractMachine`, `ConsolidatedPhysicalMachine` and
  `PhysicalMachine` consolidated enums. If a test fails because of an inline path, move it into the
  matching registry in the same change.
- There is no `eq` lookup operator. For equality append only the field
  (`paths.compose_field(path, 'name'): 'bashir'`); for membership use `in` with a tuple, also for a
  single value (`paths.compose_field(path, 'edition', 'in'): ('express',)`). An unknown operator
  such as `'eq'` is parsed as a field name and filtering raises
  `ValueError: A field must be preceded by a model` (`zae-taskrunner: taskrunner/database/model_graph.py`;
  supported operators in `zae-taskrunner: taskrunner/database/templates/macros/operator.aql`).
- `path_creator` (`zae_data_models/utils.py`) only joins table names with `__`; it validates
  nothing. Invalid paths surface when the database layer or `tests/test_shared/test_paths.py`
  calls `verify_paths`.

## Validate

- `make unittests tests=tests.test_shared.test_path_centralization`
- `make unittests tests=tests.test_shared.test_paths`
- `make unittests tests=tests.test_shared.test_report_formulas` (after changing `shared/report_formulas.py`)
- `make unittests tests=tests.test_shared.test_business_units` (after changing `shared/business_units.py`)
- `make linttest` (TID251)
