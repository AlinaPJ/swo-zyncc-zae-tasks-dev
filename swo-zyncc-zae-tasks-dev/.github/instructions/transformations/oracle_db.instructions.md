---
description: "Use when changing Oracle DB transformations in transformations/oracle_db/ — multi-path version handling, mutually exclusive filters, cross-row validators."
applyTo: "transformations/oracle_db/**"
---
# Oracle DB transformations — version paths, exclusive filters, cross-row validators

Transforms `oracle_db.*` raw models (Oracle database collections) into `infrastructure` models. Only
what is specific to `transformations/oracle_db/` is here; the catalog pattern is in
`.github/instructions/transformations.instructions.md` (guide:
`.github/instructions/transformations.authoring.instructions.md`).

## Rules

### Two catalogs
- `transformations/oracle_db/catalog.py` defines `TRANSFORMATIONS` (task
  `transformations/oracle_db/oracle_db.py`, key `oracle_db_metadata`) and `FEATURES_TRANSFORMATIONS`
  (task `transformations/oracle_db/oracle_db_features.py`, key `oracle_db_features_metadata`).
- Put feature-usage sections (`DbaFeatureUsageStatistics`, `VOption`, `DbaTables`, `DbaUsers`,
  `GvParameter`, …) in `FEATURES_TRANSFORMATIONS`. That list runs only when the decision
  `transformations_features` is active; otherwise the task reports `Impact.ERROR` and transforms
  nothing. The Active Data Guard sections are an exception and live in `TRANSFORMATIONS`.

### Mutually exclusive filter paths
- When several sections read the same model and differ only in which fields are filled, give them
  complementary filters so each row matches exactly one section. Never add a `field__ne: None`
  section without the matching `field: None` section: overlapping sections create duplicate records.
- `VVersion`: `'banner__ne': None, 'banner_full': None` (from `banner`) vs `'banner_full__ne': None`
  (from `banner_full`, which carries the patch version and is more accurate).
- `GvInstance`: `'version_full__ne': None` / `'version_full': None, 'version__ne': None` /
  `'version_full': None, 'version': None`.

  ```python
  # RIGHT: exactly one of these matches a row
  {'name': 'Database (SoftwareComponent) from VVersion.BANNER', 'filters': {'banner__ne': None, 'banner_full': None}, ...},
  {'name': 'Database (SoftwareComponent) from VVersion.BANNER_FULL', 'filters': {'banner_full__ne': None}, ...},
  ```

### Cross-row validators and `_reference_key`
- `_reference_key` groups the rows of one logical database instance within an evidence set (e.g.
  all `V$VERSION` rows of one instance). Filters only see the current row; when the decision
  depends on sibling rows, write a validator keyed on `_id` that looks them up.
- Look up siblings with `get_from_same_evidence_set(raw_data_model, oracle_db.<Model>, **filters)`
  (`transformations/utils.py`); it scopes to `_evidence_set_id` and `_reference_key`. A direct
  `db.filter(oracle_db.<Model>, _evidence_set_id=raw_data_model._evidence_set_id,
  _reference_key=raw_data_model._reference_key)` is equivalent (`check_host_name` uses it).
- Always scope sibling queries to `_evidence_set_id`, and to `_reference_key` when the check is per
  instance; an unscoped query reads every evidence set.
- Raise `IgnoranceError` when a more specific sibling row will produce the record, `ValidationError`
  when the siblings contradict each other.
- Apply evidence-set-specific logic only after reading the `files.EvidenceSet` with
  `_id=raw_data_model._evidence_set_id` and checking its `type` (e.g. `'oracle_lms'`).

### Custom loaders
Use `base_loaders.store_transformed_data` unless one of these applies; then write a loader in
`transformations/oracle_db/loaders.py` and reference it directly (`partial` only for static
arguments):

| Situation | Example |
| --- | --- |
| One row creates different models depending on a lookup | `store_features_based_on_dba_tables`, `store_features_or_components_from_dba_users` |
| Fields cannot be derived from the row by transformers | `store_database_feature_usage`: `used = num_rows > 0`, `last_observation_date` only when used |
| Several related models or relations that `froms` / `tos` cannot express | `rac_instances`, `store_database_from_dba_pdbs` |

