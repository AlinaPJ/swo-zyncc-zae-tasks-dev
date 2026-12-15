# %%
from zae_data_models import licensing

from taskrunner.task_utils.reporting import ExcelReport

from identification.reports.software_deployment_details import SddReport

# %%
INPUT = ['quantifications', 'generate_reports']
OUTPUT = ['file~6_software_deployment_details_vmware_cluster.xlsx', 'sdd_complete_vmware_report']


# %%
def generate_software_report():
    with ExcelReport('6_software_deployment_details_vmware_cluster.xlsx', use_defaults=True) as report:
        sdd_complete_vmware_report = SddReport(
            sheet_type='Complete',
            level=licensing.QuantificationLevel.CLUSTER,
            report='licensing',
        ).get_report()
        report.add_styled_nested_data_sheet(**sdd_complete_vmware_report, name='Complete')

        report.add_styled_nested_data_sheet(
            **SddReport(
                sheet_type='Database',
                level=licensing.QuantificationLevel.CLUSTER,
                report='licensing',
            ).get_report(),
            name='Database',
        )

        report.add_styled_nested_data_sheet(
            **SddReport(
                sheet_type='Middleware',
                level=licensing.QuantificationLevel.CLUSTER,
                report='licensing',
            ).get_report(),
            name='Middleware',
        )

    return sdd_complete_vmware_report


# %%
def run(*args):
    sdd_complete_vmware_report = generate_software_report()
    return {
        'file~6_software_deployment_details_vmware_cluster.xlsx': True,
        'sdd_complete_vmware_report': sdd_complete_vmware_report,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
