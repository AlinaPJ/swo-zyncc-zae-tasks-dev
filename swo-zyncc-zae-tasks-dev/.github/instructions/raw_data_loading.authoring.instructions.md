---
description: "Use when adding/extending a raw data loading source, evidence file type or catalog in raw_data_loading/ — step-by-step walkthrough, worked examples, templates."
excludeAgent: "code-review"
---
# Raw data loading — authoring guide

Companion to `.github/instructions/raw_data_loading.instructions.md` (the rules) and
`raw_data_loading/README.md` (format reference). Examples are excerpts of real catalogs; open the file
for the full version.

## Adding a new evidence file type

1. **Model.** Reuse a source model from `zae_data_models` if one fits (`from zae_data_models import snow`).
   Otherwise add a `RawDataRecord` subclass in zae-data-models (`zae_data_models/base_models.py`),
   release it and bump the pin in zae-taskrunner first.
2. **Discovery.** Add the type under its evidence set in `EVIDENCE_SETS_CATALOG` (`discovery/catalog.py`):

   ```python
   'snow': {
       'grouper': grouper.parent_directory,
       'evidence_files': {
           'all_computers': {
               'format': 'csv',  # csv | txt | xlsx | xml — selects the parser
               'regex': IgnorecaseLazyRegex(r'.*all[_ ]?computers.*\.csv'),
           },
           'all_computers_xlsx': {
               'format': 'xlsx',
               'regex': IgnorecaseLazyRegex(r'.*all[_ ]?computers.*\.xlsx?'),
               'required': False,
           },
       },
   },
   ```

3. **Directory.** `raw_data_loading/<evidence_set_type>/<evidence_file_type>/` with `__init__.py`,
   `catalog.py`, `processors.py` (unless a shared one fits, e.g. `raw_data_loading/sap/processors.py`),
   `regexes.py` (txt) or `xpaths.py` (xml), and the task module. A source may have a `versions.py`
   (e.g. `raw_data_loading/middleware/versions.py`).
4. **Catalog** — see the per-format sections below.
5. **Processor** — see the templates below.
6. **Task module.** Name it after the type, often with a format suffix (`all_computers.py`,
   `info_txt.py`, `domain_registry_xml.py`):

   ```python
   # %%
   from raw_data_loading.utils import process_evidence_files

   # %%
   INPUT = ['discovery_done']
   OUTPUT = ['middleware_info_txt_metadata']


   # %%
   def run(*args):
       results = process_evidence_files('middleware', 'info')
       return {'middleware_info_txt_metadata': results}


   # %%
   if __name__ == '__main__':
       from taskrunner.util import load_state

       run(*load_state(INPUT))
   ```

   Several types may share one task by merging results:
   `results |= process_evidence_files('snow', 'all_computers_xlsx')`
   (`raw_data_loading/snow/all_computers/all_computers.py`).
7. **Register** the OUTPUT key in `INPUT` of `raw_data_loading/combine_metadata.py`.
8. **Tests** under `tests/test_raw_data_loading/test_<source>/`:
   - Catalog test (no data needed), e.g.
     `tests/test_raw_data_loading/test_middleware/test_info/test_catalog.py`:

     ```python
     from taskrunner.test.utils import ZaeTestCase

     from tests.test_raw_data_loading.utils import CatalogTestMixin


     class CatalogTest(CatalogTestMixin, ZaeTestCase):
         evidence_set_type = 'middleware'
         evidence_file_type = 'info'
     ```

   - File test with fake data in a `testdata` directory next to the test, using
     `ProcessFileTestMixin.process_test_file` and `assert_valid_results`, `assert_invalid_results`
     or `assert_section_status` (e.g.
     `tests/test_raw_data_loading/test_middleware/test_info/test_info_txt.py`).
   - Processor tests save to the database: subclass `SimpleArangoZaeTestCase`
     (e.g. `tests/test_raw_data_loading/test_sap/test_usmm_measurement_xml/test_processors.py`).
   - Cover: mandatory `header` columns present, values mapped to the right fields, `ignored_columns`
     not reported, missing optional fields handled, an unknown column or variant reported.
