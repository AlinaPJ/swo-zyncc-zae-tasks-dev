# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.review_lite.dba_feature import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_section_regex(self):
        content = dedent(
            """\
            10g DBA_FEATURE_USAGE_STATISTICS
            --------------------------------

            AUDIT_ID,DBID,NAME,VERSION,SYSDATE

            0,"1","Partitioning","1.2","2016-09-25_17:01:00",
            """,
        )

        self.assert_regex_match(
            regexes.SECTION,
            content,
            {
                'content': content,
                'header': 'AUDIT_ID,DBID,NAME,VERSION,SYSDATE',
                'body': '0,"1","Partitioning","1.2","2016-09-25_17:01:00",\n',
            },
        )
