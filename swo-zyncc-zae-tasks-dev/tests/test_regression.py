# %%
import math

from inventory import cpus, entitlements, physical_machines
from licensing.metrics import EntitlementMetric

from tests.utils import RegressionTestCase

metric_variants_count = 2 + len(list(EntitlementMetric))

BASE_ENTITLEMENTS_COUNT = metric_variants_count * (len(entitlements.Db) + len(entitlements.Fmw) + len(entitlements.Bi))


class Scenario000Test(RegressionTestCase):
    """Empty runset.

    This runset contains no data.

    """

    scenario = 'scenario000-empty'

    expected_failures = {}

    expected_counts = {
        'hardware_models_cpu_model': len(cpus.CpuRepo),
        'hardware_models_physical_machine_model': len(physical_machines.PhysicalMachineRepo),
        'licensing_entitlement_summary': BASE_ENTITLEMENTS_COUNT,
    }

    expected_license_quantities = {}

    software_deployment_details_expected_line_count = {}

    fmw_details_expected_line_count = 0

    entra_id_user_report_expected_values = {}

    required_license_report_expected_values = {}

    def test_run_tasks(self):
        self.run_tasks()


class Scenario001Test(RegressionTestCase):
    """PDB on standalone physical machine.

    The schenario contains the following evidence types:

    - CPU Queries
    - Review Lite

    The expectation is to get the following infrastructure elements:

    - 1 physical server
    - 2 database instances

    """

    scenario = 'scenario001-pdb_on_standalone_physical'

    expected_failures = {
        'consolidation/sanity_checks': '1 sanity check(s) failed',
        'identification/coverage_checks': '3 types of uncovered non-operating system SoftwareComponents found',
        'identification/link_products_to_machines': '1 software product(s) with errors',
        'transformations/oracle_db/oracle_db_features': '4 section(s) with errors/messages',
    }

    expected_counts = {
        'files_evidence_file': 12,
        'files_evidence_set': 2,
        'generic_processed_metadata': 7,
        'oracle_db_dba_advisor_tasks': 1,
        'oracle_db_dba_aws': 6,
        'oracle_db_dba_dv_realm': 6,
        'oracle_db_dba_dv_realm_auth': 3,
        'oracle_db_dba_feature_usage_statistics': 477,
        'oracle_db_dba_lobs': 1,
        'oracle_db_dba_objects': 662,
        'oracle_db_dba_pdbs': 1,
        'oracle_db_dba_registry': 15,
        'oracle_db_dba_sqlset': 1,
        'oracle_db_dba_tables': 15,
        'oracle_db_dba_users': 62,
        'oracle_db_dual': 1,
        'oracle_db_gv_instance': 1,
        'oracle_db_gv_parameter': 94,
        'oracle_db_registry_history': 5,
        'oracle_db_role_sys_privs': 533,
        'oracle_db_sdo_feature_usage': 20,
        'oracle_db_sdo_geom_metadata_table': 2,
        'oracle_db_sys_context': 1,
        'oracle_db_user_role_privs': 74,
        'oracle_db_user_sys_privs': 235,
        'oracle_db_v_containers': 1,
        'oracle_db_v_database': 1,
        'oracle_db_v_instance': 1,
        'oracle_db_v_license': 3,
        'oracle_db_v_option': 87,
        'oracle_db_v_parameter': 1,
        'oracle_db_v_session': 700,
        'oracle_db_v_version': 1,
        'unix_cpuinfo': 8,
        'unix_date': 1,
        'unix_dmidecode': 1,
        'unix_dmi_table': 3,
        'unix_dmi_type1_decoded_values': 1,
        'unix_dmi_type4_decoded_values': 2,
        'unix_uname': 1,
        'unix_whoami': 1,
        'infrastructure_abstract_machine': 15,
        'infrastructure_database': 828,
        'infrastructure_db_feature': 820,
        'infrastructure_db_instance': 3,
        'infrastructure_software_component': 682,
        'tangible_cpu': 9,
        'tangible_physical_machine': 10,
        'consolidated_infrastructure_abstract_machine': 1,
        'consolidated_infrastructure_database': 3,
        'consolidated_infrastructure_db_feature': 81,
        'consolidated_infrastructure_db_instance': 1,
        'consolidated_infrastructure_software_component': 9,
        'consolidated_tangible_cpu': 1,
        'consolidated_tangible_physical_machine': 1,
        'hardware_models_cpu_model': len(cpus.CpuRepo),
        'hardware_models_physical_machine_model': len(physical_machines.PhysicalMachineRepo),
        'products_software_product': 6,
        'licensing_required_license': 8 * 2,
        'licensing_entitlement_summary': BASE_ENTITLEMENTS_COUNT,
        'licensing_consumption': 8,
        'licensing_licensable_unit': 1,
        'relation_belongs_to': 903,
        'relation_consolidates': 2367,
        'relation_contains': 36,
        'relation_covers': 22,
        'relation_excludes': 12,
        'relation_found_in': 3311,
        'relation_has': 3,
        'relation_identifies': 2,
        'relation_is_connected': 3,
        'relation_is_on': 16,
        'relation_proves': 4730,
        'relation_quantifies': 10 * 2,
        'relation_uses': 692,
    }

    expected_license_quantities = {
        'Oracle - database - enterprise': 2,
        'Oracle licensed by 25 NUP per Processor - database': 2 * 25,
        'Oracle - advanced compression option / management pack': 2,
        'Oracle licensed by 25 NUP per Processor - advanced compression': 2 * 25,
        'Oracle - diagnostics pack option / management pack': 2,
        'Oracle licensed by 25 NUP per Processor - diagnostics pack': 2 * 25,
    }

    software_deployment_details_expected_line_count = {
        'Physical Machine': 1,
        'Database Instance': 2,
    }

    software_deployment_details_expected_values = {
        'Physical Machine': {
            ('Hardware Inventory Details', 'Number of Processors'): [1],
            ('Hardware Inventory Details', 'Cores per CPU'): [4],
            ('Hardware License Calculations', 'Core Factor'): [0.5],
        },
        'Database Instance': {
            ('Software Deployment & Usage Details', 'Instance Name'): ['0a99cdb~0a99', '0a99cdb~cdb_root'],
        },
    }

    fmw_details_expected_line_count = 0

    entra_id_user_report_expected_values = {}

    required_license_report_expected_values = {}

    def test_run_tasks(self):
        self.run_tasks()


