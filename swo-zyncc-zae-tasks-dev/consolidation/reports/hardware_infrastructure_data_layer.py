# %% [markdown]
# # Hardware infrastructure report
#
# Overview of hardware infrastructure which can be modified and used
# as an input.

# %%
from taskrunner.task_utils.reporting import ExcelReport

from consolidation.reports.hardware_infrastructure import HardwareInfrastructureReport

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['file~5_hardware_infrastructure_data_layer.xlsx']


# %%
def generate_hardware_report():
    with ExcelReport('5_hardware_infrastructure_data_layer.xlsx', sequential=False) as report:
        data_layer_report = HardwareInfrastructureReport(
            report='data_layer',
        ).get_report()
        report.add_styled_data_sheet(
            **data_layer_report,
            name='Hardware Infrastructure',
        )
    return data_layer_report


# %%
def run(*args):
    generate_hardware_report()
    return {'file~5_hardware_infrastructure_data_layer.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
