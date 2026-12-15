---
description: "Use when adding or changing transformations in transformations/ — catalog pattern, filters, validators, transformers, loaders, lookup tables."
applyTo: "transformations/**"
---
# Transformations — catalogs, validators, transformers, loaders, lookup tables

Converts raw source models into `infrastructure` / `tangible` models. Each source has a catalog
(`transformations/<source>/catalog.py`) processed by `process_raw_data` in `transformations/utils.py`.
Background: `transformations/README.md`, `transformations/lookup_tables/README.md`. Step-by-step guide:
`.github/instructions/transformations.authoring.instructions.md`.

## Rules

### Catalog sections
- Use only the section keys `name`, `model_class` or `code` (never both), `filters` (only with
  `model_class`), `validators`, `transformers`, `loader` (required). `CatalogTestMixin`
  (`tests/test_transformations/utils.py`) enforces this; `comments` is allowed only where the test
  passes `description=True` (`transformations/provided/hardware_infrastructure/catalog.py`).
- Transform only models of the source's own data-model module; the catalog test checks the
  `model_class` table prefix against the test class name.
- Keep sections independent: order must not change the outcome. Never rely on another section's
  output; create implied objects as ghosts (`froms` / `tos`).
- `filters` go straight to `db.filter` (`__ne`, `__like`, `__notin`, …). When two sections read the
  same model, make their filters mutually exclusive (`field: None` vs `field__ne: None`) or rows are
  transformed twice.
- XML sections use `code` (an XPath code from raw data loading) and live in
  `transformations/xml_files/catalog.py`; their validator/transformer keys are XPaths relative to the
  matched element, e.g. `'./wl_dom:name/text()'`.
- Give each section `transformers` for every field the loader needs; without them `merged_data` is empty.

### Task module and metadata
- `transformations/<source>/<source>.py`: `INPUT = ['transformations_cleared']`,
  `results = process_raw_data(copy.deepcopy(TRANSFORMATIONS))`, `report_failure(results)`, return
  the results under the metadata key. Always deep-copy: `process_raw_data` mutates sections.
- Add the metadata key to `INPUT` in `transformations/combine_metadata.py` (alphabetical). Nothing
  tests this; a missing key silently drops the source's metadata. Do not wire sources into
  `transformations/done.py` (it depends on `add_business_unit_tags`).

### Validators
- Signature `(value, raw_data_model, **kwargs)`; pass extra arguments with `functools.partial`.
  Calling a parametrised validator in the catalog (`is_integer(allow_none=True)`) is a bug.
- Key = raw model field (read with `getattr`) or XPath. For a record-level or cross-row check, key it
  on `_id`.
- Outcomes: return `None` (valid); return a set/list of messages (record kept, section
  `Impact.WARNING`); raise `ValidationError` (record skipped, section `Impact.ERROR`); raise
  `IgnoranceError` (record skipped quietly, counted). Every other exception aborts the whole section
  as `unhandled_error`, so convert parse errors to `ValidationError`.
- Reuse `transformations/base_validators.py` first. `allow_none` defaults to `False`; set it only for
  genuinely optional fields.
- Pass `table_name` to every lookup validator so messages name the table.
- Soft validators (`is_in_lookup_table_soft`, `is_in_lookup_or_partial_soft`,
  `is_in_lookup_table_tuple_soft`, `is_reconstructable_ip_address_soft`,
  `is_ipaddress(attempt_reconstruction=True)`) report instead of raising: use them when an unknown
  value should alert the analyst without dropping the record. Then use `lookup_or_empty` /
  `lookup_tuple_or_empty` or handle the miss in the loader, never `lookup`.

### Transformers
- Signature `(value, raw_data_model, **kwargs)` returning a dict merged into `merged_data`. Give
  `field_name` via `partial` for `noop`, `make_lowercase`, `make_integer`, …:
  `partial(base_transformers.make_lowercase, field_name='name')`.
- Pair every `lookup` / `lookup_tuple` / `lookup_regex` transformer with the matching
  `is_in_lookup_table*` validator on the same key: an unknown key raises `KeyError`, which aborts the
  section. Raise `TransformerError` for expected failures.
- Handle `None` in custom transformers when the validator allows it, and pass `allow_none=True` to
  base transformers in that case.
- Lookup transformers return the table value itself (no `field_name`) with `_references` removed.
- When several transformers produce the same field, `merged_data` keeps the last one; read
  `data_by_field[<key>]` in a custom loader instead (`transformations/ebs/loaders.py`).

### Loaders
- Signature `(merged_data, data_by_field, raw_data_model, db_handler=db)`; `process_raw_data` passes
  a batch as `db_handler=`. Save only through `db_handler`.
