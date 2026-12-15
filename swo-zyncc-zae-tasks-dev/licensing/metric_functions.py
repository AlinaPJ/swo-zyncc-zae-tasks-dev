# %%
import math

from itertools import zip_longest

import regex as re

from zae_data_models import infrastructure, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.utils import registered_lru_cache

from identification.utils import create_machine_type_map, get_machine_host
from licensing import exceptions, oracle_core_factors
from licensing.defaults import get_defaults
from licensing.publishers import Publisher
from shared import consolidated_paths as paths
from transformations.lookup_tables.vmware import versions

# paths from abstract machine
path_from_abstract_machine_to_cloud_configuration = paths.ConsolidatedAbstractMachine.to_cloud_config
path_from_abstract_machine_to_ldom_configuration = paths.ConsolidatedAbstractMachine.to_ldom_config
path_from_abstract_machine_to_lpar_configuration = paths.ConsolidatedAbstractMachine.to_lpar_config
path_from_abstract_machine_to_physical_machine = paths.ConsolidatedAbstractMachine.to_physical_machine
path_from_abstract_machine_to_zone_configuration = paths.ConsolidatedAbstractMachine.to_zone_config
path_from_abstract_machine_to_virtual_configuration = paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual
path_from_abstract_machine_to_hyper_v_configuration = paths.ConsolidatedAbstractMachine.to_hyperv_config
path_from_abstract_machine_to_generic_virtual_configuration = paths.ConsolidatedAbstractMachine.to_generic_config
path_from_abstract_machine_to_npar_configuration = paths.ConsolidatedAbstractMachine.to_npar_config
path_from_abstract_machine_to_vpar_configuration = paths.ConsolidatedAbstractMachine.to_vpar_config
path_from_abstract_machine_to_ivm_configuration = paths.ConsolidatedAbstractMachine.to_ivm_config
abstract_machine_paths = (
    path_from_abstract_machine_to_cloud_configuration,
    path_from_abstract_machine_to_ldom_configuration,
    path_from_abstract_machine_to_lpar_configuration,
    path_from_abstract_machine_to_physical_machine,
    path_from_abstract_machine_to_zone_configuration,
    path_from_abstract_machine_to_virtual_configuration,
    path_from_abstract_machine_to_generic_virtual_configuration,
    path_from_abstract_machine_to_npar_configuration,
    path_from_abstract_machine_to_vpar_configuration,
    path_from_abstract_machine_to_ivm_configuration,
    path_from_abstract_machine_to_hyper_v_configuration,
)

# paths from software component
path_from_software_component_to_abstract_machine = paths.ConsolidatedSoftwareComponent.to_abstract_machine
path_from_software_component_manager_to_virtual_configuration = (
    paths.ConsolidatedSoftwareComponent.to_managed_virtual_configuration
)

# paths from virtual configuration
path_from_virtual_configuration_to_ovm_configuration = paths.ConsolidatedVirtualConfiguration.to_ovm_configuration
path_from_virtual_configuration_to_kvm_configuration = paths.ConsolidatedVirtualConfiguration.to_kvm_configuration
path_from_virtual_configuration_to_software_component = paths.ConsolidatedVirtualConfiguration.to_software_component
path_from_virtual_configuration_to_host = (
    paths.ConsolidatedVirtualConfiguration.to_abstract_machine_via_software_component
)
path_from_virtual_configuration_to_software_component_manager = (
    paths.ConsolidatedVirtualConfiguration.to_managing_software_component
)

# paths from others
path_from_lpar_configuration_to_cpu_pool_configuration = paths.ConsolidatedLparConfiguration.to_cpu_pool_configuration
path_from_physical_machine_to_cpu = paths.ConsolidatedPhysicalMachine.to_cpu
path_from_physical_machine_to_physical_configuration = paths.ConsolidatedPhysicalMachine.to_physical_configuration
path_from_zone_configuration_to_zone_pool_configuration = paths.ConsolidatedZoneConfiguration.to_zone_pool_configuration
path_from_zone_pool_configuration_to_pset_configuration = paths.ConsolidatedZonePoolConfiguration.to_pset_configuration
path_from_cpu_to_cpu_configuration = paths.ConsolidatedCpu.to_cpu_configuration
path_from_cpu_to_numa_nodes = paths.ConsolidatedCpu.to_numa_nodes


def decipher_affinity_vcpu_ids(value):
    vcpu_list = []
    items = value.split(',')
    for item in items:
        if '-' in item:
            lowest, _, highest = item.partition('-')
            vcpu_list.extend(list(range(int(lowest), int(highest) + 1)))
        else:
            vcpu_list.append(int(item))
    return vcpu_list


def get_licensable_cores_from_numa_nodes(vcpu_ids, numa_nodes):
    licensable_cores = 0
    for numa_node in numa_nodes:
        for core_id, thread_id in zip_longest(numa_node.core_affinities, numa_node.thread_affinities):
            if any([core_id in vcpu_ids, thread_id in vcpu_ids]):
                licensable_cores += 1

    return licensable_cores


def count_between_dashed(value):
    lowest, _, highest = value.partition('-')
    if highest:
        return int(highest) - int(lowest) + 1
    return 1


def check_cpu_manufacturer(cpu):
    errors = []

    if cpu.manufacturer == 'amd':
        errors.append(
            exceptions.PotentialError(
                object_id=cpu._id,
                message=f'{cpu._id} may use multichip modules',
            ),
        )

    return errors


def check_physical_machine_number_of_sockets(physical_machine, max_number_of_sockets):
    errors = []

    if max_number_of_sockets is not None:
        physical_machine_values, errors = get_model_required_fields(physical_machine, ['number_of_sockets'])

        if physical_machine_values['number_of_sockets'] > max_number_of_sockets:
            raise exceptions.InapplicableError(
                object_id=physical_machine._id,
                field_name='number_of_sockets',
                expected_value=f'less than or equal to {max_number_of_sockets}',
            )

    return errors


def has_solaris_zone_configuration(machine):
    zone_configurations = db.get_related(
        machine,
        path_from_abstract_machine_to_zone_configuration,
    )

    return bool(zone_configurations)


def check_machine_is_not_a_non_solaris_zone(machine):
    """Keep the plain OVM Sparc metrics from shadowing the combined Solaris-zone-in-OVM-Sparc metrics."""
    if has_solaris_zone_configuration(machine):
        raise exceptions.InapplicableError(
            object_id=machine._id,
            field_name='zone_name',
            expected_value='no capped non-global zones',
        )


def get_abstract_machines_for_vmware(software_component):
    errors = []
    abstract_machines = []

    for field_name, value in {
        'publisher': 'vmware',
        'type': SoftwareComponentType.OPERATING_SYSTEM,
        'name': 'esxi',
    }.items():
        if getattr(software_component, field_name) != value:
            errors.append(
                exceptions.PotentialError(
                    object_id=software_component._id,
                    message=f'{software_component._id} {field_name} field is not "{value}"',
                ),
            )

    if software_component.name == 'esxi':
        abstract_machines.append(
            get_one_related_model_apply_missing_relation_error(
                software_component,
                path_from_software_component_to_abstract_machine,
                select_related=abstract_machine_paths,
            ),
        )

    return abstract_machines, errors


@registered_lru_cache
def get_all_vcenter_software_components_with_version():
    return db.filter(
        infrastructure.ConsolidatedSoftwareComponent,
        name='vcenter server',
        version__in=list(versions.ALL_VCENTERS_LICENSING),
    )


def get_cpu_affinity_value(value):
    return sum(count_between_dashed(part) for part in value.split(','))


def check_field_conflicts(model, required_field):
    if getattr(model, required_field) is None and required_field in getattr(model, '_conflicts', []):
        raise exceptions.MissingDataError(
            object_id=model._id,
            field_name=required_field,
            conflict=True,
            raised=True,
        )


def get_model_required_fields(model, required_fields, publisher=None):
    """Get a model dictionary with at least the required fields.

    If a required field is missing from the model dictionary check if it is empty because
    of an unresolved conflict raising an error if that is the case; otherwise, get a default value
    if it is available for that field raising an error if it is not.

    """
    errors = []
    model_dict = model.dict()
    model_defaults = get_defaults(model, publisher=publisher)

    for required_field in required_fields:
        if required_field not in model_dict or model_dict[required_field] is None:
            check_field_conflicts(model, required_field)

            if model_defaults and required_field in model_defaults:
                model_dict[required_field] = model_defaults[required_field]
                errors.append(
                    exceptions.MissingDataError(
                        object_id=model._id,
                        field_name=required_field,
                        default_value=model_defaults[required_field],
                    ),
                )
            else:
                raise exceptions.MissingDataError(
                    object_id=model._id,
                    field_name=required_field,
                    raised=True,
                )

    return model_dict, errors


