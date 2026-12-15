---
description: "Use when changing licensing in licensing/ — licensing metrics, conditional licensing (Yes*), quantifiers, groupers, vendor-specific metric logic."
applyTo: "licensing/**"
---
# Licensing — metrics, quantification and conditional licensing

Licensing computes every metric for every machine/individual (`LicensableUnit`), then turns the
products from identification into `RequiredLicense` quantities. Stage overview and the quantity
algorithm: `licensing/README.md`. Walkthrough, worked examples and templates:
`.github/instructions/licensing.authoring.instructions.md`.

## Rules

Metrics (phase 1: `licensing/licensing_0.py` … `licensing/licensing_3.py`, `licensing/licensing_individuals.py`):

- Define a metric as a `Metric` member in `licensing/metrics.py` (`full_name`, `function`,
  `category`, `technology`) and add it to `METRICS` (machines) or `METRICS_INDIVIDUALS`. Each
  section is `{'name', 'key', 'metric'}` (checked by `tests/test_licensing/utils.py`).
- Make a metric function take the machine (or individual) and return `(quantity, grouper, errors)`.
  Raise `exceptions.InapplicableError` when the metric does not apply (counted, impact SUCCESS);
  raise `MissingDataError`/`MissingRelationError` when it cannot be computed; append non-fatal
  `LicensingError`s (e.g. `PotentialError`, `MissingLookupValueError`, defaulted `MissingDataError`)
  to `errors`.
- Read required model fields through `get_model_required_fields` so defaults from
  `licensing/defaults.py` / `licensing/defaults_publishers.py` apply and are reported (messages
  containing `Default` set `<KEY>_default_used` on the unit). Never silently assume a value.
- Return a grouper that identifies the real-world entity the quantity belongs to: same grouper ⇒
  counted once, different groupers ⇒ summed (`groupby_metric` in `licensing/quantifiers.py`).
  Units without the metric share the `''` group.
- Keep the floating-machine metrics last in `METRICS`: `FLOATING_MACHINE_HOST*` only run when no
  other processor metric was set for the machine (`is_not_floating` in `licensing/utils.py`).
- Give every PROC metric listed in `licensing/quantifiers.py` `_SE` and `_SE_12` members
  (`partial(<function>, max_number_of_sockets=4)` / `=2`): `get_grouped_metrics()` builds the
  `PROC_SE`/`PROC_SE_12` lists by appending these suffixes.
- Keep section results picklable: `scrub_metrics` drops the `metric` function before results are
  returned as task state. `LicensingError` subclasses with a custom `__init__` define `__reduce__`;
  follow that pattern.

Oracle processor and NUP invariants (`licensing/metric_functions.py`):

- PROC quantity = cores × Oracle core factor (`get_oracle_cpu_core_factor`): single-core CPUs use 1;
  otherwise the first `ORACLE_CORE_FACTORS` entry whose manufacturer equals the CPU's and whose
  family/model regexes `re.search` the CPU's values; else `DEFAULT_ORACLE_CORE_FACTOR` (0.5) with a
  `MissingLookupValueError`. Put specific patterns before broader ones in
  `licensing/oracle_core_factors.py`, and keep `licensing/oracle_core_factor_not_found.py` matching
  the same way.
- AMD CPUs always add a `PotentialError` ("may use multichip modules").
- SE/SE1-2 metrics count occupied sockets (`number_of_cpus`), not cores, and raise
  `InapplicableError` when the physical machine has more than 4 (SE) or 2 (SE1-2) sockets.
- NUP per processor is computed in `process_machine_metrics`: every PROC key also stores
  `<KEY>_NUP_PROC_10` / `<KEY>_NUP_PROC_25` = PROC quantity × factor (`NupProcMetricSuffix`).
  `NUP_CLIENT_<n>` returns `n` with grouper `'client'` (counted once overall), `NUP_SERVER_10`
  returns 10 × physical machines of the host, `NUP_ASSUMED_USAGE` returns 1 per machine.
- Never round per unit: `calculate_quantity` rounds the summed quantity up (`math.ceil`).

Partitioning and virtualization:

- Model soft partitioning by licensing the whole host/cluster: VMware (`VMWARE_STANDALONE_HOST`,
  `VMWARE_CLUSTER`, `VMWARE_VCENTER`, `VMWARE_ALL_VCENTERS`), Hyper-V (`HYPER_V_STANDALONE_HOST`)
  and generic VMs with `oracle_classification` SOFT (`SOFT_PARTITIONED_VM`) sum the host
  `physical_machine_host` quantities.
- Model hard partitioning with sub-capacity metrics (OVM x86/SPARC, Oracle Linux KVM, IBM LPAR,
  HP nPar/vPar/IVM, Solaris zones, `HARD_PARTITIONED_VM`).
