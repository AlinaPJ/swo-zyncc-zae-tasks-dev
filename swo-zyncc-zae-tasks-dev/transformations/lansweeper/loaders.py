# %%
from zae_data_models import infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from transformations import base_loaders


def store_physical_all_sql_servers(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        **data_by_field['computer'],
        **data_by_field['is_running'],
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        **data_by_field['sql_version'],
        **data_by_field['last_active_scan'],
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['number_of_processors'],
        **data_by_field['last_active_scan'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['computer_processor_type'],
        **data_by_field['number_of_cores'],
        **data_by_field['logical_processors'],
        **data_by_field['last_active_scan'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    database_instance = infrastructure.DbInstance(
        **data_by_field['instance_name'],
        **data_by_field['last_active_scan'],
    )
    base_loaders.store_transformed_model(database_instance, raw_data_model, db_handler=db_handler)

    # TODO: when automation will be used to determine difference between active-active and active-passive, revise this logic.
    if merged_data['is_clustered']:
        database = infrastructure.Database(
            **data_by_field['cluster_name'],
            **data_by_field['last_active_scan'],
        )
        base_loaders.store_transformed_model(database, raw_data_model, db_handler=db_handler)

        db_feature = infrastructure.DbFeature(
            name='sql server clustering',
        )
        base_loaders.store_transformed_model(db_feature, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            db_feature,
            relations.BelongsTo(),
            database,
            db_handler=db_handler,
        )
    else:
        database = infrastructure.Database(
            **data_by_field['instance_name'],
            **data_by_field['last_active_scan'],
        )
        base_loaders.store_transformed_model(database, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        abstract_machine,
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
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.Has(),
        database_instance,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        database,
        relations.IsConnected(),
        database_instance,
        db_handler=db_handler,
    )


def store_virtual_all_sql_servers(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine_reliability = {}
    if raw_data_model.manufacturer and 'vmware' in raw_data_model.manufacturer:
        machine_reliability['_reliability'] = 49
    else:
        machine_reliability['_reliability'] = raw_data_model.__reliability__

    abstract_machine = infrastructure.AbstractMachine(
        **data_by_field['computer'],
        **data_by_field['logical_processors'],
        **data_by_field['is_running'],
        **machine_reliability,
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        **data_by_field['sql_version'],
        **data_by_field['last_active_scan'],
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    database_instance = infrastructure.DbInstance(
        **data_by_field['instance_name'],
        **data_by_field['last_active_scan'],
    )
    base_loaders.store_transformed_model(database_instance, raw_data_model, db_handler=db_handler)

    # TODO: when automation will be used to determine difference between active-active and active-passive, revise this logic.
    if merged_data['is_clustered']:
        database = infrastructure.Database(
            **data_by_field['cluster_name'],
            **data_by_field['last_active_scan'],
        )
        base_loaders.store_transformed_model(database, raw_data_model, db_handler=db_handler)

        db_feature = infrastructure.DbFeature(
            name='sql server clustering',
        )
        base_loaders.store_transformed_model(db_feature, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            db_feature,
            relations.BelongsTo(),
            database,
            db_handler=db_handler,
        )
    else:
        database = infrastructure.Database(
            **data_by_field['instance_name'],
            **data_by_field['last_active_scan'],
        )
        base_loaders.store_transformed_model(database, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        **data_by_field['last_active_scan'],
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    if raw_data_model.manufacturer and 'vmware' in raw_data_model.manufacturer.lower():
        vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
        base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            vmware_virtual_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )

    if raw_data_model.host_name:
        if raw_data_model.manufacturer and 'vmware' in raw_data_model.manufacturer.lower():
            host_software_component = infrastructure.SoftwareComponent(
                name='esxi',
                publisher='vmware',
                type=SoftwareComponentType.OPERATING_SYSTEM,
                _reliability=30,
            )

            base_loaders.save_relation_if_models_exist(
                vmware_virtual_configuration,
                relations.RefersTo(),
                abstract_machine,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                host_software_component,
                relations.Has(),
                vmware_virtual_configuration,
                db_handler=db_handler,
            )
        else:
            host_software_component = infrastructure.SoftwareComponent(
                **data_by_field['last_active_scan'],
            )
        base_loaders.store_transformed_model(host_software_component, raw_data_model, db_handler=db_handler)

        host_machine = infrastructure.AbstractMachine(
            **data_by_field['host_name'],
            **data_by_field['last_active_scan'],
        )
        base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

        physical_machine = tangible.PhysicalMachine(
            **data_by_field['host_number_of_processors'],
            **data_by_field['last_active_scan'],
        )
        base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

        cpu = tangible.Cpu(
            **data_by_field['computer_processor_type'],
            **data_by_field['cores_per_processor'],
            **data_by_field['host_number_of_threads'],
            **data_by_field['last_active_scan'],
        )
        base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            host_software_component,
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
        base_loaders.save_relation_if_models_exist(
            physical_machine,
            relations.Contains(),
            cpu,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_software_component,
            relations.Has(),
            virtual_configuration,
            db_handler=db_handler,
        )

    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.Has(),
        database_instance,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        database,
        relations.IsConnected(),
        database_instance,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )


def store_virtual_no_host_all_virtual_machines(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine_reliability = {}
    if raw_data_model.manufacturer and 'vmware' in raw_data_model.manufacturer.lower():
        machine_reliability['_reliability'] = 49
    else:
        machine_reliability['_reliability'] = raw_data_model.__reliability__

    abstract_machine = infrastructure.AbstractMachine(
        **data_by_field['asset_name'],
        **data_by_field['is_running'],
        **data_by_field['virtual_cores'],
        **machine_reliability,
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        _reliability=75,
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        **data_by_field['last_successful_scan'],
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )

    if raw_data_model.manufacturer and 'vmware' in raw_data_model.manufacturer.lower():
        vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration(
            **data_by_field['last_successful_scan'],
        )
        base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            vmware_virtual_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            vmware_virtual_configuration,
            relations.RefersTo(),
            abstract_machine,
            db_handler=db_handler,
        )

    elif raw_data_model.manufacturer is not None and 'microsoft corporation' in raw_data_model.manufacturer.lower():
        hyper_v_configuration = infrastructure.HypervConfiguration(
            **data_by_field['last_successful_scan'],
        )
        base_loaders.store_transformed_model(hyper_v_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            hyper_v_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            hyper_v_configuration,
            relations.RefersTo(),
            abstract_machine,
            db_handler=db_handler,
        )


def store_virtual_with_host_all_virtual_machines(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine_reliability = {}
    if raw_data_model.manufacturer and 'vmware' in raw_data_model.manufacturer.lower():
        machine_reliability['_reliability'] = 49
    else:
        machine_reliability['_reliability'] = raw_data_model.__reliability__

    abstract_machine = infrastructure.AbstractMachine(
        **data_by_field['asset_name'],
        **data_by_field['is_running'],
        **data_by_field['virtual_cores'],
        **machine_reliability,
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['operating_system'],
        _reliability=75,
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    if raw_data_model.cluster and 'stand-alone' in raw_data_model.cluster.lower():
        virtual_configuration = infrastructure.VirtualConfiguration(
            standalone_host=True,
            **data_by_field['last_successful_scan'],
        )
    else:
        virtual_configuration = infrastructure.VirtualConfiguration(
            **data_by_field['cluster'],
            **data_by_field['last_successful_scan'],
        )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(
        **data_by_field['host_name'],
        **data_by_field['last_successful_scan'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    if raw_data_model.manufacturer and 'vmware' in raw_data_model.manufacturer.lower():
        vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration(
            **data_by_field['last_successful_scan'],
        )
        base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

        host_software = infrastructure.SoftwareComponent(
            name='esxi',
            publisher='vmware',
            type=SoftwareComponentType.OPERATING_SYSTEM,
            _reliability=40,
        )
        base_loaders.store_transformed_model(host_software, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            vmware_virtual_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            vmware_virtual_configuration,
            relations.RefersTo(),
            abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_software,
            relations.Has(),
            vmware_virtual_configuration,
            db_handler=db_handler,
        )
    elif raw_data_model.manufacturer is not None and 'microsoft corporation' in raw_data_model.manufacturer.lower():
        hyper_v_configuration = infrastructure.HypervConfiguration(
            **data_by_field['last_successful_scan'],
        )
        base_loaders.store_transformed_model(hyper_v_configuration, raw_data_model, db_handler=db_handler)

        host_software = infrastructure.SoftwareComponent(
            name='hyper-v',
            publisher='microsoft',
            type=SoftwareComponentType.OTHER,
            _reliability=40,
        )
        base_loaders.store_transformed_model(host_software, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            hyper_v_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            hyper_v_configuration,
            relations.RefersTo(),
            abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            host_software,
            relations.Has(),
            hyper_v_configuration,
            db_handler=db_handler,
        )
    else:
        host_software = infrastructure.SoftwareComponent(
            _reliability=0,
        )
        base_loaders.store_transformed_model(host_software, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_software,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_software,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )


def store_all_physical_machines(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        **data_by_field['asset_name'],
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['caption'],
        _reliability=75,
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['model'],
        **data_by_field['number_of_processors'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['cores_per_processor'],
        **data_by_field['number_of_threads'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        abstract_machine,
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


def store_dc_overview_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        **data_by_field['host'],
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    if 'stand-alone' in raw_data_model.cluster.lower():
        virtual_configuration = infrastructure.VirtualConfiguration(
            standalone_host=True,
        )
    elif raw_data_model.cluster is None:
        virtual_configuration = infrastructure.VirtualConfiguration(
            _reliability=30,
        )
    else:
        virtual_configuration = infrastructure.VirtualConfiguration(
            **data_by_field['cluster'],
        )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        _reliability=0,
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['number_of_processors'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['cores_per_processor'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        abstract_machine,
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


def store_all_devices_base(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        **data_by_field['asset_name'],
        **data_by_field['last_successful_discovery'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['asset_name'] else {}),
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    if data_by_field['operating_system']:
        operating_system = infrastructure.SoftwareComponent(
            **data_by_field['operating_system'],
            _reliability=75,
        )
    elif data_by_field['operating_system_ad']:
        operating_system = infrastructure.SoftwareComponent(
            **data_by_field['operating_system_ad'],
            _reliability=70,
        )
    else:
        operating_system = infrastructure.SoftwareComponent(
            **data_by_field['type'],
            _reliability=40,
        )

    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    return abstract_machine, operating_system


def store_all_devices_physical_machines(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, _operating_system = store_all_devices_base(
        merged_data,
        data_by_field,
        raw_data_model,
        db_handler=db,
    )

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['model'],
        **data_by_field['last_successful_discovery'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        _reliability=0,
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        abstract_machine,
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


def store_all_devices_virtual_machines(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, _operating_system = store_all_devices_base(
        merged_data,
        data_by_field,
        raw_data_model,
        db_handler=db,
    )

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )

    if raw_data_model.manufacturer and 'vmware' in raw_data_model.manufacturer.lower():
        vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
        base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            vmware_virtual_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            vmware_virtual_configuration,
            relations.RefersTo(),
            abstract_machine,
            db_handler=db_handler,
        )


def store_all_devices_cloud_machines(merged_data, data_by_field, raw_data_model, db_handler=db):
    number_of_logical_processors = data_by_field['model'].pop('number_of_logical_processors', None)

    abstract_machine = infrastructure.AbstractMachine(
        **data_by_field['asset_name'],
        **(data_by_field['ip_address'] if 'ip_address' not in data_by_field['asset_name'] else {}),
        number_of_logical_processors=number_of_logical_processors,
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db)

    if data_by_field['operating_system']:
        operating_system = infrastructure.SoftwareComponent(
            **data_by_field['operating_system'],
            _reliability=75,
        )
    elif data_by_field['operating_system_ad']:
        operating_system = infrastructure.SoftwareComponent(
            **data_by_field['operating_system_ad'],
            _reliability=70,
        )
    else:
        operating_system = infrastructure.SoftwareComponent(
            **data_by_field['type'],
            _reliability=40,
        )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db,
    )

    cloud_configuration = infrastructure.CloudConfiguration(
        **data_by_field['model'],
        **data_by_field['last_successful_discovery'],
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )


def store_software_and_db_instance(merged_data, data_by_field, raw_data_model, db_handler=db):
    software_component = infrastructure.SoftwareComponent(
        _reliability=50 if hasattr(data_by_field['software_name'], 'edition') else 30,
        **data_by_field['software_name'],
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    database_instance = infrastructure.DbInstance(
        _reliability=0,
    )
    base_loaders.store_transformed_model(database_instance, raw_data_model, db_handler=db_handler)

    machine = infrastructure.AbstractMachine(
        _reliability=0,
    )

    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        machine,
        db_handler=db_handler,
    )

    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.Has(),
        database_instance,
        db_handler=db_handler,
    )
