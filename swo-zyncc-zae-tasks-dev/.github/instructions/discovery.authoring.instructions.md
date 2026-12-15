---
description: "Use when adding/extending an evidence source in discovery/catalog.py or a grouper in discovery/grouper.py — step-by-step walkthrough, worked examples, templates."
excludeAgent: "code-review"
---
# Discovery — adding an evidence source

Rules, gotchas and validation commands are in `.github/instructions/discovery.instructions.md`.
This guide walks through adding a new entry to `EVIDENCE_SETS_CATALOG` in `discovery/catalog.py`.

## Step 1: Identify the files

Answer before touching the catalog:

- What are the file names or naming patterns?
- Is one export a single file or several files in one folder?
- Can several exports land in the same directory?
- How must each file be parsed: `csv`, `xlsx`, `txt` or `xml`?
- Which files does the tool not always produce?

## Step 2: Choose or write a grouper

| Data layout | Grouper |
| --- | --- |
| One file = one complete export (e.g. one xlsx per client) | `grouper.file_is_evidence_set` |
| Several files in one folder = one export | `grouper.parent_directory` |
| Several instances in the same folder | `grouper.parent_directory` + `(?P<prefix>…)` in the regex |
| Single xlsx or multi-file csv export of the same tool | `grouper.rvtools_grouper` / `grouper.lansweeper_grouper` pattern |
| Collection rooted in a directory named with a middleware prefix/suffix | `grouper.mwcollection_grouper` |
| Microsoft `answers_files` / `scenario006-microsoft_m365` layout | `grouper.microsoft_parent_directory` |

Built-in groupers in `discovery/grouper.py`:

- `file_is_evidence_set` → `Path(evidence_file.path)`
- `parent_directory` → `Path(evidence_file.path).parent`
- `rvtools_grouper`, `lansweeper_grouper` → the file itself for `.xlsx`, else its parent directory
- `mwcollection_grouper` → highest parent below the input root whose name starts with
  `MIDDLEWARE_PREFIXES` and ends with `MIDDLEWARE_SUFFIXES` (`inventory/utils.py`); `ValueError` if none
- `microsoft_parent_directory` → parent or grandparent named `answers_files` or
  `scenario006-microsoft_m365`; `ProcessingError` otherwise

Write a custom grouper only when none fits:

```python
def my_source_grouper(evidence_file):
    """Single-file xlsx exports form their own set; csv exports are grouped by directory."""
    if evidence_file.path.endswith('.xlsx'):
        return file_is_evidence_set(evidence_file)
    else:
        return parent_directory(evidence_file)
```

Add a test for it in `tests/test_discovery/test_grouper.py`.

## Step 3: Write the regex patterns

- Use `IgnorecaseLazyRegex`; the pattern must match the whole file name (`fullmatch`).
- Add `(?P<prefix>…)` if several instances can share a directory.
- Try the pattern against real file names, both matches and non-matches:

```python
import re

pattern = r'(?P<prefix>.*)fnd_user\.csv'
print(re.fullmatch(pattern, 'prod_fnd_user.csv', re.IGNORECASE))  # match, prefix 'prod_'
print(re.fullmatch(pattern, 'fnd_user.csv', re.IGNORECASE))  # match, empty prefix
```

## Step 4: Add the catalog entry

```python
'source_name': {
    # 'quality': Quality.<A|B|C>,                     # Developer decides; do not infer
    'grouper': grouper.parent_directory,               # or file_is_evidence_set, …
    'evidence_files': {
        'file_type_name': {
            'format': 'csv',                           # csv | xlsx | txt | xml (parser, not extension)
            'regex': IgnorecaseLazyRegex(r'filename\.csv'),
            # 'required': False,                       # only for files that may be absent
            # 'startswith': ['HEADER,COL1,COL2'],     # only to disambiguate colliding names
        },
    },
},
```

Imports used by `discovery/catalog.py`:

```python
from taskrunner.task_utils.utils import IgnorecaseLazyRegex

from discovery import grouper
from discovery.quality import Quality
```

## Step 5: Add the raw data loading catalog

Discovery only identifies files. For each evidence file type create
`raw_data_loading/<evidence_set_type>/<evidence_file_type>/catalog.py` with a `SECTIONS` variable;
the set and file type names must equal the keys in `EVIDENCE_SETS_CATALOG`. The raw data loading
guide (`.github/instructions/raw_data_loading.instructions.md`) describes `SECTIONS`.

## Step 6: Add tests

- Add `(set_type, file_type, prefix, filename)` tuples to `test_identify_file` in
  `tests/test_discovery/test_evidence_files.py`, including names that must not match.
- Expected outcomes to assert for an end-to-end case: `EvidenceFile` records with the right
  `identified_type` / `identified_evidence_set_type`; `EvidenceSet` records with the right `type`
  and `name`; no intended file in `floating_files`; sets still created when optional files are
  absent.
- The test runset needs a `metadata.yml` at or above the evidence set directory with at least the
  required metadata keys (see the rules file).

## Worked examples

### Single-file source

```python
'sap_system_data': {
    'grouper': grouper.file_is_evidence_set,
    'evidence_files': {
        'system_data': {
            'format': 'xlsx',
            'regex': IgnorecaseLazyRegex(r'(simplesystem|simdownloadset|systemmeasurement)\.xlsx'),
        },
    },
},
```

