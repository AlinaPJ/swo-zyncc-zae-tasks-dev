# %%
import math
import time

from zae_data_models import infrastructure, licensing, relations, tangible

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.task_utils.utils import registered_lru_cache
from taskrunner.util import report_result

from licensing import exceptions, metric_functions
from licensing.conditionally_licensed_products import CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS
from licensing.metrics import NUP_PROC_VARIATIONS, Metric, MetricCategory, get_metric
from licensing.quantifiers import Quantifier, calculate_quantity, check_availability_of_metrics, get_grouped_metrics
from shared import consolidated_paths as paths
from transformations import lookup_tables

LICENSE_HIERARCHY = {
    **lookup_tables.sap.license_hierarchy.LICENSE_HIERARCHY,
    **lookup_tables.ebs.license_hierarchy.LICENSE_HIERARCHY,
}

path_to_product = paths.LicensableUnit.to_product_via_machine_or_individual

# Bounds the size of the queries, and of the related objects held in memory, when fetching for many licensable units
RELATED_BATCH_SIZE = 5000


def iter_related_per_licensable_unit(licensable_units, path, **filters):
    """Yield the objects related via the path to each batch of licensable units, mapped by the licensable unit `_id`.

    One query per batch rather than per licensable unit, and only one batch of related objects is held at a time.
    """
    licensable_units = list(licensable_units)
    for start in range(0, len(licensable_units), RELATED_BATCH_SIZE):
        yield db.get_related_bulk(licensable_units[start : start + RELATED_BATCH_SIZE], path, **filters)


def process_quantifiers(quantifications, vmware_cluster=False, use_license_hierarchy=False):
    """Process infrastructure data according to a quantifications catalog."""
    path_to_machine_or_individual = paths.LicensableUnit.to_machine_or_individual

    grouped_metrics = get_grouped_metrics(vmware_cluster=vmware_cluster)
    for quantification in quantifications:
        start = time.perf_counter()

        # Get all LicensableUnits belonging to an AbstractMachine or Individual to which
        # a SoftwareProduct of the desired kind also belongs
        if use_license_hierarchy:
            related = [
                path_to_machine_or_individual,
                path_to_product,
            ]
        else:
            related = [path_to_machine_or_individual]

        licensable_units = db.filter(
            licensing.LicensableUnit,
            **{path_to_product: quantification['filters']},
            select_related=related,
        )

        if use_license_hierarchy:
            licensable_units = [
                licensable_unit
                for licensable_unit in licensable_units
                if (
                    quantification['filters']['name']
                    in get_highest_licenses(
                        tuple(sorted({product.name for product in licensable_unit._related[path_to_product]})),
                    )
                )
            ]

        metrics = grouped_metrics[quantification['quantifier']]

        # Determine the quantity and the components of this quantity
        inapplicable_licensable_units = check_availability_of_metrics(licensable_units, metrics)
        applicable_licensable_units = set(licensable_units).difference(inapplicable_licensable_units)

        quantity, components = calculate_quantity(applicable_licensable_units, metrics)

        if quantification['filters']['name'] in CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS:
            quantity, components = validate_conditionally_licensed_product(
                applicable_licensable_units,
                quantification,
                quantity,
                components,
            )

        if quantification['quantifier'] == Quantifier.INDIVIDUALS.name:
            level = licensing.QuantificationLevel.INDIVIDUAL
        elif vmware_cluster:
            level = licensing.QuantificationLevel.CLUSTER
        else:
            level = licensing.QuantificationLevel.VCENTER

        with db.create_batch() as batch_db:
            # Each licensable unit's products are quantified by the required license of every component it is in
            required_licenses_per_licensable_unit = {}
            for component in components:
                required_license = licensing.RequiredLicense(
                    chosen_metric=component['metric'],
                    edition=quantification['filters'].get('edition'),
                    grouper=component['key'],
                    name=quantification['filters'].get('name'),
                    publisher=quantification['filters'].get('publisher'),
                    quantifier=quantification['quantifier'],
                    quantity=component['quantity'],
                    level=level,
                )
                batch_db.save(required_license)
                for licensable_unit in applicable_licensable_units:
                    # Default specific licensable unit grouper to None to prevent it from matching a grouper key
                    if getattr(licensable_unit, f'{component["metric"]}_grouper', None) == component['key']:
                        _, unit_required_licenses = required_licenses_per_licensable_unit.setdefault(
                            licensable_unit._id,
                            (licensable_unit, []),
                        )
                        unit_required_licenses.append(required_license)

            for products_per_licensable_unit in iter_related_per_licensable_unit(
                [licensable_unit for licensable_unit, _ in required_licenses_per_licensable_unit.values()],
                path_to_product,
                **quantification['filters'],
            ):
                for licensable_unit_id, software_products in products_per_licensable_unit.items():
                    for required_license in required_licenses_per_licensable_unit[licensable_unit_id][1]:
                        for software_product in software_products:
                            batch_db.save_relation(required_license, relations.Quantifies(), software_product)

        quantification['counts'] = {
            'total': len(licensable_units),
            'without_matching_metric': len(inapplicable_licensable_units),
        }
        quantification['quantity'] = quantity
        quantification['components'] = components
        quantification['status'] = 'error' if inapplicable_licensable_units else 'success'
        quantification['impact'] = Impact.ERROR if inapplicable_licensable_units else Impact.SUCCESS
        quantification['messages'] = [
            licensable_unit._related[path_to_machine_or_individual][0]._id
            for licensable_unit in inapplicable_licensable_units
        ]

        quantification['runtime'] = math.ceil(time.perf_counter() - start)

    return quantifications


