---
description: "Use when adding/extending transformations (a new source, catalog section, validator, transformer, loader or lookup table) — step-by-step walkthrough, worked examples, templates."
excludeAgent: "code-review"
---
# Transformations — authoring guide

Rules live in `.github/instructions/transformations.instructions.md`; this guide shows how to apply
them. Background: `transformations/README.md`, `transformations/lookup_tables/README.md`.

## How a section is processed

For each section `process_raw_data` (`transformations/utils.py`):

1. Selects raw data: `db.filter_iter(model_class, **filters)`, or for `code` the `XpathMatched`
   records whose XPath is re-run on the evidence file (each matched element is processed).
2. Runs every validator for the record. Messages are collected; `ValidationError`s are collected per
   field and skip the record; `IgnoranceError` skips it at once.
3. Runs every transformer. Each returns a dict stored in `data_by_field[<key>]` and merged into
   `merged_data`. A transformer returning `VALID` adds nothing.
4. Calls `loader(merged_data, data_by_field, raw_data_model, db_handler=batch)`.
5. Records `status`, `impact`, `counts`, `messages` and `runtime` on the section and removes the
   functions (`scrub_transformations`), so the result can be stored as metadata.

## Step by step: a new source

1. Identify the raw model(s) (`zae_data_models/<module>.py`), the target `infrastructure` /
   `tangible` model(s) and whether the data is in the database (`model_class`) or in XML (`code`).
2. Find a similar source to copy (see "Sources to study").
3. Create the package:
   ```
   transformations/<source>/
   ├── __init__.py
   ├── catalog.py        # TRANSFORMATIONS = [...]
   ├── <source>.py       # task module
   ├── validators.py     # only if base_validators is not enough
   ├── transformers.py   # only if base_transformers is not enough
   └── loaders.py        # only if store_transformed_data is not enough
   ```
4. Write the catalog (template below). Reuse `transformations/base_validators.py`,
   `transformations/base_transformers.py`, `transformations/base_loaders.py` and the shared lookup
   tables first.
5. Write custom validators / transformers / loaders only for what the base modules cannot do.
6. Write the task module (template below).
7. Add the task's metadata key to `INPUT` in `transformations/combine_metadata.py`, alphabetically.
8. Add `tests/test_transformations/test_<source>/test_catalog.py` using `CatalogTestMixin`; the test
   class name (`<Source>CatalogTest`) must match the raw models' table prefix, e.g.
   `OracleDbCatalogTest` for `oracle_db` models.
9. Add tests for custom validators, transformers and loaders (`test_validators.py`, …), then run
   `make unittests tests=tests.test_transformations.test_<source>.test_catalog` (and the other new
   test modules) and `make linttest`.

Adding a section to an existing source is steps 4, 5 and 9.

## Templates

### Catalog

```python
# %%
from functools import partial

from zae_data_models import <source>, infrastructure, relations

from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.<source> import loaders, transformers, validators

TRANSFORMATIONS = [
    {
        'name': 'AbstractMachine from <RawModel>',
        'model_class': <source>.<RawModel>,
        'filters': {
            'host_name__ne': None,
        },
        'validators': {
            'host_name': base_validators.host_name,
            'cpu_count': partial(base_validators.is_integer, allow_none=True),
        },
        'transformers': {
            'host_name': base_transformers.process_host_name,
            'cpu_count': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
]
```

### Task module

```python
# %% [markdown]
# # Transform RAW data to infrastructure

# %%
import copy

from transformations.<source>.catalog import TRANSFORMATIONS
from transformations.utils import process_raw_data, report_failure

# %%
INPUT = ['transformations_cleared']
OUTPUT = ['<source>_metadata']


# %%
def run(*args):
    results = process_raw_data(copy.deepcopy(TRANSFORMATIONS))
    report_failure(results)

    return {'<source>_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
```

Running the module directly loads `transformations_cleared` from a previous run's stored state.

### Validator

```python
from transformations.exceptions import IgnoranceError, ValidationError


def is_valid_port(value, raw_data_model, allow_none=False):
    if value is None:
        if allow_none:
            return None
        raise ValidationError('Value is None (i.e. null)')

    try:
        port = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"Value '{value}' is not a port number")

    if port == 0:
        raise IgnoranceError('Port 0 means not configured')
    if not 0 < port < 65536:
        raise ValidationError(f"Port '{port}' is out of range")
```

A validator may return a set of messages instead of raising to flag a value for the analyst while
still processing the record (soft validator).

### Transformer

Real example, `transformations/ebs/transformers.py`:

