# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.review_lite.session import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_section_regex(self):
        content = dedent(
            """\
            2010-10-10_10:10:10 LOGON_TIME

            1 row selected.



            SESSIONS FOO
            ------------------------------------------

            AUDIT_ID,SID,USER#,USERNAME,COMMAND,S.STATUS,SERVER,SCHEMANAME,OSUSER,PROCESS,MACHINE,TERMINAL,PROGRAM,TYPE,MODULE,ACTION,CLIENT_INFO,LAST_CALL_ET,LOGON_TIME,HOST_NAME,INSTANCE_NAME,SYSDATE

            1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21

            1 rows selected.
            """,
        )

        self.assert_regex_match(
            regexes.SECTION.format(section='FOO'),
            content,
            {
                # matched content does not include the final line.
                'content': ''.join(content.splitlines(keepends=True)[6:-2]),
                'header': content.splitlines()[9],
                'body': content.splitlines(keepends=True)[11],
            },
        )
