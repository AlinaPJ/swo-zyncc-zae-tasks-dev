# %% [markdown]
# # Hardware infrastructure report
#
# Overview of hardware infrastructure which can be modified and used
# as an input.

# %%
import numpy as np

from first import first
from xlsxwriter.utility import xl_col_to_name
from zae_data_models import infrastructure, provided
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.consts import settings
from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, FormatName, ReportField

from augmentation.utils import machine_classifier
from identification.reporting_utils.sdd_report_utils import get_count_in_review, get_last_successful_discovery
from identification.reports.microsoft_sdd_report_utils import formulas
from identification.reports.microsoft_software_deployment_details import get_ad_ou
from identification.utils import MachineTypes, create_machine_type_map, get_machine_host
from inventory.utils import get_machine_name_field
from licensing import metric_functions
from licensing.exceptions import MissingDataError
from shared import consolidated_paths as paths
from transformations.provided.hardware_infrastructure import catalog

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['file~5_hardware_infrastructure.xlsx']

# %%
HARDWARE_INFRASTRUCTURE_REPORT_HEADERS = [
    ReportField(
        'Machine Name',
        comment=(
            'Specify the name of the machine on which the product is installed / the name of the physical server '
            'to be considered for the hardware calculation'
        ),
    ),
    ReportField(
        'Domain Name',
        comment='Specify the Domain Name of the Machine',
    ),
    ReportField(
        'vCenter Name',
        comment='Specify the name of the vCenter Server Instance Name',
    ),
    ReportField(
        'vCenter Version',
        comment='Specify the version of the vCenter Server Instance (e.g. 6.0, 7.0.1)',
    ),
    ReportField(
        'Datacenter',
        comment='Specify the name(s) of all the DataCenter(s) within the vCenter Server Instance',
    ),
    ReportField(
        'Cluster / Pool',
        comment='Specify the name(s) of all the Cluster(s) / Pool(s)',
    ),
    ReportField(
        'Host Server Name',
        comment='Specify the name of the physical server(s) / Host',
    ),
    ReportField(
        'Classification',
        comment='Specify the classification type for this machine (e.g. workstation, server, vdi)',
    ),
    ReportField(
        'Infrastructure Technology',
        comment=(
            'Specify the type of virtualization technology / partition methodology used to partition '
            'the server (e.g. vmware, lpar, ldom, solaris zone, hyper-v, amazon ec2, azure)'
        ),
    ),
    ReportField(
        'Type of virtualization - Oracle Licensing perspective',
        comment=(
            'Hard partitioning physically segments a server, creating distinct smaller systems within a larger one.\n'
            'Soft partitioning segments the operating system using OS resource managers. '
            'It creates areas where CPU resources are allocated to applications within the same operating system'
        ),
    ),
    ReportField(
        'BU / Location',
        comment=(
            'Specify the location where the server is located. (e.g. Amsterdam, Madrid, EMEA, APAC)/ Business '
            'United that was collected in the received data'
        ),
    ),
    ReportField(
        'Environment',
        comment='Specify the type of environment where the server is hosted (e.g. prod, test, dev, qa)',
    ),
    ReportField(
        'License Metric',
        comment='Specify the type of Oracle metric you want to use for the usage calculation (e.g. nup, proc)',
    ),
    ReportField(
        'Manufacturer',
        comment=(
            'Specify the manufacturer a of the server(s). (e.g. Dell , HP, Lenovo, Microsoft, Cisco, Azure, Amazon)'
        ),
    ),
    ReportField(
        'Server Model',
        comment=(
            'Specify the model of the server(s). (e.g. PowerEdge R600, ProLiant DL380, m2.4xlarge, Standard_D96a_v4)'
        ),
    ),
    ReportField(
        'No. of Sockets (capacity)',
        comment=(
            'Specify the total number of physical processor sockets (occupied and unoccupied) of the server. '
            'For cloud servers, calculate the number of sockets based on VCPUs in use on specific '
            'instance type(4vcpus = 1sk)'
        ),
    ),
    ReportField(
        'No. of Sockets Occupied',
        comment=(
            'Specify the total number of occupied processor sockets of the server. '
            'For cloud servers, calculate the number of sockets based on VCPUs in use on specific instance type'
        ),
    ),
    ReportField(
        'Total CPU cores / Cloud vCPUs / Allocated cores',
        comment=(
            'Specify the total number of cores at the server level. '
            'For cloud servers, determine the number of VCPUs based on the type of instance used(4vcpus = 1sk)\n'
            'LDOM: (value)\n'
            'PSET: *value*\n'
            'ZONE: value\n'
        ),
    ),
    ReportField(
        'Core Factor',
        comment=(
            'Specifies the Oracle Core factor based on the type of processor used by the server. '
            'For cloud servers, use 0.5 for instances where HT is enabled and 1 for HT disabled'
        ),
    ),
    ReportField(
        'OS',
        comment=('Specify the Operating System (OS) installed on the server (e.g. Windows, Linux, HP-UX, AIX)'),
    ),
    ReportField(
        'CPU Info',
        comment=(
            'Specify the type of CPU (e.g. 12th Gen Intel Core i5-1235U, PowerPC_POWER8, '
            'Intel(R) Xeon(R) Silver 4108 CPU @ 1.80GHz)'
        ),
    ),
    ReportField(
        'NUMA Nodes',
        comment=(
            'Specifies the NUMA node number and its CPU affinities. CPU affinities have to be comma separated '
            'without blank spaces around the commas (e.g. 2,3,4,5,6) and the CPU affinities can be ranges (e.g. '
            '0-5). After defining NUMA node number add a ":". Example of full value for 2 NUMA nodes with 6 cores '
            'and 6 threads each: "0: 0-5,12-17, 1: 6-11,18-23".'
        ),
    ),
    ReportField(
        'Received Data Source',
        comment='Specifies the source file from which the information was retrieved',
    ),
    ReportField(
        'Comments',
        comment='(e.g. assumptions made, number of cores allocated at the pool level, pset value, ncpu)',
    ),
]

