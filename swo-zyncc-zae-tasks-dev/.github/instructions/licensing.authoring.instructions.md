---
description: "Use when adding/extending licensing metrics, quantifications, conditional licensing (Yes*) or SDD licensing warnings — step-by-step walkthrough, worked examples, templates."
excludeAgent: "code-review"
---
# Licensing — authoring guide

Companion to `.github/instructions/licensing.instructions.md` (the rules). `licensing/README.md`
describes the quantity algorithm in detail; read it before changing `licensing/quantifiers.py`.

## The two phases

| Phase | Tasks | Input | Output |
| --- | --- | --- | --- |
| Metric calculation | `licensing/licensing_0.py` … `licensing/licensing_3.py` (machines, `slice(i, None, 4)` each), `licensing/licensing_individuals.py` | `ConsolidatedAbstractMachine` / `ConsolidatedIndividual` | `LicensableUnit` (`BelongsTo` the machine/individual), `MetricCalculationMessage` |
| Quantification | `licensing/quantify.py` | `SoftwareProduct` + `LicensableUnit` | `RequiredLicense` (`Quantifies` the products) |

Metrics are computed once per machine for every metric, independent of products; quantification
then picks, per product, the metric list of its quantifier. This keeps infrastructure logic
(metrics) separate from product logic (catalog) and lets many products share the same metrics.

## Concepts

- **Metric**: how much a machine consumes under one licensing scenario (e.g.
  `PHYSICAL_MACHINE_HOST`, `VMWARE_CLUSTER`, `NUP_CLIENT_25`). `Metric` members carry `full_name`,
  `function`, `category` (`MetricCategory.PROC` / `NUP` / `INDIVIDUAL`) and `technology`
  (`MetricTechnology`).
- **Quantifier**: `Quantifier` members in `licensing/quantifiers.py` carry only `full_name` and
  `category`. The ordered metric list for each quantifier comes from `get_grouped_metrics()`.
- **Grouper**: each metric writes `<KEY>` (quantity) and `<KEY>_grouper` (entity identity) on the
  `LicensableUnit`. Units with the same grouper are the same entity and are counted once.
- **Core factor**: Oracle multiplier per CPU type from `licensing/oracle_core_factors.py`.

### Grouper examples

| Metric | Grouper | Effect |
| --- | --- | --- |
| `PHYSICAL_MACHINE_HOST` | physical machine `_id` | VMs on one host counted once; hosts summed |
| `VMWARE_CLUSTER` | cluster `ConsolidatedVirtualConfiguration._id` | All VMs in the cluster share one quantity |
| `VMWARE_ALL_VCENTERS` | `'all vCenters'` | One quantity for the whole estate |
| `NUP_CLIENT_<n>` | `'client'` | `n` counted once overall |
| `NUP_ASSUMED_USAGE`, `NUP_SERVER_10` | machine `_id` | One per machine |
| `INDIVIDUAL` | individual `_id` | One per individual |

## Phase 1: metrics

### Metric definition (`licensing/metrics.py`)

```python
class Metric(MetricEnum):
    VMWARE_CLUSTER = (
        'VMware Cluster Cores',
        metric_functions.vmware_cluster,
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_CLUSTER_SE = (
        'VMware Cluster Occupied Sockets SE',
        partial(metric_functions.vmware_cluster, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_CLUSTER_SE_12 = (
        'VMware Cluster Occupied Sockets SE1-2',
        partial(metric_functions.vmware_cluster, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
```

Catalog sections are built from members:

```python
PROCESSOR_METRICS = [
    {'name': metric.full_name, 'key': metric.name, 'metric': metric.function}
    for metric in [Metric.PHYSICAL_MACHINE_HOST, ..., Metric.FLOATING_MACHINE_HOST_SE_12]
]
METRICS = [*PROCESSOR_METRICS, *NUP_METRICS]
```

NUP-per-processor members (`NupProcMetric`) are generated from every PROC metric and
`NupProcMetricSuffix` (`NUP_PROC_10`, `NUP_PROC_25`); `process_machine_metrics` stores them as
`<PROC_KEY>_NUP_PROC_10` / `_NUP_PROC_25` = PROC quantity × factor.

### Metric function contract (`licensing/metric_functions.py`)

