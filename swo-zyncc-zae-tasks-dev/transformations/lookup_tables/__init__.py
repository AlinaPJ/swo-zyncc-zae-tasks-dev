# %%
"""All lookup tables to be used for normalization and value validation.

All lookup table modules are imported here for easy access.

Various lists are compiled which are used to know which lookup tables to test and how to test them,
and to keep track of which lookup tables can be searched via the component mapping interface.

"""
from inventory.physical_machines import AIX_HARDWARE, SPARC_HARDWARE
from transformations.lookup_tables import (
    application_name,
    cpu,
    database,
    database_features,
    ebs,
    environment,
    fmw,
    fnms,
    generic,
    hardware_configurations,
    hp_ud,
    hp_ux,
    installed_software_components,
    instant_capacity_client,
    lansweeper,
    ldom_manager,
    load_time,
    machine_models,
    manual,
    operating_system,
    oracle_java,
    oracle_software_configurations,
    powerstates,
    sap,
    sccm,
    snow,
    snow_software,
    target_types,
    users,
    versioning_systems_reliability,
    vm_migration,
    vm_types,
    vmware,
)

#: All lookup tables with strings as keys and to be used in validations and transformations.
LOOKUP_TABLES = [
    ('application_name.HYPERION', application_name.HYPERION),
    ('application_name.M365', application_name.M365),
    ('cpu.MODELS', cpu.MODELS),
    ('database.DATABASE_EDITIONS', database.DATABASE_EDITIONS),
    ('database.ORACLE_DATABASE_VERSIONS', database.ORACLE_DATABASE_VERSIONS),
    ('database.ROLES', database.ROLES),
    ('database.SOFTWARE_COMPONENTS', database.SOFTWARE_COMPONENTS),
    ('database.STATUS', database.STATUS),
    ('database.TUNING_SET_NAMES', database.TUNING_SET_NAMES),
    ('database_features.DATABASE_FEATURE_OPTIONS', database_features.DATABASE_FEATURE_OPTIONS),
    ('database_features.DBA_FEATURE_USAGE_STATISTICS', database_features.DBA_FEATURE_USAGE_STATISTICS),
    ('database_features.V_PARAMETER_FEATURES', database_features.V_PARAMETER_FEATURES),
    ('ebs.ebs_lookup_table.RESPONSIBILITY_VERSIONS', ebs.ebs_lookup_table.RESPONSIBILITY_VERSIONS),
    ('ebs.license_hierarchy.LICENSE_HIERARCHY', ebs.license_hierarchy.LICENSE_HIERARCHY),
    ('environment.ENVIRONMENT', environment.ENVIRONMENT),
    ('fmw.argument_keys.ARGUMENT_KEYS', fmw.argument_keys.ARGUMENT_KEYS),
    ('fmw.clusters.WEBLOGIC_CLUSTERS', fmw.clusters.WEBLOGIC_CLUSTERS),
    ('fmw.config.APP_DEPLOYMENTS', fmw.config.APP_DEPLOYMENTS),
    ('fmw.domains.WEBLOGIC_DOMAINS', fmw.domains.WEBLOGIC_DOMAINS),
    ('fmw.found_products.FOUND_MIDDLEWARE_PRODUCTS', fmw.found_products.FOUND_MIDDLEWARE_PRODUCTS),
    ('fmw.installation_paths.INSTALLATION_PATHS', fmw.installation_paths.INSTALLATION_PATHS),
    ('fmw.managed_servers.WEBLOGIC_MANAGED_SERVERS', fmw.managed_servers.WEBLOGIC_MANAGED_SERVERS),
    ('fmw.registry_distribution_features.DISTRIBUTION_FEATURES', fmw.registry_distribution_features.DISTRIBUTION_FEATURES),
    ('fmw.registry_distributions.REGISTRY_PRODUCT_FAMILY', fmw.registry_distributions.REGISTRY_PRODUCT_FAMILY),
    ('fmw.versions.fmw.VERSIONS', fmw.versions.fmw.VERSIONS),
    ('fmw.versions.generic.VERSIONS', fmw.versions.generic.VERSIONS),
    ('fmw.versions.java.VERSIONS', fmw.versions.java.VERSIONS),
    ('fmw.versions.opatch.VERSIONS', fmw.versions.opatch.VERSIONS),
    ('fmw.versions.tuxedo.VERSIONS', fmw.versions.tuxedo.VERSIONS),
    ('fmw.versions.weblogic.VERSIONS', fmw.versions.weblogic.VERSIONS),
    ('fnms.db_options_packs.DATABASE_FEATURE_OPTIONS', fnms.db_options_packs.DATABASE_FEATURE_OPTIONS),
    ('fnms.db_options_packs.DATABASE_FEATURE_PACKS', fnms.db_options_packs.DATABASE_FEATURE_PACKS),
    ('generic.cpu.MODELS', generic.cpu.MODELS),
    ('generic.java_version_components.JAVA_VERSION_COMPONENTS', generic.java_version_components.JAVA_VERSION_COMPONENTS),
    ('generic.machine.PHYSICAL_MODELS', generic.machine.PHYSICAL_MODELS),
    ('generic.machine.PHYSICAL_VENDORS', generic.machine.PHYSICAL_VENDORS),
    ('generic.operating_system.OPERATING_SYSTEMS', generic.operating_system.OPERATING_SYSTEMS),
    ('machine_models.CLOUD_MODELS', machine_models.CLOUD_MODELS),
    ('machine_models.CLOUD_VENDORS', machine_models.CLOUD_VENDORS),
    ('machine_models.PHYSICAL_MODELS', machine_models.PHYSICAL_MODELS),
    ('machine_models.PHYSICAL_VENDORS', machine_models.PHYSICAL_VENDORS),
    ('machine_models.UNKNOWN_MODELS', machine_models.UNKNOWN_MODELS),
    ('machine_models.UNKNOWN_VENDORS', machine_models.UNKNOWN_VENDORS),
    ('machine_models.VIRTUAL_MODELS', machine_models.VIRTUAL_MODELS),
    ('machine_models.VIRTUAL_VENDORS', machine_models.VIRTUAL_VENDORS),
    ('manual.cpu.MODELS', manual.cpu.MODELS),
    ('manual.machine.CLOUD_MODELS', manual.machine.CLOUD_MODELS),
    ('manual.machine.CLOUD_VENDORS', manual.machine.CLOUD_VENDORS),
    ('manual.machine.PHYSICAL_MODELS', manual.machine.PHYSICAL_MODELS),
    ('manual.machine.PHYSICAL_VENDORS', manual.machine.PHYSICAL_VENDORS),
    ('manual.middleware.FMW_COMPLETENESS_SOFTWARE', manual.middleware.FMW_COMPLETENESS_SOFTWARE),
    ('manual.operating_system.OPERATING_SYSTEMS', manual.operating_system.OPERATING_SYSTEMS),
    ('manual.oracle_database.DISASTER_RECOVERY', manual.oracle_database.DISASTER_RECOVERY),
    ('manual.oracle_database.EDITIONS', manual.oracle_database.EDITIONS),
    ('manual.oracle_database.FEATURE_OPTIONS', manual.oracle_database.FEATURE_OPTIONS),
    ('manual.oracle_database.PACK_LABELS', manual.oracle_database.PACK_LABELS),
    ('manual.oracle_database.VERSIONS', manual.oracle_database.VERSIONS),
    ('operating_system.OPERATING_SYSTEMS', operating_system.OPERATING_SYSTEMS),
    ('operating_system.PUBLISHERS', operating_system.PUBLISHERS),
    ('operating_system.VERSIONS', operating_system.VERSIONS),
    ('oracle_java.VERSIONS', oracle_java.VERSIONS),
    ('oracle_software_configurations.DBA_DV_REALMS', oracle_software_configurations.DBA_DV_REALMS),
    ('oracle_software_configurations.INDEX_COMPRESSION', oracle_software_configurations.INDEX_COMPRESSION),
    ('oracle_software_configurations.LOB_COMPRESSION', oracle_software_configurations.LOB_COMPRESSION),
    ('oracle_software_configurations.LOB_DEDUPLICATION', oracle_software_configurations.LOB_DEDUPLICATION),
    ('oracle_software_configurations.PACK_LABELS', oracle_software_configurations.PACK_LABELS),
    ('oracle_software_configurations.PARTITION_SCENARIOS', oracle_software_configurations.PARTITION_SCENARIOS),
    ('oracle_software_configurations.RECYCLE_BIN_OBJECT_TYPES', oracle_software_configurations.RECYCLE_BIN_OBJECT_TYPES),
    ('oracle_software_configurations.TABLE_COMPRESSION', oracle_software_configurations.TABLE_COMPRESSION),
    ('powerstates.POWERSTATES', powerstates.POWERSTATES),
    ('sap.engines.SAP_ENGINES', sap.engines.SAP_ENGINES),
    ('sap.license_hierarchy.LICENSE_HIERARCHY', sap.license_hierarchy.LICENSE_HIERARCHY),
    ('sap.license_types.LICENSE_TYPES', sap.license_types.LICENSE_TYPES),
    ('sap.systems.SYSTEM_ROLES', sap.systems.SYSTEM_ROLES),
    ('sap.transactions.TSTC_ECC', sap.transactions.TSTC_ECC),
    ('sap.users.USER_LOCK_STATUS', sap.users.USER_LOCK_STATUS),
    ('sap.users.USER_TYPES', sap.users.USER_TYPES),
    ('target_types.TARGET_TYPES', target_types.TARGET_TYPES),
    ('users.USERS', users.USERS),
    ('versioning_systems_reliability.OPERATING_SYSTEMS', versioning_systems_reliability.OPERATING_SYSTEMS),
    ('vmware.vcenter.VCENTER', vmware.vcenter.VCENTER),
    ('vmware.versions.ALL_VCENTERS_LICENSING', vmware.versions.ALL_VCENTERS_LICENSING),
    ('vmware.versions.CLUSTER_LICENSING', vmware.versions.CLUSTER_LICENSING),
    ('vmware.versions.VCENTER_LICENSING', vmware.versions.VCENTER_LICENSING),
    ('vmware.vmware.VCENTER_VERSIONS', vmware.vmware.VCENTER_VERSIONS),
]

