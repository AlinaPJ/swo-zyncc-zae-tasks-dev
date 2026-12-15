# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.review_lite.parameter import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_section_regex(self):
        content = dedent(
            """\
            DATABASE PARAMETER
            ------------------------------------------
            AUDIT_ID,NAME,VALUE,ISDEFAULT,DESCRIPTION,HOST_NAME,INSTANCE_NAME,SYSDATE

            1,2,3,4,5,6,7,

            1 row selected.
            """,
        )

        self.assert_regex_match(
            regexes.SECTION,
            content,
            {
                # matched content does not include the final lines.
                'content': ''.join(content.splitlines(keepends=True)[:-2]),
                'header': content.splitlines()[2],
                'body': content.splitlines(keepends=True)[4],
            },
        )
