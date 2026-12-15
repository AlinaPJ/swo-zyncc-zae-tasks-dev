# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.review_lite.version import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_section_regex(self):
        content = dedent(
            """\
            DATABASE FOO
            ------------------------------------------
            AUDIT_ID,BANNER,HOST_NAME,INSTANCE_NAME,SYSDATE

            0,1,2,3,4,
            DATABASE BAR
            -------------------------------------------
            AUDIT_ID,ACTION_TIME#ACTION#NAMESPACE#VERSION#ID#COMMENTS,HOST_NAME,INSTANCE_NAME,SYSDATE

            0,1#2#3#4#5#6,7,8,9,
            """,
        )

        self.assert_regex_match(
            regexes.SECTION.format(section='BAR'),
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[5:]),
                'header': content.splitlines()[7],
            },
        )

    def test_subsection_regex(self):
        content = dedent(
            """\
            DATABASE FOO
            ------------------------------------------
            AUDIT_ID,BANNER,HOST_NAME,INSTANCE_NAME,SYSDATE

            0,1,2,3,4,
            DATABASE BAR
            -------------------------------------------
            AUDIT_ID,ACTION_TIME#ACTION#NAMESPACE#VERSION#ID#COMMENTS,HOST_NAME,INSTANCE_NAME,SYSDATE

            0,1#2#3#4#5#6,7,8,9,
            """,
        )

        self.assert_regex_match(
            regexes.SUBSECTION.format(section='FOO'),
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[:5]),
                'header': content.splitlines()[2],
                'body': ''.join(content.splitlines(keepends=True)[4]),
            },
        )

    def test_error11_regex(self):
        content = dedent(
            """\
            DATABASE FOO
            ------------------------------------------
            AUDIT_ID,BANNER,HOST_NAME,INSTANCE_NAME,SYSDATE

            0,1,2,3,4,
            DATABASE PATCHES
            -------------------------------------------
            AUDIT_ID,ACTION_TIME#ACTION#NAMESPACE#VERSION#ID#COMMENTS,HOST_NAME,INSTANCE_NAME,SYSDATE

            0 rows selected

            ORA-01219: database not open: queries allowed on fixed tables/views only
            """,
        )

        self.assert_regex_match(
            regexes.ERROR11,
            content,
            {
                'content': '\n'.join(content.splitlines()[5:]),
                'header': content.splitlines()[7],
            },
        )

    def test_error12_regex(self):
        content = dedent(
            """\
            DATABASE FOO
            ------------------------------------------
            AUDIT_ID,BANNER,HOST_NAME,INSTANCE_NAME,SYSDATE

            0,1,2,3,4,
            DATABASE PATCHES
            -------------------------------------------
            AUDIT_ID,ACTION_TIME#ACTION#NAMESPACE#VERSION#ID#COMMENTS,HOST_NAME,INSTANCE_NAME,SYSDATE

            0 rows selected

            ORA-01219: database or pluggable database not open: queries allowed on fixed tables or views only
            """,
        )

        self.assert_regex_match(
            regexes.ERROR12,
            content,
            {
                'content': '\n'.join(content.splitlines()[5:]),
                'header': content.splitlines()[7],
            },
        )

    def test_no_rows_regex(self):
        content = dedent(
            """\
            DATABASE FOO
            ------------------------------------------
            AUDIT_ID,BANNER,HOST_NAME,INSTANCE_NAME,SYSDATE

            0,1,2,3,4,
            DATABASE PATCHES
            -------------------------------------------
            AUDIT_ID,ACTION_TIME#ACTION#NAMESPACE#VERSION#ID#COMMENTS,HOST_NAME,INSTANCE_NAME,SYSDATE
            """,
        )

        self.assert_regex_match(
            regexes.NO_ROWS,
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[5:]),
                'header': content.splitlines()[7],
            },
        )