MICROSOFT_INFRASTRUCTURE_REPORT_HEADERS = [
    ReportField(
        'Full Machine Name',
        comment=(
            'Specify the name and domain of the machine on which the product is installed / the name of the physical server '
        ),
    ),
    ReportField(
        'Machine Name',
        comment=(
            'Specify the name of the machine on which the product is installed / the name of the physical server '
            'to be considered for the hardware calculation'
        ),
    ),
    ReportField(
        'Domain Name',
        comment='Specify the Domain Name of the Machine',
    ),
    ReportField(
        'AD OU',
        comment='Specify the Active Directory Organizational Unit (OU) of the Machine',
    ),
    ReportField(
        'Classification',
        comment='Specify the classification type for this machine (e.g. workstation, server, vdi)',
    ),
    ReportField(
        'BU / Location',
        comment=(
            'Specify the location where the server is located. (e.g. Amsterdam, Madrid, EMEA, APAC)/ Business '
            'Unit that was collected in the received data'
        ),
    ),
    ReportField(
        'Infrastructure Technology',
        comment=(
            'Specify the type of virtualization technology / partition methodology used to partition '
            'the server (e.g. vmware, lpar, ldom, solaris zone, hyper-v, amazon ec2, azure)'
        ),
    ),
    ReportField(
        'Environment',
        comment='Specify the type of environment where the server is hosted (e.g. prod, test, dev, qa)',
    ),
    ReportField(
        'Count in Review',
    ),
    ReportField(
        'Last Successful Discovery',
    ),
    ReportField(
        'WIN Product Type',
        comment=(
            'Specify the Windows product type installed on the machine.'
            'E.g. Windows Server Standard, Windows Server Datacenter, Windows Client'
        ),
    ),
    ReportField(
        'SQL Product Type',
        comment='Specify the SQL Server product type installed on the machine.',
    ),
    ReportField(
        'Power State',
        comment='Specifies the collected power state of the machine, if available',
    ),
    ReportField(
        'vCenter Name',
        comment='Specify the name of the vCenter Server Instance Name',
    ),
    ReportField(
        'vCenter Version',
        comment='Specify the version of the vCenter Server Instance (e.g. 6.0, 7.0.1)',
    ),
    ReportField(
        'Datacenter',
        comment='Specify the name(s) of all the DataCenter(s) within the vCenter Server Instance',
    ),
    ReportField(
        'Cluster / Pool',
        comment='Specify the name(s) of all the Cluster(s) / Pool(s)',
    ),
    ReportField(
        'Host Server Name',
        comment='Specify the name of the physical server(s) / Host',
    ),
    ReportField(
        'Manufacturer',
        comment=(
            'Specify the manufacturer of the server(s). (e.g. Dell , HP, Lenovo, Microsoft, Cisco, Azure, Amazon)'
        ),
    ),
    ReportField(
        'Server Model',
        comment=(
            'Specify the model of the server(s). (e.g. PowerEdge R600, ProLiant DL380, m2.4xlarge, Standard_D96a_v4)'
        ),
    ),
    ReportField(
        'CPU Info',
        comment=(
            'Specify the type of CPU (e.g. 12th Gen Intel Core i5-1235U, PowerPC_POWER8, '
            'Intel(R) Xeon(R) Silver 4108 CPU @ 1.80GHz)'
        ),
    ),
    ReportField(
        'No. of CPUs',
        comment='Specify the total number of physical processors of the machine.',
    ),
    ReportField(
        'No. of Cores per CPU',
        comment='Specify the total number of cores per CPU of the machine.',
    ),
    ReportField(
        'vCPUs',
        comment='Specify the total number of virtual CPUs of the machine.',
    ),
    ReportField(
        'OS',
        comment=('Specify the Operating System (OS) installed on the server (e.g. Windows, Linux, HP-UX, AIX)'),
    ),
    ReportField(
        'Is WIN OS?',
        comment='Yes if the OS is windows server or client',
    ),
    ReportField(
        'Unknown WIN OS',
        comment='Yes if the windows edition and version are unknown and cannot determine the Product Type',
    ),
    ReportField(
        'Missing OS',
        comment='Yes if the OS is not found for the machine',
    ),
    ReportField(
        'Missing # CPUs',
        comment='Yes if the number of CPUs is not found for the physical machine',
    ),
    ReportField(
        'Missing # Cores/CPU',
        comment='Yes if the number of Cores per CPU is not found for the physical machine',
    ),
    ReportField(
        'Missing # vCPUs',
        comment='Yes if the number of vCPUs is not found for the virtual and Cloud machine',
    ),
    ReportField(
        'Missing Host Server Name',
        comment='Yes if Host is not found for the VM',
    ),
    ReportField(
        'Missing Cluster/ Pool',
        comment='Yes if Cluster is not found for the host and associated VMs',
    ),
    ReportField(
        'Missing DataCenter',
        comment='Yes if DataCenter is not found for the VMWARE host and VM',
    ),
    ReportField(
        'Missing vCenter',
        comment='Yes if vCenter is not found for the VMWARE host and VM',
    ),
    ReportField(
        'Comments',
        comment='(e.g. assumptions made, number of cores allocated at the pool level, pset value, ncpu)',
    ),
    ReportField(
        'Received Data Source',
        comment='Specifies the source file from which the information was retrieved',
    ),
]

MAX_PSET = 65536


