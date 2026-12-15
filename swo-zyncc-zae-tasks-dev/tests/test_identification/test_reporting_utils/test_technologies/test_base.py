# %%
from types import SimpleNamespace

from taskrunner.test.factories import infrastructure_factories, provided_factories
from taskrunner.test.utils import ZaeTestCase

from identification.reporting_utils.technologies.base import BaseTechnology, get_report_module
from licensing import exceptions
from shared import consolidated_paths as paths


class TestGetReportModule(ZaeTestCase):
    def test_returns_module_defining_the_report_class(self):
        from identification.reports import software_deployment_details

        report = software_deployment_details.SddReport(sheet_type='Complete')

        self.assertIs(software_deployment_details, get_report_module(report))

    def test_returns_microsoft_module_for_microsoft_report(self):
        from identification.reports import microsoft_software_deployment_details
        from identification.reports.microsoft_sdd_report_utils.mappings import SheetName

        report = microsoft_software_deployment_details.MicrosoftSddReport(sheet_name=SheetName.WINDOWS)

        self.assertIs(microsoft_software_deployment_details, get_report_module(report))


class TestJoinModelFieldValues(ZaeTestCase):
    def test_empty_list_returns_none(self):
        self.assertIsNone(BaseTechnology.join_model_field_values([], 'env'))

    def test_joins_unique_sorted_values(self):
        models = [
            SimpleNamespace(env='production'),
            SimpleNamespace(env='test'),
            SimpleNamespace(env='production'),
        ]
        self.assertEqual('production, test', BaseTechnology.join_model_field_values(models, 'env'))

    def test_ignores_none_values(self):
        models = [SimpleNamespace(env='production'), SimpleNamespace(env=None)]
        self.assertEqual('production', BaseTechnology.join_model_field_values(models, 'env'))


class TestGetFullOperatingSystemName(ZaeTestCase):
    def test_none_operating_system_returns_none(self):
        self.assertIsNone(BaseTechnology.get_full_operating_system_name(None))

    def test_all_fields_present(self):
        operating_system = SimpleNamespace(publisher='microsoft', name='windows', edition='standard', version='2019')
        self.assertEqual(
            'microsoft windows standard 2019',
            BaseTechnology.get_full_operating_system_name(operating_system),
        )

    def test_missing_fields_are_skipped(self):
        operating_system = SimpleNamespace(publisher='microsoft', name='windows', edition=None, version=None)
        self.assertEqual('microsoft windows', BaseTechnology.get_full_operating_system_name(operating_system))


class TestGetMetricFunctionData(ZaeTestCase):
    def test_returns_default_when_any_arg_is_none(self):
        self.assertEqual(
            {'value': None, 'conflicted': False, 'default': False},
            BaseTechnology.get_metric_function_data(lambda *_args: ('unused', []), None, 'b'),
        )

    def test_returns_value_and_default_flag_on_success(self):
        error = SimpleNamespace(default_value=True)
        self.assertEqual(
            {'value': 'result', 'conflicted': False, 'default': True},
            BaseTechnology.get_metric_function_data(lambda *_args: ('result', [error]), 'a', 'b'),
        )

    def test_missing_data_error_marks_conflicted(self):
        def getter(*args):
            raise exceptions.MissingDataError('machine/1', conflict=True)

        self.assertEqual(
            {'value': None, 'conflicted': True, 'default': False},
            BaseTechnology.get_metric_function_data(getter, 'a', 'b'),
        )

    def test_inapplicable_error_is_suppressed(self):
        def getter(*args):
            raise exceptions.InapplicableError('machine/1')

        self.assertEqual(
            {'value': None, 'conflicted': False, 'default': False},
            BaseTechnology.get_metric_function_data(getter, 'a', 'b'),
        )


class TestMachineCompleteness(ZaeTestCase):
    def test_get_machine_completeness_returns_related_completeness_records(self):
        completeness = provided_factories.MachineCompletenessFactory.build(env='production')
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness] = [completeness]

        self.assertEqual([completeness], BaseTechnology().get_machine_completeness(machine))

    def test_get_machine_completeness_returns_empty_list_when_none_related(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness] = []

        self.assertEqual([], BaseTechnology().get_machine_completeness(machine))

    def test_get_machine_environment_designation_joins_related_envs(self):
        completeness_one = provided_factories.MachineCompletenessFactory.build(env='production')
        completeness_two = provided_factories.MachineCompletenessFactory.build(env='test')
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness] = [
            completeness_one,
            completeness_two,
        ]

        self.assertEqual('production, test', BaseTechnology().get_machine_environment_designation(machine))
