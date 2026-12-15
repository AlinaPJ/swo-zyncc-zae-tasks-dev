# %% [markdown]
# # Combine FMW Fingerprints
#
# This task creates a single comsolidated report out of the individual
# reports created for each XML file from the FMW data.

# %%
import csv

from taskrunner.consts import settings

# %%
INPUT = [
    'all_comps_components',
    'all_config_components_report',
    'all_config_jolt_report',
    'all_config_servers_report',
    'all_config_wtc_report',
    'all_domain_registry',
    'all_opmn_ias_components',
    'all_registry_components_12120up',
    'all_registry_components_lessv12120',
]
OUTPUT = [
    'file~0_fmw_xml_fingerprints.csv',
]


# %%
def write_csv_report(name, columns, lines):
    with (settings.output_path / name).open('w', newline='') as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(lines)


# %%
mandatory_columns = [
    'Machine Name',
    'File Name',
    'Comment',
    'File Path',
    'File Last Update Date',
    'File Last Update Time',
    'Version',
]

comps_components = [
    '6_Component Name',
    '6_Component Version',
    '6_Component Release',
    '6_Install Time',
    '6_Install Location',
    '6_Actual Installed Version',
    '6_Deinstalled Version',
    '6_EXT Name',
    '6_Description',
    '6_Node Type',
]

registry_components_less12120 = [
    '3_Host Name',
    '3_Product Name',
    '3_Release Level',
    '3_Service Pack Level',
    '3_Patch Level',
    '3_Main Component Name',
    '3_Main Component Version',
    '3_Main Component Install Directory',
    '3_SubComponent Name',
]

registry_components_12120up = [
    '4_Distribution Name',
    '4_Release Level',
    '4_Feature Name',
    '4_Feature Version',
    '4_Feature Status',
    '4_Feature Session ID',
    '4_Feature Session Installation Time',
    '4_Feature Session Action',
    '4_Component Name',
    '4_Component Version',
    '4_Component Status',
    '4_Component Target Location',
]

domain_registry_report = [
    '2_Domain Location',
    '2_Domain Name',
]

config_servers = [
    '0_Domain Name',
    '0_Domain Version',
    '1.0_Server Name',
    '1.0_Server Version',
    '1.0_Server Target Machine',
    '1.0_Server Target Virtual Machine',
    '1.0_Cluster',
    '1.0_Cluster Name',
    '1.0_ClusterAddress',
    '1.1_Server Start Name',
    '1.1_Java Vendor',
    '1.1_Java Home',
    '1.1_Startup Arguments',
]

config_components = [
    '0_Domain Name',
    '0_Domain Version',
    '0_Component Name',
    '0_Component Target',
    '0_Component Type',
    '0_Component Source Path',
    '0_SubComponent Name',
    '0_SubComponent Name',
    '0_Tag',
]

config_tux_jolt = [
    '0_Domain Name',
    '0_Domain Version',
    '1.1_Jolt Connection Pool Name',
    '0_Component Target',
]

config_tux_wtc = [
    '0_Domain Name',
    '0_Domain Version',
    '1.2_Tux Connector Name',
    '0_Component Target',
    '1.2_Tuxedo Domain',
    '0_Tag',
]

opmn_ias_components = [
    '5_IAS Instance ID',
    '5_IAS Instance Name',
    '5_Component ID',
    '5_Component Type',
    '5_Component Status',
    '5_Process Type ID',
    '5_Process Type Module ID',
    '5_Process Set ID',
]


# %%
def run(
    all_comps_components,
    all_config_components_report,
    all_config_jolt_report,
    all_config_servers_report,
    all_config_wtc_report,
    all_domain_registry,
    all_opmn_ias_components,
    all_registry_components_12120up,
    all_registry_components_lessv12120,
):
    xml_fingerprints_columns = sorted(
        set(
            [
                *comps_components,
                *domain_registry_report,
                *config_servers,
                *config_components,
                *config_tux_jolt,
                *config_tux_wtc,
                *opmn_ias_components,
                *registry_components_12120up,
                *registry_components_less12120,
            ],
        ),
    )

    write_csv_report(
        name='0_fmw_xml_fingerprints.csv',
        columns=[
            *mandatory_columns,
            *xml_fingerprints_columns,
        ],
        lines=[
            *all_comps_components,
            *all_config_components_report,
            *all_config_jolt_report,
            *all_config_servers_report,
            *all_config_wtc_report,
            *all_domain_registry,
            *all_opmn_ias_components,
            *all_registry_components_12120up,
            *all_registry_components_lessv12120,
        ],
    )

    return {
        'file~0_fmw_xml_fingerprints.csv': True,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
