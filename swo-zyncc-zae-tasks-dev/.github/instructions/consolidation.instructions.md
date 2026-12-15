---
description: "Use when changing consolidation in consolidation/ — consolidation catalogs and section keys, ghostbusters, cardinality rules, the Consolidates relation, sanity checks, consolidation tasks."
applyTo: "consolidation/**"
---
# Consolidation — merging objects that represent the same thing

Consolidation copies every transformation object into a `Consolidated*` model, merges ghosts into
real objects (ghostbusting), then merges duplicates per catalog sections. Methods and
examples: `consolidation/README.md` and `consolidation/ghostbusters/README.md`.

## Rules

- Give every section a `'name'`. A section either consolidates (has `'model_class'`) or groups
  children under `'subsections'` — never both, never neither (`tests/test_consolidation/utils.py`).
- Set `'model_class'` to a `Consolidated*` model (`ConsolidatedMixin`); consolidation only works on
  the copies made by `prepare_consolidation`.
- Use one method per section; mixing keys of two methods fails the catalog test. Dispatch order in
  `process_consolidation` (`consolidation/utils.py`):
  1. origin–destination: `origin_source` (raw model or list) and `destination_source`, both
     required;
  2. `path_to_destination`: path from the origin object to a `model_class` object;
  3. similarity: `group_by_similar_fields` / `group_by_similar_related` with thresholds, and
     `min_similar_fields` ≥ 1 (default 2);
  4. group-by (default): `group_by_fields`, `group_by_related` (path → `{'_fields': [...], <filters>}`;
     `['_id']` groups on the identical related object), `group_by_evidence_set`,
     `group_by_collection_id`, `group_by_compatible_version` (requires `'version'` in
     `group_by_fields`).
- Filter methods 1–2 with `origin_filters` / `destination_filters`, methods 3–4 with `filters`.
- Build every path from `shared/consolidated_paths.py` (`paths.<Origin>.<member>`,
  `paths.related(...)`, `paths.GhostTo<Model>.*`, ghost helpers). The `path_creator(...)` examples in
  `consolidation/README.md` predate the registry; inline `path_creator` fails ruff `TID251`.
- Put a rule in the catalog that matches its scope (`tests/test_consolidation/test_catalogs.py`):
  - `consolidation/ghostbusters/<source>.py` — every leaf has `origin_filters` `{'_reliability': 0}`
    and `destination_filters` `{'_reliability__ne': 0}`; add the module's `CONSOLIDATIONS` to
    `consolidation/ghostbusters/__init__.py`.
  - `consolidation/catalogs/relatives.py` — objects proven by the same evidence set:
    `path_to_destination` must start with `Proves` (via raw data; one named exception) and group-by
    sections must set `'group_by_evidence_set': True`.
  - `consolidation/catalogs/abstract_machine.py` — only `ConsolidatedAbstractMachine`.
  - `consolidation/catalogs/abstract_machine.py` and `consolidation/catalogs/base.py` — no
    `origin_source`, no `path_to_destination` starting with `Proves`, no `group_by_evidence_set` key.
  - `consolidation/catalogs/cardinality.py` — add `(from_model, relation, to_model)` to
    `ONE_TO_MANY`, `MANY_TO_ONE` or `ONE_TO_ONE`; `get_catalog(ordinal)` generates the sections.
  - `consolidation/catalogs/individuals.py` — `CONSOLIDATIONS` run in `consolidate`;
    `MANUAL_CONSOLIDATIONS` (similarity) are only grouped by `group_individuals` for the individuals
    consolidation interface.
- Keep the catalog order in `consolidation/consolidate.py` deliberate: cardinality passes are
  interleaved because each pass enforces a rule only once.
- `copy.deepcopy` a catalog before `process_consolidation`: it writes `counts`, `impact`, `status`,
  `runtime` and `consolidated_groups` into the sections, and `get_group_by_related_fields` pops
  `_fields` (`consolidation/consolidation.py`).
- Use `nonconflicting_fields` / `nonconflicting_related_fields` to skip groups whose members (or
  related objects) disagree on, or have open conflicts in, those fields.
