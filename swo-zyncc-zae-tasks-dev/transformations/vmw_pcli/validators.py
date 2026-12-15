# %%
from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db

from shared import raw_paths
from transformations import base_validators, lookup_tables
from transformations.exceptions import ValidationError


def parse_ipaddress(value, raw_data_model, allow_none=False):
    """Extract the first ip-address in a list of ip-addresses and validate if its an ip-address."""
    if not allow_none:
        base_validators.is_not_none(value, raw_data_model)
    elif value is None:
        return None

    value = value.partition(',')[0]

    base_validators.is_ipaddress(value, raw_data_model, allow_none=True)


def unique_vcenter_in_evidence_set(value, raw_data_model):
    path_to_vcenter = raw_paths.VmwPcliRawVcenter.to_vm_host_via_evidence_file

    vcenters = db.get_related_iter(
        raw_data_model,
        path_to_vcenter,
    )

    vcenters_set = {vcenter.extension_data_client_serviceurl for vcenter in vcenters}
    if len(vcenters_set) > 1:
        path_to_evidence_file = raw_paths.RawDataModel.to_evidence_file
        evidence_file = db.get_one_related(
            raw_data_model,
            path_to_evidence_file,
        )
        return {f"Multiple vCenters listed inside file '{evidence_file.name}'."}


def related_vcenter_and_esxi_host(value, raw_data_model):
    path_to_vmhost = raw_paths.VmwPcliVirtualmachine.to_vm_host

    try:
        vmhost = db.get_one_related(raw_data_model, path_to_vmhost)
    except MultipleObjectsReturned:
        raise ValidationError(
            f'There are multiple related ESXi hosts found for virtual machine object {raw_data_model._id}. Please investigate.',
        )
    except ObjectDoesNotExist:
        raise ValidationError(
            f'There are no related ESXi hosts found for virtual machine object {raw_data_model._id}. Please investigate.',
        )

    base_validators.host_name(vmhost.extension_data_client_serviceurl, raw_data_model, allow_none=True)
    base_validators.host_name(vmhost.extension_data_name, raw_data_model)


def related_hw_inventory_information_info(value, raw_data_model):
    path_to_hw_inventory_information = raw_paths.VmwPcliVirtualmachine.to_hw_inventory_information_evidence_file
    try:
        hw_inventory_information = db.get_one_related(
            raw_data_model,
            path_to_hw_inventory_information,
            identified_type='hw_inventory_information',
        )
    except MultipleObjectsReturned:
        raise ValidationError(
            f'There are multiple related HW inventory information files found for virtual machine object {raw_data_model._id} part of VMs information file. Please investigate.',
        )
    except ObjectDoesNotExist:
        raise ValidationError(
            f'There are no related HW inventory information files found for virtual machine object {raw_data_model._id} part of VMs information file. Please investigate.',
        )

    path_to_virtual_machine = raw_paths.VmwPcliHwInventoryInformation.to_virtual_machine
    try:
        virtual_machine = db.get_one_related(
            hw_inventory_information,
            path_to_virtual_machine,
            name=raw_data_model.name,
        )
    except MultipleObjectsReturned:
        raise ValidationError(
            f'There are multiple virtual machines with the same name found in the HW inventory information file for virtual machine object {raw_data_model._id}. Please investigate.',
        )
    except ObjectDoesNotExist:
        raise ValidationError(
            f'There are no virtual machines with the same name found in the HW inventory information file for virtual machine object {raw_data_model._id}. Please investigate.',
        )

    path_to_vmhost = raw_paths.VmwPcliVirtualmachine.to_vm_host
    try:
        vmhost = db.get_one_related(virtual_machine, path_to_vmhost)
    except MultipleObjectsReturned:
        raise ValidationError(
            f'There are multiple related ESXi hosts found for virtual machine object {raw_data_model._id}. Please investigate.',
        )
    except ObjectDoesNotExist:
        raise ValidationError(
            f'There are no related ESXi hosts found for virtual machine object {raw_data_model._id}. Please investigate.',
        )

    base_validators.host_name(vmhost.extension_data_client_serviceurl, raw_data_model)
    base_validators.host_name(vmhost.extension_data_name, raw_data_model)


def vcenter_version_check_soft(value, raw_data_model):
    messages = set()
    validation_error = base_validators.is_in_lookup_table_soft(
        value,
        raw_data_model,
        table=lookup_tables.vmware.versions.VERSIONS,
        table_name='vmware.versions.VERSIONS',
    )
    if validation_error:
        messages.update(validation_error)

    return messages
