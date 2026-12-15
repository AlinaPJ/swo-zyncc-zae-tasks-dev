# %%
from licensing.metrics import LICENSABLE_UNIT_TYPES, Metric, NupProcMetricSuffix

# The reports to publish to Interactive Reporting (S3 Bucket) and their relevant sheets
#
# These should be ordered in terms of variants first with base reports after, to minimize
# the chance of accidentally publishing a variant that is not intended for publishing.
#
# Please make sure to specify the correct header_rows based off the row number in Excel,
# and any ignored_rows if there are any rows that are not relevant for interactive reporting.

SHEET_COLUMNS = {
    '6_software_compliance_overview': {
        'SCO - Business Units': [
            'Business Unit',
            'Oracle Software Entitlements | Product Group',
            'Oracle Software Entitlements | Category',
            'Oracle Software Entitlements | Product Name',
            'License Entitlement | Quantity',
            'License Entitlement | Metric',
            'License Entitlement | License Level',
            'Pricing | License List Value (USD)',
            'Pricing | Support List Value (USD)',
            'Deployment Details | Quantity',
            'Deployment Details | Metric',
            'Entitlement vs Deployment | Non-Compliance',
            'Entitlement vs Deployment | Surplus Licenses',
            'Financial Exposure Value | List License (USD)',
            'Financial Exposure Value | List Support (USD)',
        ],
        'Software Compliance Overview': [
            'Oracle Software Entitlements | Product Group',
            'Oracle Software Entitlements | Category',
            'Oracle Software Entitlements | Product Name',
            'License Entitlement | Quantity',
            'License Entitlement | Metric',
            'License Entitlement | License Level',
            'Pricing | License List Value (USD)',
            'Pricing | Support List Value (USD)',
            'Deployment Details | Quantity',
            'Deployment Details | Metric',
            'Entitlement vs Deployment | Non-Compliance',
            'Entitlement vs Deployment | Surplus Licenses',
            'Financial Exposure Value | List License (USD)',
            'Financial Exposure Value | List Support (USD)',
        ],
    },
    '7_required_licenses': {
        'Required Licenses Details': [
            'Publisher',
            'Product Category (Group)',
            'Product Sub-Category',
            'Product Name',
            'Version',
            'Edition',
            'Metric',
            'License Quantity',
            'Licensable Unit',
            'Licensable Unit Type',
            'Technology',
        ],
        'Required Licenses by LU Type': [
            'Publisher',
            'Product Category (Group)',
            'Product Sub-Category',
            'Product Name',
            'Version',
            'Edition',
            'Metric',
            'License Quantity',
            'Licensable Unit Type',
            'Technology',
            'Number of Machines',
            'Number of Instances',
        ],
    },
    '7_business_units_overview': {
        'Business Units Details': [
            'Business Unit',
            'Publisher',
            'Product Category (Group)',
            'Product Sub-Category',
            'Product Name',
            'Version',
            'Edition',
            'Metric',
            'License Quantity',
            'Licensable Unit',
            'Licensable Unit Type',
            'Technology',
        ],
    },
    '6_software_deployment_details': {
        'Complete': [
            'Hardware Inventory Details | vCenter Version',
            'Hardware Inventory Details | Physical Machine',
            'Hardware Inventory Details | Server Manufacturer',
            'Hardware Inventory Details | Machine Model',
            'Hardware Inventory Details | CPU Model',
            'Hardware License Calculations | Core Factor',
            'Hardware Inventory Details | Number of Processors',
            'Hardware Inventory Details | Cores per CPU',
            'Hardware Inventory Details | Cloud vCPUs',
            'Hardware Inventory Details | Virtual Machine L1',
            'Hardware Inventory Details | Virtual Machine L2',
            'Hardware Inventory Details | OVM cpu affinity',
            'Hardware Inventory Details | LDOM Max Cores',
            'Hardware Inventory Details | LDOM Manager Version',
            'Hardware Inventory Details | Threads per Core',
            'Software Deployment & Usage Details | Instance Name',
            'Non System Data | Environment Designation',
            'Hardware Inventory Details | CPU Pool',
            'Hardware Inventory Details | Active CPUs in Pool',
            'Hardware Inventory Details | LPAR Type',
            'Hardware Inventory Details | LPAR Mode',
            'Hardware Inventory Details | Entitled Capacity',
            'Hardware Inventory Details | Online Virtual CPUs',
        ],
    },
}

PHYSICAL_HOST = 'physical host'
CLOUD_INSTANCE = 'cloud instance'