9. **Downstream.** Decide whether the data needs a transformation (`transformations/`), feeds
   consolidation, identification or licensing, and update those stages.
10. **Document** new patterns in `raw_data_loading/README.md`.

## Catalog keys

Accepted keys per format are defined by `valid_keys_per_format` in
`tests/test_raw_data_loading/utils.py`.

| Key | Formats | Meaning |
| --- | --- | --- |
| `name` | all (required) | Section identifier, shown in reports |
| `valid_if` | all | Success rule over direct matchers: `validators.valid` (default), `all`, `any`, `validators.only_one` |
| `report_upto_here` | all | Do not report deeper matchers |
| `versions` | all | List of version enum members expected to produce this section |
| `processor` | all | Callable `(data, evidence_file)` that saves raw models |
| `matchers` | all | Nested sections |
| `pre_processor` | xlsx | Header correction hook, last resort (`.github/instructions/raw_data_loading/transactions.instructions.md`) |
| `header`, `mapping`, `ignored_columns` | csv, xlsx | Mandatory mapped columns; source → field map; known unused columns |
| `rows_to_skip` | csv | Lines above the header (first top-level section only) |
| `sheet_name`, `header_rows`, `skiprows` | xlsx | Sheet name or index; header row indices; rows after the header to skip |
| `required_sheet`, `lower_case_header` | xlsx | Missing sheet is an error (default `True`); lowercase column names before mapping |
| `regex` | txt | Pattern with named groups |
| `xpath`, `code` | xml | Absolute XPath; store an `XpathMatched` with this code |

`process_csv_file` also reads `remove_empty` (default `True`: drop unnamed columns) from the first
top-level section, but `CatalogTestMixin` does not accept it yet.

## CSV

Each section validates the header against `header`, applies `mapping`, drops `ignored_columns` and
passes a generator of row dicts to the processor.

```python
# raw_data_loading/snow/all_computers/catalog.py (excerpt)
SECTIONS = [
    {
        'name': 'All Computers',
        'header': [
            'computer_name',
            'cores_per_processor',
            'operating_system_normalized',
            # …
        ],
        'mapping': MAPPING,  # raw_data_loading/snow/all_computers/mapping.py, shared with all_computers_xlsx
        'ignored_columns': [
            'BIOS date',
            'BIOS version',
            # …
        ],
        'processor': partial(
            processors.process_all_computers,
            model_class=snow.AllComputers,
        ),
    },
]
```

```python
# raw_data_loading/snow/all_computers/processors.py
def process_all_computers(csv_data, evidence_file, model_class):
    with db.create_batch() as batch_db:
        for row in csv_data:
            if row['computer_name'] and row['computer_name'].startswith('Total: '):
                continue
            else:
                raw_model = model_class(**row)
                base_processors.save_raw_model(raw_model, evidence_file, batch_db)
```

Skipping summary rows such as `Total: …` is selection, not transformation, and belongs in the
processor. Other reasons for custom processor logic: one row producing several models, or values the
source uses for "empty" (`raw_data_loading/sccm/processors.py` drops `'NULL'` and `'Unknown'`).

How mapping, `ignored_columns` and `header` interact (pre-mapping names in `ignored_columns`,
post-mapping names in `header`):

```python
{
    'name': 'Example',
    'header': ['hostname'],
    'mapping': {
        'Hostname': 'hostname',
        'IP Address': 'ip_address',
    },
    'ignored_columns': ['Server Room No.', 'Server Rack No.'],
    'processor': partial(processors.process_csv_rows, model_class=SomeModel),
}
```

## XLSX