#: Separate lookup tables which together make the cpu.MODELS lookup table.
#: Each of these are separately tested for being sorted.
LOOKUP_TABLES_CPU = [
    ('cpu.AMD_3000_CPU_MODELS', cpu.AMD_3000_CPU_MODELS),
    ('cpu.AMD_A10_CPU_MODELS', cpu.AMD_A10_CPU_MODELS),
    ('cpu.AMD_A12_CPU_MODELS', cpu.AMD_A12_CPU_MODELS),
    ('cpu.AMD_A4_CPU_MODELS', cpu.AMD_A4_CPU_MODELS),
    ('cpu.AMD_A6_CPU_MODELS', cpu.AMD_A6_CPU_MODELS),
    ('cpu.AMD_A8_CPU_MODELS', cpu.AMD_A8_CPU_MODELS),
    ('cpu.AMD_A9_CPU_MODELS', cpu.AMD_A9_CPU_MODELS),
    ('cpu.AMD_ATHLON_2_CPU_MODELS', cpu.AMD_ATHLON_2_CPU_MODELS),
    ('cpu.AMD_ATHLON_CPU_MODELS', cpu.AMD_ATHLON_CPU_MODELS),
    ('cpu.AMD_ATHLON_PRO_CPU_MODELS', cpu.AMD_ATHLON_PRO_CPU_MODELS),
    ('cpu.AMD_E1_CPU_MODELS', cpu.AMD_E1_CPU_MODELS),
    ('cpu.AMD_E2_CPU_MODELS', cpu.AMD_E2_CPU_MODELS),
    ('cpu.AMD_EPYC_CPU_MODELS', cpu.AMD_EPYC_CPU_MODELS),
    ('cpu.AMD_FX_CPU_MODELS', cpu.AMD_FX_CPU_MODELS),
    ('cpu.AMD_GEODE_CPU_MODELS', cpu.AMD_GEODE_CPU_MODELS),
    ('cpu.AMD_G_SERIES_CPU_MODELS', cpu.AMD_G_SERIES_CPU_MODELS),
    ('cpu.AMD_OPTERON_CPU_MODELS', cpu.AMD_OPTERON_CPU_MODELS),
    ('cpu.AMD_PHENOM_CPU_MODELS', cpu.AMD_PHENOM_CPU_MODELS),
    ('cpu.AMD_PRO_A10_CPU_MODELS', cpu.AMD_PRO_A10_CPU_MODELS),
    ('cpu.AMD_PRO_A12_CPU_MODELS', cpu.AMD_PRO_A12_CPU_MODELS),
    ('cpu.AMD_PRO_A4_CPU_MODELS', cpu.AMD_PRO_A4_CPU_MODELS),
    ('cpu.AMD_PRO_A6_CPU_MODELS', cpu.AMD_PRO_A6_CPU_MODELS),
    ('cpu.AMD_PRO_A8_CPU_MODELS', cpu.AMD_PRO_A8_CPU_MODELS),
    ('cpu.AMD_RYZEN_3_CPU_MODELS', cpu.AMD_RYZEN_3_CPU_MODELS),
    ('cpu.AMD_RYZEN_3_PRO_CPU_MODELS', cpu.AMD_RYZEN_3_PRO_CPU_MODELS),
    ('cpu.AMD_RYZEN_5_CPU_MODELS', cpu.AMD_RYZEN_5_CPU_MODELS),
    ('cpu.AMD_RYZEN_5_PRO_CPU_MODELS', cpu.AMD_RYZEN_5_PRO_CPU_MODELS),
    ('cpu.AMD_RYZEN_7_CPU_MODELS', cpu.AMD_RYZEN_7_CPU_MODELS),
    ('cpu.AMD_RYZEN_7_PRO_CPU_MODELS', cpu.AMD_RYZEN_7_PRO_CPU_MODELS),
    ('cpu.AMD_RYZEN_9_CPU_MODELS', cpu.AMD_RYZEN_9_CPU_MODELS),
    ('cpu.AMD_RYZEN_9_PRO_CPU_MODELS', cpu.AMD_RYZEN_9_PRO_CPU_MODELS),
    ('cpu.AMD_RYZEN_THREADRIPPER_CPU_MODELS', cpu.AMD_RYZEN_THREADRIPPER_CPU_MODELS),
    ('cpu.AMD_RYZEN_THREADRIPPER_PRO_CPU_MODELS', cpu.AMD_RYZEN_THREADRIPPER_PRO_CPU_MODELS),
    ('cpu.AMD_R_SERIES_CPU_MODELS', cpu.AMD_R_SERIES_CPU_MODELS),
    ('cpu.AMD_TURION_CPU_MODELS', cpu.AMD_TURION_CPU_MODELS),
    ('cpu.INTEL_ATOM_CPU_MODELS', cpu.INTEL_ATOM_CPU_MODELS),
    ('cpu.INTEL_CELERON_CPU_MODELS', cpu.INTEL_CELERON_CPU_MODELS),
    ('cpu.INTEL_CORE_2_CPU_MODELS', cpu.INTEL_CORE_2_CPU_MODELS),
    ('cpu.INTEL_CORE_2_DUO_CPU_MODELS', cpu.INTEL_CORE_2_DUO_CPU_MODELS),
    ('cpu.INTEL_CORE_2_QUAD_CPU_MODELS', cpu.INTEL_CORE_2_QUAD_CPU_MODELS),
    ('cpu.INTEL_CORE_CPU_MODELS', cpu.INTEL_CORE_CPU_MODELS),
    ('cpu.INTEL_CORE_DUO_CPU_MODELS', cpu.INTEL_CORE_DUO_CPU_MODELS),
    ('cpu.INTEL_CORE_ULTRA_5_CPU_MODELS', cpu.INTEL_CORE_ULTRA_5_CPU_MODELS),
    ('cpu.INTEL_CORE_ULTRA_7_CPU_MODELS', cpu.INTEL_CORE_ULTRA_7_CPU_MODELS),
    ('cpu.INTEL_CORE_ULTRA_9_CPU_MODELS', cpu.INTEL_CORE_ULTRA_9_CPU_MODELS),
    ('cpu.INTEL_ITANIUM_2_CPU_MODELS', cpu.INTEL_ITANIUM_2_CPU_MODELS),
    ('cpu.INTEL_ITANIUM_CPU_MODELS', cpu.INTEL_ITANIUM_CPU_MODELS),
    ('cpu.INTEL_N_SERIES_CPU_MODELS', cpu.INTEL_N_SERIES_CPU_MODELS),
    ('cpu.INTEL_PENTIUM_CPU_MODELS', cpu.INTEL_PENTIUM_CPU_MODELS),
    ('cpu.INTEL_XEON_CPU_MODELS', cpu.INTEL_XEON_CPU_MODELS),
    ('cpu.INTEL_XEON_E3_CPU_MODELS', cpu.INTEL_XEON_E3_CPU_MODELS),
    ('cpu.INTEL_XEON_E5_CPU_MODELS', cpu.INTEL_XEON_E5_CPU_MODELS),
    ('cpu.INTEL_XEON_E7_CPU_MODELS', cpu.INTEL_XEON_E7_CPU_MODELS),
]
#: Lookup tables for generic data which extend other regular lookup tables.
#: Each of these are tested for being sorted before they are added to the other lookup table.
LOOKUP_TABLES_GENERIC = [
    ('generic.cpu._MODELS', generic.cpu._MODELS),
    ('generic.machine._PHYSICAL_MODELS', generic.machine._PHYSICAL_MODELS),
    ('generic.machine._PHYSICAL_VENDORS', generic.machine._PHYSICAL_VENDORS),
    ('generic.operating_system._OPERATING_SYSTEMS', generic.operating_system._OPERATING_SYSTEMS),
]
#: Lookup tables for provided/manual data which extend other regular lookup tables.
#: Each of these are tested for being sorted before they are added to the other lookup table.
LOOKUP_TABLES_MANUAL = [
    ('manual.cpu._MODELS', manual.cpu._MODELS),
    ('manual.machine._CLOUD_MODELS', manual.machine._CLOUD_MODELS),
    ('manual.machine._CLOUD_VENDORS', manual.machine._CLOUD_VENDORS),
    ('manual.machine._PHYSICAL_MODELS', manual.machine._PHYSICAL_MODELS),
    ('manual.machine._PHYSICAL_VENDORS', manual.machine._PHYSICAL_VENDORS),
    ('manual.operating_system._OPERATING_SYSTEMS', manual.operating_system._OPERATING_SYSTEMS),
    ('manual.oracle_database._VERSIONS', manual.oracle_database._VERSIONS),
]

