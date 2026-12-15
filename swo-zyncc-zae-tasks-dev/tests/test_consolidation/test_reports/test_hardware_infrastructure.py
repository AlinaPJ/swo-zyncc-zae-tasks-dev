# %%
from taskrunner.test.utils import ArangoZaeTestCase

from consolidation.reports import hardware_infrastructure
from raw_data_loading.provided.hardware_infrastructure import catalog


class TestHardwareInfrastructure(ArangoZaeTestCase):
    def test_hardware_infrastructure_report_headers(self):
        header = hardware_infrastructure.HARDWARE_INFRASTRUCTURE_REPORT_HEADERS
        section = next(section for section in catalog.SECTIONS if section['sheet_name'] == 'Hardware Infrastructure')

        with self.subTest('Header is covered by raw data loading catalog'):
            column_keys = {report_field.header for report_field in header}
            supported_header = set(section['ignored_columns']).union(section['mapping'])

            self.assertTrue(supported_header.issuperset(column_keys), msg=column_keys.difference(supported_header))
