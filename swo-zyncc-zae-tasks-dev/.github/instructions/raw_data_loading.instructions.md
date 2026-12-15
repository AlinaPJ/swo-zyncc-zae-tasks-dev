---
description: "Use when adding or changing raw data loading in raw_data_loading/ — catalog SECTIONS/MAPPINGS, processors, CSV/Excel/TXT/XML file format patterns."
applyTo: "raw_data_loading/**"
---
# Raw data loading — catalogs, processors and file formats

Parses each discovered evidence file into source (raw data) models, driven by a `SECTIONS` catalog
per evidence file type. Format reference: `raw_data_loading/README.md`. Walkthrough, worked examples
and templates: `.github/instructions/raw_data_loading.authoring.instructions.md`.

## Rules

- Put the catalog in `raw_data_loading/<evidence_set_type>/<evidence_file_type>/catalog.py` as a list
  named `SECTIONS`. Both directory names must equal the keys in `EVIDENCE_SETS_CATALOG`
  (`discovery/catalog.py`): `utils.get_raw_data_loading_catalog` imports by that path, and the
  entry's `format` (`csv`, `txt`, `xlsx`, `xml`) selects the parser.
- Task module: `INPUT = ['discovery_done']`; `run()` returns the result of
  `process_evidence_files('<evidence_set_type>', '<evidence_file_type>')` under one `..._metadata` key.
- Add every new `..._metadata` key to `INPUT` in `raw_data_loading/combine_metadata.py`. Otherwise
  its evidence files are never marked `_loaded` or validated, and later tasks do not wait for it.
- Load each evidence file type in exactly one task: `combine_metadata` raises `ProcessingError` when
  an evidence file appears in two outputs.
- Extract data as-is: no interpretation, derived values, type conversion or merging of fields — that
  is `transformations/` work. Exception (XML): a section with `code` stores only an `XpathMatched`
  record (xpath, code, file path); the transformation with the same `code` in
  `transformations/xml_files/catalog.py` re-runs the XPath and parses the elements.
- Save raw models only with `base_processors.save_raw_model(raw_model, evidence_file, batch_db)`: it
  sets `_evidence_set_id` / `_collection_id` and saves the `FoundIn` relation to the evidence file.
  Save any extra relations after it (e.g. `raw_data_loading/provided/tdv/processors.py`).
- Save rows inside `with db.create_batch() as batch_db:` and pass `batch_db`; per-record saves are
  far slower on large files.
- Processors receive exactly `(data, evidence_file)`. Bind everything else (`model_class`, `mapping`,
  …) with `functools.partial` in the catalog; `CatalogTestMixin` checks the signature binds.
- For data you cannot process, raise a `ProcessingError` subclass from `raw_data_loading/exceptions.py`:
  the section records its `code`, `impact` and message and the other sections still run. Any other
  exception marks the section `unhandled_error`.
- Use only the catalog keys `CatalogTestMixin` accepts for the format (`valid_keys_per_format` in
  `tests/test_raw_data_loading/utils.py`). When adding a key, register it there in the same change;
  for a callable also add a signature check like the `processor` one.
- Give every section a `name` (shown in reports). Use `valid_if` (default `validators.valid`; also
  `all`, `any`, `validators.only_one`) only on sections with `matchers`. Do not repeat
  `report_upto_here` below a section that sets it; child `versions` must be a subset of the parent's.

### CSV and XLSX columns
- When onboarding a new source, store every column it provides, even if no later stage uses it yet:
  add the fields to the source model in zae-data-models and map them. Put a column in
  `ignored_columns` only with a reason stated in the pull request.
- `mapping` maps source column → model field. List every known but unused source column in
  `ignored_columns` (pre-mapping names). Unknown columns raise `MappingKeyNotFoundError` on the
  section (data is still processed) so new columns surface to the analyst — never silence them.
- `header` lists mandatory columns by their mapped names (compared case-insensitively); a missing one
  raises `MandatoryColumnsMissingError` and the section is skipped. Mapped columns are not mandatory.
- Alternative spellings may map to one field (`'Organisation'`, `'Organization'`), but a file with
  both raises `DuplicateColumnsInMappedDataError`.
- XLSX with two or more `header_rows`: mapping keys are tuples, one element per header row, and every
  non-empty column must be in `mapping` or `ignored_columns` — otherwise `KeyError` (unhandled).
  pandas forward-fills empty group-header cells; the last-resort `pre_processor` hook and its rules are
  in `.github/instructions/raw_data_loading/transactions.instructions.md`.

### TXT (regex)
- Capture only with named groups `(?P<name>…)`: processors receive `match.groupdict()`.
- A section with `matchers` and a `regex` must capture `(?P<content>…)`; its matchers search only that
  text. A section without `regex` passes all its content on (`utils.PASSTHROUGH`).