class Scenario002Test(RegressionTestCase):
    """DBs on VMware.

    The schenario contains the following evidence types:

    - Power CLI
    - Review Lite

    The expectation is to get the following infrastructure elements:

    - 2 vCenters
        - One managing 1 datacenter and 1 cluster containing 8 physical hosts
        - One managing 1 datacenter and 2 clusters
            - One cluster containing 1 physical host
            - One cluster containing 7 physical hosts
    - 3 VMs with Oracle database instance (there are several other VMs without
    software which are not expected to show up in the SDD)
    - 3 database instances with certain packs (Diagnostics & Tuning) and options

    """

    scenario = 'scenario002-dbs_on_vmware'

    expected_failures = {
        'augmentation/machines_not_classified': '1 unmatched machine classification profiles in augmentation/machine_type_classification.MACHINE_TYPE_CLASSIFICATION',
        'consolidation/sanity_checks': '1 sanity check(s) failed',
        'identification/coverage_checks': '4 types of uncovered non-operating system SoftwareComponents found',
        'identification/link_products_to_machines': '3 software product(s) with errors',
    }

    expected_counts = {
        'files_evidence_file': 34,
        'files_evidence_set': 4,
        'generic_processed_metadata': 10,
        'oracle_db_dba_advisor_tasks': 8,
        'oracle_db_dba_aws': 18,
        'oracle_db_dba_cpu_usage_statistics': 5,
        'oracle_db_dba_dv_realm': 6,
        'oracle_db_dba_dv_realm_auth': 3,
        'oracle_db_dba_feature_usage_statistics': 746,
        'oracle_db_dba_objects': 2043,
        'oracle_db_dba_registry': 41,
        'oracle_db_dba_sqlset': 3,
        'oracle_db_dba_tables': 45,
        'oracle_db_dba_users': 368,
        'oracle_db_dual': 3,
        'oracle_db_gv_instance': 3,
        'oracle_db_gv_parameter': 282,
        'oracle_db_registry_history': 27,
        'oracle_db_role_sys_privs': 1481,
        'oracle_db_sdo_feature_usage': 60,
        'oracle_db_sys_context': 3,
        'oracle_db_user_role_privs': 272,
        'oracle_db_user_sys_privs': 705,
        'oracle_db_v_containers': 3,
        'oracle_db_v_database': 3,
        'oracle_db_v_instance': 3,
        'oracle_db_v_license': 7,
        'oracle_db_v_option': 261,
        'oracle_db_v_parameter': 3,
        'oracle_db_v_session': 442,
        'oracle_db_v_version': 3,
        'vmw_pcli_cluster': 16,
        'vmw_pcli_datacenter': 16,
        'vmw_pcli_defaultviserver': 16,
        'vmw_pcli_get_date': 1,
        'vmw_pcli_virtualmachine': 177,
        'vmw_pcli_vmhost': 16,
        'infrastructure_abstract_machine': 588,
        'infrastructure_database': 2399,
        'infrastructure_db_feature': 2405,
        'infrastructure_db_instance': 9,
        'infrastructure_software_component': 2478,
        'infrastructure_virtual_configuration': 225,
        'infrastructure_vmware_virtual_configuration': 193,
        'tangible_cpu': 16,
        'tangible_physical_machine': 16,
        'consolidated_infrastructure_abstract_machine': 195,
        'consolidated_infrastructure_database': 3,
        'consolidated_infrastructure_db_feature': 252,
        'consolidated_infrastructure_db_instance': 3,
        'consolidated_infrastructure_software_component': 49,
        'consolidated_infrastructure_virtual_configuration': 3,
        'consolidated_infrastructure_vmware_virtual_configuration': 193,
        'consolidated_tangible_cpu': 16,
        'consolidated_tangible_physical_machine': 16,
        'hardware_models_cpu_model': len(cpus.CpuRepo),
        'hardware_models_physical_machine_model': len(physical_machines.PhysicalMachineRepo),
        'products_software_product': 25,
        'licensing_required_license': 8 * 2,
        'licensing_entitlement_summary': BASE_ENTITLEMENTS_COUNT,
        'licensing_consumption': 8,
        'licensing_licensable_unit': 195,
        'licensing_metric_calculation_message': 33747,
        'relation_belongs_to': 36609,
        'relation_consolidates': 8329,
        'relation_contains': 291,
        'relation_covers': 41,
        'relation_excludes': 16,
        'relation_found_in': 8103,
        'relation_has': 218,
        'relation_identifies': 16,
        'relation_is_a': 386,
        'relation_is_connected': 9,
        'relation_is_on': 445,
        'relation_manages': 196,
        'relation_proves': 16642,
        'relation_quantifies': 44 * 2,
        'relation_refers_to': 354,
        'relation_uses': 2114,
    }

    expected_license_quantities = {
        'Oracle - database - enterprise': 328,
        'Oracle licensed by 25 NUP per Processor - database': 328 * 25,
        'Oracle - partitioning option / management pack': 328,
        'Oracle licensed by 25 NUP per Processor - partitioning': 328 * 25,
        'Oracle - diagnostics pack option / management pack': 328,
        'Oracle licensed by 25 NUP per Processor - diagnostics pack': 328 * 25,
        'Oracle - tuning pack option / management pack': 328,
        'Oracle licensed by 25 NUP per Processor - tuning pack': 328 * 25,
    }

    software_deployment_details_expected_line_count = {
        'All vCenters': 1,
        'vCenter': 2,
        'Datacenter': 2,
        'Cluster': 3,
        'Physical Machine': 16,
        'Virtual Machine L1': 3,
        'Database Instance': 3,
    }

    software_deployment_details_expected_values = {
        'Physical Machine': {
            ('Hardware Inventory Details', 'Number of Processors'): [2.0] * 16,
            ('Hardware Inventory Details', 'Cores per CPU'): [*[16.0] * 7, *[24.0] * 9],
            ('Hardware License Calculations', 'Core Factor'): [0.5] * 16,
        },
        'Database Instance': {
            ('Software Deployment & Usage Details', 'Instance Name'): ['05c589', '2c61365fdf', '427e0a85'],
        },
    }

    fmw_details_expected_line_count = 0

    entra_id_user_report_expected_values = {}

    required_license_report_expected_values = {}

    def test_run_tasks(self):
        self.run_tasks()


