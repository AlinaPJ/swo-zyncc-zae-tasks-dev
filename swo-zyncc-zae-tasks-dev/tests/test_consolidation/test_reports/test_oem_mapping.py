# %%
from taskrunner.test.utils import ArangoZaeTestCase

from consolidation.reports import oem_mapping
from raw_data_loading.provided.oem_mapping import catalog


class TestOemMapping(ArangoZaeTestCase):
    def test_get_oem_mapping_view(self):
        data = oem_mapping.get_oem_mapping_view()

        with self.subTest('No data'):
            self.assertEqual([], data['data'])

        section = next(section for section in catalog.SECTIONS if section['sheet_name'] == 'OEM Mapping')

        with self.subTest('Header is covered by raw data loading catalog'):
            column_keys = {report_field.header for report_field in data['header']}
            supported_header = set(section['ignored_columns']).union(section['mapping'])

            self.assertTrue(supported_header.issuperset(column_keys), msg=column_keys.difference(supported_header))
