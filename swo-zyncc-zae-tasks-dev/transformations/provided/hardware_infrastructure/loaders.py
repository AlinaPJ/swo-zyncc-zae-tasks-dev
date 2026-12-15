# %%
from zae_data_models import infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from transformations import base_loaders, base_transformers
from transformations.provided.hardware_infrastructure import transformers


def store_host_and_os(raw_data_model, db_handler=db, entry_type=None):
    """Transform and save AbstractMachine and SoftwareComponent data.

    Also save relation between those two and return them.

    """
    abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **transformers.process_domain(raw_data_model.domain_name, raw_data_model),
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
    elif entry_type == 'solaris_zone' and operating_system.name is None:
        operating_system = infrastructure.SoftwareComponent(
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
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


def store_host_os_and_hypervisor(raw_data_model, db_handler=db):
    """Save AbstractMachine and SoftwareComponent data plus a generic hypervisor running on the machine."""
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)

    hypervisor = infrastructure.SoftwareComponent(
        name='generic hypervisor',
        type=SoftwareComponentType.OTHER,
        _reliability=25,
    )
    base_loaders.store_transformed_model(hypervisor, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        hypervisor,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )

    return abstract_machine, operating_system, hypervisor


def store_physical(raw_data_model, db_handler=db, return_cpu=False):
    """Transform and save PhysicalMachine and Cpu data.

    Also save relation between those two and return the PhysicalMachine.

    """
    physical_machine = tangible.PhysicalMachine(
        **transformers.lookup_physical_machine_vendor(raw_data_model.manufacturer, raw_data_model),
        **transformers.lookup_physical_machine_model(raw_data_model.server_model, raw_data_model),
        **base_transformers.make_integer(
            raw_data_model.number_of_sockets_occupied,
            raw_data_model,
            field_name='number_of_cpus',
            allow_none=True,
        ),
        **base_transformers.make_integer(
            raw_data_model.number_of_sockets,
            raw_data_model,
            field_name='number_of_sockets',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **transformers.lookup_cpu_model(raw_data_model.cpu_info, raw_data_model),
        **transformers.total_number_of_cores(raw_data_model),
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)

    if not return_cpu:
        return physical_machine
    else:
        return physical_machine, cpu


def store_virtual_configuration(raw_data_model, db_handler=db):
    virtual_configuration = infrastructure.VirtualConfiguration(
        **base_transformers.make_lowercase(
            raw_data_model.data_center,
            raw_data_model,
            field_name='datacenter_name',
            allow_none=True,
        ),
        **base_transformers.make_lowercase(
            raw_data_model.cluster_pool,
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
        **base_transformers.process_host_name(raw_data_model.vcenter_server_name, raw_data_model, allow_none=True),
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


def hardware_infrastructure_physical_machine(merged_data, data_by_field, raw_data_model, db_handler=db):
    physical_machine, cpu = store_physical(raw_data_model, db_handler, return_cpu=True)
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)

    base_loaders.save_relation_if_models_exist(
        abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )

    for key, value in transformers.numa_nodes(raw_data_model.numa_nodes, raw_data_model).items():
        numa_node_model = tangible.NumaNode(
            node_number=key,
            **value,
        )
        base_loaders.store_transformed_model(numa_node_model, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            cpu,
            relations.Has(),
            numa_node_model,
            db_handler=db_handler,
        )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            physical_machine,
            cpu,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_generic_host(merged_data, data_by_field, raw_data_model, db_handler=db):
    physical_machine = store_physical(raw_data_model, db_handler)
    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)
    generic_virtual_configuration = infrastructure.GenericVirtualConfiguration()
    base_loaders.store_transformed_model(generic_virtual_configuration, raw_data_model, db_handler=db_handler)
    abstract_machine, operating_system, hypervisor = store_host_os_and_hypervisor(raw_data_model, db_handler)

    base_loaders.save_relation_if_models_exist(
        hypervisor,
        relations.Has(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hypervisor,
        relations.Has(),
        generic_virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        generic_virtual_configuration,
        relations.IsA(),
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
            physical_machine,
            hypervisor,
            virtual_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_lpar(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)

    physical_machine = tangible.PhysicalMachine(
        **base_transformers.noop(raw_data_model.host_server_name, raw_data_model, field_name='serial_number'),
        **transformers.lookup_physical_machine_vendor(raw_data_model.manufacturer, raw_data_model),
        **transformers.lookup_physical_machine_model(raw_data_model.server_model, raw_data_model),
        **base_transformers.make_integer(
            raw_data_model.number_of_sockets,
            raw_data_model,
            field_name='number_of_sockets',
            allow_none=True,
        ),
        **base_transformers.make_integer(
            raw_data_model.number_of_sockets_occupied,
            raw_data_model,
            field_name='number_of_cpus',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu_pool_configuration = infrastructure.CpuPoolConfiguration(
        **base_transformers.make_integer(
            raw_data_model.cluster_pool,
            raw_data_model,
            field_name='id',
            allow_none=True,
        ),
    )
    if raw_data_model.total_cores and '.' in raw_data_model.total_cores:
        # Assuming mode = 'capped' to trigger the right flow in license calculations
        lpar_configuration = infrastructure.LparConfiguration(
            **base_transformers.make_float(
                raw_data_model.total_cores,
                raw_data_model,
                field_name='entitled_capacity',
            ),
            mode='capped',
            type='dedicated',
            online_virtual_cpus=100_000,
        )
    else:
        lpar_configuration = infrastructure.LparConfiguration(
            **base_transformers.make_integer(
                raw_data_model.total_cores,
                raw_data_model,
                field_name='online_virtual_cpus',
                allow_none=True,
            ),
            mode='uncapped',
            type='shared-smt',
            entitled_capacity=100_000,
        )
    base_loaders.store_transformed_model(lpar_configuration, raw_data_model, db_handler=db_handler)
    base_loaders.store_transformed_model(cpu_pool_configuration, raw_data_model, db_handler=db_handler)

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

    if raw_data_model.cluster_pool:
        cpu_pool_configuration = infrastructure.CpuPoolConfiguration(
            **base_transformers.make_integer(
                raw_data_model.cluster_pool,
                raw_data_model,
                field_name='id',
            ),
        )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            physical_machine,
            lpar_configuration,
            cpu_pool_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_physical_lpar(merged_data, data_by_field, raw_data_model, db_handler=db):
    physical_machine = tangible.PhysicalMachine(
        **base_transformers.noop(raw_data_model.machine_name.strip(), raw_data_model, field_name='serial_number'),
        **transformers.lookup_physical_machine_vendor(raw_data_model.manufacturer, raw_data_model),
        **transformers.lookup_physical_machine_model(raw_data_model.server_model, raw_data_model),
        **base_transformers.make_integer(
            raw_data_model.number_of_sockets,
            raw_data_model,
            field_name='number_of_sockets',
            allow_none=True,
        ),
        **base_transformers.make_integer(
            raw_data_model.number_of_sockets_occupied,
            raw_data_model,
            field_name='number_of_cpus',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    if not raw_data_model.cpu_info and raw_data_model.core_factor:
        cpu = tangible.Cpu(
            manufacturer='dummy_processor',
            family=raw_data_model.core_factor,
            **transformers.total_number_of_cores(raw_data_model),
        )
    else:
        cpu = tangible.Cpu(
            **transformers.lookup_cpu_model(raw_data_model.cpu_info, raw_data_model),
            **transformers.total_number_of_cores(raw_data_model),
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


def hardware_infrastructure_lpar_cpu_pool(merged_data, data_by_field, raw_data_model, db_handler=db):
    physical_machine = tangible.PhysicalMachine(
        **base_transformers.noop(raw_data_model.machine_name.strip(), raw_data_model, field_name='serial_number'),
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu_pool_configuration = infrastructure.CpuPoolConfiguration(
        **base_transformers.make_integer(
            raw_data_model.cluster_pool,
            raw_data_model,
            field_name='id',
        ),
        **base_transformers.make_integer(
            raw_data_model.total_cores,
            raw_data_model,
            field_name='active_cpus',
            allow_none=True,
        ),
    )
    base_loaders.store_transformed_model(cpu_pool_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        cpu_pool_configuration,
        relations.RefersTo(),
        physical_machine,
        db_handler=db_handler,
    )


def hardware_infrastructure_cloud(merged_data, data_by_field, raw_data_model, db_handler=db):
    cloud_instance_kwargs = transformers.lookup_cloud_instance_type(raw_data_model.server_model, raw_data_model)
    cloud_vcpus_kwargs = base_transformers.make_integer(
        raw_data_model.total_cores,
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
            **transformers.process_domain(raw_data_model.domain_name, raw_data_model),
            number_of_logical_processors=cloud_instance_kwargs['number_of_logical_processors'],
        )
    else:
        abstract_machine = infrastructure.AbstractMachine(
            **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
            **transformers.process_domain(raw_data_model.domain_name, raw_data_model),
            **cloud_vcpus_kwargs,
        )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **transformers.lookup_operating_system(raw_data_model.os, raw_data_model),
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    cloud_instance_kwargs.pop('number_of_logical_processors', None)

    cloud_configuration = infrastructure.CloudConfiguration(
        **transformers.lookup_cloud_provider(raw_data_model.manufacturer, raw_data_model),
        **cloud_instance_kwargs,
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
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_virtual_vmware(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)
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

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            vcenter_server_component,
            virtual_configuration,
            vmware_virtual_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_esxi_host(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    abstract_machine, operating_system = store_host_and_os(
        raw_data_model,
        db_handler=db_handler,
        entry_type='physical_esxi',
    )
    physical_machine = store_physical(raw_data_model, db_handler)
    vcenter_server_component = store_vcenter(raw_data_model, db_handler)
    # TODO: handling standalone ESXi hosts
    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)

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
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_virtual_ovm(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)

    ghost_virtual_configuration = infrastructure.VirtualConfiguration(_reliability=0)
    base_loaders.store_transformed_model(ghost_virtual_configuration, raw_data_model, db_handler=db_handler)

    if raw_data_model.host_server_name:
        host_abstract_machine = infrastructure.AbstractMachine(
            **base_transformers.process_host_name(raw_data_model.host_server_name, raw_data_model, allow_none=True),
        )
        base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

        vm_server_server_component = infrastructure.SoftwareComponent(
            publisher='oracle',
            name='oracle vm manager',
            type=SoftwareComponentType.OTHER,
        )
        base_loaders.store_transformed_model(vm_server_server_component, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            vm_server_server_component,
            relations.IsOn(),
            host_abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            vm_server_server_component,
            relations.Manages(),
            ghost_virtual_configuration,
            db_handler=db_handler,
        )

    ovm_configuration = infrastructure.OvmConfiguration(
        **base_transformers.noop(raw_data_model.total_cores, raw_data_model, field_name='cpu_affinity'),
    )
    base_loaders.store_transformed_model(ovm_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ghost_virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ovm_configuration,
        relations.IsA(),
        ghost_virtual_configuration,
        db_handler=db_handler,
    )

    if raw_data_model.host_server_name:
        base_loaders.tag_transformed_records(
            [
                abstract_machine,
                operating_system,
                ghost_virtual_configuration,
                host_abstract_machine,
                vm_server_server_component,
                ovm_configuration,
            ],
            data_by_field['bu_location'],
            raw_data_model,
            db_handler=db_handler,
        )
    else:
        base_loaders.tag_transformed_records(
            [
                abstract_machine,
                operating_system,
                ghost_virtual_configuration,
                ovm_configuration,
            ],
            data_by_field['bu_location'],
            raw_data_model,
            db_handler=db_handler,
        )
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_physical_ovm(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    physical_machine = store_physical(raw_data_model, db_handler)

    vm_server_server_component = infrastructure.SoftwareComponent(
        publisher='oracle',
        name='oracle vm manager',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(vm_server_server_component, raw_data_model, db_handler=db_handler)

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

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            physical_machine,
            vm_server_server_component,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_virtual_hyperv(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)

    hyperv_configuration = infrastructure.HypervConfiguration()
    base_loaders.store_transformed_model(hyperv_configuration, raw_data_model, db_handler=db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host_server_name, raw_data_model, allow_none=True),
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
        hyperv_configuration,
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
        hyper_v_software,
        relations.Has(),
        hyperv_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hyperv_configuration,
        relations.IsA(),
        virtual_configuration,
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
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_physical_hyperv(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    physical_machine = store_physical(raw_data_model, db_handler)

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
        hyper_v_software,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            physical_machine,
            hyper_v_software,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_virtual_olkvm(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)

    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host_server_name, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    host_software_component = infrastructure.SoftwareComponent(
        name='linux',
        publisher='oracle',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(host_software_component, raw_data_model, db_handler=db_handler)

    kvm_configuration = infrastructure.KvmConfiguration(
        **base_transformers.noop(raw_data_model.total_cores, raw_data_model, field_name='cpu_affinity'),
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
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )
    if raw_data_model.cluster_pool is not None:
        base_loaders.tag_transformed_record(
            host_abstract_machine,
            data_by_field['cluster'],
            raw_data_model,
            db_handler=db_handler,
        )


def hardware_infrastructure_physical_olkvm(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    physical_machine, cpu = store_physical(raw_data_model, db_handler, return_cpu=True)

    if (
        operating_system.name == 'linux'
        and operating_system.publisher == 'oracle'
        and operating_system.type == SoftwareComponentType.OPERATING_SYSTEM
    ):
        host_software_component = operating_system
    else:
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

    for key, value in transformers.numa_nodes(raw_data_model.numa_nodes, raw_data_model).items():
        numa_node_model = tangible.NumaNode(
            node_number=key,
            **value,
        )
        base_loaders.store_transformed_model(numa_node_model, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            cpu,
            relations.Has(),
            numa_node_model,
            db_handler=db_handler,
        )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            physical_machine,
            cpu,
            host_software_component,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )
    if raw_data_model.cluster_pool is not None:
        base_loaders.tag_transformed_record(
            abstract_machine,
            data_by_field['cluster'],
            raw_data_model,
            db_handler=db_handler,
        )


def hardware_infrastructure_non_global_solaris_zone(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host_server_name, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    solaris_server_component = infrastructure.SoftwareComponent(
        name='sunos',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(solaris_server_component, raw_data_model, db_handler=db_handler)

    pset_configuration = infrastructure.PsetConfiguration(
        **transformers.zone_capping_or_pset_capping(
            raw_data_model.total_cores,
            raw_data_model,
            configuration_type='pset',
        ),
    )
    base_loaders.store_transformed_model(pset_configuration, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        **transformers.zone_capping_or_pset_capping(
            raw_data_model.total_cores,
            raw_data_model,
            configuration_type='zone',
        ),
        **base_transformers.noop(raw_data_model.machine_name, raw_data_model, field_name='zone_name'),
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
            host_abstract_machine,
            solaris_server_component,
            pset_configuration,
            zone_configuration,
            zone_pool_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_global_solaris_zone(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(
        raw_data_model,
        db_handler=db_handler,
        entry_type='solaris_zone',
    )
    physical_machine = store_physical(raw_data_model, db_handler)

    pset_configuration = infrastructure.PsetConfiguration()
    base_loaders.store_transformed_model(pset_configuration, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        zone_name='global',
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
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_global_solaris_zone_primary_domain(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    abstract_machine, operating_system = store_host_and_os(
        raw_data_model,
        db_handler=db_handler,
        entry_type='solaris_zone',
    )
    physical_machine = store_physical(raw_data_model, db_handler)

    pset_configuration = infrastructure.PsetConfiguration()
    base_loaders.store_transformed_model(pset_configuration, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        zone_name='global',
    )
    base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    zone_pool_configuration = infrastructure.ZonePoolConfiguration()
    base_loaders.store_transformed_model(zone_pool_configuration, raw_data_model, db_handler=db_handler)

    ldom_component = infrastructure.SoftwareComponent(
        name='ldom manager',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(ldom_component, raw_data_model, db_handler=db_handler)

    ldom_configuration = infrastructure.LdomConfiguration(
        name='primary',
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
            ldom_component,
            ldom_configuration,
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
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_global_solaris_zone_non_primary_domain(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    abstract_machine, operating_system = store_host_and_os(
        raw_data_model,
        db_handler=db_handler,
        entry_type='solaris_zone',
    )

    pset_configuration = infrastructure.PsetConfiguration()
    base_loaders.store_transformed_model(pset_configuration, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        zone_name='global',
    )
    base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    zone_pool_configuration = infrastructure.ZonePoolConfiguration()
    base_loaders.store_transformed_model(zone_pool_configuration, raw_data_model, db_handler=db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host_server_name, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    ldom_component = infrastructure.SoftwareComponent(
        name='ldom manager',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(ldom_component, raw_data_model, db_handler=db_handler)

    ldom_configuration = infrastructure.LdomConfiguration(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **base_transformers.noop(raw_data_model.total_cores, raw_data_model, field_name='max_cores'),
        cpu='whole-core',
    )
    base_loaders.store_transformed_model(ldom_configuration, raw_data_model, db_handler=db_handler)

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
            host_abstract_machine,
            ldom_component,
            ldom_configuration,
            pset_configuration,
            zone_configuration,
            zone_pool_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_non_global_solaris_zone_primary_domain(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    abstract_machine, operating_system = store_host_and_os(
        raw_data_model,
        db_handler=db_handler,
        entry_type='solaris_zone',
    )

    pset_configuration = infrastructure.PsetConfiguration(
        **transformers.zone_capping_or_pset_capping(
            raw_data_model.total_cores,
            raw_data_model,
            configuration_type='pset',
        ),
    )
    base_loaders.store_transformed_model(pset_configuration, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        **transformers.zone_capping_or_pset_capping(
            raw_data_model.total_cores,
            raw_data_model,
            configuration_type='zone',
        ),
        **base_transformers.noop(raw_data_model.machine_name, raw_data_model, field_name='zone_name'),
    )
    base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    zone_pool_configuration = infrastructure.ZonePoolConfiguration()
    base_loaders.store_transformed_model(zone_pool_configuration, raw_data_model, db_handler=db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host_server_name, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    solaris_server_component = infrastructure.SoftwareComponent(
        name='sunos',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(solaris_server_component, raw_data_model, db_handler=db_handler)

    ldom_configuration = infrastructure.LdomConfiguration(
        name='primary',
    )
    base_loaders.store_transformed_model(ldom_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        ldom_configuration,
        relations.RefersTo(),
        abstract_machine,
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
        relations.IsOn(),
        host_abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        solaris_server_component,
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
            pset_configuration,
            zone_configuration,
            zone_pool_configuration,
            host_abstract_machine,
            solaris_server_component,
            ldom_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_non_global_solaris_zone_non_primary_domain(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
):
    abstract_machine, operating_system = store_host_and_os(
        raw_data_model,
        db_handler=db_handler,
        entry_type='solaris_zone',
    )

    pset_configuration = infrastructure.PsetConfiguration(
        **transformers.zone_capping_or_pset_capping(
            raw_data_model.total_cores,
            raw_data_model,
            configuration_type='pset',
        ),
    )
    base_loaders.store_transformed_model(pset_configuration, raw_data_model, db_handler=db_handler)

    zone_configuration = infrastructure.ZoneConfiguration(
        **transformers.zone_capping_or_pset_capping(
            raw_data_model.total_cores,
            raw_data_model,
            configuration_type='zone',
        ),
        **base_transformers.noop(raw_data_model.machine_name, raw_data_model, field_name='zone_name'),
    )
    base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    zone_pool_configuration = infrastructure.ZonePoolConfiguration()
    base_loaders.store_transformed_model(zone_pool_configuration, raw_data_model, db_handler=db_handler)

    solaris_server_component = infrastructure.SoftwareComponent(
        name='sunos',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(solaris_server_component, raw_data_model, db_handler=db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host_server_name, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    # TODO: ensure total_cores is not abused for LDOM AND Zones
    ldom_kwargs = transformers.zone_capping_or_pset_capping(
        raw_data_model.total_cores,
        raw_data_model,
        configuration_type='ldom',
    )

    if 'max_cores' in ldom_kwargs:
        ldom_kwargs['cpu'] = 'whole-core'

    ldom_configuration = infrastructure.LdomConfiguration(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **ldom_kwargs,
    )
    base_loaders.store_transformed_model(ldom_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        ldom_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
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
            pset_configuration,
            zone_configuration,
            zone_pool_configuration,
            solaris_server_component,
            host_abstract_machine,
            ldom_configuration,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_non_primary_domain(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host_server_name, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)

    ldom_component = infrastructure.SoftwareComponent(
        name='ldom manager',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(ldom_component, raw_data_model, db_handler=db_handler)

    ldom_configuration = infrastructure.LdomConfiguration(
        **base_transformers.process_host_name(raw_data_model.machine_name, raw_data_model),
        **base_transformers.noop(raw_data_model.total_cores, raw_data_model, field_name='max_cores'),
        cpu='whole-core',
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
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_primary_domain(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    physical_machine = store_physical(raw_data_model, db_handler)

    ldom_component = infrastructure.SoftwareComponent(
        name='ldom manager',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(ldom_component, raw_data_model, db_handler=db_handler)

    ldom_configuration = infrastructure.LdomConfiguration(
        name='primary',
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
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_virtual_unknown_technology(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine, operating_system = store_host_and_os(raw_data_model, db_handler)
    virtual_configuration = store_virtual_configuration(raw_data_model, db_handler)
    generic_virtual_configuration = infrastructure.GenericVirtualConfiguration(
        **base_transformers.make_integer(
            raw_data_model.total_cores,
            raw_data_model,
            field_name='allocated_cores',
            allow_none=True,
        ),
        **base_transformers.noop(
            raw_data_model.type_of_virtualization,
            raw_data_model,
            field_name='oracle_classification',
        ),
    )
    base_loaders.store_transformed_model(generic_virtual_configuration, raw_data_model, db_handler=db_handler)

    hypervisor = infrastructure.SoftwareComponent(
        name='generic hypervisor',
        type=SoftwareComponentType.OTHER,
        _reliability=25,
    )
    base_loaders.store_transformed_model(hypervisor, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        hypervisor,
        relations.Has(),
        generic_virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        hypervisor,
        relations.Has(),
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

    host_abstract_machine = infrastructure.AbstractMachine(
        **base_transformers.process_host_name(raw_data_model.host_server_name, raw_data_model, allow_none=True),
    )
    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        hypervisor,
        relations.IsOn(),
        host_abstract_machine,
        db_handler=db_handler,
    )

    base_loaders.tag_transformed_records(
        [
            abstract_machine,
            operating_system,
            virtual_configuration,
            generic_virtual_configuration,
            host_abstract_machine,
            hypervisor,
        ],
        data_by_field['bu_location'],
        raw_data_model,
        db_handler=db_handler,
    )
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )


def hardware_infrastructure_unknown_technology(merged_data, data_by_field, raw_data_model, db_handler=db):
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
    base_loaders.tag_transformed_record(
        abstract_machine,
        data_by_field['environment'],
        raw_data_model,
        db_handler=db_handler,
    )