# %%
class HardwareInfrastructureReport:
    """Create a hardware infrastructure report."""

    def __init__(self, report=None):
        """Create a hardware infrastructure report.

        Args:
            report: Indicate which type of report to generate. When default (i.e., None),
                it generates an Oracle variant of the report that can also be placed in
                the input of the container. If the variant is 'data_layer' it generates
                the Microsoft Data Layer variant.
        """
        self.report = report

    def get_report(self):
        """Main function which generates all the relevant lines for the Hardware Infrastructure report.

        Returns:
            dict: dictionary with data and header required to generate the report.

        """
        if self.report == 'data_layer':
            header = MICROSOFT_INFRASTRUCTURE_REPORT_HEADERS
        else:
            header = HARDWARE_INFRASTRUCTURE_REPORT_HEADERS

        lines = [
            *self.get_hardware_infrastructure_view(),
        ]

        return {
            'data': lines,
            'header': header,
        }

    def get_hardware_infrastructure_view(self, filter_virtual_machines=False):
        machine_type = create_machine_type_map()

        path_to_virtual_configuration_for_vmware_hosts = (
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component
        )
        path_to_virtual_configuration = paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual
        path_to_physical_machine = paths.ConsolidatedAbstractMachine.to_physical_machine
        path_to_physical_machine_from_virtual_configuration_manages = (
            paths.TO_PHYSICAL_MACHINE_VIA_MANAGING_SOFTWARE_COMPONENT
        )
        path_to_lpar_config = paths.ConsolidatedAbstractMachine.to_lpar_config
        path_to_ovm_config = paths.ConsolidatedAbstractMachine.to_ovm_config
        path_to_kvm_config = paths.ConsolidatedAbstractMachine.to_kvm_config
        path_to_cloud_config = paths.ConsolidatedAbstractMachine.to_cloud_config
        path_to_zone_config = paths.ConsolidatedAbstractMachine.to_zone_config
        path_to_pset_config = paths.ConsolidatedAbstractMachine.to_pset_config
        path_to_ldom_config = paths.ConsolidatedAbstractMachine.to_ldom_config
        path_to_hyper_v_config = paths.ConsolidatedAbstractMachine.to_hyperv_config
        path_to_provided_machine_completeness = paths.ConsolidatedAbstractMachine.to_machine_completeness
        path_to_provided_hardware_infrastructure = paths.ConsolidatedAbstractMachine.to_hardware_infrastructure
        path_to_generic_raw_abstract_machine = paths.ConsolidatedAbstractMachine.to_raw_abstract_machine
        path_to_generic_virtual_configuration = paths.ConsolidatedAbstractMachine.to_generic_config
        path_to_source = paths.TO_RAW_DATA
        path_to_software_products = paths.ConsolidatedAbstractMachineReports.to_software_products_via_belongs_to

        path_to_evidence_files = paths.TO_EVIDENCE_FILES_FROM_RAW_DATA

        machines = db.all_iter(
            infrastructure.ConsolidatedAbstractMachine,
            select_related=[
                path_to_virtual_configuration_for_vmware_hosts,
                path_to_virtual_configuration,
                path_to_physical_machine,
                path_to_lpar_config,
                path_to_ovm_config,
                path_to_kvm_config,
                path_to_cloud_config,
                path_to_zone_config,
                path_to_pset_config,
                path_to_ldom_config,
                path_to_hyper_v_config,
                path_to_provided_machine_completeness,
                path_to_generic_raw_abstract_machine,
                path_to_generic_virtual_configuration,
                path_to_source,
                path_to_software_products,
            ],
        )

        lines = []
        encountered_lpar_hosts = []
        encountered_cpu_pools = []

        for machine in machines:
            if (
                filter_virtual_machines
                and machine_type[machine] == MachineTypes.VMWARE_VIRTUAL
                and not machine._related[path_to_software_products]
            ):
                continue

            operating_system = get_operating_system(machine)

            is_vmware_host = machine_type[machine] == MachineTypes.VMWARE_ESXI_HOST

            virtual_configuration = get_one_select_related(
                machine,
                path_to_virtual_configuration_for_vmware_hosts if is_vmware_host else path_to_virtual_configuration,
            )

            machine_host = get_machine_host(machine, machine_type, hw_infrastructure_report=True)
            physical_machine = get_one_select_related(machine, path_to_physical_machine)
            cpu = get_cpu(physical_machine) if physical_machine else None
            numa_nodes = get_numa_nodes(cpu)
            lpar_configuration = get_one_select_related(machine, path_to_lpar_config)
            cpu_pool_configuration = get_cpu_pool_configuration(lpar_configuration) if lpar_configuration else None
            cloud_configuration = get_one_select_related(machine, path_to_cloud_config)
            zone_configuration = get_one_select_related(machine, path_to_zone_config)
            pset_configuration = first(machine._related[path_to_pset_config])
            ldom_configuration = get_one_select_related(machine, path_to_ldom_config)
            vcenter_server, vcenter_server_software = get_vcenter_server(machine, is_vmware_host)
            generic_raw_abstract_machine = first(machine._related[path_to_generic_raw_abstract_machine])
            generic_virtual_configuration = get_one_select_related(machine, path_to_generic_virtual_configuration)

            number_of_cpus = None
            server_model = None
            cluster_pool = None
            declared_core_factor = None
            cpu_core_factor = None
            numa_nodes_value = None

            # Get Hardware Infrastructure
            try:
                provided_hardware_infrastructure = db.get_one_related(
                    machine,
                    path_to_provided_hardware_infrastructure,
                    machine_name=getattr(machine, get_machine_name_field(machine)),
                    domain_name=machine.domain_name,
                )
            except ObjectDoesNotExist:
                provided_hardware_infrastructure = None

            except MultipleObjectsReturned:
                raise MultipleObjectsReturned(
                    f'Multiple lines from machine_completeness proving {machine._id}',
                    provided.HardwareInfrastructure,
                )
            sources = machine._related[path_to_source]

            if provided_hardware_infrastructure:
                declared_core_factor = provided_hardware_infrastructure.core_factor

            if cpu:
                try:
                    cpu_core_factor = metric_functions.get_oracle_cpu_core_factor(cpu)[0]
                except MissingDataError:
                    cpu_core_factor = declared_core_factor

            all_evidence_files = []
            for source in sources:
                evidence_files = db.get_related(source, path_to_evidence_files)
                all_evidence_files.extend(evidence_files)

            processed_evidence_files_paths = {
                evidence_file.name
                if evidence_file.inferred
                else evidence_file.path.removeprefix(str(settings.input_path))
                for evidence_file in all_evidence_files
                if 'hardware_infrastructure' not in evidence_file.name
            }

            # Physical Machine
            if physical_machine and not lpar_configuration:
                server_model = get_server_model_string(physical_machine.family, physical_machine.model)
                if cpu and cpu.number_of_cores and physical_machine.number_of_cpus:
                    number_of_cpus = cpu.number_of_cores * physical_machine.number_of_cpus

                if numa_nodes:
                    numa_nodes_value = reconstruct_numa_nodes_field(numa_nodes)

            # Cloud Machine
            elif cloud_configuration:
                if cloud_configuration.provider == 'amazon':
                    server_model = get_server_model_string(
                        cloud_configuration.family,
                        cloud_configuration.instance_type,
                        delimiter='.',
                    )
                else:
                    server_model = get_server_model_string(
                        cloud_configuration.family,
                        cloud_configuration.instance_type,
                    )
                number_of_cpus = machine.number_of_logical_processors
            # OVM Virtual Machine
            elif machine_type[machine] == MachineTypes.OVM_VIRTUAL:
                ovm_configuration = first(machine._related[path_to_ovm_config])
                number_of_cpus = ovm_configuration.cpu_affinity
            # Oracle Linux KVM Virtual Machine
            elif machine_type[machine] == MachineTypes.OLKVM_VIRTUAL:
                kvm_configuration = first(machine._related[path_to_kvm_config])
                number_of_cpus = kvm_configuration.cpu_affinity
            # Solaris Zone without OVM SPARC
            elif machine_type[machine] in MachineTypes.NON_GLOBAL_ZONE:
                physical_machines = db.get_related(
                    zone_configuration,
                    path_to_physical_machine_from_virtual_configuration_manages,
                )
                if physical_machines:
                    physical_machine = physical_machines[0]
                    server_model = get_server_model_string(physical_machine.family, physical_machine.model)

                pset_max = pset_configuration.max if pset_configuration and pset_configuration.max != MAX_PSET else None

                if zone_configuration.capped_cpus and pset_max:
                    if pset_max <= zone_configuration.capped_cpus:
                        number_of_cpus = f'({pset_max})'
                    else:
                        number_of_cpus = zone_configuration.capped_cpus
                elif zone_configuration.capped_cpus:
                    number_of_cpus = zone_configuration.capped_cpus
                elif pset_max is not None:
                    number_of_cpus = f'({pset_max})'
            # Solaris Zone with OVM SPARC
            elif machine_type[machine] in [
                MachineTypes.GLOBAL_ZONE_NON_PRIMARY_LDOM,
                MachineTypes.NON_GLOBAL_ZONE_NON_PRIMARY_LDOM,
                MachineTypes.NON_GLOBAL_ZONE_PRIMARY_LDOM,
            ]:
                physical_machines = db.get_related(
                    ldom_configuration,
                    path_to_physical_machine_from_virtual_configuration_manages,
                )
                if physical_machines:
                    physical_machine = physical_machines[0]
                    server_model = get_server_model_string(physical_machine.family, physical_machine.model)

                pset_max = pset_configuration.max if pset_configuration and pset_configuration.max != MAX_PSET else None

                # TODO: The Behemoth that lies below has been improved but it still represents a worthy opponent.
                # Global Zone None-Primary
                if (
                    ldom_configuration.cpu == 'whole-core'
                    and ldom_configuration.max_cores
                    and zone_configuration.zone_name == 'global'
                    and ldom_configuration.name != 'primary'
                ):
                    number_of_cpus = ldom_configuration.max_cores
                # Non-Global Zone None-Primary
                elif (
                    ldom_configuration.cpu == 'whole-core'
                    and ldom_configuration.max_cores
                    and zone_configuration.zone_name != 'global'
                    and ldom_configuration.name != 'primary'
                ):
                    if zone_configuration.capped_cpus and pset_max:
                        if (
                            ldom_configuration.max_cores <= pset_max
                            and ldom_configuration.max_cores <= zone_configuration.capped_cpus
                        ):
                            number_of_cpus = f'*{ldom_configuration.max_cores}*'
                        elif pset_max < ldom_configuration.max_cores and pset_max < zone_configuration.capped_cpus:
                            number_of_cpus = f'({pset_max})'
                        else:
                            number_of_cpus = zone_configuration.capped_cpus
                    elif zone_configuration.capped_cpus and not pset_max:
                        if ldom_configuration.max_cores <= zone_configuration.capped_cpus:
                            number_of_cpus = f'*{ldom_configuration.max_cores}*'
                        else:
                            number_of_cpus = zone_configuration.capped_cpus
                    elif not zone_configuration.capped_cpus and pset_max:
                        if ldom_configuration.max_cores <= pset_max:
                            number_of_cpus = f'*{ldom_configuration.max_cores}*'
                        else:
                            number_of_cpus = f'({pset_max})'
                    else:
                        number_of_cpus = f'*{ldom_configuration.max_cores}*'
                # Non-Global Zone Primary (everything else)
                else:
                    if zone_configuration.capped_cpus and pset_max:
                        if pset_max <= zone_configuration.capped_cpus:
                            number_of_cpus = f'({pset_max})'
                        else:
                            number_of_cpus = zone_configuration.capped_cpus
                    elif zone_configuration.capped_cpus:
                        number_of_cpus = zone_configuration.capped_cpus
                    elif pset_max and pset_max != MAX_PSET:
                        number_of_cpus = f'({pset_max})'

            # OVM SPARC
            elif machine_type[machine] in [MachineTypes.PRIMARY_LDOM, MachineTypes.NON_PRIMARY_LDOM]:
                physical_machines = db.get_related(
                    ldom_configuration,
                    path_to_physical_machine_from_virtual_configuration_manages,
                )
                if physical_machines:
                    physical_machine = physical_machines[0]
                    server_model = get_server_model_string(physical_machine.family, physical_machine.model)

                if ldom_configuration.cpu == 'whole-core' and ldom_configuration.max_cores:
                    number_of_cpus = ldom_configuration.max_cores
            # Hyper-V machine will only set the server_model variable to None, that is already done.
            elif machine_type[machine] == MachineTypes.HYPER_V_VIRTUAL:
                pass
            # Set MachineType.VIRTUAL to MachineType.GENERIC_VIRTUAL
            elif machine_type[machine] == MachineTypes.VIRTUAL:
                machine_type[machine] = MachineTypes.GENERIC_VIRTUAL
            # LPAR Machine
            elif lpar_configuration:
                if physical_machine:
                    server_model = get_server_model_string(physical_machine.family, physical_machine.model)
                    machine_host = physical_machine.serial_number
                    if physical_machine.serial_number not in encountered_lpar_hosts:
                        if cpu and cpu.number_of_cores and physical_machine.number_of_cpus:
                            number_of_physical_cores = cpu.number_of_cores * physical_machine.number_of_cpus
                        else:
                            number_of_physical_cores = None
                        encountered_lpar_hosts.append(physical_machine.serial_number)
                        if self.report == 'data_layer':
                            lines.append(
                                [
                                    ReportField('Machine Name', value=physical_machine.serial_number),
                                    ReportField('Domain Name', machine, 'domain_name'),
                                    ReportField('Infrastructure Technology', value=MachineTypes.LPAR_MACHINE),
                                    ReportField('Classification', value='server'),
                                    ReportField('Manufacturer', physical_machine, 'manufacturer'),
                                    ReportField('CPU Info', value=get_cpu_info_string(cpu)),
                                    ReportField('Host Server Name', value=machine_host),
                                    ReportField('Server Model', value=server_model),
                                    ReportField(
                                        'Received Data Source',
                                        value='; '.join(sorted(processed_evidence_files_paths)),
                                    ),
                                    ReportField('Comments', value=None),
                                ],
                            )
                        else:
                            lines.append(
                                [
                                    ReportField('Machine Name', value=physical_machine.serial_number),
                                    ReportField('Domain Name', machine, 'domain_name'),
                                    ReportField('Infrastructure Technology', value=MachineTypes.LPAR_MACHINE),
                                    ReportField('Classification', value='server'),
                                    ReportField('Manufacturer', physical_machine, 'manufacturer'),
                                    ReportField('No. of Sockets (capacity)', physical_machine, 'number_of_sockets'),
                                    ReportField('No. of Sockets Occupied', physical_machine, 'number_of_cpus'),
                                    ReportField(
                                        'Total CPU cores / Cloud vCPUs / Allocated cores',
                                        value=number_of_physical_cores,
                                    ),
                                    ReportField('CPU Info', value=get_cpu_info_string(cpu)),
                                    ReportField('Host Server Name', value=machine_host),
                                    ReportField('Server Model', value=server_model),
                                    ReportField('Core Factor', value=cpu_core_factor),
                                    ReportField(
                                        'Received Data Source',
                                        value='; '.join(sorted(processed_evidence_files_paths)),
                                    ),
                                    ReportField('Comments', value=None),
                                ],
                            )

                if cpu_pool_configuration:
                    combined_cpu_pool_physical_server = f'{machine_host} {cpu_pool_configuration.active_cpus}'
                    if combined_cpu_pool_physical_server not in encountered_cpu_pools:
                        encountered_cpu_pools.append(combined_cpu_pool_physical_server)
                        if self.report == 'data_layer':
                            lines.append(
                                [
                                    ReportField('Cluster / Pool', cpu_pool_configuration, 'id'),
                                    ReportField('Machine Name', physical_machine, 'serial_number'),
                                    ReportField('Domain Name', machine, 'domain_name'),
                                    ReportField('Infrastructure Technology', value='LPAR CPU Pool'),
                                    ReportField('Classification', value='CPU Pool'),
                                    ReportField('Manufacturer', physical_machine, 'manufacturer'),
                                    ReportField('CPU Info', value=get_cpu_info_string(cpu)),
                                    ReportField('Host Server Name', value=machine_host),
                                    ReportField('Server Model', value=server_model),
                                    ReportField(
                                        'Received Data Source',
                                        value='; '.join(sorted(processed_evidence_files_paths)),
                                    ),
                                ],
                            )
                        else:
                            lines.append(
                                [
                                    ReportField('Cluster / Pool', cpu_pool_configuration, 'id'),
                                    ReportField('Machine Name', physical_machine, 'serial_number'),
                                    ReportField('Domain Name', machine, 'domain_name'),
                                    ReportField('Infrastructure Technology', value='LPAR CPU Pool'),
                                    ReportField('Classification', value='CPU Pool'),
                                    ReportField('Manufacturer', physical_machine, 'manufacturer'),
                                    ReportField('No. of Sockets (capacity)', physical_machine, 'number_of_sockets'),
                                    ReportField('No. of Sockets Occupied', physical_machine, 'number_of_cpus'),
                                    ReportField(
                                        'Total CPU cores / Cloud vCPUs / Allocated cores',
                                        cpu_pool_configuration,
                                        'active_cpus',
                                    ),
                                    ReportField('CPU Info', value=get_cpu_info_string(cpu)),
                                    ReportField('Host Server Name', value=machine_host),
                                    ReportField('Server Model', value=server_model),
                                    ReportField('Core Factor', value=cpu_core_factor),
                                    ReportField(
                                        'Received Data Source',
                                        value='; '.join(sorted(processed_evidence_files_paths)),
                                    ),
                                ],
                            )

                if (lpar_configuration.type and 'dedicated' in lpar_configuration.type) or (
                    lpar_configuration.mode == 'capped'
                ):
                    number_of_cpus = format(lpar_configuration.entitled_capacity, '.1f')
                elif lpar_configuration.mode == 'uncapped':
                    number_of_cpus = lpar_configuration.online_virtual_cpus

                if cpu_pool_configuration and cpu_pool_configuration.id is not None:
                    cluster_pool = str(cpu_pool_configuration.id)
            elif machine_type[machine] == MachineTypes.GENERIC_VIRTUAL:
                if generic_virtual_configuration.allocated_cores:
                    number_of_cpus = generic_virtual_configuration.allocated_cores

            machine_host_name = None
            machine_manufacturer = None

            if machine_host and not isinstance(machine_host, str):
                machine_host_name = machine_host.hostname
            else:
                machine_host_name = machine_host

            if not cloud_configuration and physical_machine:
                machine_manufacturer = physical_machine.manufacturer
            elif cloud_configuration:
                machine_manufacturer = cloud_configuration.provider

            if virtual_configuration:
                cluster_pool = virtual_configuration.cluster_name

            if self.report == 'data_layer':
                ad_ou = get_ad_ou(machine)
                win_product_type = get_win_product_type(operating_system)
                sql_product_type = get_sql_product_type(machine)
                count_in_review = get_count_in_review(machine, fallback=formulas.COUNT_IN_REVIEW_FROM_NEXT_COLUMN)
                last_successful_discovery = get_last_successful_discovery(machine)

                number_of_cores_per_cpu = cpu.number_of_cores if cpu else None

                # vCPUs should only be set for virtual machines, not physical hosts
                vcpus = None
                if machine_type[machine] not in [
                    MachineTypes.PHYSICAL,
                    MachineTypes.VMWARE_ESXI_HOST,
                    MachineTypes.HYPER_V_HOST,
                    MachineTypes.VMWARE_VCENTER_SERVER,
                ]:
                    vcpus = machine.number_of_logical_processors

                # Missing fields checks
                missing_cpus = (
                    'Yes'
                    if machine_type[machine]
                    in [
                        MachineTypes.UNKNOWN,
                        MachineTypes.PHYSICAL,
                        MachineTypes.VMWARE_ESXI_HOST,
                        MachineTypes.HYPER_V_HOST,
                    ]
                    and not (physical_machine and physical_machine.number_of_cpus)
                    else ''
                )
                missing_cores_per_cpu = (
                    'Yes'
                    if machine_type[machine]
                    in [
                        MachineTypes.UNKNOWN,
                        MachineTypes.PHYSICAL,
                        MachineTypes.VMWARE_ESXI_HOST,
                        MachineTypes.HYPER_V_HOST,
                    ]
                    and not number_of_cores_per_cpu
                    else ''
                )
                missing_vcpus = (
                    'Yes'
                    if machine_type[machine]
                    not in [
                        MachineTypes.UNKNOWN,
                        MachineTypes.PHYSICAL,
                        MachineTypes.VMWARE_ESXI_HOST,
                        MachineTypes.HYPER_V_HOST,
                        MachineTypes.VMWARE_VCENTER_SERVER,
                    ]
                    and not vcpus
                    else ''
                )
                missing_os = (
                    'Yes'
                    if not operating_system and machine_type[machine] != MachineTypes.VMWARE_VCENTER_SERVER
                    else ''
                )
                is_win_os = 'Yes' if operating_system and 'windows' in get_os_string(operating_system).lower() else ''
                win_os_without_edition = (
                    'Yes'
                    if operating_system
                    and 'windows' in get_os_string(operating_system).lower()
                    and not operating_system.edition
                    and not operating_system.version
                    else ''
                )
                missing_host = (
                    'Yes' if virtual_configuration and not cloud_configuration and not machine_host_name else ''
                )
                missing_cluster = (
                    'Yes'
                    if machine_type[machine]
                    in [
                        MachineTypes.VMWARE_VIRTUAL,
                        MachineTypes.HYPER_V_VIRTUAL,
                        MachineTypes.GENERIC_VIRTUAL,
                        MachineTypes.GENERIC_HOST,
                        MachineTypes.HYPER_V_HOST,
                        MachineTypes.VMWARE_ESXI_HOST,
                    ]
                    and not cluster_pool
                    else ''
                )
                missing_datacenter = (
                    'Yes'
                    if machine_type[machine] in [MachineTypes.VMWARE_VIRTUAL, MachineTypes.VMWARE_ESXI_HOST]
                    and not (virtual_configuration and virtual_configuration.datacenter_name)
                    else ''
                )
                missing_vcenter = (
                    'Yes'
                    if machine_type[machine] in [MachineTypes.VMWARE_VIRTUAL, MachineTypes.VMWARE_ESXI_HOST]
                    and not (vcenter_server or vcenter_server == machine)
                    else ''
                )

                lines.append(
                    [
                        ReportField('Full Machine Name', machine, 'hostname'),
                        ReportField('Machine Name', machine, get_machine_name_field(machine)),
                        ReportField('Domain Name', machine, 'domain_name'),
                        ReportField('AD OU', value=ad_ou),
                        ReportField('Power State', machine, 'powerstate'),
                        ReportField('Classification', value=machine_classifier(machine)),
                        ReportField(
                            'BU / Location',
                            generic_raw_abstract_machine or provided_hardware_infrastructure,
                            'bu_location',
                        ),
                        ReportField('Infrastructure Technology', value=machine_type[machine]),
                        ReportField('Environment', provided_hardware_infrastructure, 'environment'),
                        ReportField('Count in Review', value=count_in_review),
                        ReportField('Last Successful Discovery', value=last_successful_discovery),
                        ReportField('WIN Product Type', value=win_product_type),
                        ReportField('SQL Product Type', value=sql_product_type),
                        ReportField('vCenter Name', vcenter_server, 'hostname'),
                        ReportField('vCenter Version', vcenter_server_software, 'version'),
                        ReportField('Datacenter', virtual_configuration, 'datacenter_name'),
                        ReportField('Cluster / Pool', value=cluster_pool),
                        ReportField('Host Server Name', value=machine_host_name),
                        ReportField('Manufacturer', value=machine_manufacturer),
                        ReportField('Server Model', value=server_model),
                        ReportField('CPU Info', value=get_cpu_info_string(cpu)),
                        ReportField('No. of CPUs', physical_machine, 'number_of_cpus'),
                        ReportField('No. of Cores per CPU', value=number_of_cores_per_cpu),
                        ReportField('vCPUs', value=vcpus),
                        ReportField('OS', value=get_os_string(operating_system)),
                        ReportField('Is WIN OS?', value=is_win_os),
                        ReportField('Unknown WIN OS', value=win_os_without_edition),
                        ReportField('Missing OS', value=missing_os),
                        ReportField('Missing # CPUs', value=missing_cpus),
                        ReportField('Missing # Cores/CPU', value=missing_cores_per_cpu),
                        ReportField('Missing # vCPUs', value=missing_vcpus),
                        ReportField('Missing Host Server Name', value=missing_host),
                        ReportField('Missing Cluster/ Pool', value=missing_cluster),
                        ReportField('Missing DataCenter', value=missing_datacenter),
                        ReportField('Missing vCenter', value=missing_vcenter),
                        ReportField('Comments', value=None),
                        ReportField('Received Data Source', value='; '.join(sorted(processed_evidence_files_paths))),
                    ],
                )
            else:
                lines.append(
                    [
                        ReportField('Machine Name', machine, get_machine_name_field(machine)),
                        ReportField('Domain Name', machine, 'domain_name'),
                        ReportField('vCenter Name', vcenter_server, 'hostname'),
                        ReportField('vCenter Version', vcenter_server_software, 'version'),
                        ReportField('Environment', provided_hardware_infrastructure, 'environment'),
                        ReportField(
                            'BU / Location',
                            generic_raw_abstract_machine or provided_hardware_infrastructure,
                            'bu_location',
                        ),
                        ReportField('OS', value=get_os_string(operating_system)),
                        ReportField('Infrastructure Technology', value=machine_type[machine]),
                        ReportField(
                            'Type of virtualization - Oracle Licensing perspective',
                            generic_virtual_configuration,
                            'oracle_classification',
                        ),
                        ReportField('Datacenter', virtual_configuration, 'datacenter_name'),
                        ReportField('Classification', value=machine_classifier(machine)),
                        ReportField('Manufacturer', value=machine_manufacturer),
                        ReportField('No. of Sockets (capacity)', physical_machine, 'number_of_sockets'),
                        ReportField('No. of Sockets Occupied', physical_machine, 'number_of_cpus'),
                        ReportField('Total CPU cores / Cloud vCPUs / Allocated cores', value=number_of_cpus),
                        ReportField('CPU Info', value=get_cpu_info_string(cpu)),
                        ReportField('Host Server Name', value=machine_host_name),
                        ReportField('Server Model', value=server_model),
                        ReportField('Cluster / Pool', value=cluster_pool),
                        ReportField('Core Factor', value=cpu_core_factor),
                        ReportField('NUMA Nodes', value=numa_nodes_value),
                        ReportField('Received Data Source', value='; '.join(sorted(processed_evidence_files_paths))),
                        ReportField('Comments', value=None),
                    ],
                )

        return lines


