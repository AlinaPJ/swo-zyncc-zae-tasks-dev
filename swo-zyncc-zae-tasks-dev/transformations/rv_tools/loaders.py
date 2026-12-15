# %%
from zae_data_models import infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from transformations import base_loaders


def vinfo_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    virtual_machine_kwargs = {
        'ip_address': data_by_field['guest_host_name'].get(
            'ip_address',
            data_by_field['primary_ip_address'].get('ip_address'),
        ),
        'name': data_by_field['guest_host_name'].get('name'),
        'domain_name': data_by_field['guest_host_name'].get('domain_name'),
        **data_by_field['vm_name'],
        **data_by_field['cpus'],
        **data_by_field['vm_uuid'],
        **data_by_field['powerstate'],
    }

    virtual_machine = infrastructure.AbstractMachine(
        **virtual_machine_kwargs,
    )
    base_loaders.store_transformed_model(virtual_machine, raw_data_model, db_handler=db_handler)

    if data_by_field['os_according_to_the_vmware_tools']:
        operating_system = infrastructure.SoftwareComponent(
            **data_by_field['os_according_to_the_vmware_tools'],
        )
    else:
        operating_system = infrastructure.SoftwareComponent(
            type=SoftwareComponentType.OPERATING_SYSTEM,
            _reliability=0,
        )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    if data_by_field['cluster']['cluster_name'] is None:
        virtual_configuration = infrastructure.VirtualConfiguration(
            standalone_host=True,
            **data_by_field['datacenter'],
        )
    else:
        virtual_configuration = infrastructure.VirtualConfiguration(
            **data_by_field['cluster'],
            **data_by_field['datacenter'],
        )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

    vcenter_server = infrastructure.AbstractMachine(
        **data_by_field['vi_sdk_server'],
        **data_by_field['vi_sdk_uuid'],
    )
    base_loaders.store_transformed_model(vcenter_server, raw_data_model, db_handler=db_handler)

    if not data_by_field['vi_sdk_server_type']:
        vcenter_software = infrastructure.SoftwareComponent(
            name='vcenter server',
            publisher='vmware',
            type=SoftwareComponentType.OTHER,
            _reliability=40,
        )
    else:
        vcenter_software = infrastructure.SoftwareComponent(
            **data_by_field['vi_sdk_server_type'],
        )
    base_loaders.store_transformed_model(vcenter_software, raw_data_model, db_handler=db_handler)

    esxi_host = infrastructure.AbstractMachine(
        **data_by_field['esxi_host'],
    )
    base_loaders.store_transformed_model(esxi_host, raw_data_model, db_handler=db_handler)

    esxi_component = infrastructure.SoftwareComponent(
        type=SoftwareComponentType.OPERATING_SYSTEM,
        name='esxi',
        publisher='vmware',
    )
    base_loaders.store_transformed_model(esxi_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        virtual_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        virtual_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vmware_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    # linking VMs to hosts (part 1)
    base_loaders.save_relation_if_models_exist(
        vmware_configuration,
        relations.RefersTo(),
        virtual_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vcenter_software,
        relations.IsOn(),
        vcenter_server,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vcenter_software,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(esxi_component, relations.IsOn(), esxi_host, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        esxi_component,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    # linking VMs to hosts (part 2)
    base_loaders.save_relation_if_models_exist(
        esxi_component,
        relations.Has(),
        vmware_configuration,
        db_handler=db_handler,
    )


def vhost_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['esxi_host'],
        **data_by_field['esxi_uuid'],
        **data_by_field.get('number_of_cores', {}),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    esx_software = infrastructure.SoftwareComponent(
        **data_by_field['esx_version'],
    )
    base_loaders.store_transformed_model(esx_software, raw_data_model, db_handler=db_handler)

    if data_by_field['cluster']['cluster_name'] is None:
        virtual_configuration = infrastructure.VirtualConfiguration(
            standalone_host=True,
            **data_by_field['datacenter'],
            **data_by_field['vmotion_supported'],
        )
    else:
        virtual_configuration = infrastructure.VirtualConfiguration(
            **data_by_field['cluster'],
            **data_by_field['datacenter'],
            **data_by_field['vmotion_supported'],
        )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['model'],
        **data_by_field['number_of_cpu'],
        **data_by_field['serial_number'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        threads_per_core=merged_data.get('threads_per_core'),
        **data_by_field['cores_per_cpu'],
        **data_by_field['cpu_mhz'],
        **data_by_field['cpu_model'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    vcenter_server = infrastructure.AbstractMachine(
        **data_by_field['vi_sdk_server'],
        **data_by_field['vi_sdk_uuid'],
    )
    base_loaders.store_transformed_model(vcenter_server, raw_data_model, db_handler=db_handler)

    vcenter_software = infrastructure.SoftwareComponent(
        name='vcenter server',
        publisher='vmware',
        type=SoftwareComponentType.OTHER,
        _reliability=40,
    )
    base_loaders.store_transformed_model(vcenter_software, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        vcenter_software,
        relations.IsOn(),
        vcenter_server,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vcenter_software,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vmware_virtual_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        esx_software,
        relations.Has(),
        vmware_virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(esx_software, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        esx_software,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def vhost_virtual_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['esxi_host'],
        **data_by_field['esxi_uuid'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    esx_software = infrastructure.SoftwareComponent(
        **data_by_field['esx_version'],
    )
    base_loaders.store_transformed_model(esx_software, raw_data_model, db_handler=db_handler)

    if data_by_field['cluster']['cluster_name'] is None:
        virtual_configuration = infrastructure.VirtualConfiguration(
            standalone_host=True,
            **data_by_field['datacenter'],
            **data_by_field['vmotion_supported'],
        )
    else:
        virtual_configuration = infrastructure.VirtualConfiguration(
            **data_by_field['cluster'],
            **data_by_field['datacenter'],
            **data_by_field['vmotion_supported'],
        )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(esx_software, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        esx_software,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )


def vhost_cloud_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    number_of_logical_processors = data_by_field['model'].pop('number_of_logical_processors', None)

    machine = infrastructure.AbstractMachine(
        **data_by_field['esxi_host'],
        **data_by_field['esxi_uuid'],
        number_of_logical_processors=number_of_logical_processors,
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    esx_software = infrastructure.SoftwareComponent(
        **data_by_field['esx_version'],
    )
    base_loaders.store_transformed_model(esx_software, raw_data_model, db_handler=db_handler)

    if data_by_field['cluster']['cluster_name'] is None:
        virtual_configuration = infrastructure.VirtualConfiguration(
            standalone_host=True,
            **data_by_field['datacenter'],
        )
    else:
        virtual_configuration = infrastructure.VirtualConfiguration(
            **data_by_field['cluster'],
            **data_by_field['datacenter'],
            **data_by_field['vmotion_supported'],
        )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

    if 'ht_available' in data_by_field:
        data_by_field['model'].pop('hyperthreading', None)
        cloud_configuration = infrastructure.CloudConfiguration(
            **data_by_field['ht_available'],
            **data_by_field['model'],
        )
    else:
        cloud_configuration = infrastructure.CloudConfiguration(
            **data_by_field['model'],
        )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    vcenter_server = infrastructure.AbstractMachine(
        **data_by_field['vi_sdk_server'],
        **data_by_field['vi_sdk_uuid'],
    )
    base_loaders.store_transformed_model(vcenter_server, raw_data_model, db_handler=db_handler)

    vcenter_software = infrastructure.SoftwareComponent(
        name='vcenter server',
        publisher='vmware',
        type=SoftwareComponentType.OTHER,
        _reliability=40,
    )
    base_loaders.store_transformed_model(vcenter_software, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        vcenter_software,
        relations.IsOn(),
        vcenter_server,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vcenter_software,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(esx_software, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        esx_software,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vmware_virtual_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def vhost_unknown_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['esxi_host'],
        **data_by_field['esxi_uuid'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    esx_software = infrastructure.SoftwareComponent(
        **data_by_field['esx_version'],
    )
    base_loaders.store_transformed_model(esx_software, raw_data_model, db_handler=db_handler)

    if data_by_field['cluster']['cluster_name'] is None:
        virtual_configuration = infrastructure.VirtualConfiguration(
            standalone_host=True,
            **data_by_field['datacenter'],
            **data_by_field['vmotion_supported'],
        )
    else:
        virtual_configuration = infrastructure.VirtualConfiguration(
            **data_by_field['cluster'],
            **data_by_field['datacenter'],
            **data_by_field['vmotion_supported'],
        )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(esx_software, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        esx_software,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