- Patterns run through the `regex` module with `re.MULTILINE` and without `DOTALL`: `.` does not match
  newlines, so span lines with `[\w\W]`. Matching is case-sensitive; only the first match is used.

### XML (XPath)
- Give each section an `xpath` and at most one of `code` or `processor`, or only `matchers`.
- Write every XPath absolute from the root, also in matchers (they do not inherit the parent match).
- Use the namespace prefixes of `xml_utils.NAMESPACE_MAPPINGS` (e.g. `wl_dre:`). Add new namespace
  URIs there: `perform_xpath` raises `KeyError` for any unmapped namespace in an element's scope.

## Key modules

- `raw_data_loading/utils.py` — `process_evidence_files`, per-format engines (`process_csv`,
  `process_xlsx`, `process_content`, `process_xml`), header and mapping checks.
- `raw_data_loading/base_processors.py` — `save_raw_model`, mapping helpers
  (`save_lines_to_model_with_mapping`, `save_data_to_model_with_mapping`), table parsers
  (`process_table`, `read_yaml_like`), `noop`, `dummy_processor`.
- `raw_data_loading/exceptions.py`, `raw_data_loading/validators.py`.
- `raw_data_loading/csv_utils.py`, `raw_data_loading/xlsx_utils.py`, `raw_data_loading/xml_utils.py`.
- `raw_data_loading/combine_metadata.py` → `raw_data_loading/validate_evidence_files.py` →
  `raw_data_loading/deduplication/` → `raw_data_loading/done.py` (`raw_data_loading_done`).
- `tests/test_raw_data_loading/utils.py` — `CatalogTestMixin`, `RegexTestMixin`,
  `ProcessFileTestMixin`.

## Gotchas

- CSV rows are a one-shot generator: only one section can process them. A CSV section processes
  only if it has a `header` key (`[]` is allowed). Empty CSV values arrive as `None`.
- `rows_to_skip` and `remove_empty` are read only from the first top-level section, and
  `remove_empty` is not in `CatalogTestMixin`'s CSV keys.
- XLSX cells are read as strings with `''` and `'NULL'` as NaN; all-empty columns are dropped before
  mapping. pydantic rejects NaN for `str | None` fields: convert it (`base_processors._nan_to_none`).
  `required_sheet: False` lowers a missing sheet to a warning; an empty sheet raises
  `InvalidInputDataError`.
- An XML section without `processor` only checks the first match of its XPath.
- A section whose matchers all fail is reported `new_variant_detected` (`Impact.ERROR`). This also
  happens when every failing matcher is itself variant-like (a non-match, a nested
  `new_variant_detected`, or `MandatoryColumnsMissingError`): the status escalates through every
  ancestor level while each level keeps its own nested message instead of the generic text. A matcher
  failing with any other specific `ProcessingError` (e.g. `MappingKeyNotFoundError`) keeps the parent
  at `subsections_invalid`, surfacing that specific reason instead. The `verbose_matchers` decision
  only controls whether plain non-matches are pruned from the report; a matcher carrying a real
  message is always kept.
- Only evidence files with `_loaded=False` are processed; `combine_metadata` sets `_loaded`.
- Some existing processors lowercase or strip values (e.g. `raw_data_loading/sap/processors.py`,
  `raw_data_loading/sap/usmm_measurement_xml/processors.py`). Follow the source's existing processor;
  do not add new normalisation.
- `MAPPINGS` dicts are catalog data passed to processors, not a catalog format: `SECTIONS` is still
  required (e.g. `raw_data_loading/oracle_lms/options/catalog.py`, `raw_data_loading/sap/suim/catalog.py`).

## Validate

- `make unittests tests=tests.test_raw_data_loading.test_<source>.test_<evidence_file_type>.test_catalog`
  (e.g. `tests.test_raw_data_loading.test_middleware.test_info.test_catalog`); processor tests need
  ArangoDB.
- Engine changes: `make unittests tests=tests.test_raw_data_loading.test_utils`, plus
  `test_base_processors`, `test_csv_utils`, `test_xlsx_utils`, `test_xml_utils` as relevant.
- `make linttest`.

## Examples

- CSV: `raw_data_loading/snow/all_computers/catalog.py` (mapping shared with the xlsx variant via
  `raw_data_loading/snow/all_computers/mapping.py`).
- TXT: `raw_data_loading/middleware/info/catalog.py` with `raw_data_loading/middleware/info/regexes.py`.
- XLSX: `raw_data_loading/lansweeper/mas_export/catalog.py` (built from the per-type Lansweeper catalogs).
- XML: `raw_data_loading/middleware/domain_registry/catalog.py` (`code`),
  `raw_data_loading/sap/usmm_measurement_xml/catalog.py` (`processor`).