```python
def <technology>_<scope>(machine, max_number_of_sockets=None):
    errors = []

    configuration = get_one_related_model_apply_inapplicable_error(machine, <path>)  # InapplicableError if absent
    grouper = configuration._id

    values, new_errors = get_model_required_fields(configuration, ['<field>'])  # defaults + messages
    errors.extend(new_errors)

    quantity = ...
    return quantity, grouper, errors
```

How `process_machine_metrics` (`licensing/utils.py`) treats the outcome:

| Outcome | Effect |
| --- | --- |
| Returns a truthy quantity | `<KEY>`, `<KEY>_grouper` (and NUP-per-processor keys for PROC) saved; `calculated` count |
| Returns errors | Messages saved as `MetricCalculationMessage`; section impact raised to the error's impact; `Default` messages set `<KEY>_default_used` |
| Raises `InapplicableError` | Counted as `inapplicable`; impact SUCCESS; nothing saved |
| Raises `MissingRelationError` / `MissingDataError` | Counted; message saved; nothing saved for the key |

Example — the real physical-host logic (simplified):

```python
def physical_machine_host(machine, max_number_of_sockets=None, classification_type=None, allocated_cores=None):
    physical_machine = get_one_related_model_apply_inapplicable_error(
        machine, path_from_abstract_machine_to_physical_machine
    )
    grouper = physical_machine._id
    cpu = get_one_related_model_apply_missing_relation_error(physical_machine, path_from_physical_machine_to_cpu)
    errors = check_cpu_manufacturer(cpu)  # AMD -> PotentialError
    if max_number_of_sockets is None:
        core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
        total_cores, new_errors = get_physical_machine_total_cores(physical_machine, cpu)
        quantity = total_cores * core_factor
    else:  # SE / SE1-2: occupied sockets
        quantity = physical_machine.number_of_cpus  # InapplicableError if sockets > max
    return quantity, grouper, errors
```

### Oracle core factors (`licensing/oracle_core_factors.py`)

```python
DEFAULT_ORACLE_CORE_FACTOR = 0.5

ORACLE_CORE_FACTORS = {
    ('sun', 'ultrasparc', 't1'): 0.25,
    ('oracle', 'sparc', 't3'): 0.25,
    ('amd', 'epyc', r'7[a-z0-9]{2}3'): 0.5,
    # (manufacturer, family regex, model regex): factor
}
```

`get_oracle_cpu_core_factor(cpu)` returns 1 for single-core CPUs, otherwise the first entry where the
manufacturer is equal and both regexes `re.search` the CPU family/model; no match →
`DEFAULT_ORACLE_CORE_FACTOR` plus a `MissingLookupValueError`. The task
`licensing/oracle_core_factor_not_found.py` lists CPUs without a match. Example: 2 × 16-core Intel
Xeon (factor 0.5) = 32 × 0.5 = 16 processors.

### Defaults (`licensing/defaults.py`)

Missing fields are filled from a related `CpuModel` / `PhysicalMachineModel` when available, else from
publisher-agnostic defaults (e.g. CPU `number_of_cores` 8, `threads_per_core` 2) and
`licensing/defaults_publishers.py`. Each default produces a message "… Default value is '<v>'".

## Phase 2: quantification

### Catalog (`licensing/catalog_quantifications.py`)

```python
QUANTIFICATIONS = [
    *[
        {
            'name': f'Oracle - {name.value} - {edition}',
            'filters': {'publisher': 'oracle', 'name': name.value, 'edition': edition},
            'quantifier': quantifier.name,
        }
        for name, edition, quantifier in [
            (ProductName.DATABASE, 'standard', Quantifier.PROC_SE),
            (ProductName.DATABASE, 'standard 1', Quantifier.PROC_SE_12),
            (ProductName.DATABASE, 'standard 2', Quantifier.PROC_SE_12),
            (ProductName.DATABASE, 'enterprise', Quantifier.PROC),
        ]
    ],
    *[
        {
            'name': f'Oracle - {name.value} option / management pack',
            'filters': {'publisher': 'oracle', 'name': name.value},
            'quantifier': Quantifier.PROC.name,
        }
        for name in [ProductName.ORACLE_DB_OPTION_ADVANCED_COMPRESSION, ProductName.ORACLE_DB_OPTION_PARTITIONING]
    ],
]
```

A product can appear in several sections with different quantifiers (e.g. `database` /
`enterprise` under `PROC` and `NUP_PROC_25`); each yields its own `RequiredLicense` rows.