@registered_lru_cache(maxsize=50_000)
def get_multiple_related_models(model, path, **filters):
    related_models = db.get_related(
        model,
        path,
        **filters,
    )

    if not related_models:
        raise exceptions.MissingRelationError(
            object_id=model._id,
            path_to_object=path,
        )
    else:
        return related_models


@registered_lru_cache(maxsize=50_000)
def get_one_related_model_apply_inapplicable_error(model, path, select_related=None, **filters):
    # Assume that for abstract machines (unfiltered) related objects are already selected
    if isinstance(model, infrastructure.ConsolidatedAbstractMachine):
        if path not in model._related:
            raise RuntimeError('AbstractMachine is missing prefetched related objects (via select_related)')
        elif not len(model._related[path]):
            raise exceptions.InapplicableError(
                object_id=model._id,
            ) from exceptions.MissingRelationError(
                object_id=model._id,
                path_to_object=path,
                filters=filters,
            )
        elif not select_related and not filters:
            if len(model._related[path]) == 1:
                return model._related[path][0]
            else:
                raise exceptions.CardinalityError(
                    object_id=model._id,
                    path_to_object=path,
                )

    try:
        return db.get_one_related(model, path, select_related=select_related, **filters)
    except ObjectDoesNotExist:
        raise exceptions.InapplicableError(
            object_id=model._id,
        ) from exceptions.MissingRelationError(
            object_id=model._id,
            path_to_object=path,
            filters=filters,
        )
    except MultipleObjectsReturned:
        raise exceptions.CardinalityError(
            object_id=model._id,
            path_to_object=path,
        )


@registered_lru_cache(maxsize=50_000)
def get_one_related_model_apply_missing_relation_error(model, path, select_related=None, **filters):
    try:
        return db.get_one_related(
            model,
            path,
            select_related=select_related,
            **filters,
        )
    except ObjectDoesNotExist:
        raise exceptions.MissingRelationError(
            object_id=model._id,
            path_to_object=path,
            filters=filters,
        )
    except MultipleObjectsReturned:
        if (
            path == path_from_virtual_configuration_to_software_component
            and model.__table__ != 'infrastructure_zone_configuration'
        ):
            raise exceptions.InapplicableError(object_id=model._id)
        else:
            raise exceptions.CardinalityError(
                object_id=model._id,
                path_to_object=path,
            )


def get_oracle_cpu_core_factor(cpu):
    errors = []

    cpu_values, new_errors = get_model_required_fields(cpu, ['number_of_cores'])
    if cpu_values.get('number_of_cores') == 1:
        # All Single Core Chips
        return 1, new_errors

    # ignore errors from 'number_of_cores' field, they are only relevant if 'number_of_cores' was used for oracle core factor definition
    cpu_values, new_errors = get_model_required_fields(cpu, ['family', 'manufacturer', 'model'])
    errors.extend(new_errors)
    for (manufacturer, family_regex, model_regex), core_factor in oracle_core_factors.ORACLE_CORE_FACTORS.items():
        if (
            manufacturer == cpu_values['manufacturer']
            and re.search(family_regex, cpu_values.get('family') or '')
            and re.search(model_regex, cpu_values.get('model') or '')
        ):
            return core_factor, errors

    errors.append(
        exceptions.MissingLookupValueError(
            object_id=cpu._id,
            lookup_key=(cpu_values['manufacturer'], cpu_values['family'], cpu_values.get('model') or ''),
            lookup_table='ORACLE_CORE_FACTORS',
            default_value=oracle_core_factors.DEFAULT_ORACLE_CORE_FACTOR,
        ),
    )

    return oracle_core_factors.DEFAULT_ORACLE_CORE_FACTOR, errors


@registered_lru_cache(maxsize=50_000)
def get_output_for_vmware(machine, max_number_of_sockets):
    quantity = 0
    grouper = None
    errors = []

    try:
        quantity, grouper, errors = physical_machine_host(
            machine,
            max_number_of_sockets=max_number_of_sockets,
        )
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
        else:
            raise error from error.__cause__

    return quantity, grouper, errors


# Total cores


def get_physical_machine_total_cores(physical_machine, cpu):
    errors = []
    physical_machine_values, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
    errors.extend(new_errors)

    cpu_values, new_errors = get_model_required_fields(cpu, ['number_of_cores'])
    errors.extend(new_errors)

    total_cores = physical_machine_values['number_of_cpus'] * cpu_values['number_of_cores']
    # Disable line above and enable lines below if customer uses Capacity on Demand and its values need to be used in calculations
    # cpu_configurations = db.get_related_iter(cpu, path_from_cpu_to_cpu_configuration)
    # if cpu_configurations:
    #     total_cores = 0
    #     for cpu_configuration in cpu_configurations:
    #         total_cores += cpu_configuration.enabled_cores
    # else:
    #     total_cores = physical_machine_values['number_of_cpus'] * cpu_values['number_of_cores']

    return total_cores, errors


def get_ovm_machine_total_cores(ovm_configuration, cpu):
    errors = []
    ovm_config_values, new_errors = get_model_required_fields(ovm_configuration, ['cpu_affinity'])
    errors.extend(new_errors)

    if ovm_config_values['cpu_affinity'] == 'any':
        raise exceptions.InapplicableError(
            object_id=ovm_configuration._id,
            field_name='cpu_affinity',
            expected_value='anything other than "any"',
        )

    cpu_values, new_errors = get_model_required_fields(cpu, ['threads_per_core'])
    errors.extend(new_errors)

    cpu_affinity = get_cpu_affinity_value(ovm_config_values['cpu_affinity'])

    total_cores = math.ceil(cpu_affinity / cpu_values['threads_per_core'])

    return total_cores, errors


def get_kvm_machine_total_cores(kvm_configuration, cpu):
    errors = []
    kvm_config_values, new_errors = get_model_required_fields(kvm_configuration, ['cpu_affinity'])
    errors.extend(new_errors)

    cpu_values, new_errors = get_model_required_fields(cpu, ['threads_per_core'])
    errors.extend(new_errors)

    numa_nodes = db.get_related(
        cpu,
        path_from_cpu_to_numa_nodes,
    )

    if numa_nodes:
        vcpu_ids = decipher_affinity_vcpu_ids(kvm_config_values['cpu_affinity'])

        total_cores = get_licensable_cores_from_numa_nodes(vcpu_ids, numa_nodes)
    else:
        cpu_affinity = get_cpu_affinity_value(kvm_config_values['cpu_affinity'])
        total_cores = math.ceil(cpu_affinity / cpu_values['threads_per_core'])

    return total_cores, errors


def get_solaris_zone_pset_machine_total_cores(pset_configuration, cpu):
    errors = []

    if pset_configuration.max is None and 'max' in getattr(pset_configuration, '_conflicts', []):
        raise exceptions.MissingDataError(
            object_id=pset_configuration._id,
            field_name='max',
            raised=True,
            conflict=True,
        )

    if pset_configuration.max in [None, 65536]:
        raise exceptions.InapplicableError(
            object_id=pset_configuration._id,
            field_name='max',
        )

    cpu_values, new_errors = get_model_required_fields(cpu, ['threads_per_core'])
    errors.extend(new_errors)

    total_cores = pset_configuration.max / cpu_values['threads_per_core']

    return total_cores, errors


def get_threads_per_core(cloud_configuration):
    cloud_configuration_values, errors = get_model_required_fields(cloud_configuration, ['hyperthreading'])

    if cloud_configuration_values['hyperthreading']:
        threads_per_core = 2
    else:
        threads_per_core = 1

    return threads_per_core, errors


def get_cloud_machine_total_cores(cloud_configuration, machine):
    errors = []

    abstract_machine_values, new_errors = get_model_required_fields(machine, ['number_of_logical_processors'])
    errors.extend(new_errors)

    threads_per_core, new_errors = get_threads_per_core(cloud_configuration)
    errors.extend(new_errors)

    total_cores = abstract_machine_values['number_of_logical_processors'] / threads_per_core

    return total_cores, errors


def get_lpar_metric_factor(lpar_configuration):
    errors = []
    if not lpar_configuration.type and not lpar_configuration.mode:
        return None, errors

    if (lpar_configuration.type and 'dedicated' in lpar_configuration.type) or lpar_configuration.mode in [
        'capped',
        'donating',
    ]:
        return lpar_configuration.entitled_capacity, errors
    elif lpar_configuration.mode == 'uncapped':
        return lpar_configuration.online_virtual_cpus, errors
    else:
        raise NotImplementedError(f'Unsupported value for mode in lpar configuration: {lpar_configuration.mode}')


def get_ldom_machine_total_cores(ldom_configuration):
    errors = []
    check_field_conflicts(ldom_configuration, 'max_cores')
    return ldom_configuration.max_cores, errors


