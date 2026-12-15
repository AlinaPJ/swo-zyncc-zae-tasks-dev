# %%
from functools import partial

from taskrunner.graphdb import db

from shared import raw_paths
from transformations import base_transformers, lookup_tables, utils


def cores_per_cpu(value, raw_data_model, field_name='number_of_cores'):
    return {field_name: int(value) / int(raw_data_model.extension_data_summary_hardware_num_cpu_pkgs)}


def threads_per_core(value, raw_data_model, field_name='threads_per_core'):
    if value is None or raw_data_model.extension_data_summary_hardware_num_cpu_cores is None:
        return {}
    else:
        return {field_name: int(value) / int(raw_data_model.extension_data_summary_hardware_num_cpu_cores)}


def process_vm_hostname(value, raw_data_model):
    return {
        **base_transformers.process_host_name(value, raw_data_model),
        **base_transformers.make_lowercase(value, raw_data_model, 'vm_name'),
    }


def lookup_version_reliability(value, raw_data_model, table):
    lookup_value = base_transformers.lookup(value, raw_data_model, table)['version']
    return base_transformers.version_number_reliability(
        lookup_value,
        raw_data_model,
        relative_reliability_function=partial(utils.count_delimiters, delimiters='.+-'),
    )


def parse_ipaddress(value, raw_data_model, allow_none=False):
    if allow_none and value is None:
        return {}

    value = value.partition(',')[0]

    return base_transformers.noop(value, raw_data_model, field_name='ip_address')


def related_vcenter_and_esxi_host(value, raw_data_model):
    path_to_vmhost = raw_paths.VmwPcliVirtualmachine.to_vm_host
    vmhost = db.get_one_related(raw_data_model, path_to_vmhost)

    return {
        'vcenter': base_transformers.process_host_name(
            vmhost.extension_data_client_serviceurl,
            raw_data_model,
            allow_none=True,
        ),
        'esxi_host': base_transformers.process_host_name(vmhost.extension_data_name, raw_data_model),
    }


def lookup_vcenter_version_soft(value, raw_data_model):
    if value is None:
        return {}

    try:
        return lookup_version_reliability(
            value,
            raw_data_model,
            table=lookup_tables.vmware.versions.VERSIONS,
        )
    except KeyError:
        return {}


def related_hw_inventory_information_info(value, raw_data_model):
    path_to_hw_inventory_information = raw_paths.VmwPcliVirtualmachine.to_hw_inventory_information_evidence_file
    hw_inventory_information = db.get_one_related(
        raw_data_model,
        path_to_hw_inventory_information,
        identified_type='hw_inventory_information',
    )

    path_to_virtual_machine = raw_paths.VmwPcliHwInventoryInformation.to_virtual_machine

    virtual_machine = db.get_one_related(
        hw_inventory_information,
        path_to_virtual_machine,
        name=raw_data_model.name,
    )

    path_to_vmhost = raw_paths.VmwPcliVirtualmachine.to_vm_host
    vmhost = db.get_one_related(virtual_machine, path_to_vmhost)

    return {
        'vcenter': base_transformers.process_host_name(vmhost.extension_data_client_serviceurl, raw_data_model),
        'esxi_host': base_transformers.process_host_name(vmhost.extension_data_name, raw_data_model),
    }
