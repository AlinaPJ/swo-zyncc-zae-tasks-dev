# %%
from zae_data_models import infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from shared import raw_paths
from transformations import base_loaders


def vm_host_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['extension_data_name'],
        **data_by_field['extension_data_hardware_systeminfo_uuid'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    if data_by_field['extension_data_summary_hardware_model']:
        physical_machine = tangible.PhysicalMachine(
            **data_by_field['extension_data_summary_hardware_model'],
            **data_by_field['extension_data_summary_hardware_num_cpu_pkgs'],
        )
        base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)

        cpu = tangible.Cpu(
            **data_by_field['extension_data_summary_hardware_cpu_model'],
            **data_by_field['extension_data_summary_hardware_num_cpu_cores'],
            **data_by_field['extension_data_summary_hardware_num_cpu_threads'],
            **data_by_field['extension_data_summary_hardware_cpu_mhz'],
        )
        base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)

    # Whenever the softwarecomponent is not ESXi and not empty, it will be set to VALID in the lookup_table validations
    # and we check here if the outcome is a dictionary. If not, automatically ESXi component gets assigned
    if data_by_field['extension_data_config_product_name'] and isinstance(
        data_by_field['extension_data_config_product_name'],
        dict,
    ):
        software_component = infrastructure.SoftwareComponent(
            **data_by_field['extension_data_config_product_name'],
        )
    else:
        software_component = infrastructure.SoftwareComponent(
            _reliability=20,
            name='esxi',
            publisher='vmware',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)

    vcenter_host = infrastructure.AbstractMachine(
        **data_by_field['extension_data_client_serviceurl'],
    )
    base_loaders.store_transformed_model(vcenter_host, raw_data_model, db_handler=db_handler)

    vcenter_server_component = infrastructure.SoftwareComponent(
        publisher='vmware',
        name='vcenter server',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(vcenter_server_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        vcenter_server_component,
        relations.IsOn(),
        vcenter_host,
        db_handler=db_handler,
    )

    virtual_configuration = infrastructure.VirtualConfiguration(
        **data_by_field['is_standalone'],
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        vmware_virtual_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vcenter_server_component,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )


def vm_host_virtual_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['extension_data_name'],
        **data_by_field['extension_data_hardware_systeminfo_uuid'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    if data_by_field['extension_data_config_product_name'] and isinstance(
        data_by_field['extension_data_config_product_name'],
        dict,
    ):
        software_component = infrastructure.SoftwareComponent(
            **data_by_field['extension_data_config_product_name'],
        )
    else:
        software_component = infrastructure.SoftwareComponent(
            _reliability=20,
            name='esxi',
            publisher='vmware',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)

    vcenter_host = infrastructure.AbstractMachine(
        **data_by_field['extension_data_client_serviceurl'],
    )
    base_loaders.store_transformed_model(vcenter_host, raw_data_model, db_handler=db_handler)

    vcenter_server_component = infrastructure.SoftwareComponent(
        publisher='vmware',
        name='vcenter server',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(vcenter_server_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        vcenter_server_component,
        relations.IsOn(),
        vcenter_host,
        db_handler=db_handler,
    )

    virtual_configuration = infrastructure.VirtualConfiguration(
        **data_by_field['is_standalone'],
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        vmware_virtual_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vcenter_server_component,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )


def vm_host_cloud_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    hardware_data = data_by_field['extension_data_summary_hardware_model']
    number_of_logical_processors = hardware_data.pop('number_of_logical_processors', None)

    machine = infrastructure.AbstractMachine(
        **data_by_field['extension_data_name'],
        **data_by_field['extension_data_hardware_systeminfo_uuid'],
        number_of_logical_processors=number_of_logical_processors,
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    if data_by_field['extension_data_config_product_name']:
        software_component = infrastructure.SoftwareComponent(
            **data_by_field['extension_data_config_product_name'],
        )
    else:
        software_component = infrastructure.SoftwareComponent(
            _reliability=20,
            name='esxi',
            publisher='vmware',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)

    vcenter_host = infrastructure.AbstractMachine(
        **data_by_field['extension_data_client_serviceurl'],
    )
    base_loaders.store_transformed_model(vcenter_host, raw_data_model, db_handler=db_handler)

    vcenter_server_component = infrastructure.SoftwareComponent(
        publisher='vmware',
        name='vcenter server',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(vcenter_server_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        vcenter_server_component,
        relations.IsOn(),
        vcenter_host,
        db_handler=db_handler,
    )

    virtual_configuration = infrastructure.VirtualConfiguration(
        **data_by_field['is_standalone'],
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        vmware_virtual_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vcenter_server_component,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )

    data_by_field['extension_data_summary_hardware_model'].pop('hyperthreading', None)

    cloud_configuration = infrastructure.CloudConfiguration(
        **data_by_field['extension_data_summary_hardware_model'],
        **data_by_field['extension_data_summary_hardware_vendor'],
        **data_by_field['hyper_threading_active'],
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def vm_host_through_vm_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['extension_data_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        _reliability=20,
        name='esxi',
        publisher='vmware',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )


def virtual_machine_information_from_hw_inventory_information(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(_reliability=10)
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

    esxi_host = infrastructure.AbstractMachine(
        **data_by_field['_id']['esxi_host'],
    )
    base_loaders.store_transformed_model(esxi_host, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        _reliability=20,
        name='esxi',
        publisher='vmware',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    vcenter_host = infrastructure.AbstractMachine(
        **data_by_field['_id']['vcenter'],
    )
    base_loaders.store_transformed_model(vcenter_host, raw_data_model, db_handler=db_handler)

    vcenter_server_component = infrastructure.SoftwareComponent(
        publisher='vmware',
        name='vcenter server',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(vcenter_server_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vmware_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), esxi_host, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vcenter_server_component,
        relations.IsOn(),
        vcenter_host,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vcenter_server_component,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )


def store_vcenter_software(merged_data, data_by_field, raw_data_model, db_handler=db):
    if not data_by_field['version']:
        vcenter_software = infrastructure.SoftwareComponent(
            name='vcenter server',
            publisher='vmware',
            type=SoftwareComponentType.OTHER,
            _reliability=40,
        )
        base_loaders.store_transformed_model(vcenter_software, raw_data_model, db_handler=db_handler)
    else:
        path_to_vcenter = raw_paths.VmwPcliRawVcenter.to_vm_host_via_evidence_file

        vcenters = db.get_related_iter(
            raw_data_model,
            path_to_vcenter,
        )

        vcenters_set = {vcenter.extension_data_client_serviceurl for vcenter in vcenters}
        if len(vcenters_set) > 1:
            merged_data['_reliability_per_field']['version'] -= 10
            vcenter_software = infrastructure.SoftwareComponent(**merged_data)
            base_loaders.store_transformed_model(vcenter_software, raw_data_model, db_handler=db_handler)
        else:
            vcenter_software = infrastructure.SoftwareComponent(**merged_data)
            base_loaders.store_transformed_model(vcenter_software, raw_data_model, db_handler=db_handler)


def load_virtual_machine_information_from_vm_info(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
        **{
            # Use ip address from hostname if it contains ip address
            **data_by_field['extension_data_guest_ipaddress'],
            **data_by_field['extension_data_guest_hostname'],
        },
        _reliability=60,
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['guest_os_full_name'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(_reliability=10)
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

    esxi_host = infrastructure.AbstractMachine(
        **data_by_field['_id']['esxi_host'],
    )
    base_loaders.store_transformed_model(esxi_host, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        _reliability=20,
        name='esxi',
        publisher='vmware',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    vcenter_host = infrastructure.AbstractMachine(
        **data_by_field['_id']['vcenter'],
    )
    base_loaders.store_transformed_model(vcenter_host, raw_data_model, db_handler=db_handler)

    vcenter_server_component = infrastructure.SoftwareComponent(
        publisher='vmware',
        name='vcenter server',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(vcenter_server_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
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
    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), esxi_host, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vcenter_server_component,
        relations.IsOn(),
        vcenter_host,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vcenter_server_component,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