class Scenario003Test(RegressionTestCase):
    """DB and MW on Zones in LDOMs.

    The scenario contains the following evidence types:

    - CPU Queries
    - Review Lite
    - FMW output

    The expectation is to get the following infrastructure elements:

    - 1 physical server
    - 4 CPU pools that should be 'pool_default'
    - 10 virtual servers
        - 6 of type L1
        - 4 of type L2
    - 3 database instances

    """

    scenario = 'scenario003-mw_and_db_on_zones_in_ldoms'

    expected_failures = {
        'augmentation/machines_not_classified': '1 unmatched machine classification profiles in augmentation/machine_type_classification.MACHINE_TYPE_CLASSIFICATION',
        'consolidation/sanity_checks': '1 sanity check(s) failed',
        'consolidation/unbusted_ghosts': '6 unbusted ghosts were found',
        'identification/coverage_checks': '6 types of uncovered non-operating system SoftwareComponents found',
        'identification/identification': '1 section(s) with errors/messages',
        'identification/link_products_to_machines': '2563 software product(s) with errors',
        'raw_data_loading/middleware/comps/comps_xml': '1 invalid evidence files',
        'raw_data_loading/middleware/opmn/opmn_xml': '1 invalid evidence files',
        'raw_data_loading/validate_evidence_files': '2 invalid evidence file(s)',
        'raw_data_loading/validate_evidence_sets': '1 invalid evidence set(s)',
    }

    expected_counts = {
        'files_evidence_file': 64,
        'files_evidence_set': 8,
        'generic_file': 1870,
        'generic_processed_metadata': 54,
        'oracle_db_dba_advisor_tasks': 10,
        'oracle_db_dba_aws': 28,
        'oracle_db_dba_cpu_usage_statistics': 46,
        'oracle_db_dba_dv_realm': 6,
        'oracle_db_dba_dv_realm_auth': 3,
        'oracle_db_dba_feature_usage_statistics': 2476,
        'oracle_db_dba_objects': 190103,
        'oracle_db_dba_pdbs': 3,
        'oracle_db_dba_registry': 46,
        'oracle_db_dba_sql_profiles': 22,
        'oracle_db_dba_sqlset': 3,
        'oracle_db_dba_tables': 48,
        'oracle_db_dba_users': 368,
        'oracle_db_dual': 3,
        'oracle_db_gv_instance': 5,
        'oracle_db_gv_parameter': 451,
        'oracle_db_mgmt_admin_licenses': 19,
        'oracle_db_mgmt_license_definitions': 59,
        'oracle_db_mgmt_versions': 5,
        'oracle_db_registry_history': 58,
        'oracle_db_role_sys_privs': 1431,
        'oracle_db_sdo_feature_usage': 58,
        'oracle_db_sdo_geom_metadata_table': 138,
        'oracle_db_sys_context': 2,
        'oracle_db_user_role_privs': 208,
        'oracle_db_user_sys_privs': 671,
        'oracle_db_v_archive_dest_status': 2,
        'oracle_db_v_containers': 4,
        'oracle_db_v_database': 3,
        'oracle_db_v_dataguard_config': 3,
        'oracle_db_v_instance': 3,
        'oracle_db_v_license': 9,
        'oracle_db_v_option': 239,
        'oracle_db_v_parameter': 3,
        'oracle_db_v_session': 1543,
        'oracle_db_v_version': 7,
        'unix_date': 4,
        'unix_ldm_list': 6,
        'unix_ldm_list_devices_p_cpu': 1,
        'unix_ldm_list_devices_p_cpu_vcpu': 184,
        'unix_ldm_list_o_resgmt': 6,
        'unix_ldm_list_o_resgmt_core': 9,
        'unix_ldm_list_o_resgmt_constraint': 6,
        'unix_ldm_v': 1,
        'unix_prtdiag': 4,
        'unix_prtdiag_io_device': 9,
        'unix_prtdiag_virtual_cpus': 48,
        'unix_ps': 70,
        'unix_psrinfo': 18,
        'unix_uname': 5,
        'unix_virtinfo': 4,
        'unix_virtinfo_domain_role': 4,
        'unix_whoami': 4,
        'unix_zoneadm_cp': 4,
        'unix_zonecfg': 4,
        'unix_zonename': 4,
        'xml_files_xpath_matched': 47,
        'infrastructure_abstract_machine': 551,
        'infrastructure_database': 5625,
        'infrastructure_db_feature': 5385,
        'infrastructure_db_instance': 11,
        'infrastructure_ias_instance': 117,
        'infrastructure_ldom_configuration': 19,
        'infrastructure_software_component': 5451,
        'infrastructure_zone_configuration': 12,
        'infrastructure_zone_pool_configuration': 4,
        'tangible_cpu': 20,
        'tangible_physical_machine': 21,
        'consolidated_infrastructure_abstract_machine': 7,
        'consolidated_infrastructure_database': 5,
        'consolidated_infrastructure_db_feature': 239,
        'consolidated_infrastructure_db_instance': 3,
        'consolidated_infrastructure_ias_instance': 5,
        'consolidated_infrastructure_ldom_configuration': 6,
        'consolidated_infrastructure_software_component': 2874,
        'consolidated_infrastructure_zone_configuration': 4,
        'consolidated_infrastructure_zone_pool_configuration': 4,
        'consolidated_tangible_cpu': 1,
        'consolidated_tangible_physical_machine': 1,
        'hardware_models_cpu_model': len(cpus.CpuRepo),
        'hardware_models_physical_machine_model': len(physical_machines.PhysicalMachineRepo),
        'products_software_product': 2890,
        'licensing_required_license': 34 * 2,
        'licensing_entitlement_summary': BASE_ENTITLEMENTS_COUNT,
        'licensing_consumption': 34,
        'licensing_licensable_unit': 7,
        'licensing_metric_calculation_message': 145,
        'relation_belongs_to': 5852,
        'relation_consolidates': 17216,
        'relation_contains': 368,
        'relation_covers': 2958,
        'relation_excludes': 60,
        'relation_found_in': 201843,
        'relation_has': 40,
        'relation_is_allocated_to': 196,
        'relation_is_connected': 11,
        'relation_is_on': 569,
        'relation_manages': 27,
        'relation_points_to': 8,
        'relation_proves': 33812,
        'relation_quantifies': 100 * 2,
        'relation_refers_to': 37,
        'relation_uses': 7834,
    }

    # The NUP license quantities should be considered the sum of the ceil of each component: sum(ceil(core_factor * processors * nup_per_proc))
    # This notation is mainly relevant for non-1 core factors, especially in cases where the NUP quantity is not evenly divisible (such as 25 NUP per proc)
    expected_license_quantities = {
        'Oracle - active data guard option / management pack': 10,
        'Oracle licensed by 25 NUP per Processor - active data guard': math.ceil(0.5 * 25) + 25 + (8 * 25),
        'Oracle - advanced compression option / management pack': 9,
        'Oracle licensed by 25 NUP per Processor - advanced compression': math.ceil(0.5 * 25) + (8 * 25),
        'Oracle - database - enterprise': 2,
        'Oracle licensed by 25 NUP per Processor - database': math.ceil(0.5 * 25) + 25,
        'Oracle - diagnostics pack option / management pack': 10,
        'Oracle licensed by 25 NUP per Processor - diagnostics pack': math.ceil(0.5 * 25) + 25 + (8 * 25),
        'Oracle - partitioning option / management pack': 0,
        'Oracle licensed by 25 NUP per Processor - partitioning': math.ceil(0 * 25) + (0 * 25),
        'Oracle - real application clusters option / management pack': 9,
        'Oracle licensed by 25 NUP per Processor - real application clusters': math.ceil(0.5 * 25) + (8 * 25),
        'Oracle - tuning pack option / management pack': 10,
        'Oracle licensed by 25 NUP per Processor - tuning pack': math.ceil(0.5 * 25) + 25 + (8 * 25),
    }

    software_deployment_details_expected_line_count = {
        'CPU Pool 2': 4,
        'Physical Machine': 1,
        'Virtual Machine L1': 6,
        'Virtual Machine L2': 4,
        'Database Instance': 5,
    }

    software_deployment_details_expected_values = {
        'Physical Machine': {
            ('Hardware Inventory Details', 'Number of Processors'): [1],
            ('Hardware Inventory Details', 'Cores per CPU'): [32],
            ('Hardware License Calculations', 'Core Factor'): [0.5],
        },
        'CPU Pool 2': {
            ('Hardware Inventory Details', 'CPU Pool'): ['pool_default'] * 4,
        },
        'Virtual Machine L1': {
            ('Hardware Inventory Details', 'Virtual Machine L1'): [
                'secondary',
                '5ad-d2a-d6e41',
                'adfc-04a-d6e41',
                'adfc-e06-d6e41',
                '5ad-04a-d6e41',
                'e3b17f9-386bba5',
            ],
        },
        'Virtual Machine L2': {
            ('Hardware Inventory Details', 'Virtual Machine L2'): ['global'] * 4,
        },
        'Database Instance': {
            ('Software Deployment & Usage Details', 'Instance Name'): [
                '49679',
                '28f83eaa~5add6e4',
                '28f83eaa~cdb_root',
                '559a1d02~5add6e4',
                '559a1d02~cdb_root',
            ],
        },
    }

    fmw_details_expected_line_count = 29

    fmw_details_expected_machines = ['5ad-d2a-d6e41'] * 29

    entra_id_user_report_expected_values = {}

    required_license_report_expected_values = {}

    def test_run_tasks(self):
        self.run_tasks()