# What a licensable unit type is counted on: the entity its metric function returns as grouper (units with the same
# grouper are counted once). SE, SE1-2 and NUP per processor variants are counted on the same entity as their metric.
LICENSABLE_UNIT_REFERENTS = {
    Metric.PHYSICAL_MACHINE_HOST: PHYSICAL_HOST,
    Metric.OVM_X86_STANDALONE_HOST: PHYSICAL_HOST,
    Metric.OVM_X86_SUB_CAPACITY: 'VM',
    Metric.OVM_X86_POOL: 'cluster',
    Metric.ORACLE_LINUX_KVM_STANDALONE_HOST: PHYSICAL_HOST,
    Metric.ORACLE_LINUX_KVM_SUB_CAPACITY: 'VM',
    Metric.ORACLE_CLOUD_OCPU: CLOUD_INSTANCE,
    Metric.AMAZON_CLOUD_VCPU: CLOUD_INSTANCE,
    Metric.GOOGLE_CLOUD_VCPU: CLOUD_INSTANCE,
    Metric.MICROSOFT_CLOUD_VCPU: CLOUD_INSTANCE,
    Metric.NONAUTHORISED_CLOUD_VCPU: CLOUD_INSTANCE,
    Metric.VMWARE_STANDALONE_HOST: PHYSICAL_HOST,
    Metric.VMWARE_CLUSTER: 'cluster',
    Metric.VMWARE_VCENTER: 'vCenter',
    Metric.VMWARE_ALL_VCENTERS: 'all vCenters',
    Metric.OVM_SPARC_STANDALONE_HOST: PHYSICAL_HOST,
    Metric.OVM_SPARC_SUB_CAPACITY: 'VM',
    Metric.OVM_SPARC_POOL: 'cluster',
    Metric.SOLARIS_ZONE_IN_OVM_SPARC_SUB_CAPACITY: 'VM',
    Metric.SOLARIS_CAPPED_ZONE: 'Solaris zone',
    Metric.SOLARIS_ZONE_PSET: 'processor set',
    Metric.SOLARIS_ZONE_STANDALONE_HOST: PHYSICAL_HOST,
    Metric.SOLARIS_CAPPED_ZONE_IN_OVM_SPARC: 'Solaris zone',
    Metric.SOLARIS_ZONE_IN_OVM_SPARC_PSET: 'processor set',
    Metric.SOLARIS_ZONE_IN_OVM_SPARC_STANDALONE_HOST: PHYSICAL_HOST,
    Metric.IBM_LPAR_HOST: PHYSICAL_HOST,
    Metric.IBM_LPAR: 'LPAR',
    Metric.IBM_LPAR_CPU_POOL: 'CPU pool',
    Metric.NPAR_STANDALONE_HOST: PHYSICAL_HOST,
    Metric.NPAR_SUB_CAPACITY: 'nPar',
    Metric.VPAR_STANDALONE_HOST: PHYSICAL_HOST,
    Metric.VPAR_SUB_CAPACITY: 'vPar',
    Metric.IVM_STANDALONE_HOST: PHYSICAL_HOST,
    Metric.IVM_SUB_CAPACITY: 'VM',
    Metric.HYPER_V_STANDALONE_HOST: PHYSICAL_HOST,
    Metric.HARD_PARTITIONED_VM: 'VM',
    Metric.SOFT_PARTITIONED_VM: 'cluster',
    Metric.FLOATING_MACHINE_HOST: 'machine',
    Metric.NUP_ASSUMED_USAGE: 'machine',
    Metric.NUP_CLIENT_5: 'client',
    Metric.NUP_CLIENT_20: 'client',
    Metric.NUP_CLIENT_25: 'client',
    Metric.NUP_CLIENT_50: 'client',
    Metric.NUP_SERVER_10: 'machine',
    Metric.INDIVIDUAL: 'individual',
}


def get_base_metric(licensable_unit_type):
    """Return the Metric that a SE, SE1-2 or NUP per processor licensable unit type is a variant of."""
    name = licensable_unit_type.name
    for suffix in [*[f'_{nup_metric.name}' for nup_metric in NupProcMetricSuffix], '_SE_12', '_SE']:
        name = name.removesuffix(suffix)
    return Metric[name]


