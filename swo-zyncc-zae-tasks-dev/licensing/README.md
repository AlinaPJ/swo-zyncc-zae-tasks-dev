# Licensing

## What does this do

These tasks process all possible metrics which can apply to a ConsolidatedAbstractMachine.
The calculated metric quantities, determined groupers, and encountered errors are linked to
ConsolidatedAbstractMachines as LicensableUnits. Each LicensableUnit can contain multiple
metric quantities. These are then used to determine the deployed quantities for specific
sets of SoftwareProducts.

## File structure

The filenames here can be a bit confusing since there are multiple different
catalogs and some similar names. To understand what is used where it can be easiest
to start from a task and check which modules it uses.

This stage contains two different catalogs, the metrics/licensing catalog in `catalog_metrics.py`
and the quantifications catalog in `catalog_quantifications.py`.

## Licensing 

The logic implemented in these metrics is currently focused on the licensable unit logic
by Oracle. Oracle has defined a 'Processor' unit, the quantity of which depends on many factors,
such as if virtualization technologies are used and which CPUs are in the machines it is running
on. It is also calculated differently for enterprise and standard editions of Oracle programs.
An overview of different scenarios on which the implemented metrics are based can be found
here: <https://softwareone-services.atlassian.net/wiki/spaces/zcd/pages/359821965/Licensable+Unit+Logic+Oracle>.

### Enums

The `metrics.py` file stores several enums with relevant information that is used by many other files,
such as in the catalog. The main being the `Metric` enum.
The `name` (accessed via `Metric.METRIC_NAME.name`) is used as the
name of the metric. The `value` of the metric has 3 components to it: `full_name`,
`function`, and `category`.
The `full_name` is the display string for the metric. `function` represents the function used to calculate
that metric from `metric_functions.py`. `category` is the type of metric, referencing
the `MetricCategory` enum. The `MetricCategory` enum has the `name` and `value` attributes, with
the `name` attribute showing the shorthand version of the name (if relevant) and the `value`
attribute showing the full version (mainly for display in reports).

```python
{
    NUP_ASSUMED_USAGE = ('Assumed Named User Plus', metric_functions.nup_assumed_usage, MetricCategory.NUP)
},
```

NUP processor variations stored in `NupProcMetricSuffix` have an additional `factor` attribute which is the
multiplicative factor of the NUP per processor metric (such as 10 for 10 NUP per processor).

The `Quantifier` enum stored in `quantifiers.py` has the same features, except it lacks the `function`
attribute as it is just used to group metrics together.

### Catalog 

The catalog (`METRICS` list in `metrics.py`) is a list of sections, each section is a dictionary. Each section
must have the following keys: `'name'`, `'key'`, and `'metric'`. The `key` from these
sections is used to store the resulting quantity, grouper (with suffix `_grouper`) on the
LicensableUnit. Errors are saved on a separate MetricCalculationMessage model with the `key` and
the message itself as attributes and a `BelongsTo` relation to the LicensableUnit. For example:

```python
{
    'name': metric.full_name  # 'Assumed Named User Plus',
    'key': metric.name  # 'NUP_ASSUMED_USAGE',
    'metric': metric.function  # metric_functions.nup_assumed_usage,
},
```

This would result in these fields and (example) values as part of a LicensableUnit:

```
LicensableUnit(
    …,
    NUP_ASSUMED_USAGE=9,
    NUP_ASSUMED_USAGE_grouper='bashir',
)
```

with a `BelongsTo` relation from:

```
MetricCalculationMessage(
    metric_key='NUP_ASSUMED_USAGE',
    message="threads_per_core field is missing in consolidated_tangible_cpu/1701. Default value is '2'"
)
```


### Oracle Processors

Some metrics, specifically those for Oracle Processors, are by default for
enterprise edition products. For standard edition products there can be conditions which
must be met by a machine to be able to use standard edition metrics, in some cases
enterprise edition calculation have to be used even for standard edition products. Metrics
specific for standard edition products for the same metric have the same key but with the
suffixes `_SE` and `_SE_12`.