- `VMWARE_CLUSTER` groups by the cluster's `ConsolidatedVirtualConfiguration._id` and requires a
  `vcenter server` manager; `VMWARE_VCENTER`/`VMWARE_ALL_VCENTERS` apply only to vCenter versions in
  `transformations/lookup_tables/vmware/versions.py`.

Quantification (phase 2: `licensing/quantify.py`):

- Map products to quantifiers in `licensing/catalog_quantifications.py`: `{'name', 'filters',
  'quantifier'}`; `filters` must match `SoftwareProduct` fields exactly as identification sets them
  (`publisher`, `name`, `edition`), and `quantifier` is a `Quantifier` member name present in
  `get_grouped_metrics()`.
- Choose from the existing quantifiers (`PROC`, `PROC_SE`, `PROC_SE_12`, `NUP_*`, `INDIVIDUALS`); a
  new one needs an entry in `get_grouped_metrics()`.
- Do not assume PROC/NUP. Check the vendor metric: SAP and EBS products are counted per individual
  via `QUANTIFICATIONS_INDIVIDUALS` (`Quantifier.INDIVIDUALS`, with the SAP/EBS license hierarchy).
- Order metric lists from coarse to fine: `calculate_quantity` uses a finer level only when its sum
  is strictly smaller, never splits `UNSUBBABLE_METRICS` (VMware vCenter/cluster, OVM pools), and
  does not switch logic group (`vmware`/`ovm`/`standard`) once a group produced a quantity.
- `quantify.py` runs `QUANTIFICATIONS` twice (vCenter level and `vmware_cluster=True`) and
  `QUANTIFICATIONS_INDIVIDUALS` once; cluster vs vCenter is a run level, not a quantifier.

Conditional licensing (`Yes*`):

- Register products that can be used but not licensable in `CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS`
  (`licensing/conditionally_licensed_products.py`): key `ProductName.<X>.value`, value a function of
  the `SoftwareProduct` returning True (licensable, `Yes`) or False (used, not licensable, `Yes*`).
- The validator runs in quantification (`validate_conditionally_licensed_product` zeroes components
  without a licensable product) and in the SDD report (`get_product_conditional_yes`), not in
  identification. The product must already exist; use `ValidationError` in identification when it
  must never be created.

SDD warnings and restrictions:

- Add a licensing-rule violation as a `@registered_lru_cache` function in
  `licensing/reports/violations.py` that returns the violating `SoftwareProduct`s, then register it
  in `get_product_warnings()` in `identification/reports/software_deployment_details.py` as a
  `(violations.<function>(...), '<warning>')` tuple. Add a `get_*_violations()` line builder there
  too if the Required Licenses report (`licensing/reports/required_licenses.py`) must list it.

## Key modules

- `licensing/metrics.py` (`Metric`, `MetricCategory`, `MetricTechnology`, `NupProcMetricSuffix`,
  `METRICS`), `licensing/metric_functions.py`, `licensing/oracle_core_factors.py`,
  `licensing/defaults.py`, `licensing/exceptions.py`.
- `licensing/utils.py` — `process_machine_metrics`, `process_individual_metrics`,
  `process_quantifiers`, `validate_conditionally_licensed_product`, `get_highest_licenses`.
- `licensing/quantifiers.py` (`Quantifier`, `get_grouped_metrics`, `calculate_quantity`),
  `licensing/catalog_quantifications.py` (`QUANTIFICATIONS`, `QUANTIFICATIONS_INDIVIDUALS`).
- `licensing/conditionally_licensed_products.py`, `licensing/reports/violations.py`,
  `licensing/reports/` (report tasks, e.g. `licensing/reports/software_deployment_details.py`
  wraps `SddReport`).

## Gotchas

- `licensing/README.md` names `catalog_metrics.py`; the metrics catalog is `METRICS` in
  `licensing/metrics.py`.
- `OVM_X86_POOL` quantities are a sorted list; `OVM_SPARC_POOL` has no function and is not
  calculated.
- `check_if_should_be_enterprise_edition` (`identification/validators.py`) runs the SE metrics;
  changing them changes which databases identification turns into Enterprise Edition.
- `licensing/conditionally_licensed_products.py` imports identification validators (keep their bool
  return) and `licensing/metric_functions.py` uses `create_machine_type_map`/`get_machine_host` from
  `identification/utils.py`.

## Validate

- `make unittests tests=tests.test_licensing.test_catalog` and `tests.test_licensing.test_quantifiers`
  — no database.
- `make unittests tests=tests.test_licensing.test_metrics` (and `test_utils`, `test_defaults`) —
  need ArangoDB.
- SDD/`Yes*`/warnings: `make unittests tests=tests.test_licensing.test_reports.test_software_deployment_details`.
- `make linttest`.