- Set `allow_conflicting_machine_types: True` only on purpose: by default a
  `ConsolidatedAbstractMachine` group with incompatible machine types (`COMPATIBLE_TYPES` in
  `identification/utils.py`) is skipped. Subsections inherit the parent value; ghostbusting and
  cardinality sections allow it.
- Add a sanity check as a function in `consolidation/sanity_checks.py` that returns the offending
  objects, register it in `run()`, and test it in `tests/test_consolidation/test_sanity_checks.py`.
- Leave `RECORD_TO_INSPECT = ''` in `consolidation/consolidation_log.py` (asserted by
  `tests/test_consolidation/test_consolidation_log.py`).

## Key modules

| Path | Role |
| --- | --- |
| `consolidation/clear.py` | Clears every model except discovery, raw data loading and transformation models |
| `consolidation/prepare_consolidation.py` | `create_consolidated()`: copy of each transformation object + `Consolidates` relation to the original, relations copied |
| `consolidation/ghostbusting.py` | Runs `consolidation/ghostbusters/` with `IgnoredMode.INCLUDE_ALL` |
| `consolidation/unbusted_ghosts.py` | `Impact.ERROR` for objects still at `_reliability` 0 |
| `consolidation/consolidate.py` | Ordered catalog list → `process_consolidation` |
| `consolidation/deduplicate_relations.py` | Deduplicates relations after merges |
| `consolidation/consolidation.py` | Method implementations, `consolidate_groups` |
| `consolidation/utils.py` | `process_consolidation`, `report_failure` |
| `consolidation/exceptions.py` | `ConsolidationError`, `SubsectionsError` |
| `consolidation/sanity_checks.py`, `consolidation/copy_features.py`, `consolidation/group_individuals.py`, `consolidation/reports/` | Run after `deduplicate_relations` |

Task chain: `clear` → `prepare_consolidation` → `ghostbusting` → `unbusted_ghosts` → `consolidate`
→ `deduplicate_relations` → `copy_features` → `done`.

## Gotchas

- A ghost is an object with `_reliability` 0: a transformation's placeholder for an object another
  transformation creates.
- Merging (`_consolidate` in `zae_data_models/base_models.py`): higher `_reliability` (or
  `_reliability_per_field`) wins per field; conflicting values at equal reliability are dropped and
  the field is listed in `_conflicts`. The originals stay reachable via `Consolidates`
  (`paths.TO_UNCONSOLIDATED`, `paths.consolidates_chain`).
- Overlapping groups are merged transitively, single-object groups are dropped; per group one
  object is kept, the others are deleted and their relations moved to it.
- `only_pairs`: origin–destination discards groups with several destinations per
  `_evidence_set_id` + `_reference_key`; group-by requires groups of exactly two.
- Only a `RuntimeError` in a section becomes `ConsolidationError` (section status `consolidation`,
  processing continues; the parent gets `subsections`). Every filter, field and related path is
  checked with `model_graph.verify_paths` against `model_class` first; a bad path raises
  `ValueError` and aborts the task.
- Subsections are processed without the caller's `ignored_mode` (`consolidation/utils.py`), so
  ghostbuster subsections (`consolidation/ghostbusters/oracle_db.py`) run with
  `IgnoredMode.EXCLUDE_IGNORED`.
- `CatalogsTest` skips `consolidation/catalogs/individuals.py`.
- Rerunning `consolidation/clear.py` deletes all identification and later data.

## Validate

- `make unittests tests=tests.test_consolidation.test_catalogs` — keys and placement (no DB).
- `make unittests tests=tests.test_consolidation.test_consolidation` — methods (ArangoDB).
- `make unittests tests=tests.test_consolidation.test_consolidation_scenarios` — ghostbusting +
  consolidate end to end (ArangoDB).
- Also: `tests.test_consolidation.test_sanity_checks`, `tests.test_consolidation.test_group_individuals`,
  `tests.test_consolidation.test_unbusted_ghosts`, `tests.test_consolidation.test_consolidation_log`;
  new paths: `tests.test_shared.test_paths`.
- `make linttest`.
