# %%
from zae_data_models.licensing import QuantificationLevel

from taskrunner.task_utils.reporting import ExcelReport

from licensing.reports.required_licenses import (
    get_required_license_by_licensable_unit_type,
    get_required_license_details,
    get_required_license_summary,
    get_required_license_violations,
    group_by_product,
)

# %%
INPUT = ['quantifications', 'generate_reports']
OUTPUT = ['file~7_required_licenses_vmware_cluster.xlsx']


# %%
def generate_report():
    required_licenses_by_product = group_by_product(level=QuantificationLevel.CLUSTER)

    with ExcelReport('7_required_licenses_vmware_cluster.xlsx', use_cell_variants=False) as report:
        report.add_styled_data_sheet(
            **get_required_license_summary(required_licenses_by_product),
            name='Required Licenses Summary',
        )
        report.add_styled_nested_data_sheet(
            **get_required_license_by_licensable_unit_type(required_licenses_by_product),
            name='Required Licenses by LU Type',
            descriptions=[
                'This report shows consumed license quantities broken down by Licensable Unit Type.',
                'This indicates where in the infrastructure the licenses are deployed - see more explanations on the Licensable Unit Type column.',
            ],
        )
        report.add_styled_nested_data_sheet(
            **get_required_license_details(required_licenses_by_product),
            name='Required Licenses Details',
        )
        report.add_styled_data_sheet(
            **get_required_license_violations(),
            name='Required Licenses Breaches',
        )


# %%
def run(*args):
    generate_report()

    return {'file~7_required_licenses_vmware_cluster.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
