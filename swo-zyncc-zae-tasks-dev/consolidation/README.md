# Consolidation

## What does this do

After raw data loading there might be multiple raw data sources which prove the
same infrastructure. Transformations can therefore create the same object
multiple times, each proven by different bits of raw data. The purpose of
consolidation is finding those objects that are actually the same and combining
them into one, while also preserving all the relations to other objects.

Initially, to keep a record of what the state of the infrastructure was
before consolidation a new copy is created for each infrastructure (and
tangible) object, for any relevant relations new copies are also created. If
either of the sides of a relation pointed to an infrastructure object that will
now point to the new object. All these copied objects are *Consolidated*
objects, as such a `Consolidates` relation points from the new object to the
original infrastructure object. These consolidated objects are the ones which
will actually be merged and updated by consolidations.

### Ghostbusting

Transformations sometimes create *ghosts*, these need to be merged with other
non-ghost objects. Since the ghosts themselves have no data they are usually
merged based on their related objects and the data and relations of the target
object.

### Cardinality rules

For some related objects the cardinality of the relation is known, i.e. it can
be a one-to-one, one-to-many, or many-to-many relation. At various stages during
consolidation the cardinality rules are checked and enforced.

### Aftermath

Ideally after consolidation there should be no ghosts left, and all other
objects which represent the same thing should have been consolidated.

## File structure

The Microsoft (`data_layer`) hardware infrastructure report includes a **Power State**
column sourced from the consolidated machine's `powerstate` field. It is blank when
no power state is available. The Oracle report layout is unchanged.

First the `prepare_consolidation` task creates the copy of all the
infrastructure objects. Then the `ghostbusting` task consolidates ghosts,
after which the `consolidate` tasks performs the remaining consolidations. Catalogs
containing the actual consolidation rules are in the `catalogs` directory.

## Catalog structure

Each catalog is a list of sections, each section is a dictionary which either
groups other (sub)sections or specifies the rules for consolidating objects.
Each section must have a `'name'`. A section which groups subsections those must
be listed under the `'subsections'` key. For example:

```python
{
    'name': 'AbstractMachine consolidation rules',
    'subsections': […],
},
```

For consolidation sections the `'model_class'` must always be given, since
consolidation works on a specific database table when combining objects. The
model must always be a `Consolidated` model. For example:

```python
{
    'name': 'SoftwareComponents via all this and that',
    'model_class': infrastructure.ConsolidatedSoftwareComponent,
    …,
},
```
For each consolidation section the `'allow_conflicting_machine_types'` key can be
used to allow consolidation of objects with incompatible machine types. The value of the key
is a boolean, if set to `True` consolidation will be allowed, if set to `False` (the default) consolidation
will not be allowed between Abstract Machines with machine types that are not compatible.
The value of this key only affects the consolidation for objects of type `AbstractMachine`.

Example usage:

```python
{
    'name': 'AbstractMachines via all this and that',
    'model_class': infrastructure.ConsolidatedAbstractMachine,
    'allow_conflicting_machine_types': True,
    …,
},
```


The other required or used fields depends on the desired consolidation method.
The workings of each and how to specify consolidation options is described in
the following sections.

### Origin-destination

This method is most commonly used in ghostbusting and for a few other
consolidation rules. This method starts from an origin object, i.e. each of the
objects matched by the given `'origin_filters'`. Then relations to other objects
are followed to arrive at a destination object (of the same type, given by the
`'model_class'`). The destination can also be filtered according to
`'destination_filters'`. For example:

```python
{
    …,
    'origin_filters': {
        '_reliability': 0,
    },
    'destination_filters': {
        '_reliability__ne': 0,
        'type': SoftwareComponentType.MIDDLEWARE,
    },
},
```

There are two ways to define the path to the destination object.

#### Origin and destination source

In this case only the raw data model origin source which proves the origin object 
and the destination source which proves the destination object need to be given. 
The relation between the origin object and the destination object (which are going 
to be consolidated) is as follows:

- Starting from the origin object
- Via `Proves` to the origin source
- Via `FoundIn` to the `EvidencFile`
- Via `Contains` to the `EvidencSet`
- Via `Contains` to the `EvidencFile`
- Via `FoundIn` to the destination source
- Finally via `Proves` to the destination object

After retrieving and filtering the origin and destination objects their related raw
data (origin and destination sources) is retrieved. Then a grouping is made using
`_evidence_set_id` and `_reference_key` on those raw data objects (all origin
and destination sources with the same `_evidence_set_id` and `_reference_key`
are grouped together). Finally, the origin and destination objects (which are
found by 'Proves' relation with origin/destination source) are consolidated within
the group. Only one destination object is kept per `_evidence_set_id` and
`_reference_key` combination.

Defining this in a catalog section requires setting the `'origin_source'` and
`'destination_source'` keys. For example:

```python
{
    …,
    'origin_source': unix.LparstatIw,
    'destination_source': unix.Prtconf,
},
```

If the `only_pairs` option is enabled, groups which have multiple destination objects
per `_evidence_set_id` and`_reference_key` combination are discarded. Each final group 
with origin and destination objects must have at least one destination object 
for the group to be consolidated. 

#### Path to destination

In this case the full path from the origin object to potential destination
objects needs to be given. The `'path_to_destination'` key is used to specify
this path. A list of alternating relation-direction-models should be given, ending with
the same model as the `'model_class'` for the section. For example:

```python
{
    …
    'model_class': infrastructure.ConsolidatedDbInstance,
    'path_to_destination': path_creator(
        relations.Proves, FROM, oracle_db.MgmtLicensedTargets,
        relations.JoinedWith, TO, oracle_db.MgmtTargets,
        relations.Proves, TO, infrastructure.ConsolidatedDbInstance,
    ),
},
```

