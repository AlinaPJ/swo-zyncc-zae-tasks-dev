# %%
from types import SimpleNamespace
from unittest import mock

from taskrunner.task_utils.reporting import ReportGroup
from taskrunner.test.factories import infrastructure_factories
from taskrunner.test.utils import ZaeTestCase

from identification.reporting_utils.technologies import cloud as cloud_module
from identification.reporting_utils.technologies.cloud import CloudTechnology
from identification.reports import microsoft_software_deployment_details, software_deployment_details
from identification.reports.microsoft_sdd_report_utils.azure_info import get_azure_info_for_machine as azure_info_helper
from identification.utils import Virtualization
from licensing.metrics import Metric
from shared import consolidated_paths as paths


class FakeMicrosoftReport:
    is_microsoft_variant = True
    sheet_name = 'Windows'


class FakeStandardReport:
    pass


class TestIsMicrosoftVariant(ZaeTestCase):
    def test_true_for_microsoft_variant_report(self):
        self.assertTrue(CloudTechnology._is_microsoft_variant(FakeMicrosoftReport()))

    def test_false_for_standard_variant_report(self):
        self.assertFalse(CloudTechnology._is_microsoft_variant(FakeStandardReport()))


class TestGetCloudVirtualization(ZaeTestCase):
    """Test provider-to-Virtualization mapping."""

    def test_amazon_ec2(self):
        cloud_config = SimpleNamespace(provider='amazon', family='m5.xlarge')
        self.assertEqual(Virtualization.AMAZON_EC2_CLOUD, CloudTechnology.get_cloud_virtualization(cloud_config))

    def test_amazon_rds(self):
        cloud_config = SimpleNamespace(provider='amazon', family='db.r5.large')
        self.assertEqual(Virtualization.AMAZON_RDS_CLOUD, CloudTechnology.get_cloud_virtualization(cloud_config))

    def test_amazon_ec2_none_family(self):
        """Family is None — str(None) does not start with 'db', so should be EC2."""
        cloud_config = SimpleNamespace(provider='amazon', family=None)
        self.assertEqual(Virtualization.AMAZON_EC2_CLOUD, CloudTechnology.get_cloud_virtualization(cloud_config))

    def test_google(self):
        cloud_config = SimpleNamespace(provider='google', family='n1-standard-4')
        self.assertEqual(Virtualization.GOOGLE_CLOUD, CloudTechnology.get_cloud_virtualization(cloud_config))

    def test_microsoft(self):
        cloud_config = SimpleNamespace(provider='microsoft', family='D2s_v3')
        self.assertEqual(Virtualization.MICROSOFT_CLOUD, CloudTechnology.get_cloud_virtualization(cloud_config))

    def test_oracle(self):
        cloud_config = SimpleNamespace(provider='oracle', family='VM.Standard2.1')
        self.assertEqual(Virtualization.ORACLE_CLOUD, CloudTechnology.get_cloud_virtualization(cloud_config))

    def test_generic_unknown_provider(self):
        cloud_config = SimpleNamespace(provider='alibaba', family='ecs.g6.large')
        self.assertEqual(Virtualization.GENERIC_CLOUD, CloudTechnology.get_cloud_virtualization(cloud_config))

    def test_generic_none_provider(self):
        cloud_config = SimpleNamespace(provider=None, family=None)
        self.assertEqual(Virtualization.GENERIC_CLOUD, CloudTechnology.get_cloud_virtualization(cloud_config))