### Grouper

Each calculated metric also has a grouper value associated with it. This is because
the metric can be relevant at a higher level and be relevant for multiple machines.
For example if multiple virtual machines are running on the same physical machine the grouper
for the `PHYSICAL_MACHINE_HOST` metric for each of those virtual machines would identify
the same physical machine. 

### Defaults

The metrics will often use values on specific fields on models to perform calculations
and determine quantities. However, in some cases a value might be missing (not an unresolved
conflict) on an object in which case ZAE will check if a default value is available for
this model and use that instead. The overall defaults are defined in the `defaults` module.
For the ConsolidatedCpu and ConsolidatedPhysicalMachine models, if available, a related CpuModel
or PhysicalMachineModel will be used to provide defaults.

When a default is used in a metric calculation an error message (stored in a related
MetricCalculationMessage model) will indicate a default value was used because some
data was missing.

## Quantifications

Once the LicensableUnits and SoftwareProducts are available for ConsolidatedAbstractMachines
the quantifications can determine the applicable quantities per section in its catalog.

### Catalog

The catalog is a list of sections, each section is a dictionary. Each section
must have the following keys: `'name'`, `'filters'`, and `'quantifier'`. For example:

```python
(
    {
        'name': 'Oracle Database - enterprise edition',
        'filters': {
            'publisher': 'oracle',
            'name': 'database',
            'edition': 'enterprise',
        },
        'quantifier': Quantifier.PROC.name,
    },
)
```

### Quantifiers

There are two main groups for quantifiers: Oracle Processors and Named User
Plus. The Oracle Processors quantifiers are divided into separate versions for
the different editions: Enterprise, Standard, and Standard 1-2. There is also a
variant which ignores the VMware vCenter level and starts from VMware clusters.
The Named User Plus is based on the number of users of the database (humans and
non-humans), currently this is assumed to be 1 for each
ConsolidatedAbstractMachine. Each of these quantifiers consists of a list of
metric keys in a specific order.

The reason order is important is for the order in which LicensableUnits will be
grouped and for cases where use of later (child/descendant) keys result in a
smaller total quantity those will be used instead. However, there are
additional conditions here, when certain metric keys apply they can not be
broken down into smaller sub-components. These are listed in the
`UNSUBBABLE_METRICS` list. Additionally, if a metric key from a specific logic
group applies it can not be broken into sub-components from a different
logic group. Example logic groups are 'vmware' and 'ovm'.

### Quantity calculation

For each section in the quantifications catalog a quantity will be determined.

The first step is collecting all the applicable LicensableUnits. This is done by
finding LicensableUnits which belong to ConsolidatedAbstractMachines to which
SoftwareProducts belong which match the filters defined in the section.

Now a recursive process begins which starts with the first metric key and groups
the licensable units based on having the same grouper value for that key, those that do not
have the key are all grouped together. Within a group the quantity for the key
is then taken as the quantity at this level (the value should be the same for
all objects in the group). Next, if this metric can be divided into
sub-components, the group of licensable units is again grouped based on the
groups for the next metric key. For each of these groups the same process
happens; take the quantity at this level, and if possible check if these can be
grouped into smaller groups. This continues until a level is reached which is
not allowed to be divided into smaller groups, or the end of the list of metrics
is reached. Then these sub-components go back up to the higher levels. At each
higher level the sum of all sub-components is taken and compared to the quantity
at that level. If the sum is smaller it is taken instead and passed to the next
higher level, along with its components. During this process the exact level and grouper
for which the quantity was used is tracked. The final quantity that emerges will
be accompanied by a list of all components which make up the total quantity.

#### Example

Imagine that for a given set of SoftwareProduct filters these LicensableUnits
were found (the comment letters will be used to refer to the specific objects):