#: All partial lookup tables with hints and then regexes as keys, to be used in validations and transformations.
LOOKUP_TABLES_PARTIAL = [
    ('database_features.DBA_FEATURE_INFO', database_features.DBA_FEATURE_INFO),
    ('fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS', fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS),
    ('hardware_configurations.PSR_INFO_THREAD_COUNTS', hardware_configurations.PSR_INFO_THREAD_COUNTS),
    ('vm_migration.OVM_X86_MIGRATION_OUTPUT', vm_migration.OVM_X86_MIGRATION_OUTPUT),
]

#: All lookup tables where the keys are floats and the lookup check between which keys the value fits.
LOOKUP_TABLES_FLOAT = [
    ('fnms.last_inventory_date.RELIABILITIES', fnms.last_inventory_date.RELIABILITIES),
    ('load_time.RELIABILITIES', load_time.RELIABILITIES),
    ('snow.last_scanned_date.RELIABILITIES', snow.last_scanned_date.RELIABILITIES),
]

#: All lookup tables where the keys are tuples of strings (and Sentinels), to be used in validations and transformations.
LOOKUP_TABLES_TUPLES = [
    ('cpu.MODELS_MANUFACTURERS', cpu.MODELS_MANUFACTURERS),
    ('database.DBA_TABLES_TABLE_NAME', database.DBA_TABLES_TABLE_NAME),
    ('fmw.comps.COMPS_COMPONENTS', fmw.comps.COMPS_COMPONENTS),
    ('fmw.opmn.IAS_COMPONENTS', fmw.opmn.IAS_COMPONENTS),
    ('fmw.registry_distributions.REGISTRY_DISTRIBUTIONS', fmw.registry_distributions.REGISTRY_DISTRIBUTIONS),
    ('fmw.registry_upto1212.REGISTRY_COMPONENTS', fmw.registry_upto1212.REGISTRY_COMPONENTS),
    ('hp_ud.hp_ud_software.HP_UD_SOFTWARE', hp_ud.hp_ud_software.HP_UD_SOFTWARE),
    ('hp_ux.CONFIGURATIONS', hp_ux.CONFIGURATIONS),
    ('installed_software_components.SOFTWARE_COMPONENTS', installed_software_components.SOFTWARE_COMPONENTS),
    ('generic.installed_software_components.SOFTWARE_COMPONENTS', generic.installed_software_components.SOFTWARE_COMPONENTS),
    ('generic.installed_software_components_version.SOFTWARE_COMPONENTS_VERSION', generic.installed_software_components_version.SOFTWARE_COMPONENTS_VERSION),
    ('sccm.sccm_software.SCCM_INSTALLED_SOFTWARE', sccm.sccm_software.SCCM_INSTALLED_SOFTWARE),
    ('snow.snow_files_per_computer.FILES_PER_COMPUTER_SOFTWARE', snow.snow_files_per_computer.FILES_PER_COMPUTER_SOFTWARE),
    ('snow_software.SNOW_INSTALLED_SOFTWARE', snow_software.SNOW_INSTALLED_SOFTWARE),
    ('AIX_HARDWARE', AIX_HARDWARE),  # Technically not a lookup table, but placed here for unit test sorting functionality.
    ('SPARC_HARDWARE', SPARC_HARDWARE),  # Technically not a lookup table, but placed here for unit test sorting functionality.
]
#: Separate lookup table part of the cpu.MODELS_MANUFACTURERS lookup table.
LOOKUP_TABLES_TUPLES_CPU = [
    ('cpu.OTHER_CPU_MAPPINGS', cpu.OTHER_CPU_MAPPINGS),
]
#: Lookup tables for generic data which extend other regular tuple lookup tables.
#: Each of these are tested for being sorted before they are added to the other lookup table.
LOOKUP_TABLES_TUPLES_GENERIC = [
    ('generic.installed_software_components._SOFTWARE_COMPONENTS', generic.installed_software_components._SOFTWARE_COMPONENTS),
    ('generic.installed_software_components_version._SOFTWARE_COMPONENTS_VERSION', generic.installed_software_components_version._SOFTWARE_COMPONENTS_VERSION),
]

