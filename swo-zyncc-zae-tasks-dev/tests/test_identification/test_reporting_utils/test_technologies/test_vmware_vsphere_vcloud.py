# %%
from types import SimpleNamespace
from unittest import mock

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.test.factories import infrastructure_factories
from taskrunner.test.utils import ZaeTestCase

from identification.reporting_utils.sdd_report_utils import key_related_attribute
from identification.reporting_utils.technologies.vmware_vsphere_vcloud import VmwareVsphereVcloudTechnology
from shared import consolidated_paths as paths


class FakeMicrosoftReport:
    is_microsoft_variant = True
    sheet_name = 'Windows'


class FakeStandardReport:
    pass


class TestIsMicrosoftVariant(ZaeTestCase):
    def test_true_for_microsoft_variant_report(self):
        self.assertTrue(VmwareVsphereVcloudTechnology._is_microsoft_variant(FakeMicrosoftReport()))

    def test_false_for_standard_variant_report(self):
        self.assertFalse(VmwareVsphereVcloudTechnology._is_microsoft_variant(FakeStandardReport()))


class TestUnknownSqlEditionDetection(ZaeTestCase):
    def test_microsoft_path_delegates_to_report_evidence_logic(self):
        machine = SimpleNamespace()
        report_module = SimpleNamespace(has_unknown_sql_edition=mock.Mock(return_value=True))

        result = VmwareVsphereVcloudTechnology._has_unknown_sql_edition_on_machine(report_module, machine)

        self.assertTrue(result)
        report_module.has_unknown_sql_edition.assert_called_once_with(machine)


class TestGetVersions(ZaeTestCase):
    def test_returns_unique_version_values(self):
        mapped_versions = {
            '6.0': {'version': '6.0.0'},
            '6.0-patched': {'version': '6.0.0'},
            '6.5': {'version': '6.5.0'},
        }
        self.assertEqual({'6.0.0', '6.5.0'}, VmwareVsphereVcloudTechnology.get_versions(mapped_versions))


class TestIsDynamicallyProvisioned(ZaeTestCase):
    def test_true_when_vmotion_and_drs_enabled(self):
        virtual_configuration = SimpleNamespace(
            distributed_resource_scheduler_enabled=True,
            high_availability_enabled=False,
        )
        self.assertTrue(
            VmwareVsphereVcloudTechnology.is_dynamically_provisioned(
                vmotion_setting=True,
                virtual_configuration=virtual_configuration,
            ),
        )

    def test_true_when_vmotion_and_ha_enabled(self):
        virtual_configuration = SimpleNamespace(
            distributed_resource_scheduler_enabled=False,
            high_availability_enabled=True,
        )
        self.assertTrue(
            VmwareVsphereVcloudTechnology.is_dynamically_provisioned(
                vmotion_setting=True,
                virtual_configuration=virtual_configuration,
            ),
        )

    def test_false_when_vmotion_disabled(self):
        virtual_configuration = SimpleNamespace(
            distributed_resource_scheduler_enabled=True,
            high_availability_enabled=True,
        )
        self.assertFalse(
            VmwareVsphereVcloudTechnology.is_dynamically_provisioned(
                vmotion_setting=False,
                virtual_configuration=virtual_configuration,
            ),
        )

    def test_false_when_neither_drs_nor_ha_enabled(self):
        virtual_configuration = SimpleNamespace(
            distributed_resource_scheduler_enabled=False,
            high_availability_enabled=False,
        )
        self.assertFalse(
            VmwareVsphereVcloudTechnology.is_dynamically_provisioned(
                vmotion_setting=True,
                virtual_configuration=virtual_configuration,
            ),
        )