def get_solaris_zone_capped_machine_total_cores(zone_configuration, cpu):
    errors = []
    check_field_conflicts(zone_configuration, 'capped_cpus')
    check_field_conflicts(zone_configuration, 'capped_cores')

    if cpu:
        cpu_values, new_errors = get_model_required_fields(cpu, ['threads_per_core'])
        errors.extend(new_errors)
    else:
        cpu_values, new_errors = get_model_required_fields(tangible.Cpu(), ['threads_per_core'])
        errors.extend(new_errors)

    if zone_configuration.capped_cpus and zone_configuration.capped_cores:
        return min(
            zone_configuration.capped_cpus / cpu_values['threads_per_core'],
            zone_configuration.capped_cores,
        ), errors
    elif zone_configuration.capped_cores:
        return zone_configuration.capped_cores, errors
    elif zone_configuration.capped_cpus:
        return (zone_configuration.capped_cpus / cpu_values['threads_per_core']), errors
    else:
        return None, errors


def get_lpar_cpu_pool_machine_total_cores(lpar_configuration):
    errors = []
    check_field_conflicts(lpar_configuration, 'active_cpus')
    return lpar_configuration.active_cpus, errors


def get_generic_virtualization_machine_total_cores(generic_virtual_configuration):
    errors = []
    if generic_virtual_configuration.oracle_classification == infrastructure.OracleClassification.HARD:
        check_field_conflicts(generic_virtual_configuration, 'allocated_cores')
        return generic_virtual_configuration.allocated_cores, errors
    return None, errors


# Metrics


def cloud_vcpu(machine, provider, max_number_of_logical_processors=None):
    grouper = machine._id
    errors = []

    cloud_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_cloud_configuration,
    )
    cloud_configuration_values, new_errors = get_model_required_fields(cloud_configuration, ['provider'])
    errors.extend(new_errors)

    if provider == 'nonauthorised' and cloud_configuration_values['provider'] in [
        'oracle',
        'amazon',
        'google',
        'microsoft',
        'unknown',
    ]:
        raise exceptions.InapplicableError(
            object_id=cloud_configuration._id,
            field_name='provider',
            expected_value='different than "amazon", "google", "microsoft", "oracle" and "unknown"',
        )
    elif provider != 'nonauthorised' and cloud_configuration_values['provider'] != provider:
        raise exceptions.InapplicableError(
            object_id=cloud_configuration._id,
            field_name='provider',
            expected_value=provider,
        )

    if max_number_of_logical_processors is None:
        total_cores, new_errors = get_cloud_machine_total_cores(cloud_configuration, machine)
        errors.extend(new_errors)

        quantity = total_cores

        if provider == 'nonauthorised':
            errors.append(
                exceptions.PotentialError(
                    object_id=cloud_configuration._id,
                    message=f'Non-authorised provider in {cloud_configuration._id}',
                ),
            )
    else:
        abstract_machine_values, new_errors = get_model_required_fields(machine, ['number_of_logical_processors'])
        errors.extend(new_errors)

        if abstract_machine_values['number_of_logical_processors'] > max_number_of_logical_processors:
            raise exceptions.InapplicableError(
                object_id=machine._id,
                field_name='number_of_logical_processors',
                expected_value=f'smaller or equal to {max_number_of_logical_processors}',
            )
        else:
            quantity = max(abstract_machine_values['number_of_logical_processors'] / 4, 1)

            if provider == 'nonauthorised':
                errors.append(
                    exceptions.PotentialError(
                        object_id=cloud_configuration._id,
                        message=f'Non-authorised provider in {cloud_configuration._id}',
                    ),
                )

    return quantity, grouper, errors


def floating_machine_host(machine, max_number_of_sockets=None):
    grouper = machine._id
    errors = []
    all_defaults = get_defaults(tangible.ConsolidatedPhysicalMachine())
    all_defaults.update(get_defaults(tangible.ConsolidatedCpu()))
    oracle_core_factor = oracle_core_factors.DEFAULT_ORACLE_CORE_FACTOR

    if max_number_of_sockets is None:
        selected_keys = ['number_of_cpus', 'number_of_cores', 'manufacturer', 'family', 'model']
        selected_defaults = {key: default_value for key, default_value in all_defaults.items() if key in selected_keys}
        errors = [
            exceptions.MissingDataError(
                object_id=machine._id,
                field_name=field_name,
                default_value=default_value,
                floating=True,
            )
            for field_name, default_value in selected_defaults.items()
        ]

        errors.append(
            exceptions.MissingLookupValueError(
                object_id=machine._id,
                floating=True,
                default_value=oracle_core_factor,
            ),
        )

        quantity = selected_defaults['number_of_cpus'] * selected_defaults['number_of_cores'] * oracle_core_factor
    else:
        selected_keys = ['number_of_cpus', 'number_of_sockets']
        selected_defaults = {key: default_value for key, default_value in all_defaults.items() if key in selected_keys}

        errors = [
            exceptions.MissingDataError(
                object_id=machine._id,
                field_name=field_name,
                default_value=default_value,
                floating=True,
            )
            for field_name, default_value in selected_defaults.items()
        ]

        quantity = selected_defaults['number_of_sockets']

    return quantity, grouper, errors


def ibm_lpar(machine, max_number_of_sockets=None):
    quantity = 0
    errors = []

    lpar_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_lpar_configuration,
    )

    grouper = lpar_configuration._id

    for field_name in ['type', 'mode', 'entitled_capacity', 'online_virtual_cpus']:
        if getattr(lpar_configuration, field_name) is None:
            raise exceptions.MissingDataError(
                object_id=machine._id,
                field_name=field_name,
                raised=True,
                conflict=field_name in getattr(lpar_configuration, 'conflicts', []),
            )

    if lpar_configuration.mode not in ['capped', 'uncapped', 'donating']:
        raise exceptions.MissingDataError(
            object_id=machine._id,
            field_name='mode',
            raised=True,
            conflict=lpar_configuration.mode is None and 'mode' in getattr(lpar_configuration, 'conflicts', []),
        )

    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        errors.append(
            exceptions.PotentialError(
                object_id=error.__cause__.object_id,
                message=f'{error.__cause__.object_id} is not physical',
            ),
        )
        # At the time of writing, it is not yet clear what should happen code-wise
        # when the machine is not physical. In agreement with Andrei Agavriloaiei,
        # the metric computation will stop when this is the case.
        return quantity, grouper, errors

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )
    if max_number_of_sockets is None:
        oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
        errors.extend(new_errors)

        errors.extend(check_cpu_manufacturer(cpu))

        metric_factor, new_errors = get_lpar_metric_factor(lpar_configuration)
        errors.extend(new_errors)

        quantity = metric_factor * oracle_cpu_core_factor
    else:
        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        new_errors = check_physical_machine_number_of_sockets(
            physical_machine,
            max_number_of_sockets,
        )
        errors.extend(new_errors)

        cpu_values, new_errors = get_model_required_fields(cpu, ['number_of_cores'])
        errors.extend(new_errors)

        metric_factor, new_errors = get_lpar_metric_factor(lpar_configuration)
        errors.extend(new_errors)

        quantity = metric_factor / cpu_values['number_of_cores']

    return quantity, grouper, errors


def ibm_lpar_cpu_pool(machine, max_number_of_sockets=None):
    quantity = 0
    errors = []

    lpar_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_lpar_configuration,
    )
    cpu_pool_configuration = get_one_related_model_apply_inapplicable_error(
        lpar_configuration,
        path_from_lpar_configuration_to_cpu_pool_configuration,
    )
    grouper = cpu_pool_configuration._id

    if cpu_pool_configuration.active_cpus is None:
        raise exceptions.MissingDataError(
            object_id=machine._id,
            field_name='active_cpus',
            raised=True,
            conflict='active_cpus' in getattr(cpu_pool_configuration, '_conflicts', []),
        )

    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        errors.append(
            exceptions.PotentialError(
                object_id=error.__cause__.object_id,
                message=f'{error.__cause__.object_id} is not physical',
            ),
        )
        # At the time of writing, it is not yet clear what should happen code-wise
        # when the machine is not physical. In agreement with Andrei Agavriloaiei,
        # the metric computation will stop when this is the case.
        return quantity, grouper, errors

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )
    if max_number_of_sockets is None:
        oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
        errors.extend(new_errors)

        errors.extend(check_cpu_manufacturer(cpu))

        total_cores, new_errors = get_lpar_cpu_pool_machine_total_cores(cpu_pool_configuration)
        errors.extend(new_errors)

        quantity = total_cores * oracle_cpu_core_factor
    else:
        cpu_values, new_errors = get_model_required_fields(
            cpu,
            ['number_of_cores'],
        )
        errors.extend(new_errors)

        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        new_errors = check_physical_machine_number_of_sockets(
            physical_machine,
            max_number_of_sockets,
        )
        errors.extend(new_errors)

        quantity = cpu_pool_configuration.active_cpus / cpu_values['number_of_cores']

    return quantity, grouper, errors


