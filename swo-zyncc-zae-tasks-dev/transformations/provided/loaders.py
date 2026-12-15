# %%
from itertools import zip_longest

from zae_data_models import infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from transformations import base_loaders, base_transformers
from transformations.provided import transformers


def store_host_and_os(raw_data_model, entry_type=False, db_handler=db):
    """Transform and save AbstractMachine and SoftwareComponent data.

    Also save relation between those two and return them.

    """
    abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **transformers.process_domain(raw_data_model.domain, raw_data_model),
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **transformers.lookup_operating_system(raw_data_model.os, raw_data_model),
    )
    if entry_type == 'physical_esxi' and operating_system.name is None:
        operating_system = infrastructure.SoftwareComponent(
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
            publisher='vmware',
            _reliability=25,
        )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )

    return abstract_machine, operating_system


def store_physical(raw_data_model, db_handler=db):
    """Transform and save PhysicalMachine and Cpu data.

    Also save relation between those two and return the PhysicalMachine.

    """
    physical_machine = tangible.PhysicalMachine(
        **transformers.lookup_physical_machine_vendor(raw_data_model.manufacturer, raw_data_model),
        **transformers.lookup_physical_machine_model(raw_data_model.server_model, raw_data_model),
        **base_transformers.make_integer(
            raw_data_model.no_of_sockets,
            raw_data_model,
            field_name='number_of_sockets',
            allow_none=True,
        ),
        **base_transformers.make_integer(
            raw_data_model.no_of_cpu,
            raw_data_model,
            field_name='number_of_cpus',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **base_transformers.make_integer(
            raw_data_model.cores_per_cpu,
            raw_data_model,
            field_name='number_of_cores',
            allow_none=True,
        ),
        **base_transformers.make_integer(
            raw_data_model.threads_per_cpu,
            raw_data_model,
            field_name='threads_per_core',
            allow_none=True,
        ),
        **transformers.lookup_cpu_model(raw_data_model.cpu_type, raw_data_model),
        **transformers.process_speed(raw_data_model.cpu_speed, raw_data_model),
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)

    return physical_machine


def store_virtual_configuration(raw_data_model, db_handler=db):
    virtual_configuration = infrastructure.VirtualConfiguration(
        **base_transformers.make_lowercase(
            raw_data_model.hosted_in_datacenter,
            raw_data_model,
            field_name='datacenter_name',
            allow_none=True,
        ),
        **base_transformers.make_lowercase(
            raw_data_model.cluster,
            raw_data_model,
            field_name='cluster_name',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    return virtual_configuration


def store_vcenter(raw_data_model, db_handler=db):
    """Transform and save vCenter AbstractMachine and SoftwareComponent data.

    Also save relation between those two and return the SoftwareComponent.

    """
    vcenter_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.vcenter, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(vcenter_abstract_machine, raw_data_model, db_handler=db_handler)

    vcenter_server_component = infrastructure.SoftwareComponent(
        publisher='vmware',
        name='vcenter server',
        type=SoftwareComponentType.OTHER,
        # TODO: lookup or transform?
        version=raw_data_model.vcenter_version,
    )
    base_loaders.store_transformed_model(vcenter_server_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        vcenter_server_component,
        relations.IsOn(),
        vcenter_abstract_machine,
        db_handler=db_handler,
    )

    return vcenter_server_component


def database_completeness(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **transformers.process_domain(raw_data_model.domain, raw_data_model),
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    if raw_data_model.container:
        database = infrastructure.Database(
            **transformers.get_database_name(raw_data_model.instance, raw_data_model),
        )
        base_loaders.store_transformed_model(database, raw_data_model, db_handler=db_handler)

        database_instance = infrastructure.DbInstance(
            **base_transformers.make_lowercase(
                raw_data_model.container,
                raw_data_model,
                field_name='name',
                allow_none=True,
            ),
        )
        base_loaders.store_transformed_model(database_instance, raw_data_model, db_handler=db_handler)

        container_database = infrastructure.Database(_reliability=0)
        base_loaders.store_transformed_model(container_database, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            container_database,
            relations.IsConnected(),
            database_instance,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            container_database,
            relations.Contains(),
            database,
            db_handler=db_handler,
        )

        base_loaders.tag_transformed_records(
            [container_database],
            data_by_field['bu_location'],
            raw_data_model,
            db_handler=db_handler,
        )

    else:
        database_instance = infrastructure.DbInstance(
            **base_transformers.make_lowercase(
                raw_data_model.instance,
                raw_data_model,
                field_name='name',
                allow_none=True,
            ),
        )
        base_loaders.store_transformed_model(database_instance, raw_data_model, db_handler=db_handler)

        database = infrastructure.Database(_reliability=0)
        base_loaders.store_transformed_model(database, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            database,
            relations.IsConnected(),
            database_instance,
            db_handler=db_handler,
        )

    # lower reliability software component to be able to consolidate software components with a more exact versioning
    database_software_component = infrastructure.SoftwareComponent(
        _reliability=30,
        name='database',
        type=SoftwareComponentType.DATABASE,
        publisher='oracle',
        **transformers.lookup_oracle_database_edition(raw_data_model.edition, raw_data_model),
        **transformers.lookup_oracle_database_version(raw_data_model.version, raw_data_model),
    )
    base_loaders.store_transformed_model(database_software_component, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        database_software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        database_software_component,
        relations.Has(),
        database_instance,
        db_handler=db_handler,
    )

    if raw_data_model.options:
        for option in raw_data_model.options.split(','):
            db_feature = transformers.lookup_oracle_database_feature_option(option, raw_data_model)
            if db_feature:
                database_feature = infrastructure.DbFeature(used=True, **db_feature)
                base_loaders.store_transformed_model(database_feature, raw_data_model, db_handler=db_handler)
                base_loaders.save_relation_if_models_exist(
                    database_feature,
                    relations.BelongsTo(),
                    database,
                    db_handler=db_handler,
                )
                base_loaders.tag_transformed_records(
                    [database_feature],
                    data_by_field['bu_location'],
                    raw_data_model,
                    db_handler=db_handler,
                )

    if raw_data_model.packs:
        for pack in raw_data_model.packs.split(','):
            db_feature = transformers.lookup_oracle_database_pack_label(pack, raw_data_model)
            if db_feature:
                database_feature = infrastructure.DbFeature(used=True, **db_feature)
                base_loaders.store_transformed_model(database_feature, raw_data_model, db_handler=db_handler)
                base_loaders.save_relation_if_models_exist(
                    database_feature,
                    relations.BelongsTo(),
                    database,
                    db_handler=db_handler,
                )

    if raw_data_model.oem:
        oem_software_component = infrastructure.SoftwareComponent(
            name='enterprise manager',
            type=SoftwareComponentType.OTHER,
            publisher='oracle',
        )
        base_loaders.store_transformed_model(oem_software_component, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            oem_software_component,
            relations.IsOn(),
            abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            oem_software_component,
            relations.Uses(),
            database,
            db_handler=db_handler,
        )

        base_loaders.tag_transformed_records(
            [oem_software_component],
            data_by_field['bu_location'],
            raw_data_model,
            db_handler=db_handler,
        )

    # TODO: process application
    # ('Provided', 'Application'): 'application'

    dr_machine = base_transformers.process_host_name(
        raw_data_model.disaster_recovery_machine,
        raw_data_model,
        allow_none=True,
    )
    if dr_machine:
        dr_abstract_machine = infrastructure.AbstractMachine(
            **dr_machine,
        )
        base_loaders.store_transformed_model(dr_abstract_machine, raw_data_model, db_handler=db_handler)

        if raw_data_model.disaster_recovery_container:
            dr_database = infrastructure.Database(
                **transformers.get_database_name(raw_data_model.disaster_recovery_instance, raw_data_model),
            )
            base_loaders.store_transformed_model(dr_database, raw_data_model, db_handler=db_handler)
            dr_database_instance = infrastructure.DbInstance(
                **base_transformers.make_lowercase(
                    raw_data_model.disaster_recovery_container,
                    raw_data_model,
                    field_name='name',
                    allow_none=True,
                ),
            )
            base_loaders.store_transformed_model(dr_database_instance, raw_data_model, db_handler=db_handler)

            dr_container_database = infrastructure.Database(_reliability=0)
            base_loaders.store_transformed_model(dr_container_database, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                dr_container_database,
                relations.IsConnected(),
                dr_database_instance,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                dr_container_database,
                relations.Contains(),
                dr_database,
                db_handler=db_handler,
            )

            base_loaders.save_relation_if_models_exist(
                dr_container_database,
                relations.BacksUp(),
                container_database,
                db_handler=db_handler,
            )

            # The container pairing above doesn't imply this specific pluggable database is in DR too
            base_loaders.save_relation_if_models_exist(
                dr_database,
                relations.BacksUp(),
                database,
                db_handler=db_handler,
            )

            base_loaders.tag_transformed_records(
                [dr_container_database],
                data_by_field['bu_location'],
                raw_data_model,
                db_handler=db_handler,
            )
        else:
            dr_database = infrastructure.Database(_reliability=0)
            base_loaders.store_transformed_model(dr_database, raw_data_model, db_handler=db_handler)

            dr_database_instance = infrastructure.DbInstance(
                **base_transformers.make_lowercase(
                    raw_data_model.disaster_recovery_instance,
                    raw_data_model,
                    field_name='name',
                    allow_none=True,
                ),
            )
            base_loaders.store_transformed_model(dr_database_instance, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                dr_database,
                relations.IsConnected(),
                dr_database_instance,
                db_handler=db_handler,
            )

            base_loaders.save_relation_if_models_exist(
                dr_database,
                relations.BacksUp(),
                database,
                db_handler=db_handler,
            )

        dr_database_software_component = infrastructure.SoftwareComponent(
            name='database',
            type=SoftwareComponentType.DATABASE,
            publisher='oracle',
        )
        base_loaders.store_transformed_model(dr_database_software_component, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            dr_database_software_component,
            relations.IsOn(),
            dr_abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            dr_database_software_component,
            relations.Has(),
            dr_database_instance,
            db_handler=db_handler,
        )
        base_loaders.tag_transformed_records(
            [
                dr_abstract_machine,
                dr_database,
                dr_database_instance,
                dr_database_software_component,
            ],
            data_by_field['bu_location'],
            raw_data_model,
            db_handler=db_handler,
        )
        base_loaders.tag_transformed_record(
            dr_abstract_machine,
            data_by_field['env'],
            raw_data_model,
            db_handler=db_handler,
        )

        dr_data = transformers.lookup_oracle_database_disaster_recovery(
            raw_data_model.disaster_recovery_solution,
            raw_data_model,
        )
        if dr_data:
            dr_model_class = dr_data.pop('model_class')

            if dr_model_class == infrastructure.SoftwareComponent:
                dr_software_component = infrastructure.SoftwareComponent(**dr_data)
                base_loaders.store_transformed_model(dr_software_component, raw_data_model, db_handler=db_handler)

                dr_solution_abstract_machine = infrastructure.AbstractMachine(_reliability=0)
                base_loaders.store_transformed_model(
                    dr_solution_abstract_machine,
                    raw_data_model,
                    db_handler=db_handler,
                )
                base_loaders.save_relation_if_models_exist(
                    dr_software_component,
                    relations.IsOn(),
                    dr_solution_abstract_machine,
                    db_handler=db_handler,
                )

                base_loaders.tag_transformed_records(
                    [
                        dr_software_component,
                        dr_solution_abstract_machine,
                    ],
                    data_by_field['bu_location'],
                    raw_data_model,
                    db_handler=db_handler,
                )

            elif dr_model_class == infrastructure.DbFeature:
                dr_database_feature = infrastructure.DbFeature(used=True, **dr_data)
                base_loaders.store_transformed_model(dr_database_feature, raw_data_model, db_handler=db_handler)
                base_loaders.save_relation_if_models_exist(
                    dr_database_feature,
                    relations.BelongsTo(),
                    database,
                    db_handler=db_handler,
                )
                base_loaders.save_relation_if_models_exist(
                    dr_database_feature,
                    relations.BelongsTo(),
                    dr_database,
                    db_handler=db_handler,
                )

                base_loaders.tag_transformed_records(
                    [dr_database_feature],
                    data_by_field['bu_location'],
                    raw_data_model,
                    db_handler=db_handler,
                )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            database_software_component,
            database,
            database_instance,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def fmw_completeness(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **transformers.process_domain(raw_data_model.domain, raw_data_model),
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)

    products = raw_data_model.product.split(',') if raw_data_model.product is not None else []
    versions = raw_data_model.version.split(',') if raw_data_model.version is not None else []
    applications = raw_data_model.application.split(',') if raw_data_model.application is not None else []

    for product, version, application in zip_longest(products, versions, applications, fillvalue=''):
        # TODO: What if a middleware is not used by an application?

        middleware_software_component = infrastructure.SoftwareComponent(
            # TODO: What shape will the lookup table have?
            **transformers.lookup_fmw_completeness(f'{product} {version}', raw_data_model),
        )
        base_loaders.store_transformed_model(middleware_software_component, raw_data_model, db_handler=db_handler)

        application_software_component = infrastructure.SoftwareComponent(
            **transformers.lookup_fmw_completeness(application, raw_data_model),
        )
        base_loaders.store_transformed_model(application_software_component, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            middleware_software_component,
            relations.IsOn(),
            abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            application_software_component,
            relations.IsOn(),
            abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            application_software_component,
            relations.Uses(),
            middleware_software_component,
            db_handler=db_handler,
        )

        base_loaders.tag_transformed_records(
            [
                middleware_software_component,
                application_software_component,
            ],
            data_by_field['bu_location'],
            raw_data_model,
            db_handler=db_handler,
        )


def machine_completeness_unknown_details(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_physical_machine(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    physical_machine = store_physical(raw_data_model, db_handler)

    tag_models = []
    if raw_data_model.cluster:
        software_component = infrastructure.SoftwareComponent(
            _reliability=0,
        )
        base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

        virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)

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

        tag_models.append(software_component)
        tag_models.append(virtual_configuration)

    base_loaders.save_relation_if_models_exist(
        abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            physical_machine,
            *tag_models,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_virtual_unknown_technology(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)

    generic_virtual_configuration = infrastructure.GenericVirtualConfiguration(
        oracle_classification=raw_data_model.type_of_virtualization,
    )
    base_loaders.store_transformed_model(generic_virtual_configuration, raw_data_model, db_handler=db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    host_operating_system = infrastructure.SoftwareComponent(
        _reliability=0,
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(host_operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        host_operating_system,
        relations.IsOn(),
        host_abstract_machine,
        db_handler=db_handler,
    )

    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        generic_virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        generic_virtual_configuration,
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
        generic_virtual_configuration,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            virtual_configuration,
            generic_virtual_configuration,
            host_abstract_machine,
            host_operating_system,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_virtual_vmware(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)
    vcenter_server_component = store_vcenter(raw_data_model, db_handler)

    vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

    esxi_host = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(esxi_host, raw_data_model, db_handler=db_handler)

    esxi_software = infrastructure.SoftwareComponent(
        name='esxi',
        publisher='vmware',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(esxi_software, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        vmware_virtual_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vcenter_server_component,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(esxi_software, relations.IsOn(), esxi_host, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        esxi_software,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            esxi_host,
            esxi_software,
            operating_system,
            vcenter_server_component,
            virtual_configuration,
            vmware_virtual_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_physical_vmware_cluster(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(
        raw_data_model,
        entry_type='physical_esxi',
        db_handler=db_handler,
    )
    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)
    physical_machine = store_physical(raw_data_model, db_handler)
    vcenter_server_component = store_vcenter(raw_data_model, db_handler)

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
        operating_system,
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

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            virtual_configuration,
            physical_machine,
            vcenter_server_component,
            vmware_virtual_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_physical_vmware_standalone(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(
        raw_data_model,
        entry_type='physical_esxi',
        db_handler=db_handler,
    )
    physical_machine = store_physical(raw_data_model, db_handler)
    vcenter_server_component = store_vcenter(raw_data_model, db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        **data_by_field['hosted_in_datacenter'],
        standalone_host=True,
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
        operating_system,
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

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            virtual_configuration,
            physical_machine,
            vcenter_server_component,
            vmware_virtual_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_physical_vmware_standalone_vcenter(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(
        raw_data_model,
        entry_type='physical_esxi',
        db_handler=db_handler,
    )
    physical_machine = store_physical(raw_data_model, db_handler)
    vcenter_server_component = store_vcenter(raw_data_model, db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration(
        standalone_host=True,
    )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

    if raw_data_model.vcenter:
        vcenter = infrastructure.AbstractMachine(
            **base_transformers.process_host_name(raw_data_model.vcenter, raw_data_model, allow_none=True),
        )
        base_loaders.save_relation_if_models_exist(
            vcenter_server_component,
            relations.IsOn(),
            vcenter,
            db_handler=db_handler,
        )
    else:
        base_loaders.save_relation_if_models_exist(
            vcenter_server_component,
            relations.IsOn(),
            abstract_machine,
            db_handler=db_handler,
        )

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
        operating_system,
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

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            virtual_configuration,
            physical_machine,
            vcenter_server_component,
            vmware_virtual_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_cloud_esxi_host(merged_data, data_by_field, raw_data_model, db_handler=db):
    cloud_instance_kwargs = transformers.lookup_cloud_instance_type(
        raw_data_model.cloud_instance_type_model,
        raw_data_model,
    )
    cloud_vcpus_kwargs = base_transformers.make_integer(
        raw_data_model.cloud_vcpus,
        raw_data_model,
        field_name='number_of_logical_processors',
        allow_none=True,
    )

    if (
        cloud_vcpus_kwargs['number_of_logical_processors'] is None
        and 'number_of_logical_processors' in cloud_instance_kwargs
    ):
        abstract_machine = infrastructure.AbstractMachine(
            **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
            **transformers.process_domain(raw_data_model.domain, raw_data_model),
            number_of_logical_processors=cloud_instance_kwargs['number_of_logical_processors'],
        )
    else:
        abstract_machine = infrastructure.AbstractMachine(
            **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
            **transformers.process_domain(raw_data_model.domain, raw_data_model),
            **cloud_vcpus_kwargs,
        )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **transformers.lookup_operating_system(raw_data_model.os, raw_data_model),
    )
    if operating_system.name is None:
        operating_system = infrastructure.SoftwareComponent(
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
            publisher='vmware',
            _reliability=25,
        )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)
    vcenter_server_component = store_vcenter(raw_data_model, db_handler)

    vmware_virtual_configuration = infrastructure.VmwareVirtualConfiguration()
    base_loaders.store_transformed_model(vmware_virtual_configuration, raw_data_model, db_handler=db_handler)

    cloud_instance_kwargs.pop('number_of_logical_processors', None)
    if raw_data_model.cloud_hyper_threading is not None:
        cloud_instance_kwargs.pop('hyperthreading', None)

    cloud_configuration = infrastructure.CloudConfiguration(
        **transformers.lookup_cloud_provider(raw_data_model.cloud_cloud_provider, raw_data_model),
        **cloud_instance_kwargs,
        **base_transformers.make_integer(
            raw_data_model.cloud_ocpu_per_hour,
            raw_data_model,
            field_name='ocpu',
            allow_none=True,
        ),
        **base_transformers.make_boolean(
            raw_data_model.cloud_hyper_threading,
            raw_data_model,
            field_name='hyperthreading',
        )
        if raw_data_model.cloud_hyper_threading is not None
        else {},
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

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
        operating_system,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            virtual_configuration,
            cloud_configuration,
            vcenter_server_component,
            vmware_virtual_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_cloud(merged_data, data_by_field, raw_data_model, db_handler=db):
    cloud_instance_kwargs = transformers.lookup_cloud_instance_type(
        raw_data_model.cloud_instance_type_model,
        raw_data_model,
    )
    cloud_vcpus_kwargs = base_transformers.make_integer(
        raw_data_model.cloud_vcpus,
        raw_data_model,
        field_name='number_of_logical_processors',
        allow_none=True,
    )

    if (
        cloud_vcpus_kwargs['number_of_logical_processors'] is None
        and 'number_of_logical_processors' in cloud_instance_kwargs
    ):
        abstract_machine = infrastructure.AbstractMachine(
            **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
            **transformers.process_domain(raw_data_model.domain, raw_data_model),
            number_of_logical_processors=cloud_instance_kwargs['number_of_logical_processors'],
        )
    else:
        abstract_machine = infrastructure.AbstractMachine(
            **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
            **transformers.process_domain(raw_data_model.domain, raw_data_model),
            **cloud_vcpus_kwargs,
        )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    if raw_data_model.os:
        operating_system = infrastructure.SoftwareComponent(
            **transformers.lookup_operating_system(raw_data_model.os, raw_data_model),
        )
    else:
        operating_system = infrastructure.SoftwareComponent(
            _reliability=0,
            type=infrastructure.SoftwareComponentType.OPERATING_SYSTEM,
        )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    cloud_instance_kwargs.pop('number_of_logical_processors', None)
    if raw_data_model.cloud_hyper_threading is not None:
        cloud_instance_kwargs.pop('hyperthreading', None)

    cloud_configuration = infrastructure.CloudConfiguration(
        **transformers.lookup_cloud_provider(raw_data_model.cloud_cloud_provider, raw_data_model),
        **cloud_instance_kwargs,
        **base_transformers.make_integer(
            raw_data_model.cloud_ocpu_per_hour,
            raw_data_model,
            field_name='ocpu',
            allow_none=True,
        ),
        **base_transformers.make_boolean(
            raw_data_model.cloud_hyper_threading,
            raw_data_model,
            field_name='hyperthreading',
        )
        if raw_data_model.cloud_hyper_threading is not None
        else {},
    )
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            cloud_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_virtual_hyperv(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)

    hyperv_configuration = infrastructure.HypervConfiguration()
    base_loaders.store_transformed_model(hyperv_configuration, raw_data_model, db_handler=db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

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
        host_abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_software,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyperv_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyperv_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_software,
        relations.Has(),
        hyperv_configuration,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            virtual_configuration,
            hyperv_configuration,
            host_abstract_machine,
            hyper_v_software,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_physical_hyperv(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)
    physical_machine = store_physical(raw_data_model, db_handler)

    hyperv_configuration = infrastructure.HypervConfiguration()
    base_loaders.store_transformed_model(hyperv_configuration, raw_data_model, db_handler=db_handler)

    hyper_v_software = infrastructure.SoftwareComponent(
        name='hyper-v',
        publisher='microsoft',
        type=SoftwareComponentType.OTHER,
        _reliability=40,
    )
    base_loaders.store_transformed_model(hyper_v_software, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyperv_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyper_v_software,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            virtual_configuration,
            physical_machine,
            hyperv_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_lpar(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)

    physical_machine = tangible.PhysicalMachine(
        **base_transformers.noop(raw_data_model.host, raw_data_model, field_name='serial_number'),
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu_pool_configuration = infrastructure.CpuPoolConfiguration(
        **base_transformers.make_integer(
            raw_data_model.ibm_lpar_pool_id,
            raw_data_model,
            field_name='id',
            allow_none=True,
        ),
        **base_transformers.make_integer(
            raw_data_model.ibm_lpar_active_cpus_in_pool,
            raw_data_model,
            field_name='active_cpus',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(cpu_pool_configuration, raw_data_model, db_handler=db_handler)

    lpar_configuration = infrastructure.LparConfiguration(
        **base_transformers.make_integer(
            raw_data_model.ibm_lpar_online_virtual_cpus,
            raw_data_model,
            field_name='online_virtual_cpus',
            allow_none=True,
        ),
        **base_transformers.make_float(
            raw_data_model.ibm_lpar_entitled_capacity,
            raw_data_model,
            field_name='entitled_capacity',
            allow_none=True,
        ),
        # TODO: Validate type and mode values are allowed using LPARSTAT_TYPES and LPARSTAT_MODES
        **base_transformers.make_lowercase(
            raw_data_model.ibm_lpar_lpar_type,
            raw_data_model,
            field_name='type',
            allow_none=True,
        ),
        **base_transformers.make_lowercase(
            raw_data_model.ibm_lpar_lpar_mode,
            raw_data_model,
            field_name='mode',
            allow_none=True,
        ),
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
        abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        cpu_pool_configuration,
        relations.RefersTo(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        lpar_configuration,
        relations.PointsTo(),
        cpu_pool_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        lpar_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            physical_machine,
            cpu_pool_configuration,
            lpar_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_physical_lpar(merged_data, data_by_field, raw_data_model, db_handler=db):
    physical_machine = tangible.PhysicalMachine(
        **base_transformers.noop(raw_data_model.machine_name.strip(), raw_data_model, field_name='serial_number'),
        **transformers.lookup_physical_machine_vendor(raw_data_model.manufacturer, raw_data_model),
        **transformers.lookup_physical_machine_model(raw_data_model.server_model, raw_data_model),
        **base_transformers.make_integer(
            raw_data_model.no_of_sockets,
            raw_data_model,
            field_name='number_of_sockets',
            allow_none=True,
        ),
        **base_transformers.make_integer(
            raw_data_model.no_of_cpu,
            raw_data_model,
            field_name='number_of_cpus',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **base_transformers.make_integer(
            raw_data_model.cores_per_cpu,
            raw_data_model,
            field_name='number_of_cores',
            allow_none=True,
        ),
        **base_transformers.make_integer(
            raw_data_model.threads_per_cpu,
            raw_data_model,
            field_name='threads_per_core',
            allow_none=True,
        ),
        **transformers.lookup_cpu_model(raw_data_model.cpu_type, raw_data_model),
        **transformers.process_speed(raw_data_model.cpu_speed, raw_data_model),
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)

    base_loaders.tag_transformed_records(
        [
            physical_machine,
            cpu,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )


def machine_completeness_virtual_ovm(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **transformers.process_domain(raw_data_model.domain, raw_data_model),
        **base_transformers.make_integer(
            raw_data_model.ovm_vcpus,
            raw_data_model,
            field_name='number_of_logical_processors',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **transformers.lookup_operating_system(raw_data_model.os, raw_data_model),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    if raw_data_model.cluster:
        virtual_configuration = infrastructure.VirtualConfiguration(
            cluster_name=raw_data_model.cluster.lower(),
        )
    else:
        virtual_configuration = infrastructure.VirtualConfiguration(_reliability=0)
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    vm_server_server_component = infrastructure.SoftwareComponent(
        publisher='oracle',
        name='oracle vm manager',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(vm_server_server_component, raw_data_model, db_handler=db_handler)

    ovm_configuration = infrastructure.OvmConfiguration(
        **base_transformers.noop(raw_data_model.ovm_cpus_affinity, raw_data_model, field_name='cpu_affinity'),
    )
    base_loaders.store_transformed_model(ovm_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vm_server_server_component,
        relations.IsOn(),
        host_abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vm_server_server_component,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ovm_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            virtual_configuration,
            host_abstract_machine,
            vm_server_server_component,
            ovm_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_physical_ovm(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    physical_machine = store_physical(raw_data_model, db_handler)

    vm_server_server_component = infrastructure.SoftwareComponent(
        publisher='oracle',
        name='oracle vm manager',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(vm_server_server_component, raw_data_model, db_handler=db_handler)

    if raw_data_model.cluster:
        virtual_configuration = infrastructure.VirtualConfiguration(
            cluster_name=raw_data_model.cluster.lower(),
        )
    else:
        virtual_configuration = infrastructure.VirtualConfiguration(
            _reliability=0,
        )
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vm_server_server_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vm_server_server_component,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            physical_machine,
            vm_server_server_component,
            virtual_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_virtual_olkvm(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **transformers.process_domain(raw_data_model.domain, raw_data_model),
        **base_transformers.make_integer(
            raw_data_model.ovm_vcpus,
            raw_data_model,
            field_name='number_of_logical_processors',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **transformers.lookup_operating_system(raw_data_model.os, raw_data_model),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    host_software_component = infrastructure.SoftwareComponent(
        name='linux',
        publisher='oracle',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(host_software_component, raw_data_model, db_handler=db_handler)

    kvm_configuration = infrastructure.KvmConfiguration(
        **base_transformers.noop(raw_data_model.ovm_cpus_affinity, raw_data_model, field_name='cpu_affinity'),
    )
    base_loaders.store_transformed_model(kvm_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_software_component,
        relations.IsOn(),
        host_abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_software_component,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        kvm_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            virtual_configuration,
            host_abstract_machine,
            host_software_component,
            kvm_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)
    if raw_data_model.cluster is not None:
        base_loaders.tag_transformed_record(
            host_abstract_machine,
            data_by_field['cluster'],
            raw_data_model,
            db_handler=db_handler,
        )


def machine_completeness_physical_olkvm(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    physical_machine = store_physical(raw_data_model, db_handler)

    host_software_component = infrastructure.SoftwareComponent(
        name='linux',
        publisher='oracle',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(host_software_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            physical_machine,
            host_software_component,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)
    if raw_data_model.cluster is not None:
        base_loaders.tag_transformed_record(
            abstract_machine,
            data_by_field['cluster'],
            raw_data_model,
            db_handler=db_handler,
        )


def machine_completeness_non_global_solaris_zone(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    host_zone_config = infrastructure.ZoneConfiguration(
        zone_name='global',
    )
    base_loaders.store_transformed_model(host_zone_config, raw_data_model, db_handler=db_handler)

    solaris_server_component = infrastructure.SoftwareComponent(
        name='sunos',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(solaris_server_component, raw_data_model, db_handler=db_handler)

    pset_configuration = infrastructure.PsetConfiguration(
        **base_transformers.noop(raw_data_model.oracle_pset_name, raw_data_model, field_name='name'),
        **base_transformers.make_integer(
            raw_data_model.oracle_pset_size_value,
            raw_data_model,
            field_name='max',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(pset_configuration, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        _reliability=29,
        **base_transformers.make_integer(
            raw_data_model.oracle_capped_cpus,
            raw_data_model,
            field_name='capped_cpus',
            allow_none=True,
        ),
        **base_transformers.make_lowercase(
            raw_data_model.machine_name,
            raw_data_model,
            field_name='zone_name',
        ),
    )
    base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    zone_pool_configuration = infrastructure.ZonePoolConfiguration()
    base_loaders.store_transformed_model(zone_pool_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        solaris_server_component,
        relations.IsOn(),
        host_abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        solaris_server_component,
        relations.Manages(),
        zone_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        solaris_server_component,
        relations.Manages(),
        host_zone_config,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        solaris_server_component,
        relations.Manages(),
        pset_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_zone_config,
        relations.RefersTo(),
        host_abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        zone_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        zone_configuration,
        relations.PointsTo(),
        zone_pool_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        zone_pool_configuration,
        relations.PointsTo(),
        pset_configuration,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            host_abstract_machine,
            host_zone_config,
            solaris_server_component,
            pset_configuration,
            zone_configuration,
            zone_pool_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_global_solaris_zone(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    physical_machine = store_physical(raw_data_model, db_handler)

    pset_configuration = infrastructure.PsetConfiguration(
        **base_transformers.noop(raw_data_model.oracle_pset_name, raw_data_model, field_name='name'),
        **base_transformers.make_integer(
            raw_data_model.oracle_pset_size_value,
            raw_data_model,
            field_name='max',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(pset_configuration, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        zone_name='global',
        **base_transformers.make_integer(
            raw_data_model.oracle_capped_cpus,
            raw_data_model,
            field_name='capped_cpus',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    zone_pool_configuration = infrastructure.ZonePoolConfiguration()
    base_loaders.store_transformed_model(zone_pool_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.Manages(),
        zone_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.Manages(),
        pset_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        zone_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        zone_configuration,
        relations.PointsTo(),
        zone_pool_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        zone_pool_configuration,
        relations.PointsTo(),
        pset_configuration,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            physical_machine,
            pset_configuration,
            zone_configuration,
            zone_pool_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_non_primary_domain(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    ldom_component = infrastructure.SoftwareComponent(
        **base_transformers.noop(raw_data_model.ldom_ldom_manager_version, raw_data_model, field_name='version'),
        name='ldom manager',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(ldom_component, raw_data_model, db_handler=db_handler)

    ldom_configuration = infrastructure.LdomConfiguration(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **base_transformers.noop(raw_data_model.ldom_ldom_max_cores, raw_data_model, field_name='max_cores'),
    )
    base_loaders.store_transformed_model(ldom_configuration, raw_data_model, db_handler=db_handler)

    primary_ldom_configuration = infrastructure.LdomConfiguration(
        name='primary',
    )
    base_loaders.store_transformed_model(primary_ldom_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        ldom_component,
        relations.IsOn(),
        host_abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ldom_component,
        relations.Manages(),
        ldom_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ldom_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        primary_ldom_configuration,
        relations.RefersTo(),
        host_abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ldom_component,
        relations.Manages(),
        primary_ldom_configuration,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            host_abstract_machine,
            ldom_component,
            ldom_configuration,
            primary_ldom_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_primary_domain(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    physical_machine = store_physical(raw_data_model, db_handler)

    ldom_component = infrastructure.SoftwareComponent(
        **base_transformers.noop(raw_data_model.ldom_ldom_manager_version, raw_data_model, field_name='version'),
        name='ldom manager',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(ldom_component, raw_data_model, db_handler=db_handler)

    ldom_configuration = infrastructure.LdomConfiguration(
        name='primary',
        **base_transformers.noop(raw_data_model.ldom_ldom_max_cores, raw_data_model, field_name='max_cores'),
    )
    base_loaders.store_transformed_model(ldom_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ldom_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ldom_component,
        relations.Manages(),
        ldom_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ldom_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            physical_machine,
            ldom_component,
            ldom_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_virtual_integrity_vm(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **transformers.process_domain(raw_data_model.domain, raw_data_model),
        **base_transformers.make_integer(
            raw_data_model.hpux_vpar,
            raw_data_model,
            field_name='number_of_logical_processors',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **transformers.lookup_operating_system(raw_data_model.os, raw_data_model),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    ghost_ivm_configuration = infrastructure.IvmConfiguration(_reliability=0)
    base_loaders.store_transformed_model(ghost_ivm_configuration, raw_data_model, db_handler=db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    integrity_vm_component = infrastructure.SoftwareComponent(
        type=SoftwareComponentType.OTHER,
        name='integrity virtual machine',
        publisher='hewlett packard',
    )
    base_loaders.store_transformed_model(integrity_vm_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ghost_ivm_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        integrity_vm_component,
        relations.IsOn(),
        host_abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        integrity_vm_component,
        relations.Manages(),
        ghost_ivm_configuration,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            ghost_ivm_configuration,
            host_abstract_machine,
            integrity_vm_component,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_virtual_npar(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **transformers.process_domain(raw_data_model.domain, raw_data_model),
        **base_transformers.make_integer(
            raw_data_model.hpux_npar,
            raw_data_model,
            field_name='number_of_logical_processors',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(_reliability=0)
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **transformers.lookup_operating_system(raw_data_model.os, raw_data_model),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    ghost_npar_configuration = infrastructure.NparConfiguration(_reliability=0)
    base_loaders.store_transformed_model(ghost_npar_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ghost_npar_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            physical_machine,
            operating_system,
            ghost_npar_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)


def machine_completeness_virtual_vpar(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **transformers.process_domain(raw_data_model.domain, raw_data_model),
        **base_transformers.make_integer(
            raw_data_model.hpux_vpar,
            raw_data_model,
            field_name='number_of_logical_processors',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **transformers.lookup_operating_system(raw_data_model.os, raw_data_model),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    ghost_vpar_configuration = infrastructure.VparConfiguration(_reliability=0)
    base_loaders.store_transformed_model(ghost_vpar_configuration, raw_data_model, db_handler=db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    vpar_component = infrastructure.SoftwareComponent(
        name='vpar application software',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(vpar_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ghost_vpar_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vpar_component,
        relations.IsOn(),
        host_abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        vpar_component,
        relations.Manages(),
        ghost_vpar_configuration,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            ghost_vpar_configuration,
            host_abstract_machine,
            vpar_component,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(abstract_machine, data_by_field['env'], raw_data_model, db_handler=db_handler)