- Loaders that read `model_class` from a lookup value must raise `LoaderError` for any other class.
- `base_loaders.get_script_execution_date(raw_data_model)` (used for `last_observation_date`) raises
  `LoaderError` when no `generic.ProcessedMetadata` with a date exists for the evidence set and
  reference key.

### Banner strings in `transformations/lookup_tables/database.py`
- When adding a patched edition/version to `SOFTWARE_COMPONENTS`, add both forms of the two-line
  banner: `'... - production version 19.3.0.0.0'` (the newline normalised to a space by
  `make_lookup_key`) and `'... - production[lf]version 19.3.0.0.0'`, so the lookup works whichever
  form the source delivers. The plain banner (`'... - production'`) is a separate key.

## Key modules

| Raw model | Result | Notes |
| --- | --- | --- |
| `VInstance` | `AbstractMachine`, `DbInstance` | host via `process_host_name`; `SoftwareComponent -[Has]→ DbInstance` ghost |
| `VVersion` (`banner like 'TNS for%'`) | OS `SoftwareComponent` | `lookup_tables.operating_system.VERSIONS` |
| `VVersion` (banner / banner_full) | DB `SoftwareComponent` | `lookup_tables.database.SOFTWARE_COMPONENTS`, `-[IsOn]→ AbstractMachine` |
| `VDatabase` | `Database` | `-[IsConnected]→ DbInstance` ghost |
| `SysContext`, `VContainers`, `DbaPdbs` | `Database` | CDB/PDB hierarchy (`Contains`) and non-CDB databases |
| `GvInstance` | `DbInstance` | RAC; `rac_instances`, `gv_instance_information` |
| `MgmtTargets`, `MgmtTarget`, `MgmtLicenseDefinitions` | `SoftwareComponent`, `AbstractMachine`, `DbInstance`, `OemFeature` | Enterprise Manager |
| `DbaFeatureUsageStatistics`, `VOption`, `GvParameter` | `DbFeature` | `-[BelongsTo]→ Database` ghost |
| `DbaTables` | `DbFeature` or `SoftwareComponent` | multitenant from `DBA_PDBS` row count; others via `lookup_tables.database.DBA_TABLES_TABLE_NAME` |
| `DbaUsers` | `DbFeature` or `SoftwareComponent` | via `lookup_tables.users.USERS` |

- `transformations/oracle_db/validators.py` — `check_host_name`,
  `oracle_glas_no_banner_full_entry_same_reference_key`, `check_for_non_cdb_mode`, …
- `transformations/oracle_db/loaders.py` — custom loaders above.

## Gotchas
- A patched instance can deliver the plain banner and `banner_full` on separate `VVersion` rows, so
  the filters alone do not prevent duplicates: for `oracle_lms` evidence sets
  `oracle_glas_no_banner_full_entry_same_reference_key` ignores the plain row when a sibling row has
  `banner_full`. Its ignore message ("There is no enable_pluggable_database found.") is misleading.
- `check_host_name` fails unless a `VInstance` and at least one `GvInstance` with a matching host
  exist for the same `_evidence_set_id` and `_reference_key`.
- `this_objects_values_are_only_combination_in_evidence_set` (keyed on `dbid`, `instance_name`, …)
  rejects evidence sets with more than one value combination, preventing ambiguous records.
- Some filters use graph paths from `shared/raw_paths.py` (`raw_paths.OracleDbSiblingLookup`) as keys.

## Validate
- `make unittests tests=tests.test_transformations.test_oracle_db.test_catalog` (both lists).
- `make unittests tests=tests.test_transformations.test_oracle_db.test_validators` and
  `tests.test_transformations.test_oracle_db.test_loaders` (need ArangoDB).
- `make unittests tests=tests.test_transformations.test_lookup_tables` after lookup-table changes;
  `make linttest`.
