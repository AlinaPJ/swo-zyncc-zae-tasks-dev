# Inventory

## What is this

These files can be seen as a reference library. By having a single place with
the normalized version to represent something the chance of a typo causing an
analysis to fail is less likely.

Most modules here contain enums, which contain normalized versions of certain
things. This can be virtual, e.g. products and licenses, or tangible, e.g. cpus
and physical machines. These objects can be referenced by catalogs, filters,
reports, etc.

## `bibliography`

Use `bibliography.Bib` indicate the source of information for a line in a lookup table:

```python
{…, '_references': [bibliography.Bib.EVENT_PROCESSING]},
```

## `cpus` and `physical_machines`

The `cpus.CpuRepo` and `physical_machines.PhysicalMachineRepo` are used to fill the database
with reference objects to which found Cpus and PhysicalMachines can be linked.

## `features`

The `features.DbFeatureName` and `features.OemFeatureName` are used in lookup tables and
transformations:

```python
'active data guard': {'name': DbFeatureName.ACTIVE_DATA_GUARD.value},
```

and in identification to ensure the correct features are referenced:

```python
{
    …,
    'filters': {
        'name': DbFeatureName.REAL_APPLICATION_CLUSTERS.value,
        'used': True,
    },
},
```

## `licenses` and `products`

One of the uses for `products.ProductName` and `licenses.License` is in the license mappings
training data to automatically assign licenses based on the used products:

```python
(
    products.ProductName.JDK,
): (
    licenses.License.JAVA_SE,
),
```

## `software`

This module is more general and simply contain shortcuts which can be used to
partially construct objects in lookup tables. For example to fill the product publisher
and name, where the entry in the lookup table adds the specific edition and version:

```python
{**software.ORACLE_JRE_PUBLIC, 'edition': 'enterprise', 'version': '8'},
```

## `utils`

This module contains various useful lists and functions. For example the
`get_machine_name_field` can be used in reports to determine which field from the
`AbstractMachine` should be used to identify the machine by:

```python
ReportField('Machine', machine, get_machine_name_field(machine)),
```
