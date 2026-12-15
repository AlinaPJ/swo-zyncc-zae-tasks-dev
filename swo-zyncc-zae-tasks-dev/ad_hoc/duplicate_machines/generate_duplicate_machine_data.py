# %%
from zae_data_models import relations
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db
from taskrunner.test.factories import (
    files_factories,
    fnms_factories,
    generic_factories,
    infrastructure_factories,
    oracle_db_factories,
    sccm_factories,
    snow_factories,
    tangible_factories,
    unix_factories,
)

from tests.test_identification.test_reports.test_duplicate_machines import generate_machine


# %%
def generate_relations(machine, evidence_file, raw_data_models):
    for model in raw_data_models:
        db.save_relation(model, relations.Proves(), machine)
        db.save_relation(model, relations.FoundIn(), evidence_file)


# %%
def main():
    db.clear_all()

    # If all the raw data models should be ignored or not
    ignored = False

    # Three machines with the same name proven by FNMS separate InventoryDevice models
    # Each with separate inventory/script execution dates
    for i in range(3):
        machine = generate_machine(name='fnms_machine')
        evidence_file = files_factories.EvidenceFileFactory()
        inventory_device = fnms_factories.InventoryDeviceFactory(status=None, _ignored=ignored)
        processed_metadata = generic_factories.ProcessedMetadataFactory(
            date=f'11/02/2025 1{i}:{i * 11}',
            _ignored=ignored,
        )
        generate_relations(machine, evidence_file, [inventory_device])
        db.save_relation(processed_metadata, relations.FoundIn(), evidence_file)

    # Two machines with the same name with one proven by FNMS and the other by CPU Queries
    # Different inventory/script execution dates

    # FNMS Machine
    machine = generate_machine(name='fnms_cpu_queries_machine')
    evidence_file = files_factories.EvidenceFileFactory()
    cloud_service_provider = fnms_factories.CloudServiceProviderFactory(
        inventory_date='11/01/2011 11:11',
        _ignored=ignored,
    )
    processed_metadata = generic_factories.ProcessedMetadataFactory(date='11/01/2011 11:11', _ignored=ignored)
    generate_relations(machine, evidence_file, [cloud_service_provider])
    db.save_relation(processed_metadata, relations.FoundIn(), evidence_file)

    # CPU Queries Machine
    machine = generate_machine(name='fnms_cpu_queries_machine')
    evidence_file = files_factories.EvidenceFileFactory()
    processed_metadata = generic_factories.ProcessedMetadataFactory(date='22/02/2022 22:22', _ignored=ignored)
    unix_date = unix_factories.DateFactory(date='22/02/2022 22:22', _ignored=ignored)
    generate_relations(machine, evidence_file, [unix_date])
    db.save_relation(processed_metadata, relations.FoundIn(), evidence_file)

    # Two machines where one is a standalone physical machine and the other is a VM on a cluster
    # Both inventoried by SCCM

    # Standalone Physical Machine
    machine = generate_machine(name='sccm_machine')
    evidence_file = files_factories.EvidenceFileFactory()
    physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
    cpu = tangible_factories.ConsolidatedCpuFactory()
    vgs_computer_system = sccm_factories.VGsComputerSystemFactory(_ignored=ignored)

    generate_relations(machine, evidence_file, [vgs_computer_system])
    db.save_relation(machine, relations.IsOn(), physical_machine)
    db.save_relation(physical_machine, relations.Contains(), cpu)

    # VM on Cluster
    host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
    physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
    cpu = tangible_factories.ConsolidatedCpuFactory()
    vmware_esxi = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
        type=SoftwareComponentType.OPERATING_SYSTEM,
        publisher='vmware',
        name='esxi',
    )

    machine = generate_machine(name='sccm_machine')
    evidence_file = files_factories.EvidenceFileFactory()
    virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
    vmware_virtual_config = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()

    vmware_vcenter_server = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
        type=SoftwareComponentType.OTHER,
        publisher='vmware',
        name='vcenter server',
    )
    vcenter_server_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

    vr_system = sccm_factories.VRSystemFactory(_ignored=ignored)

    generate_relations(machine, evidence_file, [vr_system])

    db.save_relation(vmware_esxi, relations.IsOn(), host_machine)
    db.save_relation(host_machine, relations.IsOn(), physical_machine)
    db.save_relation(physical_machine, relations.Contains(), cpu)

    db.save_relation(vmware_esxi, relations.Has(), vmware_virtual_config)
    db.save_relation(vmware_virtual_config, relations.RefersTo(), machine)
    db.save_relation(vmware_virtual_config, relations.IsA(), virtual_config)

    db.save_relation(vmware_esxi, relations.Has(), virtual_config)
    db.save_relation(virtual_config, relations.RefersTo(), machine)
    db.save_relation(vmware_vcenter_server, relations.Manages(), virtual_config)
    db.save_relation(vmware_vcenter_server, relations.IsOn(), vcenter_server_machine)

    # More generic simulated data
    publishers = ['middleware', 'oracle', 'microsoft', 'sap', None]

    # Single machine with no duplicates
    generate_machine(name='machine_1_publisher')

    # Machine with 2 different software component publishers
    for publisher in publishers[:-1]:
        machine = generate_machine(name='machine_2_publishers', software_publisher=publisher)
        evidence_file = files_factories.EvidenceFileFactory()
        file = generic_factories.FileFactory()
        generate_relations(machine, evidence_file, [file])

    # Machine with 3 different software component publishers
    for publisher in publishers:
        machine = generate_machine(name='machine_3_publishers', software_publisher=publisher)
        evidence_file = files_factories.EvidenceFileFactory()
        file = generic_factories.FileFactory()
        generate_relations(machine, evidence_file, [file])

    # Create multiple machines with same name proven by Snow
    for _ in range(3):
        machine = generate_machine(name='snow_machine')
        evidence_file = files_factories.EvidenceFileFactory()

        all_computers = snow_factories.AllComputersFactory(_ignored=ignored)
        all_virtual_servers = snow_factories.AllVirtualServersFactory(_ignored=ignored)
        physical_and_virtual_servers_per_datacenter = snow_factories.PhysicalAndVirtualServersPerDatacenterFactory(
            _ignored=ignored,
        )

        generate_relations(
            machine,
            evidence_file,
            [all_computers, all_virtual_servers, physical_and_virtual_servers_per_datacenter],
        )

    # Create multiple machines with same name proven by Oracle DB
    for _ in range(2):
        machine = generate_machine(name='oracle_db_machine')
        evidence_file = files_factories.EvidenceFileFactory()

        mgmt_fu_statistics = oracle_db_factories.MgmtFuStatisticsFactory(_ignored=ignored)
        dba_feature_usage_statistics = oracle_db_factories.DbaFeatureUsageStatisticsFactory(_ignored=ignored)
        dual = oracle_db_factories.DualFactory(_ignored=ignored)
        processed_metadata = generic_factories.ProcessedMetadataFactory(date='22/02/2022 11:11:11 PM', _ignored=ignored)

        generate_relations(
            machine,
            evidence_file,
            [mgmt_fu_statistics, dba_feature_usage_statistics, dual, processed_metadata],
        )


if __name__ == '__main__':
    main()
