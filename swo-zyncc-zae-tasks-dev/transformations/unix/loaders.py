# %%
from zae_data_models import infrastructure, relations, tangible, unix
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from transformations import base_loaders
from transformations.exceptions import ValidationError
from transformations.utils import get_from_same_evidence_set


def xmvcpulist_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    """Xm vcpu list suggests that abstract machines (uuid's) actually run on physical host where this was found."""
    machine = infrastructure.AbstractMachine(
        _reliability=49,
        **data_by_field['name'],
        number_of_logical_processors=merged_data['number_of_logical_processors'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    ovm_configuration = infrastructure.OvmConfiguration(_reliability=40)
    base_loaders.store_transformed_model(ovm_configuration, raw_data_model, db_handler=db_handler)

    if 'migrate_vm' in merged_data:
        virtual_configuration = infrastructure.VirtualConfiguration(cluster_name=merged_data['migrate_vm'])
    else:
        virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(
        **data_by_field['_id'],
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        name='oracle vm manager',
        publisher='oracle',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        ovm_configuration,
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


def vmcfg_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    """vm.cfg indicates that a virtual machine is configured on a host."""
    if merged_data['vm_name'] == 'oakdom1':
        machine = infrastructure.AbstractMachine(
            **data_by_field['name'],
            **data_by_field['ovm_simple_name'],
            **data_by_field['vcpus'],
            uuid=merged_data['uuid'],
        )
    else:
        machine = infrastructure.AbstractMachine(
            _reliability=25,
            **data_by_field['ovm_simple_name'],
            **data_by_field['vcpus'],
            uuid=merged_data['uuid'],
        )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    if 'migrate_vm' in merged_data:
        virtual_configuration = infrastructure.VirtualConfiguration(cluster_name=merged_data['migrate_vm'])
    else:
        virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    ovm_configuration = infrastructure.OvmConfiguration(
        **data_by_field['cpus'],
    )
    base_loaders.store_transformed_model(ovm_configuration, raw_data_model, db_handler=db_handler)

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


def xminfo_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['host'],
        **data_by_field['nr_cpus'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        **data_by_field['release'],
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['nr_nodes'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['cores_per_socket'],
        **data_by_field['threads_per_core'],
        **data_by_field['cpu_mhz'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def zonename_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        vm_name=merged_data['zone_name'],
        _reliability=40,
    )

    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    current_zone = infrastructure.ZoneConfiguration(**merged_data)
    base_loaders.store_transformed_model(current_zone, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(current_zone, relations.RefersTo(), machine, db_handler=db_handler)


def zoneadm_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['zonename'],
        _reliability=40,
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    (zone_name,) = data_by_field['zonename'].values()
    current_zone = infrastructure.ZoneConfiguration(
        zone_name=zone_name,
        **data_by_field['zone_id'],
    )
    base_loaders.store_transformed_model(current_zone, raw_data_model, db_handler=db_handler)

    solaris_server_component = infrastructure.SoftwareComponent(
        name='sunos',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(solaris_server_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(current_zone, relations.RefersTo(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        solaris_server_component,
        relations.Manages(),
        current_zone,
        db_handler=db_handler,
    )

    if raw_data_model.zonename.lower() == 'global':
        base_loaders.save_relation_if_models_exist(
            solaris_server_component,
            relations.IsOn(),
            machine,
            db_handler=db_handler,
        )


def zonecfg_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    zone_configuration = infrastructure.ZoneConfiguration(
        **data_by_field['zonename'],
        **data_by_field['_id'],
    )
    base_loaders.store_transformed_model(zone_configuration, raw_data_model, db_handler=db_handler)

    if data_by_field['pool']:
        zone_pool_configuration = infrastructure.ZonePoolConfiguration(
            **data_by_field['pool'],
        )
        base_loaders.store_transformed_model(zone_pool_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            zone_configuration,
            relations.PointsTo(),
            zone_pool_configuration,
            db_handler=db_handler,
        )
    else:
        zone_pool_configuration = infrastructure.ZonePoolConfiguration(
            pool_name='pool_default',
        )
        base_loaders.store_transformed_model(zone_pool_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            zone_configuration,
            relations.PointsTo(),
            zone_pool_configuration,
            db_handler=db_handler,
        )


def pooladmpools_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    zone_pool_configuration = infrastructure.ZonePoolConfiguration(
        pool_name=merged_data['pool_name'],
    )
    base_loaders.store_transformed_model(zone_pool_configuration, raw_data_model, db_handler=db_handler)

    pset_configuration = infrastructure.PsetConfiguration(
        name=merged_data['pset_name'],
    )
    base_loaders.store_transformed_model(pset_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        zone_pool_configuration,
        relations.PointsTo(),
        pset_configuration,
        db_handler=db_handler,
    )


def virtinfo_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    # Create AbstractMachine (ghost) for the machine in this domain (LDOM)
    # Will be consolidated with the one from Uname
    machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    current_ldom = infrastructure.LdomConfiguration(**data_by_field['domain_name'])
    base_loaders.store_transformed_model(current_ldom, raw_data_model, db_handler=db_handler)

    ldom_manager = infrastructure.SoftwareComponent(
        name='ldom manager',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(ldom_manager, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(current_ldom, relations.RefersTo(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(ldom_manager, relations.Manages(), current_ldom, db_handler=db_handler)

    if raw_data_model.domain_name == 'primary':
        base_loaders.save_relation_if_models_exist(ldom_manager, relations.IsOn(), machine, db_handler=db_handler)
    else:
        # Create AbstractMachine for the machine in the control domain
        if raw_data_model.domain_control_name != 'Unknown':
            machine_from_control_domain = infrastructure.AbstractMachine(**data_by_field['domain_control_name'])
        elif raw_data_model.domain_control_name == 'Unknown':
            machine_from_control_domain = infrastructure.AbstractMachine(_reliability=5)
        base_loaders.store_transformed_model(machine_from_control_domain, raw_data_model, db_handler=db_handler)

        primary_ldom_configuration = infrastructure.LdomConfiguration(name='primary')
        base_loaders.store_transformed_model(primary_ldom_configuration, raw_data_model, db_handler=db_handler)

        physical_machine = tangible.PhysicalMachine(_reliability=0)
        base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

        cpu = tangible.Cpu(_reliability=0)
        base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            ldom_manager,
            relations.IsOn(),
            machine_from_control_domain,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            machine_from_control_domain,
            relations.IsOn(),
            physical_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            primary_ldom_configuration,
            relations.RefersTo(),
            machine_from_control_domain,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            ldom_manager,
            relations.Manages(),
            primary_ldom_configuration,
            db_handler=db_handler,
        )


def ldmv_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    ldom_manager = infrastructure.SoftwareComponent(
        name='ldom manager',
        type=SoftwareComponentType.OTHER,
        **merged_data,
    )
    base_loaders.store_transformed_model(ldom_manager, raw_data_model, db_handler=db_handler)


def ldm_list_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    current_ldom = infrastructure.LdomConfiguration(**data_by_field['name'])
    base_loaders.store_transformed_model(current_ldom, raw_data_model, db_handler=db_handler)

    ldom_manager = infrastructure.SoftwareComponent(
        name='ldom manager',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(ldom_manager, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(ldom_manager, relations.Manages(), current_ldom, db_handler=db_handler)

    if data_by_field['name']['name'] == 'primary':
        machine_from_control_domain = get_from_same_evidence_set(raw_data_model, unix.Uname)
        if len(machine_from_control_domain) == 1:
            machine = infrastructure.AbstractMachine(
                name=machine_from_control_domain[0].n.lower(),
                **data_by_field['vcpu'],
                _reliability=40,
            )
            base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

            physical_machine = tangible.PhysicalMachine(
                **data_by_field['_id']['physical_machine'],
            )
            base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

            cpu = tangible.Cpu(
                **data_by_field['_id']['cpu'],
            )
            base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                machine,
                relations.IsOn(),
                physical_machine,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(ldom_manager, relations.IsOn(), machine, db_handler=db_handler)
            base_loaders.save_relation_if_models_exist(
                physical_machine,
                relations.Contains(),
                cpu,
                db_handler=db_handler,
            )
        else:
            raise ValidationError('Multiple Uname records found for this evidence set.')
    else:
        machine = infrastructure.AbstractMachine(
            **data_by_field['name'],
            **data_by_field['vcpu'],
            _reliability=40,
        )
        base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(current_ldom, relations.RefersTo(), machine, db_handler=db_handler)


def ldm_list_resmgmt_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    if data_by_field['name']['name'] == 'primary':
        uname_machine = get_from_same_evidence_set(raw_data_model, unix.Uname)
        if len(uname_machine) == 1:
            machine = infrastructure.AbstractMachine(
                name=uname_machine[0].n.lower(),
                **data_by_field['_key'],
                _reliability=40,
            )
            base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)
    else:
        machine = infrastructure.AbstractMachine(
            **data_by_field['name'],
            **data_by_field['_key'],
            _reliability=40,
        )
        base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    ldom_configuration = infrastructure.LdomConfiguration(
        **data_by_field['name'],
        **data_by_field['_id'],
    )
    base_loaders.store_transformed_model(ldom_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(ldom_configuration, relations.RefersTo(), machine, db_handler=db_handler)


def store_abstract_machine_ghost_on_physical_machine(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(**merged_data)
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)


def dmidecode_type_1_virtual_information(merged_data, data_by_field, raw_data_model, db_handler=db):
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

    if raw_data_model.product_name == 'VMware Virtual Platform':
        vmware_configuration = infrastructure.VmwareVirtualConfiguration()
        base_loaders.store_transformed_model(vmware_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            vmware_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )
    elif raw_data_model.product_name == 'HVM domU':
        hvm_configuration = infrastructure.HvmVirtualConfiguration()
        base_loaders.store_transformed_model(hvm_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            hvm_configuration,
            relations.IsA(),
            virtual_configuration,
            db_handler=db_handler,
        )


def dmidecode_type_1_cloud_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    cloud_instance_kwargs = {
        **data_by_field['product_name'],
    }
    if 'number_of_logical_processors' in cloud_instance_kwargs:
        machine = infrastructure.AbstractMachine(
            _reliability=0,
            number_of_logical_processors=cloud_instance_kwargs['number_of_logical_processors'],
        )
    else:
        machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    cloud_instance_kwargs.pop('number_of_logical_processors', None)

    cloud_configuration = infrastructure.CloudConfiguration(**cloud_instance_kwargs)
    base_loaders.store_transformed_model(cloud_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        cloud_configuration,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )


def dmidecode_type_1_unknown_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)


def dmidecode_type_1_only_uuid(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        **data_by_field['uuid'],
        _reliability=0,
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)


def store_dmi_type4_decode_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    physical_machine = tangible.PhysicalMachine(
        number_of_sockets=merged_data['number_of_sockets'],
        number_of_cpus=merged_data['number_of_cpus'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    threads_per_core = None
    if (
        merged_data['number_of_cores']
        and merged_data['enabled_cores']
        and merged_data['number_of_cores'] != merged_data['enabled_cores']
        and merged_data['thread_count']
    ):
        threads_per_core = merged_data['thread_count'] // merged_data['enabled_cores']
    elif merged_data['number_of_cores'] and merged_data['thread_count']:
        threads_per_core = merged_data['thread_count'] // merged_data['number_of_cores']

    cpu = tangible.Cpu(
        _reliability=60,
        number_of_cores=merged_data['number_of_cores'],
        threads_per_core=threads_per_core,
        **data_by_field['manufacturer'],
        **data_by_field['current_speed'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)

    ghost_abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(ghost_abstract_machine, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        ghost_abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )

    if (
        merged_data['number_of_cores']
        and merged_data['enabled_cores']
        and merged_data['number_of_cores'] != merged_data['enabled_cores']
    ):
        cpu_configuration = infrastructure.CpuConfiguration(
            enabled_cores=merged_data['enabled_cores'],
        )
        base_loaders.store_transformed_model(cpu_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(cpu_configuration, relations.RefersTo(), cpu, db_handler=db_handler)


def store_cpuinfo(merged_data, data_by_field, raw_data_model, db_handler=db):
    physical_machine = tangible.PhysicalMachine(**data_by_field['physical_id'])
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )

    cpu = tangible.Cpu(
        _reliability=45,
        **data_by_field['vendor_id'],
        **data_by_field['cpu_mhz'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def store_cpuinfo_virtual(merged_data, data_by_field, raw_data_model, db_handler=db):
    # Store abstract machine with reliability 0 to allow consolidation in ghost busters whilst setting number_of_logical_processors reliability very low
    abstract_machine = infrastructure.AbstractMachine(
        _reliability=0,
        **data_by_field['_id'],
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)


def store_lparstat_configuration(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['node_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    lpar_configuration = infrastructure.LparConfiguration(
        **data_by_field['partition_name'],
        **data_by_field['partition_number'],
        **data_by_field['type'],
        **data_by_field['mode'],
        **data_by_field['entitled_capacity'],
        **data_by_field['online_virtual_cpus'],
    )
    base_loaders.store_transformed_model(lpar_configuration, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(_reliability=0)
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    if not raw_data_model.type.startswith('Dedicated'):
        cpu_pool_configuration = infrastructure.CpuPoolConfiguration(
            **data_by_field['shared_pool_id'],
            **data_by_field['active_cpus_in_pool'],
        )
        base_loaders.store_transformed_model(cpu_pool_configuration, raw_data_model, db_handler=db_handler)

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

    physical_configuration = infrastructure.PhysicalConfiguration(
        **data_by_field['active_physical_cpus_in_system'],
    )
    base_loaders.store_transformed_model(physical_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(lpar_configuration, relations.RefersTo(), machine, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        physical_machine,
        relations.Has(),
        physical_configuration,
        db_handler=db_handler,
    )


def store_prtconf_configuration(merged_data, data_by_field, raw_data_model, db_handler=db):
    physical_machine = tangible.PhysicalMachine(
        **data_by_field['system_model'],
        **data_by_field['machine_serial_number'],
        **data_by_field['_id']['physical_machine'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['processor_type'],
        **data_by_field['processor_clock_speed'],
        **data_by_field['_id']['cpu'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    physical_configuration = infrastructure.PhysicalConfiguration(
        **data_by_field['number_of_processors'],
    )
    base_loaders.store_transformed_model(physical_configuration, raw_data_model, db_handler=db_handler)

    lpar_configuration = infrastructure.LparConfiguration(
        **data_by_field['lpar_info'],
    )
    base_loaders.store_transformed_model(lpar_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        physical_machine,
        relations.Has(),
        physical_configuration,
        db_handler=db_handler,
    )

    # Link LparConfiguration and PhysicalMachine to a ghost AbstractMachine
    machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(lpar_configuration, relations.RefersTo(), machine, db_handler=db_handler)


def store_ps_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    for software in merged_data['software']:
        base_loaders.store_software_and_related(software, None, raw_data_model, db_handler=db_handler)


def store_virtual_prtdiag_configuration(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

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
        virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )


def prtdiag_cpu_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    cpu = tangible.Cpu(
        **data_by_field['cpu_implementation'],
        **data_by_field['frequency'],
        **data_by_field['_rev']['cpu'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['_rev']['physical_machine'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


# TODO: identify how to go about this for migration, abstract machine LPAR on 2 physicals?
def store_errpt_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    target_physical_machine = tangible.PhysicalMachine()
    base_loaders.store_transformed_model(target_physical_machine, raw_data_model, db_handler=db_handler)

    abstract_machine = infrastructure.AbstractMachine(
        **data_by_field['node_id'],
        _reliability=40,
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    lpar_configuration = infrastructure.LparConfiguration(
        partition_name=merged_data['name'],
    )
    base_loaders.store_transformed_model(lpar_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        lpar_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        abstract_machine,
        relations.IsOn(),
        target_physical_machine,
        db_handler=db_handler,
    )


def server_pool_servers_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(**merged_data)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    ovm_configuration = infrastructure.OvmConfiguration()
    base_loaders.store_transformed_model(ovm_configuration, raw_data_model, db_handler=db_handler)

    ovm_manager = infrastructure.SoftwareComponent(
        name='oracle vm manager',
        publisher='oracle',
        type=SoftwareComponentType.OTHER,
    )
    base_loaders.store_transformed_model(ovm_manager, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        ovm_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ovm_manager,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(ovm_manager, relations.IsOn(), abstract_machine, db_handler=db_handler)


def server_pool_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    virtual_configuration = infrastructure.VirtualConfiguration(**data_by_field['pool_alias'])
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    ovm_configuration = infrastructure.OvmConfiguration()
    base_loaders.store_transformed_model(ovm_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        ovm_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )

    for ip_address in data_by_field['pool_member_ip_list']:
        abstract_machine = infrastructure.AbstractMachine(ip_address=ip_address)
        base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

        ovm_manager = infrastructure.SoftwareComponent(
            name='oracle vm manager',
            publisher='oracle',
            type=SoftwareComponentType.OTHER,
        )
        base_loaders.store_transformed_model(ovm_manager, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            ovm_manager,
            relations.Manages(),
            virtual_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            ovm_manager,
            relations.IsOn(),
            abstract_machine,
            db_handler=db_handler,
        )


def ovs_agent_log_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(**data_by_field['line'])
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    ovm_configuration = infrastructure.OvmConfiguration()
    base_loaders.store_transformed_model(ovm_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        ovm_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )


def store_records_from_ora_pmon_ps(merged_data, data_by_field, raw_data_model, db_handler=db):
    db_instance = infrastructure.DbInstance(
        **data_by_field['command'],
    )
    base_loaders.store_transformed_model(db_instance, raw_data_model, db_handler=db_handler)

    # SoftwareComponent from ora_pmon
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


def store_machinfo_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['os_info_nodename'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(**data_by_field['os_info_release'])
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['platform_info_model'],
        **data_by_field['platform_info_machine_serial_number'],
        number_of_cpus=data_by_field['_id']['number_of_cpus'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['_id']['cpu_model'],
        **data_by_field['_id']['processor_speed'],
        number_of_cores=data_by_field['_id']['number_of_cores'],
        threads_per_core=data_by_field['_id']['threads_per_core'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def getconf_virtual_machine(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    if 'Integrity Virtual Machine' in raw_data_model.machine_model:
        # TODO: correct this to be IvmConfiguration IsA VirtualConfiguration?
        ivm_configuration = infrastructure.IvmConfiguration()
        base_loaders.store_transformed_model(ivm_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            ivm_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )
    elif 'Integrity Virtual Partition' in raw_data_model.machine_model:
        vpar_configuration = infrastructure.VparConfiguration()
        base_loaders.store_transformed_model(vpar_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            vpar_configuration,
            relations.RefersTo(),
            machine,
            db_handler=db_handler,
        )


def setboot_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(_reliability=10)
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(**merged_data)
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(machine, relations.IsOn(), physical_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def parstatus_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    physical_machine = tangible.PhysicalMachine(
        **data_by_field['serial_number'],
        **data_by_field['model'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    for key, value in data_by_field['_id'].items():
        if data_by_field['_key'] and data_by_field['_key']['npar'] == key:
            abstract_machine = infrastructure.AbstractMachine(**data_by_field['_rev'])
        else:
            abstract_machine = infrastructure.AbstractMachine(
                name=value['partition_name'],
                _reliability=30,
            )

        base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            abstract_machine,
            relations.IsOn(),
            physical_machine,
            db_handler=db_handler,
        )

        npar_configuration = infrastructure.NparConfiguration(
            **value,
            partition_number=key,
        )
        base_loaders.store_transformed_model(npar_configuration, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            npar_configuration,
            relations.RefersTo(),
            abstract_machine,
            db_handler=db_handler,
        )


def icapstatus_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    software_component = infrastructure.SoftwareComponent(
        type=SoftwareComponentType.OTHER,
        name='instant capacity client',
        **data_by_field['software_version'],
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['_key'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    if all(isinstance(key, int) for key in data_by_field['_id']):
        related_information = data_by_field['_id']

        for value in related_information.values():
            vpars = value.pop('vpars', {})

            name = next(
                (vpar['partition_name'] for vpar in vpars.values() if vpar['partition_number'] == 1),
                value['partition_name'],
            )
            npar_abstract_machine = infrastructure.AbstractMachine(
                name=name,
                _reliability=40,
            )
            base_loaders.store_transformed_model(npar_abstract_machine, raw_data_model, db_handler=db_handler)

            npar_configuration = infrastructure.NparConfiguration(
                **value,
                _reliability=40,
            )
            base_loaders.store_transformed_model(npar_configuration, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                npar_configuration,
                relations.RefersTo(),
                npar_abstract_machine,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                npar_abstract_machine,
                relations.IsOn(),
                physical_machine,
                db_handler=db_handler,
            )

            if vpars:
                vpar_software = infrastructure.SoftwareComponent(
                    type=SoftwareComponentType.OTHER,
                    name='vpar application software',
                )
                base_loaders.store_transformed_model(vpar_software, raw_data_model, db_handler=db_handler)

                for vpar in vpars.values():
                    if vpar['partition_number'] == 1:
                        vpar_configuration = infrastructure.VparConfiguration(**vpar)
                        base_loaders.store_transformed_model(vpar_configuration, raw_data_model, db_handler=db_handler)

                        base_loaders.save_relation_if_models_exist(
                            vpar_configuration,
                            relations.RefersTo(),
                            npar_abstract_machine,
                            db_handler=db_handler,
                        )
                        base_loaders.save_relation_if_models_exist(
                            vpar_software,
                            relations.Manages(),
                            vpar_configuration,
                            db_handler=db_handler,
                        )

                        base_loaders.save_relation_if_models_exist(
                            vpar_software,
                            relations.IsOn(),
                            npar_abstract_machine,
                            db_handler=db_handler,
                        )
                    else:
                        abstract_machine = infrastructure.AbstractMachine(
                            name=vpar['partition_name'],
                            _reliability=40,
                        )
                        base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

                        vpar_configuration = infrastructure.VparConfiguration(**vpar)
                        base_loaders.store_transformed_model(vpar_configuration, raw_data_model, db_handler=db_handler)

                        base_loaders.save_relation_if_models_exist(
                            vpar_configuration,
                            relations.RefersTo(),
                            abstract_machine,
                            db_handler=db_handler,
                        )
                        base_loaders.save_relation_if_models_exist(
                            vpar_software,
                            relations.Manages(),
                            vpar_configuration,
                            db_handler=db_handler,
                        )

                        if vpar['partition_number'] == 1:
                            base_loaders.save_relation_if_models_exist(
                                vpar_software,
                                relations.IsOn(),
                                abstract_machine,
                                db_handler=db_handler,
                            )
    else:
        related_information = data_by_field['_id']

        uname = related_information.pop('uname', None)
        abstract_machine = infrastructure.AbstractMachine(**uname)
        base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            abstract_machine,
            relations.IsOn(),
            physical_machine,
            db_handler=db_handler,
        )

        vpars = related_information.pop('vpars', None)
        if vpars:
            vpar_configuration = infrastructure.VparConfiguration(**vpars)
            base_loaders.store_transformed_model(vpar_configuration, raw_data_model, db_handler=db_handler)

            npar_configuration = infrastructure.NparConfiguration(**related_information)
            base_loaders.store_transformed_model(npar_configuration, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                npar_configuration,
                relations.RefersTo(),
                abstract_machine,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                software_component,
                relations.IsOn(),
                abstract_machine,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                vpar_configuration,
                relations.RefersTo(),
                abstract_machine,
                db_handler=db_handler,
            )
        else:
            npar_configuration = infrastructure.NparConfiguration(**related_information)
            base_loaders.store_transformed_model(npar_configuration, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                npar_configuration,
                relations.RefersTo(),
                abstract_machine,
                db_handler=db_handler,
            )
            base_loaders.save_relation_if_models_exist(
                software_component,
                relations.IsOn(),
                abstract_machine,
                db_handler=db_handler,
            )


def hpvmstatus_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    virtual_abstract_machine = infrastructure.AbstractMachine(
        name=merged_data['partition_name'],
        **data_by_field['virtual_machine_uuid'],
    )
    base_loaders.store_transformed_model(virtual_abstract_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(**data_by_field['operating_system'])
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        virtual_abstract_machine,
        db_handler=db_handler,
    )

    vm_type = data_by_field['_id'].pop('vm_type', None)
    machine_name_match = data_by_field['_id'].pop('machine_name_match', None)

    if machine_name_match:
        host_abstract_machine = infrastructure.AbstractMachine(_reliability=5)
    else:
        host_abstract_machine = infrastructure.AbstractMachine(_reliability=0)

    base_loaders.store_transformed_model(host_abstract_machine, raw_data_model, db_handler=db_handler)
    store_hpvmstatus_information(
        vm_type,
        virtual_abstract_machine,
        host_abstract_machine,
        data_by_field,
        raw_data_model,
        db_handler=db_handler,
    )


def store_hpvmstatus_information(
    vm_type,
    virtual_abstract_machine,
    host_abstract_machine,
    data_by_field,
    raw_data_model,
    db_handler,
):
    if vm_type == 'IVM':
        ivm_configuration = infrastructure.IvmConfiguration(
            **data_by_field['_id'],
            **data_by_field['virtual_machine_name'],
            **data_by_field['virtual_machine_id'],
        )
        base_loaders.store_transformed_model(ivm_configuration, raw_data_model, db_handler=db_handler)

        management_software = infrastructure.SoftwareComponent(
            type=SoftwareComponentType.OTHER,
            name='integrity virtual machine',
            publisher='hewlett packard',
        )
        base_loaders.store_transformed_model(management_software, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            management_software,
            relations.Manages(),
            ivm_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            management_software,
            relations.IsOn(),
            host_abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            ivm_configuration,
            relations.RefersTo(),
            virtual_abstract_machine,
            db_handler=db_handler,
        )
    elif vm_type == 'vPar':
        vpar_configuration = infrastructure.VparConfiguration(
            **data_by_field['_id'],
            **data_by_field['virtual_machine_name'],
            **data_by_field['virtual_machine_id'],
        )
        base_loaders.store_transformed_model(vpar_configuration, raw_data_model, db_handler=db_handler)

        management_software = infrastructure.SoftwareComponent(
            type=SoftwareComponentType.OTHER,
            name='vpar application software',
        )
        base_loaders.store_transformed_model(management_software, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            management_software,
            relations.Manages(),
            vpar_configuration,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            management_software,
            relations.IsOn(),
            host_abstract_machine,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            vpar_configuration,
            relations.RefersTo(),
            virtual_abstract_machine,
            db_handler=db_handler,
        )


def ioscan_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    physical_machine = tangible.PhysicalMachine(_reliability=0)
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(**merged_data)
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)


def icodstat_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(
        **data_by_field['system_id'],
        **data_by_field['unique_id'],
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    icod_software = infrastructure.SoftwareComponent(
        publisher='hp',
        name='instant capacity client',
        type=SoftwareComponentType.OTHER,
        **data_by_field['software_version'],
    )
    base_loaders.store_transformed_model(icod_software, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['serial_number'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    npar_configuration = infrastructure.NparConfiguration(
        _reliability=55,
        **data_by_field['local_hard_partition_total_processors'],
        **data_by_field['local_hard_partition_active_processors'],
    )
    base_loaders.store_transformed_model(npar_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(icod_software, relations.IsOn(), abstract_machine, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        npar_configuration,
        relations.RefersTo(),
        abstract_machine,
        db_handler=db_handler,
    )


def vparstatus_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        name=data_by_field['virtual_partition_name']['partition_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    vpar_configuration = infrastructure.VparConfiguration(
        **data_by_field['virtual_partition_name'],
        **data_by_field['virtual_partition_num']['partition_number'],
        **data_by_field['num_cpus'],
        **data_by_field['cpu_max'],
    )
    base_loaders.store_transformed_model(vpar_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(vpar_configuration, relations.RefersTo(), machine, db_handler=db_handler)

    # FIXME: This does not comply with ZAE methodologies. Each of the "related_vpar_machine"s should
    # undergo their own validation & transformation, and the relations between them should then be
    # created during ghostbusting & consolidation.
    # See corresponding comment in the associated transformer `virtual_partition_number`
    if (
        data_by_field['virtual_partition_num']['partition_number']
        and data_by_field['virtual_partition_num']['partition_number']['partition_number'] == 1
    ):
        vpar_software = infrastructure.SoftwareComponent(
            type=SoftwareComponentType.OTHER,
            name='vpar application software',
        )
        base_loaders.store_transformed_model(vpar_software, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(vpar_software, relations.IsOn(), machine, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            vpar_software,
            relations.Manages(),
            vpar_configuration,
            db_handler=db_handler,
        )

        for vpar_name, partition_name in data_by_field['virtual_partition_num']['related_vpars'].items():
            if vpar_name != data_by_field['virtual_partition_name']['partition_name']:
                related_vpar_machine = infrastructure.AbstractMachine(
                    name=vpar_name,
                )
                base_loaders.store_transformed_model(related_vpar_machine, raw_data_model, db_handler=db_handler)

                related_vpar_configuration = infrastructure.VparConfiguration(
                    **partition_name,
                )
                base_loaders.store_transformed_model(related_vpar_configuration, raw_data_model, db_handler=db_handler)

                base_loaders.save_relation_if_models_exist(
                    related_vpar_configuration,
                    relations.RefersTo(),
                    related_vpar_machine,
                    db_handler=db_handler,
                )
                base_loaders.save_relation_if_models_exist(
                    vpar_software,
                    relations.Manages(),
                    related_vpar_configuration,
                    db_handler=db_handler,
                )


def vparstatus_information_def(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        name=data_by_field['virtual_partition_name']['partition_name'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    vpar_configuration = infrastructure.VparConfiguration(
        **data_by_field['virtual_partition_name'],
        **data_by_field['virtual_partition_num']['partition_number'],
        **data_by_field['num_cpus'],
    )
    base_loaders.store_transformed_model(vpar_configuration, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(vpar_configuration, relations.RefersTo(), machine, db_handler=db_handler)

    if (
        data_by_field['virtual_partition_num']['partition_number']
        and data_by_field['virtual_partition_num']['partition_number']['partition_number'] == 1
    ):
        vpar_software = infrastructure.SoftwareComponent(
            type=SoftwareComponentType.OTHER,
            name='vpar application software',
        )
        base_loaders.store_transformed_model(vpar_software, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(vpar_software, relations.IsOn(), machine, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            vpar_software,
            relations.Manages(),
            vpar_configuration,
            db_handler=db_handler,
        )

        for vpar_name, partition_name in data_by_field['virtual_partition_num']['related_vpars'].items():
            if vpar_name != data_by_field['virtual_partition_name']['partition_name']:
                related_vpar_machine = infrastructure.AbstractMachine(
                    name=vpar_name,
                )
                base_loaders.store_transformed_model(related_vpar_machine, raw_data_model, db_handler=db_handler)

                related_vpar_configuration = infrastructure.VparConfiguration(
                    **partition_name,
                )
                base_loaders.store_transformed_model(related_vpar_configuration, raw_data_model, db_handler=db_handler)

                base_loaders.save_relation_if_models_exist(
                    related_vpar_configuration,
                    relations.RefersTo(),
                    related_vpar_machine,
                    db_handler=db_handler,
                )
                base_loaders.save_relation_if_models_exist(
                    vpar_software,
                    relations.Manages(),
                    related_vpar_configuration,
                    db_handler=db_handler,
                )


def store_oracle_release(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    operating_system = infrastructure.SoftwareComponent(
        **data_by_field['release'],
        _reliability=60,
    )
    base_loaders.store_transformed_model(operating_system, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        operating_system,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )


def store_lscpu(merged_data, data_by_field, raw_data_model, db_handler=db):
    # TODO: implement data_by_field['_key'] information
    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        _reliability=20,
        **data_by_field['sockets'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        _reliability=20,
        **data_by_field['vendor_id'],
        **data_by_field['threads_per_core'],
        **data_by_field['cores_per_socket'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        abstract_machine,
        relations.IsOn(),
        physical_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(physical_machine, relations.Contains(), cpu, db_handler=db_handler)

    for key, value in data_by_field['_key'].items():
        numa_node = tangible.NumaNode(
            node_number=key,
            **value,
        )
        base_loaders.store_transformed_model(numa_node, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(cpu, relations.Has(), numa_node, db_handler=db_handler)


def store_virsh_list(merged_data, data_by_field, raw_data_model, db_handler=db):
    virtual_machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
    )
    base_loaders.store_transformed_model(virtual_machine, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    kvm_configuration = infrastructure.KvmConfiguration()
    base_loaders.store_transformed_model(kvm_configuration, raw_data_model, db_handler=db_handler)

    host_software_component = infrastructure.SoftwareComponent(
        name='linux',
        publisher='oracle',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(host_software_component, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(
        _reliability=0,
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        virtual_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        kvm_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_software_component,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_software_component,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )


def store_virsh_virtual(merged_data, data_by_field, raw_data_model, db_handler=db):
    virtual_machine = infrastructure.AbstractMachine(
        **data_by_field['name'],
        **data_by_field['_id']['abstract_machine'],
    )
    base_loaders.store_transformed_model(virtual_machine, raw_data_model, db_handler=db_handler)

    virtual_configuration = infrastructure.VirtualConfiguration()
    base_loaders.store_transformed_model(virtual_configuration, raw_data_model, db_handler=db_handler)

    kvm_configuration = infrastructure.KvmConfiguration(
        **data_by_field['_id']['kvm_configuration'],
    )
    base_loaders.store_transformed_model(kvm_configuration, raw_data_model, db_handler=db_handler)

    host_software_component = infrastructure.SoftwareComponent(
        name='linux',
        publisher='oracle',
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )
    base_loaders.store_transformed_model(host_software_component, raw_data_model, db_handler=db_handler)

    host_machine = infrastructure.AbstractMachine(
        _reliability=0,
    )
    base_loaders.store_transformed_model(host_machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        virtual_configuration,
        relations.RefersTo(),
        virtual_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        kvm_configuration,
        relations.IsA(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_software_component,
        relations.Manages(),
        virtual_configuration,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        host_software_component,
        relations.IsOn(),
        host_machine,
        db_handler=db_handler,
    )


def psrinfo_non_ldom_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(
        _reliability=0,
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    physical_machine = tangible.PhysicalMachine(
        **data_by_field['line']['physical_machine'],
    )
    base_loaders.store_transformed_model(physical_machine, raw_data_model, db_handler=db_handler)

    cpu = tangible.Cpu(
        **data_by_field['line']['cpu'],
    )
    base_loaders.store_transformed_model(cpu, raw_data_model, db_handler=db_handler)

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