class TestGetCloudMetricKey(ZaeTestCase):
    """Test metric key selection for standalone cloud machines."""

    def test_ocpu_metric_for_oracle(self):
        cloud_config = SimpleNamespace(provider='oracle', ocpu=True)
        result = CloudTechnology.get_cloud_metric_key(cloud_config)
        self.assertIn('ORACLE_CLOUD_OCPU', result)

    def test_ocpu_metric_for_oracle_with_ocpu(self):
        cloud_config = SimpleNamespace(provider='oracle', ocpu=True)
        result = CloudTechnology.get_cloud_metric_key(cloud_config)
        self.assertIn('ORACLE_CLOUD_OCPU', result)

    def test_vcpu_metric_for_amazon(self):
        cloud_config = SimpleNamespace(provider='amazon', ocpu=False)
        result = CloudTechnology.get_cloud_metric_key(cloud_config)
        self.assertIn('AMAZON_CLOUD_VCPU', result)

    def test_vcpu_metric_for_microsoft(self):
        cloud_config = SimpleNamespace(provider='microsoft', ocpu=False)
        result = CloudTechnology.get_cloud_metric_key(cloud_config)
        self.assertIn('MICROSOFT_CLOUD_VCPU', result)

    def test_nonauthorised_for_none_provider(self):
        cloud_config = SimpleNamespace(provider=None, ocpu=False)
        self.assertEqual(Metric.NONAUTHORISED_CLOUD_VCPU.name, CloudTechnology.get_cloud_metric_key(cloud_config))

    def test_nonauthorised_for_unknown_provider_without_ocpu(self):
        cloud_config = SimpleNamespace(provider='alibaba', ocpu=False)
        self.assertEqual(Metric.NONAUTHORISED_CLOUD_VCPU.name, CloudTechnology.get_cloud_metric_key(cloud_config))


class TestGetCloudEsxiMetricKey(ZaeTestCase):
    """Test metric key selection for cloud ESXi hosts (different fallback)."""

    def test_ocpu_metric(self):
        cloud_config = SimpleNamespace(provider='oracle', ocpu=True)
        result = CloudTechnology.get_cloud_esxi_metric_key(cloud_config)
        self.assertIn('ORACLE_CLOUD_OCPU', result)

    def test_vcpu_metric_when_no_ocpu(self):
        cloud_config = SimpleNamespace(provider='amazon', ocpu=False)
        result = CloudTechnology.get_cloud_esxi_metric_key(cloud_config)
        self.assertIn('AMAZON_CLOUD_VCPU', result)

    def test_none_fallback_when_no_provider(self):
        cloud_config = SimpleNamespace(provider=None, ocpu=False)
        self.assertIsNone(CloudTechnology.get_cloud_esxi_metric_key(cloud_config))

    def test_none_fallback_when_empty_provider(self):
        cloud_config = SimpleNamespace(provider='', ocpu=False)
        self.assertIsNone(CloudTechnology.get_cloud_esxi_metric_key(cloud_config))


class TestGetCloudMachines(ZaeTestCase):
    @mock.patch('identification.reporting_utils.technologies.cloud.db')
    def test_standard_variant_uses_shared_select_related(self, mock_db):
        report = SimpleNamespace(encountered_abstract_machines={'already-seen'})
        mock_db.filter_iter.return_value = ['machine']

        result = CloudTechnology._get_cloud_machines(report)

        self.assertEqual(['machine'], result)
        _, kwargs = mock_db.filter_iter.call_args
        self.assertEqual(cloud_module._CLOUD_SELECT_RELATED, kwargs['select_related'])
        self.assertNotIn(paths.ConsolidatedAbstractMachine.to_lpar_config, kwargs['select_related'])

    @mock.patch('identification.reporting_utils.technologies.cloud.db')
    def test_microsoft_variant_prefetches_extra_virtualization_paths(self, mock_db):
        report = SimpleNamespace(is_microsoft_variant=True, encountered_abstract_machines=set())
        mock_db.filter_iter.return_value = []

        CloudTechnology._get_cloud_machines(report)

        _, kwargs = mock_db.filter_iter.call_args
        self.assertEqual(cloud_module._MICROSOFT_CLOUD_SELECT_RELATED, kwargs['select_related'])
        self.assertIn(paths.ConsolidatedAbstractMachine.to_lpar_config, kwargs['select_related'])