def process_machine_metrics(metrics_catalog, slicer=None):
    """Process infrastructure data according to a metrics catalog."""
    if slicer is None:
        slicer = slice(None)

    abstract_machines = db.all_iter(
        infrastructure.ConsolidatedAbstractMachine,
        select_related=metric_functions.abstract_machine_paths,
    )[slicer]
    for section in metrics_catalog:
        section['counts'] = {
            'calculated': 0,
            'missing_data': 0,
            'missing_lookup_value': 0,
            'missing_relation': 0,
            'potential': 0,
            'inapplicable': 0,
            'total': len(abstract_machines),
        }
        section['runtime'] = 0
        section['messages'] = set()
        section['impact'] = Impact.SUCCESS

    with db.create_batch() as batch_db:
        for abstract_machine in abstract_machines:
            model_fields = {}
            lu_messages = set()
            for section in metrics_catalog:
                start = time.perf_counter()
                try:
                    if section['key'].startswith(Metric.FLOATING_MACHINE_HOST.name) and is_not_floating(model_fields):
                        raise exceptions.InapplicableError(object_id=abstract_machine._id)

                    keys_and_factors = [(section['key'], 1)]
                    if section['key'] and getattr(get_metric(section['key']), 'category', None) is MetricCategory.PROC:
                        keys_and_factors.extend(
                            (f'{section["key"]}_{min_nup_metric.name}', min_nup_metric.factor)
                            for min_nup_metric in NUP_PROC_VARIATIONS
                        )

                    quantity, grouper, errors = section['metric'](abstract_machine)

                    if quantity:
                        section['counts']['calculated'] += 1

                        for key, factor in keys_and_factors:
                            model_fields[key] = quantity * factor
                            model_fields[f'{key}_grouper'] = grouper

                    if errors:
                        for error in errors:
                            section['counts'][error.code] += 1
                            section['impact'] = max(section['impact'], error.impact)

                        error_messages = {str(error) for error in errors}
                        section['messages'].update(error_messages)

                        for error_message in error_messages:
                            for key, _ in keys_and_factors:
                                lu_messages.add((key, error_message))

                                if 'Default' in error_message:
                                    model_fields[f'{key}_default_used'] = True

                except exceptions.InapplicableError as error:
                    section['counts'][error.code] += 1
                    section['impact'] = max(section['impact'], error.impact)
                except (exceptions.MissingRelationError, exceptions.MissingDataError) as error:
                    error_message = str(error)

                    section['counts'][error.code] += 1
                    section['impact'] = max(section['impact'], error.impact)
                    section['messages'].add(error_message)

                    for key, _ in keys_and_factors:
                        lu_messages.add((key, error_message))

                        if 'Default' in error_message:
                            model_fields[f'{key}_default_used'] = True

                section['runtime'] += time.perf_counter() - start

            if model_fields:
                licensable_unit = licensing.LicensableUnit(**model_fields)
                batch_db.save_relation(licensable_unit, relations.BelongsTo(), abstract_machine)

                for metric_key, message in lu_messages:
                    message_model = licensing.MetricCalculationMessage(metric_key=metric_key, message=message)
                    batch_db.save_relation(message_model, relations.BelongsTo(), licensable_unit)

    for section in metrics_catalog:
        section['runtime'] = math.ceil(section['runtime'])
        section['messages'] = sorted(section['messages'])

    scrub_metrics(metrics_catalog)
    return metrics_catalog


def process_individual_metrics(metrics_catalog):
    """Process data according to a metrics catalog."""
    individuals = db.all_iter(tangible.ConsolidatedIndividual)
    for section in metrics_catalog:
        section['counts'] = {
            'calculated': 0,
            'errors': 0,
            'total': len(individuals),
        }
        section['runtime'] = 0
        section['messages'] = set()
        section['impact'] = Impact.SUCCESS

    with db.create_batch() as batch_db:
        for individual in individuals:
            model_fields = {}
            lu_messages = set()
            for section in metrics_catalog:
                start = time.perf_counter()
                quantity, grouper, errors = section['metric'](individual)

                if quantity:
                    section['counts']['calculated'] += 1
                    model_fields[section['key']] = quantity
                    model_fields[f'{section["key"]}_grouper'] = grouper

                if errors:
                    for error in errors:
                        section['counts']['errors'] += 1
                        section['impact'] = max(section['impact'], error.impact)

                    error_messages = {str(error) for error in errors}
                    section['messages'].update(error_messages)

                    for error_message in error_messages:
                        lu_messages.add((section['key'], error_message))

                section['runtime'] += time.perf_counter() - start

            if model_fields:
                licensable_unit = licensing.LicensableUnit(**model_fields)
                batch_db.save_relation(licensable_unit, relations.BelongsTo(), individual)

                for metric_key, message in lu_messages:
                    message_model = licensing.MetricCalculationMessage(metric_key=metric_key, message=message)
                    batch_db.save_relation(message_model, relations.BelongsTo(), licensable_unit)

    for section in metrics_catalog:
        section['runtime'] = math.ceil(section['runtime'])
        section['messages'] = sorted(section['messages'])

    scrub_metrics(metrics_catalog)
    return metrics_catalog


