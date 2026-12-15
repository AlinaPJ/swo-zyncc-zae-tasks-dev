# %%
from contextlib import suppress
from typing import NamedTuple

from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db

from augmentation import machine_type_classification
from shared import consolidated_paths as paths
from transformations import base_transformers


def get_operating_system(machine):
    try:
        return db.get_one_related(
            machine,
            paths.ConsolidatedAbstractMachine.to_software_component,
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
    except ObjectDoesNotExist:
        return None


def get_physical_for_abstract_machine(machine):
    try:
        return db.get_one_related(machine, paths.ConsolidatedAbstractMachine.to_physical_machine)
    except ObjectDoesNotExist:
        return None


def get_cpu(physical_machine):
    try:
        return db.get_one_related(physical_machine, paths.ConsolidatedPhysicalMachine.to_cpu)
    except ObjectDoesNotExist:
        return None


def get_virtual(machine):
    path_to_vmware_virtual_configuration = paths.ConsolidatedAbstractMachine.to_vmware_virtual_configuration
    path_to_hvm_configuration = paths.ConsolidatedAbstractMachine.to_hvm_config

    with suppress(ObjectDoesNotExist):
        return db.get_one_related(machine, path_to_vmware_virtual_configuration)
    # TODO: remove this when all transformations for vmware have been updated
    # to the new structure
    if db.get_related(machine, paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual):
        return True
    with suppress(ObjectDoesNotExist):
        return db.get_one_related(machine, paths.ConsolidatedAbstractMachine.to_cloud_config)
    with suppress(ObjectDoesNotExist):
        return db.get_one_related(machine, paths.ConsolidatedAbstractMachine.to_ovm_config)
    with suppress(ObjectDoesNotExist):
        return db.get_one_related(machine, path_to_hvm_configuration)
    with suppress(ObjectDoesNotExist):
        return db.get_one_related(machine, paths.ConsolidatedAbstractMachine.to_hyperv_config)

    return None


class Machine(NamedTuple):
    os_name: str
    os_edition: str
    physical_machine_manufacturer: str
    physical_machine_family: str
    cpu_manufacturer: str
    cpu_family: str


def get_machine_attributes(machine):
    operating_system = get_operating_system(machine)
    physical_machine = get_physical_for_abstract_machine(machine)
    cpu = get_cpu(physical_machine) if physical_machine else None

    os_name = operating_system.name if operating_system and operating_system.name is not None else ''
    os_edition = operating_system.edition if operating_system and operating_system.edition is not None else ''

    physical_machine_manufacturer = (
        physical_machine.manufacturer if physical_machine and physical_machine.manufacturer is not None else ''
    )
    physical_machine_family = (
        physical_machine.family if physical_machine and physical_machine.family is not None else ''
    )

    cpu_manufacturer = cpu.manufacturer if cpu and cpu.manufacturer is not None else ''
    cpu_family = cpu.family if cpu and cpu.family is not None else ''

    return Machine(
        os_name,
        os_edition,
        physical_machine_manufacturer,
        physical_machine_family,
        cpu_manufacturer,
        cpu_family,
    )


def machine_classifier(machine):
    all_machine_attributes = get_machine_attributes(machine)
    os_attributes = (all_machine_attributes.os_name, all_machine_attributes.os_edition)
    physical_machine_attributes = (
        all_machine_attributes.physical_machine_manufacturer,
        all_machine_attributes.physical_machine_family,
    )
    cpu_attributes = (all_machine_attributes.cpu_manufacturer, all_machine_attributes.cpu_family)

    virtual = get_virtual(machine)

    if (
        os_attributes in machine_type_classification.SERVER_OS
        and physical_machine_attributes in machine_type_classification.SERVER_MACHINES
        and cpu_attributes in machine_type_classification.SERVER_CPUS
    ):
        return 'server'
    elif (
        os_attributes in machine_type_classification.WORKSTATION_OS
        and physical_machine_attributes in machine_type_classification.WORKSTATION_MACHINES
        and cpu_attributes in machine_type_classification.WORKSTATION_CPUS
    ):
        return 'workstation'
    elif virtual and os_attributes in machine_type_classification.WORKSTATION_OS:
        return 'vdi'
    else:
        try:
            return base_transformers.perform_tuple_lookup(
                all_machine_attributes,
                machine_type_classification.MACHINE_TYPE_CLASSIFICATION,
            )
        except KeyError:
            return 'unclassified'
