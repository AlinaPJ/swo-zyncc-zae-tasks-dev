---
description: "Use when changing identification in identification/ — identification catalog, validators, product field callables, linking SoftwareProduct records to machines/users."
applyTo: "identification/**"
---
# Identification — catalog, validators and product linking

Identification matches consolidated inventory (software components, DB/OEM features, SAP transactions,
EBS responsibilities) to `SoftwareProduct` records that `Covers` the matched model, then links each
product to machines or individuals. Stage overview: `identification/README.md`. Walkthrough, worked
examples and templates: `.github/instructions/identification.authoring.instructions.md`.

## Rules

Catalog (`IDENTIFICATIONS` in `identification/catalog.py`):

- Give every section `name`, `model_class`, `filters` and `product`; `validator` is the only optional
  key. `identification/processors.py` reads `filters` unconditionally and `CatalogTestMixin` in
  `tests/test_identification/utils.py` rejects unknown keys — extend the mixin in the same PR when
  adding a key.
- Use a `model_class` the linking tasks handle: `ConsolidatedSoftwareComponent`,
  `ConsolidatedDbFeature`, `ConsolidatedOemFeature` (linked to machines) or
  `ConsolidatedSapTransaction`, `ConsolidatedEbsResponsibility` (linked to individuals). Any other
  class needs a new path in `identification/link_products_to_machines.py` or
  `identification/link_products_to_individuals.py`.
- Treat section order as significant. Sections run top to bottom, each in its own batch, and
  `ConsolidatedSoftwareComponent` sections only match components not yet covered: put specific
  edition/version sections before generic ones for the same component name. Keep sections that
  depend on earlier products after them (the SE→EE database sections need the DB option/pack
  products first — see the comment above `'Oracle Database Enterprise Edition from Enterprise
  Edition SoftwareComponent'`).
- Do not re-add the engine's automatic filters: `paths.TO_COVERING_SOFTWARE_PRODUCT: False` for
  software components and `paths.ConsolidatedEbsResponsibility.to_authorization: True` for EBS
  responsibilities. Other model classes get no coverage exclusion, so two matching sections create
  two products.
- Name products with `ProductName.<X>.value` from `inventory/products.py`; add the enum member first.
  The license classifier (`identification/classifier.py`) only sees names in `ProductName`.
- Set `publisher`/`name`/`edition` to the values `licensing/catalog_quantifications.py` filters on
  (e.g. `'oracle'` options/packs, `'sap'` transactions, `'ebs'` responsibilities); a product matching
  no quantification gets no `RequiredLicense`.
- Express matching in `filters` first (equality, `__ne`, `__in`, `__regex`, registry paths); add a
  validator only for logic filters cannot express (graph walks, counts, cross-model checks).
- Filter on related models with paths from `shared/consolidated_paths.py`
  (`paths.compose_field(<path>, '<field>')` for a field on the related model); see
  `.github/instructions/shared.instructions.md`.
- Unpack list-comprehension sections with `*[...]` into `IDENTIFICATIONS`; a nested list fails the
  catalog test.

Product fields:

- Pass callables (`attrgetter('<field>')` or a function reference), never call them: the engine calls
  each with the matched instance in `save_license_product`.
- Use `attrgetter` only for fields the matched model has (`zae_data_models/infrastructure.py`):
  `ConsolidatedDbFeature` has no `publisher`/`version`, `ConsolidatedSapTransaction` only `name`.
  Use static values or a helper such as `find_software_version_for_db_feature`.
- Signal missing or ambiguous data from a callable only with `ObjectDoesNotExist` or
  `MultipleObjectsReturned` (`taskrunner.exceptions`): the product is still saved without that field
  and the section becomes `Impact.ERROR`. Any other exception aborts the task.

Validators (`identification/validators.py`):

- Skip an instance only by raising `identification.exceptions.ValidationError` with an
  analyst-readable message. `process_identifications` ignores the return value — returning `None` or
  `False` still creates the product.
- Expect every `ValidationError` to count as `objects_without_products`, appear in the section errors
  and raise the section impact to `Impact.ERROR`.
- Reuse an existing validator before writing one; keep `is_multitenant_db_feature_licensable` and
  `check_if_ebs_user_uses_custom_partitioned_objects` returning a bool (True = licensable) —
  `licensing/conditionally_licensed_products.py` calls them.
- Raise `ValidationError` only when the product must never exist in that context. When the product
  exists and must appear in reports but is not always licensable, create it and register it in
  `CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS` instead (`Yes*`; see
  `.github/instructions/licensing.instructions.md`).

Linking:

- `identification/link_products_to_machines.py` handles products not covering SAP transactions or
  EBS responsibilities; it tries `paths_to_abstract_machine` in order and keeps the first path that
  returns machines. Products without a machine are reported with `Impact.ERROR`.
- `identification/link_products_to_individuals.py` handles products not covering software
  components or DB/OEM features. EBS authorizations count only when valid at the oldest EBS
  collection date; SAP authorizations only when `valid_to` is on or after the oldest SAP measurement
  date.

## Key modules

- `identification/catalog.py` — `IDENTIFICATIONS` (~5,900 lines; search sections with the same
  `model_class` before adding).
- `identification/processors.py` — `process_identifications`, `save_license_product`.
- `identification/validators.py`, `identification/exceptions.py`, `identification/utils.py`
  (`find_software_version_for_db_feature`, machine-type helpers).
- Tasks: `identification/clear.py`, `identification/identification.py`,
  `identification/link_products_to_machines.py`, `identification/link_products_to_individuals.py`,
  `identification/coverage_checks.py` (uncovered components/transactions/responsibilities),
  `identification/done.py`.
- License suggestion for `identification/reports/fmw_details.py`: `identification/classifier.py`,
  training data `identification/mappings.py` (updated via `identification/mappings_update.py`),
  `identification/licensable_products.py`.
- `inventory/products.py` (`ProductName`), `inventory/features.py` (`DbFeatureName`,
  `OemFeatureName`), `.github/data-models.md`.
- SDD reports: `.github/instructions/sdd-report-technologies.instructions.md`.

## Gotchas

- `find_software_version_for_db_feature` raises `ObjectDoesNotExist` when no database software
  component is related and `MultipleObjectsReturned` for differing versions.
- `_reliability` is copied from the matched instance unless the `product` dict sets it.
- `check_if_should_be_enterprise_edition` runs the licensing SE metrics from `licensing/metrics.py`;
  changes to licensing metric functions change identification results.
- The SDD reports (`identification/reports/software_deployment_details.py`) import
  `licensing/conditionally_licensed_products.py` and `licensing/reports/violations.py`; product
  name changes ripple into both.

## Validate

- `make unittests tests=tests.test_identification.test_catalog` — catalog shape, no database.
- `make unittests tests=tests.test_identification.test_validators` (and `test_utils`,
  `test_link_products_to_machines`, `test_link_products_to_individuals`, `test_classifier`,
  `test_coverage_checks`) — need ArangoDB.
- Report changes: `make unittests tests=tests.test_identification.test_reports.test_software_deployment_details`.
- `make linttest`.

## Examples

```python
'version': find_software_version_for_db_feature(instance)  # WRONG: called at import time
'version': find_software_version_for_db_feature            # RIGHT: engine calls it per instance

def check(instance):  # WRONG: product is still created
    return False
def check(instance):  # RIGHT
    raise ValidationError('Fewer than 4 PDBs, multitenant not licensable')
```