class Scenario004Test(RegressionTestCase):
    """DB on VMware.

    The scenario contains the following evidence types:

    - Oracle LMS
    - RVTools

    The expectation is to get the following infrastructure elements:

    - 1 datacenter
    - 5 clusters
    - 28 physical machines
    - 12 virtual machines of type L1
    - 24 unclassified machines
    - 41 database instances

    """

    scenario = 'scenario004-db_on_vmware'

    expected_failures = {
        'augmentation/machines_not_classified': '3 unmatched machine classification profiles in augmentation/machine_type_classification.MACHINE_TYPE_CLASSIFICATION',
        'consolidation/sanity_checks': '1 sanity check(s) failed',
        'consolidation/unbusted_ghosts': '188 unbusted ghosts were found',
        'identification/coverage_checks': '3 types of uncovered non-operating system SoftwareComponents found',
        'identification/identification': '2 section(s) with errors/messages',
        'identification/link_products_to_machines': '62 software product(s) with errors',
        'licensing/quantify': '1 section(s) with errors/messages',
        'raw_data_loading/oracle_lms/options/options_csv': '1 invalid evidence files',
        'raw_data_loading/validate_evidence_files': '1 invalid evidence file(s)',
        'raw_data_loading/validate_evidence_sets': '2 invalid evidence set(s)',
        'transformations/oracle_db/oracle_db_features': '3 section(s) with errors/messages',
    }

    expected_counts = {
        'files_evidence_file': 7,
        'files_evidence_set': 2,
        'generic_processed_metadata': 19,
        'oracle_db_dba_advisor_tasks': 16,
        'oracle_db_dba_aws': 54,
        'oracle_db_dba_cpu_usage_statistics': 57,
        'oracle_db_dba_dv_realm': 42,
        'oracle_db_dba_dv_realm_auth': 21,
        'oracle_db_dba_feature_usage_statistics': 3350,
        'oracle_db_dba_objects': 38356,
        'oracle_db_dba_olap_cubes': 2,
        'oracle_db_dba_recyclebin': 437,
        'oracle_db_dba_registry': 161,
        'oracle_db_dba_sqlset': 2,
        'oracle_db_dba_tables': 8,
        'oracle_db_dba_users': 14,
        'oracle_db_dual': 19,
        'oracle_db_gv_instance': 19,
        'oracle_db_gv_parameter': 1505,
        'oracle_db_mgmt_admin_licenses': 61,
        'oracle_db_mgmt_fu_license_map': 4,
        'oracle_db_mgmt_fu_registrations': 6,
        'oracle_db_mgmt_fu_statistics': 193,
        'oracle_db_mgmt_license_confirmation': 376,
        'oracle_db_mgmt_license_definitions': 642,
        'oracle_db_mgmt_licensed_targets': 373,
        'oracle_db_mgmt_target': 31,
        'oracle_db_mgmt_targets': 894,
        'oracle_db_mgmt_target_types': 6,
        'oracle_db_mgmt_versions': 33,
        'oracle_db_registry_history': 44,
        'oracle_db_role_sys_privs': 7308,
        'oracle_db_sdo_feature_usage': 169,
        'oracle_db_sdo_geom_metadata_table': 5,
        'oracle_db_user_role_privs': 826,
        'oracle_db_user_sys_privs': 3255,
        'oracle_db_v_archive_dest_status': 559,
        'oracle_db_v_containers': 9,
        'oracle_db_v_database': 28,
        'oracle_db_v_dataguard_config': 11,
        'oracle_db_v_instance': 19,
        'oracle_db_v_license': 18,
        'oracle_db_v_option': 1403,
        'oracle_db_v_version': 95,
        'rv_tools_v_host': 43,
        'rv_tools_v_info': 33,
        'infrastructure_abstract_machine': 519,
        'infrastructure_database': 40452,
        'infrastructure_db_feature': 40427,
        'infrastructure_db_instance': 291,
        'infrastructure_oem_feature': 18,
        'infrastructure_software_component': 39606,
        'infrastructure_virtual_configuration': 76,
        'infrastructure_vmware_virtual_configuration': 74,
        'tangible_cpu': 41,
        'tangible_physical_machine': 41,
        'consolidated_infrastructure_abstract_machine': 101,
        'consolidated_infrastructure_database': 139,
        'consolidated_infrastructure_db_feature': 1395,
        'consolidated_infrastructure_db_instance': 41,
        'consolidated_infrastructure_oem_feature': 18,
        'consolidated_infrastructure_software_component': 36044,
        'consolidated_infrastructure_virtual_configuration': 13,
        'consolidated_infrastructure_vmware_virtual_configuration': 74,
        'consolidated_tangible_cpu': 41,
        'consolidated_tangible_physical_machine': 41,
        'hardware_models_cpu_model': len(cpus.CpuRepo),
        'hardware_models_physical_machine_model': len(physical_machines.PhysicalMachineRepo),
        'products_software_product': 162,
        'licensing_required_license': 154,
        'licensing_entitlement_summary': BASE_ENTITLEMENTS_COUNT,
        'licensing_consumption': 74,
        'licensing_licensable_unit': 101,
        'licensing_metric_calculation_message': 9779,
        'relation_belongs_to': 51823,
        'relation_consolidates': 121545,
        'relation_contains': 89,
        'relation_covers': 310,
        'relation_excludes': 148,
        'relation_found_in': 60526,
        'relation_has': 599,
        'relation_identifies': 41,
        'relation_is_a': 148,
        'relation_is_connected': 56,
        'relation_is_on': 663,
        'relation_joined_with': 1119,
        'relation_manages': 555,
        'relation_proves': 243041,
        'relation_quantifies': 390,
        'relation_refers_to': 132,
        'relation_uses': 74683,
    }

    expected_license_quantities = {
        'Oracle - advanced compression option / management pack': 808,
        'Oracle licensed by 25 NUP per Processor - advanced compression': 808 * 25,
        'Oracle - advanced security option / management pack': 8,
        'Oracle licensed by 25 NUP per Processor - advanced security': 8 * 25,
        'Oracle - cloud management pack option / management pack': 24,
        'Oracle licensed by 25 NUP per Processor - cloud management pack': 24 * 25,
        'Oracle - data masking subsetting pack option / management pack': 24,
        'Oracle licensed by 25 NUP per Processor - data masking subsetting pack': 24 * 25,
        'Oracle - database - enterprise': 848,
        'Oracle licensed by 25 NUP per Processor - database': 848 * 25,
        'Oracle - diagnostics pack option / management pack': 832,
        'Oracle licensed by 25 NUP per Processor - diagnostics pack': 832 * 25,
        'Oracle - lifecycle management pack option / management pack': 24,
        'Oracle licensed by 25 NUP per Processor - lifecycle management pack': 24 * 25,
        'Oracle - partitioning option / management pack': 816,
        'Oracle licensed by 25 NUP per Processor - partitioning': 816 * 25,
        'Oracle - test data management pack option / management pack': 24,
        'Oracle - tuning pack option / management pack': 832,
        'Oracle licensed by 25 NUP per Processor - tuning pack': 832 * 25,
    }

    software_deployment_details_expected_line_count = {
        'Cluster': 11,
        'Database Instance': 41,
        'Datacenter': 1,
        'Physical Machine': 41,
        'Unclassified': 24,
        'Virtual Machine L1': 12,
    }

    software_deployment_details_expected_values = {}

    fmw_details_expected_line_count = 0

    entra_id_user_report_expected_values = {}

    required_license_report_expected_values = {
        'Required Licenses Summary': {
            'Product Name': [
                'Database',
                'Advanced Compression',
                'Advanced Security',
                'Partitioning',
                'Cloud Management Pack',
                'Data Masking Subsetting Pack',
                'Diagnostics Pack',
                'Lifecycle Management Pack',
                'Tuning Pack',
            ],
            'License Quantity': [
                848,
                808,
                8,
                816,
                24,
                24,
                832,
                24,
                832,
            ],
        },
    }

    def test_run_tasks(self):
        self.run_tasks()