# %%
def get_operating_system(machine):
    path_to_os = paths.ConsolidatedAbstractMachine.to_software_component
    # Get all operating system components and select the one with highest reliability
    # to match the precedence order: operating_system > operating_system_ad > type
    operating_systems = db.get_related(machine, path_to_os, type=SoftwareComponentType.OPERATING_SYSTEM)
    if not operating_systems:
        return None
    elif len(operating_systems) == 1:
        return operating_systems[0]
    else:
        # Multiple operating systems found - return the one with highest reliability
        return max(operating_systems, key=lambda os: os._reliability)


# %%
def get_one_select_related(machine, path):
    related = machine._related[path]
    if len(related) == 1:
        return related[0]
    elif not related:
        return None
    else:
        raise MultipleObjectsReturned(f'Multiple related objects to {machine._id} via {path}', None)


# %%
def get_cpu(physical_machine):
    path_to_cpu = paths.ConsolidatedPhysicalMachine.to_cpu
    try:
        return db.get_one_related(physical_machine, path_to_cpu)
    except ObjectDoesNotExist:
        return None


# %%
def get_numa_nodes(cpu):
    if not cpu:
        return None

    path_to_numa_nodes = paths.ConsolidatedCpu.to_numa_nodes
    return db.get_related(cpu, path_to_numa_nodes)


