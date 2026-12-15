# %%
from zae_data_models import infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from transformations import base_loaders
from transformations.utils import VALID


def v_gs_processor_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    cpu = tangible.Cpu(
        number_of_cores=merged_data['number_of_cores'],
        speed=merged_data['speed'],
        **data_by_field['_id'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        _reliability=0,
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    machine = infrastructure.AbstractMachine(
        name=merged_data['name'],
        number_of_logical_processors=merged_data['number_of_logical_processors'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def v_gs_computer_system_physical_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    kwargs = {
        'number_of_cpus': merged_data['number_of_cpus'],
        **data_by_field['model'],
    }

    physical_machine = tangible.PhysicalMachine(**kwargs)
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    machine = infrastructure.AbstractMachine(
        name=merged_data['name'],
        **data_by_field['domain'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [
            physical_machine,
            machine,
        ],
        data_by_field['primary_owner_name'],
        raw_data_model,
        db_handler=db_handler,
    )


def v_gs_computer_system_virtual_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    if 'domain_name' in merged_data:
        machine = infrastructure.AbstractMachine(
            name=merged_data['name'],
            domain_name=merged_data['domain_name'],
        )
    else:
        machine = infrastructure.AbstractMachine(
            name=merged_data['name'],
        )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    if data_by_field['_id'].get('machine_type') == 'virtual':
        virtual_configuration = infrastructure.VirtualConfiguration()
        base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            virtual_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )

        base_loaders.tag_transformed_records(
            [
                machine,
                virtual_configuration,
            ],
            data_by_field['primary_owner_name'],
            raw_data_model,
            db_handler=db_handler,
        )

        if raw_data_model.model in ['VMware Virtual Platform', 'VMware7,1']:
            vmware_configuration = infrastructure.VmwareVirtualConfiguration()
            base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                vmware_configuration,
                relations.IsA(),
                virtual_configuration,
                db_handler=db_handler,
            )
    elif data_by_field['_id'].get('machine_type') == 'cloud':
        cloud_configuration = infrastructure.CloudConfiguration(
            _reliability=10,
            provider='microsoft',
        )
        base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            cloud_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )

        base_loaders.tag_transformed_records(
            [
                machine,
                cloud_configuration,
            ],
            data_by_field['primary_owner_name'],
            raw_data_model,
            db_handler=db_handler,
        )


def v_gs_computer_system_cloud_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    number_of_logical_processors = data_by_field['model'].pop('number_of_logical_processors', None)

    if 'domain_name' in merged_data:
        machine = infrastructure.AbstractMachine(
            name=merged_data['name'],
            domain_name=merged_data['domain_name'],
            number_of_logical_processors=number_of_logical_processors,
        )
    else:
        machine = infrastructure.AbstractMachine(
            name=merged_data['name'],
            number_of_logical_processors=number_of_logical_processors,
        )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    cloud_configuration = infrastructure.CloudConfiguration(
        **data_by_field['model'],
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            machine,
            cloud_configuration,
        ],
        data_by_field['primary_owner_name'],
        raw_data_model,
        db_handler=db_handler,
    )


def v_gs_computer_system_unknown_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    if 'domain_name' in merged_data:
        machine = infrastructure.AbstractMachine(
            name=merged_data['name'],
            domain_name=merged_data['domain_name'],
        )
    else:
        machine = infrastructure.AbstractMachine(
            name=merged_data['name'],
        )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [
            machine,
        ],
        data_by_field['primary_owner_name'],
        raw_data_model,
        db_handler=db_handler,
    )


def v_gs_operating_system_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['resource_id'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['caption'],
        **data_by_field['manufacturer'],
        **data_by_field['os_architecture'],
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(operating_system, relations.IsOn(), machine, db_handler=db_handler)


def v_r_system_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **{
            **data_by_field['name'],
            **data_by_field['full_domain_name'],
        },
        **data_by_field['smbios_guid'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    # TODO: Investigate how to handle machine_type 'physical' scenarios
    if merged_data['machine_type'] == 'cloud':
        if (raw_data_model.ad_site_name and 'azure' in raw_data_model.ad_site_name.lower()) or (
            raw_data_model.distinguished_name and 'azure' in raw_data_model.distinguished_name.lower()
        ):
            cloud_configuration = infrastructure.CloudConfiguration(
                _reliability=10,
                provider='microsoft',
            )
        else:
            cloud_configuration = infrastructure.CloudConfiguration(_reliability=0)

        base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            cloud_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )
    elif merged_data['machine_type'] == 'virtual':
        virtual_configuration = infrastructure.VirtualConfiguration(_reliability=0)
        base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            virtual_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )
        if merged_data.get('model') == 'vmware virtual platform':
            software_component = infrastructure.SoftwareComponent(
                _reliability=10,
                name='esxi',
                publisher='vmware',
                type=SoftwareComponentType.OPERATING_SYSTEM,
            )
            base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                software_component,
                relations.Has(),
                virtual_configuration,
                db_handler=db_handler,
            )

            vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
            base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                vmware_virtual_configuration,
                relations.IsA(),
                virtual_configuration,
                db_handler=db_handler,
            )

            if data_by_field['virtual_machine_host_name']:
                abstract_machine = infrastructure.AbstractMachine(**data_by_field['virtual_machine_host_name'])
                base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

                base_loaders.save_relation_if_models_exist(
                    software_component,
                    relations.IsOn(),
                    abstract_machine,
                    db_handler=db_handler,
                )


def v_gs_software_product(merged_data, data_by_field, raw_data_model, db_handler=db):
    if 'name' in data_by_field['resource_id']:
        machine = infrastructure.AbstractMachine(
            **data_by_field['resource_id'],
        )
    else:
        machine = infrastructure.AbstractMachine(
            _reliability=10,
        )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)
    base_loaders.store_software_and_related(
        data_by_field['product_name'],
        None,
        raw_data_model,
        machine,
        db_handler=db_handler,
    )


def v_add_remove_programs(merged_data, data_by_field, raw_data_model, db_handler=db):
    if 'name' in data_by_field['resource_id']:
        machine = infrastructure.AbstractMachine(
            **data_by_field['resource_id'],
        )
    else:
        machine = infrastructure.AbstractMachine(
            _reliability=10,
        )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)
    base_loaders.store_software_and_related(
        data_by_field['display_name'],
        None,
        raw_data_model,
        machine,
        db_handler=db_handler,
    )


def v_gs_software_file(merged_data, data_by_field, raw_data_model, db_handler=db):
    if 'name' in data_by_field['resource_id']:
        machine = infrastructure.AbstractMachine(
            **data_by_field['resource_id'],
        )
    else:
        machine = infrastructure.AbstractMachine(
            name=raw_data_model.resource_id,
            _reliability=10,
        )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    if data_by_field['file_path'] != VALID:
        base_loaders.store_software_and_related(
            data_by_field['file_path'],
            None,
            raw_data_model,
            machine,
            db_handler=db_handler,
        )


def v_gs_software_file_simplified(merged_data, data_by_field, raw_data_model, db_handler=db):
    if 'name' in data_by_field['resource_id']:
        machine = infrastructure.AbstractMachine(
            **data_by_field['resource_id'],
        )
    else:
        machine = infrastructure.AbstractMachine(
            name=raw_data_model.resource_id,
            _reliability=10,
        )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        publisher='oracle',
        name='java platform',
        edition='standard',
        **data_by_field['file_version'],
        type=SoftwareComponentType.MIDDLEWARE,
    )

    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)
