# %%
"""Azure Information lookup for the Microsoft SDD report.

Provides Azure-specific fields needed for the 'Azure Information' ReportGroup in the
Windows and SQL Server sheets. Raw Azure context is looked up by VM name; AHB metrics
are computed at report time using the consolidated AbstractMachine vCPU count.
"""

from zae_data_models import azure_exports

from taskrunner.graphdb import db

from identification.reports.microsoft_sdd_report_utils import computations
from shared import consolidated_paths as paths

# Graph traversal paths
_path_from_resource_to_resource_group = paths.Resource.to_resource_group
_path_from_resource_group_to_subscription = paths.ResourceGroup.to_subscription
_path_from_subscription_to_subscription_properties = paths.Subscription.to_subscription_properties
_path_from_resource_to_resource_properties = paths.Resource.to_resource_properties


def _get_azure_context(resource):
    """Get subscription info, resource group, and resource properties for a resource.

    Returns:
        tuple: (subscription_name, subscription_id, resource_group, offer_type, resource_properties)

    """
    subscription_name = None
    subscription_id = None
    resource_group = None
    offer_type = None
    resource_properties = None

    resource_groups = db.get_related(resource, _path_from_resource_to_resource_group)
    if resource_groups:
        resource_group_object = resource_groups[0]
        resource_group = resource_group_object.resource_group

        subscriptions = db.get_related(resource_group_object, _path_from_resource_group_to_subscription)
        if subscriptions:
            subscription = subscriptions[0]
            subscription_name = subscription.subscription_name
            subscription_id = subscription.subscription_id

            subscription_properties = db.get_related(
                subscription,
                _path_from_subscription_to_subscription_properties,
            )
            if subscription_properties:
                offer_type = subscription_properties[0].offer_type

    resource_properties_list = db.get_related(resource, _path_from_resource_to_resource_properties)
    if resource_properties_list:
        resource_properties = resource_properties_list[0]

    return subscription_name, subscription_id, resource_group, offer_type, resource_properties


def _empty_context():
    return {
        'subscription_name': None,
        'subscription_id': None,
        'resource_group': None,
        'offer_type': None,
        'windows_license_type': None,
        'sql_license_type': None,
        'sql_image_sku': None,
    }


def _merge_context(existing, update):
    for field, value in update.items():
        if value is not None and existing.get(field) is None:
            existing[field] = value


def _build_windows_vm_info(machine, context):
    """Build Azure info dict for a Windows Server VM."""
    license_type = context['windows_license_type']
    vcpu = machine.number_of_logical_processors

    ahb_cores = computations.compute_ahb_cores(context['offer_type'], vcpu)
    hybrid_benefit = computations.compute_hybrid_benefit_windows_srv(license_type, context['offer_type'])

    return {
        'subscription_name': context['subscription_name'],
        'subscription_id': context['subscription_id'],
        'resource_group': context['resource_group'],
        'license_type': license_type,
        'offer_type': context['offer_type'],
        'ahb_cores': ahb_cores,
        'hybrid_benefit': hybrid_benefit,
        'std_ahb_cores': None,
        'ent_ahb_cores': None,
    }


def _build_sql_vm_info(machine, context):
    """Build Azure info dict for a SQL VM."""
    license_type = context['sql_license_type']
    sql_image_sku = context['sql_image_sku']
    vcpu = machine.number_of_logical_processors

    std_ahb_cores = computations.compute_std_ahb_cores(sql_image_sku, context['offer_type'], vcpu)
    ent_ahb_cores = computations.compute_ent_ahb_cores(sql_image_sku, context['offer_type'], vcpu)
    hybrid_benefit = computations.compute_hybrid_benefit_sql(license_type, context['offer_type'])

    return {
        'subscription_name': context['subscription_name'],
        'subscription_id': context['subscription_id'],
        'resource_group': context['resource_group'],
        'license_type': license_type,
        'offer_type': context['offer_type'],
        'ahb_cores': None,
        'hybrid_benefit': hybrid_benefit,
        'std_ahb_cores': std_ahb_cores,
        'ent_ahb_cores': ent_ahb_cores,
    }


def get_azure_context_lookup():
    """Build a lookup dict from VM name (lowercased) to raw Azure context.

    Returns:
        dict: {vm_name_lower: azure_context_dict}

    """
    lookup = {}

    for resource in db.all(azure_exports.Resource):
        if not resource.name:
            continue

        resource_type = (resource.type or '').lower()

        # Skip SQL PaaS resources - those are not VM-related
        if 'microsoft.sql' in resource_type and 'virtualmachine' not in resource_type:
            continue

        subscription_name, subscription_id, resource_group, offer_type, resource_properties = _get_azure_context(
            resource,
        )

        if 'sqlvirtualmachine' in resource_type:
            context_update = {
                'subscription_name': subscription_name,
                'subscription_id': subscription_id,
                'resource_group': resource_group,
                'offer_type': offer_type,
                'sql_license_type': resource_properties.license_type if resource_properties else None,
                'sql_image_sku': resource_properties.sql_image_sku if resource_properties else None,
            }
        else:
            context_update = {
                'subscription_name': subscription_name,
                'subscription_id': subscription_id,
                'resource_group': resource_group,
                'offer_type': offer_type,
                'windows_license_type': resource_properties.license_type if resource_properties else None,
            }

        key = resource.name.lower()
        existing = lookup.get(key)
        if existing is None:
            lookup[key] = {**_empty_context(), **{k: v for k, v in context_update.items() if v is not None}}
        else:
            _merge_context(existing, context_update)

    return lookup


def get_azure_info_for_machine(machine, context_lookup, sheet_name):
    """Build Azure Information for a cloud machine at report time.

    AHB metrics use the consolidated machine's validated vCPU count
    (number_of_logical_processors) rather than re-parsing the raw VM size field.
    """
    context = context_lookup.get((machine.name or '').lower())
    if not context:
        return None

    if sheet_name == 'SQL Server':
        if not context.get('sql_image_sku'):
            return None
        return _build_sql_vm_info(machine, context)

    if sheet_name in ('Windows Server', 'Windows Client'):
        return _build_windows_vm_info(machine, context)

    return None