`<input>/ClientA/simplesystem.xlsx` matches `sap_system_data / system_data`; the grouper returns the
file path itself, so each file is its own `EvidenceSet`.

### Multi-file source with optional files

```python
'my_multi_file_source': {
    'grouper': grouper.parent_directory,
    'evidence_files': {
        'inventory': {'format': 'csv', 'regex': IgnorecaseLazyRegex(r'inventory\.csv')},
        'software': {'format': 'csv', 'regex': IgnorecaseLazyRegex(r'software\.csv')},
        'patch_history': {
            'format': 'csv',
            'regex': IgnorecaseLazyRegex(r'patch_history\.csv'),
            'required': False,
        },
    },
},
```

All three files in `<input>/ClientA/exports/` share the key `(that directory, 'my_multi_file_source', '')`
→ one `EvidenceSet`. Without `patch_history.csv` the set is still valid.

### Prefix-based grouping (`ebs`)

```python
'ebs': {
    'grouper': grouper.parent_directory,
    'evidence_files': {
        'fnd_user': {'format': 'txt', 'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_user\.csv')},
        'fnd_application': {'format': 'txt', 'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_application\.csv')},
        …
    },
},
```

```
<input>/ebs_exports/
    prod_fnd_user.csv          → prefix 'prod_'
    prod_fnd_application.csv   → prefix 'prod_'
    dev_fnd_user.csv           → prefix 'dev_'
    dev_fnd_application.csv    → prefix 'dev_'
```

Result: two evidence sets, named `prod_` and `dev_`, from one directory.

### Disambiguation with `startswith` (`hyperion_hss`)

`hss_application` uses the broad regex `.+\.csv` together with `'startswith': ['#provisioning']`, so
only CSV files whose content starts with `#provisioning` are claimed.

### metadata.yml

```yaml
# <input>/ClientA/metadata.yml
received:
  filename: client_data.zip
  from: Client A IT Team
  date: 2024-03-15
  method: e-mail

collection:
  id: swo_team
  method: fnms
  name: Flexera FNMS
  version: 19.3

data_handler: J. Smith
```

Flattened to `received_filename`, `received_from`, `received_date`, `received_method`,
`collection_id`, `collection_method`, `collection_name`, `collection_version`, `data_handler`.

## Common mistakes

```python
# WRONG — claims any file with 'inventory' in its name, including other sources' files
'regex': IgnorecaseLazyRegex(r'.*inventory.*'),
# RIGHT — anchor to what the tool actually writes
'regex': IgnorecaseLazyRegex(r'.*all[_ ]?inventory.*\.csv'),
```

```python
# WRONG — plain string or re.compile: fails the catalog type check and is not case-insensitive
'regex': r'inventory\.csv',
'regex': re.compile(r'inventory\.csv'),
# RIGHT
'regex': IgnorecaseLazyRegex(r'inventory\.csv'),
```

```python
# WRONG — two separate xlsx exports in one directory would merge into one set
'grouper': grouper.parent_directory,
# RIGHT — each xlsx is a complete export
'grouper': grouper.file_is_evidence_set,
```

```python
# WRONG — prod_ and dev_ instances in the same directory merge into one set
'regex': IgnorecaseLazyRegex(r'fnd_user\.csv'),
# RIGHT
'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_user\.csv'),
```

```python
# WRONG — patch_history is not always exported; its absence invalidates the whole set
'patch_history': {'format': 'csv', 'regex': IgnorecaseLazyRegex(r'patch_history\.csv')},
# RIGHT
'patch_history': {'format': 'csv', 'regex': IgnorecaseLazyRegex(r'patch_history\.csv'), 'required': False},
```

## Checklist

Before writing catalog code:

- [ ] All file names or naming patterns of the source are known.
- [ ] Single file or multi-file export decided; prefix used if instances can share a directory.
- [ ] Grouper chosen, or custom grouper written and tested.
- [ ] `quality` left as a commented placeholder for the developer.

After writing it:

- [ ] Every regex tested with `re.fullmatch` against real names (matches and non-matches) and
      checked against existing catalog entries.
- [ ] `IgnorecaseLazyRegex` used; `format` and `regex` present for every file.
- [ ] Optional files have `'required': False`; required files have no `required` key.
- [ ] New set type name does not collide with an existing `EVIDENCE_SETS_CATALOG` key.
- [ ] `raw_data_loading/<evidence_set_type>/<evidence_file_type>/catalog.py` exists for every file type.
- [ ] `test_identify_file` covers every new file type.

## Sources worth studying

| Set type | Grouper | Shows |
| --- | --- | --- |
| `fnms_reports` | `parent_directory` | Multi-file, no prefix, optional files |
| `sap_system_data` | `file_is_evidence_set` | Single xlsx per export |
| `ebs` | `parent_directory` + prefix | Several instances in one directory |
| `rv_tools` | `rvtools_grouper` | xlsx single file vs. csv directory |
| `cpu_queries` | `file_is_evidence_set` | `Quality.A`, single txt file |
| `hyperion_hss` | `parent_directory` | `startswith` disambiguation |
| `middleware` | `mwcollection_grouper` | `allowed_subsets`, mostly optional files |

Model definitions: `zae_data_models/files.py`; relationships overview: `.github/data-models.md`.
