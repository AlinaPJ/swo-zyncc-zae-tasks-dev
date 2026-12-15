# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.review_lite.segments import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_section_regex(self):
        content = dedent(
            """\
            PARTITIONED DBA SEGMENTS (foo bar)
            ------------------------------------------------------
            AUDIT_ID,OWNER,SEGMENT_TYPE,SEGMENT_NAME,PARTITION_COUNT,PARTITION_MIN,PARTITION_MAX,HOST_NAME,INSTANCE_NAME,SYSDATE

            1,2,3,4,5,6,7,8,9,
            """,
        )

        self.assert_regex_match(
            regexes.SECTION,
            content,
            {
                'content': content,
                'header': content.splitlines()[2],
                'body': content.splitlines(keepends=True)[4],
            },
        )
