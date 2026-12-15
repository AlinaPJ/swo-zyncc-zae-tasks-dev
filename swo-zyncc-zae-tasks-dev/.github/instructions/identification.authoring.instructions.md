---
description: "Use when adding/extending identification recognition rules (catalog sections, validators, product field callables, linking) — step-by-step walkthrough, worked examples, templates."
excludeAgent: "code-review"
---
# Identification — authoring guide

Companion to `.github/instructions/identification.instructions.md` (the rules). Examples are taken
from `identification/catalog.py`; copy the closest existing section rather than inventing a shape.

## How a section is processed

```
Consolidated model --(filters + automatic filter)--> instances
instance --(validator: raise ValidationError = skip)--> SoftwareProduct --Covers--> instance
SoftwareProduct --BelongsTo--> ConsolidatedAbstractMachine | ConsolidatedIndividual   (linking tasks)
```

1. `identification/identification.py` runs `process_identifications(IDENTIFICATIONS)` from
   `identification/processors.py`.
2. For each section the engine adds the automatic filter (software components: not yet covered;
   EBS responsibilities: at least one `EbsAuthorization`), then calls `db.filter_iter(model_class,
   **filters)`.
3. For each instance it calls `validator(instance)` (default `validators.noop`). A
   `ValidationError` skips the instance; anything returned is ignored.
4. `save_license_product` resolves callable product fields, saves the `SoftwareProduct` and the
   `Covers` relation in the section's batch.
5. The section result records `counts` (`found_objects`, `objects_without_products`), `errors`,
   `impact` and `runtime`; `identification/utils.py` `report_failure` reports sections with errors.
6. `identification/link_products_to_machines.py` and
   `identification/link_products_to_individuals.py` (both `INPUT = ['identification']`) save
   `BelongsTo` relations.

## Section keys

| Key | Required | Meaning |
| --- | --- | --- |
| `name` | yes | Human-readable label shown in logs and run results |
| `model_class` | yes | Consolidated model to query |
| `filters` | yes | Keyword filters for `db.filter_iter()` |
| `product` | yes | `SoftwareProduct` fields: static values or callables taking the instance |
| `validator` | no | Function called per matched instance; raise `ValidationError` to skip |

## Model classes

| `model_class` | Evidence | Linked to |
| --- | --- | --- |
| `infrastructure.ConsolidatedSoftwareComponent` | Installed software (database, WebLogic, …) | Machine via `IsOn` |
| `infrastructure.ConsolidatedDbFeature` | Oracle `dba_feature_usage_statistics` options/packs | Machine via Database → DbInstance → SoftwareComponent |
| `infrastructure.ConsolidatedOemFeature` | Oracle OEM management-pack features | Machine via `Manages` DbInstance → SoftwareComponent |
| `infrastructure.ConsolidatedSapTransaction` | SAP transactions | Individual via SapRole → SapAuthorization → SapUser |
| `infrastructure.ConsolidatedEbsResponsibility` | Oracle EBS responsibilities | Individual via EbsAuthorization → EbsUser |

Field definitions: `zae_data_models/infrastructure.py`. `DbFeature` has `name`, `used`,
`last_observation_date`; `SapTransaction` has only `name`.

## Worked examples

### Software component with copied fields

```python
(
    {
        'name': 'Oracle Database Enterprise Edition from Enterprise Edition SoftwareComponent',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'filters': {
            'name': 'database',
            'edition': 'enterprise',
        },
        'product': {
            'name': ProductName.DATABASE.value,
            'publisher': attrgetter('publisher'),  # copied from the matched component
            'edition': 'enterprise',  # static
            'version': attrgetter('version'),
        },
    },
)
```

The engine adds `paths.TO_COVERING_SOFTWARE_PRODUCT: False`, so components already covered by an
earlier section are skipped.

### DB feature with a computed version and relationship filters

```python
(
    *[
        {
            'name': f'{product_name} from {feature_name} without system',
            'model_class': infrastructure.ConsolidatedDbFeature,
            'filters': {
                'name': feature_name.value,
                'used': True,
                paths.ConsolidatedDbFeatureCatalog.to_used_software_component: False,
                paths.ConsolidatedDbFeatureCatalog.to_used_db_feature: False,
            },
            'product': {
                'name': product_name.value,
                'publisher': 'oracle',
                'version': find_software_version_for_db_feature,  # called with the matched feature
            },
        }
        for feature_name, product_name in (
            (DbFeatureName.ADVANCED_COMPRESSION, ProductName.ORACLE_DB_OPTION_ADVANCED_COMPRESSION),
            # ...
        )
    ],
)
```

A registry path used as a filter key with `True`/`False` means "has / has no related model along
this path". Here features used by a software component or by another feature are excluded.