class Scenario005Test(RegressionTestCase):
    """Microsoft Data Layer with MS Servers and MS SQL on VMWare.

    The scenario contains the following evidence types:

    - MAS Lansweeper
    - RVTools

    The expectation is to get the following infrastructure elements in 5_microsoft_software_deployment_details:

    - 5 vCenters
    - 11 datacenters
    - 9 clusters
    - 37 physical servers
    - 57 virtual machines of type L1
    - 3 unclassified machines
    - 118 database instances

    """

    scenario = 'scenario005-ms_data_layer'

    expected_failures = {
        'raw_data_loading/validate_evidence_files': '1 invalid evidence file(s)',
        'raw_data_loading/validate_evidence_sets': '2 invalid evidence set(s)',
        'augmentation/machines_not_classified': '4 unmatched machine classification profiles in augmentation/machine_type_classification.MACHINE_TYPE_CLASSIFICATION',
        'identification/coverage_checks': '2 types of uncovered non-operating system SoftwareComponents and/or SapTransactions and/or EbsResponsibilities found',
        'transformations/lansweeper/lansweeper': '6 section(s) with errors/messages',
        'raw_data_loading/lansweeper/mas_export/mas_export': '1 invalid evidence files',
        'consolidation/unbusted_ghosts': '74 unbusted ghosts were found',
    }

    expected_counts = {
        'files_evidence_file': 2,
        'files_evidence_set': 2,
        'lansweeper_ad_users': 60,
        'lansweeper_all_devices': 52,
        'lansweeper_all_physical_servers': 3,
        'lansweeper_all_software': 1596,
        'lansweeper_all_sql_servers': 42,
        'lansweeper_all_virtual_machines': 47,
        'lansweeper_dc_overview': 5,
        'lansweeper_logged_on_users_per_device': 163,
        'rv_tools_v_cluster': 7,
        'rv_tools_v_host': 30,
        'rv_tools_v_info': 49,
        'infrastructure_abstract_machine': 2147,
        'infrastructure_database': 42,
        'infrastructure_db_instance': 120,
        'infrastructure_hyperv_configuration': 5,
        'infrastructure_software_component': 432,
        'infrastructure_virtual_configuration': 221,
        'infrastructure_vmware_virtual_configuration': 196,
        'tangible_cpu': 41,
        'tangible_physical_machine': 41,
        'consolidated_infrastructure_abstract_machine': 104,
        'consolidated_infrastructure_database': 42,
        'consolidated_infrastructure_db_instance': 120,
        'consolidated_infrastructure_hyperv_configuration': 5,
        'consolidated_infrastructure_software_component': 224,
        'consolidated_infrastructure_virtual_configuration': 24,
        'consolidated_infrastructure_vmware_virtual_configuration': 118,
        'consolidated_tangible_cpu': 37,
        'consolidated_tangible_physical_machine': 37,
        'hardware_models_cpu_model': len(cpus.CpuRepo),
        'hardware_models_physical_machine_model': len(physical_machines.PhysicalMachineRepo),
        'licensing_entitlement_summary': BASE_ENTITLEMENTS_COUNT,
        'licensing_licensable_unit': 104,
        'licensing_metric_calculation_message': 10348,
        'relation_belongs_to': 10452,
        'relation_identifies': 30,
        'relation_consolidates': 3245,
        'relation_contains': 80,
        'relation_found_in': 2054,
        'relation_has': 511,
        'relation_is_a': 324,
        'relation_is_connected': 84,
        'relation_is_on': 734,
        'relation_manages': 90,
        'relation_proves': 6284,
        'relation_refers_to': 439,
    }

    expected_license_quantities = {}

    software_deployment_details_expected_line_count = {
        'Cluster': 6,
        'Database Instance': 120,
        'Datacenter': 11,
        'Physical Machine': 37,
    }

    software_deployment_details_expected_values = {}

    fmw_details_expected_line_count = 0

    entra_id_user_report_expected_values = {}

    required_license_report_expected_values = {}

    def test_run_tasks(self):
        self.run_tasks()