REPORTS_CATALOG = {
    # This version should be used to match with the Interactive Reportng version, so that all the expected columns are present for the reports being published
    'version': '1.0',
    # Reports to publish to the Interactive Reporting dashboard
    'reports': [
        # VMware cluster variants
        {
            'report_name': '6_software_compliance_overview_vmware_cluster',
            'sheets': [
                {
                    'sheet_name': 'SCO - Business Units',
                    'header_rows': [3, 4],
                    'columns': SHEET_COLUMNS['6_software_compliance_overview']['SCO - Business Units'],
                },
                {
                    'sheet_name': 'Software Compliance Overview',
                    'header_rows': [3, 4],
                    'columns': SHEET_COLUMNS['6_software_compliance_overview']['Software Compliance Overview'],
                },
            ],
        },
        {
            'report_name': '7_required_licenses_vmware_cluster',
            'sheets': [
                {
                    'sheet_name': 'Required Licenses Details',
                    'header_rows': [6],
                    'columns': SHEET_COLUMNS['7_required_licenses']['Required Licenses Details'],
                },
                {
                    'sheet_name': 'Required Licenses by LU Type',
                    'header_rows': [6],
                    'columns': SHEET_COLUMNS['7_required_licenses']['Required Licenses by LU Type'],
                },
            ],
        },
        {
            'report_name': '7_business_units_overview_vmware_cluster',
            'sheets': [
                {
                    'sheet_name': 'Business Units Details',
                    'header_rows': [6],
                    'columns': SHEET_COLUMNS['7_business_units_overview']['Business Units Details'],
                },
            ],
        },
        {
            'report_name': '6_software_deployment_details_vmware_cluster',
            'sheets': [
                {
                    'sheet_name': 'Complete',
                    'header_rows': [3, 4],
                    'ignored_rows': [6],
                    'columns': SHEET_COLUMNS['6_software_deployment_details']['Complete'],
                },
            ],
        },
        # Base reports
        {
            'report_name': '6_software_compliance_overview',
            'sheets': [
                {
                    'sheet_name': 'SCO - Business Units',
                    'header_rows': [3, 4],
                    'columns': SHEET_COLUMNS['6_software_compliance_overview']['SCO - Business Units'],
                },
                {
                    'sheet_name': 'Software Compliance Overview',
                    'header_rows': [3, 4],
                    'columns': SHEET_COLUMNS['6_software_compliance_overview']['Software Compliance Overview'],
                },
            ],
        },
        {
            'report_name': '7_required_licenses',
            'sheets': [
                {
                    'sheet_name': 'Required Licenses Details',
                    'header_rows': [6],
                    'columns': SHEET_COLUMNS['7_required_licenses']['Required Licenses Details'],
                },
                {
                    'sheet_name': 'Required Licenses by LU Type',
                    'header_rows': [6],
                    'columns': SHEET_COLUMNS['7_required_licenses']['Required Licenses by LU Type'],
                },
            ],
        },
        {
            'report_name': '7_business_units_overview',
            'sheets': [
                {
                    'sheet_name': 'Business Units Details',
                    'header_rows': [6],
                    'columns': SHEET_COLUMNS['7_business_units_overview']['Business Units Details'],
                },
            ],
        },
        {
            'report_name': '6_software_deployment_details',
            'sheets': [
                {
                    'sheet_name': 'Complete',
                    'header_rows': [3, 4],
                    'ignored_rows': [6],
                    'columns': SHEET_COLUMNS['6_software_deployment_details']['Complete'],
                },
            ],
        },
        # Unused reports
        {
            'report_name': '6_fmw_details',
            'sheets': [
                {'sheet_name': 'Middleware Configuration', 'header_rows': [1], 'columns': []},
            ],
        },
        {
            'report_name': '6_db_option_details',
            'sheets': [
                {'sheet_name': 'Database Configuration', 'header_rows': [1], 'columns': []},
            ],
        },
    ],
    # Variants to ignore when searching for modified report files (important so we don't accidentally publish a variant that is not intended for publishing)
    'ignored_variants': [
        '6_fmw_details_vulnerabilities',
        '7_required_licenses_individuals',
    ],
    # Every licensable unit type; 'name' is the value of the Required Licenses 'Licensable Unit Type' column
    'licensable_unit_types': [
        {
            'key': licensable_unit_type.name,
            'name': licensable_unit_type.full_name,
            'technology': licensable_unit_type.technology.value,
            'refers_to': LICENSABLE_UNIT_REFERENTS[get_base_metric(licensable_unit_type)],
        }
        for licensable_unit_type in LICENSABLE_UNIT_TYPES
    ],
}

# This is just to handle incompatibility as the name is updated, should be removed in the future when the old name is no longer used
reports_to_publish = REPORTS_CATALOG