```python
def transform_date(value, raw_data_model, field_name):
    try:
        date = base_validators.parse_datetime(value) if value else None
    except ValueError:
        date = None

    return {field_name: date}
```

A transformer may return several fields, e.g. `base_transformers.process_host_name` returns
`{'name': ..., 'domain_name': ...}` or `{'ip_address': ...}`.

### Custom loader

Real example, `transformations/ebs/loaders.py`: one raw row creates an `EbsUser` and an
`Individual`, using `data_by_field` because several transformers write `id`-like fields.

```python
def load_fnd_user(merged_data, data_by_field, raw_data_model, db_handler=db):
    user = infrastructure.EbsUser(
        **data_by_field['creation_date'],
        **data_by_field['email_address'],
        # ... one entry per transformer key ...
        **data_by_field['user_name'],
        _reliability=90,
    )
    base_loaders.store_transformed_model(user, raw_data_model, db_handler=db_handler)

    individual = tangible.Individual()
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(individual, relations.Uses(), user, db_handler=db_handler)
```

## Worked examples

### Database rows: EBS users (`transformations/ebs/catalog.py`)

```python
(
    {
        'name': 'User from FndUser',
        'model_class': ebs.FndUser,
        'validators': {
            'creation_date': base_validators.is_date_in_the_past,
            'email_address': base_validators.is_email_address,
            'employee_id': partial(base_validators.is_integer, allow_none=True),
            'user_id': partial(base_validators.is_integer, allow_negative=True),
            'user_name': base_validators.is_not_none,
            # ...
        },
        'transformers': {
            'creation_date': partial(transformers.transform_date, field_name='creation_date'),
            'email_address': partial(base_transformers.make_lowercase, field_name='email_address'),
            'employee_id': partial(base_transformers.noop, field_name='employee_id'),
            'user_id': partial(base_transformers.noop, field_name='id'),
            'user_name': partial(base_transformers.make_lowercase, field_name='name'),
            # ...
        },
        'loader': loaders.load_fnd_user,
    },
)
```

### XML: WebLogic domain (`transformations/xml_files/catalog.py`)

The `code` values come from the XPath catalogs of raw data loading (WebLogic `config.xml`:
`raw_data_loading/middleware/config/catalog.py`).

```python
(
    {
        'name': 'WblDomain and SoftwareComponent from config.xml',
        'code': 'weblogic_domain',
        'validators': {
            './wl_dom:domain-version/text()': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.fmw.versions.weblogic.VERSIONS,
                table_name='fmw.versions.weblogic.VERSIONS',
            ),
        },
        'transformers': {
            './wl_dom:domain-version/text()': partial(
                base_transformers.lookup,
                table=lookup_tables.fmw.versions.weblogic.VERSIONS,
            ),
            './wl_dom:name/text()': partial(base_transformers.noop, field_name='name'),
        },
        'loader': loaders.weblogic_domain,
    },
)
```

`loaders.weblogic_domain` (`transformations/xml_files/loaders.py`) stores a WebLogic
`SoftwareComponent` and a `WblDomain` related by `Has`, plus a ghost
`infrastructure.AbstractMachine(_reliability=0)` related by `IsOn`.

### Ghosts with `froms` / `tos`

```python
# ghost --[relation]--> stored model   (transformations/generic/catalog.py)
'loader': partial(
    base_loaders.store_transformed_data,
    model_class=tangible.Cpu,
    froms=[(tangible.PhysicalMachine, relations.Contains)],
),

# stored model --[relation]--> ghost   (transformations/oracle_db/catalog.py)
'loader': partial(
    base_loaders.store_transformed_data,
    model_class=infrastructure.DbFeature,
    tos=[(relations.BelongsTo, infrastructure.Database)],
),
```

`froms` takes `(ModelClass, RelationClass)`, `tos` takes `(RelationClass, ModelClass)`; both can be
combined. For a ghost with field values, create it in a custom loader as shown for
`weblogic_domain`.

### Soft validator (`transformations/fnms/catalog.py`)

An unknown cloud vendor is reported, but the device is still loaded; the transformer tolerates the
miss:

```python
'validators': {
    'cloud_service_provider': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.machine_models.CLOUD_VENDORS,
        table_name='machine_models.CLOUD_VENDORS',
    ),
},
'transformers': {
    'cloud_service_provider': partial(
        base_transformers.lookup_or_empty,
        table=lookup_tables.machine_models.CLOUD_VENDORS,
    ),
},
```

### Tuple lookup on a shared table (`transformations/fnms/catalog.py`)