### DB feature with a validator and a field on a related model

```python
(
    {
        'name': f'{ProductName.ORACLE_DB_OPTION_PARTITIONING} from EBS Custom Objects',
        'model_class': infrastructure.ConsolidatedDbFeature,
        'filters': {
            'name': DbFeatureName.PARTITIONING.value,
            'used': True,
            paths.compose_field(
                paths.ConsolidatedDbFeatureCatalog.to_used_software_component, 'name'
            ): 'e-business suite',
        },
        'validator': validators.check_if_ebs_user_uses_custom_partitioned_objects,
        'product': {
            'name': ProductName.ORACLE_DB_OPTION_PARTITIONING.value,
        },
    },
)
```

`check_if_ebs_user_uses_custom_partitioned_objects` never raises, so the product is always created;
whether it is licensable is decided later by `CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS`
(`licensing/conditionally_licensed_products.py`), which shows `Yes*` in the SDD report.

### SAP transactions from a table

```python
(
    *[
        {
            'name': f'{product_name} from {transaction}',
            'model_class': infrastructure.ConsolidatedSapTransaction,
            'filters': {
                'name': transaction,
            },
            'product': {
                'publisher': 'sap',
                'name': product_name.value,
            },
        }
        for transaction, product_name in (
            ('/kyk/migo_gi', ProductName.SAP_FO),
            ('xk07', ProductName.SAP_FN),
            ('zcats_da', ProductName.SAP_56),
            # ...
        )
    ],
)
```

Use this pattern when many rules differ only in the filter value and product name. Always `*`-unpack
the list comprehension into `IDENTIFICATIONS`.

### EBS responsibilities

```python
(
    *[
        {
            'name': f'Responsibility like {name} with Financials Read-Only',
            'model_class': infrastructure.ConsolidatedEbsResponsibility,
            'filters': {
                'name__regex': name,
                paths.compose_field(paths.ConsolidatedEbsResponsibility.to_application, 'id__in'): [
                    EbsApplication.GENERAL_LEDGER,
                    EbsApplication.E_BUSINESS_TAX,
                    EbsApplication.ASSETS,
                ],
            },
            'product': {
                'publisher': 'ebs',
                'name': ProductName.FINANCIALS_APPLICATION_READ_ONLY_USER.value,
            },
        }
        for name in [r'.*view.*', r'.*report.*', r'.*read.*', r'.*discover.*']
    ],
)
```

EBS products use publisher `'ebs'`, matching `QUANTIFICATIONS_INDIVIDUALS` in
`licensing/catalog_quantifications.py`. The engine adds the `EbsAuthorization` filter.

## Validators

```python
# identification/validators.py
from identification import exceptions


def check_<condition>(instance):
    """Explain the business rule and when the instance is skipped."""
    if not <condition holds>:
        raise exceptions.ValidationError('<analyst-readable reason>')
```

Reference it as `'validator': validators.check_<condition>`. The return value is ignored by the
engine; return a bool only when the same function also serves conditional licensing.

Existing validators:

| Function | Purpose |
| --- | --- |
| `noop` | Default when no validator is set |
| `is_multitenant_db_feature_licensable` | Requires contained PDBs; returns True when licensable (≥2 PDBs before 19c, ≥4 from 19c, or proven by provided data) |
| `check_if_should_be_enterprise_edition` | Creates EE only when all SE/SE1-2 licensing metrics are inapplicable for the machine |
| `check_if_ebs_user_uses_custom_partitioned_objects` | True when EBS has custom partitioned objects (`XX*`, `EUL`, `FLOW`, `HRMLDB`) |
| `check_if_epm_has_only_default_wbl_instances` | Passes only for default EPM WebLogic clusters/instances |
| `check_if_epm_has_non_default_wbl_instances` | Passes when any non-default EPM cluster/instance exists |
| `check_has_ebs_and_other_middleware_components` | Passes when other middleware runs next to EBS on the machine |

Filter or validator:

| Use | When |
| --- | --- |
| `filters` | Field equality, `__ne`, `__in`, `__regex`/`__notregex`, registry-path existence or related-field conditions |
| `validator` | Graph traversal, counting (e.g. PDBs), multi-step computation, cross-model lookups |

Suppress or `Yes*`:

| Approach | When |
| --- | --- |
| Raise `ValidationError` | The product can never apply in this context |
| Create it and register in `CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS` | The product is used and must be reported, but may not need a licence (`Yes*`) |

## Product field callables

```python
from operator import attrgetter

'product': {
    'name': ProductName.DATABASE.value,     # static
    'publisher': attrgetter('publisher'),   # instance.publisher
    'edition': 'enterprise',                # static
    'version': attrgetter('version'),       # instance.version
}
```