### Group-by

This method is more commonly used for the consolidation of objects with data.
Here the objects to consolidate are first filtered based on the given
`'filters'`. For example:

```python
{
    …,
    'filters': {
        'name__like': 'bash%',
        path_creator(
            relations.IsOn,
            TO,
            infrastructure.ConsolidatedSoftwareComponent,
            'type',
        ): SoftwareComponentType.DATABASE.OPERATING_SYSTEM,
        path_creator(relations.RefersTo, FROM, infrastructure.ConsolidatedVirtualConfiguration): False,
    },
},
```

All objects in this selection are then grouped based on various criteria, each
group is then combined into one object. Grouping can be done based on data in
the objects, the fields to take into account are given via `'group_by_fields'`.
For example:

```python
{
    …,
    'group_by_fields': [
        'name',
        'domain_name',
        'ip_address',
    ],
},
```

It is also possible to group objects based on other objects related to them. This uses
a similar structure to filtering on related objects, paths are the keys, then dictionaries
as values to specify filters. The fields of the related object to group on can be given
via the `_fields` key of the dictionary. The value must be a list of fields, to group on
exact related objects use the `_id` field. The related objects used for grouping can be filtered
by providing additional filter conditions next to the `_fields`. For example:

```python
{
    …,
    'group_by_related': {
        path_creator(relations.IsConnected, infrastructure.ConsolidatedDbInstance): {'_fields': ['_id']},
        path_creator(relations.IsOn, infrastructure.ConsolidatedSoftwareComponent): {
            '_fields': ['name', 'edition'],
            'type': SoftwareComponentType.DATABASE,
        },
    },
},
```

To easily constrain grouping by requiring the objects to be proven
by files from the same evidence set or evidence sets with the same collection id, the following
options can be used, the paths to raw data which has this information will automatically
be constructed. For example:

```python
{
    …,
    'group_by_evidence_set': True,
    'group_by_collection_id': True,
},
```

If grouping by version, the `group_by_compatible_version` flag can be used to
group versions based on compatibility rather than strict equality. For example:
objects with version `1.3` and `1.3.4` will be grouped. This compatibility only
works for dotted version notation, other version notations will be grouped using
strict equality. If there is overlap of versions, they will not be grouped. For
example, the versions `1.4`, `1.4.6`, `1.4.7` are not grouped. When the
`group_by_compatible_version` flag is set, `version` must be in the
`group_by_fields` list. For example: 

```python
{
    …,
    'group_by_fields': [
        'version',
    ],
    'group_by_compatible_version': True,
},
```

### Group by similarity

In cases where it is necessary to group objects of the same type by how many
similar fields they have the `group_by_similar_fields` key can be used to specify 
which fields should be considered alongside their similarity threshold values.
The `min_similar_fields` key is also used to determine how many
similar fields objects should share before being considered for consolidation.
For example:

```python
{
    …,
    'min_similar_fields': 2,
    'group_by_similar_fields': {
        'username': 0.7,
        'first_name': 0.7,
        'last_name': 0.7,
    }
},
```

In addition to the previous grouping, it is possible to look group by other objects
related to the main object. This is done using the`group_by_similar_related` key.
The format is mostly similar to the `group_by_similar_fields` key except all the
fields and their similarity thresholds are stored as a value in a simple dictionary.
The keys for this dictionary are the paths to other objects related to the model being
consolidated. For example, to group AbstractMachines that are on PhysicalMachines
with similar manufacturers and models:

```python
{
    …,
    'model_class': infrastructure.ConsolidatedAbstractMachine,
    'min_similar_fields': 2,
    'group_by_similar_related': {
        path_creator(relations.IsOn, TO, tangible.ConsolidatedPhysicalMachine): {
            '_fields': {
                'manufacturer': 0.7,
                'model': 0.7,
            },
        },
    },
},
```

## Object consolidation

When objects are consolidated, their fields are merged. However, if these objects
have conflicting values for the same field, extra steps need to be taken. Objects
can have different reliabilities, in case of conflicts those with a higher
reliability will win over the others. In case of conflicts between objects with
equal reliability neither wins and the field is marked a 'conflicting'. This
section will explain more thoroughly how this happens.

The consolidation rules explained above will result in groups of objects to
consolidate, each of these groups will contain two or more objects. The objects
in one group are grouped again by their reliability. Then we start with the
group with the highest reliability. All fields for which there are no conflicts
are added to the final object, fields with conflicts are kept empty and marked
as conflicting. Then the next highest group is considered, for this group only
fields not yet encountered (both with and without conflicts) are considered in
the same way, and so on until all groups have been checked. All fields which has
conflicts are listed in a special attribute on the model, the conflicting values
are not added to the final model but can still be found by backtracking the
`Consolidates` relations. For example, the following group:

```python
[
    infrastructure.ConsolidatedSoftwareComponent(
        _reliability=90,
        name='bashir',
        type='doctor',
        edition='human',
    ),
    infrastructure.ConsolidatedSoftwareComponent(
        _reliability=90,
        name='bashir',
        edition='augment',
    ),
    infrastructure.ConsolidatedSoftwareComponent(
        _reliability=75,
        name='bashir',
        publisher='zimmerman',
        edition='hologram',
    ),
    infrastructure.ConsolidatedSoftwareComponent(
        _reliability=31,
        type='spy',
    ),
    infrastructure.ConsolidatedSoftwareComponent(
        _reliability=0,
    ),
]
```

Would result in this final object:

```python
infrastructure.ConsolidatedSoftwareComponent(
    _reliability=90,
    _conflicts=['edition'],
    name='bashir',
    publisher='zimmerman',
    type='doctor',
)
```
