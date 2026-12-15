# Transformations

## What does this do

In this stage raw data objects are converted into infrastructure and
tangible objects. For each type of raw data (e.g. oracle db, unix, fnms, etc)
there is task to process it. Each of those task process a transformations
catalog for data of that type.

After this stage has finished you can expect the various infrastructure and
tangible objects to be created in the database. Each of these will be related to
the raw data object that proves it.

For Snow AllComputers generic virtualization, a known host is represented by a
host machine and a generic host OS linked to the guest's virtual configuration.
When no host is provided, the guest is retained without host records or links.

Snow AllComputers OS transformations prefer the source's normalized OS value,
falling back to its original OS only when the normalized value is missing or
empty. OS-based routing follows the same precedence; both raw fields remain
unchanged. This fallback does not apply to other Snow models.

## File structure

This directory contains some reusable Python modules. The `utils.py` module
contains the function `process_raw_data` which actually performs the
transformations, and several sentinel values which are used to trigger specific
handling in lookup tables. There are also generic and reusable *validators*,
*transformers*, and *loaders* in the respective `base_` prefixed files. These
are often enough to make a transformation, and can also be used in more specific
versions.

Each of the raw data type directories contains at least 2 files; the
`catalog.py` containing the catalog (described below) and a file with the name
of the type containing the code to actually process the catalog. Additionally,
if these transformations require more specific validators, transformers, or
loaders those are also stored in their own file.

The exceptions module defines a few custom exception classes which are used to
trigger specific behaviour.

## Catalog structure

Each catalog is a list of sections, each section is a dictionary. Each section
must have the following keys `'name'`, `'loader'`, and `'model_class'` or `'code'`.
Additionally, the following optional keys `'filters'` (if `'model_class'` is present),
`'validators'` and `'transformers'`. For example:

```python
(
    {
        'name': 'SoftwareComponent from VVersion',
        'model_class': oracle_db.VVersion,
        'loader': base_loaders.store_transformed_data,
    },
)
```

Each section is a separate transformation that is independent from other
transformations. The order in which transformations are executed should not
affect the outcome.

### Selecting data to process

In most cases raw data which will be processed has been been loaded into the
database, by choosing a model and optional filters the desired raw data can be
selected. The `'model_class'` indicates which type of raw data objects are
retrieved, and `'filters'` is a dictionary which is also passed to a `db.filter`
to further specify which objects are desired. For example:

```
'model_class': fnms.InventoryDevice,
'filters': {
    'inventory_device_type': 'Virtual Machine',
},
```

In other cases if the evidence file is an XML file the data is still in the XML
file, using a 'code', which refers to XPathMatched elements in the database that
were loaded during raw data loading, indicating that a XPath had matches in a
file. The referenced XPath will be performed on those files and the matching XML
etree Elements are retrieved for processing. For example:

```python
'code': 'weblogic_admin_server',
```

Each extracted model or each matching element (for all files with matches) are
processed one by one. First they are validated, if valid they are transformed,
and finally loaded.

### Validation and transformation

The validation and transformations usually work on values from specific fields
or attributes of the retrieved object or matched element.

Defining validators in a section is done via a dictionary. The keys are used to
define which parts of the object or element are validated. The values are a
validator function. For example:

```python
'validators': {
    'speed': base_validators.is_positive_integer,
},
```

Defining transformers in a section is also done via a dictionary. The keys are
used to define which parts of the object or element is transformed. The values
are functions which process the data and return the transformed data. For
example:

```python
'transformers': {
    'speed': partial(base_transformers.make_integer, field_name='cpu_speed'),
},
```

In case of objects from the database the keys reference one of the fields of the
model, in the examples above the 'speed' field. For XML elements the keys are an
XPath relative to the element to select specific parts of the element, e.g. an
attribute or the contained text. Here is an example for the XML version:

```python
'transformers': {
    './wl_dom:name/text()': partial(base_transformers.noop, field_name='name'),
}
```

#### Validators

