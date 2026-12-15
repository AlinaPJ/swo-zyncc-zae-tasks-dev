# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.review_lite.v_option import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_section_regex(self):
        content = dedent(
            """\
            DATABASE OPTIONS
            ------------------------------------------
            AUDIT_ID,PARAMETER,VALUE,HOST_NAME,INSTANCE_NAME,SYSDATE

            0,1,2,3,4,5,
            0,1,2,3,4,5,
            """,
        )

        self.assert_regex_match(
            regexes.SECTION,
            content,
            {
                'content': content,
                'header': content.splitlines()[2],
                'body': ''.join(content.splitlines(keepends=True)[4:]),
            },
        )
