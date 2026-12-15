# %%
from zae_data_models import infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from shared import raw_paths
from transformations import base_loaders


def fnms_installation(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['inventory_device_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)
    base_loaders.store_software_and_related(
        data_by_field['application_name'],
        None,
        raw_data_model,
        machine,
        db_handler=db_handler,
    )


def fnms_dummy_loader(merged_data, data_by_field, raw_data_model, db_handler=db):
    """Placeholder for checking if the fnms device type is an expected value.

    If not additional transformations need to be added.

    """


def fnms_inventory_device_computer(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['inventory_device_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **{
            **data_by_field['operating_system'],
            **data_by_field['last_inventory_date'],
        },
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['model'],
        **data_by_field['number_of_sockets'],
        **data_by_field['processors'],
        **data_by_field['last_inventory_date'],
        serial_number=merged_data['serial_number']
        if raw_data_model.processor_type is not None and 'serial_number' in merged_data
        else None,
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['processor_type'],
        **data_by_field['cores_number'],
        **data_by_field['clock_speed_mhz'],
        **data_by_field['threads_number'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    if raw_data_model.processor_type is not None and 'PowerPC' in raw_data_model.processor_type:
        lpar_configuration = infrastructure.LparConfiguration(
            partition_number=merged_data['partition_number']['partition_number']
            if 'partition_number' in merged_data and 'partition_number' in merged_data['partition_number']
            else None,
        )
        base_loaders.store_transformed_model(lpar_configuration, raw_data_model, db_handler=db_handler)

        physical_configuration = infrastructure.PhysicalConfiguration(
            _reliability=0,
        )
        base_loaders.store_transformed_model(physical_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            physical_machine,
            relations.Has(),
            physical_configuration,
            db_handler=db_handler,
        )

        base_loaders.save_relation_if_models_exist(
            lpar_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )

    base_loaders.tag_transformed_records(
        [machine, operating_system],
        data_by_field['corporate_structure'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)

    if operating_system.name and operating_system.name == 'esxi':
        virtual_configuration = infrastructure.VirtualConfiguration()
        base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            operating_system,
            relations.Has(),
            virtual_configuration,
            db_handler=db_handler,
        )


def fnms_inventory_device_computer_lpar_physical_machine(merged_data, data_by_field, raw_data_model, db_handler=db):
    physical_machine = tangible.PhysicalMachine(
        **data_by_field['inventory_device_name'],
        **data_by_field['model'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['processor_type'],
        **data_by_field['cores_number'],
        **data_by_field['clock_speed_mhz'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [physical_machine, cpu],
        data_by_field['corporate_structure'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def fnms_inventory_device_virtual_machine(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['inventory_device_name'],
        **data_by_field['threads_number'],
        **data_by_field.get('serial_number', {}),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **{
            **data_by_field['operating_system'],
            **data_by_field['last_inventory_date'],
        },
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    if 'corporate_structure' in data_by_field:
        base_loaders.tag_transformed_records(
            [machine, operating_system],
            data_by_field['corporate_structure'],
            raw_data_model,
            db_handler,
        )
    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)

    if (raw_data_model.manufacturer is not None and raw_data_model.manufacturer.lower() == 'vmware, inc.') or (
        raw_data_model.vm_type is not None and raw_data_model.vm_type == 'VMware'
    ):
        virtual_configuration = infrastructure.VirtualConfiguration()
        base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

        vmware_configuration = infrastructure.VmwareVirtualConfiguration()
        base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

        tag_objects = [virtual_configuration, vmware_configuration]

        if raw_data_model.host is not None:
            host_machine = infrastructure.AbstractMachine(
                **data_by_field['host'],
            )
            base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

            host_os = infrastructure.SoftwareComponent(
                name='esxi',
                publisher='vmware',
                type=SoftwareComponentType.OPERATING_SYSTEM,
                _reliability=40,
            )
            base_loaders.store_transformed_model(host_os, raw_data_model, db_handler=db_handler)

            physical_machine = tangible.PhysicalMachine(
                _reliability=0,
            )
            base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                host_os,
                relations.IsOn(),
                host_machine,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                host_os,
                relations.Has(),
                virtual_configuration,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                host_machine,
                relations.IsOn(),
                physical_machine,
                db_handler=db_handler,
            )

            tag_objects.append(host_machine)
            tag_objects.append(host_os)
            tag_objects.append(physical_machine)

        if 'corporate_structure' in data_by_field:
            base_loaders.tag_transformed_records(
                tag_objects,
                data_by_field['corporate_structure'],
                raw_data_model,
                db_handler,
            )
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
    elif raw_data_model.location is not None and raw_data_model.location.lower() == 'microsoft azure':
        cloud_configuration = infrastructure.CloudConfiguration(provider='microsoft')
        base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)
        if 'corporate_structure' in data_by_field:
            base_loaders.tag_transformed_record(
                cloud_configuration,
                data_by_field['corporate_structure'],
                raw_data_model,
                db_handler,
            )
        base_loaders.save_relation_if_models_exist(
            cloud_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )
    elif raw_data_model.vm_type is not None and raw_data_model.vm_type == 'Hyper-V':
        virtual_configuration = infrastructure.VirtualConfiguration()
        base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

        hyperv_configuration = infrastructure.HypervConfiguration()
        base_loaders.store_transformed_model(hyperv_configuration, raw_data_model, db_handler=db_handler)

        tag_objects = [virtual_configuration, hyperv_configuration]

        if raw_data_model.host is not None:
            host_machine = infrastructure.AbstractMachine(
                **data_by_field['host'],
            )
            base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

            host_os = infrastructure.SoftwareComponent(
                name='hyper-v',
                publisher='microsoft',
                type=SoftwareComponentType.OTHER,
                _reliability=40,
            )
            base_loaders.store_transformed_model(host_os, raw_data_model, db_handler=db_handler)

            physical_machine = tangible.PhysicalMachine(
                _reliability=0,
            )
            base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                host_os,
                relations.IsOn(),
                host_machine,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                host_os,
                relations.Has(),
                virtual_configuration,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                host_machine,
                relations.IsOn(),
                physical_machine,
                db_handler=db_handler,
            )

            tag_objects.append(host_machine)
            tag_objects.append(host_os)
            tag_objects.append(physical_machine)

        if 'corporate_structure' in data_by_field:
            base_loaders.tag_transformed_records(
                tag_objects,
                data_by_field['corporate_structure'],
                raw_data_model,
                db_handler,
            )
        base_loaders.save_relation_if_models_exist(
            virtual_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            hyperv_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            hyperv_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )
    else:
        # The machines in this category very likely can not be linked to a virtualisation technology
        # as such a low reliability virtual configuration is created to at least indicate it's virtual
        virtual_configuration = infrastructure.VirtualConfiguration(_reliability=20)
        base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

        tag_objects = [virtual_configuration]

        if raw_data_model.host is not None:
            host_machine = infrastructure.AbstractMachine(
                **data_by_field['host'],
            )
            base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

            host_os = infrastructure.SoftwareComponent(
                _reliability=0,
                type=SoftwareComponentType.OPERATING_SYSTEM,
            )
            base_loaders.store_transformed_model(host_os, raw_data_model, db_handler=db_handler)

            physical_machine = tangible.PhysicalMachine(
                _reliability=0,
            )
            base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                host_os,
                relations.IsOn(),
                host_machine,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                host_os,
                relations.Has(),
                virtual_configuration,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                host_machine,
                relations.IsOn(),
                physical_machine,
                db_handler=db_handler,
            )

            tag_objects.append(host_machine)
            tag_objects.append(host_os)
            tag_objects.append(physical_machine)

        if 'corporate_structure' in data_by_field:
            base_loaders.tag_transformed_records(
                tag_objects,
                data_by_field['corporate_structure'],
                raw_data_model,
                db_handler,
            )

        base_loaders.save_relation_if_models_exist(
            virtual_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )


def fnms_inventory_device_cloud_machine(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['inventory_device_name'],
        **data_by_field['threads_number'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **{
            **data_by_field['operating_system'],
            **data_by_field['last_inventory_date'],
        },
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system],
        data_by_field['corporate_structure'],
        raw_data_model,
        db_handler,
    )
    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)

    if data_by_field['model']:
        if raw_data_model.location is not None:
            if raw_data_model.location.lower() == 'microsoft azure':
                cloud_configuration = infrastructure.CloudConfiguration(provider='microsoft')
                base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

                base_loaders.tag_transformed_record(
                    cloud_configuration,
                    data_by_field['corporate_structure'],
                    raw_data_model,
                    db_handler,
                )
                base_loaders.save_relation_if_models_exist(
                    cloud_configuration,
                    relations.RefersTo(),
                    machine,
                    db_handler=db_handler,
                )
            else:
                if 'number_of_logical_processors' in data_by_field['model']:
                    data_by_field['model'].pop('number_of_logical_processors', None)
                cloud_configuration = infrastructure.CloudConfiguration(**data_by_field['model'])
                base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

                base_loaders.tag_transformed_record(
                    cloud_configuration,
                    data_by_field['corporate_structure'],
                    raw_data_model,
                    db_handler,
                )
                base_loaders.save_relation_if_models_exist(
                    cloud_configuration,
                    relations.RefersTo(),
                    machine,
                    db_handler=db_handler,
                )
        else:
            if 'number_of_logical_processors' in data_by_field['model']:
                data_by_field['model'].pop('number_of_logical_processors', None)
            cloud_configuration = infrastructure.CloudConfiguration(**data_by_field['model'])
            base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

            base_loaders.tag_transformed_record(
                cloud_configuration,
                data_by_field['corporate_structure'],
                raw_data_model,
                db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                cloud_configuration,
                relations.RefersTo(),
                machine,
                db_handler=db_handler,
            )


def fnms_inventory_device_virtual_machine_type_whilst_physical_information(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    machine = infrastructure.AbstractMachine(**data_by_field['inventory_device_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **{
            **data_by_field['operating_system'],
            **data_by_field['last_inventory_date'],
        },
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    if 'name' in data_by_field['operating_system'] and data_by_field['operating_system']['name'] == 'aix':
        lpar_configuration = infrastructure.LparConfiguration(
            partition_name=data_by_field['inventory_device_name'].get('name', None),
            partition_number=merged_data['partition_number']['partition_number']
            if 'partition_number' in merged_data and 'partition_number' in merged_data['partition_number']
            else None,
        )
        base_loaders.store_transformed_model(lpar_configuration, raw_data_model, db_handler=db_handler)

        physical_configuration = infrastructure.PhysicalConfiguration(
            _reliability=0,
        )
        base_loaders.store_transformed_model(physical_configuration, raw_data_model, db_handler=db_handler)

        physical_machine = tangible.PhysicalMachine(
            **data_by_field['model'],
            **data_by_field['last_inventory_date'],
            serial_number=merged_data['serial_number']['serial_number']
            if raw_data_model.processor_type is not None
            and 'PowerPC' in raw_data_model.processor_type
            and 'serial_number' in merged_data
            else None,
        )
        base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

        cpu = tangible.Cpu(
            **data_by_field['processor_type'],
            **data_by_field['clock_speed_mhz'],
            **data_by_field['last_inventory_date'],
        )
        base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            physical_machine,
            relations.Has(),
            physical_configuration,
            db_handler=db_handler,
        )

        base_loaders.tag_transformed_record(
            lpar_configuration,
            data_by_field['corporate_structure'],
            raw_data_model,
            db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            lpar_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )
    elif (
        'name' in data_by_field['operating_system']
        and data_by_field['operating_system']['name'] == 'sunos'
        and raw_data_model.vm_type == 'Zone'
    ):
        zone_configuration = infrastructure.ZoneConfiguration(
            zone_name=data_by_field['vm_name']['vm_name'],
        )
        base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.tag_transformed_record(
            zone_configuration,
            data_by_field['corporate_structure'],
            raw_data_model,
            db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            zone_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )

        physical_machine = tangible.PhysicalMachine(
            **data_by_field['model'],
            **data_by_field['last_inventory_date'],
            **data_by_field['processors'],
            **data_by_field['number_of_sockets'],
        )
        base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

        cpu = tangible.Cpu(
            **data_by_field['cores_number'],
            **data_by_field['threads_number'],
            **data_by_field['processor_type'],
            **data_by_field['clock_speed_mhz'],
            **data_by_field['last_inventory_date'],
        )
        base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)
    else:
        physical_machine = tangible.PhysicalMachine(
            **data_by_field['model'],
            **data_by_field['last_inventory_date'],
            **data_by_field['processors'],
            **data_by_field['number_of_sockets'],
        )
        base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

        cpu = tangible.Cpu(
            **data_by_field['cores_number'],
            **data_by_field['threads_number'],
            **data_by_field['processor_type'],
            **data_by_field['clock_speed_mhz'],
            **data_by_field['last_inventory_date'],
        )
        base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, physical_machine, cpu],
        data_by_field['corporate_structure'],
        raw_data_model,
        db_handler,
    )

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def fnms_inventory_device_virtual_machine_type_solaris_zone(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['inventory_device_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **{
            **data_by_field['operating_system'],
            **data_by_field['last_inventory_date'],
        },
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        zone_name=data_by_field['vm_name'].get('name', None),
        _reliability=35,
    )
    base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(zone_configuration, relations.RefersTo(), machine, db_handler=db_handler)

    if 'name' in data_by_field['vm_name'] and data_by_field['vm_name']['name'] == 'global':
        base_loaders.save_relation_if_models_exist(
            operating_system,
            relations.Manages(),
            zone_configuration,
            db_handler=db_handler,
        )

    base_loaders.tag_transformed_records(
        [machine, operating_system, zone_configuration],
        data_by_field['corporate_structure'],
        raw_data_model,
        db_handler,
    )


def fnms_inventory_device_type_none_vmware_virtual(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['inventory_device_name'],
        **data_by_field['threads_number'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **{
            **data_by_field['operating_system'],
            **data_by_field['last_inventory_date'],
        },
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, virtual_configuration, vmware_configuration],
        data_by_field['corporate_structure'],
        raw_data_model,
        db_handler,
    )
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


def fnms_inventory_device_type_none_virtual_cloud(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['inventory_device_name'],
        **data_by_field['threads_number'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **{
            **data_by_field['operating_system'],
            **data_by_field['last_inventory_date'],
        },
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(_reliability=0)
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, virtual_configuration],
        data_by_field['corporate_structure'],
        raw_data_model,
        db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )

    if raw_data_model.manufacturer is not None and raw_data_model.manufacturer.lower() in ['vmware, inc.', 'vmware']:
        if raw_data_model.host is not None:
            host_abstract_machine = infrastructure.AbstractMachine(
                **data_by_field['host'],
            )
            base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

            esxi_software_component = infrastructure.SoftwareComponent(
                name='esxi',
                publisher='vmware',
                type=SoftwareComponentType.OPERATING_SYSTEM,
            )
            base_loaders.store_transformed_model(esxi_software_component, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                esxi_software_component,
                relations.IsOn(),
                host_abstract_machine,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                esxi_software_component,
                relations.Has(),
                virtual_configuration,
                db_handler=db_handler,
            )

        vmware_configuration = infrastructure.VmwareVirtualConfiguration()
        base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            vmware_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )


def fnms_inventory_device_type_none_cloud(merged_data, data_by_field, raw_data_model, db_handler=db):
    number_of_logical_processors = data_by_field['model'].pop('number_of_logical_processors', None)

    machine = infrastructure.AbstractMachine(
        **data_by_field['inventory_device_name'],
        number_of_logical_processors=number_of_logical_processors,
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **{
            **data_by_field['operating_system'],
            **data_by_field['last_inventory_date'],
        },
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)

    cloud_configuration = infrastructure.CloudConfiguration(**data_by_field['model'])
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, cloud_configuration],
        data_by_field['corporate_structure'],
        raw_data_model,
        db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def fnms_inventory_device_type_none_cloud_esxi(merged_data, data_by_field, raw_data_model, db_handler=db):
    number_of_logical_processors = data_by_field['model'].pop('number_of_logical_processors', None)

    machine = infrastructure.AbstractMachine(
        **data_by_field['inventory_device_name'],
        number_of_logical_processors=number_of_logical_processors,
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(**data_by_field['operating_system'])
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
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
        operating_system,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )

    cloud_configuration = infrastructure.CloudConfiguration(
        **data_by_field['model'],
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system, cloud_configuration],
        data_by_field['corporate_structure'],
        raw_data_model,
        db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def fnms_inventory_device_type_remote_device(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['inventory_device_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    models_to_tag = [machine]

    if data_by_field['operating_system']:
        operating_system = infrastructure.SoftwareComponent(**data_by_field['operating_system'])
        base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)

        models_to_tag.append(operating_system)

    base_loaders.tag_transformed_records(
        models_to_tag,
        data_by_field['corporate_structure'],
        raw_data_model,
        db_handler,
    )


def fnms_inventory_device_computer_type_none_unknown_hardware(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    machine = infrastructure.AbstractMachine(
        **data_by_field['inventory_device_name'],
        **data_by_field['threads_number'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **{
            **data_by_field['operating_system'],
            **data_by_field['last_inventory_date'],
        },
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system],
        data_by_field['corporate_structure'],
        raw_data_model,
        db_handler,
    )
    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)


def fnms_cloud_service_provider(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['device_name'],
        number_of_logical_processors=merged_data.get('number_of_logical_processors'),
        _reliability=60,
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    data_by_field['instance_type'].pop('number_of_logical_processors', None)

    cloud_configuration = infrastructure.CloudConfiguration(
        **data_by_field['instance_type'],
        **data_by_field['cloud_service_provider'],
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def fnms_inventory_device_computer_manufacturer_none(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['inventory_device_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **{
            **data_by_field['operating_system'],
            **data_by_field['last_inventory_date'],
        },
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['model'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['cores_number'],
        **data_by_field['threads_number'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [machine, operating_system],
        data_by_field['corporate_structure'],
        raw_data_model,
        db_handler,
    )
    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def fnms_oracle_java_worksheet(merged_data, data_by_field, raw_data_model, db_handler=db):
    # Will create the abstract machine using the virtual_device_name, otherwise the physical_machine_name
    if not data_by_field['virtual_machine_name']:
        machine = infrastructure.AbstractMachine(**data_by_field['physical_machine_name'])
    else:
        machine = infrastructure.AbstractMachine(**data_by_field['virtual_machine_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    # Will create the java software component from the installation_path transformer if a version was transformed
    if data_by_field['version']:
        software_component = infrastructure.SoftwareComponent(
            publisher=merged_data['publisher'],
            **merged_data['software_component'],
            **merged_data['version'],
            type=SoftwareComponentType.MIDDLEWARE,
        )
        base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)

    # Will check if any commercial features are enabled, if so, it will create a software component for it
    commercial_features = ['mission_control', 'amc_agent', 'unlock_commercial_features', 'usagetracker']
    for commercial_feature in commercial_features:
        if data_by_field[commercial_feature]:
            software_component = infrastructure.SoftwareComponent(
                publisher=merged_data['publisher'],
                **data_by_field[commercial_feature],
                type=SoftwareComponentType.MIDDLEWARE,
            )
            base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)
            base_loaders.save_relation_if_models_exist(
                software_component,
                relations.IsOn(),
                machine,
                db_handler=db_handler,
            )


def fnms_virtual_devices_and_clusters_host(merged_data, data_by_field, raw_data_model, db_handler=db):
    contains_path = raw_paths.FnmsVirtualDevicesAndClusters.to_contained_two_levels
    lpar_information = db.get_related(
        raw_data_model,
        contains_path,
        vm_type__in=('LPAR', 'WPAR'),
        type='Virtual machine',
    )
    if lpar_information:
        store_lpar_host(merged_data, data_by_field, raw_data_model)
    else:
        contains_path = raw_paths.FnmsVirtualDevicesAndClusters.to_contained_one_level
        lpar_information = db.get_related(
            raw_data_model,
            contains_path,
            vm_type__in=('LPAR', 'WPAR'),
            type='Virtual machine',
        )
        if lpar_information:
            store_lpar_host(merged_data, data_by_field, raw_data_model)
        else:
            machine = infrastructure.AbstractMachine(
                **data_by_field['name'],
            )
            base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

            operating_system = infrastructure.SoftwareComponent(
                **data_by_field['operating_system'],
                **data_by_field['last_inventory_date'],
            )
            base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

            physical_machine = tangible.PhysicalMachine(
                **data_by_field['model'],
                **data_by_field['sockets'],
                **data_by_field['processors'],
                **data_by_field['serial_number'],
                **data_by_field['last_inventory_date'],
            )
            base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

            cpu = tangible.Cpu(
                **data_by_field['processor_type'],
                **data_by_field['clock_speed'],
                **data_by_field['cores'],
                **data_by_field['threads'],
                **data_by_field['last_inventory_date'],
            )
            base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                operating_system,
                relations.IsOn(),
                machine,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                machine,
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


def store_lpar_host(merged_data, data_by_field, raw_data_model, db_handler=db):
    physical_machine = tangible.PhysicalMachine(
        **data_by_field['model'],
        serial_number=data_by_field['name'].get('name', None),
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['processor_type'],
        **data_by_field['clock_speed'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def fnms_virtual_devices_and_clusters_vmware_virtual(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
        **data_by_field['vm_name'],
        **data_by_field['threads'],
        **data_by_field['serial_number'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system_reliability = data_by_field['operating_system'].pop('_reliability', None)
    last_inventory_date_reliability = data_by_field['last_inventory_date'].pop('_reliability')
    reliabilities = [operating_system_reliability, last_inventory_date_reliability]
    min_reliability = min(reliability for reliability in reliabilities if reliability is not None)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['last_inventory_date'],
        _reliability=min_reliability,
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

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


def fnms_virtual_devices_and_clusters_amazon_cloud(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
        number_of_logical_processors=merged_data.get('number_of_logical_processors', None),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    data_by_field['model'].pop('number_of_logical_processors', None)
    cloud_configuration = infrastructure.CloudConfiguration(
        **data_by_field['model'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def fnms_virtual_devices_and_clusters_lpar(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    if 'serial_number' in data_by_field['serial_number']:
        physical_machine = tangible.PhysicalMachine(
            **data_by_field['model'],
            **data_by_field['serial_number']['serial_number'],
            **data_by_field['last_inventory_date'],
        )
        lpar_configuration = infrastructure.LparConfiguration(
            **data_by_field['vm_name'],
            **data_by_field['serial_number']['partition_number'],
            **data_by_field['last_inventory_date'],
        )
    else:
        physical_machine = tangible.PhysicalMachine(
            **data_by_field['model'],
            **data_by_field['last_inventory_date'],
        )
        lpar_configuration = infrastructure.LparConfiguration(
            **data_by_field['vm_name'],
            **data_by_field['last_inventory_date'],
        )
    base_loaders.store_transformed_model(lpar_configuration, raw_data_model, db_handler=db_handler)
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['processor_type'],
        **data_by_field['clock_speed'],
        **data_by_field['threads'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    physical_configuration = infrastructure.PhysicalConfiguration(
        **data_by_field['cores'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(physical_configuration, raw_data_model, db_handler=db_handler)

    if 'pool_name' in data_by_field['_id']['pool']:
        data_by_field['_id']['pool'].pop('pool_name')

    cpu_pool_configuration = infrastructure.CpuPoolConfiguration(
        **data_by_field['_id']['pool'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(cpu_pool_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        lpar_configuration,
        relations.PointsTo(),
        cpu_pool_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        cpu_pool_configuration,
        relations.RefersTo(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        physical_machine,
        relations.Has(),
        physical_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(lpar_configuration, relations.RefersTo(), machine, db_handler=db_handler)


def fnms_virtual_devices_and_clusters_solaris_zones(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    if data_by_field['vm_name'] is None:
        zone_configuration = infrastructure.ZoneConfiguration(
            zone_name=data_by_field['name']['name'],
            **data_by_field['last_inventory_date'],
        )
        base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)
    else:
        zone_configuration = infrastructure.ZoneConfiguration(
            **data_by_field['vm_name'],
            **data_by_field['last_inventory_date'],
        )
        base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    if 'id' in data_by_field['_id']['pool']:
        data_by_field['_id']['pool'].pop('id')

    zone_pool_configuration = infrastructure.ZonePoolConfiguration(
        **data_by_field['_id']['pool'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(zone_pool_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(zone_configuration, relations.RefersTo(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        zone_configuration,
        relations.PointsTo(),
        zone_pool_configuration,
        db_handler=db_handler,
    )

    if data_by_field['vm_name']['zone_name'] == 'global':
        physical_machine = tangible.PhysicalMachine(
            **data_by_field['model'],
            **data_by_field['last_inventory_date'],
        )
        base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

        cpu = tangible.Cpu(
            **data_by_field['processor_type'],
            **data_by_field['clock_speed'],
            **data_by_field['last_inventory_date'],
        )
        base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            operating_system,
            relations.Manages(),
            zone_configuration,
            db_handler=db_handler,
        )


def fnms_virtual_devices_and_clusters_unknown(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
        **data_by_field['threads'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def fnms_virtual_devices_and_clusters_npar(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
        **data_by_field['partial_number_of_processors'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    npar_configuration = infrastructure.NparConfiguration(
        partition_name=data_by_field['name']['name'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(npar_configuration, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(_reliability=0)
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(npar_configuration, relations.RefersTo(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)


def fnms_virtual_devices_and_clusters_vpar(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
        **data_by_field['partial_number_of_processors'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    vpar_configuration = infrastructure.VparConfiguration(
        partition_name=data_by_field['name']['name'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(vpar_configuration, raw_data_model, db_handler=db_handler)

    management_software = infrastructure.SoftwareComponent(
        type=SoftwareComponentType.OTHER,
        name='vpar application software',
    )
    base_loaders.store_transformed_model(management_software, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(
        **data_by_field['_id']['host'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(vpar_configuration, relations.RefersTo(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        management_software,
        relations.Manages(),
        vpar_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        management_software,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )


def fnms_virtual_devices_and_clusters_wpar(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    if 'serial_number' in data_by_field['serial_number']:
        physical_machine = tangible.PhysicalMachine(
            **data_by_field['model'],
            **data_by_field['serial_number']['serial_number'],
            **data_by_field['last_inventory_date'],
        )
        wpar_configuration = infrastructure.WparConfiguration(
            **data_by_field['vm_name'],
            **data_by_field['serial_number']['partition_number'],
            **data_by_field['last_inventory_date'],
        )
    else:
        physical_machine = tangible.PhysicalMachine(
            **data_by_field['model'],
            **data_by_field['last_inventory_date'],
        )
        wpar_configuration = infrastructure.WparConfiguration(
            **data_by_field['vm_name'],
            **data_by_field['last_inventory_date'],
        )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)
    base_loaders.store_transformed_model(wpar_configuration, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['processor_type'],
        **data_by_field['clock_speed'],
        **data_by_field['threads'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    physical_configuration = infrastructure.PhysicalConfiguration(
        **data_by_field['cores'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(physical_configuration, raw_data_model, db_handler=db_handler)

    if 'pool_name' in data_by_field['_id']['pool']:
        data_by_field['_id']['pool'].pop('pool_name')

    cpu_pool_configuration = infrastructure.CpuPoolConfiguration(
        **data_by_field['_id']['pool'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(cpu_pool_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        wpar_configuration,
        relations.PointsTo(),
        cpu_pool_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        cpu_pool_configuration,
        relations.RefersTo(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        physical_machine,
        relations.Has(),
        physical_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(wpar_configuration, relations.RefersTo(), machine, db_handler=db_handler)


def fnms_virtual_devices_and_clusters_hyperv(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
        **data_by_field['partial_number_of_processors'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        **data_by_field['_id']['cluster'],
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    hyperv_configuration = infrastructure.HypervConfiguration()
    base_loaders.store_transformed_model(hyperv_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyperv_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyperv_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )


def fnms_virtual_devices_and_clusters_hyperv_azure(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
        **data_by_field['threads'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    cloud_configuration = infrastructure.CloudConfiguration(
        provider='microsoft',
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def fnms_virtual_devices_and_clusters_linux_kvm(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
        **data_by_field['threads'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    kvm_configuration = infrastructure.KvmConfiguration()
    base_loaders.store_transformed_model(kvm_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        kvm_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )


def fnms_virtual_devices_and_clusters_ovm(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
        **data_by_field['vm_name'],
        **data_by_field['cores'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        **data_by_field['_id']['cluster'],
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    ovm_configuration = infrastructure.OvmConfiguration(
        **data_by_field['cpu_affinity'],
        **data_by_field['last_inventory_date'],
    )
    base_loaders.store_transformed_model(ovm_configuration, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        name='oracle vm manager',
        publisher='oracle',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(
        **data_by_field['_id']['host'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ovm_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )


def store_db_feature_and_link_to_database(database, options_and_packs, raw_data_model, db_handler=db):
    for option in options_and_packs['options'].values():
        if option:
            db_feature = infrastructure.DbFeature(**option)
            base_loaders.store_transformed_model(db_feature, raw_data_model, db_handler=db_handler)
            base_loaders.save_relation_if_models_exist(
                db_feature,
                relations.BelongsTo(),
                database,
                db_handler=db_handler,
            )

    for pack in options_and_packs['packs'].values():
        if pack:
            db_feature = infrastructure.DbFeature(**pack)
            base_loaders.store_transformed_model(db_feature, raw_data_model, db_handler=db_handler)
            base_loaders.save_relation_if_models_exist(
                db_feature,
                relations.BelongsTo(),
                database,
                db_handler=db_handler,
            )


def store_database_information_osw(raw_data_model, machine, data_by_field, db_handler=db):
    database_software = infrastructure.SoftwareComponent(
        **data_by_field['product_edition'],
        **data_by_field['product_version'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(database_software, raw_data_model, db_handler=db_handler)

    db_instance = infrastructure.DbInstance(
        **data_by_field['db_instance_name']['db_instance'],
    )
    base_loaders.store_transformed_model(db_instance, raw_data_model, db_handler=db_handler)

    database = infrastructure.Database(
        db_unique_name=data_by_field['db_instance_name']['db_instance']['name'],
    )
    base_loaders.store_transformed_model(database, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(database_software, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(database_software, relations.Has(), db_instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(database, relations.IsConnected(), db_instance, db_handler=db_handler)

    if data_by_field['db_instance_name']['database']:
        contained_database = infrastructure.Database(
            **data_by_field['db_instance_name']['database'],
        )
        base_loaders.store_transformed_model(contained_database, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            database,
            relations.Contains(),
            contained_database,
            db_handler=db_handler,
        )

        store_db_feature_and_link_to_database(
            contained_database,
            data_by_field['options_and_mgmt_packs_in_use'],
            raw_data_model,
        )

        if data_by_field['db_instance_name']['pluggables']:
            for pdb_normalization in data_by_field['db_instance_name']['pluggables'].values():
                pdb = infrastructure.Database(
                    **pdb_normalization,
                )
                base_loaders.store_transformed_model(pdb, raw_data_model, db_handler=db_handler)

                base_loaders.save_relation_if_models_exist(database, relations.Contains(), pdb, db_handler=db_handler)
    else:
        store_db_feature_and_link_to_database(database, data_by_field['options_and_mgmt_packs_in_use'], raw_data_model)

    return database


def fnms_oracle_server_worksheet_physical(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['physical_server_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['server_model'],
        **data_by_field['total_number_of_processors_or_sockets'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['processor_model'],
        **data_by_field['processor_speed_mhz'],
        **data_by_field['cores_per_processor'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)

    database = store_database_information_osw(raw_data_model, machine, data_by_field)

    base_loaders.tag_transformed_records(
        [machine, database],
        data_by_field['environment_usage'],
        raw_data_model,
        db_handler,
    )


def fnms_oracle_server_worksheet_physical_unknown_hardware(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['physical_server_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    database = store_database_information_osw(raw_data_model, machine, data_by_field)

    base_loaders.tag_transformed_records(
        [machine, database],
        data_by_field['environment_usage'],
        raw_data_model,
        db_handler,
    )


def fnms_oracle_server_worksheet_aws_ec2(merged_data, data_by_field, raw_data_model, db_handler=db):
    number_of_logical_processors = data_by_field['server_model'].pop('number_of_logical_processors', None)

    machine = infrastructure.AbstractMachine(
        **data_by_field['virtual_server_name'],
        number_of_logical_processors=number_of_logical_processors,
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    cloud_configuration = infrastructure.CloudConfiguration(
        provider='amazon',
        **data_by_field['server_model'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )

    database = store_database_information_osw(raw_data_model, machine, data_by_field)

    base_loaders.tag_transformed_records(
        [machine, database],
        data_by_field['environment_usage'],
        raw_data_model,
        db_handler,
    )


def fnms_oracle_server_worksheet_hyper_v(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['virtual_server_name'],
        **data_by_field['physical_cores'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    hyper_v_configuration = infrastructure.HypervConfiguration()
    base_loaders.store_transformed_model(hyper_v_configuration, raw_data_model, db_handler=db_handler)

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

    if data_by_field['physical_server_name']['name']:
        host_machine = infrastructure.AbstractMachine(
            **data_by_field['physical_server_name'],
        )
        base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

        hyper_v_software = infrastructure.SoftwareComponent(
            name='hyper-v',
            publisher='microsoft',
            type=SoftwareComponentType.OTHER,
            _reliability=40,
        )
        base_loaders.store_transformed_model(hyper_v_software, raw_data_model, db_handler=db_handler)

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

    database = store_database_information_osw(raw_data_model, machine, data_by_field)

    base_loaders.tag_transformed_records(
        [machine, database],
        data_by_field['environment_usage'],
        raw_data_model,
        db_handler,
    )


def fnms_oracle_server_worksheet_lpar(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['virtual_server_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    lpar_configuration = infrastructure.LparConfiguration(
        partition_name=data_by_field['virtual_server_name']['name'],
    )
    base_loaders.store_transformed_model(lpar_configuration, raw_data_model, db_handler=db_handler)

    physical_configuration = infrastructure.PhysicalConfiguration(
        **data_by_field['physical_cores'],
    )
    base_loaders.store_transformed_model(physical_configuration, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['physical_server_name'],
        **data_by_field['server_model'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['processor_model'],
        **data_by_field['processor_speed_mhz'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(lpar_configuration, relations.RefersTo(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        physical_machine,
        relations.Has(),
        physical_configuration,
        db_handler=db_handler,
    )

    database = store_database_information_osw(raw_data_model, machine, data_by_field)

    base_loaders.tag_transformed_records(
        [machine, database],
        data_by_field['environment_usage'],
        raw_data_model,
        db_handler,
    )


def fnms_oracle_server_worksheet_solaris_zone(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['virtual_server_name'],
        **data_by_field['physical_cores'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        zone_name=data_by_field['virtual_server_name']['name'],
    )
    base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(zone_configuration, relations.RefersTo(), machine, db_handler=db_handler)

    database = store_database_information_osw(raw_data_model, machine, data_by_field)

    base_loaders.tag_transformed_records(
        [machine, database],
        data_by_field['environment_usage'],
        raw_data_model,
        db_handler,
    )


def fnms_oracle_server_worksheet_vmware(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['virtual_server_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system_reliability = data_by_field['operating_system'].pop('_reliability', None)
    software_installation_date_reliability = data_by_field['software_installation_date'].pop('_reliability')
    reliabilities = [operating_system_reliability, software_installation_date_reliability]
    min_reliability = min(reliability for reliability in reliabilities if reliability is not None)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['software_installation_date'],
        _reliability=min_reliability,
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
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )

    if data_by_field['physical_server_name']['name']:
        host_machine = infrastructure.AbstractMachine(
            **data_by_field['physical_server_name'],
        )
        base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

        vmware_software = infrastructure.SoftwareComponent(
            name='esxi',
            publisher='vmware',
            type=SoftwareComponentType.OPERATING_SYSTEM,
            _reliability=40,
        )
        base_loaders.store_transformed_model(vmware_software, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            vmware_software,
            relations.IsOn(),
            host_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            vmware_software,
            relations.Has(),
            virtual_configuration,
            db_handler=db_handler,
        )

    database = store_database_information_osw(raw_data_model, machine, data_by_field)

    base_loaders.tag_transformed_records(
        [machine, database],
        data_by_field['environment_usage'],
        raw_data_model,
        db_handler,
    )


def fnms_oracle_server_worksheet_linux_kvm(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['virtual_server_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )

    if data_by_field['physical_server_name']['name']:
        host_machine = infrastructure.AbstractMachine(
            **data_by_field['physical_server_name'],
        )
        base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

        linux_kvm_software = infrastructure.SoftwareComponent(
            name='kernel-based virtual machine',
            publisher='red hat',
            type=SoftwareComponentType.OTHER,
            _reliability=40,
        )
        base_loaders.store_transformed_model(linux_kvm_software, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            linux_kvm_software,
            relations.IsOn(),
            host_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            linux_kvm_software,
            relations.Manages(),
            virtual_configuration,
            db_handler=db_handler,
        )

    database = store_database_information_osw(raw_data_model, machine, data_by_field)

    base_loaders.tag_transformed_records(
        [machine, database],
        data_by_field['environment_usage'],
        raw_data_model,
        db_handler,
    )


def fnms_oracle_server_worksheet_virtualization_unknown(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['virtual_server_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        **data_by_field['software_installation_date'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )

    database = store_database_information_osw(raw_data_model, machine, data_by_field)

    base_loaders.tag_transformed_records(
        [machine, database],
        data_by_field['environment_usage'],
        raw_data_model,
        db_handler,
    )
