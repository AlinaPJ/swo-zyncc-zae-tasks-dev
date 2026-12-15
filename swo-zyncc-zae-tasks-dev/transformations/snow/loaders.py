# %%
from zae_data_models import infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from transformations import base_loaders
from transformations.exceptions import ValidationError


def snow_applications_per_computer(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['computer_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    application_data = data_by_field['application']
    if isinstance(application_data, dict):
        application_data = {
            **application_data,
            '_reliability': 50 if 'edition' in application_data else 30,
        }

    software_component = base_loaders.store_software_and_related(
        application_data,
        None,
        raw_data_model,
        machine,
        db_handler=db_handler,
    )
    # Only create a ghost DbInstance for SQL Server components
    if software_component and software_component.name and 'sql server' in software_component.name.lower():
        database_instance = infrastructure.DbInstance(
            _reliability=0,
        )
        base_loaders.store_transformed_model(database_instance, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.Has(),
            database_instance,
            db_handler=db_handler,
        )

    if data_by_field['operating_system']:
        operating_system = infrastructure.SoftwareComponent(
            **data_by_field['operating_system'],
        )
        base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            operating_system,
            relations.IsOn(),
            machine,
            db_handler=db_handler,
        )
        base_loaders.tag_transformed_records(
            [machine, operating_system],
            data_by_field['organisation'],
            raw_data_model,
            db_handler,
        )
    else:
        base_loaders.tag_transformed_record(machine, data_by_field['organisation'], raw_data_model, db_handler)


def snow_files_per_computer(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['computer_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    base_loaders.store_software_and_related(
        data_by_field['application'],
        None,
        raw_data_model,
        machine,
        db_handler=db_handler,
    )


def physical_and_virtual_servers_per_datacenter_hyper_v_virtual(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **data_by_field['logical_processors'],
        **data_by_field['power_state'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['host_computer_name'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(data_by_field['last_scanned'], data_by_field['operating_system']),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    host_operating_system = infrastructure.SoftwareComponent(
        type=SoftwareComponentType.OPERATING_SYSTEM,
        name='windows',
        publisher='microsoft',
        _reliability=30,
    )
    base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        datacenter_name=merged_data['datacenter_name'],
        cluster_name=merged_data['cluster_name'],
        **data_by_field['drs_enabled'],
        **data_by_field['high_availability_enabled'],
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    hyper_v_configuration = infrastructure.HypervConfiguration()
    base_loaders.store_transformed_model(hyper_v_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, host_machine, operating_system, host_operating_system, virtual_configuration, hyper_v_configuration],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.Has(),
        hyper_v_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )


def physical_and_virtual_servers_per_datacenter_hyper_v_physical(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    host_machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **data_by_field['power_state'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    if (
        'name' in data_by_field['operating_system']
        and data_by_field['operating_system']['name'] == 'windows'
        and 'server' in data_by_field['operating_system']['edition']
    ):
        host_operating_system = infrastructure.SoftwareComponent(
            **operating_system_reliability(data_by_field['last_scanned'], data_by_field['operating_system']),
        )
    elif not data_by_field['operating_system']:
        host_operating_system = infrastructure.SoftwareComponent(
            type=SoftwareComponentType.OTHER,
            name='windows',
            _reliability=15,
        )
    else:
        raise ValidationError(
            f'Hyper-V host does not have Windows Server OS for object: "{raw_data_model._id}". Please investigate this scenario.',
        )

    base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

    hyper_v_software = infrastructure.SoftwareComponent(
        name='hyper-v',
        publisher='microsoft',
        type=SoftwareComponentType.OTHER,
        _reliability=40,
    )
    base_loaders.store_transformed_model(hyper_v_software, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        datacenter_name=merged_data['datacenter_name'],
        cluster_name=merged_data['cluster_name'],
        **data_by_field['drs_enabled'],
        **data_by_field['high_availability_enabled'],
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    hyper_v_configuration = infrastructure.HypervConfiguration()
    base_loaders.store_transformed_model(hyper_v_configuration, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['last_scanned'],
        **data_by_field['processors'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['last_scanned'],
        **data_by_field['processor_type'],
        **data_by_field['host_cores'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [
            host_machine,
            host_operating_system,
            hyper_v_software,
            virtual_configuration,
            hyper_v_configuration,
            physical_machine,
            cpu,
        ],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_software,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_software,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_software,
        relations.Has(),
        hyper_v_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def physical_and_virtual_servers_per_datacenter_vmware_virtual(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    if (
        data_by_field['operating_system']
        and 'name' in data_by_field['operating_system']
        and data_by_field['operating_system']['name'] == 'vcenter server'
    ):
        raise ValidationError(
            f'VMware virtual OS is vCenter Server for object: "{raw_data_model._id}". Please investigate this scenario and build additional transformation logic.',
        )
    else:
        machine = infrastructure.AbstractMachine(
            **data_by_field['last_scanned'],
            **data_by_field['computer_name'],
            **data_by_field['logical_processors'],
            **data_by_field['power_state'],
        )
        base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

        host_machine = infrastructure.AbstractMachine(
            **data_by_field['last_scanned'],
            **data_by_field['host_computer_name'],
        )
        base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

        operating_system = infrastructure.SoftwareComponent(
            **operating_system_reliability(data_by_field['last_scanned'], data_by_field['operating_system']),
        )
        base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

        host_operating_system = infrastructure.SoftwareComponent(
            type=SoftwareComponentType.OPERATING_SYSTEM,
            name='esxi',
            publisher='vmware',
            _reliability=30,
        )
        base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

        virtual_configuration = infrastructure.VirtualConfiguration(
            datacenter_name=merged_data['datacenter_name'],
            cluster_name=merged_data['cluster_name'],
            **data_by_field['drs_enabled'],
            **data_by_field['high_availability_enabled'],
        )
        base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

        vmware_configuration = infrastructure.VmwareVirtualConfiguration()
        base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.tag_transformed_records(
            [
                machine,
                host_machine,
                operating_system,
                host_operating_system,
                virtual_configuration,
                vmware_configuration,
            ],
            data_by_field['organisation'],
            raw_data_model,
            db_handler,
        )

        base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            virtual_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            vmware_configuration,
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
        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.Has(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.Has(),
            vmware_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.IsOn(),
            host_machine,
            db_handler=db_handler,
        )


def physical_and_virtual_servers_per_datacenter_vmware_physical(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    if data_by_field['operating_system'].get('name') == 'vcenter server':
        raise ValidationError(
            f'ESXi host OS is vCenter Server for object: "{raw_data_model._id}". Please investigate this scenario and build additional transformation logic.',
        )
    else:
        host_machine = infrastructure.AbstractMachine(
            **data_by_field['last_scanned'],
            **data_by_field['computer_name'],
            **data_by_field['power_state'],
        )
        base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

        host_operating_system = infrastructure.SoftwareComponent(
            **operating_system_reliability(data_by_field['last_scanned'], data_by_field['operating_system']),
        )
        base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

        virtual_configuration = infrastructure.VirtualConfiguration(
            datacenter_name=merged_data['datacenter_name'],
            cluster_name=merged_data['cluster_name'],
            **data_by_field['drs_enabled'],
            **data_by_field['high_availability_enabled'],
        )
        base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

        vmware_configuration = infrastructure.VmwareVirtualConfiguration()
        base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

        physical_machine = tangible.PhysicalMachine(
            **data_by_field['last_scanned'],
            **data_by_field['processors'],
        )
        base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

        cpu = tangible.Cpu(
            **data_by_field['last_scanned'],
            **data_by_field['processor_type'],
            **data_by_field['host_cores'],
        )
        base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

        base_loaders.tag_transformed_records(
            [host_machine, host_operating_system, virtual_configuration, vmware_configuration, physical_machine, cpu],
            data_by_field['organisation'],
            raw_data_model,
            db_handler,
        )

        base_loaders.save_relation_if_models_exist(
            vmware_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.Has(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.IsOn(),
            host_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_machine,
            relations.IsOn(),
            physical_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def physical_and_virtual_servers_per_datacenter_unknown_technology_virtual(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **data_by_field['logical_processors'],
        **data_by_field['power_state'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['host_computer_name'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(data_by_field['last_scanned'], data_by_field['operating_system']),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    host_operating_system = infrastructure.SoftwareComponent(
        type=SoftwareComponentType.OPERATING_SYSTEM,
        _reliability=10,
    )
    base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        datacenter_name=merged_data['datacenter_name'],
        cluster_name=merged_data['cluster_name'],
        **data_by_field['drs_enabled'],
        **data_by_field['high_availability_enabled'],
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, host_machine, operating_system, host_operating_system, virtual_configuration],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )


def physical_and_virtual_servers_per_datacenter_unknown_technology_physical(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    host_machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **data_by_field['power_state'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    host_operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(data_by_field['last_scanned'], data_by_field['operating_system']),
    )
    base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        datacenter_name=merged_data['datacenter_name'],
        cluster_name=merged_data['cluster_name'],
        **data_by_field['drs_enabled'],
        **data_by_field['high_availability_enabled'],
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['last_scanned'],
        **data_by_field['processors'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['last_scanned'],
        **data_by_field['processor_type'],
        **data_by_field['host_cores'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [host_machine, host_operating_system, virtual_configuration, physical_machine, cpu],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(host_machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def all_computers_hyper_v_physical(merged_data, data_by_field, raw_data_model, db_handler=db):
    if (
        data_by_field['operating_system_normalized'].get('name') == 'windows'
        and 'server' in data_by_field['operating_system_normalized']['edition']
    ):
        machine = infrastructure.AbstractMachine(
            **data_by_field['last_scanned'],
            **data_by_field['computer_name'],
            **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
        )
        base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

        operating_system = infrastructure.SoftwareComponent(
            **operating_system_reliability(
                data_by_field['last_scanned'],
                data_by_field['operating_system_normalized'],
                data_by_field['architecture'],
            ),
        )
        base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

        virtual_configuration = infrastructure.VirtualConfiguration()
        base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

        hyper_v_configuration = infrastructure.HypervConfiguration()
        base_loaders.store_transformed_model(hyper_v_configuration, raw_data_model, db_handler=db_handler)

        physical_machine = tangible.PhysicalMachine(
            **data_by_field['last_scanned'],
            **data_by_field['processors'],
            **data_by_field['model'],
        )
        base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

        cpu = tangible.Cpu(
            **data_by_field['last_scanned'],
            **data_by_field['processor_type'],
            **data_by_field['cores_per_processor'],
            **data_by_field['processor_speed'],
        )
        base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

        base_loaders.tag_transformed_records(
            [machine, operating_system, virtual_configuration, hyper_v_configuration, physical_machine, cpu],
            data_by_field['organisation'],
            raw_data_model,
            db_handler,
        )

        base_loaders.save_relation_if_models_exist(
            hyper_v_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            operating_system,
            relations.Has(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)
    else:
        raise ValidationError(
            f'Hyper-V host does not have Windows Server OS for object: "{raw_data_model._id}". Please investigate this scenario.',
        )


def all_computers_no_hypervisor_esxi_physical(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(
            data_by_field['last_scanned'],
            data_by_field['operating_system_normalized'],
            data_by_field['architecture'],
        ),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['last_scanned'],
        **data_by_field['processors'],
        **data_by_field['model'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['last_scanned'],
        **data_by_field['processor_type'],
        **data_by_field['cores_per_processor'],
        **data_by_field['processor_speed'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, virtual_configuration, vmware_configuration, physical_machine, cpu],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(
        vmware_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def all_computers_no_hypervisor_solaris_physical(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(
            data_by_field['last_scanned'],
            data_by_field['operating_system_normalized'],
            data_by_field['architecture'],
        ),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['last_scanned'],
        **data_by_field['processors'],
        **data_by_field['model'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['last_scanned'],
        **data_by_field['processor_type'],
        **data_by_field['cores_per_processor'],
        **data_by_field['processor_speed'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        zone_name='global',
    )
    base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, physical_machine, cpu, zone_configuration],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.Manages(),
        zone_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(zone_configuration, relations.RefersTo(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def all_computers_no_hypervisor_physical(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(
            data_by_field['last_scanned'],
            data_by_field['operating_system_normalized'],
            data_by_field['architecture'],
        ),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['last_scanned'],
        **data_by_field['processors'],
        **data_by_field['model'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['last_scanned'],
        **data_by_field['processor_type'],
        **data_by_field['cores_per_processor'],
        **data_by_field['processor_speed'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, physical_machine, cpu],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def all_computers_no_hypervisor_unknown_hardware(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(
            data_by_field['last_scanned'],
            data_by_field['operating_system_normalized'],
            data_by_field['architecture'],
        ),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)


def all_computers_cloud_hypervisor(merged_data, data_by_field, raw_data_model, db_handler=db):
    # Only set number_of_logical_processors when the CLOUD_MODELS lookup resolved to an actual
    # instance type. When model resolves to empty (e.g. raw value 'Azure'), skip it — the Azure
    # export proves the authoritative value and consolidation should use that instead.
    if data_by_field['model'].get('instance_type'):
        number_of_logical_processors = data_by_field['model'].pop('number_of_logical_processors', None)
        if number_of_logical_processors is None:
            number_of_logical_processors = data_by_field['logical_processors'].get('number_of_logical_processors')
    else:
        number_of_logical_processors = None

    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
        **({'number_of_logical_processors': number_of_logical_processors} if number_of_logical_processors else {}),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(
            data_by_field['last_scanned'],
            data_by_field['operating_system_normalized'],
            data_by_field['architecture'],
        ),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    cloud_configuration = infrastructure.CloudConfiguration(
        **data_by_field['last_scanned'],
        **data_by_field['model'],
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, cloud_configuration],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def all_computers_hyper_v_hypervisor_virtual(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
        **data_by_field['logical_processors'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(
            data_by_field['last_scanned'],
            data_by_field['operating_system_normalized'],
            data_by_field['architecture'],
        ),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    if not raw_data_model.host_computer_name:
        host_kwargs = {
            '_reliability': 0,
        }
    else:
        host_kwargs = {
            **data_by_field['last_scanned'],
            **data_by_field['host_computer_name'],
        }
    host_machine = infrastructure.AbstractMachine(
        **host_kwargs,
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    host_operating_system = infrastructure.SoftwareComponent(
        type=SoftwareComponentType.OPERATING_SYSTEM,
        name='windows',
        publisher='microsoft',
        _reliability=30,
    )
    base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    hyper_v_configuration = infrastructure.HypervConfiguration()
    base_loaders.store_transformed_model(hyper_v_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, host_machine, host_operating_system, virtual_configuration, hyper_v_configuration],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.Has(),
        hyper_v_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )


def all_computers_vmware_hypervisor_virtual(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
        **data_by_field['logical_processors'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(
            data_by_field['last_scanned'],
            data_by_field['operating_system_normalized'],
            data_by_field['architecture'],
        ),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vmware_configuration,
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

    if data_by_field['host_computer_name']:
        host_machine = infrastructure.AbstractMachine(
            **data_by_field['last_scanned'],
            **data_by_field['host_computer_name'],
        )
        base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

        host_operating_system = infrastructure.SoftwareComponent(
            type=SoftwareComponentType.OPERATING_SYSTEM,
            name='esxi',
            publisher='vmware',
            _reliability=30,
        )
        base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

        base_loaders.tag_transformed_records(
            [
                machine,
                operating_system,
                host_machine,
                host_operating_system,
                virtual_configuration,
                vmware_configuration,
            ],
            data_by_field['organisation'],
            raw_data_model,
            db_handler,
        )

        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.Has(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.Has(),
            vmware_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.IsOn(),
            host_machine,
            db_handler=db_handler,
        )
    else:
        base_loaders.tag_transformed_records(
            [machine, operating_system, virtual_configuration, vmware_configuration],
            data_by_field['organisation'],
            raw_data_model,
            db_handler,
        )


def all_computers_solaris_hypervisor(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(
            data_by_field['last_scanned'],
            data_by_field['operating_system_normalized'],
            data_by_field['architecture'],
        ),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        _reliability=30,
    )
    base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, zone_configuration],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(zone_configuration, relations.RefersTo(), machine, db_handler=db_handler)


def all_computers_virtualization_hypervisor_virtual(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
        **data_by_field['logical_processors'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(
            data_by_field['last_scanned'],
            data_by_field['operating_system_normalized'],
            data_by_field['architecture'],
        ),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    records = [machine, operating_system, virtual_configuration]
    if data_by_field['host_computer_name']:
        host_machine = infrastructure.AbstractMachine(
            **data_by_field['last_scanned'],
            **data_by_field['host_computer_name'],
        )
        base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

        host_operating_system = infrastructure.SoftwareComponent(
            type=SoftwareComponentType.OPERATING_SYSTEM,
            _reliability=30,
        )
        base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)
        records.extend([host_machine, host_operating_system])

        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.Has(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.IsOn(),
            host_machine,
            db_handler=db_handler,
        )

    base_loaders.tag_transformed_records(
        records,
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def all_virtual_servers_generic_virtualisation(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
        **data_by_field['virtual_cores'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(data_by_field['last_scanned'], data_by_field['operating_system']),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['host_computer_name'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    host_operating_system = infrastructure.SoftwareComponent(
        type=SoftwareComponentType.OPERATING_SYSTEM,
        _reliability=30,
    )
    base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, host_machine, host_operating_system, virtual_configuration],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )


def all_virtual_servers_solaris_virtualisation(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(data_by_field['last_scanned'], data_by_field['operating_system']),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        _reliability=30,
    )
    base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, zone_configuration],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(zone_configuration, relations.RefersTo(), machine, db_handler=db_handler)


def all_virtual_servers_hyper_v_virtualisation(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
        **data_by_field['virtual_cores'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(data_by_field['last_scanned'], data_by_field['operating_system']),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['host_computer_name'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    host_operating_system = infrastructure.SoftwareComponent(
        type=SoftwareComponentType.OPERATING_SYSTEM,
        name='windows',
        publisher='microsoft',
        _reliability=30,
    )
    base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    hyper_v_configuration = infrastructure.HypervConfiguration()
    base_loaders.store_transformed_model(hyper_v_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, host_machine, host_operating_system, virtual_configuration, hyper_v_configuration],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        hyper_v_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.Has(),
        hyper_v_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )


def all_virtual_servers_vmware_virtualisation(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
        **data_by_field['virtual_cores'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(data_by_field['last_scanned'], data_by_field['operating_system']),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        vmware_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vmware_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )

    if data_by_field['host_computer_name']:
        host_machine = infrastructure.AbstractMachine(
            **data_by_field['last_scanned'],
            **data_by_field['host_computer_name'],
        )
        base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

        host_operating_system = infrastructure.SoftwareComponent(
            type=SoftwareComponentType.OPERATING_SYSTEM,
            name='esxi',
            publisher='vmware',
            _reliability=30,
        )
        base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

        base_loaders.tag_transformed_records(
            [
                machine,
                operating_system,
                host_machine,
                host_operating_system,
                virtual_configuration,
                vmware_configuration,
            ],
            data_by_field['organisation'],
            raw_data_model,
            db_handler,
        )

        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.Has(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.Has(),
            vmware_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_operating_system,
            relations.IsOn(),
            host_machine,
            db_handler=db_handler,
        )
    else:
        base_loaders.tag_transformed_records(
            [machine, operating_system, virtual_configuration, vmware_configuration],
            data_by_field['organisation'],
            raw_data_model,
            db_handler,
        )


def all_virtual_servers_cloud(merged_data, data_by_field, raw_data_model, db_handler=db):
    # Only set number_of_logical_processors when the CLOUD_MODELS lookup resolved to an actual
    # instance type. When model resolves to empty (e.g. raw value 'Azure'), skip it — the Azure
    # export proves the authoritative value and consolidation should use that instead.
    if data_by_field['model']:
        number_of_logical_processors = data_by_field['model'].pop(
            'number_of_logical_processors',
            data_by_field['virtual_cores']['number_of_logical_processors'],
        )
    else:
        number_of_logical_processors = None

    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
        **({'number_of_logical_processors': number_of_logical_processors} if number_of_logical_processors else {}),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(data_by_field['last_scanned'], data_by_field['operating_system']),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    cloud_configuration = infrastructure.CloudConfiguration(
        **data_by_field['last_scanned'],
        **data_by_field['model'],
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, cloud_configuration],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def all_virtual_servers_hp_physical(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['last_scanned'],
        **data_by_field['computer_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['computer_name'] else {}),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(data_by_field['last_scanned'], data_by_field['operating_system']),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['last_scanned'],
        **data_by_field['model'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['last_scanned'],
        **data_by_field['processor_type'],
        **data_by_field['virtual_cores'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, physical_machine, cpu],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def operating_system_reliability(last_scanned, operating_system, architecture=None):
    if '_reliability' in operating_system:
        if last_scanned['_reliability'] > 10:
            os_reliability = operating_system['_reliability']
        else:
            os_reliability = last_scanned['_reliability']
        operating_system.pop('_reliability')
    else:
        os_reliability = last_scanned['_reliability']

    result = {
        '_reliability': os_reliability,
        **operating_system,
    }

    # Add architecture/bitness if provided
    if architecture is not None:
        result.update(architecture)

    return result


def snow_all_java_installations(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['computer_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    base_loaders.store_software_and_related(
        data_by_field['vendor'],
        None,
        raw_data_model,
        machine,
        db_handler=db_handler,
    )


def dummy_loader(merged_data, data_by_field, raw_data_model, db_handler=db):
    pass


# ---- AllDatacenters loaders ----


def all_datacenters_hyper_v(merged_data, data_by_field, raw_data_model, db_handler=db):
    # Host-side entities
    host_machine = infrastructure.AbstractMachine(
        **data_by_field['host_last_scan_date'],
        **data_by_field['host_computer_name'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    host_operating_system = infrastructure.SoftwareComponent(
        **operating_system_reliability(data_by_field['host_last_scan_date'], data_by_field['host_operating_system']),
    )
    base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

    # Hyper-V software runs on the host machine and manages the virtual and Hyper-V configurations.
    hyper_v_software = infrastructure.SoftwareComponent(
        name='hyper-v',
        publisher='microsoft',
        type=SoftwareComponentType.OTHER,
        _reliability=40,
    )
    base_loaders.store_transformed_model(hyper_v_software, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['host_last_scan_date'],
        **data_by_field['host_processor_count'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['host_last_scan_date'],
        **data_by_field['host_processor_type'],
        **data_by_field['host_total_core_count'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        datacenter_name=merged_data['datacenter_name'],
        **data_by_field['drs_enabled'],
        **data_by_field['high_availability_enabled'],
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    hyper_v_configuration = infrastructure.HypervConfiguration()
    base_loaders.store_transformed_model(hyper_v_configuration, raw_data_model, db_handler=db_handler)

    # VM-side entities
    machine = infrastructure.AbstractMachine(
        **data_by_field['vm_last_scan_date'],
        **data_by_field['virtual_machine'],
        **data_by_field['power_state'],
        **data_by_field['logical_processors'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    all_models = [
        host_machine,
        host_operating_system,
        hyper_v_software,
        physical_machine,
        cpu,
        virtual_configuration,
        hyper_v_configuration,
        machine,
    ]

    if data_by_field['operating_system']:
        operating_system = infrastructure.SoftwareComponent(
            **operating_system_reliability(data_by_field['vm_last_scan_date'], data_by_field['operating_system']),
        )
        base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            operating_system,
            relations.IsOn(),
            machine,
            db_handler=db_handler,
        )
        all_models.append(operating_system)

    base_loaders.tag_transformed_records(
        all_models,
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    # Host-side relations
    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_software,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_software,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_software,
        relations.Has(),
        hyper_v_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        physical_machine,
        relations.Contains(),
        cpu,
        db_handler=db_handler,
    )

    # VM-side relations
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def all_datacenters_azure(merged_data, data_by_field, raw_data_model, db_handler=db):
    # For Azure cloud machines there is no host in the infrastructure data model; skip host creation.
    machine = infrastructure.AbstractMachine(
        **data_by_field['vm_last_scan_date'],
        **data_by_field['virtual_machine'],
        **data_by_field['power_state'],
        **data_by_field['logical_processors'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    all_models = [machine]

    if data_by_field['operating_system']:
        operating_system = infrastructure.SoftwareComponent(
            **operating_system_reliability(data_by_field['vm_last_scan_date'], data_by_field['operating_system']),
        )
        base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            operating_system,
            relations.IsOn(),
            machine,
            db_handler=db_handler,
        )
        all_models.append(operating_system)

    # Create CloudConfiguration from the CLOUD_MODELS lookup result when available.
    vm_model_result = data_by_field['vm_model']
    cloud_config_fields = {k: v for k, v in vm_model_result.items() if k != 'number_of_logical_processors'}
    if cloud_config_fields:
        cloud_configuration = infrastructure.CloudConfiguration(
            provider='microsoft',
            **cloud_config_fields,
        )
        base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            cloud_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )
        all_models.append(cloud_configuration)

    base_loaders.tag_transformed_records(
        all_models,
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )


def snow_applications_per_device(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['device_computer'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_record(machine, data_by_field['organisation'], raw_data_model, db_handler)
    base_loaders.store_software_and_related(
        data_by_field['application'],
        None,
        raw_data_model,
        machine,
        db_handler=db_handler,
    )


def deployment_check_without_host(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['computer_name'],
        **data_by_field['power_state'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    if data_by_field['operating_system']:
        operating_system = infrastructure.SoftwareComponent(
            **data_by_field['operating_system'],
        )
        base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)

    if raw_data_model.source == 'Virtual Management Option':
        virtual_configuration = infrastructure.VirtualConfiguration()
        base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            virtual_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )


def deployment_check_with_host(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['computer_name'],
        **data_by_field['power_state'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(**data_by_field['host_computer_name'])
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    if data_by_field['operating_system']:
        operating_system = infrastructure.SoftwareComponent(
            **data_by_field['operating_system'],
        )
        base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)

    host_managing_software = infrastructure.SoftwareComponent(
        _reliability=0,
    )
    base_loaders.store_transformed_model(host_managing_software, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        _reliability=0 if raw_data_model.source != 'Virtual Management Option' else None,
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        host_managing_software,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_managing_software,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def deployment_check_cloud(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['computer_name'],
        **data_by_field['power_state'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    if data_by_field['operating_system']:
        operating_system = infrastructure.SoftwareComponent(
            **data_by_field['operating_system'],
        )
        base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)

    cloud_configuration = infrastructure.CloudConfiguration(provider='microsoft')
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def microsoft_sql_server_hardware_comparison_virtual(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['computer_name'],
        **data_by_field['logical_processors'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        **data_by_field['application_name'],
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    db_instance = infrastructure.DbInstance(_reliability=0)
    base_loaders.store_transformed_model(db_instance, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        _reliability=0,
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, software_component, db_instance, virtual_configuration],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.Has(),
        db_instance,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def microsoft_sql_server_hardware_comparison_physical(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['computer_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['processors'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['total_cores'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        **data_by_field['application_name'],
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    db_instance = infrastructure.DbInstance(_reliability=0)
    base_loaders.store_transformed_model(db_instance, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, software_component, db_instance, physical_machine, cpu],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(software_component, relations.Has(), db_instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def virtual_machine_host_history(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['virtual_machine_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(
        **data_by_field['host_computer_name'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    # TODO: evaluate during testing if this is the right approach
    host_managing_software = infrastructure.SoftwareComponent(
        _reliability=0,
    )
    base_loaders.store_transformed_model(host_managing_software, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        _reliability=0,
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        host_managing_software,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_managing_software,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def load_all_users(merged_data, data_by_field, raw_data_model, db_handler=db):
    individual = tangible.Individual(
        **data_by_field['full_name'],
        **data_by_field['location'],
    )
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_record(individual, data_by_field['organisation'], raw_data_model, db_handler)


def load_all_devices(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['device_computer'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_record(machine, data_by_field['organisation'], raw_data_model, db_handler)


def load_applications_per_user(merged_data, data_by_field, raw_data_model, db_handler=db):
    name_data = data_by_field['name']
    individual = tangible.Individual(
        first_name=name_data.get('first_name'),
        last_name=name_data.get('last_name'),
    )
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    generic_user = infrastructure.GenericUser(
        name=name_data.get('username'),
        **data_by_field['email_address'],
        **data_by_field['user_type'],
    )
    base_loaders.store_transformed_model(generic_user, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        individual,
        relations.Uses(),
        generic_user,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [individual, generic_user],
        data_by_field['organisation'],
        raw_data_model,
        db_handler,
    )