class TestGetCloudMachineLines(ZaeTestCase):
    @mock.patch.object(CloudTechnology, 'get_cloud_machine_line')
    @mock.patch.object(CloudTechnology, '_get_cloud_machines')
    def test_standard_variant_uses_shared_line_builder(self, mock_get_machines, mock_get_line):
        machine_with_line = SimpleNamespace(_id='with-line')
        machine_without_line = SimpleNamespace(_id='without-line')
        report = SimpleNamespace(encountered_abstract_machines=set())
        mock_get_machines.return_value = [machine_with_line, machine_without_line]
        mock_get_line.side_effect = [{'data': ['line']}, None]

        result = CloudTechnology.get_cloud_machine_lines(report)

        self.assertEqual([{'data': ['line']}], result)
        self.assertEqual({'with-line', 'without-line'}, report.encountered_abstract_machines)
        mock_get_line.assert_any_call(report, machine_with_line)

    @mock.patch.object(CloudTechnology, '_get_cloud_machine_line_microsoft')
    @mock.patch.object(CloudTechnology, '_get_cloud_machines')
    def test_microsoft_variant_uses_microsoft_line_builder(self, mock_get_machines, mock_get_line):
        machine = SimpleNamespace(_id='azure-machine')
        report = SimpleNamespace(is_microsoft_variant=True, encountered_abstract_machines=set())
        mock_get_machines.return_value = [machine]
        mock_get_line.return_value = {'data': ['ms-line']}

        result = CloudTechnology.get_cloud_machine_lines(report)

        self.assertEqual([{'data': ['ms-line']}], result)
        mock_get_line.assert_called_once_with(report, machine)


def _find_field(fields, header):
    for field in fields:
        if isinstance(field, ReportGroup):
            found = _find_field(field.fields, header)
            if found is not None:
                return found
        elif field.header == header:
            return field
    return None


class TestGetCloudEsxiHostLine(ZaeTestCase):
    """The cloud ESXi host lines must only use names that the running SDD report module defines."""

    def setUp(self):
        super().setUp()
        self.esxi_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        self.cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory.build(
            provider='amazon',
            family='m5',
            instance_type='m5.xlarge',
            ocpu=False,
        )
        self.report = mock.MagicMock(encountered_abstract_machines=set(), sheet_name='Windows')

    def _get_machine_model(self, report_module, line_builder, **kwargs):
        # spec makes names the real report module lacks raise AttributeError, as they do in a run.
        with mock.patch.object(cloud_module, 'get_report_module', return_value=mock.MagicMock(spec=report_module)):
            line = line_builder(
                self.report,
                esxi_machine=self.esxi_machine,
                cloud_configuration=[self.cloud_configuration],
                machine_completeness=[],
                operating_system=None,
                **kwargs,
            )
        return _find_field(line['data'], 'Machine Model').value

    def test_standard_report_shows_cloud_machine_model(self):
        machine_model = self._get_machine_model(
            software_deployment_details,
            CloudTechnology.get_cloud_esxi_host_line,
            tags=[],
            sheet_related_lines=[],
        )

        self.assertEqual('amazon m5 m5.xlarge', machine_model)

    def test_microsoft_report_shows_cloud_machine_model(self):
        machine_model = self._get_machine_model(
            microsoft_software_deployment_details,
            CloudTechnology.get_cloud_esxi_host_line_microsoft,
            cluster_cores_data={'value': 48},
            number_of_hosts_in_cluster=2,
            vmotion_setting=False,
            virtual_configuration=None,
            cloud_esxi_warning=None,
            windows_sheet_lines=[],
            sql_server_sheet_lines=[],
            sheet_related_lines=[],
            vm_machine_lines=[],
        )

        self.assertEqual('amazon m5 m5.xlarge', machine_model)


class TestAzureInfoImport(ZaeTestCase):
    def test_cloud_module_uses_azure_info_helper_directly(self):
        """Ruff F401 would drop an unused import; this helper is called from the Microsoft line."""
        self.assertIs(azure_info_helper, cloud_module.get_azure_info_for_machine)