# %%
def reconstruct_numa_nodes_field(numa_nodes):
    return_string = ''
    for index, numa_node in enumerate(numa_nodes):
        if index > 0:
            return_string += ' '
        return_string += f'{numa_node.node_number}: '

        for sub_list in consecutive_numbers_in_list(numa_node.core_affinities + numa_node.thread_affinities):
            if len(sub_list) > 1:
                return_string += f'{sub_list[0]}-{sub_list[-1]},'
            else:
                return_string += f'{",".join(str(number) for number in sub_list)},'

    return return_string


# %%
def consecutive_numbers_in_list(list_of_numbers, stepsize=1):
    return np.split(list_of_numbers, np.nonzero(np.diff(list_of_numbers) != stepsize)[0] + 1)


# %%
def get_cpu_pool_configuration(configuration):
    try:
        return db.get_one_related(configuration, paths.ConsolidatedLparConfiguration.to_cpu_pool_configuration)
    except ObjectDoesNotExist:
        return None


# %%
def get_vcenter_server(machine, is_vmware_host):
    try:
        if is_vmware_host:
            path_to_vcenter_software_component = (
                paths.ConsolidatedAbstractMachineReports.to_vcenter_software_component_via_managed_config
            )
        else:
            path_to_vcenter_software_component = (
                paths.ConsolidatedAbstractMachineReports.to_vcenter_software_component_via_managing_config
            )
        vcenter_server_software_component = db.get_one_related(
            machine,
            path_to_vcenter_software_component,
            name='vcenter server',
        )
        vcenter_server = db.get_one_related(
            vcenter_server_software_component,
            paths.ConsolidatedSoftwareComponent.to_abstract_machine,
        )
    except (ObjectDoesNotExist, MultipleObjectsReturned):
        return None, None

    return vcenter_server, vcenter_server_software_component