class TestKeyRelatedAttribute(ZaeTestCase):
    PATH = paths.ConsolidatedAbstractMachine.to_managing_host_from_host

    def test_returns_field_value_from_related_object(self):
        vcenter_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build(
            name='vcenter01',
            domain_name=None,
        )
        origin = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        origin._related[self.PATH] = [vcenter_machine]

        self.assertEqual(
            'vcenter01',
            key_related_attribute(origin, self.PATH, field='hostname'),
        )

    def test_returns_related_object_itself_when_no_field_given(self):
        vcenter_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build(
            name='vcenter01',
            domain_name=None,
        )
        origin = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        origin._related[self.PATH] = [vcenter_machine]

        self.assertIs(vcenter_machine, key_related_attribute(origin, self.PATH))

    def test_returns_default_when_no_related_object(self):
        origin = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        origin._related[self.PATH] = []

        self.assertEqual(
            '',
            key_related_attribute(origin, self.PATH, field='hostname'),
        )


class TestGroupByVcenterMachine(ZaeTestCase):
    PATH = paths.ConsolidatedAbstractMachine.to_managing_host_from_host

    def test_groups_machines_by_their_managing_vcenter(self):
        vcenter1 = infrastructure_factories.ConsolidatedAbstractMachineFactory.build(name='vcenter01', domain_name=None)
        vcenter2 = infrastructure_factories.ConsolidatedAbstractMachineFactory.build(name='vcenter02', domain_name=None)

        machine_a = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine_a._related[self.PATH] = [vcenter1]
        machine_b = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine_b._related[self.PATH] = [vcenter2]
        machine_c = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine_c._related[self.PATH] = [vcenter1]

        grouped = {
            vcenter_machine.hostname: list(machines)
            for vcenter_machine, machines in VmwareVsphereVcloudTechnology.group_by_vcenter_machine(
                None,
                [machine_a, machine_b, machine_c],
            )
        }

        self.assertCountEqual(['vcenter01', 'vcenter02'], grouped.keys())
        self.assertEqual([machine_a, machine_c], grouped['vcenter01'])
        self.assertEqual([machine_b], grouped['vcenter02'])


class TestGroupByMachineType(ZaeTestCase):
    @mock.patch('identification.reporting_utils.technologies.vmware_vsphere_vcloud.db')
    def test_groups_machines_by_type(self, mock_db):
        non_vcenter_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        vcenter_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        all_vcenters_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()

        def fake_get_one_related(machine, _path, **_filters):
            if machine is non_vcenter_machine:
                raise ObjectDoesNotExist('no vcenter server component found', model_class=None)
            if machine is vcenter_machine:
                return SimpleNamespace(version='5.1')
            return SimpleNamespace(version='unknown-future-version')

        mock_db.get_one_related.side_effect = fake_get_one_related

        grouped = {
            machine_type: list(machines)
            for machine_type, machines in VmwareVsphereVcloudTechnology.group_by_machine_type(
                None,
                [non_vcenter_machine, vcenter_machine, all_vcenters_machine],
            )
        }

        self.assertCountEqual(
            ['non vcenter machine', 'vcenter machine', 'all vcenters machine'],
            grouped.keys(),
        )
        self.assertEqual([non_vcenter_machine], grouped['non vcenter machine'])
        self.assertEqual([vcenter_machine], grouped['vcenter machine'])
        self.assertEqual([all_vcenters_machine], grouped['all vcenters machine'])


class TestGetAllVcentersLine(ZaeTestCase):
    @mock.patch('identification.reporting_utils.technologies.vmware_vsphere_vcloud.db')
    def test_includes_business_units_without_oracle_processor_fields(self, mock_db):
        all_vcenters_machine = object()
        vmware_machine = object()
        mock_db.get_related_iter.return_value = [vmware_machine]
        report = SimpleNamespace(
            get_business_units=mock.Mock(return_value={'Business Unit A'}),
            get_metric_columns=mock.Mock(return_value=[]),
        )

        line = VmwareVsphereVcloudTechnology.get_all_vcenters_line(report, [all_vcenters_machine])

        all_vcenters_row = line['children'][0]
        business_unit_field = next(field for field in all_vcenters_row['data'] if field.header == 'Business Unit')
        self.assertEqual('Business Unit A', business_unit_field.value)
        self.assertEqual({'Business Unit A'}, all_vcenters_row['business_units'])
        self.assertIs(business_unit_field, all_vcenters_row['business_unit_field'])
        report.get_business_units.assert_called_once_with([vmware_machine])
