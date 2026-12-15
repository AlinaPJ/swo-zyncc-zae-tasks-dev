---
description: "Use when changing evidence file discovery in discovery/ — catalog entries, grouper functions, regex file identification, evidence sets, quality levels, metadata.yml."
applyTo: "discovery/**"
---
# Discovery — evidence file identification and grouping

Discovery walks `settings.input_path`, identifies each file against `EVIDENCE_SETS_CATALOG`
(`EvidenceFile`), groups identified files into `EvidenceSet` records and resolves duplicates. It
reads no file content except `startswith` checks and `txt` statistics. Stage overview:
`discovery/README.md`. Step-by-step guide for a new source: `.github/instructions/discovery.authoring.instructions.md`.

## Rules

- Register every evidence type in `EVIDENCE_SETS_CATALOG` in `discovery/catalog.py`: key = evidence
  set type, value = dict with required `grouper` and `evidence_files`. Optional set keys: `quality`
  (`Quality`), `allowed_subsets` (list). Per evidence file: required `format` and `regex`, optional
  `required` (bool) and `startswith` (list). `tests/test_discovery/test_catalog.py` rejects any
  other key or value type.
- For every `(evidence_set_type, evidence_file_type)` provide
  `raw_data_loading/<evidence_set_type>/<evidence_file_type>/catalog.py` defining `SECTIONS`. The
  catalog test imports it, and `raw_data_loading/utils.py` loads files through it.
- Add at least one `(set_type, file_type, prefix, filename)` tuple per new evidence file type to
  `test_identify_file` in `tests/test_discovery/test_evidence_files.py`; the test fails when a
  catalog combination is not covered.
- Use `IgnorecaseLazyRegex` (`zae-taskrunner: taskrunner/task_utils/utils.py`) for every `regex`.
  It compiles lazily with `re.IGNORECASE`; the catalog test asserts the type, so plain strings and
  `re.compile` fail.
- Write each regex to match the whole file name, not the path: `identify_file` in
  `discovery/evidence_files.py` calls `regex.fullmatch(file_path.name)`.
- Keep regexes specific. The first match in catalog order (set type, then file type) wins and
  overlapping patterns raise no error (open TODO in `identify_file`). Check a new regex against
  existing entries.
- Add `(?P<prefix>…)` when several instances of one source can share a directory. The captured
  prefix is stored on `EvidenceFile.prefix`, is part of the grouping key and becomes
  `EvidenceSet.name` (otherwise the grouped path's name is used).
- Set `format` to the parser, not the file extension: one of `csv`, `xlsx`, `txt`, `xml`
  (`process_evidence_files` in `raw_data_loading/utils.py`). Some `.csv` files use `txt`
  (e.g. `ebs`).
- Mark files that a source does not always produce `'required': False`. A missing required file
  makes the evidence set invalid with `Impact.ERROR` (`raw_data_loading/validate_evidence_sets.py`).
  Omit the key for required files — never write `'required': True`, because
  `raw_data_loading/reports/tdv.py` treats "key absent" as mandatory.
- Use `startswith` only to disambiguate files whose names collide; it opens the file and compares
  the first characters with each listed string.
- Pick a grouper from `discovery/grouper.py`. Add a new one there only if none fits; it receives an
  `EvidenceFile` and returns a `Path`. Files with equal `(grouper(file), evidence_set_type, prefix)`
  form one `EvidenceSet` (`evidence_set_group_key` in `discovery/evidence_sets.py`).
- Do not decide `quality` yourself: it depends on how the data was collected. Leave
  `# 'quality': Quality.<A|B|C>,` as a placeholder for the developer and do not infer it from the
  source name.

## Key modules

| Path | Role |
| --- | --- |
| `discovery/catalog.py` | `EVIDENCE_SETS_CATALOG`; the usual file to edit for a new source |
| `discovery/grouper.py` | `file_is_evidence_set`, `parent_directory`, `rvtools_grouper`, `lansweeper_grouper`, `mwcollection_grouper`, `microsoft_parent_directory` |
| `discovery/quality.py` | `Quality` StrEnum: A transparent collection, B automated black box, C customer declaration |
| `discovery/clear.py` → `discovery/unload_evidence_sets.py` | Clear all model tables (and update collection schemas); remove sets marked `_to_be_removed` with their files and raw data |
| `discovery/evidence_files.py` | Walk input, identify files, store `EvidenceFile`; outputs `floating_files`, `empty_directories` |
| `discovery/evidence_sets.py` | Group files, read `metadata.yml`, store `EvidenceSet` + `Contains` relations |
| `discovery/duplicate_sets.py` | Detect sets with equal `(type, collection_id, name)` and pick one |
| `discovery/skip_hardware_evidence.py` | Mark hardware evidence as loaded when a `provided`/`hardware_infrastructure` file exists |
| `discovery/reports/received_data_overview.py` | Received data overview report |
| `zae_data_models/files.py` | `EvidenceFile`, `EvidenceSet` models |

Task chain: `clear` → `unload_evidence_sets` → `evidence_files` → `evidence_sets` →
`duplicate_sets` → `skip_hardware_evidence` → `done` (`discovery_done`, consumed by raw data loading).

## Gotchas

- `metadata.yml` is mandatory for every evidence set: one in the set's directory or any parent up
  to the input root, else `FileNotFoundError`. The closest file wins per key. Nested keys are
  flattened to `<key>_<subkey>` and values stringified. `collection_method`, `data_handler`,
  `received_date`, `received_filename`, `received_from` and `received_method` must resolve
  (`KeyError` otherwise); `business_unit`, `collection_id`, `collection_name`,
  `collection_version` are optional (`get_metadata` in `discovery/evidence_sets.py`). This is runset
  preparation, not a catalog concern.
- Never identified: `metadata.yml`, `.DS_Store`, names starting with `.` or `~`, anything in
  directories named `ignored_files`, `project_ignored_files` or `debug_Collection*`, and
  `Registry.xml` (FNMS GLAS output that would otherwise match middleware).
- File or directory names that are not UTF-8 encodable abort `find_files` with a `ValueError` that
  lists the paths to rename.
- Statistics (`line_count`, `size`, `md5`, `sha1`) are computed only for `format: 'txt'`
  (`store_evidence_file`); `format` itself is not stored on `EvidenceFile`.
- On rerun, `evidence_files` skips paths already in the database and raises `FileNotFoundError` if
  a stored evidence file no longer exists on disk.
- Duplicate sets: the newest `received_date` wins; otherwise sets with identical file names and
  sizes pick the lowest path; otherwise all are loaded and the task reports `Impact.ERROR`. Files of
  non-chosen sets are marked `_loaded`. The prefix (via `name`) is part of the duplicate key.
- `mwcollection_grouper` raises `ValueError` and `microsoft_parent_directory` raises
  `ProcessingError` (`discovery/exceptions.py`) when the layout does not match.
- `allowed_subsets` (only used by `middleware`) is type-checked by the catalog test but not read by
  any discovery code; nesting is not enforced.

## Validate

- `make unittests tests=tests.test_discovery.test_catalog` — catalog keys, types and raw data
  loading catalog imports.
- `make unittests tests=tests.test_discovery.test_evidence_files` — regex coverage (needs ArangoDB
  for `EvidenceFilesDatabaseTest`).
- Grouper or metadata changes: `make unittests tests=tests.test_discovery.test_grouper` and
  `make unittests tests=tests.test_discovery.test_evidence_sets` (ArangoDB).
- `make linttest`.
