# %%
from zae_data_models import microsoft, oracle_db, vmw_pcli

from ad_hoc.anonymization import regexes

ANONYMIZATION_CATALOG = {
    'azure_exports': {
        'sql_paas': {},
        'sql_vms': {},
        'windows_srv_vms': {},
    },
    'ansible': {
        'ansible_software': {
            'xlsx_column_names': [
                'Data Centre',
                'IP',
                'Server',
                'Servicing BU',
            ],
        },
    },
    'cpu_queries': {
        'lms_cpuq': {
            'regexes': [
                regexes.PREFIXED_ANONYMIZATION.format(prefix=key)
                for key in [
                    r'Domain Name.*=',
                    r'Gateway.*=',
                    r'Host Name.*=',
                    r'IP Address.*=',
                    r'Machine Name.*=',
                    r'Name Server.*=',
                    r'Sub Netmask.*=',
                    r'System IP Address.*=',
                    r'UUID.*=',
                ]
            ],
        },
    },
    'ebs': {
        'fnd_application': {},
        'fnd_application_tl': {},
        'fnd_form_functions': {},
        'fnd_form_functions_tl': {},
        'fnd_login_responsibilities': {},
        'fnd_logins': {},
        'fnd_menu_entries': {},
        'fnd_menu_entries_tl': {},
        'fnd_menus': {},
        'fnd_menus_tl': {},
        'fnd_product_installations': {},
        'fnd_resp_functions': {},
        'fnd_responsibility': {},
        'fnd_responsibility_tl': {},
        'fnd_security_groups': {},
        'fnd_user': {},
        'fnd_user_resp_groups': {},
        'fnd_user_resp_groups_all': {},
        'fnd_user_responsibility': {},
        'icx_sessions': {},
        'lst_usage_based': {},
        'oe_order_headers_all': {},
        'oe_order_lines_all': {},
        'oe_order_sources': {},
        'username_mapping': {},
        'wf_local_user_roles': {},
        'wf_user_role_assignments': {},
    },
    'fnms_reports': {
        'all_inventory': {},
        'application_transparency_report': {},
        'apps_devices': {},
        'cloud_service_provider': {},
        'oracle_java_worksheet': {},
        'oracle_server_worksheet': {},
        'virtual_devices_and_clusters': {},
    },
    'generic': {},
    'hp_ud': {
        'am_data': {
            'Device Name',
            'ESX Device Name',
            'Host name',
            'Instance Name',
        },
    },
    'hyperion': {
        'provisioning_report': {},
    },
    'hyperion_hss': {
        'groups': {},
        'hss_application': {},
        'roles': {},
        'users': {},
    },
    'lansweeper': {
        'ad_users': {},
        'all_azure_vms': {},
        'all_devices': {},
        'all_physical_servers': {},
        'all_software': {},
        'all_sql_servers': {},
        'all_virtual_machines': {},
        'cluster_overview': {},
        'logged_on_users_per_device': {},
        'mas_export': {
            'xlsx_column_names': [
                'AssetName',
                'Cluster',
                'Computer',
                'DisplayName',
                'Domain',
                'Firstname',
                'Fullname',
                'Host',
                'IPAddress',
                'Name',
                'Lastname',
                'User Name',
                'Username',
                'Userdomain',
            ],
        },
    },
    'microsoft': {
        'audit_file': {
            'csv_column_names': {
                'AssociatedAdminUnitsNames',
                'AuditData',
                'UserId',
            },
        },
        'copilot_activity_user': {
            'csv_column_names': {
                'Display Name',
                'User Principal Name',
            },
        },
        'entra_id_users_last_login': {
            'csv_column_names': {
                'Display Name',
                'Object ID',
                'User Principal Name',
            },
        },
        'license_assignment_dates': {
            'csv_column_names': {
                'User Principal Name',
            },
        },
        'mailbox_archive_lithold': {},
        'mailboxes': {},
        'mailbox_usage': {
            'csv_column_names': {
                'Display Name',
                'User Principal Name',
            },
        },
        'managed_devices': {},
        'o365_activations_user': {
            'csv_column_names': {
                'Display Name',
                'User Principal Name',
            },
        },
        'o365_active_user': {
            'csv_column_names': {
                'Display Name',
                'User Principal Name',
            },
        },
        'onedrive_usage_account': {
            'csv_column_names': {
                'Owner Display Name',
                'Owner Principal Name',
                'Site Id',
            },
        },
        'power_bi_last_activity': {
            'csv_column_names': {
                'UserIds',
            },
        },
        'powerbi_last_activity_console': {},
        'powerbi_last_activity_log': {},
        'product_list': {},
        'project_activity_user': {
            'csv_column_names': {
                'Display Name',
                'User Principal Name',
            },
        },
        'proplus_usage_user': {},
        'sharepoint_activity_user': {},
        'sharepoint_sites': {
            'csv_column_names': {
                'Owner',
                'Site Id',
                'Site Name',
                'Site URL',
            },
        },
        'teams_directrouting_calls': {},
        'teams_pstn_calls': {},
        'user_hire_leave_dates': {
            'csv_column_names': {
                'User Principal Name',
            },
        },
        'user': {
            'models': {
                microsoft.User: [
                    'city',
                    'country_region',
                    'display_name',
                    'fax',
                    'first_name',
                    'last_name',
                    'mobile_phone',
                    'object_id',
                    'postal_code',
                    'postal_code',
                    'proxy_addresses',
                    'state',
                    'street_address',
                ],
            },
        },
        'visio_usage': {},
    },
    'middleware': {
        'comps': {},
        'config': {},
        'db_list_csv': {},
        'db_list_txt': {},
        'domain_registry': {},
        'info': {},
        'mwcollection': {},
        'opmn': {},
        'registry': {},
        'startup_properties': {},
    },
    'oracle_lms': {
        'dba_users': {
            'csv_column_names': {
                'DB_NAME',
                'MACHINE_ID',
                'USERNAME',
                'USER_ID',
            },
        },
        'detail': {
            'csv_column_names': {
                'DB_NAME',
                'MACHINE_ID',
                'VMACHINE_ID',
            },
        },
        'options': {
            'csv_column_names': {
                'DB_NAME',
                'HOST_NAME',
                'INSTANCE_NAME',
                'MACHINE_ID',
            },
            'models': {
                oracle_db.MgmtTargets: ['host_name'],
            },
        },
        'overview': {
            'csv_column_names': {
                'DATABASE NAME',
                'PDB NAME',
                'PHYSICAL MACH. ID / HOST NAME',
                'VIRTUAL MACH. ID / HOST NAME',
                '\ufeffHOST_NAME',
            },
        },
        'v_license': {
            'csv_column_names': {
                'MACHINE_ID',
                'DB_NAME',
            },
        },
        'v_session': {
            'csv_column_names': {
                'MACHINE',
                'MACHINE_ID',
                'DB_NAME',
            },
        },
    },
    'power_cli': {
        'hw_inventory_information': {
            'models': {
                vmw_pcli.Cluster: ['name'],
                vmw_pcli.Datacenter: ['name'],
                vmw_pcli.ManagedByServer: ['name'],
                vmw_pcli.Virtualmachine: ['name'],
                vmw_pcli.Vmhost: [
                    'extension_data_client_serviceurl',
                    'extension_data_hardware_systeminfo_uuid',
                    'extension_data_name',
                    'system_vcenter_name',
                ],
            },
        },
        'vms_information_csv': {},
        'vms_information_txt': {},
        'datastores_information': {},
        'network_information': {},
    },
    'provided': {
        'hardware_infrastructure': {},
        'tdv': {},  # TODO: support multiple header rows and skiplines
        'oem_mapping': {
            'xlsx_column_names': [
                'OEM Machine name',
                'OEM Domain',
                'OEM Instance',
                'Machine name',
                'Domain',
                'Instance',
            ],
        },
    },
    'review_lite': {
        'dba_feature': {},
        'license': {},
        'options': {},
        'oraproducts': {},
        'parameter': {},
        'segments': {},
        'session': {},
        'summary': {
            'regexes': [
                regexes.PREFIXED_ANONYMIZATION.format(prefix=r'HOST_NAME: '),
            ],
            'models': {
                oracle_db.DbaPdbs: ['pdb_name'],
                oracle_db.GvInstance: ['host_name'],
                oracle_db.MgmtTargets: ['host_name'],
                oracle_db.SysContext: [
                    'cdb_name',
                    'con_name',
                ],
                oracle_db.VContainers: ['name'],
                oracle_db.VInstance: ['instance_name'],
            },
        },
        'users': {},
        'v_option': {},
        'version': {},
    },
    'rv_tools': {
        'dv_port': {},
        'dv_switch': {},
        'rv_tools': {
            'xlsx_column_names': [
                # 'Name',  # Does not always contain sensitive values, depends on sheet. Some sensitive values are in other column on other sheet
                'Cluster',
                'Datacenter',
                'DNS Name',
                'Gateway',
                'Host',
                'Hosts',
                'IP 6 Address',
                'IP 6 Gateway',
                'IP Address',
                'IPv4 Address',
                'IPv6 Address',
                'MAC',
                'Mac Address',
                'Primary IP Address',
                'Server',
                'Subnet mask',
                'VI SDK Server',
                'VI SDK UUID',
                'VM ID',
                'VM UUID',
                'VM',
                'VxRail-IP',
            ],
        },
        'v_cd': {},
        'v_cluster': {},
        'v_cpu': {},
        'v_datastore': {},
        'v_disk': {},
        'v_floppy': {},
        'v_file_info': {},
        'v_hba': {},
        'v_health': {},
        'v_host': {},
        'v_info': {},
        'v_license': {},
        'v_memory': {},
        'v_multi_path': {},
        'v_network': {},
        'v_nic': {},
        'v_partition': {},
        'v_port': {},
        'v_rp': {},
        'v_sc_vmk': {},
        'v_snapshot': {},
        'v_source': {},
        'v_switch': {},
        'v_tools': {},
        'v_usb': {},
    },
    'sap': {
        # TODO: May be easier to use model anonymization if more language variants appear
        'agr_1251_tsv': {},
        'agr_1251_xlsx': {},
        'agr_users_tsv': {},
        'agr_users_xlsx': {
            'xlsx_column_names': [
                'Benutzername',
                'UNAME',
            ],
        },
        'devaccess_tsv': {},
        'devaccess_xlsx': {
            'column_names': [
                'Benutzername',
                'UNAME',
                'User Name',
            ],
        },
        'e070_tsv': {},
        'e070_xlsx': {
            'xlsx_column_names': [
                'AS4USER',
                'Inhaber',
                'Owner',
            ],
        },
        'e071_tsv': {},
        'e071_xlsx': {},
        'suim': {
            'xlsx_column_names': [
                'Benutzername',
                'Full Name',
                'User name',
                'Vollständiger Name',
            ],
        },
        'tadir': {
            'xlsx_column_names': [
                'AUTHOR',
                'Verantwortlicher für ein EU-Objekt',
            ],
        },
        'usmm_measurement_xml': {},
        'usmm_measurement_txt': {},
        'usmm_user_classification_tsv': {},
        'usmm_user_classification_xlsx': {
            'xlsx_column_names': [
                'Benutzername',
                'Cl.',
                'Client',
                'Mandant',
                'Mdt',
                'User Name',
            ],
        },
        'usr02_tsv': {},
        'usr02_xlsx': {
            'xlsx_column_names': [
                'Benutzername',
                'BNAME',
                'Client Name',
                'MANDT',
                'User Name',
            ],
        },
        'usr41_mld_tsv': {},
        'usr41_mld_xlsx': {
            'xlsx_column_names': [
                'BNAME',
                'Benutzername',
                'Usuario',
            ],
        },
    },
    'sap_system_data': {
        'system_data': {
            'xlsx_column_names': [
                'Customer Name',
                'Customer',
            ],
        },
    },
    'sccm': {
        'sms_data': {},
        'v_add_remove_programs': {},
        'v_gs_computer_system': {},
        'v_gs_operating_system': {},
        'v_gs_processor': {},
        'v_gs_software_file': {},
        'v_gs_software_product': {},
        'v_r_system': {},
        'v_ra_system_system_ou_name': {},
    },
    'softwareone_scripts': {
        'java_installations': {},
    },
    'snow': {
        'all_computers': {},
        'all_computers_xlsx': {},
        'all_datacenters': {},
        'all_devices': {},
        'all_devices_xlsx': {},
        'all_java_installations': {},
        'all_users': {},
        'all_users_xlsx': {},
        'all_virtual_servers': {},
        'applications_per_computer': {},
        'applications_per_computer_xlsx': {},
        'applications_per_device': {},
        'applications_per_device_xlsx': {},
        'applications_per_user': {},
        'deployment_check': {},
        'files_per_computer': {},
        'microsoft_365_subscription_plan_cost': {},
        'microsoft_sql_server_hardware_comparison': {},
        'microsoft_sql_server_hardware_comparison_xlsx': {},
        'servers_per_datacenter': {},
        'servers_per_datacenter_xlsx': {},
        'virtual_machine_host_history': {},
    },
    'oracle_linux_kvm_output': {
        'oracle_linux_kvm_output': {},
    },
    'peoplesoft': {
        'ps_installation': {},
        'psaccesslog': {},
        'psauthitem': {},
        'psclassdefn': {},
        'psmenudefn': {},
        'psoprdefn': {},
        'psroleclass': {},
        'psroledefn': {},
        'psroleuser': {},
    },
    't_systems_report': {
        't_systems': {},
    },
    'transactions': {
        'software_entitlement_overview': {},
    },
    'zyncc_workflow': {
        'assessment_answers': {},
        'events_log': {},
        'zyncc_metadata': {},
    },
}