# %%
def get_cpu_info_string(cpu):
    if not cpu:
        return None
    return ' '.join(field for field in (cpu.manufacturer, cpu.family, cpu.model) if field)


# %%
def get_os_string(os):
    if not os:
        return None
    return ' '.join(field for field in (os.publisher, os.name, os.edition, os.version) if field)


# %%
def get_server_model_string(server_family, server_model, delimiter=' '):
    return delimiter.join(field for field in [server_family, server_model] if field)


# %%
def get_win_product_type(operating_system):
    if operating_system and operating_system.name == 'windows':
        if operating_system.edition:
            if 'storage server' in operating_system.edition:
                return 'WIN_SVR_OEM'
            if 'server essentials' in operating_system.edition:
                return 'WIN_SVR_ESSENTIALS'
            if 'server' in operating_system.edition:
                if 'standard' in operating_system.edition:
                    if 'evaluation' in operating_system.edition:
                        return 'WIN_SVR_STD_EVAL'
                    if 'azure' in operating_system.edition:
                        return 'WIN_SVR_STD_AZ'
                    return 'WIN_SVR_STD'
                if 'datacenter' in operating_system.edition:
                    if 'evaluation' in operating_system.edition:
                        return 'WIN_SVR_DC_EVAL'
                    if 'azure' in operating_system.edition:
                        return 'WIN_SVR_DC_AZ'
                    return 'WIN_SVR_DC'
                if (
                    'enterprise' in operating_system.edition
                    and operating_system.version
                    and ('2003' in operating_system.version or '2008' in operating_system.version)
                ):
                    return 'WIN_SVR_ENT'
                return 'WIN_SVR_?'
            return 'WIN_CLIENT'
        elif not operating_system.edition and not operating_system.version:
            return 'WIN_?'

        if operating_system.version:
            windows_client_versions = ['7', '8', '10', '11', 'xp', 'vista', '2000', 'me', '98', '95']
            for version in windows_client_versions:
                if version in operating_system.version:
                    return 'WIN_CLIENT'

    return None