def ibm_lpar_host(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_lpar_configuration,
    )
    try:
        quantity, grouper, errors = physical_machine_host(
            machine,
            max_number_of_sockets=max_number_of_sockets,
            classification_type='LPAR',
        )
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
        else:
            raise error from error.__cause__

    return quantity, grouper, errors


def nup_assumed_usage(machine):
    """This metric is based on the assumption that 1 device = 1 named user plus."""
    quantity = 1
    grouper = machine._id
    errors = []

    return quantity, grouper, errors


def nup_per_client(machine, minimum_nup):
    return minimum_nup, 'client', []


def nup_per_processor(machine, metric, minimum_nup):
    quantity = 0
    grouper = None
    errors = []

    quantity, grouper, errors = metric(machine=machine)
    quantity = quantity * minimum_nup

    return quantity, grouper, errors


def nup_per_server(machine, minimum_nup):
    quantity = 0
    grouper = machine._id
    errors = []

    machine_type = create_machine_type_map()
    host_machine = get_machine_host(machine, machine_type)

    # get_machine_host does not account for if the abstract machine is already directly on a physical machine
    # so if it returns None just use the machine
    machine = host_machine or machine

    try:
        physical_machine = get_multiple_related_models(
            machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.MissingRelationError:
        errors.append(
            exceptions.PotentialError(
                object_id=machine._id,
                message=f'{machine._id} is not related to a physical machine',
            ),
        )
        return quantity, grouper, errors
    quantity = len(physical_machine) * minimum_nup

    return quantity, grouper, errors


def oracle_cloud_ocpu(machine, ocpu_denominator):
    # TODO: update when information about difference in calculations between SE and SE1-2 is available
    errors = []

    cloud_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_cloud_configuration,
    )
    grouper = cloud_configuration._id

    if cloud_configuration.provider is None:
        errors.append(
            exceptions.MissingDataError(
                object_id=cloud_configuration._id,
                field_name='provider',
                conflict='provider' in getattr(cloud_configuration, '_conflicts', []),
            ),
        )
        # use non-authorized metric
    elif cloud_configuration.provider != 'oracle':
        raise exceptions.InapplicableError(
            object_id=cloud_configuration._id,
            field_name='provider',
            expected_value='oracle',
        )

    cloud_configuration_values, new_errors = get_model_required_fields(cloud_configuration, ['ocpu'])
    errors.extend(new_errors)

    quantity = max(math.ceil(cloud_configuration_values['ocpu'] / ocpu_denominator), 1)

    return quantity, grouper, errors


def ovm_sparc_standalone_host(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    check_machine_is_not_a_non_solaris_zone(machine)

    ldom_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_ldom_configuration,
    )
    ldom_manager = get_one_related_model_apply_inapplicable_error(
        ldom_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='ldom manager',
    )
    abstract_machine = get_one_related_model_apply_missing_relation_error(
        ldom_manager,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    try:
        quantity, grouper, errors = physical_machine_host(
            abstract_machine,
            max_number_of_sockets=max_number_of_sockets,
        )
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
        else:
            raise error from error.__cause__

    return quantity, grouper, errors


def ovm_sparc_sub_capacity(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    check_machine_is_not_a_non_solaris_zone(machine)

    ldom_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_ldom_configuration,
    )
    ldom_manager = get_one_related_model_apply_inapplicable_error(
        ldom_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='ldom manager',
    )

    if ldom_configuration.cpu != 'whole-core':
        raise exceptions.InapplicableError(
            object_id=ldom_configuration._id,
            field_name='cpu',
            expected_value='whole-core',
        )

    if ldom_configuration.max_cores is None:
        if 'max_cores' in getattr(ldom_configuration, '_conflicts', []):
            raise exceptions.MissingDataError(
                object_id=ldom_configuration._id,
                field_name='max_cores',
                raised=True,
                conflict=True,
            )
        else:
            raise exceptions.InapplicableError(
                object_id=ldom_configuration._id,
                expected_value='populated',
            )

    ldom_manager_values, new_errors = get_model_required_fields(ldom_manager, ['version'], publisher=Publisher.ORACLE)
    errors.extend(new_errors)

    if int(ldom_manager_values['version'][0]) < 2:
        raise exceptions.InapplicableError(
            object_id=ldom_manager._id,
            expected_value='less than 2',
        )

    host_machine = get_one_related_model_apply_missing_relation_error(
        ldom_manager,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )
    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            host_machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        errors.append(
            exceptions.PotentialError(
                object_id=error.__cause__.object_id,
                message=f'{error.__cause__.object_id} is not physical',
            ),
        )
        # At the time of writing, it is not yet clear what should happen code-wise
        # when the machine is not physical. In agreement with Andrei Agavriloaiei,
        # the metric computation will stop when this is the case.
        return quantity, grouper, errors

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )
    errors.extend(check_cpu_manufacturer(cpu))
    total_cores, new_errors = get_ldom_machine_total_cores(ldom_configuration)
    errors.extend(new_errors)

    if max_number_of_sockets is None:
        oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
        errors.extend(new_errors)

        quantity = total_cores * oracle_cpu_core_factor
        grouper = ldom_configuration._id
    else:
        cpu_values, new_errors = get_model_required_fields(cpu, ['number_of_cores'])
        errors.extend(new_errors)

        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        new_errors = check_physical_machine_number_of_sockets(
            physical_machine,
            max_number_of_sockets,
        )
        errors.extend(new_errors)

        quantity = total_cores / cpu_values['number_of_cores']
        grouper = ldom_configuration._id

    return quantity, grouper, errors


def solaris_zone_in_ovm_sparc_sub_capacity(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    zone_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_zone_configuration,
        capped_cpus=None,
    )

    if 'capped_cpus' in getattr(zone_configuration, '_conflicts', []):
        raise exceptions.MissingDataError(
            object_id=machine._id,
            field_name='capped_cpus',
            raised=True,
            conflict=True,
        )

    # Get PSET config
    zone_pool_configuration = get_one_related_model_apply_missing_relation_error(
        zone_configuration,
        path_from_zone_configuration_to_zone_pool_configuration,
    )
    try:
        pset_configuration = get_one_related_model_apply_missing_relation_error(
            zone_pool_configuration,
            path_from_zone_pool_configuration_to_pset_configuration,
        )
        pset_found = True
    except exceptions.MissingRelationError:
        pset_found = False

    solaris_software_component = get_one_related_model_apply_missing_relation_error(
        zone_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='sunos',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    abstract_machine = get_one_related_model_apply_missing_relation_error(
        solaris_software_component,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    if any(db.get_related(abstract_machine, path_from_abstract_machine_to_physical_machine)):
        errors.append(
            exceptions.InapplicableError(
                object_id=abstract_machine,
            ),
        )
        return quantity, grouper, errors

    ldom_configuration = get_one_related_model_apply_inapplicable_error(
        abstract_machine,
        path_from_abstract_machine_to_ldom_configuration,
    )

    if ldom_configuration.cpu != 'whole-core':
        raise exceptions.InapplicableError(
            object_id=ldom_configuration._id,
            field_name='cpu',
            expected_value='whole-core',
        )

    if ldom_configuration.max_cores is None:
        if 'max_cores' in getattr(ldom_configuration, '_conflicts', []):
            raise exceptions.MissingDataError(
                object_id=ldom_configuration._id,
                field_name='max_cores',
                raised=True,
                conflict=True,
            )
        else:
            raise exceptions.InapplicableError(
                object_id=ldom_configuration._id,
                expected_value='populated',
            )

    ldom_software_component = get_one_related_model_apply_missing_relation_error(
        ldom_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='ldom manager',
    )
    primary_ldom_machine = get_one_related_model_apply_missing_relation_error(
        ldom_software_component,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )
    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            primary_ldom_machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        errors.append(
            exceptions.PotentialError(
                object_id=error.__cause__.object_id,
                message=f'{error.__cause__.object_id} is not physical',
            ),
        )
        # At the time of writing, it is not yet clear what should happen code-wise
        # when the machine is not physical. In agreement with Andrei Agavriloaiei,
        # the metric computation will stop when this is the case.
        return quantity, grouper, errors

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )

    # Check if PSET is capped and raise error if it is
    if pset_found:
        try:
            _, _ = get_solaris_zone_pset_machine_total_cores(pset_configuration, cpu)
        except exceptions.InapplicableError:
            pass
        else:
            raise exceptions.InapplicableError(
                object_id=pset_configuration._id,
            )
    # If PSET is not capped, proceed with normal calculation based off OVM SPARC sub capacity metric logic
    errors.extend(check_cpu_manufacturer(cpu))
    total_cores, new_errors = get_ldom_machine_total_cores(ldom_configuration)
    errors.extend(new_errors)

    if max_number_of_sockets is None:
        oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
        errors.extend(new_errors)

        quantity = total_cores * oracle_cpu_core_factor
        grouper = ldom_configuration._id
    else:
        cpu_values, new_errors = get_model_required_fields(cpu, ['number_of_cores'])
        errors.extend(new_errors)

        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        new_errors = check_physical_machine_number_of_sockets(
            physical_machine,
            max_number_of_sockets,
        )
        errors.extend(new_errors)

        quantity = total_cores / cpu_values['number_of_cores']
        grouper = ldom_configuration._id

    return quantity, grouper, errors


def ovm_x86_pool(machine, max_number_of_sockets=None):
    quantity = []
    errors = []

    # Here we specify that cluster_name must not be None because this is used to differentiate
    # Sub-capacity for OVM and Live Migration. If cluster_name is not populated then it should
    # be assumed that this metric is inapplicable. Currently cluster_name will always be None
    # but when a transformation is written to populate it, this will start to take effect.
    virtual_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_virtual_configuration,
        cluster_name__ne=None,
        **{paths.ConsolidatedVirtualConfiguration.to_ovm_configuration: True},
    )

    ovm_managers = get_multiple_related_models(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='oracle vm manager',
    )
    for ovm_manager in ovm_managers:
        ovm_host_abstract_machine = get_one_related_model_apply_missing_relation_error(
            ovm_manager,
            path_from_software_component_to_abstract_machine,
            select_related=abstract_machine_paths,
        )
        try:
            new_quantity, _, new_errors = physical_machine_host(
                ovm_host_abstract_machine,
                max_number_of_sockets=max_number_of_sockets,
            )
            errors.extend(new_errors)
            quantity.append(new_quantity)
        except exceptions.InapplicableError as error:
            if isinstance(error.__cause__, exceptions.MissingRelationError):
                errors.append(
                    exceptions.PotentialError(
                        object_id=error.__cause__.object_id,
                        message=f'{error.__cause__.object_id} is not physical',
                    ),
                )
                continue
            else:
                raise error from error.__cause__

    quantity.sort(reverse=True)
    grouper = virtual_configuration._id

    return quantity, grouper, errors


