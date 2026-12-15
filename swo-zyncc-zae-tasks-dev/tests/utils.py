# %%
import shutil

from typing import Any
from unittest import skipIf

import pandas

from zae_data_models import model_list, relations_list
from zae_testdata import TESTDATA_DIR

from taskrunner.consts import settings
from taskrunner.machinery import taskrunner
from taskrunner.task_utils import reporting
from taskrunner.test.utils import ArangoZaeTestCase
from taskrunner.util import load_state


@skipIf(settings.skip_regression_tests, 'The skip_regression_tests setting is enabled')
class RegressionTestCase(ArangoZaeTestCase):
    """Test class for regression tests using anonymized test data.

    Automatically copy a specific test runset from testdata to the temporary received directory.
    Set the class attribute scenario to indicate which runset to use for the tests.

    """

    scenario: str
    expected_failures: dict[str, str]
    expected_counts: dict[str, int]
    expected_license_quantities: dict[str, int]
    software_deployment_details_expected_line_count: dict[str, int]
    software_deployment_details_expected_values: dict[str, dict[tuple[str, ...], Any]]
    fmw_details_expected_line_count: int
    fmw_details_expected_machines: list[str]
    entra_id_user_report_expected_values: dict[str, dict[str, list[Any]]]
    required_license_report_expected_values: dict[str, str]

    override_tasks_path = False

    def setUp(self) -> None:
        super().setUp()

        shutil.copy2(
            TESTDATA_DIR / f'{self.scenario}.zip',
            settings.received_path / f'{self.scenario}.zip',
        )

        # Configure decisions
        (settings.decision_path / 'transformations_features').touch()
        (settings.decision_path / 'transformations_processes').touch()
        (settings.decision_path / 'transformations_fnms_osw').touch()

        self.task_runner = taskrunner.SerialTaskRunner()

    def run_tasks(self) -> None:
        self.task_runner.load_tasks()
        self.task_runner.run()

        self.assert_task_errors()
        self.assert_table_counts()
        self.assert_quantifications()
        self.assert_expected_sdd_report()
        self.assert_expected_fmw_details()
        self.assert_expected_entra_id_user()
        self.assert_expected_required_licenses()

    def assert_task_errors(self) -> None:
        """Check if only the expected task errors are present."""
        unexpected_failures = False
        for task in self.task_runner.task_list.tasks:
            with self.subTest('Check expected task output', task_name=task.name):
                if task.name not in self.expected_failures and task.result_info.get('status') == 'error':
                    unexpected_failures = True
                    message = task.result_info['message']
                    traceback = task.result_info['traceback']
                    if traceback:
                        self.fail(f'Unexpected task failure with: {message}\n\n{"".join(traceback)}')
                    else:
                        self.fail(f'Unexpected task failure with: {message}')
                elif task.name in self.expected_failures and task.result_info.get('status') != 'error':
                    self.fail('Expected task to fail, but it did not')

        if unexpected_failures:
            self.fail('Regression test failed because of unexpected task failures.')

    def assert_table_counts(self) -> None:
        """Compare all expected table counts to all table counts in the database."""
        table_counts = self.db.table_counts([*model_list, *relations_list])
        for table in sorted({*self.expected_counts, *table_counts}):
            with self.subTest('Check expected number of objects in database table', table=table):
                self.assertEqual(self.expected_counts.get(table, 0), table_counts.get(table, 0))

    def assert_quantifications(self) -> None:
        """Check all expected quantification quantities to all quantifications quantities in the output."""
        quantifications_all = {item['name']: item['quantity'] for item in load_state(['quantifications'])[0]['all']}
        for name in sorted({*self.expected_license_quantities, *quantifications_all}):
            with self.subTest('Check expected license quantities for product', name=name):
                self.assertEqual(self.expected_license_quantities.get(name, 0), quantifications_all.get(name, 0))

    def assert_expected_sdd_report(self) -> None:
        """Check output in Software Deployment Details report."""
        try:
            report = pandas.read_excel(
                io=settings.output_path / '6_software_deployment_details.xlsx',
                header=[2, 3],
                engine='calamine',
            )
        except ValueError:
            if self.software_deployment_details_expected_line_count:
                self.fail('Expected some rows in Software Deployment Details report, but it was empty')
        else:
            report = report.rename(columns=reporting.rename_unnamed_or_nonstring_columns)
            report = report.set_index(report['Line Type', ''])

            for line_type, line_count in self.software_deployment_details_expected_line_count.items():
                with self.subTest('Check expected line count of a Line Type in SDD report', line_type=line_type):
                    self.assertEqual(line_count, report['Line Type', ''].value_counts().get(line_type, 0))

            for line_type, details_dict in self.software_deployment_details_expected_values.items():
                for attribute, expected_value in details_dict.items():
                    with self.subTest(
                        'Check expected values in certain columns for a Line Type in SDD report',
                        column=attribute,
                        line_type=line_type,
                    ):
                        header = next(header_column for header_column in list(report) if header_column == attribute)
                        try:
                            report_value = report.loc[line_type, header].tolist()
                        except KeyError:
                            # Remove the cause to keep the error message clean
                            raise AssertionError('No lines for this line type') from None
                        else:
                            if not isinstance(report_value, list):
                                report_value = [report_value]
                            self.assertCountEqual(expected_value, report_value)

    def assert_expected_fmw_details(self) -> None:
        """Check output in FMW Details report."""
        try:
            report = pandas.read_excel(
                io=settings.output_path / '6_fmw_details.xlsx',
                header=[2, 3],
                engine='calamine',
            )
        except ValueError:
            if self.fmw_details_expected_line_count:
                self.fail('Expected some rows in FMW details report, but it was empty')
        else:
            with self.subTest('Check expected values in FMW Details report'):
                report = report.rename(columns=reporting.rename_unnamed_or_nonstring_columns)
                self.assertEqual(self.fmw_details_expected_line_count, report['Machine', ''].count())
                self.assertCountEqual(self.fmw_details_expected_machines, report['Machine', ''].dropna().tolist())

    def assert_expected_entra_id_user(self) -> None:
        """Check output in Entra ID user report."""
        for sheet_name, expected_column_values in self.entra_id_user_report_expected_values.items():
            try:
                header_arg = [1, 2] if sheet_name == 'Optimization Details' else 1
                report = pandas.read_excel(
                    io=settings.output_path / '5_entra_id_user_report.xlsx',
                    sheet_name=sheet_name,
                    header=header_arg,
                    engine='calamine',
                )
            except ValueError:
                self.fail(f'Expected some rows in Entra Id User report sheet {sheet_name}, but it was empty')
            else:
                if isinstance(report.columns, pandas.MultiIndex):
                    report.columns = [col[1] for col in report.columns]

                # Only keep rows with values in a column which is known to have a values for each row.
                # This is used to filter the rows between the header and data, and rows after the data.
                if 'Display name' in report.columns:
                    report = report.dropna(subset='Display name')
                else:
                    report = report.dropna(subset='Product Title')

                report = report.rename(columns=reporting.rename_unnamed_or_nonstring_columns)

                for column_key, expected_values in expected_column_values.items():
                    with self.subTest('Check expected values in certain columns', sheet=sheet_name, column=column_key):
                        try:
                            report_values = [None if pandas.isna(value) else value for value in report[column_key]]
                        except KeyError:
                            # Remove the cause to keep the error message clean
                            raise AssertionError('Column not found') from None
                        else:
                            self.assertCountEqual(expected_values, report_values)

    def assert_expected_required_licenses(self) -> None:
        """Check output in Required Licenses report."""
        for sheet_name, expected_column_values in self.required_license_report_expected_values.items():
            try:
                report = pandas.read_excel(
                    io=settings.output_path / '7_required_licenses.xlsx',
                    header=5,
                    skiprows=[6, 7],
                    engine='calamine',
                    sheet_name=sheet_name,
                )
            except ValueError:
                if self.software_deployment_details_expected_line_count:
                    self.fail('Expected some rows in Required Licenses report, but it was empty')
            else:
                report = report[:-1]
                for column_key, expected_values in expected_column_values.items():
                    try:
                        report_values = [None if pandas.isna(value) else value for value in report[column_key]]
                    except KeyError as error:
                        # Remove the cause to keep the error message clean
                        raise AssertionError(f'Column not found: {error}') from None
                    else:
                        self.assertCountEqual(expected_values, report_values)