#: All lookup tables which are not mappings but sets of allowed values.
LOOKUP_TABLES_CHOICES = [
    ('application_name.PRODUCT_TYPE_LIST', application_name.PRODUCT_TYPE_LIST),
    ('cpu.SOCKET_STATUS', cpu.SOCKET_STATUS),
    ('fnms.device_type.DEVICE_TYPE', fnms.device_type.DEVICE_TYPE),
    ('fnms.vm_type.VIRTUALIZATION_PARTITIONING_TECHNOLOGY_OSW', fnms.vm_type.VIRTUALIZATION_PARTITIONING_TECHNOLOGY_OSW),
    ('fnms.vm_type.VM_TYPE', fnms.vm_type.VM_TYPE),
    ('hardware_configurations.LPARSTAT_MODES', hardware_configurations.LPARSTAT_MODES),
    ('hardware_configurations.LPARSTAT_TYPES', hardware_configurations.LPARSTAT_TYPES),
    ('hp_ud.device_model.DEVICE_MODEL', hp_ud.device_model.DEVICE_MODEL),
    ('instant_capacity_client.VERSIONS', instant_capacity_client.VERSIONS),
    ('lansweeper.supported_types.SQL_SERVERS', lansweeper.supported_types.SQL_SERVERS),
    ('ldom_manager.VERSIONS', ldom_manager.VERSIONS),
    ('snow.snow_transformation_filters.ALL_COMPUTERS_PHYSICAL_HYPERVISORS', snow.snow_transformation_filters.ALL_COMPUTERS_PHYSICAL_HYPERVISORS),
    ('snow.snow_transformation_filters.ALL_COMPUTERS_VIRTUAL_HYPERVISORS', snow.snow_transformation_filters.ALL_COMPUTERS_VIRTUAL_HYPERVISORS),
    ('snow.snow_transformation_filters.ALL_VIRTUAL_SERVERS_HYPERVISORS', snow.snow_transformation_filters.ALL_VIRTUAL_SERVERS_HYPERVISORS),
    ('snow.snow_transformation_filters.ALL_VIRTUAL_SERVERS_MANUFACTURERS', snow.snow_transformation_filters.ALL_VIRTUAL_SERVERS_MANUFACTURERS),
    ('snow.snow_transformation_filters.PHYSICAL_AND_VIRTUAL_SERVERS_PER_DATACENTER_HYPERVISORS', snow.snow_transformation_filters.PHYSICAL_AND_VIRTUAL_SERVERS_PER_DATACENTER_HYPERVISORS),
    ('vm_types.CLOUD_MACHINES', vm_types.CLOUD_MACHINES),
    ('vm_types.VIRTUAL_MACHINES', vm_types.VIRTUAL_MACHINES),
]