class Scenario006Test(RegressionTestCase):
    """Microsoft M365 data.

    The scenario contains the following evidence types:

    - Microsoft

    The expectation is to get the following elements in 5_entra_id_user_report:

    - 15 users with active licenses

    """

    scenario = 'scenario006-microsoft_m365'

    expected_failures = {
        'discovery/evidence_sets': 'Some Microsoft data was not provided through Zyncc Workflow',
        'identification/coverage_checks': '6 types of uncovered non-operating system SoftwareComponents and/or SapTransactions and/or EbsResponsibilities found',
    }

    expected_counts = {
        'files_evidence_file': 13,
        'files_evidence_set': 1,
        'microsoft_co_pilot_activity_user_detail': 2,
        'microsoft_entra_id_users_last_login': 14,
        'microsoft_mailbox_usage': 13,
        'microsoft_microsoft_audit': 140,
        'microsoft_o365_activation_user_detail': 20,
        'microsoft_o365_active_user': 11,
        'microsoft_onedrive_usage_account': 11,
        'microsoft_product_list': 17,
        'microsoft_project_activity_user': 8,
        'microsoft_proplus_usage_user': 11,
        'microsoft_teams_phone_pstn_calls': 1,
        'microsoft_user': 20,
        'microsoft_visio_usage': 9,
        'infrastructure_entra_id_account': 291,
        'infrastructure_feature': 3,
        'infrastructure_microsoft_assigned_product': 113,
        'infrastructure_mobile_component': 16,
        'infrastructure_online_component': 58,
        'infrastructure_software_component': 199,
        'infrastructure_usage': 257,
        'infrastructure_web_component': 44,
        'tangible_individual': 40,
        'consolidated_infrastructure_entra_id_account': 20,
        'consolidated_infrastructure_feature': 3,
        'consolidated_infrastructure_microsoft_assigned_product': 18,
        'consolidated_infrastructure_mobile_component': 16,
        'consolidated_infrastructure_online_component': 47,
        'consolidated_infrastructure_software_component': 199,
        'consolidated_infrastructure_usage': 246,
        'consolidated_infrastructure_web_component': 44,
        'consolidated_tangible_individual': 20,
        'hardware_models_cpu_model': len(cpus.CpuRepo),
        'hardware_models_physical_machine_model': len(physical_machines.PhysicalMachineRepo),
        'licensing_entitlement_summary': BASE_ENTITLEMENTS_COUNT,
        'licensing_licensable_unit': 20,
        'relation_accesses': 646,
        'relation_belongs_to': 20,
        'relation_consolidates': 1021,
        'relation_contains': 13,
        'relation_creates': 492,
        'relation_found_in': 277,
        'relation_is_allocated_to': 144,
        'relation_proves': 1963,
        'relation_uses': 40,
    }

    expected_license_quantities = {}

    software_deployment_details_expected_line_count = {}

    software_deployment_details_expected_values = {}

    fmw_details_expected_line_count = 0

    entra_id_user_report_expected_values = {
        'Optimization Details': {
            'Days Since Creation': [
                390,
                1495,
                1983,
                3028,
                3020,
                2218,
                431,
                2218,
                1706,
                1305,
                2218,
                171,
                2218,
                1479,
                3020,
            ],
            'Days Since Login': [
                None,
                None,
                209,
                None,
                None,
                206,
                206,
                205,
                331,
                None,
                None,
                None,
                205,
                None,
                0,
            ],
        },
        'OneDrive': {
            'OneDrive for Business Plan': [*['OneDrive Buss Plan 2'] * 11, *[None] * 4],
            'Current file storage usage (%)': [
                '0.00%',
                '0.00%',
                '0.02%',
                '0.00%',
                '0.10%',
                '0.14%',
                '0.00%',
                '0.20%',
                '0.00%',
                None,
                None,
                None,
                '0.13%',
                None,
                '0.00%',
            ],
        },
        'Phone': {
            'License Type': [
                'E5',
                None,
                'E5',
                None,
                None,
                'E5',
                'E5',
                'E5',
                'E5',
                None,
                None,
                None,
                'E5',
                None,
                None,
            ],
            '# Direct Routing calls': [0.0] * 15,
            '# PSTN calls': [*[0.0] * 14, 1],
            '# PSTN inbound calls': [0.0] * 15,
            '# PSTN outbound calls': [*[0.0] * 14, 1],
            'Teams Phone activity': [*[0.0] * 14, 1],
            'Optimizing oppty': [*['inactive'] * 7, *[None] * 8],
        },
        'Power BI': {
            'License Type': [
                'E5',
                'standalone',
                'E5',
                'standalone',
                None,
                'E5',
                'E5',
                'E5',
                'E5',
                None,
                None,
                None,
                'E5',
                None,
                None,
            ],
            '# Activities': [0, 109, 0, 13, 16, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0],
            'Power BI activity': [0, 1, 0, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0],
            'Optimizing oppty': [
                'inactive',
                None,
                'inactive',
                None,
                None,
                'inactive',
                'inactive',
                'inactive',
                'inactive',
                None,
                None,
                None,
                'inactive',
                None,
                None,
            ],
        },
        'Copilot': {
            'License Type': [*[None] * 13, 'CopilotM365', None],
            'Copilot M365 usage': [*[0] * 13, 1, 1],
            'Copilot Chat (Work)': [*[0] * 13, 1, 1],
            'Copilot in Teams': [*[0] * 13, 1, 1],
            'Copilot in Word': [*[0] * 14, 1],
            'Copilot in Excel': [*[0] * 14, 1],
            'Copilot in PwrPoint': [*[0] * 14, 1],
            'Copilot in Outlook': [*[0] * 14, 1],
            'Copilot in OneNote': [*[0] * 14, 1],
            'Copilot in Loop': [*[0] * 14, 1],
            'Optimizing oppty': [*[None] * 15],
        },
        'Licenses': {
            'Product Title': [
                'Dynamics 365 Business Central for IWs',
                'Exchange Online (Abonnement 2)',
                'Microsoft 365 E5',
                'Microsoft Copilot for Microsoft 365',
                'Microsoft Entra ID P2',
                'Microsoft Fabric (gratis)',
                'Microsoft Power Apps Plan 2 Trial',
                'Microsoft Power Apps for Developer',
                'Microsoft Power Automate Free',
                'Microsoft Teams-ruimten Pro',
                'Power BI Pro',
                'Proefabonnement Microsoft Stream',
                'Project Abonnement 3',
                'Project Abonnement 5',
                'Project Online Essentials',
                'Visio Abonnement 2',
                'Windows 10 Enterprise E5',
            ],
            'Total Licenses': [
                '10000',
                '15',
                '1750',
                '10000',
                '5',
                'Onbeperkt',
                '10000',
                '10000',
                '10000',
                '5',
                '6',
                'Onbeperkt',
                '12',
                '5',
                '50',
                '20',
                '2750',
            ],
            'Currently Assigned': [
                0,
                15,
                1715,
                5,
                5,
                24,
                1,
                3,
                734,
                4,
                6,
                15,
                12,
                3,
                40,
                19,
                0,
            ],
        },
    }

    required_license_report_expected_values = {}

    def test_run_tasks(self):
        self.run_tasks()


