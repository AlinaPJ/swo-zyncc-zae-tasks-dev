# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.review_lite.license import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_section_regex(self):
        content = dedent(
            """\
            LICENSE FOO
            ------------------------------------------

            AUDIT_ID,SESSIONS_MAX,SESSIONS_WARNING,INSTANCE_NAME,SYSDATE

            0,0,0,Zyncc,2010-01-01_01:33:44,
            0,2,1,Blay,2003-12-01_01:22:44,

            1 row selected.
            """,
        )

        self.assert_regex_match(
            regexes.SECTION.format(section='FOO'),
            content,
            {
                # matched content does not include the final line.
                'content': ''.join(content.splitlines(keepends=True)[:-2]),
                'header': 'AUDIT_ID,SESSIONS_MAX,SESSIONS_WARNING,INSTANCE_NAME,SYSDATE',
                'body': '0,0,0,Zyncc,2010-01-01_01:33:44,\n0,2,1,Blay,2003-12-01_01:22:44,\n',
            },
        )