def is_not_floating(result):
    """Check based on keys in the result if the machine is not floating.

    If any keys are present in the result other than the ones listed in this function
    the machine is considered floating.

    """
    floating_machine_metrics = {
        f'{metric}{suffix}'
        for metric in [
            Metric.FLOATING_MACHINE_HOST.name,
            Metric.FLOATING_MACHINE_HOST_SE.name,
            Metric.FLOATING_MACHINE_HOST_SE_12.name,
        ]
        for suffix in ['', *[f'_{nup_metric.name}' for nup_metric in NUP_PROC_VARIATIONS]]
    }

    allowed_metrics = {
        Metric.NUP_ASSUMED_USAGE.name,
        Metric.NUP_CLIENT_5.name,
        Metric.NUP_CLIENT_20.name,
        Metric.NUP_CLIENT_25.name,
        Metric.NUP_CLIENT_50.name,
        Metric.NUP_SERVER_10.name,
        *floating_machine_metrics,
    }

    allowed_keys = {
        f'{metric}{variant}'
        for metric in allowed_metrics
        for variant in [
            '',
            '_grouper',
            '_default_used',
        ]
    }

    return bool(set(result).difference(allowed_keys))


def report_failure(results):
    failure_count = sum(1 for section in results if section['messages'])

    if failure_count:
        try:
            failure_impact = max(section['impact'] for section in results)
        except ValueError as error:
            raise RuntimeError('Impact was not found, even though the errors exist.') from error

        if failure_impact is Impact.SUCCESS:
            raise ValueError('Impact of the error is "success", even though the errors exist.')
        report_result(
            count=failure_count,
            status=failure_impact,
            message=f'{failure_count} section(s) with errors/messages',
        )


def scrub_metrics(sections):
    """Remove keys from sections which contain a function to keep it pickleable."""
    keys_to_scrub = ['metric']
    for section in sections:
        for key in keys_to_scrub:
            section.pop(key, None)


def validate_conditionally_licensed_product(
    applicable_licensable_units,
    quantification,
    quantity,
    components,
):
    # If quantity is 0, all component quantities are also 0, so it is not being licensed regardless
    if not quantity:
        return quantity, components

    path_from_lu_to_product = paths.LicensableUnit.to_product_via_abstract_machine

    product_validator = CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS[quantification['filters']['name']]

    # Track which component keys have at least one LU with licensable products
    keys_with_licensable_products = set()

    licensable_units_by_id = {licensable_unit._id: licensable_unit for licensable_unit in applicable_licensable_units}

    # Validate if any of the products are licensable or not
    for products_per_licensable_unit in iter_related_per_licensable_unit(
        licensable_units_by_id.values(),
        path_from_lu_to_product,
        publisher=quantification['filters']['publisher'],
        name=quantification['filters']['name'],
    ):
        for licensable_unit_id, related_products in products_per_licensable_unit.items():
            licensable_unit = licensable_units_by_id[licensable_unit_id]
            licensable_products = {product for product in related_products if product_validator(product)}

            # If there ARE licensable products, mark this component key as having licensable products
            if licensable_products:
                # Find all component keys that belong to this licensable unit
                for component in components:
                    metric = component['metric']
                    lu_grouper = getattr(licensable_unit, f'{metric}_grouper', None)
                    if lu_grouper == component['key']:
                        keys_with_licensable_products.add(component['key'])

    # Zero out only components that have NO LUs with licensable products
    for component in components:
        if component['key'] not in keys_with_licensable_products:
            component['quantity'] = 0

    # Recalculate total quantity from all components
    quantity = sum(component['quantity'] for component in components)

    return quantity, components


@registered_lru_cache
def get_highest_licenses(license_types):
    """Remove licenses which are covered/overtaken by other licenses.

    If license 52 contains both 80 and 75, the following licenses
        ('52', '75', '80')
    Would result in:
        ('52',)

    If 80 and 75 don't contain each other, the following licenses
        ('75', '80')
    Would result in:
        ('75', '80')

    Args:
        license_types (tuple): Multiple license types, represented using their id as string.
            To take advantage of caching this works best if the tuple is sorted.

    Returns:
        tuple: Subset of input licenses.

    """
    highest_licenses = set(license_types)

    for current_license_type in license_types:
        current_contains = LICENSE_HIERARCHY.get(current_license_type, set())

        for license_type in license_types:
            if license_type in current_contains:
                highest_licenses.discard(license_type)

    return tuple(sorted(highest_licenses))