#: Names of lookup tables which are not searchable via the frontend.
NONSEARCHABLE_LOOKUP_TABLES = [
    'database.ORACLE_DATABASE_VERSIONS',
    'snow.snow_transformation_filters.ALL_COMPUTERS_PHYSICAL_HYPERVISORS',
    'snow.snow_transformation_filters.ALL_COMPUTERS_VIRTUAL_HYPERVISORS',
    'snow.snow_transformation_filters.ALL_VIRTUAL_SERVERS_HYPERVISORS',
    'snow.snow_transformation_filters.ALL_VIRTUAL_SERVERS_MANUFACTURERS',
    'snow.snow_transformation_filters.PHYSICAL_AND_VIRTUAL_SERVERS_PER_DATACENTER_HYPERVISORS',
]

#: Lookup tables to be searchable via the frontend.
SEARCHABLE_LOOKUP_TABLES = [
    table
    for table in [
        *LOOKUP_TABLES,
        *LOOKUP_TABLES_GENERIC,
        *LOOKUP_TABLES_MANUAL,
        *LOOKUP_TABLES_TUPLES,
        *LOOKUP_TABLES_CHOICES,
    ]
    if table[0] not in NONSEARCHABLE_LOOKUP_TABLES
]

#: Dictionary to find lookup tables by name
lookup_table_lookup = dict([
    *LOOKUP_TABLES,
    *LOOKUP_TABLES_PARTIAL,
    *LOOKUP_TABLES_FLOAT,
    *LOOKUP_TABLES_TUPLES,
    *LOOKUP_TABLES_CHOICES,
])

#: Dictionary to find lookup tables which extend other tables
extending_lookup_table_lookup = dict([
    *LOOKUP_TABLES_GENERIC,
    *LOOKUP_TABLES_MANUAL,
    *LOOKUP_TABLES_TUPLES_GENERIC,
])