Sections that process data need `sheet_name` and `header_rows`. The processor receives a pandas
`DataFrame` with mapped column names and string cells (NaN for empty).

```python
# raw_data_loading/sap/suim/catalog.py (excerpt) — one matcher per localization of the column names
{
    'name': localization,
    'sheet_name': 0,
    'header_rows': [0],
    'header': list(mapping.values()),
    'mapping': mapping,
    'processor': partial(processors.process_xlsx_data, model_class=sap.Suim),
}
```

```python
# raw_data_loading/lansweeper/mas_export/processors.py
def process_xlsx_data(data, evidence_file, model_class):
    data_to_keep = data.astype(object).where(pandas.notna(data), None).dropna(axis=0, how='all')

    with db.create_batch() as batch_db:
        for row in data_to_keep.itertuples(index=False):
            row_data = {k: base_processors._nan_to_none(v) for k, v in row._asdict().items()}
            provided_data = model_class(**row_data)
            base_processors.save_raw_model(provided_data, evidence_file, batch_db)
```

### Reusing CSV catalogs for a workbook (Lansweeper)

`raw_data_loading/lansweeper/mas_export/catalog.py` builds its `SECTIONS` from the per-type CSV
catalogs, so column mappings exist once. Each `raw_data_loading/lansweeper/<type>/catalog.py` exports
`MODEL_CLASS` and exactly one top-level section whose matchers carry `sheet_name`/`header_rows`
(e.g. `raw_data_loading/lansweeper/ad_users/catalog.py`).

```python
def get_xlsx_section_from_csv_catalog(evidence_file_type):
    module_path = f'raw_data_loading.lansweeper.{evidence_file_type}.catalog'
    imported = __import__(module_path, fromlist=['MODEL_CLASS', 'SECTIONS'])
    # … one section only; copy its matchers and swap in an xlsx processor:
    adapted_matcher['processor'] = partial(processors.process_xlsx_data, model_class=model_class)
    # …


def build_sections_for_evidence_types():
    evidence_types = ['ad_users', 'all_azure_vms', 'all_devices', …]
    return [get_xlsx_section_from_csv_catalog(evidence_type) for evidence_type in evidence_types]


SECTIONS = build_sections_for_evidence_types()
```

To add a Lansweeper type: create its CSV catalog with `MODEL_CLASS`, then add the name to
`build_sections_for_evidence_types()`.

### Multi-row headers

With two or more `header_rows`, columns are tuples (one element per header row) and every mapping key
is a tuple. pandas `Unnamed: …` header cells become `''`. Worked example, `pre_processor` and
forward-fill handling: `.github/instructions/raw_data_loading/transactions.instructions.md`.

## TXT (regex)

Top-level sections search the whole file; a section's `content` group is what its matchers search.
Keep regexes in `regexes.py`.

```python
# raw_data_loading/middleware/info/regexes.py (excerpt)
SCRIPT_INFO = r'\[BEGIN SCRIPT INFO\]\n(?P<content>[\w\W]*?\[END SCRIPT INFO\])'
SCRIPT_NAME = r'^Script Name=(?P<name>.*)'
SCRIPT_VERSION = r'^Script Version=(?P<version>\d+\.\d+)'
```

```python
# raw_data_loading/middleware/info/catalog.py (excerpt)
SECTIONS = [
    {
        'name': 'Script Info',
        'regex': regexes.SCRIPT_INFO,
        'valid_if': all,
        'matchers': [
            {
                'name': 'Script Name',
                'regex': regexes.SCRIPT_NAME,
                'processor': processors.process_script_name,
            },
            {
                'name': 'Script Info - Additional',
                'valid_if': validators.valid,
                'matchers': [
                    {
                        'name': 'Script Command shell',
                        'regex': regexes.SCRIPT_COMMAND_SHELL,
                        'processor': base_processors.dummy_processor,  # must match, nothing to store
                    },
                    # …
                ],
            },
        ],
    },
]
```

