# %%
from zae_data_models import microsoft

from taskrunner.test.utils import SimpleArangoZaeTestCase

from raw_data_loading.microsoft.license_assignment_dates import catalog

from tests.test_raw_data_loading.utils import ProcessFileTestMixin


class LicenseAssignmentDatesCsvTest(ProcessFileTestMixin, SimpleArangoZaeTestCase):
    def test_single_row_valid(self):
        results = self.process_test_file('single_row.csv', 'csv', catalog.SECTIONS, test_path=__file__)
        self.assert_valid_results(results)
        self.assert_section_status(results, 'M365 License Assignment Dates')
        self.db.get(
            microsoft.LicenseAssignmentDates,
            earliest_plan_date='2026-09-21',
            latest_plan_date='2026-09-22',
            plans_disabled='POWER_BI_PRO',
            plans_in_license='EXCHANGE_S_STANDARD;SHAREPOINTSTANDARD',
            product_title='Microsoft 365 E3',
            sku_part_number='ENTERPRISEPACK',
            user_principal_name='agent@example.com',
        )