class Scenario007Test(RegressionTestCase):
    """EBS data only.

    The scenario contains the following evidence types:

    - EBS

    """

    scenario = 'scenario007-ebs'

    expected_failures = {
        'raw_data_loading/validate_evidence_files': '1 invalid evidence file(s)',
        'raw_data_loading/validate_evidence_sets': '1 invalid evidence set(s)',
        'augmentation/machines_not_classified': '1 unmatched machine classification profiles in augmentation/machine_type_classification.MACHINE_TYPE_CLASSIFICATION',
        'identification/coverage_checks': '1439 types of uncovered non-operating system SoftwareComponents and/or SapTransactions and/or EbsResponsibilities found',
        'identification/link_products_to_individuals': '341 software product(s) with errors',
        'raw_data_loading/ebs/lst_usage_based/lst_usage_based_txt': '1 invalid evidence files',
    }

    expected_counts = {
        'files_evidence_file': 25,
        'files_evidence_set': 1,
        'ebs_advanced_pricing_installation': 1,
        'ebs_datetrack_history': 3,
        'ebs_fnd_application': 281,
        'ebs_fnd_application_tl': 562,
        'ebs_fnd_form_functions': 100,
        'ebs_fnd_form_functions_tl': 101,
        'ebs_fnd_login_responsibilities': 74,
        'ebs_fnd_logins': 48,
        'ebs_fnd_menu_entries': 100,
        'ebs_fnd_menu_entries_tl': 100,
        'ebs_fnd_menus': 100,
        'ebs_fnd_menus_tl': 100,
        'ebs_fnd_nodes': 1,
        'ebs_fnd_product_groups': 1,
        'ebs_fnd_product_installations': 203,
        'ebs_fnd_profile_option_values': 2,
        'ebs_fnd_resp_functions': 100,
        'ebs_fnd_responsibility': 1925,
        'ebs_fnd_responsibility_tl': 3850,
        'ebs_fnd_security_groups': 2,
        'ebs_fnd_user': 4449,
        'ebs_fnd_user_resp_groups': 100,
        'ebs_fnd_user_resp_groups_all': 10740,
        'ebs_hre_total_employees': 3,
        'ebs_hr_legislation_installations': 5,
        'ebs_hr_persons_per_system_person_type': 19,
        'ebs_hrp_total_ex_employees': 1,
        'ebs_icx_sessions': 99,
        'ebs_incentive_compensation': 1,
        'ebs_legislative_data': 3,
        'ebs_oe_order_headers_all': 100,
        'ebs_oe_order_lines_all': 100,
        'ebs_oe_order_sources': 33,
        'ebs_ota_total_trainees': 1,
        'ebs_per_addresses': 4,
        'ebs_aggregate_purchase_intelligence_purchase_lines': 2,
        'ebs_wf_local_user_roles': 100,
        'ebs_wf_user_role_assignments': 100,
        'oracle_db_dual': 16,
        'oracle_db_v_database': 1,
        'oracle_db_v_instance': 1,
        'oracle_db_v_session': 1,
        'oracle_db_v_version': 1,
        'infrastructure_abstract_machine': 2,
        'infrastructure_db_instance': 1,
        'infrastructure_ebs_application': 17432,
        'infrastructure_ebs_authorization': 10740,
        'infrastructure_ebs_login': 122,
        'infrastructure_ebs_responsibility': 16589,
        'infrastructure_ebs_user': 15237,
        'infrastructure_software_component': 2,
        'tangible_individual': 15237,
        'consolidated_infrastructure_abstract_machine': 1,
        'consolidated_infrastructure_db_instance': 1,
        'consolidated_infrastructure_ebs_application': 282,
        'consolidated_infrastructure_ebs_authorization': 10740,
        'consolidated_infrastructure_ebs_login': 48,
        'consolidated_infrastructure_ebs_responsibility': 1941,
        'consolidated_infrastructure_ebs_user': 4449,
        'consolidated_infrastructure_software_component': 1,
        'consolidated_tangible_individual': 4449,
        'products_software_product': 1466,
        'hardware_models_cpu_model': 3488,
        'hardware_models_physical_machine_model': 11,
        'licensing_consumption': 2,
        'licensing_entitlement_summary': BASE_ENTITLEMENTS_COUNT,
        'licensing_licensable_unit': 4450,
        'licensing_metric_calculation_message': 31,
        'licensing_required_license': 5822,
        'relation_accesses': 119,
        'relation_belongs_to': 64381,
        'relation_consolidates': 75362,
        'relation_contains': 25,
        'relation_covers': 1470,
        'relation_creates': 96,
        'relation_excludes': 4,
        'relation_found_in': 23542,
        'relation_has': 21482,
        'relation_is_authorized_to_use': 21480,
        'relation_is_on': 2,
        'relation_is_part_of': 18531,
        'relation_proves': 150724,
        'relation_quantifies': 59227,
        'relation_uses': 19686,
    }

    expected_license_quantities = {
        'Oracle licensed by 25 NUP per Processor - database': 200,
        'Oracle - database - enterprise': 8,
    }

    software_deployment_details_expected_line_count = {}

    software_deployment_details_expected_values = {}

    fmw_details_expected_line_count = 0

    entra_id_user_report_expected_values = {}

    required_license_report_expected_values = {}

    def test_run_tasks(self):
        self.run_tasks()


class Scenario008Test(RegressionTestCase):
    """Hyperion data only.

    The scenario contains the following evidence types:

    - Hyperion provisioning reporting txt

    It is expected to result in 49 hyperion users with roles in groups.

    """

    scenario = 'scenario008-hyperion'

    expected_failures = {
        'transformations/hyperion/hyperion': '1 section(s) with errors/messages',
    }

    expected_counts = {
        'files_evidence_file': 1,
        'files_evidence_set': 1,
        'generic_processed_metadata': 1,
        'hyperion_provisioning': 4811,
        'infrastructure_hyperion_application_group': 1225,
        'infrastructure_hyperion_applications': 1225,
        'infrastructure_hyperion_roles': 1225,
        'infrastructure_hyperion_user': 1225,
        'infrastructure_hyperion_user_group': 1225,
        'consolidated_infrastructure_hyperion_application_group': 2,
        'consolidated_infrastructure_hyperion_applications': 2,
        'consolidated_infrastructure_hyperion_roles': 1225,
        'consolidated_infrastructure_hyperion_user': 49,
        'consolidated_infrastructure_hyperion_user_group': 1225,
        'hardware_models_cpu_model': 3488,
        'hardware_models_physical_machine_model': 11,
        'licensing_entitlement_summary': BASE_ENTITLEMENTS_COUNT,
        'relation_consolidates': 6125,
        'relation_contains': 1,
        'relation_found_in': 4812,
        'relation_is_a': 4900,
        'relation_is_authorized_to_use': 3772,
        'relation_is_part_of': 3677,
        'relation_proves': 12250,
        'relation_uses': 2450,
    }

    expected_license_quantities = {}

    software_deployment_details_expected_line_count = {}

    software_deployment_details_expected_values = {}

    fmw_details_expected_line_count = 0

    entra_id_user_report_expected_values = {}

    required_license_report_expected_values = {}

    def test_run_tasks(self):
        self.run_tasks()


