# %%
# EBS Users per Responsibility Report

# Generate an Excel report in the output directory

# %%
from taskrunner.task_utils.reporting import ExcelReport

from licensing.reports.ebs_users_per_responsibility import get_users_per_responsibility

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['file~4_ebs_users_per_responsibility.xlsx']


# %%
def generate_users_report():
    with ExcelReport('4_ebs_users_per_responsibility.xlsx') as report:
        report.add_styled_data_sheet(
            **get_users_per_responsibility(),
            name='Users per Responsibility',
        )


# %%
def run(*args):
    generate_users_report()
    return {'file~4_ebs_users_per_responsibility.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
