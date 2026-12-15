# %%
from zae_data_models import infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from transformations import base_loaders


def store_win32_process_arguments(merged_data, data_by_field, raw_data_model, db_handler=db):
    for software in data_by_field['commandline']['software']:
        base_loaders.store_software_and_related(
            software,
            None,
            raw_data_model,
            db_handler=db_handler,
        )

    # TODO: save WblDomain for the domain in the paths


def win32_computer_system_physical_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(**merged_data)
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)


def win32_computer_system_virtual_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )

    if raw_data_model.manufacturer.lower() == 'vmware, inc.':
        vmware_configuration = infrastructure.VmwareVirtualConfiguration()
        base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            vmware_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )


def win32_computer_system_cloud_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        _reliability=0,  # TODO: Should this still be a ghost?
        number_of_logical_processors=merged_data.pop('number_of_logical_processors', None),
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    cloud_configuration = infrastructure.CloudConfiguration(**merged_data)
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def win32_computer_system_unknown_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)


def store_win32_processor_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    ghost_physical_machine = tangible.PhysicalMachine(_reliability=0)
    base_loaders.store_transformed_model(ghost_physical_machine, raw_data_model, db_handler=db_handler)

    if merged_data.get('number_of_logical_processors') is not None and merged_data.get('number_of_cores') is not None:
        threads_per_core = int(merged_data['number_of_logical_processors'] / merged_data['number_of_cores'])
    else:
        threads_per_core = None

    cpu = tangible.Cpu(
        **data_by_field['name'],
        **data_by_field['number_of_cores'],
        **data_by_field['maximum_clock_speed'],
        threads_per_core=threads_per_core,
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(ghost_physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def store_computer_name_registryvalue(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['data'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)


def store_records_from_oracleservice_registryvalue(merged_data, data_by_field, raw_data_model, db_handler=db):
    db_instance = infrastructure.DbInstance(
        **data_by_field['data'],
    )
    base_loaders.store_transformed_model(db_instance, raw_data_model, db_handler=db_handler)

    # SoftwareComponent from OracleService
    software_component = infrastructure.SoftwareComponent(
        publisher='oracle',
        name='database',
        type=SoftwareComponentType.DATABASE,
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(software_component, relations.Has(), db_instance, db_handler=db_handler)

    abstract_machine = infrastructure.AbstractMachine(
        _reliability=0,
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
