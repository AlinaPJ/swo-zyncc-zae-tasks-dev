# %%
# Single source of truth for Snow "Microsoft SQL-Server hardware comparison"
# column mappings, shared by both the csv
# (microsoft_sql_server_hardware_comparison) and xlsx
# (microsoft_sql_server_hardware_comparison_xlsx) catalogs.
MAPPING = {
    'Organization': 'organisation',
    'Organisation': 'organisation',
    'Application name': 'application_name',
    'Application manufacturer': 'application_manufacturer',
    'Application family': 'application_family',
    'Computer name': 'computer_name',
    'Operating system': 'operating_system',
    'Processors': 'processors',
    'Applications licensed per processor': 'applications_licensed_per_processor',
    'Licensed processors': 'licensed_processors',
    'Total cores': 'total_cores',
    'Logical processors': 'logical_processors',
    'Virtual': 'virtual',
    'Applications licensed per processor core': 'applications_licensed_per_processor_core',
    'Licensed processor cores': 'licensed_processor_cores',
}