Validators are used to check if the data conforms to the expected format, or
contains the expected text. Some examples are:
- is the value a date in the past
- can it be converted into an integer
- does the value exist in the specified lookup table.

A validator function must accept at least two arguments: `value` and
`raw_data_model`. The value is the string or element extracted from the
`raw_data_model` being processed. The reason for including the `raw_data_model`
is that some validations need to check multiple fields or even related objects
in the database. A validator with more arguments or keywords is possible, in
which case they need to be provided via `partial` when the validator is
referenced in the catalog. A validator can have a few outcomes:
- the value is validated, the object may be transformed
    - return `None` if all is well
    - return a list of messages, if some information should be manually checked
- the value is invalid, the object should not be transformed
    - raise an `IgnoranceError` if this data can be ignored quietly
    - raise a `ValidationError` for invalid data, marking the section as failed.

#### Transformers

Transformations are used to convert the data into the correct format for the
objects that will be created. Some examples are:
- making strings lower case
- converting a string into an integer number
- mapping a string to a normalised value using a lookup table.

A transformer function has the same argument requirements and options as a
validator. However, the returned data is different, each transformer must return
a dictionary with the transformed data. For example:

```python
return {'name': value.lower()}
```

Transformers usually do not have to check if they can safely perform the
transformation, since that should be ensured by the validators.

#### Scientific notation for integer quantities

`base_validators.is_integer`, `base_validators.is_positive_integer` and
`base_transformers.make_integer` accept `allow_scientific=True` (default `False`).
Enable it on both the validator and transformer for a field that can contain
scientific notation. Mailbox Usage `storage_used_byte` opts in; other fields
retain their existing behavior.

Conversion uses exact decimal arithmetic: `1.00032E+11` becomes `100032000000`,
and `100E-2` becomes `1`. Uppercase/lowercase `E`, optional exponent signs and
decimal dots or commas are supported; commas are never thousands separators.
Ordinary decimal strings such as `12.0` remain invalid for integer validation.
Fractional results such as `1.23E+1` are rejected, not rounded or truncated.
Existing rules for missing values, negative values and strictly positive values
remain in effect, so Mailbox storage still rejects zero.

Scientific expansion is limited to Python's configured integer-string digit
limit (or Python's default limit when that setting is disabled), checked before
creating the integer. This is a conversion safety limit, not a database field
limit.

Raw source values are preserved. If the exporting application already rounded
a value, expanding its scientific notation cannot restore the lost digits.

### Saving transformed data

Once an object has been transformed successfully it can be 'loaded'. Loaders
define how the transformed data should be stored in the database, creating new
objects and relations. In the catalog this is

```python
'loader': loaders.rac_instances,
```

A loader is always a single function which must accept the following arguments:
`merged_data`, `data_by_field`, `raw_data_model`, and `db_handler`. The
`merged_data` is a dictionary combining the results from all transformers, if
multiple transformers define the same field, the last one will be kept, and
`data_by_field` is a nested dictionary, the keys are the same as those in the
`'transformers'` part of the section, and the values are the results from their
respective transformer. The `raw_data_model` is used to store the relation
between the created infrastructure and tangible objects and the raw data that
proves them. The `db_handler` should be used to save objects to the database,
this is used to save objects in batches.

Having a loader that accepts more keywords is possible, in which case those can
be provided in the catalog via `partial`. For example:

```python
'loader': partial(
    base_loaders.store_transformed_data,
    model_class=infrastructure.DbInstance,
    froms=[(infrastructure.SoftwareComponent, relations.Has)]
),
```

When storing a transformed model in a loader the
`base_loaders.store_transformed_model` function should be used, since this
ensures that the reliability of the object is set, and the relation to the raw
data.

#### Ghosts

Sometimes during transformations the creation or presence of one transformed
infrastructure object implies the presence of another related infrastructure
object, but without more information about it being available. In those cases
the 'implied' object is created with a `_reliability` set to 0 and none of its
fields containing any data. This object is referred to as a *ghost*. Ghosts do
have a relation to the raw data object which proved it, and any other objects it
should relate to from the same transformation.

