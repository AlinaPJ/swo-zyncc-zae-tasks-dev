# Lookup tables

## What does this do

There are no tasks here, only lookup tables. Each module can contain one,
multiple, or partial lookup tables. These lookup tables are used for the
validation of raw data and transforming the data to normalised representations.

## File structure

Some modules are grouped in subdirectories to clearer indicate their relation.
Each module containing a lookup table is also referenced via the `__init__.py`
to enable easy usage. For example:

```python
from transformations import base_transformers
from transformations.lookup_tables import manual

base_transformers.lookup('Apple M1', None, table=manual.cpu.MODELS)
```

## Lookup table structure

Each lookup table is a dictionary where the keys are the values which can be
looked up and the values are dictionaries with data that can be used to create
objects. For example:

```python
from zae_data_models import tangible

from transformations.lookup_tables import manual

tangible.Cpu(**manual.cpu.MODELS['apple m1'])
```

### Common data

In many cases a lookup table will create objects which have similar values,
sometimes most fields are equal and just one varies for each entry. In those
cases the common part can be extracted and reused, or a dict comprehension
can be used. For example:

```python
VULCAN_VOYAGER = {
    'ship': 'voyager',
    'species': 'vulcan',
}

CREW = {
    'paris': {'ship': 'voyager', 'species': 'human', 'name': 'tom paris'},
    'tuvok': {**VULCAN_VOYAGER, 'name': 'tuvok'},
    'vorik': {**VULCAN_VOYAGER, 'name': 'vorik'},
}
```

### Multiple values as key

For some raw data sources multiple values are gathered and looked up together.
In those cases the key for each entry must be a tuple of equal length. This also
requires a different validator (`is_in_lookup_table_tuple`) and transformer
(`lookup_tuple`). For example:

```python
CREW = {
    ('excelsior', 'tuvok'): {'ship': 'excelsior', 'species': 'vulcan', 'name': 'tuvok'},
    ('voyager', 'paris'): {'ship': 'voyager', 'species': 'human', 'name': 'tom paris'},
    ('voyager', 'tuvok'): {**VULCAN_VOYAGER, 'name': 'tuvok'},
    ('voyager', 'vorik'): {**VULCAN_VOYAGER, 'name': 'vorik'},
}
```

Additionally, if one of the values in the key is optional or not important it
can be ignored by setting it to `transformations.utils.ANY_VALUE`. The lookup
will first attempt a lookup with all values in the key present, and then
fallback to allowing more and more of the values (in different positions) in the key to be
`ANY_VALUE`. Use `ANY_VALUE` when one of the elements in the tuple is not important for a mapping,
has no impact on the mapped value, and you do not care about seeing new variations.
The sentinel `ANY_VALUE` can only be used as part of a tuple key, not in the mapped value.
For example:

```python
CREW = {
    (ANY_VALUE, 'worf'): {'species': 'klingon', 'name': 'worf'},
    ('defiant', ANY_VALUE): {'ship': 'defiant'},
    ('defiant', 'worf'): {'ship': 'defiant', 'species': 'klingon', 'name': 'worf'},
}
```

If `defiant` and `worf` are found in the raw data source, then it is
exactly matched by the last entry in the lookup table. However, if a raw data
source contains `enterprise` and `worf` it will match the first entry in the lookup table,
because there is no exact match and `ANY_VALUE` will match `enterprise`.
Similarly, `defiant` and `nog` would match the second entry in the lookup table.

### Special values

There are two special values to which keys can be mapped in a lookup table:
- `transformations.utils.IGNORED`
- `transformations.utils.VALID`

In some cases a raw data object should be ignored (not transformed) based on
a validator doing a lookup in a lookup table. In that case a key in a lookup table
indicates something which can be ignored, this can be triggered by setting the value
to `transformations.utils.IGNORED`. When encountered during validation the
base validators for lookups raise a `transformations.exceptions.IgnoranceError`.
This will discontinue the further transformation of that raw data object. For example:

```python
CREW = {
    'brad boimler': {'ship': 'cerritos', 'species': 'human', 'name': 'brad boimler'},
    't\'ana': {'ship': 'cerritos', 'species': 'caitian', 'name': 't\'ana'},
    'william boimler': IGNORED,
    'william riker': {'ship': 'titan', 'species': 'human', 'name': 'william t. riker'},
}
```

Alternatively, if a key is known and the raw data object should be transformed
but the mapped value for this key is not relevant the value can be set
to `transformations.utils.VALID`, to indicate it is valid but does not result
in a normalised value. The base validators and transformers do **not** handle this case,
this needs to be handled by specific validators, transformers, or loaders. For example:

```python
CREW = {
    'bashir': {'name': 'julian bashir'},
    'crusher': {'name': 'beverly crusher'},
    'phlox': VALID,
}
```

**Note: `VALID` can not be used in all lookup tables since it must be supported by
the used validators, transformers, and loaders.** Check if other existing entries in a lookup
table already use `VALID` before using it for new entries, or ensure the validators,
transformers, and loaders using the lookup table support it.