```python
'validators': {
    'name': partial(
        base_validators.is_in_lookup_table_tuple,
        table=lookup_tables.installed_software_components.SOFTWARE_COMPONENTS,
        fields=('publisher', 'name'),
        table_name='installed_software_components.SOFTWARE_COMPONENTS',
    ),
},
'transformers': {
    'name': partial(
        base_transformers.lookup_tuple,
        table=lookup_tables.installed_software_components.SOFTWARE_COMPONENTS,
        fields=('publisher', 'name'),
    ),
},
'loader': base_loaders.store_software_and_related,
```

`fields` are raw model fields; the dict key (`'name'`) only decides which value is passed in. The
lookup first tries the exact tuple, then tuples with more and more elements replaced by `ANY_VALUE`.

### Lookup table entries

```python
# transformations/lookup_tables/installed_software_components.py
SOFTWARE_COMPONENTS = {
    ('', 'coherence 12.1'): {**software.ORACLE_MIDDLEWARE, 'name': 'coherence', 'version': '12.1'},
    ('', 'coherence'): {**software.ORACLE_MIDDLEWARE, 'name': 'coherence'},
}

# transformations/lookup_tables/generic/operating_system.py — lower-reliability extension
_OPERATING_SYSTEMS = {
    'win 2012': {**MICROSOFT_WINDOWS, 'edition': 'server', 'version': '2012', '_reliability': 40},
}
OPERATING_SYSTEMS = {
    **_OPERATING_SYSTEMS,
    **operating_system.OPERATING_SYSTEMS,
}
```

Product constants such as `software.ORACLE_MIDDLEWARE` come from `inventory/software.py`.

## Common mistakes

```python
# WRONG: transformer without field_name (fails the catalog test, crashes at runtime)
'user_name': base_transformers.make_lowercase,
# RIGHT
'user_name': partial(base_transformers.make_lowercase, field_name='name'),

# WRONG: calls the validator while building the catalog
'employee_id': base_validators.is_integer(allow_none=True),
# RIGHT
'employee_id': partial(base_validators.is_integer, allow_none=True),

# WRONG: unhandled ValueError aborts the whole section
def is_valid_port(value, raw_data_model):
    return int(value) < 65535
# RIGHT: raise ValidationError (see the validator template)

# WRONG: crashes on None when the validator allows None
def transform_date(value, raw_data_model, field_name):
    return {field_name: datetime.strptime(value, '%Y-%m-%d')}
# RIGHT
def transform_date(value, raw_data_model, field_name):
    if not value:
        return {field_name: None}
    return {field_name: datetime.strptime(value, '%Y-%m-%d')}
```

- Creating `transformations/lookup_tables/<source>/operating_systems.py` when
  `transformations/lookup_tables/operating_system.py` already covers the data.
- A section that only works if another section ran first: make it independent and use ghosts.
- `lookup` after a soft validator: unknown values raise `KeyError` and abort the section.

## Decision checklist

- [ ] Does a transformation for this source/model already exist?
- [ ] Which `infrastructure` / `tangible` model is created, and which relations?
- [ ] Can base validators, transformers and `store_transformed_data` do it?
- [ ] Can a shared lookup table be reused, or extended for a lower-reliability source?
- [ ] Are optional fields handled (`allow_none`, `None` checks in custom functions)?
- [ ] Are sections independent, and are filters on the same model mutually exclusive?
- [ ] Do lookup transformers have matching lookup validators?
- [ ] Is the metadata key in `transformations/combine_metadata.py`?
- [ ] Are new lookup tables registered in `transformations/lookup_tables/__init__.py`?
- [ ] Is there a `test_catalog.py` for the source, and tests for custom functions?

## Sources to study

| Source | Shows |
| --- | --- |
| `transformations/ebs/catalog.py` | Plain database rows, custom loaders using `data_by_field` |
| `transformations/fnms/catalog.py` | Shared and tuple lookup tables, soft validators |
| `transformations/oracle_db/catalog.py` | Related models, mutually exclusive filters, cross-row validators, `froms`/`tos` (see `.github/instructions/transformations/oracle_db.instructions.md`) |
| `transformations/xml_files/catalog.py` | XML (`code`) sections: WebLogic, registry and comps files |
| `transformations/rv_tools/catalog.py` | Several model types from one row |
| `transformations/generic/catalog.py` | Lower-reliability source using `transformations/lookup_tables/generic/` |
| `transformations/provided/hardware_infrastructure/catalog.py` | `comments` with example data |