```python
# raw_data_loading/middleware/info/processors.py (excerpt)
def process_script_version(match, evidence_file):
    raw_model = generic.ProcessedMetadata(script_version=match.get('version'))
    base_processors.save_raw_model(raw_model, evidence_file)
```

A single-model regex processor may save without a batch, as above.

Regex tips:
- Long patterns can be split over several string literals in parentheses; a `# prevent unwrap`
  comment stops ruff from joining them.
- Tabular text: capture `header`, `format` and `body` groups and parse them with
  `base_processors.process_table`, `process_wrapped_table`, `process_csv_with_header` or
  `read_yaml_like`.
- Test patterns with `RegexTestMixin.assert_regex_match` (`tests/test_raw_data_loading/utils.py`).

| Wrong | Right | Why |
| --- | --- | --- |
| `r'Model: (.+)'` | `r'Model: (?P<model>.+)'` | Only named groups reach the processor |
| `r'Section:\n.*\nEnd'` | `r'Section:\n[\w\W]+?\nEnd'` | `.` does not match newlines (no `DOTALL`) |

## XML (XPath)

Keep XPaths in `xpaths.py`, built from absolute parts:

```python
# raw_data_loading/sap/usmm_measurement_xml/xpaths.py (excerpt)
PASSTHROUGH = '/*'
MEASUREMENT_CONTENT = '/Measurement'
HEADER = f'{MEASUREMENT_CONTENT}/Header'
SUB_HEADER = f'{HEADER}/Transfer'
USER_INFORMATION = f'{MEASUREMENT_CONTENT}/PersonalAttributes/UsersPerPart/UserAttributes'
```

`'/*'` (root element) is used as a grouping section whose matchers carry their own absolute XPaths.

### Storage pattern (`code`)

Use when the elements need transformation-time logic (validators/transformers per element). Raw
loading saves one `XpathMatched` per section and file; the transformation with the same `code`
re-reads the file and evaluates the XPath.

```python
# raw_data_loading/middleware/domain_registry/catalog.py
SECTIONS = [
    {
        'name': 'domain-registry root',
        'xpath': xpaths.DOMAIN_REGISTRY_ROOT,  # '/wl_dre:domain-registry'
        'valid_if': all,
        'matchers': [
            {
                'name': 'Domain',
                'xpath': xpaths.DOMAIN,  # f'{DOMAIN_REGISTRY_ROOT}/wl_dre:domain[@location]'
                'code': 'weblogic_domain_from_domain_registry',
            },
        ],
    },
]
```

Consumer: the section with `'code': 'weblogic_domain_from_domain_registry'` in
`transformations/xml_files/catalog.py`.

### Processing pattern (`processor`)

Use when elements map directly to model fields. The processor gets the list of matched elements.

```python
# raw_data_loading/sap/usmm_measurement_xml/catalog.py (excerpt)
(
    {
        'name': 'User information',
        'xpath': xpaths.USER_INFORMATION,
        'processor': partial(
            processors.process_xpath_elements,
            model=sap.UserData,
            mapping={
                '../PartId': 'part_id',  # PartId child of the matched element's parent
                'AccountId': 'account_id',
                'SAPUserId': 'sap_user_id',
                # …
            },
        ),
    },
)
```

`raw_data_loading/sap/usmm_measurement_xml/processors.py` `process_xpath_elements` evaluates each
mapping XPath relative to the matched element: a missing `mapping` element raises
`MappingKeyNotFoundError`, a missing `optional_mapping` element is skipped.

| Wrong | Right | Why |
| --- | --- | --- |
| `'/domain-registry'` | `'/wl_dre:domain-registry'` | Namespaced elements need the prefix from `xml_utils.NAMESPACE_MAPPINGS` |
| `xml_utils.perform_xpath(element, xpath)[0].text` for an optional element | `optional_mapping`, or catch `IndexError` | Optional elements are absent in some files |
| `'PartId'` for a value on the parent | `'../PartId'` | Mapping XPaths are relative to the matched element |

