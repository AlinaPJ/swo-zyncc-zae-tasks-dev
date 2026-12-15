# %%
from taskrunner.task_utils.reporting import ExcelReport, make_column_indexes

from augmentation.reports.java_deployment_summary import get_java_deployment_summary_view
from augmentation.reports.java_vulnerabilities_overview import get_java_vulnerabilities_overview_view

# %%
INPUT = [
    'java_deployment_summary_report',
    'java_vulnerability_ws_vdi_report',
    'java_vulnerability_server_report',
    'java_configuration_report',
    'java_installation_paths_report',
]
OUTPUT = ['file~6_unified_java_report.xlsx']


# %%
def generate_unified_java_report(
    java_deployment_summary_report,
    java_vulnerability_ws_vdi_report,
    java_vulnerability_server_report,
    java_configuration_report,
    java_installation_paths_report,
):
    """Generate a unified Java report combining all Java-related reports into a single Excel file.

    Args:
        java_deployment_summary_report: Data from java_deployment_summary
        java_vulnerability_ws_vdi_report: Workstation/VDI vulnerability data
        java_vulnerability_server_report: Server vulnerability data
        java_configuration_report: FMW/Java middleware configuration data
        java_installation_paths_report: Java installation paths data
    """
    # Generate column indexes for Java Configuration sheet to link with Java Deployment Summary
    java_config_col_indexes = make_column_indexes(java_configuration_report['header'])

    with ExcelReport('6_unified_java_report.xlsx', use_defaults=True) as report:
        # First, create Java Configuration sheet to get its reference (needed for formulas)
        # This is added first internally but we'll set the position later
        java_config_sheet = report.add_styled_nested_data_sheet(
            **java_configuration_report,
            name='Java Configuration',
        )

        # Sheet 1: Java Deployment Summary (with formulas linking to Java Configuration)
        # Generate the report with formulas by passing the Java Configuration sheet reference
        java_deployment_summary_with_formulas = get_java_deployment_summary_view(
            java_config_sheet=java_config_sheet,
            java_config_column_indexes=java_config_col_indexes,
        )
        report.add_styled_data_sheet(
            **java_deployment_summary_with_formulas,
            name='Java Deployment Summary',
        )

        # Sheet 2: Vulnerability Overview - Workstations + VDIs (with formulas)
        java_vulnerability_ws_vdi_with_formulas = get_java_vulnerabilities_overview_view(
            classifications=['workstation', 'vdi', 'unclassified'],
            sheet_name='Vulnerability Overview - WS+VDI',
            java_config_sheet=java_config_sheet,
            java_config_column_indexes=java_config_col_indexes,
        )
        report.add_styled_data_sheet(
            **java_vulnerability_ws_vdi_with_formulas,
            name='Vulnerability Overview - WS+VDI',
        )

        # Sheet 3: Vulnerability Overview - Servers + Unknown (with formulas)
        java_vulnerability_server_with_formulas = get_java_vulnerabilities_overview_view(
            classifications=['server', 'unclassified'],
            sheet_name='Vulnerability Overview - Server',
            java_config_sheet=java_config_sheet,
            java_config_column_indexes=java_config_col_indexes,
        )
        report.add_styled_data_sheet(
            **java_vulnerability_server_with_formulas,
            name='Vulnerability Overview - Server',
        )

        # Sheet 4: Java Installation Paths
        paths_data = dict(java_installation_paths_report)
        descriptions = paths_data.pop('descriptions', None)
        if descriptions:
            report.add_styled_data_sheet(
                **paths_data,
                name='Java Installation Paths',
                descriptions=descriptions,
            )
        else:
            report.add_styled_data_sheet(
                **paths_data,
                name='Java Installation Paths',
            )


# %%
def run(*reports):
    """Main entry point for the unified Java report task.

    Returns:
        Dictionary with file status
    """
    # Check if we have the expected number of reports (empty dicts are ok for skipped reports)
    if len(reports) != 5:
        raise ValueError('Missing required reports input. Please check the skipped reports.')

    generate_unified_java_report(*reports)
    return {'file~6_unified_java_report.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
