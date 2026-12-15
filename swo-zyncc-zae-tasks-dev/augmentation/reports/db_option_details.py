# %%
from taskrunner.task_utils.reporting import ExcelReport

from identification.reports.db_option_details import get_database_configuration_view

# %%
INPUT = ['saved_augmentations']
OUTPUT = ['file~6_db_option_details.xlsx', 'database_configuration_report']


# %%
def generate_database_configuration_report():
    with ExcelReport('6_db_option_details.xlsx') as report:
        database_configuration_report = get_database_configuration_view()
        report.add_styled_nested_data_sheet(
            **database_configuration_report,
            name='Database Configuration',
            export_parquet=True,
        )
    return database_configuration_report


# %%
def run(*args):
    database_configuration_report = generate_database_configuration_report()
    return {'file~6_db_option_details.xlsx': True, 'database_configuration_report': database_configuration_report}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
