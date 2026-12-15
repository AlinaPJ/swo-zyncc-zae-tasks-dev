# %%
from taskrunner.task_utils.utils import IgnorecaseLazyRegex

from discovery import grouper
from discovery.quality import Quality

EVIDENCE_SETS_CATALOG = {
    'azure_exports': {
        'grouper': grouper.parent_directory,
        'evidence_files': {
            'sql_paas': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*ahb([_-].+)?[_-]sqlpaas.*\.csv'),
            },
            'sql_vms': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*ahb([_-].+)?[_-]sqlvms?.*\.csv'),
            },
            'windows_srv_vms': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*ahb([_-].+)?[_-]windows(srv|server)?vms?.*\.csv'),
            },
        },
    },
    'ansible': {
        'grouper': grouper.file_is_evidence_set,
        'evidence_files': {
            'ansible_software': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'oraclejava(?P<prefix>.+)\.xlsx'),
            },
        },
    },
    'cpu_queries': {
        'quality': Quality.A,
        'grouper': grouper.file_is_evidence_set,
        'evidence_files': {
            'lms_cpuq': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'.+-(ct_|lms_|glas_)?cpuq\.txt'),
            },
        },
    },
    'ebs': {
        'grouper': grouper.parent_directory,
        'evidence_files': {
            'fnd_application': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_application\.csv'),
            },
            'fnd_application_tl': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_application_tl\.csv'),
            },
            'fnd_form_functions': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_form_functions\.csv'),
                'required': False,
            },
            'fnd_form_functions_tl': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_form_functions_tl\.csv'),
                'required': False,
            },
            'fnd_login_responsibilities': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_login_responsibilities\.csv'),
            },
            'fnd_logins': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_logins\.csv'),
            },
            'fnd_menu_entries': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_menu_entries\.csv'),
                'required': False,
            },
            'fnd_menu_entries_tl': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_menu_entries_tl\.csv'),
                'required': False,
            },
            'fnd_menus': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_menus\.csv'),
                'required': False,
            },
            'fnd_menus_tl': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_menus_tl\.csv'),
                'required': False,
            },
            'fnd_product_installations': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_product_installations\.csv'),
            },
            'fnd_resp_functions': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_resp_functions\.csv'),
                'required': False,
            },
            'fnd_responsibility': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_responsibility\.csv'),
            },
            'fnd_responsibility_tl': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_responsibility_tl\.csv'),
            },
            'fnd_security_groups': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_security_groups\.csv'),
            },
            'fnd_user': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_user\.csv'),
            },
            'fnd_user_resp_groups': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_user_resp_groups\.csv'),
            },
            'fnd_user_resp_groups_all': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_user_resp_groups_all\.csv'),
                'required': False,
            },
            'fnd_user_responsibility': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)fnd_user_responsibility\.csv'),
                'required': False,
            },
            'icx_sessions': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)icx_sessions\.csv'),
                'required': False,
            },
            'lst_usage_based': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)lst_usage_based\.txt'),
            },
            'oe_order_headers_all': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)oe_order_headers_all\.csv'),
                'required': False,
            },
            'oe_order_lines_all': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)oe_order_lines_all\.csv'),
                'required': False,
            },
            'oe_order_sources': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)oe_order_sources\.csv'),
                'required': False,
            },
            'username_mapping': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)username_mapping\.csv'),
                'required': False,
            },
            'wf_local_user_roles': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)wf_local_user_roles\.csv'),
            },
            'wf_user_role_assignments': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)wf_user_role_assignments\.csv'),
                'required': False,
            },
        },
    },
    'fnms_reports': {
        'grouper': grouper.parent_directory,
        'evidence_files': {
            'all_inventory': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(.*all[ _]?inventory.*|computerproperties)\.csv'),
            },
            'application_transparency_report': {
                'format': 'csv',  # FIXME: change the name of the regex
                'regex': IgnorecaseLazyRegex(r'.*transparency[ _]?report.*\.csv'),
                'required': False,
            },
            'apps_devices': {
                'format': 'txt',  # FIXME: maybe change to csv
                'regex': IgnorecaseLazyRegex(r'.*(reportsview|app(s|lications?)[ _](and|&)[ _]devices).*\.csv'),
            },
            'cloud_service_provider': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(
                    r'.*(computerproperties)?cloud[ _]?service[ _]?provider[ _]?(inventory([ _]report)?)?.*\.csv',
                ),
            },
            'oracle_java_worksheet': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(
                    r'(.*oracle[ _]?java[ _]?worksheet|3ptv_javareport).*\.csv',
                ),
                'required': False,
            },
            'oracle_server_worksheet': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*oracle[ _]?server[ _]?worksheet.*\.csv'),
                'required': False,
            },
            'virtual_devices_and_clusters': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(.*virtual[ _]?devices([ _]?and)?[ _]?clusters?|clusterstree).*\.csv'),
                'required': False,
            },
        },
    },
    'generic': {
        'grouper': grouper.file_is_evidence_set,
        'evidence_files': {
            'dl_lastlogoncomputer': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'lastlogoncomputer\.csv'),
                'required': False,
            },
            'sccm_data_layer_sql_server': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'query2_sccm2012\.data\ extract\ script\.v\.1\.4_microsoft\.sql\.xlsx'),
                'required': False,
            },
            'sccm_data_layer_all_computers': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'query1_sccm2012\.data\ extract\ script\.v\.1\.2_all_computers\.xlsx'),
                'required': False,
            },
            'dl_ad_info_assets': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*adinfo_asset_list.*\.csv'),
                'required': False,
            },
            'software_inventory': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'software\ inventory\.csv'),
                'required': False,
            },
            'last_logon_computer': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'lastlogoncomputer_.*\.xlsx'),
                'required': False,
            },
            'cadent_java_file_location': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'java\ file\ location\ \d{8}\.csv'),
                'required': False,
            },
            'consolidated_java_installations': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'consolidated_java_installations\.csv'),
                'required': False,
            },
            'snowfilespercomputer': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(cz_)?files_?per_?computer_.+\.csv'),
                'required': False,
            },
            'java_software_inventory_workstations': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'java_software_inventory_workstations\.csv'),
                'required': False,
            },
            'sampro_servicenow': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.+sampro_servicenow.+\.csv'),
                'required': False,
            },
            'java_installations': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'java_installations_consolidation\.csv'),
                'required': False,
            },
            'java_installations_modified': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.+-java-installations\.csv'),
                'required': False,
            },
            'java_path_list': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'java_file_path_consolidated\.csv'),
                'required': False,
            },
            'microsoft_defender': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'(.+-)?microsoft\-defender\.xlsx'),
                'required': False,
            },
            'crowdstrike': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'\d+_discover_applications_.*\.csv'),
                'required': False,
            },
            'tanium': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'tanium_software_active\.csv'),
                'required': False,
            },
            'map_toolkit': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'map_applications_per_computer\.csv'),
                'required': False,
            },
            'asset_hardware_information_report': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'asset_hardware_information_report\.csv'),
                'required': False,
            },
            'asset_software_information_report': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'asset_software_information_report\.csv'),
                'required': False,
            },
        },
    },
    'hp_ud': {
        'grouper': grouper.file_is_evidence_set,
        'evidence_files': {
            'am_data': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.+( am data ?|_am_data_)\d*\.xlsx'),
            },
        },
    },
    'hyperion': {
        'grouper': grouper.file_is_evidence_set,
        'evidence_files': {
            'provisioning_report': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'.*provisionreport.*\.csv'),
            },
        },
    },
    'hyperion_hss': {
        'grouper': grouper.parent_directory,
        'evidence_files': {
            'groups': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'groups\.csv'),
            },
            'hss_application': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'.+\.csv'),
                'startswith': ['#provisioning'],
            },
            'roles': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'roles\.csv'),
            },
            'users': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'users\.csv'),
            },
        },
    },
    'lansweeper': {
        'grouper': grouper.lansweeper_grouper,
        'evidence_files': {
            'mas_export': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'export_.*_\d{4}-\d{2}-\d{2}\.xlsx'),
            },
            'ad_users': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(ad_users|aduser)\.csv'),
                'required': False,
            },
            'all_devices': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(all_devices|all_devices_specialedition|all_devices_altered)\.csv'),
            },
            'all_physical_servers': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'all_physicalservers\.csv'),
            },
            'all_software': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'all_software\d?\.csv'),
            },
            'all_sql_servers': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'all_sqlservers\.csv'),
            },
            'all_virtual_machines': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'all_virtualmachines\.csv'),
            },
            'cluster_overview': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'cluster_overview\.csv'),
            },
            'all_azure_vms': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'all_azurevms\.csv'),
                'required': False,
            },
            'logged_on_users_per_device': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'loggedonusersperdevice\.csv'),
                'required': False,
            },
        },
    },
    'microsoft': {
        'grouper': grouper.microsoft_parent_directory,
        'evidence_files': {
            'audit_file': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(
                    r'([a-z0-9]{8}-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{12}|powerbiaudit.*)\.csv',
                ),
                'required': False,
            },
            'copilot_activity_user': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(fast)?copilot.*\.csv'),
                'required': False,
            },
            'entra_id_users_last_login': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(azuread|entraid)user.?lastlogin.*\.csv'),
            },
            'license_assignment_dates': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'licenseassignmentdates.*\.csv'),
                'required': False,
            },
            'mailboxes': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'mailboxes.*\.csv'),
                'required': False,
            },
            'mailbox_archive_lithold': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*mailbox.*lithold.*\.csv'),
                'required': False,
            },
            'mailbox_usage': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*mailbox.*usage.*\.csv'),
            },
            'managed_devices': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'manageddevices.*\.csv'),
                'required': False,
            },
            'o365_activations_user': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'office365activationuser.*\.csv'),
                'required': False,
            },
            'o365_active_user': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'office365activeuserdetail.*\.csv'),
            },
            'onedrive_usage_account': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'onedriveusageaccountdetail.*\.csv'),
            },
            'power_bi_last_activity': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'powerbi_lastactivity(_\d+){2}\.csv'),
                'required': False,
            },
            'powerbi_last_activity_console': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'powerbi_lastactivity.*\.console\.txt'),
                'required': False,
            },
            'powerbi_last_activity_log': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'powerbi_lastactivity.*\.log'),
                'required': False,
            },
            'product_list': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*product_?list.*\.csv'),
                'required': False,
            },
            'project_activity_user': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*project.*activity.*\.csv'),
                'required': False,
            },
            'proplus_usage_user': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(proplususage|m365app)userdetail.*\.csv'),
            },
            'sharepoint_activity_user': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'sharepointactivityuserdetail.*\.csv'),
                'required': False,
            },
            'sharepoint_sites': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'sharepointsites.*\.csv'),
                'required': False,
            },
            'teams_directrouting_calls': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*directrouting.+\.csv'),
                'required': False,
            },
            'teams_pstn_calls': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*(callingplans|teams.*pstn.*calls?).*\.csv'),
                'required': False,
            },
            'user_hire_leave_dates': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'userhireleavedates.*\.csv'),
                'required': False,
            },
            'user': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(users_.*|.*user.*export)\.csv'),
            },
            'visio_usage': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*visio(userdetail|.*platform).*\.csv'),
            },
        },
    },
    'middleware': {
        'quality': Quality.A,
        'grouper': grouper.mwcollection_grouper,
        'allowed_subsets': [
            'cpu_queries',
            'review_lite',
        ],
        'evidence_files': {
            'comps': {
                'format': 'xml',
                'regex': IgnorecaseLazyRegex(r'comps\.xml'),
                'required': False,
            },
            'config': {
                'format': 'xml',
                'regex': IgnorecaseLazyRegex(r'config\.xml'),
                'required': False,
            },
            'db_list_csv': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'db_list\.csv'),
                'required': False,
            },
            'db_list_txt': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'db_list\.txt'),
                'required': False,
            },
            'domain_registry': {
                'format': 'xml',
                'regex': IgnorecaseLazyRegex(r'domain-registry\.xml'),
                'required': False,
            },
            'info': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'.+-info\.txt'),
            },
            'mwcollection': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(lms|mw|ct)?collection-(?!actions-).+\.txt'),
            },
            'opmn': {
                'format': 'xml',
                'regex': IgnorecaseLazyRegex(r'opmn\.xml'),
                'required': False,
            },
            'registry': {
                'format': 'xml',
                'regex': IgnorecaseLazyRegex(r'registry\.xml'),
                'required': False,
            },
            'startup_properties': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'startup.properties'),
                'required': False,
            },
        },
    },
    'oracle_linux_kvm_output': {
        'grouper': grouper.file_is_evidence_set,
        'evidence_files': {
            'oracle_linux_kvm_output': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'.+(?<!hosts)(?<!oracle)\.output'),
            },
        },
    },
    'oracle_lms': {
        'quality': Quality.A,
        'grouper': grouper.parent_directory,
        'evidence_files': {
            'dba_users': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.+_dba_users\.csv'),
            },
            'detail': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.+_detail\.csv'),
            },
            'options': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.+_options\.csv'),
                'startswith': ['MACHINE_ID', '"MACHINE_ID"', 'machine_id'],
            },
            'overview': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.+_overview\.csv'),
            },
            'v_license': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.+_v\$license\.csv'),
            },
            'v_session': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.+_v\$session\.csv'),
            },
        },
    },
    'peoplesoft': {
        'grouper': grouper.parent_directory,
        'evidence_files': {
            'ps_installation': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)ps_installation\.csv'),
                'required': False,
            },
            'psaccesslog': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)psaccesslog\.csv'),
            },
            'psauthitem': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)psauthitem\.csv'),
                'required': False,
            },
            'psclassdefn': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)psclassdefn\.csv'),
                'required': False,
            },
            'psmenudefn': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)psmenudefn\.csv'),
            },
            'psoprdefn': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)psoprdefn\.csv'),
            },
            'psroleclass': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)psroleclass\.csv'),
                'required': False,
            },
            'psroledefn': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)psroledefn\.csv'),
                'required': False,
            },
            'psroleuser': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.*)psroleuser\.csv'),
                'required': False,
            },
        },
    },
    'power_cli': {
        'quality': Quality.A,
        'grouper': grouper.parent_directory,
        'evidence_files': {
            'datastores_information': {
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)-datastores-data_[\d\-]+\.csv'),
                'format': 'txt',
                'required': False,
            },
            'hw_inventory_information': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)-(hw-inventory-information|hosts-data_[\d\-]+)\.csv'),
            },
            'network_information': {
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)-network-data_[\d\-]+\.csv'),
                'format': 'txt',
                'required': False,
            },
            'vms_information_csv': {
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)-vms-information\.csv'),
                'format': 'csv',
                'required': False,
            },
            'vms_information_txt': {
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)-vms-data_[\d\-]+\.csv'),
                'format': 'txt',
                'required': False,
            },
        },
    },
    'provided': {
        'grouper': grouper.file_is_evidence_set,
        'evidence_files': {
            'hardware_infrastructure': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.+_hardware_infrastructure.*\.xlsx'),
                'required': False,
            },
            'tdv': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.+_tdv(_.+)?\.xlsx'),
                'required': False,
            },
            'oem_mapping': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.+oem_mapping.*\.xlsx'),
                'required': False,
            },
        },
    },
    'review_lite': {
        'quality': Quality.A,
        'grouper': grouper.parent_directory,
        'evidence_files': {
            'dba_feature': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)_dba_feature\.csv'),
            },
            'license': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)_license\.csv'),
            },
            'options': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)_options\.csv'),
            },
            'oraproducts': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)_oraproducts\.csv'),
            },
            'parameter': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)_parameter\.csv'),
            },
            'segments': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)_segments\.csv'),
            },
            'session': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)_session\.csv'),
            },
            'summary': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)_summary\.csv'),
            },
            'users': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)_users\.csv'),
            },
            'v_option': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)_v_option\.csv'),
            },
            'version': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)_version\.csv'),
            },
        },
    },
    'rv_tools': {
        'quality': Quality.A,
        'grouper': grouper.rvtools_grouper,
        'evidence_files': {
            'dv_port': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)dvport\.csv'),
            },
            'dv_switch': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)dvswitch\.csv'),
            },
            'rv_tools': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*rvtools.*\.xlsx'),
            },
            'v_cd': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vcd\.csv'),
            },
            'v_cluster': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vcluster\.csv'),
            },
            'v_cpu': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vcpu\.csv'),
            },
            'v_datastore': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vdatastore\.csv'),
            },
            'v_disk': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vdisk\.csv'),
            },
            'v_floppy': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vfloppy\.csv'),
                'required': False,
            },
            'v_file_info': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vfileinfo\.csv'),
                'required': False,
            },
            'v_hba': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vhba\.csv'),
            },
            'v_health': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vhealth\.csv'),
            },
            'v_host': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vhost\.csv'),
            },
            'v_info': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vinfo\.csv'),
            },
            'v_license': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vlicense\.csv'),
                'required': False,
            },
            'v_memory': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vmemory\.csv'),
            },
            'v_multi_path': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vmultipath\.csv'),
            },
            'v_network': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vnetwork\.csv'),
            },
            'v_nic': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vnic\.csv'),
            },
            'v_partition': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vpartition\.csv'),
            },
            'v_port': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vport\.csv'),
            },
            'v_rp': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vrp\.csv'),
            },
            'v_sc_vmk': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vsc_vmk\.csv'),
            },
            'v_snapshot': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vsnapshot\.csv'),
            },
            'v_source': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vsource\.csv'),
            },
            'v_switch': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vswitch\.csv'),
            },
            'v_tools': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vtools\.csv'),
            },
            'v_usb': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'(?P<prefix>.+)vusb\.csv'),
                'required': False,
            },
        },
    },
    'sap': {
        'grouper': grouper.parent_directory,
        'evidence_files': {
            'agr_1251_tsv': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'agr_1251_.+\.(txt|xls)'),
            },
            'agr_1251_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'agr_1251_.+\.xlsx'),
            },
            'agr_users_tsv': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'agr_users_.+\.(txt|xls)'),
            },
            'agr_users_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'agr_users_.+\.xlsx'),
            },
            'devaccess_tsv': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'devaccess_[^.]+?(\.txt|\.xls|$)'),
            },
            'devaccess_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'devaccess_.+\.xlsx'),
            },
            'e070_tsv': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'e070.*_.+\.(txt|xls)'),
                'required': False,
            },
            'e070_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'e070.*_.+\.xlsx'),
                'required': False,
            },
            'e071_tsv': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*e071(.*_)?.+\.(?!xlsx)(txt|xls)'),
            },
            'e071_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*e071(.*_)?.+\.xlsx'),
            },
            'suim': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'(suim-)?s_develop.*-.+\.xlsx'),
            },
            'tadir': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'tadir_.+\.xlsx'),
            },
            'usmm_measurement_xml': {
                'format': 'xml',
                'regex': IgnorecaseLazyRegex(r'.+_(dev|prod|prd)_?(law)?\.xml'),
            },
            'usmm_measurement_txt': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'(license.+|.+law)\.txt'),
            },
            'usmm_user_classification_tsv': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'.+_userclassification((_.+)+)?\.xls(?!x)'),
            },
            'usmm_user_classification_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.+_userclassification((_.+)+)?\.xlsx'),
            },
            'usr02_tsv': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'usr02_.+\.(txt|xls)'),
            },
            'usr02_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'usr02_.+\.xlsx'),
            },
            'usr41_mld_tsv': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'usr41_mld_.+\.(txt|xls)'),
            },
            'usr41_mld_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'usr41_mld_.+\.xlsx'),
            },
        },
    },
    'sap_system_data': {
        'grouper': grouper.file_is_evidence_set,
        'evidence_files': {
            'system_data': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'(simplesystem|simdownloadset|systemmeasurement)\.xlsx'),
            },
        },
    },
    'sccm': {
        'grouper': grouper.parent_directory,
        'evidence_files': {
            'sms_data': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'smsdata.*\.csv'),
            },
            'v_add_remove_programs': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'v_add_remove_programs.*\.csv'),
            },
            'v_gs_computer_system': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'v_gs_computer_system.*\.csv'),
            },
            'v_gs_operating_system': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'v_gs_operating_system.*\.csv'),
            },
            'v_gs_processor': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'v_gs_processor.*\.csv'),
            },
            'v_gs_software_file': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'v_gs_softwarefile.*\.csv'),
            },
            'v_gs_software_product': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'v_gs_softwareproduct.*\.csv'),
            },
            'v_r_system': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'v_r_system.*\.csv'),
            },
            'v_ra_system_system_ou_name': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'v_ra_system_systemouname.*\.csv'),
            },
        },
    },
    'softwareone_scripts': {
        'grouper': grouper.file_is_evidence_set,
        'evidence_files': {
            'java_installations': {
                'format': 'txt',
                'regex': IgnorecaseLazyRegex(r'.*[_ ]?java-installations[_ ]?.*\.csv'),
            },
        },
    },
    'snow': {
        'grouper': grouper.parent_directory,
        'evidence_files': {
            'all_computers': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*all[_ ]?computers.*\.csv'),
            },
            'all_computers_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*all[_ ]?computers.*\.xlsx?'),
                'required': False,
            },
            'all_datacenters': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*all[_ ]?data[_ ]?cent(er|re)s.*\.xlsx?'),
                'required': False,
            },
            'all_devices': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*all[_ ]?devices.*\.csv'),
                'required': False,
            },
            'all_devices_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*all[_ ]?devices.*\.xlsx?'),
                'required': False,
            },
            'all_java_installations': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*all[_ ]?java[_ ]?installations.*.csv'),
            },
            'all_users': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*all[_ ]?users.*\.csv'),
                'required': False,
            },
            'all_users_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*all[_ ]?users.*\.xlsx?'),
                'required': False,
            },
            'all_virtual_servers': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*all[_ ]?virtual[_ ]?servers?.*\.csv'),
            },
            'applications_per_computer': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*(applications|apps)[_ ]?per[_ ]?computer.*\.csv'),
            },
            'applications_per_computer_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*(applications|apps)[_ ]?per[_ ]?computer.*\.xlsx?'),
                'required': False,
            },
            'applications_per_device': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*(applications|apps)[_ ]?per[_ ]?device.*\.csv'),
                'required': False,
            },
            'applications_per_device_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*(applications|apps)[_ ]?per[_ ]?device.*\.xlsx?'),
                'required': False,
            },
            'applications_per_user': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*(applications|apps)[_ ]?per[_ ]?user.*\.xlsx?'),
                'required': False,
            },
            'deployment_check': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*(deployment[_ ]?check|discovered[_ ]?assets).*\.xlsx?'),
                'required': False,
            },
            'files_per_computer': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*files[_ ]?per[_ ]?computer.*\.csv'),
            },
            'microsoft_365_subscription_plan_cost': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*microsoft[_ ]?365[_ ]?subscription.*\.xlsx?'),
                'required': False,
            },
            'microsoft_sql_server_hardware_comparison': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(r'.*microsoft[_ ]?sql[-_ ]?server[_ ]?hardware.*\.csv'),
                'required': False,
            },
            'microsoft_sql_server_hardware_comparison_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*microsoft[_ ]?sql[-_ ]?server[_ ]?hardware.*\.xlsx?'),
                'required': False,
            },
            'servers_per_datacenter': {
                'format': 'csv',
                'regex': IgnorecaseLazyRegex(
                    r'.*physical[_ ]?and[_ ]?virtual[_ ]?servers[_ ]?(per[_ ]?)?datacent(er|re).*\.csv',
                ),
            },
            'servers_per_datacenter_xlsx': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(
                    r'.*physical[_ ]?and[_ ]?virtual[_ ]?servers[_ ]?(per[_ ]?)?datacent(er|re).*\.xlsx?',
                ),
                'required': False,
            },
            'virtual_machine_host_history': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*virtual[_ ]?machine[_ ]?host[_ ]?history.*\.xlsx?'),
                'required': False,
            },
        },
    },
    't_systems_report': {
        'grouper': grouper.file_is_evidence_set,
        'evidence_files': {
            't_systems': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*vcenter[ _]report.*\.xlsx'),
            },
        },
    },
    'transactions': {
        'grouper': grouper.file_is_evidence_set,
        'evidence_files': {
            'software_entitlement_overview': {
                'format': 'xlsx',
                'regex': IgnorecaseLazyRegex(r'.*Software Entitlement Overview.*\.xls[mxb]'),
            },
        },
    },
    'zyncc_workflow': {
        'grouper': grouper.file_is_evidence_set,
        'evidence_files': {
            'assessment_answers': {
                'regex': IgnorecaseLazyRegex(r'assessment_answers\.docx'),
                'format': 'txt',
                'required': False,
            },
            'events_log': {
                'regex': IgnorecaseLazyRegex(r'events_log\.xlsx'),
                'format': 'xlsx',
                'required': False,
            },
            'zyncc_metadata': {
                'regex': IgnorecaseLazyRegex(r'zyncc_metadata\.csv'),
                'format': 'csv',
                'required': False,
            },
        },
    },
}