def ovm_x86_standalone_host(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    virtual_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_virtual_configuration,
        cluster_name=None,
        **{paths.ConsolidatedVirtualConfiguration.to_ovm_configuration: True},
    )

    if 'cluster_name' in getattr(virtual_configuration, '_conflicts', []):
        raise exceptions.MissingDataError(
            object_id=virtual_configuration._id,
            field_name='cluster_name',
            raised=True,
            conflict=True,
        )

    ovm_manager = get_one_related_model_apply_missing_relation_error(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='oracle vm manager',
    )
    ovm_host_abstract_machine = get_one_related_model_apply_missing_relation_error(
        ovm_manager,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    try:
        quantity, grouper, new_errors = physical_machine_host(
            ovm_host_abstract_machine,
            max_number_of_sockets=max_number_of_sockets,
        )
        errors.extend(new_errors)
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
        else:
            raise error from error.__cause__

    return quantity, grouper, errors


def ovm_x86_sub_capacity(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    # Here we specify that cluster_name must be None because this is used to differentiate
    # Sub-capacity for OVM and Live Migration. If cluster_name is populated then it should
    # be assumed that this metric is inapplicable. Currently cluster_name will always be None
    # but when a transformation is written to populate it, this will start to take effect.
    virtual_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_virtual_configuration,
        cluster_name=None,
        **{paths.ConsolidatedVirtualConfiguration.to_ovm_configuration: True},
    )

    if 'cluster_name' in getattr(virtual_configuration, '_conflicts', []):
        raise exceptions.MissingDataError(
            object_id=virtual_configuration._id,
            field_name='cluster_name',
            raised=True,
            conflict=True,
        )

    ovm_manager = get_one_related_model_apply_missing_relation_error(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='oracle vm manager',
    )
    ovm_config = get_one_related_model_apply_inapplicable_error(
        virtual_configuration,
        path_from_virtual_configuration_to_ovm_configuration,
    )
    ovm_host_abstract_machine = get_one_related_model_apply_missing_relation_error(
        ovm_manager,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            ovm_host_abstract_machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
            return quantity, grouper, errors
        else:
            raise error from error.__cause__

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )
    errors.extend(check_cpu_manufacturer(cpu))

    oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
    errors.extend(new_errors)

    total_cores, new_errors = get_ovm_machine_total_cores(ovm_config, cpu)
    errors.extend(new_errors)
    if max_number_of_sockets is None:
        quantity = total_cores * oracle_cpu_core_factor
        grouper = ovm_config._id
    else:
        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        cpu_values, new_errors = get_model_required_fields(cpu, ['number_of_cores'])
        errors.extend(new_errors)

        errors.extend(
            check_physical_machine_number_of_sockets(
                physical_machine,
                max_number_of_sockets,
            ),
        )
        quantity = total_cores / cpu_values['number_of_cores']
        grouper = ovm_config._id

    return quantity, grouper, errors


def oracle_linux_kvm_standalone_host(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    virtual_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_virtual_configuration,
        **{paths.ConsolidatedVirtualConfiguration.to_kvm_configuration: True},
    )

    kvm_host_software = get_one_related_model_apply_missing_relation_error(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='linux',
        publisher='oracle',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    kvm_host_abstract_machine = get_one_related_model_apply_missing_relation_error(
        kvm_host_software,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    try:
        quantity, grouper, new_errors = physical_machine_host(
            kvm_host_abstract_machine,
            max_number_of_sockets=max_number_of_sockets,
        )
        errors.extend(new_errors)
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
        else:
            raise error from error.__cause__

    return quantity, grouper, errors


def oracle_linux_kvm_sub_capacity(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    virtual_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_virtual_configuration,
        **{paths.ConsolidatedVirtualConfiguration.to_kvm_configuration: True},
    )

    kvm_host_software = get_one_related_model_apply_missing_relation_error(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='linux',
        publisher='oracle',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    kvm_config = get_one_related_model_apply_inapplicable_error(
        virtual_configuration,
        path_from_virtual_configuration_to_kvm_configuration,
    )
    kvm_host_abstract_machine = get_one_related_model_apply_missing_relation_error(
        kvm_host_software,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            kvm_host_abstract_machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
            return quantity, grouper, errors
        else:
            raise error from error.__cause__

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )
    errors.extend(check_cpu_manufacturer(cpu))

    oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
    errors.extend(new_errors)

    total_cores, new_errors = get_kvm_machine_total_cores(kvm_config, cpu)
    errors.extend(new_errors)
    if max_number_of_sockets is None:
        quantity = total_cores * oracle_cpu_core_factor
        grouper = kvm_config._id
    else:
        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        cpu_values, new_errors = get_model_required_fields(cpu, ['number_of_cores'])
        errors.extend(new_errors)

        errors.extend(
            check_physical_machine_number_of_sockets(
                physical_machine,
                max_number_of_sockets,
            ),
        )
        quantity = math.ceil(total_cores / cpu_values['number_of_cores'])
        grouper = kvm_config._id

    return quantity, grouper, errors


def physical_machine_host(machine, max_number_of_sockets=None, classification_type=None, allocated_cores=None):
    errors = []

    physical_machine = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_physical_machine,
    )
    grouper = physical_machine._id

    physical_configuration = db.get_related(
        physical_machine,
        path_from_physical_machine_to_physical_configuration,
    )
    if physical_configuration and classification_type != 'LPAR':
        raise exceptions.InapplicableError(
            object_id=physical_machine._id,
            field_name='number_of_sockets',
            expected_value=f'less than or equal to {max_number_of_sockets}',
        )
    else:
        cpu = get_one_related_model_apply_missing_relation_error(
            physical_machine,
            path_from_physical_machine_to_cpu,
        )
        errors.extend(check_cpu_manufacturer(cpu))
        if max_number_of_sockets is None:
            oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
            # TODO: Update this solution once RepoCpu models are used instead of defaults
            for new_error in new_errors:
                # remove number_of_cores error from new_errors, because same field is checked twice
                # (above and in get_oracle_cpu_core_factor).
                if 'number_of_cores' in str(new_error):
                    new_errors.remove(new_error)
            errors.extend(new_errors)

            if allocated_cores:
                quantity = allocated_cores * oracle_cpu_core_factor
                return quantity, grouper, errors

            total_cores, new_errors = get_physical_machine_total_cores(physical_machine, cpu)
            errors.extend(new_errors)

            quantity = total_cores * oracle_cpu_core_factor
        else:
            physical_machine_values, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
            errors.extend(new_errors)
            errors.extend(check_physical_machine_number_of_sockets(physical_machine, max_number_of_sockets))

            quantity = physical_machine_values['number_of_cpus']

        return quantity, grouper, errors


def solaris_capped_zone(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    zone_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_zone_configuration,
        capped_cpus__ne=None,
    )
    software_component = get_one_related_model_apply_missing_relation_error(
        zone_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='sunos',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    abstract_machine = get_one_related_model_apply_missing_relation_error(
        software_component,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )
    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            abstract_machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        errors.append(
            exceptions.PotentialError(
                object_id=error.__cause__.object_id,
                message=f'{error.__cause__.object_id} is not physical',
            ),
        )
        # At the time of writing, it is not yet clear what should happen code-wise
        # when the machine is not physical. In agreement with Andrei Agavriloaiei,
        # the metric computation will stop when this is the case.
        return quantity, grouper, errors

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )

    total_cores, new_errors = get_solaris_zone_capped_machine_total_cores(zone_configuration, cpu)
    errors.extend(new_errors)

    if max_number_of_sockets is None:
        oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
        errors.extend(new_errors)

        quantity = total_cores * oracle_cpu_core_factor
        grouper = zone_configuration._id

    else:
        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        new_errors = check_physical_machine_number_of_sockets(
            physical_machine,
            max_number_of_sockets,
        )
        errors.extend(new_errors)

        cpu_values, new_errors = get_model_required_fields(
            cpu,
            ['number_of_cores'],
        )
        errors.extend(new_errors)

        quantity = total_cores / cpu_values['number_of_cores']
        grouper = zone_configuration._id

    return quantity, grouper, errors


def solaris_zone_pset(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    zone_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_zone_configuration,
        capped_cpus=None,
    )

    if 'capped_cpus' in getattr(zone_configuration, '_conflicts', []):
        raise exceptions.MissingDataError(
            object_id=machine._id,
            field_name='capped_cpus',
            raised=True,
            conflict=True,
        )

    zone_pool_configuration = get_one_related_model_apply_missing_relation_error(
        zone_configuration,
        path_from_zone_configuration_to_zone_pool_configuration,
    )
    pset_configuration = get_one_related_model_apply_missing_relation_error(
        zone_pool_configuration,
        path_from_zone_pool_configuration_to_pset_configuration,
    )
    software_component = get_one_related_model_apply_missing_relation_error(
        zone_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='sunos',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    abstract_machine = get_one_related_model_apply_missing_relation_error(
        software_component,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )
    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            abstract_machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        errors.append(
            exceptions.PotentialError(
                object_id=error.__cause__.object_id,
                message=f'{error.__cause__.object_id} is not physical',
            ),
        )
        # At the time of writing, it is not yet clear what should happen code-wise
        # when the machine is not physical. In agreement with Andrei Agavriloaiei,
        # the metric computation will stop when this is the case.
        return quantity, grouper, errors

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )

    total_cores, new_errors = get_solaris_zone_pset_machine_total_cores(pset_configuration, cpu)
    errors.extend(new_errors)
    if max_number_of_sockets is None:
        oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
        errors.extend(new_errors)

        quantity = total_cores * oracle_cpu_core_factor
        grouper = pset_configuration._id
    else:
        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        new_errors = check_physical_machine_number_of_sockets(
            physical_machine,
            max_number_of_sockets,
        )
        errors.extend(new_errors)

        cpu_values, new_errors = get_model_required_fields(
            cpu,
            ['number_of_cores'],
        )
        errors.extend(new_errors)

        quantity = total_cores / cpu_values['number_of_cores']
        grouper = pset_configuration._id

    return quantity, grouper, errors


def solaris_zone_standalone_host(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    zone_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_zone_configuration,
    )
    try:
        solaris_zone_manager = get_one_related_model_apply_missing_relation_error(
            zone_configuration,
            path_from_virtual_configuration_to_software_component_manager,
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
    except exceptions.CardinalityError as error:
        raise exceptions.InapplicableError(object_id=error.object_id)

    abstract_machine = get_one_related_model_apply_missing_relation_error(
        solaris_zone_manager,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    try:
        ldom_configuration = db.get_one_related(
            abstract_machine,
            path_from_abstract_machine_to_ldom_configuration,
        )
    except ObjectDoesNotExist:
        ldom_configuration = None

    if ldom_configuration:
        raise exceptions.InapplicableError(object_id=ldom_configuration._id)

    try:
        quantity, grouper, new_errors = physical_machine_host(
            abstract_machine,
            max_number_of_sockets=max_number_of_sockets,
        )
        errors.extend(new_errors)
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
        else:
            raise error from error.__cause__

    return quantity, grouper, errors


def solaris_capped_zone_in_ovm_sparc(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    zone_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_zone_configuration,
        capped_cpus__ne=None,
        zone_name__ne='global',
    )
    solaris_software_component = get_one_related_model_apply_missing_relation_error(
        zone_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='sunos',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    abstract_machine = get_one_related_model_apply_missing_relation_error(
        solaris_software_component,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    if any(db.get_related(abstract_machine, path_from_abstract_machine_to_physical_machine)):
        errors.append(
            exceptions.InapplicableError(
                object_id=abstract_machine,
            ),
        )
        return quantity, grouper, errors

    ldom_configuration = get_one_related_model_apply_inapplicable_error(
        abstract_machine,
        path_from_abstract_machine_to_ldom_configuration,
    )
    ldom_software_component = get_one_related_model_apply_missing_relation_error(
        ldom_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='ldom manager',
    )
    primary_ldom_machine = get_one_related_model_apply_missing_relation_error(
        ldom_software_component,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )
    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            primary_ldom_machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        errors.append(
            exceptions.PotentialError(
                object_id=error.__cause__.object_id,
                message=f'{error.__cause__.object_id} is not physical',
            ),
        )
        # At the time of writing, it is not yet clear what should happen code-wise
        # when the machine is not physical. In agreement with Andrei Agavriloaiei,
        # the metric computation will stop when this is the case.
        return quantity, grouper, errors

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )

    total_cores, new_errors = get_solaris_zone_capped_machine_total_cores(zone_configuration, cpu)
    errors.extend(new_errors)

    if max_number_of_sockets is None:
        oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
        errors.extend(new_errors)

        quantity = total_cores * oracle_cpu_core_factor
        grouper = zone_configuration._id

    else:
        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        new_errors = check_physical_machine_number_of_sockets(
            physical_machine,
            max_number_of_sockets,
        )
        errors.extend(new_errors)

        cpu_values, new_errors = get_model_required_fields(
            cpu,
            ['number_of_cores'],
        )
        errors.extend(new_errors)

        quantity = total_cores / cpu_values['number_of_cores']
        grouper = zone_configuration._id

    return quantity, grouper, errors


def solaris_zone_in_ovm_sparc_pset(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    zone_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_zone_configuration,
        capped_cpus=None,
        zone_name__ne='global',
    )

    if 'capped_cpus' in getattr(zone_configuration, '_conflicts', []):
        raise exceptions.MissingDataError(
            object_id=machine._id,
            field_name='capped_cpus',
            raised=True,
            conflict=True,
        )

    zone_pool_configuration = get_one_related_model_apply_missing_relation_error(
        zone_configuration,
        path_from_zone_configuration_to_zone_pool_configuration,
    )
    pset_configuration = get_one_related_model_apply_missing_relation_error(
        zone_pool_configuration,
        path_from_zone_pool_configuration_to_pset_configuration,
    )
    solaris_software_component = get_one_related_model_apply_missing_relation_error(
        zone_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='sunos',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    abstract_machine = get_one_related_model_apply_missing_relation_error(
        solaris_software_component,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    if any(db.get_related(abstract_machine, path_from_abstract_machine_to_physical_machine)):
        errors.append(
            exceptions.InapplicableError(
                object_id=abstract_machine,
            ),
        )
        return quantity, grouper, errors

    ldom_configuration = get_one_related_model_apply_inapplicable_error(
        abstract_machine,
        path_from_abstract_machine_to_ldom_configuration,
    )
    ldom_software_component = get_one_related_model_apply_missing_relation_error(
        ldom_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='ldom manager',
    )
    primary_ldom_machine = get_one_related_model_apply_missing_relation_error(
        ldom_software_component,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )
    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            primary_ldom_machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        errors.append(
            exceptions.PotentialError(
                object_id=error.__cause__.object_id,
                message=f'{error.__cause__.object_id} is not physical',
            ),
        )
        # At the time of writing, it is not yet clear what should happen code-wise
        # when the machine is not physical. In agreement with Andrei Agavriloaiei,
        # the metric computation will stop when this is the case.
        return quantity, grouper, errors

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )

    total_cores, new_errors = get_solaris_zone_pset_machine_total_cores(pset_configuration, cpu)
    errors.extend(new_errors)
    if max_number_of_sockets is None:
        oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
        errors.extend(new_errors)

        quantity = total_cores * oracle_cpu_core_factor
        grouper = pset_configuration._id
    else:
        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        new_errors = check_physical_machine_number_of_sockets(
            physical_machine,
            max_number_of_sockets,
        )
        errors.extend(new_errors)

        cpu_values, new_errors = get_model_required_fields(
            cpu,
            ['number_of_cores'],
        )
        errors.extend(new_errors)

        quantity = total_cores / cpu_values['number_of_cores']
        grouper = pset_configuration._id

    return quantity, grouper, errors


def solaris_zone_in_ovm_sparc_standalone_host(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    zone_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_zone_configuration,
    )
    try:
        solaris_zone_manager = get_one_related_model_apply_missing_relation_error(
            zone_configuration,
            path_from_virtual_configuration_to_software_component_manager,
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
    except exceptions.CardinalityError as error:
        raise exceptions.InapplicableError(object_id=error.object_id)

    abstract_machine = get_one_related_model_apply_missing_relation_error(
        solaris_zone_manager,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    if any(db.get_related(abstract_machine, path_from_abstract_machine_to_physical_machine)):
        errors.append(
            exceptions.InapplicableError(
                object_id=abstract_machine,
            ),
        )
        return quantity, grouper, errors

    ldom_configuration = get_one_related_model_apply_inapplicable_error(
        abstract_machine,
        path_from_abstract_machine_to_ldom_configuration,
    )
    ldom_software_component = get_one_related_model_apply_missing_relation_error(
        ldom_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='ldom manager',
    )
    primary_ldom_machine = get_one_related_model_apply_missing_relation_error(
        ldom_software_component,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )
    try:
        quantity, grouper, new_errors = physical_machine_host(
            primary_ldom_machine,
            max_number_of_sockets=max_number_of_sockets,
        )
        errors.extend(new_errors)
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
        else:
            raise error from error.__cause__

    return quantity, grouper, errors


def vmware_all_vcenters(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = 'all vCenters'
    errors = []

    vc_software_components = []

    virtual_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_virtual_configuration,
        **{paths.ConsolidatedVirtualConfiguration.to_vmware_configuration: True},
    )
    vmware_manager = get_one_related_model_apply_inapplicable_error(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        publisher='vmware',
        name='vcenter server',
        type=SoftwareComponentType.OTHER,
    )
    vmware_manager_values, new_errors = get_model_required_fields(
        vmware_manager,
        ['version'],
        publisher=Publisher.VMWARE,
    )
    errors.extend(new_errors)
    if errors:
        # Add vmware_manager with default value to all software components with version field
        vc_software_components.append(vmware_manager)

    if vmware_manager_values['version'] not in versions.ALL_VCENTERS_LICENSING:
        raise exceptions.InapplicableError(
            object_id=vmware_manager._id,
            field_name='version',
            expected_value='found in ALL_VCENTERS_LICENSING lookup table',
        )

    managed_virtual_configurations = set()
    vc_software_components.extend(get_all_vcenter_software_components_with_version())
    for vc_software_component in vc_software_components:
        try:
            virtual_configurations = get_multiple_related_models(
                vc_software_component,
                path_from_software_component_manager_to_virtual_configuration,
            )
            managed_virtual_configurations.update(virtual_configurations)
        except exceptions.MissingRelationError as error:
            errors.append(error)

    software_components = set()
    for managed_virtual_configuration in managed_virtual_configurations:
        try:
            software_components.update(
                get_multiple_related_models(
                    managed_virtual_configuration,
                    path_from_virtual_configuration_to_software_component,
                ),
            )
        except exceptions.MissingRelationError as error:
            errors.append(error)

    abstract_machines = set()
    for software_component in software_components:
        vmware_abstract_machines, new_errors = get_abstract_machines_for_vmware(software_component)
        abstract_machines.update(vmware_abstract_machines)
        errors.extend(new_errors)

    for abstract_machine in abstract_machines:
        new_quantity, _, new_errors = get_output_for_vmware(abstract_machine, max_number_of_sockets)
        quantity += new_quantity
        errors.extend(new_errors)

    return quantity, grouper, errors


def vmware_cluster(machine, max_number_of_sockets=None):
    quantity = 0
    errors = []

    virtual_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_virtual_configuration,
        cluster_name__ne=None,
        **{paths.ConsolidatedVirtualConfiguration.to_vmware_configuration: True},
    )
    grouper = virtual_configuration._id

    vmware_manager = get_one_related_model_apply_inapplicable_error(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        publisher='vmware',
        name='vcenter server',
        type=SoftwareComponentType.OTHER,
    )

    # version is not used in this metric, therefore function is called just to check field
    _, new_errors = get_model_required_fields(vmware_manager, ['version'], publisher=Publisher.VMWARE)
    errors.extend(new_errors)

    software_components = get_multiple_related_models(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component,
    )
    abstract_machines = set()
    for software_component in software_components:
        vmware_abstract_machines, new_errors = get_abstract_machines_for_vmware(software_component)
        abstract_machines.update(vmware_abstract_machines)
        errors.extend(new_errors)

    for abstract_machine in abstract_machines:
        new_quantity, _, new_errors = get_output_for_vmware(abstract_machine, max_number_of_sockets)
        quantity += new_quantity
        errors.extend(new_errors)

    return quantity, grouper, errors


def vmware_standalone_host(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    virtual_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_virtual_configuration,
        **{paths.ConsolidatedVirtualConfiguration.to_vmware_configuration: True},
    )
    vmware_manager = get_one_related_model_apply_inapplicable_error(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        publisher='vmware',
        name='vcenter server',
        type=SoftwareComponentType.OTHER,
    )
    # version is not used in this metric, therefore function is called just to check field
    _, new_errors = get_model_required_fields(vmware_manager, ['version'], publisher=Publisher.VMWARE)
    errors.extend(new_errors)

    software_component = get_one_related_model_apply_missing_relation_error(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component,
        publisher='vmware',
        name='esxi',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    abstract_machine = get_one_related_model_apply_missing_relation_error(
        software_component,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )
    quantity, grouper, new_errors = get_output_for_vmware(abstract_machine, max_number_of_sockets)
    errors.extend(new_errors)

    return quantity, grouper, errors


def vmware_vcenter(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    virtual_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_virtual_configuration,
        **{paths.ConsolidatedVirtualConfiguration.to_vmware_configuration: True},
    )
    vmware_manager = get_one_related_model_apply_inapplicable_error(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        publisher='vmware',
        name='vcenter server',
        type=SoftwareComponentType.OTHER,
    )
    vmware_manager_values, new_errors = get_model_required_fields(
        vmware_manager,
        ['version'],
        publisher=Publisher.VMWARE,
    )
    errors.extend(new_errors)

    if vmware_manager_values['version'] not in {**versions.VCENTER_LICENSING, **versions.ALL_VCENTERS_LICENSING}:
        raise exceptions.InapplicableError(
            object_id=vmware_manager._id,
            field_name='version',
            expected_value='found in VCENTER_LICENSING or ALL_VCENTERS_LICENSING lookup tables',
        )

    vcenter_abstract_machine = get_one_related_model_apply_missing_relation_error(
        vmware_manager,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )
    grouper = vcenter_abstract_machine.hostname or vcenter_abstract_machine._id

    managed_virtual_configurations = get_multiple_related_models(
        vmware_manager,
        path_from_software_component_manager_to_virtual_configuration,
    )
    abstract_machines = set()
    for managed_virtual_configuration in managed_virtual_configurations:
        software_components = get_multiple_related_models(
            managed_virtual_configuration,
            path_from_virtual_configuration_to_software_component,
        )
        for software_component in software_components:
            vmware_abstract_machines, new_errors = get_abstract_machines_for_vmware(software_component)
            abstract_machines.update(vmware_abstract_machines)
            errors.extend(new_errors)

    for abstract_machine in abstract_machines:
        new_quantity, _, new_errors = get_output_for_vmware(abstract_machine, max_number_of_sockets)
        quantity += new_quantity
        errors.extend(new_errors)

    return quantity, grouper, errors


def npar_standalone_host(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_npar_configuration,
    )
    try:
        quantity, grouper, errors = physical_machine_host(
            machine,
            max_number_of_sockets=max_number_of_sockets,
        )
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
        else:
            raise error from error.__cause__

    return quantity, grouper, errors


def npar_sub_capacity(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    npar_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_npar_configuration,
    )

    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
            return quantity, grouper, errors
        else:
            raise error from error.__cause__

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )
    errors.extend(check_cpu_manufacturer(cpu))

    oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
    errors.extend(new_errors)

    if npar_configuration.cpu_ok is None:
        if npar_configuration.cpu_max is None:
            raise exceptions.MissingDataError(
                object_id=npar_configuration._id,
                field_name='cpu_max',
                raised=True,
            )
        else:
            total_cores = npar_configuration.cpu_max
    else:
        total_cores = npar_configuration.cpu_ok

    if max_number_of_sockets is None:
        quantity = total_cores * oracle_cpu_core_factor
        grouper = npar_configuration._id
    else:
        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        cpu_values, new_errors = get_model_required_fields(cpu, ['number_of_cores'])
        errors.extend(new_errors)

        errors.extend(
            check_physical_machine_number_of_sockets(
                physical_machine,
                max_number_of_sockets,
            ),
        )
        quantity = total_cores / cpu_values['number_of_cores']
        grouper = npar_configuration._id

    return quantity, grouper, errors


def vpar_standalone_host(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    vpar_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_vpar_configuration,
    )

    vpar_host_software = get_one_related_model_apply_missing_relation_error(
        vpar_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='vpar application software',
        type=SoftwareComponentType.OTHER,
    )
    vpar_host_abstract_machine = get_one_related_model_apply_missing_relation_error(
        vpar_host_software,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    try:
        quantity, grouper, new_errors = physical_machine_host(
            vpar_host_abstract_machine,
            max_number_of_sockets=max_number_of_sockets,
        )
        errors.extend(new_errors)
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
        else:
            raise error from error.__cause__

    return quantity, grouper, errors


def vpar_sub_capacity(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    vpar_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_vpar_configuration,
    )

    vpar_host_software = get_one_related_model_apply_missing_relation_error(
        vpar_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='vpar application software',
        type=SoftwareComponentType.OTHER,
    )
    vpar_host_abstract_machine = get_one_related_model_apply_missing_relation_error(
        vpar_host_software,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            vpar_host_abstract_machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
            return quantity, grouper, errors
        else:
            raise error from error.__cause__

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )
    errors.extend(check_cpu_manufacturer(cpu))

    oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
    errors.extend(new_errors)

    if vpar_configuration.cpu_max is None:
        raise exceptions.MissingDataError(
            object_id=vpar_configuration._id,
            field_name='cpu_max',
            raised=True,
        )
    else:
        total_cores = vpar_configuration.cpu_max

    if max_number_of_sockets is None:
        quantity = total_cores * oracle_cpu_core_factor
        grouper = vpar_configuration._id
    else:
        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        cpu_values, new_errors = get_model_required_fields(cpu, ['number_of_cores'])
        errors.extend(new_errors)

        errors.extend(
            check_physical_machine_number_of_sockets(
                physical_machine,
                max_number_of_sockets,
            ),
        )
        quantity = total_cores / cpu_values['number_of_cores']
        grouper = vpar_configuration._id

    return quantity, grouper, errors


def ivm_standalone_host(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    ivm_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_ivm_configuration,
    )

    ivm_host_software = get_one_related_model_apply_missing_relation_error(
        ivm_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='integrity virtual machine',
        type=SoftwareComponentType.OTHER,
    )
    ivm_host_abstract_machine = get_one_related_model_apply_missing_relation_error(
        ivm_host_software,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    try:
        quantity, grouper, new_errors = physical_machine_host(
            ivm_host_abstract_machine,
            max_number_of_sockets=max_number_of_sockets,
        )
        errors.extend(new_errors)
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
        else:
            raise error from error.__cause__

    return quantity, grouper, errors


def ivm_sub_capacity(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    ivm_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_ivm_configuration,
    )

    ivm_host_software = get_one_related_model_apply_missing_relation_error(
        ivm_configuration,
        path_from_virtual_configuration_to_software_component_manager,
        name='integrity virtual machine',
        type=SoftwareComponentType.OTHER,
    )
    ivm_host_abstract_machine = get_one_related_model_apply_missing_relation_error(
        ivm_host_software,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    try:
        physical_machine = get_one_related_model_apply_inapplicable_error(
            ivm_host_abstract_machine,
            path_from_abstract_machine_to_physical_machine,
        )
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
            return quantity, grouper, errors
        else:
            raise error from error.__cause__

    cpu = get_one_related_model_apply_missing_relation_error(
        physical_machine,
        path_from_physical_machine_to_cpu,
    )
    errors.extend(check_cpu_manufacturer(cpu))

    oracle_cpu_core_factor, new_errors = get_oracle_cpu_core_factor(cpu)
    errors.extend(new_errors)

    if ivm_configuration.cpu_max is None:
        raise exceptions.MissingDataError(
            object_id=ivm_configuration._id,
            field_name='cpu_max',
            raised=True,
        )
    else:
        total_cores = ivm_configuration.cpu_max

    if max_number_of_sockets is None:
        quantity = total_cores * oracle_cpu_core_factor
        grouper = ivm_configuration._id
    else:
        _, new_errors = get_model_required_fields(physical_machine, ['number_of_cpus'])
        errors.extend(new_errors)

        cpu_values, new_errors = get_model_required_fields(cpu, ['number_of_cores'])
        errors.extend(new_errors)

        errors.extend(
            check_physical_machine_number_of_sockets(
                physical_machine,
                max_number_of_sockets,
            ),
        )
        quantity = total_cores / cpu_values['number_of_cores']
        grouper = ivm_configuration._id

    return quantity, grouper, errors


def hyper_v_standalone_host(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    virtual_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_hyper_v_configuration,
    )

    hyper_v_host_software = get_one_related_model_apply_missing_relation_error(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component,
        type=SoftwareComponentType.OTHER,
        name='hyper-v',
    )
    hyper_v_host_abstract_machine = get_one_related_model_apply_missing_relation_error(
        hyper_v_host_software,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    try:
        quantity, grouper, new_errors = physical_machine_host(
            hyper_v_host_abstract_machine,
            max_number_of_sockets=max_number_of_sockets,
        )
        errors.extend(new_errors)
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
        else:
            raise error from error.__cause__

    return quantity, grouper, errors


def soft_partitioned_vm(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = None
    errors = []

    virtual_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_virtual_configuration,
    )
    grouper = virtual_configuration._id

    # Raise InapplicableError in case the oracle_classification is not set as 'soft'
    get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_generic_virtual_configuration,
        oracle_classification=infrastructure.OracleClassification.SOFT,
    )

    software_components = get_multiple_related_models(
        virtual_configuration,
        path_from_virtual_configuration_to_software_component,
    )

    abstract_machines = set()
    for software_component in software_components:
        if software_component.type != SoftwareComponentType.OTHER:
            errors.append(
                exceptions.PotentialError(
                    object_id=software_component._id,
                    message=f'{software_component._id} has incorrect type.',
                ),
            )

        if software_component.name != 'generic hypervisor':
            errors.append(
                exceptions.PotentialError(
                    object_id=software_component._id,
                    message=f'{software_component._id} has incorrect name.',
                ),
            )

        abstract_machine = get_one_related_model_apply_inapplicable_error(
            software_component,
            path_from_software_component_to_abstract_machine,
            select_related=abstract_machine_paths,
        )

        abstract_machines.add(abstract_machine)

    for abstract_machine in abstract_machines:
        try:
            subquantity, _, new_errors = physical_machine_host(
                abstract_machine,
                max_number_of_sockets=max_number_of_sockets,
            )
            errors.extend(new_errors)
        except exceptions.InapplicableError as error:
            if isinstance(error.__cause__, exceptions.MissingRelationError):
                errors.append(
                    exceptions.PotentialError(
                        object_id=error.__cause__.object_id,
                        message=f'{error.__cause__.object_id} is not physical',
                    ),
                )
            else:
                raise error from error.__cause__
        else:
            quantity += subquantity

    return quantity, grouper, errors


def hard_partitioned_vm(machine, max_number_of_sockets=None):
    quantity = 0
    grouper = machine._id
    errors = []

    get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_virtual_configuration,
    )

    # Raise InapplicableError in case the oracle_classification is not set as 'hard'
    generic_virtual_configuration = get_one_related_model_apply_inapplicable_error(
        machine,
        path_from_abstract_machine_to_generic_virtual_configuration,
        oracle_classification=infrastructure.OracleClassification.HARD,
    )

    software_component = get_one_related_model_apply_inapplicable_error(
        generic_virtual_configuration,
        paths.ConsolidatedGenericVirtualConfiguration.to_software_component,
    )

    abstract_machine_for_software_component = get_one_related_model_apply_inapplicable_error(
        software_component,
        path_from_software_component_to_abstract_machine,
        select_related=abstract_machine_paths,
    )

    try:
        quantity, _, new_errors = physical_machine_host(
            abstract_machine_for_software_component,
            max_number_of_sockets=max_number_of_sockets,
            allocated_cores=generic_virtual_configuration.allocated_cores,
        )
        errors.extend(new_errors)
    except exceptions.InapplicableError as error:
        if isinstance(error.__cause__, exceptions.MissingRelationError):
            errors.append(
                exceptions.PotentialError(
                    object_id=error.__cause__.object_id,
                    message=f'{error.__cause__.object_id} is not physical',
                ),
            )
        else:
            raise error from error.__cause__

    return quantity, grouper, errors


def individual(individual):
    """This metric applied to individuals, each counts as one."""
    quantity = 1
    grouper = individual._id
    errors = []

    return quantity, grouper, errors
