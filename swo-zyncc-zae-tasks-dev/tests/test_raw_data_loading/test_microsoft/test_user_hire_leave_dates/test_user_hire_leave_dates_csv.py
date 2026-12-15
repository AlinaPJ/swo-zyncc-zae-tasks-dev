# %%
from zae_data_models import microsoft

from taskrunner.test.utils import SimpleArangoZaeTestCase

from raw_data_loading.microsoft.user_hire_leave_dates import catalog

from tests.test_raw_data_loading.utils import ProcessFileTestMixin


class UserHireLeaveDatesCsvTest(ProcessFileTestMixin, SimpleArangoZaeTestCase):
    def test_single_row_valid(self):
        results = self.process_test_file('single_row.csv', 'csv', catalog.SECTIONS, test_path=__file__)
        self.assert_valid_results(results)
        self.assert_section_status(results, 'M365 User Hire Leave Dates')
        self.db.get(
            microsoft.UserHireLeaveDates,
            hire_date='2024-01-15',
            leave_date='2026-08-31',
            user_principal_name='person@example.com',
        )
