# %% [markdown]
# # Merge raw data loading processing results
#
# Combine all the results into a single object.

# %%
from taskrunner.graphdb import db

from raw_data_loading.exceptions import ProcessingError

# %%
INPUT = [
    'ansible_ansible_software_metadata',
    'azure_exports_sql_paas_metadata',
    'azure_exports_sql_vms_metadata',
    'azure_exports_windows_srv_vms_metadata',
    'cpu_queries_lms_cpuq_txt_metadata',
    'ebs_fnd_application_csv_metadata',
    'ebs_fnd_application_tl_csv_metadata',
    'ebs_fnd_form_functions_csv_metadata',
    'ebs_fnd_form_functions_tl_csv_metadata',
    'ebs_fnd_login_responsibilities_csv_metadata',
    'ebs_fnd_logins_csv_metadata',
    'ebs_fnd_menu_entries_csv_metadata',
    'ebs_fnd_menu_entries_tl_csv_metadata',
    'ebs_fnd_menus_csv_metadata',
    'ebs_fnd_menus_tl_csv_metadata',
    'ebs_fnd_product_installations_metadata',
    'ebs_fnd_resp_functions_metadata',
    'ebs_fnd_responsibility_metadata',
    'ebs_fnd_responsibility_tl_metadata',
    'ebs_fnd_security_groups_metadata',
    'ebs_fnd_user_metadata',
    'ebs_fnd_user_resp_groups_all_metadata',
    'ebs_fnd_user_resp_groups_metadata',
    'ebs_fnd_user_responsibility_metadata',
    'ebs_icx_sessions_metadata',
    'ebs_lst_usage_based_metadata',
    'ebs_oe_order_headers_all_metadata',
    'ebs_oe_order_lines_all_metadata',
    'ebs_oe_order_sources_metadata',
    'ebs_username_mapping_metadata',
    'ebs_wf_local_user_roles_metadata',
    'ebs_wf_user_role_assignments_metadata',
    'fnms_reports_all_inventory_csv_metadata',
    'fnms_reports_application_transparency_report_csv_metadata',
    'fnms_reports_apps_devices_csv_metadata',
    'fnms_reports_cloud_service_provider_csv_metadata',
    'fnms_reports_oracle_java_worksheet_csv_metadata',
    'fnms_reports_oracle_server_worksheet_csv_metadata',
    'fnms_reports_virtual_devices_and_clusters_csv_metadata',
    'generic_asset_hardware_information_report_csv_metadata',
    'generic_asset_software_information_report_csv_metadata',
    'generic_cadent_java_file_location_csv_metadata',
    'generic_consolidated_java_installations_csv_metadata',
    'generic_crowdstrike_csv_metadata',
    'generic_dl_ad_info_assets_csv_metadata',
    'generic_dl_lastlogoncomputer_csv_metadata',
    'generic_java_installations_csv_metadata',
    'generic_java_installations_modified_csv_metadata',
    'generic_java_path_list_csv_metadata',
    'generic_java_software_inventory_workstations_csv_metadata',
    'generic_last_logon_computer_xlsx_metadata',
    'generic_map_toolkit_csv_metadata',
    'generic_microsoft_defender_xlsx_metadata',
    'generic_sampro_servicenow_csv_metadata',
    'generic_sccm_data_layer_all_computers_xlsx_metadata',
    'generic_sccm_data_layer_sql_server_xlsx_metadata',
    'generic_snowfilespercomputer_csv_metadata',
    'generic_software_inventory_csv_metadata',
    'generic_tanium_csv_metadata',
    'hp_ud_am_data_metadata',
    'hyperion_hss_groups_txt_metadata',
    'hyperion_hss_hss_application_txt_metadata',
    'hyperion_hss_roles_txt_metadata',
    'hyperion_hss_users_txt_metadata',
    'hyperion_provisioning_report_txt_metadata',
    'lansweeper_ad_users_metadata',
    'lansweeper_all_azure_vms_metadata',
    'lansweeper_all_devices_metadata',
    'lansweeper_all_physical_servers_metadata',
    'lansweeper_all_software_metadata',
    'lansweeper_all_sql_servers_metadata',
    'lansweeper_all_virtual_machines_metadata',
    'lansweeper_cluster_overview_metadata',
    'lansweeper_logged_on_users_per_device_metadata',
    'lansweeper_mas_export_xlsx_metadata',
    'microsoft_audit_file_metadata',
    'microsoft_copilot_activity_user_metadata',
    'microsoft_entra_id_users_last_login_metadata',
    'microsoft_license_assignment_dates_metadata',
    'microsoft_mailbox_archive_lithold_metadata',
    'microsoft_mailbox_usage_metadata',
    'microsoft_mailboxes_metadata',
    'microsoft_managed_devices_metadata',
    'microsoft_o365_activations_user_metadata',
    'microsoft_o365_active_user_metadata',
    'microsoft_onedrive_usage_account_metadata',
    'microsoft_power_bi_last_activity_metadata',
    'microsoft_powerbi_last_activity_console_metadata',
    'microsoft_powerbi_last_activity_log_metadata',
    'microsoft_product_list_metadata',
    'microsoft_project_activity_user_metadata',
    'microsoft_proplus_usage_user_metadata',
    'microsoft_sharepoint_activity_user_metadata',
    'microsoft_sharepoint_sites_metadata',
    'microsoft_teams_directrouting_calls_metadata',
    'microsoft_teams_pstn_calls_metadata',
    'microsoft_user_hire_leave_dates_metadata',
    'microsoft_user_metadata',
    'microsoft_visio_usage_metadata',
    'middleware_comps_xml_metadata',
    'middleware_config_xml_metadata',
    'middleware_db_list_csv_metadata',
    'middleware_db_list_txt_metadata',
    'middleware_domain_registry_xml_metadata',
    'middleware_info_txt_metadata',
    'middleware_mwcollection_txt_0_metadata',
    'middleware_mwcollection_txt_1_metadata',
    'middleware_mwcollection_txt_2_metadata',
    'middleware_mwcollection_txt_3_metadata',
    'middleware_opmn_xml_metadata',
    'middleware_registry_xml_metadata',
    'middleware_startup_properties_metadata',
    'oracle_linux_kvm_output_oracle_linux_kvm_output_metadata',
    'oracle_lms_dba_users_csv_metadata',
    'oracle_lms_detail_csv_metadata',
    'oracle_lms_options_csv_metadata',
    'oracle_lms_overview_csv_metadata',
    'oracle_lms_v_license_csv_metadata',
    'oracle_lms_v_session_csv_metadata',
    'peoplesoft_ps_installation_txt_metadata',
    'peoplesoft_psaccesslog_txt_metadata',
    'peoplesoft_psauthitem_txt_metadata',
    'peoplesoft_psclassdefn_txt_metadata',
    'peoplesoft_psmenudefn_txt_metadata',
    'peoplesoft_psoprdefn_txt_metadata',
    'peoplesoft_psroleclass_txt_metadata',
    'peoplesoft_psroledefn_txt_metadata',
    'peoplesoft_psroleuser_txt_metadata',
    'power_cli_datastores_information_csv_metadata',
    'power_cli_hw_inventory_information_csv_metadata',
    'power_cli_network_information_csv_metadata',
    'power_cli_vms_information_csv_metadata',
    'power_cli_vms_information_txt_metadata',
    'provided_hardware_infrastructure_xlsx_metadata',
    'provided_oem_mapping_xlsx_metadata',
    'provided_tdv_xlsx_metadata',
    'review_lite_dba_feature_csv_metadata',
    'review_lite_license_csv_metadata',
    'review_lite_options_csv_0_metadata',
    'review_lite_options_csv_1_metadata',
    'review_lite_options_csv_2_metadata',
    'review_lite_options_csv_3_metadata',
    'review_lite_oraproducts_csv_metadata',
    'review_lite_parameter_csv_metadata',
    'review_lite_segments_csv_metadata',
    'review_lite_session_csv_metadata',
    'review_lite_summary_csv_metadata',
    'review_lite_users_csv_metadata',
    'review_lite_v_option_csv_metadata',
    'review_lite_version_csv_metadata',
    'rv_tools_dv_port_csv_metadata',
    'rv_tools_dv_switch_csv_metadata',
    'rv_tools_rv_tools_xlsx_metadata',
    'rv_tools_v_cd_csv_metadata',
    'rv_tools_v_cluster_csv_metadata',
    'rv_tools_v_cpu_csv_metadata',
    'rv_tools_v_datastore_csv_metadata',
    'rv_tools_v_disk_csv_metadata',
    'rv_tools_v_file_info_csv_metadata',
    'rv_tools_v_floppy_csv_metadata',
    'rv_tools_v_hba_csv_metadata',
    'rv_tools_v_health_csv_metadata',
    'rv_tools_v_host_csv_metadata',
    'rv_tools_v_info_csv_metadata',
    'rv_tools_v_license_csv_metadata',
    'rv_tools_v_memory_csv_metadata',
    'rv_tools_v_multi_path_csv_metadata',
    'rv_tools_v_network_csv_metadata',
    'rv_tools_v_nic_csv_metadata',
    'rv_tools_v_partition_csv_metadata',
    'rv_tools_v_port_csv_metadata',
    'rv_tools_v_rp_csv_metadata',
    'rv_tools_v_sc_vmk_csv_metadata',
    'rv_tools_v_snapshot_csv_metadata',
    'rv_tools_v_source_csv_metadata',
    'rv_tools_v_switch_csv_metadata',
    'rv_tools_v_tools_csv_metadata',
    'rv_tools_v_usb_csv_metadata',
    'sap_agr_1251_tsv_metadata',
    'sap_agr_1251_xlsx_metadata',
    'sap_agr_users_tsv_metadata',
    'sap_agr_users_xlsx_metadata',
    'sap_devaccess_tsv_metadata',
    'sap_devaccess_xlsx_metadata',
    'sap_e070_tsv_metadata',
    'sap_e070_xlsx_metadata',
    'sap_e071_tsv_metadata',
    'sap_e071_xlsx_metadata',
    'sap_suim_metadata',
    'sap_system_data_system_data_metadata',
    'sap_tadir_metadata',
    'sap_usmm_measurement_txt_metadata',
    'sap_usmm_measurement_xml_metadata',
    'sap_usmm_user_classification_tsv_metadata',
    'sap_usmm_user_classification_xlsx_metadata',
    'sap_usr02_tsv_metadata',
    'sap_usr02_xlsx_metadata',
    'sap_usr41_mld_tsv_metadata',
    'sap_usr41_mld_xlsx_metadata',
    'sccm_sms_data_csv_metadata',
    'sccm_v_add_remove_programs_csv_metadata',
    'sccm_v_gs_computer_system_csv_metadata',
    'sccm_v_gs_operating_system_csv_metadata',
    'sccm_v_gs_processor_csv_metadata',
    'sccm_v_gs_software_file_csv_metadata',
    'sccm_v_gs_software_product_csv_metadata',
    'sccm_v_r_system_csv_metadata',
    'sccm_v_ra_system_system_ou_name_csv_metadata',
    'snow_all_computers_metadata',
    'snow_all_datacenters_metadata',
    'snow_all_devices_metadata',
    'snow_all_java_installations_metadata',
    'snow_all_users_metadata',
    'snow_all_virtual_servers_metadata',
    'snow_applications_per_computer_metadata',
    'snow_applications_per_device_metadata',
    'snow_applications_per_user_metadata',
    'snow_deployment_check_metadata',
    'snow_files_per_computer_metadata',
    'snow_microsoft_365_subscription_plan_cost_metadata',
    'snow_microsoft_sql_server_hardware_comparison_metadata',
    'snow_servers_per_datacenter_metadata',
    'snow_virtual_machine_host_history_metadata',
    'softwareone_scripts_java_installations_metadata',
    't_systems_report_t_systems_metadata',
    'transactions_software_entitlement_overview_xlsx_metadata',
    'zyncc_workflow_assessment_answers_docx_metadata',
    'zyncc_workflow_events_log_xlsx_metadata',
    'zyncc_workflow_zyncc_metadata_csv_metadata',
]
OUTPUT = ['raw_data_loading_metadata']


# %%
def merge_metadata(multiple_metadata):
    """Combined multiple metadata dicts into one.

    Each metadata output is a dictionary where the key is the evidence file
    and the values are the processing results.

    """
    combined_metadata = {}
    for metadata in multiple_metadata:
        combined_metadata.update(metadata)
    return combined_metadata


# %%
def validate_each_evidence_file_processed_once(multiple_metadata):
    """Check that each evidence file was processed only once."""
    evidence_files = [evidence_file for metadata in multiple_metadata for evidence_file in metadata]
    if len(evidence_files) > len(set(evidence_files)):
        raise ProcessingError('Some files were loaded multiple times.')


# %%
def mark_evidence_files_as_loaded(raw_data_loading_metadata):
    """Update evidence files, marking them as loaded."""
    for evidence_file in raw_data_loading_metadata:
        db.update(evidence_file._id, {'_loaded': True})


# %%
def run(*multiple_metadata):
    validate_each_evidence_file_processed_once(multiple_metadata)
    raw_data_loading_metadata = merge_metadata(multiple_metadata)
    mark_evidence_files_as_loaded(raw_data_loading_metadata)
    return {'raw_data_loading_metadata': raw_data_loading_metadata}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
