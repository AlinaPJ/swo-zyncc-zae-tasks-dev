# %%
from zae_data_models.licensing import QuantificationLevel

from taskrunner.task_utils.impacts import Impact
from taskrunner.task_utils.reporting import ExcelReport, make_column_indexes
from taskrunner.util import report_result

from augmentation.reports.database_instance_distribution import (
    generate_doughnut_chart,
)
from licensing.reports.business_units_overview import get_annotated_required_licenses, get_business_units_summary
from licensing.reports.required_licenses import get_required_license_summary, group_by_product

# %%
INPUT = [
    'quantifications',
    'sco_report',
    'sco_bu_report',
    'sdd_complete_report',
    'sdd_complete_vmware_report',
    'database_configuration_report',
    'fmw_details_report',
    'instance_distribution_report',
]
OUTPUT = ['file~6_unified_deployments_overview.xlsx']


# %%
def generate_unified_report(
    quantifications,
    sco_report,
    sco_bu_report,
    sdd_complete_report,
    sdd_complete_vmware_report,
    database_configuration_report,
    fmw_details_report,
    instance_distribution_report,
):
    # Generate column indexes needed to link SDD to other reports.
    sdd_col_indexes = make_column_indexes(sdd_complete_report['header'])
    sdd_cluster_col_indexes = make_column_indexes(sdd_complete_vmware_report['header'])

    licenses_by_product = group_by_product()
    licenses_by_product_cluster = group_by_product(level=QuantificationLevel.CLUSTER)
    try:
        annotated_required_licenses = get_annotated_required_licenses(licenses_by_product)
        annotated_required_licenses_cluster = get_annotated_required_licenses(licenses_by_product_cluster)
    except RuntimeError as error:
        annotated_required_licenses = []
        annotated_required_licenses_cluster = []
        report_result(
            status=Impact.WARNING,
            message=str(error),
        )

    with ExcelReport('6_unified_deployments_overview.xlsx', use_defaults=True) as report:
        # SDD
        sdd_sheet = report.add_styled_nested_data_sheet(
            **sdd_complete_report,
            name='Deployment Details',
        )

        sdd_cluster_sheet = report.add_styled_nested_data_sheet(
            **sdd_complete_vmware_report,
            name='Deployment Details Cluster',
        )
        # SCO
        report.add_styled_nested_data_sheet(
            **sco_report,
            name='Software Compliance Overview',
        )
        report.add_styled_nested_data_sheet(
            **sco_bu_report,
            name='SCO - Business Units',
        )

        # Required Licenses
        report.add_styled_data_sheet(
            **get_required_license_summary(licenses_by_product, sdd_sheet, sdd_col_indexes),
            name='Required License Summary',
        )
        report.add_styled_data_sheet(
            **get_required_license_summary(
                licenses_by_product_cluster,
                sdd_cluster_sheet,
                sdd_cluster_col_indexes,
            ),
            name='Req. License Summary Cluster',
        )

        # BU
        report.add_styled_nested_data_sheet(
            **get_business_units_summary(annotated_required_licenses, sdd_sheet, sdd_col_indexes),
            name='Business Units Summary',
        )
        report.add_styled_nested_data_sheet(
            **get_business_units_summary(
                annotated_required_licenses_cluster,
                sdd_cluster_sheet,
                sdd_cluster_col_indexes,
            ),
            name='Business Units Summary Cluster',
        )

        # DB Configuration
        report.add_styled_nested_data_sheet(
            **database_configuration_report,
            name='Database Configuration',
        )

        # Middleware
        report.add_styled_nested_data_sheet(
            **fmw_details_report,
            name='Middleware Configuration',
        )

        # Database Instance Distribution
        report.add_styled_nested_data_sheet(
            **instance_distribution_report,
            name='Database Instance Distribution',
        )
        generate_doughnut_chart(report)


# %%
def run(*reports):
    if not all(reports):
        raise ValueError('Missing required reports input. Please check the skipped reports.')

    generate_unified_report(*reports)
    return {'file~6_unified_deployments_overview.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