```python
[
    # A
    LicensableUnit(
        VMWARE_VCENTER=13,
        VMWARE_VCENTER_grouper='medbay',
        VMWARE_CLUSTER=9,
        VMWARE_CLUSTER_grouper='bashir',
    ),
    # B
    LicensableUnit(
        VMWARE_VCENTER=13,
        VMWARE_VCENTER_grouper='medbay',
        VMWARE_CLUSTER=1,
        VMWARE_CLUSTER_grouper='crusher',
    ),
    # C
    LicensableUnit(
        PHYSICAL_MACHINE_HOST=1701,
        PHYSICAL_MACHINE_HOST_grouper='enterprise',
    ),
    # D
    LicensableUnit(
        PHYSICAL_MACHINE_HOST=1701,
        PHYSICAL_MACHINE_HOST_grouper='enterprise',
        IBM_LPAR_CPU_POOL=7,
        IBM_LPAR_CPU_POOL_grouper='holodeck',
    ),
    # E
    LicensableUnit(
        PHYSICAL_MACHINE_HOST=74656,
        PHYSICAL_MACHINE_HOST_grouper='voyager',
        IBM_LPAR_CPU_POOL=2371,
        IBM_LPAR_CPU_POOL_grouper='the doctor',
        IBM_LPAR=10,
        IBM_LPAR_grouper='emh',
    ),
    # F
    LicensableUnit(
        PHYSICAL_MACHINE_HOST=74656,
        PHYSICAL_MACHINE_HOST_grouper='voyager',
        IBM_LPAR_CPU_POOL=2371,
        IBM_LPAR_CPU_POOL_grouper='the doctor',
        IBM_LPAR=10,
        IBM_LPAR_grouper='emh',
    ),
    # G
    LicensableUnit(
        PHYSICAL_MACHINE_HOST=74656,
        PHYSICAL_MACHINE_HOST_grouper='voyager',
        IBM_LPAR_CPU_POOL=2371,
        IBM_LPAR_CPU_POOL_grouper='the doctor',
        IBM_LPAR=20,
        IBM_LPAR_grouper='ech',
    ),
    # H
    LicensableUnit(
        PHYSICAL_MACHINE_HOST=74656,
        PHYSICAL_MACHINE_HOST_grouper='voyager',
        IBM_LPAR_CPU_POOL=2369,
        IBM_LPAR_CPU_POOL_grouper='kes',
    ),
]
```

And this list of metrics:

```python
[
    'VMWARE_ALL_VCENTERS',
    'VMWARE_VCENTER',
    'VMWARE_CLUSTER',
    'PHYSICAL_MACHINE_HOST',
    'IBM_LPAR_CPU_POOL',
    'IBM_LPAR',
]
```

The very first step will be grouping all LicensableUnits for the
`VMWARE_ALL_VCENTERS` key. Since none have this key all will be in the same
group with a quantity of `∞` (infinity) for this metric to indicate it does not
apply. Then the next key `VMWARE_VCENTER` is used to group these
LicensableUnits, this results in group `AB` with grouper `medbay` and quantity
`13`, and `CDEFGH` with no key and quantity `∞`. Now first consider group `AB`,
the metric key `VMWARE_VCENTER` is unsubbable, so no other metrics will be
checked for this group, even though they have the `VMWARE_CLUSTER` key. For
group `CDEFGH` no quantity was found for this key so the next metric is considered.
This group also has no quantity for `VMWARE_CLUSTER`, so the entire group moves on
to `PHYSICAL_MACHINE_HOST`. This metric splits the group into two: `CD` with
quantity `1701` and grouper `enterprise`, and `EFGH` with quantity `74656` and
grouper `voyager`. For group `CD` the next metric `IBM_LPAR_CPU_POOL` splits the
group into `C` with no key, so quantity `∞`, and `D` with quantity `7` and
grouper `holodeck`. Neither has `IBM_LPAR` so we can ignore that here. Now these
sub-components go back up the chain, so `C` and `D` individually have quantities
`∞` and `7`, the sum of which is `∞`, which is bigger than the quantity for `CD`
for the `PHYSICAL_MACHINE_HOST` metric with quantity `1701`. So the `1701`
quantity is kept for `CD`. Group `EFGH` can now be considered again, for
`IBM_LPAR_CPU_POOL` the group is split into `EFG` with quantity `2371` and
grouper `the doctor`, and `H` with quantity `2369` and grouper `kes`. The `EFG`
group is then grouped by `IBM_LPAR` which results in `EF` with quantity `10` and
grouper `emh`, and `G` with quantity `20` and grouper `ech`. There are no
further metrics to look at so these also go back up the chain. The sum of the
quantities for `EF` and `G` is `30`, which is less than the quantity `2371`
these have for the `IBM_LPAR_CPU_POOL` metric, so `30` is kept. For the group
with `H` no further metrics apply so it does not need to be checked further. For
the combination of groups `EFG` and `H` the quantity is the sum of `30` and
`2369`, so `2399`. The quantity `2399` for group `EFGH` is less than `74656` for
this group at the next level `PHYSICAL_MACHINE_HOST`, so again `2399` is kept.
Finally this results in a total quantity which is the sum of groups `AB`, `CD`,
and `EFGH`: `13`, `1701`, and `2399` which is `4113`. The components of this
total quantity are:

- `13` from vCenter 'medbay'
- `1701` from Physical Host Machine 'enterprise'
- `10` from IBM LPAR 'emh'
- `20` from IBM LPAR 'ech'
- `2369` from IBM LPAR CPU Pool 'kes'

This is a visual representation of this process. Each level is marked by the
metric that is checked. Each box represents a group of licensable units at that
level with the same grouper key, and the shown quantity. The final components
are marked by the thicker boxes:

```
VMWARE_ALL_VCENTERS
                     ╭──────────╮
                     │ None     │
                     ├──────────┤
                     │ ABCDEFGH │
                     │ ∞        │
                     ╰─┬───────┬╯
VMWARE_VCENTER       ╭─╯       ╰─╮
              ┏━━━━━━▼━━━┓  ╭────▼─────╮
              ┃ medbay   ┃  │ None     │
              ┠──────────┨  ├──────────┤
              ┃ AB       ┃  │ CDEFGH   │
              ┃ 13       ┃  │ ∞        │
              ┗━━━━━━━━━━┛  ╰────┬─────╯
VMWARE_CLUSTER                   │
                                 │
                            ╭────▼─────╮
                            │ None     │
                            ├──────────┤
                            │ CDEFGH   │
                            │ ∞        │
                            ╰─┬───────┬╯
PHYSICAL_MACHINE_HOST       ╭─╯       ╰─╮
                     ┏━━━━━━▼━━━┓  ╭────▼─────╮
                     ┃enterprise┃  │ voyager  │
                     ┠──────────┨  ├──────────┤
                     ┃ CD       ┃  │ EFGH     │
                     ┃ 1701     ┃  │ 74656    │
                     ┗━┯━━┯━━━━━┛  ╰─┬───────┬╯
IBM_LPAR_CPU_POOL      │  │          │       │
              ╭────────╯  │          │       ╰────────╮
       ╭──────▼───╮  ╭────▼─────╮  ╭─▼────────╮  ┏━━━━▼━━━━━┓
       │ None     │  │ holodeck │  │the doctor│  ┃ kes      ┃
       ├──────────┤  ├──────────┤  ├──────────┤  ┠──────────┨
       │ C        │  │ D        │  │ EFG      │  ┃ H        ┃
       │ ∞        │  │ 7        │  │ 2371     │  ┃ 2369     ┃
       ╰──────────╯  ╰──────────╯  ╰─┬───────┬╯  ┗━━━━━━━━━━┛
IBM_LPAR                           ╭─╯       ╰─╮
                            ┏━━━━━━▼━━━┓  ┏━━━━▼━━━━━┓
                            ┃ emh      ┃  ┃ ech      ┃
                            ┠──────────┨  ┠──────────┨
                            ┃ EF       ┃  ┃ G        ┃
                            ┃ 10       ┃  ┃ 20       ┃
                            ┗━━━━━━━━━━┛  ┗━━━━━━━━━━┛
```
