# %%
import random
import tempfile

from pathlib import Path

from zae_data_models import files

from taskrunner.consts import settings
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from discovery import catalog, evidence_files


class EvidenceFilesTest(ZaeTestCase):
    def test_find_files(self):
        evidence_file_paths = set()

        with self.subTest('No files'):
            self.assertEqual(([], []), evidence_files.find_files(evidence_file_paths))

        (settings.input_path / '.DS_Store').touch()
        (settings.input_path / 'metadata.yml').touch()

        with self.subTest('Only ignored files'):
            self.assertEqual(([], []), evidence_files.find_files(evidence_file_paths))

        (settings.input_path / 'ignored_files').mkdir()
        (settings.input_path / 'ignored_files/bashir.csv').touch()
        (settings.input_path / 'project_ignored_files').mkdir()
        (settings.input_path / 'project_ignored_files/bashir.csv').touch()

        with self.subTest('Files in ignored directories'):
            self.assertEqual(([], []), evidence_files.find_files(evidence_file_paths))

        (settings.input_path / 'bashir.xml').touch()
        (settings.input_path / 'zimmerman.csv').touch()

        with self.subTest('Find not-ignored files'):
            self.assertCountEqual(
                [
                    settings.input_path / 'bashir.xml',
                    settings.input_path / 'zimmerman.csv',
                ],
                evidence_files.find_files(evidence_file_paths)[0],
            )

        (settings.input_path / 'CRUSHER.txt').touch()

        with self.subTest('Check whether capitalized files are found correctly'):
            self.assertIn(
                settings.input_path / 'CRUSHER.txt',
                evidence_files.find_files(evidence_file_paths)[0],
            )

        (settings.input_path / 'emh').mkdir()

        with self.subTest('Empty directory'):
            self.assertIn(
                settings.input_path / 'emh',
                evidence_files.find_files(evidence_file_paths)[1],
            )

        (settings.input_path / 'asdfasdfasdf\udcf9ajklsdfhasdf.xml').touch()

        with self.subTest('Raise exception if unencodable character in file name'):
            with self.assertRaises(ValueError):
                evidence_files.find_files(evidence_file_paths)

        (settings.input_path / 'asdfasdfasdf\udcf9').mkdir()
        (settings.input_path / 'asdfasdfasdf\udcf9/asdfasdfasdf\udcf9.xml').touch()

        with self.subTest('Raise exception if unencodable character in folder name'):
            with self.assertRaises(ValueError):
                evidence_files.find_files(evidence_file_paths)

    def test_determine_file_statistics(self):
        content = b'Script run\nScript data\n'
        with tempfile.NamedTemporaryFile(suffix='.txt') as tmpfile:
            tmpfile.write(content)
            tmpfile.flush()
            statistics = evidence_files.determine_file_statistics(Path(tmpfile.name))
        self.assertEqual(
            {
                'line_count': 2,
                'size': 23,
                'md5': '41a03a456788b110fc624de5225d286a',
                'sha1': '86da88e87355e638ccc3e3a6ab41603729f98239',
            },
            statistics,
        )

    def test_determine_file_statistics_empty(self):
        with tempfile.NamedTemporaryFile(suffix='.txt') as tmpfile:
            statistics = evidence_files.determine_file_statistics(Path(tmpfile.name))
        self.assertEqual(
            {
                'line_count': 0,
                'size': 0,
                'md5': 'd41d8cd98f00b204e9800998ecf8427e',
                'sha1': 'da39a3ee5e6b4b0d3255bfef95601890afd80709',
            },
            statistics,
        )

    def test_identify_file(self):
        combinations = [
            ('azure_exports', 'sql_paas', '', 'ahb_sqlpaas_2024.csv'),
            ('azure_exports', 'sql_paas', '', 'AHB-SQLPaaS.csv'),
            ('azure_exports', 'sql_paas', '', 'AzureResourceGraphResults-AHB-20260408-duoplus-SQLPaaS.csv'),
            ('azure_exports', 'sql_vms', '', 'ahb_sqlvms_2024.csv'),
            ('azure_exports', 'sql_vms', '', 'AHB-SQLVMs.csv'),
            ('azure_exports', 'sql_vms', '', 'AzureResourceGraphResults-AHB-20260408-duoplus-SQLVM.csv'),
            ('azure_exports', 'windows_srv_vms', '', 'ahb_windowssrvvms_2024.csv'),
            ('azure_exports', 'windows_srv_vms', '', 'AHB-WindowsVMs.csv'),
            ('azure_exports', 'windows_srv_vms', '', 'AzureResourceGraphResults-AHB-20260408-duoplus-WindowsSrvVM.csv'),
            ('ansible', 'ansible_software', '_bashir', 'oraclejava_bashir.xlsx'),
            ('cpu_queries', 'lms_cpuq', '', 'bashir-cpuq.txt'),
            ('cpu_queries', 'lms_cpuq', '', 'bashir-ct_cpuq.txt'),
            ('cpu_queries', 'lms_cpuq', '', 'bashir-lms_cpuq.txt'),
            ('ebs', 'fnd_application', 'bashir_', 'bashir_fnd_application.csv'),
            ('ebs', 'fnd_application_tl', 'bashir_', 'bashir_fnd_application_tl.csv'),
            ('ebs', 'fnd_form_functions', 'bashir_', 'bashir_fnd_form_functions.csv'),
            ('ebs', 'fnd_form_functions_tl', 'bashir_', 'bashir_fnd_form_functions_tl.csv'),
            ('ebs', 'fnd_login_responsibilities', 'bashir_', 'bashir_fnd_login_responsibilities.csv'),
            ('ebs', 'fnd_logins', 'bashir_', 'bashir_fnd_logins.csv'),
            ('ebs', 'fnd_menu_entries', 'bashir_', 'bashir_fnd_menu_entries.csv'),
            ('ebs', 'fnd_menu_entries_tl', 'bashir_', 'bashir_fnd_menu_entries_tl.csv'),
            ('ebs', 'fnd_menus', 'bashir_', 'bashir_fnd_menus.csv'),
            ('ebs', 'fnd_menus_tl', 'bashir_', 'bashir_fnd_menus_tl.csv'),
            ('ebs', 'fnd_product_installations', 'bashir_', 'bashir_fnd_product_installations.csv'),
            ('ebs', 'fnd_resp_functions', 'bashir_', 'bashir_fnd_resp_functions.csv'),
            ('ebs', 'fnd_responsibility', 'bashir_', 'bashir_fnd_responsibility.csv'),
            ('ebs', 'fnd_responsibility_tl', 'bashir_', 'bashir_fnd_responsibility_tl.csv'),
            ('ebs', 'fnd_security_groups', 'bashir_', 'bashir_fnd_security_groups.csv'),
            ('ebs', 'fnd_user', 'bashir_', 'bashir_fnd_user.csv'),
            ('ebs', 'fnd_user_resp_groups', 'bashir_', 'bashir_fnd_user_resp_groups.csv'),
            ('ebs', 'fnd_user_resp_groups_all', 'bashir_', 'bashir_fnd_user_resp_groups_all.csv'),
            ('ebs', 'fnd_user_responsibility', 'bashir_', 'bashir_fnd_user_responsibility.csv'),
            ('ebs', 'icx_sessions', 'bashir_', 'bashir_icx_sessions.csv'),
            ('ebs', 'lst_usage_based', 'bashir_', 'bashir_lst_usage_based.txt'),
            ('ebs', 'oe_order_headers_all', 'bashir_', 'bashir_oe_order_headers_all.csv'),
            ('ebs', 'oe_order_lines_all', 'bashir_', 'bashir_oe_order_lines_all.csv'),
            ('ebs', 'oe_order_sources', 'bashir_', 'bashir_oe_order_sources.csv'),
            ('ebs', 'username_mapping', 'bashir_', 'bashir_username_mapping.csv'),
            ('ebs', 'wf_local_user_roles', 'bashir_', 'bashir_wf_local_user_roles.csv'),
            ('ebs', 'wf_user_role_assignments', 'bashir_', 'bashir_wf_user_role_assignments.csv'),
            ('fnms_reports', 'all_inventory', '', 'bashir_all inventory zimmerman.csv'),
            ('fnms_reports', 'all_inventory', '', 'bashir_all_inventory_zimmerman.csv'),
            ('fnms_reports', 'all_inventory', '', 'computerproperties.csv'),
            ('fnms_reports', 'application_transparency_report', '', 'transparencyreport_20250924.csv'),
            ('fnms_reports', 'apps_devices', '', 'bashir Application and Devices zimmerman.csv'),
            ('fnms_reports', 'apps_devices', '', 'bashir Applications & Devices zimmerman.csv'),
            ('fnms_reports', 'apps_devices', '', 'bashir Applications and Devices zimmerman.csv'),
            ('fnms_reports', 'apps_devices', '', 'bashir Apps and Devices zimmerman.csv'),
            ('fnms_reports', 'apps_devices', '', 'bashir Apps and Devices.csv'),
            ('fnms_reports', 'apps_devices', '', 'bashir_Application_and_Devices.csv'),
            ('fnms_reports', 'apps_devices', '', 'bashir_Applications_and_Devices.csv'),
            ('fnms_reports', 'apps_devices', '', 'bashir_ReportsView_Apps zimmerman.csv'),
            ('fnms_reports', 'apps_devices', '', 'bashir_ReportsView_Apps.csv'),
            ('fnms_reports', 'cloud_service_provider', '', 'cloud service provider inventory report.csv'),
            ('fnms_reports', 'cloud_service_provider', '', 'cloud_service_provider_inventory_report.csv'),
            ('fnms_reports', 'cloud_service_provider', '', 'computerpropertiescloudserviceprovider.csv'),
            ('fnms_reports', 'oracle_java_worksheet', '', '3ptv_javareport_20250924.csv'),
            ('fnms_reports', 'oracle_java_worksheet', '', 'oracle_java_worksheet_20250924.csv'),
            ('fnms_reports', 'oracle_server_worksheet', '', 'customer_name_oracle server worksheet_01012023.csv'),
            ('fnms_reports', 'oracle_server_worksheet', '', 'customer_name_oracle_server_worksheet_01012023.csv'),
            ('fnms_reports', 'oracle_server_worksheet', '', 'customer_name_oracleserverworksheet_01012023.csv'),
            ('fnms_reports', 'oracle_server_worksheet', '', 'oracle server worksheet.csv'),
            ('fnms_reports', 'oracle_server_worksheet', '', 'oracle_server_worksheet.csv'),
            ('fnms_reports', 'oracle_server_worksheet', '', 'oracleserverworksheet.csv'),
            ('fnms_reports', 'virtual_devices_and_clusters', '', 'clusterstree.csv'),
            ('fnms_reports', 'virtual_devices_and_clusters', '', 'virtual devices and clusters.csv'),
            ('fnms_reports', 'virtual_devices_and_clusters', '', 'virtual devices clusters.csv'),
            ('fnms_reports', 'virtual_devices_and_clusters', '', 'virtual_devices_and_clusters.csv'),
            ('fnms_reports', 'virtual_devices_and_clusters', '', 'virtual_devices_clusters.csv'),
            ('generic', 'asset_hardware_information_report', '', 'asset_hardware_information_report.csv'),
            ('generic', 'asset_software_information_report', '', 'asset_software_information_report.csv'),
            ('generic', 'cadent_java_file_location', '', 'java file location 06102025.csv'),
            ('generic', 'dl_ad_info_assets', '', 'adinfo_asset_list.csv'),
            ('generic', 'dl_lastlogoncomputer', '', 'lastlogoncomputer.csv'),
            ('generic', 'consolidated_java_installations', '', 'consolidated_java_installations.csv'),
            ('generic', 'crowdstrike', '', '5405_discover_applications_2024-08-20T15_33_30.csv'),
            ('generic', 'java_installations', '', 'java_installations_consolidation.csv'),
            ('generic', 'java_installations_modified', '', 'crusher-java-installations.csv'),
            ('generic', 'java_path_list', '', 'java_file_path_consolidated.csv'),
            ('generic', 'java_software_inventory_workstations', '', 'java_software_inventory_workstations.csv'),
            ('generic', 'last_logon_computer', '', 'lastlogoncomputer_rst.xlsx'),
            ('generic', 'map_toolkit', '', 'map_applications_per_computer.csv'),
            ('generic', 'microsoft_defender', '', 'microsoft-defender.xlsx'),
            ('generic', 'sampro_servicenow', '', 'bashir_sampro_servicenow_zimmerman.csv'),
            (
                'generic',
                'sccm_data_layer_all_computers',
                '',
                'Query1_SCCM2012.Data Extract Script.v.1.2_All_Computers.xlsx',
            ),
            (
                'generic',
                'sccm_data_layer_sql_server',
                '',
                'Query2_SCCM2012.Data Extract Script.v.1.4_Microsoft.SQL.xlsx',
            ),
            ('generic', 'snowfilespercomputer', '', 'cz_filespercomputer_20240709.csv'),
            ('generic', 'software_inventory', '', 'software inventory.csv'),
            ('generic', 'tanium', '', 'tanium_software_active.csv'),
            ('hp_ud', 'am_data', '', 'Client AM Data 20211022.xlsx'),
            ('hp_ud', 'am_data', '', 'Client AM Data.xlsx'),
            ('hp_ud', 'am_data', '', 'Client_AM_Data_20211022.xlsx'),
            ('hyperion', 'provisioning_report', '', 'provisionreport.csv'),
            ('hyperion', 'provisioning_report', '', 'provisionreportPROD1.csv'),
            ('hyperion', 'provisioning_report', '', 'zimmerman_provisionreport.csv'),
            ('hyperion_hss', 'groups', '', 'groups.csv'),
            ('hyperion_hss', 'hss_application', '', 'zimmerman.csv'),
            ('hyperion_hss', 'roles', '', 'roles.csv'),
            ('hyperion_hss', 'users', '', 'users.csv'),
            ('lansweeper', 'ad_users', '', 'ADUser.csv'),
            ('lansweeper', 'all_azure_vms', '', 'All_AzureVMs.csv'),
            ('lansweeper', 'all_devices', '', 'All_Devices.csv'),
            ('lansweeper', 'all_physical_servers', '', 'All_PhysicalServers.csv'),
            ('lansweeper', 'all_software', '', 'All_Software.csv'),
            ('lansweeper', 'all_sql_servers', '', 'All_SQLServers.csv'),
            ('lansweeper', 'all_virtual_machines', '', 'All_VirtualMachines.csv'),
            ('lansweeper', 'cluster_overview', '', 'Cluster_Overview.csv'),
            ('lansweeper', 'logged_on_users_per_device', '', 'LoggedOnUsersPerDevice.csv'),
            ('lansweeper', 'mas_export', '', 'export_customer_2024-09-18.xlsx'),
            ('microsoft', 'copilot_activity_user', '', 'CopilotActivityUserDetail.csv'),
            ('microsoft', 'audit_file', '', '1a111111-1111-1a11-aaba-1abcd1111111.csv'),
            ('microsoft', 'entra_id_users_last_login', '', 'EntraIDUserLastLogin.csv'),
            ('microsoft', 'license_assignment_dates', '', 'LicenseAssignmentDates_20260922142627.csv'),
            ('microsoft', 'mailbox_archive_lithold', '', 'MailboxArchiveLithold.csv'),
            ('microsoft', 'mailbox_usage', '', 'MailboxUsageDetail.csv'),
            ('microsoft', 'mailboxes', '', 'Mailboxes.csv'),
            ('microsoft', 'managed_devices', '', 'ManagedDevices.csv'),
            ('microsoft', 'o365_activations_user', '', 'Office365ActivationUser.csv'),
            ('microsoft', 'o365_active_user', '', 'Office365ActiveUserDetail.csv'),
            ('microsoft', 'onedrive_usage_account', '', 'OneDriveUsageAccountDetail.csv'),
            ('microsoft', 'power_bi_last_activity', '', 'PowerBI_LastActivity_22092026_1426.csv'),
            ('microsoft', 'powerbi_last_activity_console', '', 'PowerBI_LastActivity_22092026_1426.console.txt'),
            ('microsoft', 'powerbi_last_activity_log', '', 'PowerBI_LastActivity_22092026_1426.log'),
            ('microsoft', 'product_list', '', 'ProductList.csv'),
            ('microsoft', 'project_activity_user', '', 'ProjectActivityUserDetail.csv'),
            ('microsoft', 'proplus_usage_user', '', 'ProPlusUsageUserDetail.csv'),
            ('microsoft', 'sharepoint_activity_user', '', 'SharePointActivityUserDetail.csv'),
            ('microsoft', 'sharepoint_sites', '', 'SharePointSites_20260922142627.csv'),
            ('microsoft', 'teams_directrouting_calls', '', 'Export.directrouting.abc123.csv'),
            ('microsoft', 'teams_pstn_calls', '', 'Export.callingplans.abc123.csv'),
            ('microsoft', 'user_hire_leave_dates', '', 'UserHireLeaveDates_20260922142627.csv'),
            ('microsoft', 'user', '', 'users_.csv'),
            ('microsoft', 'visio_usage', '', 'VisioUserDetail.csv'),
            ('middleware', 'comps', '', 'comps.xml'),
            ('middleware', 'config', '', 'config.xml'),
            ('middleware', 'db_list_csv', '', 'db_list.csv'),
            ('middleware', 'db_list_txt', '', 'db_list.txt'),
            ('middleware', 'domain_registry', '', 'domain-registry.xml'),
            ('middleware', 'info', '', 'bashir-info.txt'),
            ('middleware', 'mwcollection', '', 'LMSCollection-bashir.txt'),
            ('middleware', 'mwcollection', '', 'mwCollection-bashir.txt'),
            ('middleware', 'opmn', '', 'opmn.xml'),
            ('middleware', 'registry', '', 'registry.xml'),
            ('middleware', 'startup_properties', '', 'startup.properties'),
            ('oracle_linux_kvm_output', 'oracle_linux_kvm_output', '', 'machine.output'),
            ('oracle_lms', 'dba_users', '', 'zimmerman_dba_users.csv'),
            ('oracle_lms', 'detail', '', 'zimmerman_detail.csv'),
            ('oracle_lms', 'options', '', 'zimmerman_options.csv'),
            ('oracle_lms', 'overview', '', 'zimmerman_overview.csv'),
            ('oracle_lms', 'v_license', '', 'zimmerman_v$license.csv'),
            ('oracle_lms', 'v_session', '', 'zimmerman_v$session.csv'),
            ('peoplesoft', 'ps_installation', 'bashir_', 'bashir_PS_INSTALLATION.csv'),
            ('peoplesoft', 'psaccesslog', 'bashir_', 'bashir_PSACCESSLOG.csv'),
            ('peoplesoft', 'psauthitem', 'bashir_', 'bashir_PSAUTHITEM.csv'),
            ('peoplesoft', 'psclassdefn', 'bashir_', 'bashir_PSCLASSDEFN.csv'),
            ('peoplesoft', 'psmenudefn', 'bashir_', 'bashir_PSMENUDEFN.csv'),
            ('peoplesoft', 'psoprdefn', 'bashir_', 'bashir_PSOPRDEFN.csv'),
            ('peoplesoft', 'psroleclass', 'bashir_', 'bashir_PSROLECLASS.csv'),
            ('peoplesoft', 'psroledefn', 'bashir_', 'bashir_PSROLEDEFN.csv'),
            ('peoplesoft', 'psroleuser', 'bashir_', 'bashir_PSROLEUSER.csv'),
            ('power_cli', 'datastores_information', 'bashir', 'bashir-datastores-data_2022-12-08-005619.csv'),
            ('power_cli', 'hw_inventory_information', 'bashir', 'bashir-HW-Inventory-Information.csv'),
            ('power_cli', 'network_information', 'bashir', 'bashir-network-data_2022-12-08-005619.csv'),
            ('power_cli', 'vms_information_csv', 'bashir', 'bashir-VMs-Information.csv'),
            ('power_cli', 'vms_information_txt', 'bashir', 'bashir-VMs-Data_2023-03-15-082832.csv'),
            ('provided', 'hardware_infrastructure', '', '5_hardware_infrastructure.xlsx'),
            ('provided', 'hardware_infrastructure', '', '5_hardware_infrastructure_bashir.xlsx'),
            ('provided', 'oem_mapping', '', '5_oem_mapping.xlsx'),
            ('provided', 'oem_mapping', '', '5_oem_mapping_bashir.xlsx'),
            ('provided', 'tdv', '', '2_tdv_bashir.xlsx'),
            ('review_lite', 'dba_feature', 'bashir', 'bashir_dba_feature.csv'),
            ('review_lite', 'license', 'bashir', 'bashir_license.csv'),
            ('review_lite', 'options', 'bashir', 'bashir_options.csv'),
            ('review_lite', 'oraproducts', 'bashir', 'bashir_oraproducts.csv'),
            ('review_lite', 'parameter', 'bashir', 'bashir_parameter.csv'),
            ('review_lite', 'segments', 'bashir', 'bashir_segments.csv'),
            ('review_lite', 'session', 'bashir', 'bashir_session.csv'),
            ('review_lite', 'summary', 'bashir', 'bashir_summary.csv'),
            ('review_lite', 'users', 'bashir', 'bashir_users.csv'),
            ('review_lite', 'v_option', 'bashir', 'bashir_v_option.csv'),
            ('review_lite', 'version', 'bashir', 'bashir_version.csv'),
            ('rv_tools', 'dv_port', 'bashir_', 'bashir_dvport.csv'),
            ('rv_tools', 'dv_switch', 'bashir_', 'bashir_dvswitch.csv'),
            ('rv_tools', 'rv_tools', '', 'bashir_rvtools_export_all_2022-08-18_11.01.58.xlsx'),
            ('rv_tools', 'rv_tools', '', 'rvtools_bashir.xlsx'),
            ('rv_tools', 'v_cd', 'bashir_', 'bashir_vcd.csv'),
            ('rv_tools', 'v_cluster', 'bashir_', 'bashir_vcluster.csv'),
            ('rv_tools', 'v_cpu', 'bashir_', 'bashir_vcpu.csv'),
            ('rv_tools', 'v_datastore', 'bashir_', 'bashir_vdatastore.csv'),
            ('rv_tools', 'v_disk', 'bashir_', 'bashir_vdisk.csv'),
            ('rv_tools', 'v_file_info', 'bashir_', 'bashir_vfileinfo.csv'),
            ('rv_tools', 'v_floppy', 'bashir_', 'bashir_vfloppy.csv'),
            ('rv_tools', 'v_hba', 'bashir_', 'bashir_vhba.csv'),
            ('rv_tools', 'v_health', 'bashir_', 'bashir_vhealth.csv'),
            ('rv_tools', 'v_host', 'bashir_', 'bashir_vhost.csv'),
            ('rv_tools', 'v_info', 'bashir_', 'bashir_vinfo.csv'),
            ('rv_tools', 'v_license', 'bashir_', 'bashir_vlicense.csv'),
            ('rv_tools', 'v_memory', 'bashir_', 'bashir_vmemory.csv'),
            ('rv_tools', 'v_multi_path', 'bashir_', 'bashir_vmultipath.csv'),
            ('rv_tools', 'v_network', 'bashir_', 'bashir_vnetwork.csv'),
            ('rv_tools', 'v_nic', 'bashir_', 'bashir_vnic.csv'),
            ('rv_tools', 'v_partition', 'bashir_', 'bashir_vpartition.csv'),
            ('rv_tools', 'v_port', 'bashir_', 'bashir_vport.csv'),
            ('rv_tools', 'v_rp', 'bashir_', 'bashir_vrp.csv'),
            ('rv_tools', 'v_sc_vmk', 'bashir_', 'bashir_vsc_vmk.csv'),
            ('rv_tools', 'v_snapshot', 'bashir_', 'bashir_vsnapshot.csv'),
            ('rv_tools', 'v_source', 'bashir_', 'bashir_vsource.csv'),
            ('rv_tools', 'v_switch', 'bashir_', 'bashir_vswitch.csv'),
            ('rv_tools', 'v_tools', 'bashir_', 'bashir_vtools.csv'),
            ('rv_tools', 'v_usb', 'bashir_', 'bashir_vusb.csv'),
            ('sap', 'agr_1251_tsv', '', 'agr_1251_bashir.txt'),
            ('sap', 'agr_1251_xlsx', '', 'agr_1251_zimmerman.xlsx'),
            ('sap', 'agr_users_tsv', '', 'agr_users_bashir.txt'),
            ('sap', 'agr_users_xlsx', '', 'agr_users_zimmerman.xlsx'),
            ('sap', 'devaccess_tsv', '', 'devaccess_bashir'),
            ('sap', 'devaccess_tsv', '', 'devaccess_bashir.txt'),
            ('sap', 'devaccess_tsv', '', 'devaccess_bashir.xls'),
            ('sap', 'devaccess_xlsx', '', 'devaccess_zimmerman.xlsx'),
            ('sap', 'e070_tsv', '', 'e070_bashir.xls'),
            ('sap', 'e070_xlsx', '', 'e070_zimmerman.xlsx'),
            ('sap', 'e071_tsv', '', 'e071_bashir.xls'),
            ('sap', 'e071_xlsx', '', 'e071_zimmerman.xlsx'),
            ('sap', 'suim', '', 'suim-s_develop-bashir.xlsx'),
            ('sap', 'tadir', '', 'tadir_bashir.xlsx'),
            ('sap', 'usmm_measurement_txt', '', 'licensebashir.txt'),
            ('sap', 'usmm_measurement_xml', '', 'bashir_prod.xml'),
            ('sap', 'usmm_user_classification_tsv', '', 'file_userclassification_bashir.xls'),
            ('sap', 'usmm_user_classification_tsv', '', 'file_userclassification_bashir_prod_agr_1251070.xls'),
            ('sap', 'usmm_user_classification_xlsx', '', 'file_userclassification_bashir.xlsx'),
            ('sap', 'usmm_user_classification_xlsx', '', 'file_userclassification_bashir_prod_agr_1251070.xlsx'),
            ('sap', 'usr02_tsv', '', 'usr02_bashir.xls'),
            ('sap', 'usr02_xlsx', '', 'usr02_bashir.xlsx'),
            ('sap', 'usr41_mld_tsv', '', 'usr41_mld_bashir.txt'),
            ('sap', 'usr41_mld_tsv', '', 'usr41_mld_bashir.xls'),
            ('sap', 'usr41_mld_xlsx', '', 'usr41_mld_bashir.xlsx'),
            ('sap_system_data', 'system_data', '', 'SimpleSystem.xlsx'),
            ('sap_system_data', 'system_data', '', 'SystemMeasurement.xlsx'),
            ('sap_system_data', 'system_data', '', 'simdownloadset.xlsx'),
            ('softwareone_scripts', 'java_installations', '', 'bashir-java-installations_2024-12-12_000936.csv'),
            ('sccm', 'sms_data', '', 'smsdata.csv'),
            ('sccm', 'v_add_remove_programs', '', 'v_add_remove_programs.csv'),
            ('sccm', 'v_gs_computer_system', '', 'v_gs_computer_system.csv'),
            ('sccm', 'v_gs_operating_system', '', 'v_gs_operating_system.csv'),
            ('sccm', 'v_gs_processor', '', 'v_gs_processor.csv'),
            ('sccm', 'v_gs_software_file', '', 'v_gs_softwarefile.csv'),
            ('sccm', 'v_gs_software_product', '', 'v_gs_softwareproduct.csv'),
            ('sccm', 'v_r_system', '', 'v_r_system.csv'),
            ('sccm', 'v_ra_system_system_ou_name', '', 'v_ra_system_systemouname.csv'),
            ('snow', 'all_computers', '', 'all computers.csv'),
            ('snow', 'all_computers', '', 'all_computers_report.csv'),
            ('snow', 'all_computers_xlsx', '', 'All Computers with type and classification (2).xlsx'),
            ('snow', 'all_computers_xlsx', '', 'All Computers with type and classification.xls'),
            ('snow', 'all_datacenters', '', 'All DataCenters with Hosts and VMs (2).xlsx'),
            ('snow', 'all_datacenters', '', 'All DataCenters with Hosts and VMs.xls'),
            ('snow', 'all_devices', '', 'all devices.csv'),
            ('snow', 'all_devices', '', 'all_devices_report.csv'),
            ('snow', 'all_devices_xlsx', '', 'All Devices with type and classification (2).xlsx'),
            ('snow', 'all_devices_xlsx', '', 'All Devices with type and classification.xls'),
            ('snow', 'all_java_installations', '', 'all java installations.csv'),
            ('snow', 'all_java_installations', '', 'all_java_installations_report.csv'),
            ('snow', 'all_users', '', 'all users.csv'),
            ('snow', 'all_users', '', 'all_users_report.csv'),
            ('snow', 'all_users_xlsx', '', 'All Users with type and classification (2).xlsx'),
            ('snow', 'all_users_xlsx', '', 'All Users with type and classification.xls'),
            ('snow', 'all_virtual_servers', '', 'all virtual servers.csv'),
            ('snow', 'all_virtual_servers', '', 'all_virtual_server_report.csv'),
            ('snow', 'applications_per_computer', '', 'applications per computer.csv'),
            ('snow', 'applications_per_computer', '', 'applications_per_computer_report.csv'),
            ('snow', 'applications_per_computer_xlsx', '', 'Applications per computer (2).xlsx'),
            ('snow', 'applications_per_computer_xlsx', '', 'Applications per computer.xls'),
            ('snow', 'applications_per_device', '', 'applications per device.csv'),
            ('snow', 'applications_per_device', '', 'applications_per_device_report.csv'),
            ('snow', 'applications_per_device_xlsx', '', 'Applications per device (2).xlsx'),
            ('snow', 'applications_per_device_xlsx', '', 'Applications per device.xls'),
            ('snow', 'applications_per_user', '', 'Applications per user (2).xlsx'),
            ('snow', 'applications_per_user', '', 'Applications per user.xls'),
            (
                'snow',
                'deployment_check',
                '',
                'DeploymentCheck - Discovered systems which are not inventoried (2).xlsx',
            ),
            ('snow', 'deployment_check', '', 'DeploymentCheck - Discovered systems.xls'),
            (
                'snow',
                'deployment_check',
                '',
                'Discovered assets that are not inventoried 2026-07-02_09-25-05.xlsx',
            ),
            ('snow', 'deployment_check', '', 'Discovered assets that are not inventoried.xls'),
            ('snow', 'files_per_computer', '', 'files per computer.csv'),
            ('snow', 'microsoft_365_subscription_plan_cost', '', 'Microsoft 365 subscription plan cost.xlsx'),
            ('snow', 'microsoft_sql_server_hardware_comparison', '', 'Microsoft SQL-Server hardware comparison.csv'),
            (
                'snow',
                'microsoft_sql_server_hardware_comparison_xlsx',
                '',
                'Microsoft SQL-Server hardware comparison (2).xlsx',
            ),
            (
                'snow',
                'microsoft_sql_server_hardware_comparison_xlsx',
                '',
                'Microsoft SQL-Server hardware comparison.xls',
            ),
            ('snow', 'servers_per_datacenter', '', 'physical and virtual servers per datacenter.csv'),
            ('snow', 'servers_per_datacenter', '', 'physical_and_virtual_servers_datacenter_report.csv'),
            (
                'snow',
                'servers_per_datacenter_xlsx',
                '',
                'Physical and virtual servers per datacenter 2026-07-02_10-18-59.xlsx',
            ),
            ('snow', 'servers_per_datacenter_xlsx', '', 'physical and virtual servers per datacenter.xls'),
            ('snow', 'virtual_machine_host_history', '', 'Virtual machine host history 2026-07-02_10-20-48.xlsx'),
            ('snow', 'virtual_machine_host_history', '', 'virtual machine host history.xls'),
            ('t_systems_report', 't_systems', '', '20230710_Shell_VCenter report_Q2.xlsx'),
            ('transactions', 'software_entitlement_overview', '', 'Bashir Software Entitlement Overview.xlsm'),
            ('transactions', 'software_entitlement_overview', '', 'Bashir Software Entitlement Overview.xlsx'),
            ('transactions', 'software_entitlement_overview', '', 'Software Entitlement Overview Zimmerman.xlsx'),
            ('zyncc_workflow', 'assessment_answers', '', 'assessment_answers.docx'),
            ('zyncc_workflow', 'events_log', '', 'events_log.xlsx'),
            ('zyncc_workflow', 'zyncc_metadata', '', 'zyncc_metadata.csv'),
        ]
        # For these files the 'startswith' option is used in sections so the file needs to exist
        for set_type, file_type, _, filename in combinations:
            discovery_section = catalog.EVIDENCE_SETS_CATALOG[set_type]['evidence_files'][file_type]
            if 'startswith' in discovery_section:
                (settings.input_path / filename).write_text(random.choice(discovery_section['startswith']))
            else:
                (settings.input_path / filename).write_text("I'm a doctor, not a ...")

        for evidence_set_type, evidence_file_type, prefix, filename in combinations:
            with self.subTest(evidence_set_type=evidence_set_type, filename=filename):
                identified_type = evidence_files.identify_file(
                    settings.input_path / filename,
                    catalog.EVIDENCE_SETS_CATALOG,
                )
                if identified_type is not None:
                    identified_type.pop('format')
                else:
                    self.assertIsNone(identified_type)
                self.assertEqual(
                    {
                        'identified_evidence_set_type': evidence_set_type,
                        'identified_type': evidence_file_type,
                        'prefix': prefix,
                    },
                    identified_type,
                )

        with self.subTest('Test exists for each evidence file type'):
            tested_combinations = {combination[:2] for combination in combinations}
            combinations_in_catalog = [
                (set_type, file_type)
                for set_type, set_config in catalog.EVIDENCE_SETS_CATALOG.items()
                for file_type in set_config['evidence_files']
            ]
            self.assertCountEqual(combinations_in_catalog, tested_combinations)

        with self.subTest(evidence_set_type=None, filename='unknown.xml'):
            self.assertIsNone(evidence_files.identify_file(Path('unknown.xml'), catalog.EVIDENCE_SETS_CATALOG))

        with self.subTest(evidence_set_type=None, filename='AHB-VM_31032026.csv'):
            ahb_vm_file = settings.input_path / 'AHB-VM_31032026.csv'
            ahb_vm_file.write_text("I'm a doctor, not a ...")
            self.assertIsNone(
                evidence_files.identify_file(
                    ahb_vm_file,
                    catalog.EVIDENCE_SETS_CATALOG,
                ),
            )

        with self.subTest(evidence_set_type=None, filename='Registry.xml'):
            self.assertIsNone(evidence_files.identify_file(Path('Registry.xml'), catalog.EVIDENCE_SETS_CATALOG))

    def test_check_file_startswith(self):
        with self.subTest('Empty file matches an empty condition'):
            self.assertTrue(
                evidence_files.check_file_startswith(
                    Path(__file__).parent / 'testdata/empty.txt',
                    [''],
                ),
            )
        with self.subTest('Empty file does not match a non-empty condition'):
            self.assertFalse(
                evidence_files.check_file_startswith(
                    Path(__file__).parent / 'testdata/empty.txt',
                    ['Something'],
                ),
            )

        with self.subTest('Starts with one of the conditions'):
            self.assertTrue(
                evidence_files.check_file_startswith(
                    Path(__file__).parent / 'testdata/sentence.txt',
                    ['She', 'He'],
                ),
            )

        with self.subTest('Does not start with one of the conditions'):
            self.assertFalse(
                evidence_files.check_file_startswith(
                    Path(__file__).parent / 'testdata/sentence.txt',
                    ['They'],
                ),
            )

        with self.subTest('File with special characters is correctly handled'):
            self.assertFalse(
                evidence_files.check_file_startswith(
                    Path(__file__).parent / 'testdata/special.txt',
                    ['They'],
                ),
            )

        with self.subTest('File starting with Byte Order Mark should account for proper encoding'):
            self.assertTrue(
                evidence_files.check_file_startswith(
                    Path(__file__).parent / 'testdata/with_bom_utf8.txt',
                    ['bom'],
                ),
            )