- Prefer `partial(base_loaders.store_transformed_data, model_class=..., froms=[(Model, Relation)],
  tos=[(Relation, Model)])`. Note the reversed tuple order. Each entry creates a ghost
  (`_reliability=0`, no fields) related to the stored model.
- In custom loaders store every record with `base_loaders.store_transformed_model(model,
  raw_data_model, db_handler=db_handler)` (sets `_reliability` from `__reliability__` when unset and
  adds the `Proves` relation) and relate with `base_loaders.save_relation_if_models_exist`.
- Store software with `'_'` sub-components through `base_loaders.store_software_and_related`.
- Raise `LoaderError` or `IgnoranceError` (`transformations/exceptions.py`) for expected failures.

### Lookup tables
- Lookup tables map raw values to normalised transformation output; software maps to
  `SoftwareComponent` (`zae_data_models/infrastructure.py`: detected software), never to
  `SoftwareProduct` (`zae_data_models/products.py`: recognized licensable product, output of
  identification).
- Reuse the shared tables `transformations/lookup_tables/installed_software_components.py`,
  `transformations/lookup_tables/operating_system.py` and `transformations/lookup_tables/cpu.py`
  before creating a source-specific one. Create `transformations/lookup_tables/<source>/` only when
  the key structure differs or the source is less reliable.
- For lower-reliability sources extend a shared table instead of editing it: define `_<TABLE>` and
  `<TABLE> = {**_<TABLE>, **<shared>.<TABLE>}` (`transformations/lookup_tables/generic/`,
  `transformations/lookup_tables/manual/`). Tests reject keys already in the extended table.
- Look products up on several fields with tuple keys: `is_in_lookup_table_tuple` / `lookup_tuple`
  with `fields=('publisher', 'name')`. All keys in a table have the same length; `ANY_VALUE`
  wildcards are allowed in keys only.
- Keys are `make_lookup_key` output (lowercase, stripped) and sorted; string values are stripped;
  `_references` is a list of `Bib`.
- Map known-but-irrelevant keys to `IGNORED` (validators raise `IgnoranceError`). Use `VALID` only
  in tables whose validators, transformers and loaders already handle it.
- Register every new table in its list in `transformations/lookup_tables/__init__.py`
  (`LOOKUP_TABLES`, `LOOKUP_TABLES_TUPLES`, `LOOKUP_TABLES_PARTIAL`, `LOOKUP_TABLES_GENERIC`, …):
  unregistered tables are not tested or searchable.

## Key modules
- `transformations/utils.py` — `process_raw_data`, `report_failure`, `get_from_same_evidence_set`,
  sentinels `ANY_VALUE`, `IGNORED`, `VALID`.
- `transformations/base_validators.py`, `transformations/base_transformers.py`,
  `transformations/base_loaders.py` — reusable building blocks.
- `transformations/exceptions.py` — `ValidationError`, `IgnoranceError`, `TransformerError`,
  `LoaderError` (impact `ERROR`), `RawDataNotFoundError` (impact `SUCCESS`).
- `transformations/combine_metadata.py` — collects all `*_metadata` keys into `transformation_metadata`.
- Children: `.github/instructions/transformations/oracle_db.instructions.md`,
  `.github/instructions/transformations/lookup_tables/fmw.instructions.md`.

## Gotchas
- A section without matching raw data gets status `raw_data_not_found` with `Impact.SUCCESS`.
- `is_in_lookup_table_regex` and `is_in_lookup_or_partial` return a message on a regex match, so
  regex matches always show as section warnings.
- When a provided hardware infrastructure report is loaded, `store_transformed_model` silently skips
  hardware models and OS components from other sources (`check_should_skip_model`).
- `get_from_same_evidence_set` is cached: filter values must be hashable.
- Metadata keys are not always `<source>_metadata`: `transformations/transactions/transactions.py`
  outputs `entitlements_metadata`.
- `license_hierarchy.py` under `transformations/lookup_tables/ebs/` and
  `transformations/lookup_tables/sap/` is read by `licensing/utils.py`, not by transformations.

## Validate
- `make unittests tests=tests.test_transformations.test_<source>.test_catalog`
- `make unittests tests=tests.test_transformations.test_lookup_tables` after lookup-table changes.
- `make unittests tests=tests.test_transformations.test_base_validators` (likewise
  `test_base_transformers`, `test_base_loaders`, `test_utils`) after base-module changes.
- `make unittests tests=tests.test_tasks` after INPUT/OUTPUT changes; `make linttest`.
- Tests using `ArangoZaeTestCase` need ArangoDB; `skip_database=true` skips them.