## Shared mapping dicts (`MAPPINGS`)

Some catalogs keep mappings in a module-level `MAPPINGS` dict next to `SECTIONS`:

- Localized headers (SAP): `MAPPINGS` is keyed by localization and `SECTIONS` holds one matcher per
  localization, usually under `valid_if: validators.only_one` (`raw_data_loading/sap/suim/catalog.py`,
  `raw_data_loading/sap/e070_tsv/catalog.py` with `mandatory`/`optional` parts).
- Oracle LMS options (`raw_data_loading/oracle_lms/options/catalog.py`): one CSV holds many logical
  tables. `MAPPINGS` groups mappings as `common_mappings`, `single_mappings`, `multiple_mappings`,
  `related_mappings`, `sub_mappings` and `feature_usage_statistics_mappings`, passed with
  `partial(processors.process_options, …, **MAPPINGS)`. Rows are dispatched on the key
  `(row['OPTION_NAME'], row['OPTION_QUERY'])`; `None` as second element matches rows with an empty
  `OPTION_QUERY`:

  ```python
  'single_mappings': {
      ('V$VERSION', None): (oracle_db.VVersion, {'COL010': 'banner'}),
      ('V$VERSION', 'BANNER_FULL'): (oracle_db.VVersion, {'COL010': 'banner_full'}),
  },
  ```

## Processor templates

```python
from taskrunner.graphdb import db

from raw_data_loading import base_processors


def process_csv_rows(csv_data, evidence_file, model_class):
    with db.create_batch() as batch_db:
        for row in csv_data:
            raw_model = model_class(**row)
            base_processors.save_raw_model(raw_model, evidence_file, batch_db)


def process_match(match, evidence_file):  # txt: match is the dict of named groups
    raw_model = SomeModel(field=match.get('field_name'))
    base_processors.save_raw_model(raw_model, evidence_file)
```

Ready-made helpers in `raw_data_loading/base_processors.py`: `save_lines_to_model_with_mapping`,
`save_lines_to_models_with_mappings`, `save_data_to_model_with_mapping` (DataFrame),
`get_evidence_set_id_and_collection_id`. Raise `ProcessingError` subclasses
(`raw_data_loading/exceptions.py`) for data you cannot handle.

## Common mistakes

| Wrong | Right | Why |
| --- | --- | --- |
| New column neither mapped nor in `ignored_columns` | Add it to one of them | Otherwise `MappingKeyNotFoundError` is reported for every file |
| `save_raw_model(raw_model, evidence_file)` inside a row loop | `with db.create_batch() as batch_db:` … `save_raw_model(raw_model, evidence_file, batch_db)` | Batching is much faster on large files |
| `'processor': processors.process_csv_rows` | `'processor': partial(processors.process_csv_rows, model_class=snow.AllComputers)` | Processors are called with `(data, evidence_file)` only |
| `row['cores'] = int(row['cores']) * 2` in a processor | Store the value as found; compute in `transformations/` | Raw loading extracts as-is |
| New catalog key without `CatalogTestMixin` update | Add it to `valid_keys_per_format` | The catalog test of every source using it fails |

## Decision checklist

- Format: CSV, Excel, TXT or XML? Header present; several sections or sheets; column names stable or
  localized?
- Model: does a suitable source model exist? Which fields are mandatory, which optional (`None`)?
- Mapping: which source columns map to which fields? A new source maps every column; which columns stay
  in `ignored_columns`, and is the reason stated in the pull request?
- Processing: rows to skip (totals, formula rows), several models per row, source "empty" markers?
- Provenance: `save_raw_model` is enough unless the model needs extra relations.
- Tests: realistic fake data, missing optional fields, new variants, no client data.
- Downstream: transformation, consolidation, identification, licensing impact?
