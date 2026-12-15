# %%
from zae_data_models import infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from transformations import base_loaders


def installations_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['device_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    software_component_product_field = infrastructure.SoftwareComponent(
        **data_by_field['product'],
    )
    base_loaders.store_transformed_model(software_component_product_field, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        software_component_product_field,
        relations.IsOn(),
        machine,
        db_handler=db_handler,
    )


def instances_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['host_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        name='database',
        type=SoftwareComponentType.DATABASE,
        publisher='oracle',
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    db_instance = infrastructure.DbInstance(
        **data_by_field['instance_name'],
    )
    base_loaders.store_transformed_model(db_instance, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(software_component, relations.Has(), db_instance, db_handler=db_handler)


def instances_no_name_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['host_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        name='database',
        type=SoftwareComponentType.DATABASE,
        publisher='oracle',
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    db_instance = infrastructure.DbInstance(_reliability=0)
    base_loaders.store_transformed_model(db_instance, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(software_component, relations.Has(), db_instance, db_handler=db_handler)


def physical_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['device_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['cpus'],
        **data_by_field['device_model'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['cpu_version'],
        **data_by_field['cpu_speed'],
        **data_by_field['cores_per_socket'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def physical_without_hardware_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['device_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['device_model'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(_reliability=0)
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def virtual_machine_from_hp_ud_physical(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['device_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )

    if 'vmware' in raw_data_model.device_model:
        vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
        base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            vmware_virtual_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )


def hp_ud_device_model(merged_data, data_by_field, raw_data_model, db_handler=db):
    """Placeholder to allow checking if the hp_ud device model is an expected value.

    If not additional transformations need to be added.

    """


def virtual_with_host_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['device_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(
        **data_by_field['esx_device_name'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['esx_cpus'],
        **data_by_field['esx_model'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['esx_cpu_version'],
        **data_by_field['esx_cpu_speed'],
        **data_by_field['esx_cores_per_socket'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    if raw_data_model.esx_cluster:
        virtual_configuration = infrastructure.VirtualConfiguration(
            cluster_name=raw_data_model.esx_cluster.lower(),
        )
    else:
        virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

    esx_software_component = infrastructure.SoftwareComponent(
        name='esxi',
        publisher='vmware',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(esx_software_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vmware_virtual_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        esx_software_component,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        esx_software_component,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(host_machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def virtual_without_host_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['device_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(_reliability=30)
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def amazon_ec2_cloud_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['device_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    cloud_configuration = infrastructure.CloudConfiguration(
        provider='amazon',
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