class EvidenceFilesDatabaseTest(ArangoZaeTestCase):
    def test_verify_existing_evidence_files(self):
        with self.subTest('No evidence files'):
            evidence_files.verify_existing_evidence_files(set())

        filepath = settings.input_path / 'bashir.csv'
        filepath.write_text("I'm a doctor, not a ...")

        with self.subTest('Evidence file exists'):
            evidence_files.verify_existing_evidence_files({filepath})

        filepath.unlink()

        with self.subTest('Evidence file no longer exists'):
            with self.assertRaisesRegex(FileNotFoundError, str(filepath)):
                evidence_files.verify_existing_evidence_files({filepath})

    def test_split_evidence_from_floating(self):
        with self.subTest('No files'):
            evidence_file_objects, floating_file_paths = evidence_files.split_evidence_from_floating([], self.db)
            self.assertEqual(0, len(evidence_file_objects))
            self.assertEqual(0, len(floating_file_paths))

        (settings.input_path / 'metadata.yml').touch()
        file_paths = [
            settings.input_path / 'bashir_options.csv',
            settings.input_path / 'bashir_summary.csv',
            settings.input_path / 'smsdata.csv',
            settings.input_path / 'unknown.xml',
        ]
        for path in file_paths:
            path.touch()

        with self.subTest('Split evidence files from floating and save to database'):
            evidence_file_objects, floating_file_paths = evidence_files.split_evidence_from_floating(
                file_paths,
                self.db,
            )
            self.assertEqual(3, len(evidence_file_objects))
            self.assertCountEqual(evidence_file_objects, self.db.all(files.EvidenceFile))
            self.assertEqual([str(settings.input_path / 'unknown.xml')], floating_file_paths)

        self.db.clear_all()

    def test_store_evidence_file(self):
        with self.subTest('A txt format file also has file statistics'):
            with tempfile.NamedTemporaryFile(suffix='_options.csv') as tmpfile:
                evidence_file_path = Path(tmpfile.name)
                identity = {
                    'format': 'txt',
                    'identified_evidence_set_type': 'review_lite',
                    'identified_type': 'options',
                    'prefix': evidence_file_path.name.partition('_options.csv')[0],
                }
                evidence_file = evidence_files.store_evidence_file(Path(evidence_file_path), identity)

            self.assertTrue(evidence_file.name.endswith('_options.csv'))
            self.assertEqual(str(evidence_file_path), evidence_file.path)
            self.assertIsNotNone(evidence_file.line_count)
            self.assertIsNotNone(evidence_file.size)
            self.assertEqual('review_lite', evidence_file.identified_evidence_set_type)
            self.assertEqual('options', evidence_file.identified_type)
            self.assertIsNotNone(evidence_file._id)

        with self.subTest('Non-txt format file has no statistics'):
            with tempfile.NamedTemporaryFile(suffix='_options.csv') as tmpfile:
                evidence_file_path = Path(tmpfile.name)
                identity = {
                    'format': 'csv',
                    'identified_evidence_set_type': 'oracle_lms',
                    'identified_type': 'options',
                    'prefix': evidence_file_path.name.partition('_options.csv')[0],
                }
                evidence_file = evidence_files.store_evidence_file(Path(evidence_file_path), identity)

            self.assertTrue(evidence_file.name.endswith('_options.csv'))
            self.assertEqual(str(evidence_file_path), evidence_file.path)
            self.assertIsNone(evidence_file.line_count)
            self.assertIsNone(evidence_file.size)
            self.assertEqual('oracle_lms', evidence_file.identified_evidence_set_type)
            self.assertEqual('options', evidence_file.identified_type)
            self.assertIsNotNone(evidence_file._id)