# %%
def get_sql_product_type(machine):
    """Get SQL Server product type based on edition.

    Args:
        machine: The machine object to check for SQL Server installations

    Returns:
        str: comma separated SQL product types found on the machine: 'SQL_EE' (Enterprise), 'SQL_STD' (Standard),
            'SQL_BI' (Business Intelligence), 'SQL_XE' (Express), 'SQL_DEV' (Developer), 'SQL_COMPACT' (Compact)
            and 'SQL_WEB' (Web). 'SQL_?' if the edition is unknown for all SQL Server components on the respective machine.
            None if the machine has no SQL Server components.
    """
    try:
        # Path to get SQL Server software components
        path_to_sql_components = paths.ConsolidatedAbstractMachine.to_software_component

        sql_components = db.get_related(machine, path_to_sql_components)
        sql_product_types = []
        has_component_without_edition = False

        for component in sql_components:
            # Check if this is a SQL Server component
            if component.name and 'sql server' in component.name:
                if component.edition:
                    if 'enterprise' in component.edition:
                        sql_product_types.append('SQL_EE')
                    elif 'standard' in component.edition:
                        sql_product_types.append('SQL_STD')
                    elif 'intelligence' in component.edition:
                        sql_product_types.append('SQL_BI')
                    elif 'express' in component.edition:
                        sql_product_types.append('SQL_XE')
                    elif 'developer' in component.edition:
                        sql_product_types.append('SQL_DEV')
                    elif 'compact' in component.edition:
                        sql_product_types.append('SQL_COMPACT')
                    elif 'web' in component.edition:
                        sql_product_types.append('SQL_WEB')
                else:
                    has_component_without_edition = True

        # Unknown edition only applies when no other SQL Server component already gave a product type
        if has_component_without_edition and not sql_product_types:
            sql_product_types.append('SQL_?')

        # Remove duplicates while preserving order
        unique_sql_types = list(dict.fromkeys(sql_product_types))

        return ', '.join(sorted(unique_sql_types)) if unique_sql_types else None

    except ObjectDoesNotExist:
        return None


