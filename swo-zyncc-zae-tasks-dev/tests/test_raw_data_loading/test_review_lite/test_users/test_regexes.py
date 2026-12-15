# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.review_lite.users import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_section_regex(self):
        content = dedent(
            """\
            USERS CREATED
            ------------------------------------------
            AUDIT_ID,USERNAME,USER_ID,DEFAULT_TABLESPACE,TEMPORARY_TABLESPACE,CREATED,PROFILE,EXPIRY_DATE,ACCOUNT_STATUS,COMMON,LAST_LOGIN,HOST_NAME,INSTANCE_NAME,SYSDATE

            0,1,2,3,4,5,6,7,8,9,10,11,12,13,

            1 rows selected

            """,
        )

        self.assert_regex_match(
            regexes.SECTION,
            content,
            {
                'content': content,
                'header': 'AUDIT_ID,USERNAME,USER_ID,DEFAULT_TABLESPACE,TEMPORARY_TABLESPACE,CREATED,PROFILE,EXPIRY_DATE,ACCOUNT_STATUS,COMMON,LAST_LOGIN,HOST_NAME,INSTANCE_NAME,SYSDATE',
            },
        )

    def test_subsection_regex(self):
        content = dedent(
            """\
            USERS CREATED
            ------------------------------------------
            AUDIT_ID,USERNAME,USER_ID,DEFAULT_TABLESPACE,TEMPORARY_TABLESPACE,CREATED,PROFILE,EXPIRY_DATE,ACCOUNT_STATUS,COMMON,LAST_LOGIN,HOST_NAME,INSTANCE_NAME,SYSDATE

            0,1,2,3,4,5,6,7,8,9,10,11,12,13,

            1 rows selected

            """,
        )

        self.assert_regex_match(
            regexes.SUBSECTION,
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[:-3]),
                'header': 'AUDIT_ID,USERNAME,USER_ID,DEFAULT_TABLESPACE,TEMPORARY_TABLESPACE,CREATED,PROFILE,EXPIRY_DATE,ACCOUNT_STATUS,COMMON,LAST_LOGIN,HOST_NAME,INSTANCE_NAME,SYSDATE',
                'body': content.splitlines(keepends=True)[4],
            },
        )

    def test_error11_regex(self):
        content = dedent(
            """\
            USERS CREATED
            ------------------------------------------
            AUDIT_ID,USERNAME,USER_ID,DEFAULT_TABLESPACE,TEMPORARY_TABLESPACE,CREATED,PROFILE,EXPIRY_DATE,ACCOUNT_STATUS,COMMON,LAST_LOGIN,HOST_NAME,INSTANCE_NAME,SYSDATE

            1 rows selected

            ORA-01219: database not open: queries allowed on fixed tables/views only
            """,
        )

        self.assert_regex_match(
            regexes.ERROR11,
            content,
            {
                'content': '\n'.join(content.splitlines()),
                'header': 'AUDIT_ID,USERNAME,USER_ID,DEFAULT_TABLESPACE,TEMPORARY_TABLESPACE,CREATED,PROFILE,EXPIRY_DATE,ACCOUNT_STATUS,COMMON,LAST_LOGIN,HOST_NAME,INSTANCE_NAME,SYSDATE',
            },
        )

    def test_error12_regex(self):
        content = dedent(
            """\
            USERS CREATED
            ------------------------------------------
            AUDIT_ID,USERNAME,USER_ID,DEFAULT_TABLESPACE,TEMPORARY_TABLESPACE,CREATED,PROFILE,EXPIRY_DATE,ACCOUNT_STATUS,COMMON,LAST_LOGIN,HOST_NAME,INSTANCE_NAME,SYSDATE

            1 rows selected

            ORA-01219: database or pluggable database not open: queries allowed on fixed tables or views only
            """,
        )

        self.assert_regex_match(
            regexes.ERROR12,
            content,
            {
                'content': '\n'.join(content.splitlines()),
                'header': 'AUDIT_ID,USERNAME,USER_ID,DEFAULT_TABLESPACE,TEMPORARY_TABLESPACE,CREATED,PROFILE,EXPIRY_DATE,ACCOUNT_STATUS,COMMON,LAST_LOGIN,HOST_NAME,INSTANCE_NAME,SYSDATE',
            },
        )
