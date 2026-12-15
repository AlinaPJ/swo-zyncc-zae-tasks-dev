# %%
from zae_data_models.licensing import QuantificationLevel

from taskrunner.task_utils.impacts import Impact
from taskrunner.task_utils.reporting import ExcelReport
from taskrunner.util import report_result

from licensing.reports.business_units_overview import (
    get_annotated_required_licenses,
    get_business_units_by_licensable_unit_type,
    get_business_units_details,
    get_business_units_summary,
)
from licensing.reports.required_licenses import group_by_product

# %%
INPUT = ['quantifications', 'generate_reports']
OUTPUT = ['file~7_business_units_overview_vmware_cluster.xlsx']


# %%
def generate_report():
    try:
        licenses_by_product = group_by_product(level=QuantificationLevel.CLUSTER)
        annotated_required_licenses = get_annotated_required_licenses(licenses_by_product)
    except RuntimeError as error:
        annotated_required_licenses = []
        report_result(
            status=Impact.WARNING,
            message=str(error),
        )

    with ExcelReport('7_business_units_overview_vmware_cluster.xlsx', use_cell_variants=False) as report:
        report.add_styled_nested_data_sheet(
            **get_business_units_summary(annotated_required_licenses),
            name='Business Units Summary',
        )
        report.add_styled_nested_data_sheet(
            **get_business_units_by_licensable_unit_type(annotated_required_licenses),
            name='Business Units by LU Type',
        )
        report.add_styled_nested_data_sheet(
            **get_business_units_details(annotated_required_licenses),
            name='Business Units Details',
        )


# %%
def run(*args):
    generate_report()
    return {
        'file~7_business_units_overview_vmware_cluster.xlsx': True,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