# %%
def create_description_and_examples_sheet(report: ExcelReport):
    """Create a sheet in the HW Template report that contains usage descriptions and examples for the analysts."""
    data = []

    comments_sheet = report.add_raw_sheet('Usage Description')
    comments_sheet.hide_gridlines(2)
    comments_sheet.set_column(0, 0, width=1)
    comments_sheet._current_row += 1

    report.add_logo_to_cell(comments_sheet, comments_sheet._current_row, comments_sheet._column_offset)
    comments_sheet.set_row(comments_sheet._current_row, height=72)

    comments_sheet.write(
        comments_sheet._current_row,
        comments_sheet._column_offset,
        'Usage Description and Examples',
        report.get_or_create_format(FormatName.COMMENTS_TITLE),
    )
    comments_sheet._current_row += 2

    comments_sheet.write(
        comments_sheet._current_row,
        comments_sheet._column_offset,
        'Input format in sheet',
        report.get_or_create_format(FormatName.COMMENTS_MAIN_HEADER),
    )
    comments_sheet._current_row += 2

    default_columns = [{'header': item.header} for item in HARDWARE_INFRASTRUCTURE_REPORT_HEADERS]
    columns = [
        {'header': 'Technology name'},
        *default_columns,
    ]

    for section in catalog.HARDWARE_TRANSFORMATIONS:
        if 'example_data' in section['comments']:
            data.extend(
                [
                    [section['name'], *[data_row.get(column['header']) for column in default_columns]]
                    for data_row in section['comments']['example_data'].values()
                ],
            )

    end_row = comments_sheet._current_row + len(data)

    comments_sheet.add_table(
        f'B{comments_sheet._current_row + 1}:{xl_col_to_name(len(columns))}{end_row + 1}',
        {
            'data': data,
            'columns': columns,
            'style': 'Table Style Medium 15',
            'first_column': True,
        },
    )
    comments_sheet._current_row += len(data) + 2

    comments_sheet.write(
        comments_sheet._current_row,
        comments_sheet._column_offset,
        'For a more detailed description per technology, please see the information on the sections below.',
        report.get_or_create_format(FormatName.COMMENTS_CONTENT),
    )
    comments_sheet._current_row += 2

    for section in catalog.HARDWARE_TRANSFORMATIONS:
        comments_sheet.write(
            comments_sheet._current_row,
            comments_sheet._column_offset,
            section['name'],
            report.get_or_create_format(FormatName.COMMENTS_SUB_HEADER),
        )
        comments_sheet._current_row += 1

        comments_sheet.write(
            comments_sheet._current_row,
            comments_sheet._column_offset,
            section['comments']['content'],
            report.get_or_create_format(FormatName.COMMENTS_CONTENT),
        )
        comments_sheet.set_row(comments_sheet._current_row, height=section['comments']['height'])
        comments_sheet._current_row += 1

        for key, value in section['filters'].items():
            if key.endswith('__in'):
                for split_value in list(value):
                    filter_value = next(
                        machine_type.value
                        for machine_type in MachineTypes
                        if machine_type.value.lower() == split_value.lower()
                    )
                    comments_sheet.write(
                        comments_sheet._current_row,
                        comments_sheet._column_offset,
                        f'- {key.replace("__in", "")} column filled with value "{filter_value}"',
                        report.get_or_create_format(FormatName.COMMENTS_CONTENT),
                    )
                    comments_sheet._current_row += 1
            else:
                if value.lower() == 'lpar cpu pool':
                    filter_value = 'LPAR CPU Pool'
                else:
                    filter_value = next(
                        machine_type.value
                        for machine_type in MachineTypes
                        if machine_type.value.lower() == value.lower()
                    )
                comments_sheet.write(
                    comments_sheet._current_row,
                    comments_sheet._column_offset,
                    f'- {key} column filled with value "{filter_value}"',
                    report.get_or_create_format(FormatName.COMMENTS_CONTENT),
                )
                comments_sheet._current_row += 1
            comments_sheet._current_row += 1

    # Use fixed width for the column containing all comments
    comments_sheet._column_widths[comments_sheet._column_offset] = 100


# %%
def generate_hardware_report():
    with ExcelReport('5_hardware_infrastructure.xlsx', sequential=False) as report:
        report.add_styled_data_sheet(
            **HardwareInfrastructureReport().get_report(),
            name='Hardware Infrastructure',
        )
        create_description_and_examples_sheet(report)


# %%
def run(*args):
    generate_hardware_report()
    return {'file~5_hardware_infrastructure.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
