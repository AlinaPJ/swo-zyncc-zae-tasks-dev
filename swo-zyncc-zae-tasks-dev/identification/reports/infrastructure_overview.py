# %%
from taskrunner.task_utils.reporting import ExcelReport

from identification.reports.software_deployment_details import SddReport

# %%
INPUT = ['identification']
OUTPUT = ['file~5_infrastructure_overview.xlsx']


def generate_software_report():
    # The infrastructure overview report is a variant of the Software Deployment Details report
    with ExcelReport('5_infrastructure_overview.xlsx', use_defaults=True) as report:
        report.add_styled_nested_data_sheet(
            **SddReport(sheet_type='Complete', report='infrastructure_overview').get_report(),
            name='Complete',
        )


# %%
def run(*args):
    generate_software_report()
    return {'file~5_infrastructure_overview.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