Custom functions receive the matched instance (`find_software_version_for_db_feature(db_feature)`).
If a callable raises `ObjectDoesNotExist` or `MultipleObjectsReturned`, the field is omitted, the
error is recorded and the section impact becomes `Impact.ERROR`.

## Step by step: adding a recognition rule

1. Answer first: which consolidated model? Which product (`ProductName` member in
   `inventory/products.py`)? Which fields identify the instances? Which matching instances must not
   get a product (validator)? Which product fields come from the instance?
2. Search `identification/catalog.py` for sections with the same `model_class` and similar filters;
   copy the closest one.
3. Add the `ProductName` member if missing. Do not hardcode product-name strings: the classifier
   (`identification/classifier.py`) and the training data (`identification/mappings.py`) work on
   `ProductName`.
4. Write the section (templates below). Check `licensing/catalog_quantifications.py` for the
   `publisher`/`name`/`edition` the product must have to be quantified.
5. Add a validator only if filters are not enough.
6. Place the section: before more generic software-component sections for the same name, and after
   any sections whose products it depends on.
7. Validate (see below).

### Templates

```python
# Software component
{
    'name': '<Product> from SoftwareComponent',
    'model_class': infrastructure.ConsolidatedSoftwareComponent,
    'filters': {
        'name': '<component name>',
        'publisher': '<publisher>',
    },
    'product': {
        'name': ProductName.<PRODUCT>.value,
        'publisher': attrgetter('publisher'),
        'version': attrgetter('version'),
    },
},

# DB feature
{
    'name': '<Option> from DbFeature',
    'model_class': infrastructure.ConsolidatedDbFeature,
    'filters': {
        'name': DbFeatureName.<FEATURE>.value,
        'used': True,
    },
    'product': {
        'name': ProductName.<OPTION>.value,
        'publisher': 'oracle',
        'version': find_software_version_for_db_feature,
    },
},

# SAP transaction
{
    'name': '<Product> from <transaction>',
    'model_class': infrastructure.ConsolidatedSapTransaction,
    'filters': {
        'name': '<transaction code>',
    },
    'product': {
        'publisher': 'sap',
        'name': ProductName.<SAP_PRODUCT>.value,
    },
},
```

### Common imports (as in `identification/catalog.py`)

```python
from operator import attrgetter

from zae_data_models import infrastructure

from identification import validators
from identification.utils import find_software_version_for_db_feature
from inventory.ebs import EbsApplication
from inventory.features import DbFeatureName, OemFeatureName
from inventory.products import ProductName
from shared import consolidated_paths as paths
```

## Linking paths

`identification/link_products_to_machines.py` tries, in order (`paths.SoftwareProductCoverage`):

- `to_abstract_machine_via_software_component`: SoftwareComponent `IsOn` AbstractMachine
- `to_abstract_machine_via_db_feature`: DbFeature `BelongsTo` Database `IsConnected` DbInstance,
  `Has` ← SoftwareComponent `IsOn` AbstractMachine
- `to_abstract_machine_via_db_feature_and_container_database`: as above via the container database
  (`Contains`)
- `to_abstract_machine_via_oem_feature`: OemFeature `Manages` DbInstance, `Has` ← SoftwareComponent
  `IsOn` AbstractMachine

`identification/link_products_to_individuals.py` uses:

- EBS: `to_ebs_responsibility_via_authorization`, then `paths.ConsolidatedEbsAuthorization.to_individual`
  (EbsUser `Uses` ← Individual)
- SAP: `to_sap_authorization_via_transaction_and_role`, then
  `paths.ConsolidatedSapAuthorization.to_individual`

The linking tasks need no change unless you add a new `model_class`.

## Validate

```bash
python -c "from identification.catalog import IDENTIFICATIONS; print(len(IDENTIFICATIONS))"
make unittests tests=tests.test_identification.test_catalog
make unittests tests=tests.test_identification.test_validators
make linttest
```

`python -m identification.identification` runs the task against the state saved by a previous run
(`load_state(['identification_cleared'])`); the section name and its counts appear in the result.

### Checklist

- [ ] `ProductName` member exists in `inventory/products.py`.
- [ ] Filters target fields the model has; no automatic filter repeated.
- [ ] `attrgetter` only for existing fields; callables passed, not called.
- [ ] List comprehensions are `*`-unpacked.
- [ ] Validators raise `ValidationError` to skip.
- [ ] Section order: specific before generic; dependants after prerequisites.
- [ ] Product fields match a quantification in `licensing/catalog_quantifications.py` if it must be licensed.
- [ ] Catalog test and validator tests pass; `make linttest` is clean.