### Quantifiers and NUP minimums in use

| Quantifier | Meaning | Example products |
| --- | --- | --- |
| `PROC` / `PROC_SE` / `PROC_SE_12` | Processor (EE, SE, SE1/SE2) | Database EE / SE / SE1, SE2 |
| `NUP_PROC_25` | 25 NUP per processor | Database EE, EE options/packs |
| `NUP_PROC_10` (`_SE`) | 10 NUP per processor | WebLogic and other middleware |
| `NUP_CLIENT_5`, `NUP_CLIENT_20`, `NUP_CLIENT_25`, `NUP_CLIENT_50` | Fixed minimum per client | Database SE/SE1/EEP (5), BI (20/25) |
| `NUP_SERVER_10` | 10 NUP per physical server | Database SE2 |
| `NUP_ASSUMED_USAGE` | 1 per machine | Database Personal, Java Desktop Subscription |
| `INDIVIDUALS` | 1 per individual | SAP and EBS products |

NUP example: a machine with 7 cores × 0.5 = 3.5 processors gives `<KEY>_NUP_PROC_25` = 87.5; the
quantity is rounded up once on the total (`calculate_quantity`).

### Metric order and sub-capacity

```python
get_grouped_metrics()
# {'PROC': ['VMWARE_ALL_VCENTERS', 'VMWARE_VCENTER', 'VMWARE_CLUSTER', 'VMWARE_STANDALONE_HOST', ...],
#  'PROC_SE': ['VMWARE_ALL_VCENTERS_SE', ...], 'NUP_PROC_25': ['VMWARE_ALL_VCENTERS_NUP_PROC_25', ...], ...}
```

With `vmware_cluster=True` the vCenter metrics are left out. `calculate_quantity` groups units by the
first metric's grouper, takes the group quantity once, then recurses into the next metric and uses
the children only if their sum is strictly smaller (sub-capacity). `UNSUBBABLE_METRICS` and the
logic-group rule stop the recursion.

### Worked example: VMware cluster

Cluster with 4 ESXi hosts × 24 cores, Intel (0.5): each host's `physical_machine_host` = 12;
`VMWARE_CLUSTER` = 48 for every VM in the cluster, all with the same grouper → one group → 48
processors once. In the cluster-level run (`vmware_cluster=True`) one `RequiredLicense` component
with quantity 48 is created for that grouper.

### Worked example: physical machines

Three physical hosts with 16, 20 and 15 PROC each have distinct `PHYSICAL_MACHINE_HOST_grouper`
values → three groups → 51.

## Partitioning reference

| Technology (`MetricTechnology`) | Treatment in metrics |
| --- | --- |
| VMware vSphere/vCloud | Soft: host, cluster, vCenter or all vCenters — all host cores |
| Microsoft Hyper-V | Soft: Hyper-V host cores (`HYPER_V_STANDALONE_HOST`) |
| Generic VMs | `oracle_classification` SOFT → `SOFT_PARTITIONED_VM` (all hosts); HARD → `HARD_PARTITIONED_VM` |
| Oracle VM x86, Oracle Linux KVM | Standalone host or sub-capacity (`*_SUB_CAPACITY`), OVM x86 pool |
| Oracle VM for SPARC, Solaris zones | Standalone host, sub-capacity, capped zone, pset |
| IBM LPARs | Host, LPAR, CPU pool |
| HP nPars, vPars, Integrity VMs | Standalone host or sub-capacity |
| Cloud (Oracle, AWS, Google, Azure, other) | OCPU/vCPU metrics |

`MICROSOFT_HYPER_V_HOSTS` metrics license Oracle software running on Hyper-V, not Microsoft products.

## Conditional licensing (`Yes*`)

```python
# licensing/conditionally_licensed_products.py
def is_never_licensable_but_used(product):
    return False


CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS = {
    ProductName.ORACLE_DB_OPTION_MULTITENANT.value: is_multitenant_product_licensable,
    ProductName.ORACLE_DB_OPTION_OLAP.value: is_never_licensable_but_used,
    ProductName.ORACLE_DB_OPTION_PARTITIONING.value: is_partitioning_product_licensable,
    ProductName.ORACLE_DB_OPTION_SPATIAL_AND_GRAPH.value: is_never_licensable_but_used,
}
```

Steps:

1. Make sure identification creates the product (do not suppress it with `ValidationError`).
2. Write `is_<product>_licensable(product)` returning True (licensable) / False (used, not
   licensable); reuse identification validators through the product's related feature as
   `is_multitenant_product_licensable` does.
3. Register it under `ProductName.<X>.value`.
4. Quantification zeroes components whose units have no licensable product; the SDD report shows
   `<Product> Used` = `Yes*` (`Yes` if any product for that column is licensable).
5. Test: `tests/test_licensing/test_utils.py` (`test_validate_conditionally_licensed_product`) and
   `tests/test_licensing/test_reports/test_software_deployment_details.py` (`Olap Used` = `Yes*`).

## SDD warnings and Required Licenses restrictions

```python
# licensing/reports/violations.py
@registered_lru_cache
def get_oracle_databases_violating_sockets(edition, max_number_of_sockets):
    return db.filter(
        products.SoftwareProduct,
        publisher='oracle',
        name='database',
        edition=edition,
        **{paths.SoftwareProduct.to_physical_machine_number_of_sockets_gt: max_number_of_sockets},
    )


# identification/reports/software_deployment_details.py — SddReport.get_product_warnings()
product_warnings = [
    (
        violations.get_oracle_databases_violating_sockets('standard', 4),
        'Standard Edition on server with more than 4 sockets',
    ),
    # ...
]
```

A warning is added to the `Warnings` column when the line's products intersect the violating set.
For the Required Licenses report, add a `get_<x>_violations()` line builder in
`licensing/reports/violations.py` and include it in `get_required_license_violations()` in
`licensing/reports/required_licenses.py`.

## Step by step: adding a product

1. Confirm identification creates the `SoftwareProduct` and note its exact `publisher`, `name`,
   `edition`.
2. Determine the vendor metric (processor, NUP minimum, per server/client, per individual, other)
   and edition limits from vendor documentation.
3. Find an existing quantifier in `licensing/quantifiers.py` that matches; only add a metric
   (`licensing/metrics.py` + `licensing/metric_functions.py`) if none fits.
4. Add the section to `QUANTIFICATIONS` (machines) or `QUANTIFICATIONS_INDIVIDUALS`.
5. If the product can be used without being licensable, register it for `Yes*`.
6. Validate.

### Templates

```python
# Single product
(
    {
        'name': '<Vendor> - <Product> - <Edition>',
        'filters': {
            'publisher': '<vendor>',
            'name': '<product>',
            'edition': '<edition>',
        },
        'quantifier': Quantifier.PROC.name,
    },
)

# Several products
(
    *[
        {
            'name': f'<Vendor> - {product} - {edition}',
            'filters': {'publisher': '<vendor>', 'name': product, 'edition': edition},
            'quantifier': Quantifier.PROC.name,
        }
        for product, edition in [
            ('<product1>', 'standard'),
            ('<product1>', 'enterprise'),
        ]
    ],
)
```

### Decision checklist

- [ ] How does the vendor license it (processor, NUP, server, client, individual, other)?
- [ ] Core factor and edition limits (sockets, threads) apply?
- [ ] Existing quantifier fits? Metric list covers every virtualization type in scope?
- [ ] Filters match the identification product exactly?
- [ ] Conditional licensing or a violation warning needed?

### Common imports

```python
# licensing/catalog_quantifications.py
from inventory.licenses import License
from inventory.products import ProductName
from licensing.quantifiers import Quantifier

# licensing/metric_functions.py
from zae_data_models import infrastructure, tangible
from taskrunner.graphdb import db
from licensing import exceptions, oracle_core_factors
```

## Validate

```bash
make unittests tests=tests.test_licensing.test_catalog
make unittests tests=tests.test_licensing.test_quantifiers
make unittests tests=tests.test_licensing.test_metrics
make unittests tests=tests.test_licensing.test_utils
make linttest
```

`python -m licensing.quantify` runs quantification against the state saved by a previous run.

## Files to study

- Database entries in `licensing/catalog_quantifications.py`, `Quantifier.PROC` in
  `licensing/quantifiers.py`, `physical_machine_host` in `licensing/metric_functions.py`.
- `licensing/utils.py`: `process_machine_metrics` (phase 1), `process_quantifiers` (phase 2).
- `licensing/README.md`: enums, catalog, groupers, defaults, the quantity algorithm with an example.
