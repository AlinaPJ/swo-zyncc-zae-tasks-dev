# %%
from zae_data_models import microsoft

from taskrunner.test.utils import SimpleArangoZaeTestCase

from raw_data_loading.microsoft.sharepoint_sites import catalog

from tests.test_raw_data_loading.utils import ProcessFileTestMixin


class SharepointSitesCsvTest(ProcessFileTestMixin, SimpleArangoZaeTestCase):
    def test_single_row_valid(self):
        results = self.process_test_file('single_row.csv', 'csv', catalog.SECTIONS, test_path=__file__)
        self.assert_valid_results(results)
        self.assert_section_status(results, 'M365 SharePoint Sites')
        self.db.get(
            microsoft.SharepointSites,
            active_file_count='12',
            days_since_activity='3',
            file_count='20',
            inactive='False',
            is_deleted='False',
            last_activity_date='2026-09-22',
            site_owner='owner@example.com',
            page_view_count='45',
            site_id='11111111-2222-3333-4444-555555555555',
            site_name='Engineering Portal',
            site_url='https://contoso.sharepoint.com/sites/engineering',
            storage_allocated_gb='1024',
            storage_used_gb='128',
            system_site='False',
            template='TEAMSITE#0',
        )