class Scenario009Test(RegressionTestCase):
    """Provided, SEO, ZWF Workflow raw data.

    Dataset includes:
    - 2 TDV
    - 1 OEM Mapping,
    - Software Entitlement Overview,
    - ZWF Metadata:
        - Assesment answers,
        - Zync metadata,
        - Events Log,
    - 11 LMS CPUQ
    - 11 Review Light sets
        including one 1 AWS Cloud database
    """

    scenario = 'scenario009-provided_zwf_seo'

    expected_failures = {
        'raw_data_loading/validate_evidence_files': 'Unexpected task failure with: 3 invalid evidence file(s)',
        'raw_data_loading/validate_evidence_sets': 'Unexpected task failure with: 3 invalid evidence set(s)',
        'augmentation/machines_not_classified': 'Unexpected task failure with: 2 unmatched machine classification profiles in augmentation/machine_type_classification.MACHINE_TYPE_CLASSIFICATION',
        'consolidation/unbusted_ghosts': 'Unexpected task failure with: 18 unbusted ghosts were found',
        'consolidation/sanity_checks': 'Unexpected task failure with: 1 sanity check(s) failed',
        'identification/identification': 'Unexpected task failure with: 11 section(s) with errors/messages',
        'identification/link_products_to_machines': 'Unexpected task failure with: 19 software product(s) with errors',
        'identification/coverage_checks': 'Unexpected task failure with: 2 types of uncovered non-operating system SoftwareComponents and/or SapTransactions and/or EbsResponsibilities found',
        'transformations/oracle_db/oracle_db_features': 'Unexpected task failure with: 4 section(s) with errors/messages',
        'raw_data_loading/review_lite/users/users_csv': 'Unexpected task failure with: 1 invalid evidence files',
    }

    expected_counts = {
        'files_evidence_file': 262,
        'files_evidence_set': 40,
        'generic_processed_metadata': 110,
        'oracle_db_dba_cpu_usage_statistics': 38,
        'oracle_db_dba_feature_usage_statistics': 10058,
        'oracle_db_dba_indexes': 383,
        'oracle_db_dba_lob_partitions': 30,
        'oracle_db_dba_lobs': 83,
        'oracle_db_dba_objects': 18400,
        'oracle_db_dba_pdbs': 30,
        'oracle_db_dba_registry': 184,
        'oracle_db_dba_tables': 411,
        'oracle_db_dba_tab_partitions': 1110,
        'oracle_db_dba_users': 810,
        'oracle_db_dual': 23,
        'oracle_db_gv_instance': 22,
        'oracle_db_gv_parameter': 2066,
        'oracle_db_registry_history': 125,
        'oracle_db_role_sys_privs': 9097,
        'oracle_db_sys_context': 22,
        'oracle_db_user_role_privs': 1527,
        'oracle_db_user_sys_privs': 4712,
        'oracle_db_v_archive_dest_status': 15,
        'oracle_db_v_block_change_tracking': 1,
        'oracle_db_v_containers': 43,
        'oracle_db_v_database': 22,
        'oracle_db_v_dataguard_config': 21,
        'oracle_db_v_instance': 22,
        'oracle_db_v_license': 50,
        'oracle_db_v_option': 1913,
        'oracle_db_v_parameter': 26,
        'oracle_db_v_session': 13087,
        'oracle_db_v_version': 26,
        'provided_database_completeness': 11,
        'provided_machine_completeness': 1,
        'provided_oem_mapping': 9,
        'transactions_price_list': 156,
        'transactions_purchase_details': 350,
        'unix_cpuinfo': 182,
        'unix_date': 11,
        'unix_dmidecode': 11,
        'unix_dmi_table': 915,
        'unix_dmi_type1_decoded_values': 22,
        'unix_dmi_type4_decoded_values': 904,
        'unix_lscpu': 11,
        'unix_lscpu_numa_nodes': 17,
        'unix_uname': 11,
        'unix_whoami': 11,
        'entitlements_entitlement': 350,
        'entitlements_price_list': 156,
        'infrastructure_abstract_machine': 323,
        'infrastructure_database': 23635,
        'infrastructure_db_feature': 23316,
        'infrastructure_db_instance': 84,
        'infrastructure_software_component': 20319,
        'infrastructure_virtual_configuration': 7,
        'infrastructure_vmware_virtual_configuration': 7,
        'tag_tag': 4,
        'tangible_cpu': 140,
        'tangible_numa_node': 10,
        'tangible_physical_machine': 144,
        'consolidated_entitlements_entitlement': 350,
        'consolidated_entitlements_price_list': 156,
        'consolidated_infrastructure_abstract_machine': 16,
        'consolidated_infrastructure_database': 54,
        'consolidated_infrastructure_db_feature': 2493,
        'consolidated_infrastructure_db_instance': 16,
        'consolidated_infrastructure_software_component': 5772,
        'consolidated_infrastructure_virtual_configuration': 7,
        'consolidated_infrastructure_vmware_virtual_configuration': 7,
        'consolidated_tag_tag': 2,
        'consolidated_tangible_cpu': 4,
        'consolidated_tangible_numa_node': 10,
        'consolidated_tangible_physical_machine': 4,
        'products_software_product': 173,
        'hardware_models_cpu_model': 3488,
        'hardware_models_physical_machine_model': 11,
        'licensing_consumption': 122,
        'licensing_entitlement_summary': BASE_ENTITLEMENTS_COUNT + 259,
        'licensing_licensable_unit': 16,
        'licensing_metric_calculation_message': 372,
        'licensing_required_license': 244,
        'relation_applies_to': 6,
        'relation_backs_up': 27,
        'relation_belongs_to': 26345,
        'relation_consolidates': 68495,
        'relation_contains': 2465,
        'relation_covers': 417,
        'relation_excludes': 192,
        'relation_found_in': 72848,
        'relation_has': 98,
        'relation_is_a': 14,
        'relation_is_connected': 78,
        'relation_is_on': 249,
        'relation_proves': 136944,
        'relation_quantifies': 592,
        'relation_refers_to': 16,
        'relation_summarizes': 350,
        'relation_uses': 25989,
    }

    expected_license_quantities = {
        'Oracle - active data guard option / management pack': 16,
        'Oracle - database - enterprise': 128,
        'Oracle - diagnostics pack option / management pack': 112,
        'Oracle - real application testing option / management pack': 16,
        'Oracle - tuning pack option / management pack': 112,
        'Oracle licensed by 25 NUP per Processor - active data guard': 400,
        'Oracle licensed by 25 NUP per Processor - database': 3200,
        'Oracle licensed by 25 NUP per Processor - diagnostics pack': 2800,
        'Oracle licensed by 25 NUP per Processor - real application testing': 400,
        'Oracle licensed by 25 NUP per Processor - tuning pack': 2800,
    }

    software_deployment_details_expected_line_count = {}

    software_deployment_details_expected_values = {}

    fmw_details_expected_line_count = 0

    entra_id_user_report_expected_values = {}

    required_license_report_expected_values = {}

    def test_run_tasks(self):
        self.run_tasks()
