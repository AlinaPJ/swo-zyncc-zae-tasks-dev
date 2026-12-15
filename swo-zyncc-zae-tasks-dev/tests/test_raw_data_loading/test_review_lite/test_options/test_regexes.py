# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.review_lite.options import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_section_regex(self):
        content = dedent(
            """\
            *** FOO
            ======================================================================

            ORACLE FOO INSTALLED: FALSE

            OWNER                SEGMENT_TYPE       SEGMENT_NAME  MIN_CREATED         MIN_LAST_DLL_TIME
            -------------------- ------------------ ------------- ------------------- -------------------
            SYS                  INDEX FOO          FOO1234567890 2017-03-06_11:22:33 2017-11-16_11:22:33
            SYSTEM               INDEX FOO          SYS$$         2017-03-06_11:22:10 2017-10-16_11:22:33

            2 rows selected.

            IF NO ROWS ARE RETURNED, THEN FOO!

            * Foo objects on BAR

            no rows selected



            *** BAZ (Better Analysis Zyncc)
            ======================================================================
            """,
        )

        self.assert_regex_match(
            regexes.SECTION.format(section='FOO'),
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[2:-2]),
            },
        )

    def test_subsection_regex(self):
        pass

    def test_table_regex(self):
        content = dedent(
            """\
            ORACLE FOO INSTALLED: FALSE

            OWNER                SEGMENT_TYPE       SEGMENT_NAME  MIN_CREATED         MIN_LAST_DLL_TIME
            -------------------- ------------------ ------------- ------------------- -------------------
            SYS                  INDEX FOO          FOO1234567890 2017-03-06_11:22:33 2017-11-16_11:22:33
            SYSTEM               INDEX FOO          SYS$$         2017-03-06_11:22:10 2017-10-16_11:22:33

            2 rows selected.

            IF NO ROWS ARE RETURNED, THEN FOO!

            * Foo objects on BAR

            no rows selected

            """,
        )

        self.assert_regex_match(
            regexes.TABLE.format(header='OWNER +SEGMENT_TYPE +SEGMENT_NAME +MIN_CREATED +MIN_LAST_DLL_TIME'),
            content,
            {
                'header': content.splitlines()[2],
                'format': content.splitlines()[3],
                'body': '\n'.join(content.splitlines()[4:6]),
            },
        )

    def test_wrapped_table_regex(self):
        content = dedent(
            """\
            OWNER                ORIGINAL_NAME
            -------------------- --------------------------------------------------------------------------------------------------------------------------------
            OBJECT_NAME                                                                                                                      TYPE                      CREATETIME          DROPTIME
            -------------------------------------------------------------------------------------------------------------------------------- ------------------------- ------------------- -------------------
            PARTITION_NAME       SPACE CAN
            --------------- ---------- ---
            OWNER                FOO
            FOO123                                                                                                                           Table Foo                 2018-09-26:13:59:26 2018-10-03:14:00:47
                                     0 NO

            BAR456               BAR
            FOO123456                                                                                                                        Table Bar                 2016-01-21:12:51:26 2017-10-04:21:00:47
                                     0 NO


            8 rows selected.



            """,
        )

        self.assert_regex_match(
            regexes.WRAPPED_TABLE.format(
                header=r'[ \n-]+'.join(
                    [
                        'OWNER',
                        'ORIGINAL_NAME',
                        'OBJECT_NAME',
                        'TYPE',
                        'CREATETIME',
                        'DROPTIME',
                        'PARTITION_NAME',
                        'SPACE',
                        'CAN',
                        '',
                    ],
                ),
            ),
            content,
            {
                'header': '\n'.join(content.splitlines()[:6]),
                'body': '\n'.join(content.splitlines()[6:13]),
            },
        )

    def test_parameter_regex(self):
        content = dedent(
            """\
            ORACLE FOO INSTALLED: FALSE

            OWNER                SEGMENT_TYPE       SEGMENT_NAME  MIN_CREATED         MIN_LAST_DLL_TIME
            -------------------- ------------------ ------------- ------------------- -------------------
            SYS                  INDEX FOO          FOO1234567890 2017-03-06_11:22:33 2017-11-16_11:22:33
            SYSTEM               INDEX FOO          SYS$$         2017-03-06_11:22:10 2017-10-16_11:22:33

            2 rows selected.

            IF NO ROWS ARE RETURNED, THEN FOO!

            * Foo objects on BAR

            no rows selected

            """,
        )

        self.assert_regex_match(
            regexes.PARAMETER.format(parameter='FOO'),
            content,
            {
                'parameter': 'FOO',
                'value': 'FALSE',
            },
        )

    def test_username_regex(self):
        content = dedent(
            """\
            CHECKING TO SEE IF DATABASE VAULT SCHEMAS ARE CREATED...

            Database Vault schema FOO does not exist

            Database Vault schema BAR exists
            """,
        )

        self.assert_regex_match(
            regexes.USERNAME.format(username='FOO'),
            content,
            {
                'username': 'FOO',
                'exists_or_not': 'does not exist',
            },
        )

        self.assert_regex_match(
            regexes.USERNAME.format(username='BAR'),
            content,
            {
                'username': 'BAR',
                'exists_or_not': 'exists',
            },
        )

    def test_grepme_regex(self):
        content = dedent(
            """\
            *****************************************************
            *****************************************************




            GREPME>>,foo,bar,baz,
            GREPME>>,bar,baz,foo,

            Anything here is also part of it
            """,
        )

        self.assert_regex_match(
            regexes.GREPME_SECTION,
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[4:]),
            },
        )

    def test_grepme_subsection_regex(self):
        content = dedent(
            """\
            *****************************************************

            GREPME>>,bar,foo,baz,
            GREPME>>,bar,baz,foo,

            GREPME>>,green,blue,red,
            GREPME>>,green,blue,purple,

            Anything here is also part of it
            """,
        )

        self.assert_regex_match(
            regexes.GREPME_SUBSECTION.format(section='bar'),
            content,
            {
                'content': f'\n\n{"\n".join(content.splitlines()[2:4])}',
                'body': '\n'.join(content.splitlines()[2:4]),
            },
        )

    def test_grepme_subsection_regex_0_count(self):
        content = dedent(
            """\
            *****************************************************

            GREPME>>,bar,0,count,

            GREPME>>,green,blue,red,
            GREPME>>,green,blue,purple,

            Anything here is also part of it
            """,
        )

        self.assert_regex_does_not_match(
            regexes.GREPME_SUBSECTION.format(section='bar'),
            content,
        )

    def test_grepme_sub_subsection_regex(self):
        content = dedent(
            """\
            GREPME>>,bar,foo,baz,
            GREPME>>,bar,bashir,foo,
            GREPME>>,bar,zimmerman,foo,
            """,
        )

        self.assert_regex_match(
            regexes.GREPME_SUB_SUBSECTION.format(section='bashir'),
            content,
            {
                'content': '\n'.join(content.splitlines()[1:2]),
                'body': '\n'.join(content.splitlines()[1:2]),
            },
        )

    def test_owb_repository_regex(self):
        pass

    def test_advanced_compression_regex(self):
        pass

    def test_dba_fus_regex(self):
        content = dedent(
            """\
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,V$OPTION,NULL,86,count,"Advanced Index Compression","TRUE",
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,V$OPTION,NULL,86,count,"In-Memory Aggregation","TRUE",

            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS~HEADER,10g~HEADER,223,count,NAME,VERSION,DETECTED_USAGES,TOTAL_SAMPLES,CURRENTLY_USED,FIRST_USAGE_DATE,LAST_USAGE_DATE,LAST_SAMPLE_DATE,SAMPLE_INTERVAL,DBID,

            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,10g,223,count,"Oracle Utility Datapump (Export)","12.2.0.1.0","0","37","FALSE","","","2021-03-06_03:21:37","604800",3229765761,
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,10g,223,count,"Oracle Utility Datapump (Import)","12.2.0.1.0","1","37","FALSE","2020-06-24_14:23:08","2020-06-24_14:23:08","2021-03-06_03:21:37","604800",3229765761,
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,10g,223,count,"Character Set","12.2.0.1.0","37","37","TRUE","2020-06-24_14:23:08","2021-03-06_03:21:37","2021-03-06_03:21:37","604800",3229765761,
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,10g,223,count,"Transparent Data Encryption","12.2.0.1.0","36","37","TRUE","2020-07-02_03:14:27","2021-03-06_03:21:37","2021-03-06_03:21:37","604800",3229765761,

            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS~HEADER,FEATURE_INFO~HEADER,30,count,FEATURE_INFO,NAME,VERSION,

            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,FEATURE_INFO,30,count,"AL32UTF8","Character Set","12.2.0.1.0",
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,FEATURE_INFO,30,count,"Encryption TABLESPACE Count = 0,Encryption COLUMN Count = 1","Transparent Data Encryption","12.2.0.1.0",
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,FEATURE_INFO,30,count,"Oracle Utility Datapump (Import) invoked: 2 times, parallel used: 2 times, full transportable used: 0 times","Oracle Utility Datapump (Import)","12.2.0.1.0",

            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_REGISTRY~HEADER,>=9i_r2~HEADER,9,count,COMP_NAME,VERSION,STATUS,MODIFIED,SCHEMA,

            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_REGISTRY,>=9i_r2,9,count,"Oracle Database Catalog Views",12.2.0.1.0,VALID,25-JUN-2020 08:59:50,SYS,
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_REGISTRY,>=9i_r2,9,count,"Oracle Database Packages and Types",12.2.0.1.0,VALID,25-JUN-2020 08:59:50,SYS,

            """,
        )

        self.assert_regex_match(
            regexes.DBA_FUS,
            content,
            {
                'DBA_FEATURE_HEADER': content.splitlines(keepends=True)[3],
                'DBA_FEATURE_BODY': ''.join(content.splitlines(keepends=True)[5:9]),
                'FEATURE_INFO_HEADER': content.splitlines(keepends=True)[10],
                'FEATURE_INFO_BODY': ''.join(content.splitlines(keepends=True)[12:15]),
            },
        )

    def test_dba_fus_regex_with_elapsed(self):
        content = dedent(
            """\
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,V$OPTION,NULL,86,count,"Advanced Index Compression","TRUE",
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,V$OPTION,NULL,86,count,"In-Memory Aggregation","TRUE",
            Elapsed: 00:00:00.07
            Elapsed: 00:00:00.01


            Elapsed: 00:00:00.00

            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS~HEADER,10g~HEADER,223,count,NAME,VERSION,DETECTED_USAGES,TOTAL_SAMPLES,CURRENTLY_USED,FIRST_USAGE_DATE,LAST_USAGE_DATE,LAST_SAMPLE_DATE,SAMPLE_INTERVAL,DBID,
            Elapsed: 00:00:00.00

            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,10g,223,count,"Oracle Utility Datapump (Export)","12.2.0.1.0","0","37","FALSE","","","2021-03-06_03:21:37","604800",3229765761,
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,10g,223,count,"Oracle Utility Datapump (Import)","12.2.0.1.0","1","37","FALSE","2020-06-24_14:23:08","2020-06-24_14:23:08","2021-03-06_03:21:37","604800",3229765761,
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,10g,223,count,"Character Set","12.2.0.1.0","37","37","TRUE","2020-06-24_14:23:08","2021-03-06_03:21:37","2021-03-06_03:21:37","604800",3229765761,
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,10g,223,count,"Transparent Data Encryption","12.2.0.1.0","36","37","TRUE","2020-07-02_03:14:27","2021-03-06_03:21:37","2021-03-06_03:21:37","604800",3229765761,
            Elapsed: 00:00:00.37
            Elapsed: 00:00:00.00


            Elapsed: 00:00:00.01

            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS~HEADER,FEATURE_INFO~HEADER,30,count,FEATURE_INFO,NAME,VERSION,
            Elapsed: 00:00:00.00

            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,FEATURE_INFO,30,count,"AL32UTF8","Character Set","12.2.0.1.0",
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,FEATURE_INFO,30,count,"Encryption TABLESPACE Count = 0,Encryption COLUMN Count = 1","Transparent Data Encryption","12.2.0.1.0",
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_FEATURE_USAGE_STATISTICS,FEATURE_INFO,30,count,"Oracle Utility Datapump (Import) invoked: 2 times, parallel used: 2 times, full transportable used: 0 times","Oracle Utility Datapump (Import)","12.2.0.1.0",
            Elapsed: 00:00:00.06
            Elapsed: 00:00:00.00


            Elapsed: 00:00:00.01

            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_REGISTRY~HEADER,>=9i_r2~HEADER,9,count,COMP_NAME,VERSION,STATUS,MODIFIED,SCHEMA,
            Elapsed: 00:00:00.00

            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_REGISTRY,>=9i_r2,9,count,"Oracle Database Catalog Views",12.2.0.1.0,VALID,25-JUN-2020 08:59:50,SYS,
            GREPME>>,machineABC,instancexyz,2021-03-09_17:21:37,machineABC,INSTANCEXYZ,DBA_REGISTRY,>=9i_r2,9,count,"Oracle Database Packages and Types",12.2.0.1.0,VALID,25-JUN-2020 08:59:50,SYS,

            """,
        )

        self.assert_regex_match(
            regexes.DBA_FUS,
            content,
            {
                'DBA_FEATURE_HEADER': content.splitlines(keepends=True)[8],
                'DBA_FEATURE_BODY': ''.join(content.splitlines(keepends=True)[11:15]),
                'FEATURE_INFO_HEADER': content.splitlines(keepends=True)[21],
                'FEATURE_INFO_BODY': ''.join(content.splitlines(keepends=True)[24:27]),
            },
        )
