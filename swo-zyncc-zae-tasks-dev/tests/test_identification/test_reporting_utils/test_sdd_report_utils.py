# %%
from types import SimpleNamespace
from unittest import mock

from taskrunner.task_utils.reporting import ReportField
from taskrunner.test.utils import ZaeTestCase

from identification.reporting_utils.sdd_report_utils import (
    SddReportUtils,
    get_ad_ou,
    get_count_in_review,
    get_full_cloud_configuration_model_name,
    get_full_physical_machine_model_name,
    get_generic_virtualization_machines_lines,
    get_last_successful_discovery,
    get_sql_edition_flags,
    group_by_related,
    group_by_virtual_configuration,
    group_zone_configurations_by_zone_pool_configuration,
    render_tags_as_string,
)
from shared import consolidated_paths as paths


class _Related:
    def __init__(self, **related):
        self._related = related
        self._id = id(self)

    def __hash__(self):
        return self._id

    def __eq__(self, other):
        return isinstance(other, _Related) and self._id == other._id


class SddReportUtilsTest(ZaeTestCase):
    def test_first_populated_field_skips_null_like_values(self):
        records = [
            SimpleNamespace(count_in_review=' NULL '),
            SimpleNamespace(count_in_review='N/A'),
            SimpleNamespace(count_in_review='found'),
            SimpleNamespace(count_in_review='later'),
        ]

        with mock.patch('identification.reporting_utils.sdd_report_utils.db.get_related', return_value=records):
            self.assertEqual(get_count_in_review(SimpleNamespace()), 'found')

    def test_count_in_review_uses_fallback_when_no_evidence_has_it(self):
        with mock.patch('identification.reporting_utils.sdd_report_utils.db.get_related', return_value=[]):
            self.assertIsNone(get_count_in_review(SimpleNamespace()))
            self.assertEqual(get_count_in_review(SimpleNamespace(), fallback='=FORMULA'), '=FORMULA')

    def test_count_in_review_prefers_evidence_over_fallback(self):
        records = [SimpleNamespace(count_in_review='Yes, 00-30 days')]

        with mock.patch('identification.reporting_utils.sdd_report_utils.db.get_related', return_value=records):
            self.assertEqual(get_count_in_review(SimpleNamespace(), fallback='=FORMULA'), 'Yes, 00-30 days')

    def test_last_successful_discovery_prefers_populated_lansweeper(self):
        lansweeper_record = SimpleNamespace(last_successful_discovery='2026-01-15')

        with mock.patch(
            'identification.reporting_utils.sdd_report_utils.db.get_related',
            return_value=[lansweeper_record],
        ) as get_related:
            self.assertEqual(get_last_successful_discovery(SimpleNamespace()), '2026-01-15')

        get_related.assert_called_once_with(
            mock.ANY,
            paths.ConsolidatedAbstractMachine.to_lansweeper_all_devices,
        )

    def test_ad_ou_prefers_populated_lansweeper_value(self):
        lansweeper_record = SimpleNamespace(ad_ou='OU=Servers')

        with mock.patch(
            'identification.reporting_utils.sdd_report_utils.db.get_related',
            return_value=[lansweeper_record],
        ) as get_related:
            self.assertEqual(get_ad_ou(SimpleNamespace()), 'OU=Servers')

        get_related.assert_called_once_with(
            mock.ANY,
            paths.ConsolidatedAbstractMachine.to_lansweeper_all_devices,
        )

    def test_get_sql_edition_flags(self):
        self.assertEqual(get_sql_edition_flags([]), (False, False))
        self.assertEqual(get_sql_edition_flags(['Enterprise']), (True, False))
        self.assertEqual(get_sql_edition_flags(['Standard', None]), (False, True))
        self.assertEqual(get_sql_edition_flags(['enterprise', 'standard']), (True, True))

    def test_sheet_name_helpers(self):
        windows = SimpleNamespace(sheet_name='Windows')
        windows_server = SimpleNamespace(sheet_name='Windows Server')
        client = SimpleNamespace(sheet_name='Windows Client')
        sql = SimpleNamespace(sheet_name='SQL Server')
        other = SimpleNamespace(sheet_name='Oracle')

        self.assertTrue(SddReportUtils.is_windows_sheet(windows))
        self.assertTrue(SddReportUtils.is_windows_sheet(windows_server))
        self.assertFalse(SddReportUtils.is_windows_sheet(sql))
        self.assertTrue(SddReportUtils.is_windows_client_sheet(client))
        self.assertFalse(SddReportUtils.is_windows_client_sheet(windows))
        self.assertTrue(SddReportUtils.shows_missing_windows_edition_warning(windows))
        self.assertTrue(SddReportUtils.shows_missing_windows_edition_warning(windows_server))
        self.assertTrue(SddReportUtils.shows_missing_windows_edition_warning(client))
        self.assertFalse(SddReportUtils.shows_missing_windows_edition_warning(sql))
        self.assertTrue(SddReportUtils.is_sql_server_sheet(sql))
        self.assertFalse(SddReportUtils.is_sql_server_sheet(other))

    def test_group_by_related(self):
        path = 'relation_has__TO__example'
        host_a = _Related(hostname='a')
        host_a.hostname = 'a'
        host_b = _Related(hostname='b')
        host_b.hostname = 'b'
        machines = [
            _Related(**{path: [host_b]}),
            _Related(**{path: [host_a]}),
            _Related(**{path: [host_a]}),
        ]

        grouped = {key: list(group) for key, group in group_by_related(machines, path)}
        self.assertEqual(set(grouped), {host_a, host_b})
        self.assertEqual(len(grouped[host_a]), 2)

        by_name = {
            key: list(group) for key, group in group_by_related(machines, path, field='hostname', sort_field='hostname')
        }
        self.assertEqual(set(by_name), {'a', 'b'})

        self.assertEqual(
            list(group_by_virtual_configuration([])),
            list(
                group_by_related(
                    [],
                    paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component,
                ),
            ),
        )
        self.assertEqual(
            list(group_zone_configurations_by_zone_pool_configuration([])),
            list(
                group_by_related(
                    [],
                    paths.ConsolidatedZoneConfiguration.to_zone_pool_configuration,
                ),
            ),
        )

    def test_name_and_tag_rendering(self):
        self.assertIsNone(get_full_cloud_configuration_model_name(None))
        self.assertEqual(
            get_full_cloud_configuration_model_name(
                SimpleNamespace(provider='Azure', family=None, instance_type='D2s'),
            ),
            'Azure D2s',
        )
        self.assertIsNone(get_full_physical_machine_model_name(None))
        self.assertEqual(
            get_full_physical_machine_model_name(
                SimpleNamespace(manufacturer='Dell', family='PowerEdge', model='R740'),
            ),
            'Dell PowerEdge R740',
        )
        self.assertIsNone(render_tags_as_string([]))
        tags = [
            SimpleNamespace(key='b', value='2'),
            SimpleNamespace(key='a', value='1'),
        ]
        self.assertEqual(render_tags_as_string(tags), 'a: 1, b: 2')

    def test_join_warnings(self):
        self.assertIsNone(SddReportUtils.join_warnings(None, ''))
        self.assertEqual(SddReportUtils.join_warnings('one', None, 'two'), 'one | two')

    def test_get_business_unit(self):
        path = paths.ConsolidatedAbstractMachine.to_tag
        provided = SimpleNamespace(key='business_unit', value='Finance', provided=True)
        other = SimpleNamespace(key='business_unit', value='Sales', provided=False)
        model = _Related(**{path: [provided, other]})
        self.assertEqual(SddReportUtils.get_business_unit(model), 'Finance')
        self.assertEqual(SddReportUtils.get_business_unit([model]), 'Finance')

        multiple = _Related(
            **{path: [provided, SimpleNamespace(key='business_unit', value='HR', provided=True)]},
        )
        self.assertEqual(SddReportUtils.get_business_unit(multiple), 'Finance, HR')
        self.assertEqual(SddReportUtils.get_business_unit([model, multiple, _Related(**{path: []})]), 'Finance, HR')
        self.assertEqual(SddReportUtils.get_business_units([model, multiple]), {'Finance', 'HR'})

        missing = _Related()
        with mock.patch('identification.reporting_utils.sdd_report_utils.db') as db:
            db.get_related.return_value = []
            self.assertIsNone(SddReportUtils.get_business_unit(missing))
            db.get_related.return_value = [SimpleNamespace(key='business_unit', value='Ops', provided=True)]
            self.assertEqual(SddReportUtils.get_business_unit(missing), 'Ops')

    def test_roll_up_business_units(self):
        def make_row(*business_units):
            field = ReportField('Business Unit', value=None)
            return {'data': [field], 'business_units': set(business_units), 'business_unit_field': field}

        host_row, vm_row, database_row, other_database_row = make_row('A'), make_row('B'), make_row('A'), make_row('D')
        host = {
            'data': [],
            'children': [
                host_row,
                {'data': [], 'children': [vm_row]},
                {'data': [], 'children': [database_row, other_database_row]},
            ],
        }

        rendered = set()
        self.assertEqual(SddReportUtils.roll_up_business_units([host], rendered), {'A', 'B', 'D'})

        self.assertEqual(host_row['business_unit_field'].value, 'A, B, D')
        self.assertEqual(vm_row['business_unit_field'].value, 'B')
        # Lines next to each other do not combine their business units
        self.assertEqual(database_row['business_unit_field'].value, 'A')
        self.assertEqual(other_database_row['business_unit_field'].value, 'D')
        self.assertEqual(rendered, {'A, B, D', 'A', 'B', 'D'})

    def test_get_linetype_line(self):
        helper = SddReportUtils()
        self.assertEqual(helper.get_linetype_line('Cluster', None), [])
        self.assertEqual(helper.get_linetype_line('Cluster', ''), [])

        line = helper.get_linetype_line('Cluster', 'manual source', ReportField('Extra', value='x'))
        self.assertEqual(line[0]['data'][0].value, 'Cluster')
        self.assertIsNone(line[0]['data'][1].value)

        parent = SimpleNamespace(_id='parent')
        evidence = SimpleNamespace(name='inferred.csv', inferred=True, path='/input/raw.csv')
        with mock.patch('identification.reporting_utils.sdd_report_utils.db') as db:
            db.get_related_iter.return_value = [evidence]
            line = helper.get_linetype_line('Physical Machine', parent)
        self.assertEqual(line[0]['data'][1].value, 'inferred.csv')

        file_evidence = SimpleNamespace(name='raw.csv', inferred=False, path='/data/input/raw.csv')
        helper.include_business_unit = True
        helper.business_units_getter = mock.Mock(return_value={'B', 'A'})
        helper.business_unit_excluded_linetypes = set()
        with mock.patch('identification.reporting_utils.sdd_report_utils.db') as db:
            db.get_related_iter.return_value = [file_evidence]
            line = helper.get_linetype_line('Physical Machine', parent)
        self.assertEqual(line[0]['data'][2].value, 'A, B')
        self.assertEqual(line[0]['business_units'], {'A', 'B'})

    def test_generic_virtualization_lines_without_configuration(self):
        report = SimpleNamespace(is_microsoft_variant=False, encountered_abstract_machines=set())
        with mock.patch('identification.reporting_utils.technologies.generic.db') as db:
            db.get_related_iter.return_value = []
            self.assertEqual(get_generic_virtualization_machines_lines(report, [], SimpleNamespace()), [])
