# %%
from textwrap import dedent

import regex as re

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.review_lite.summary import regexes

from tests.test_raw_data_loading.utils import RegexTestMixin


class RegexesTest(RegexTestMixin, ZaeTestCase):
    def test_user_regex(self):
        # Note: The string occurs multiple times in the source files,
        # not a problem if they are always equal
        content = dedent(
            """\
            HOST_NAME: foo
            INSTANCE_NAME: bar
            USER is "BAZ"

            FOO SETTINGS
            ==========================================================
            USER is "BAZ"
            """,
        )

        self.assert_regex_match(
            regexes.USER,
            content,
            {
                'user': 'BAZ',
            },
        )

    def test_script_regex(self):
        content = dedent(
            """\
            OUTPUT PATH AND FILENAME PATTERN IS is foo/bar_*.csv

            Bar script 10.10 output file created at 2010-10-10_10:10:10


            BAR COUNT
            ==========================================================
            """,
        )

        self.assert_regex_match(
            regexes.SCRIPT,
            content,
            {
                'script': 'Bar script 10.10',
                'date': '2010-10-10_10:10:10',
            },
        )

    def test_db_instance_regex(self):
        content = dedent(
            """\
            HOST_NAME: foo
            INSTANCE_NAME(~PDB_NAME): bar~baz
            USER is "BAZ"

            FOO SETTINGS
            ==========================================================
            USER is "BAZ"
            """,
        )

        self.assert_regex_match(
            regexes.DB_INSTANCE,
            content,
            {
                'host_parameter': 'HOST_NAME',
                'host_name': 'foo',
                'instance_parameter': 'INSTANCE_NAME(~PDB_NAME)',
                'instance_name': 'bar',
                'contained_database_name': 'baz',
            },
        )

    def test_cpu_count_regex(self):
        content = dedent(
            """\
            DB CPU COUNT
            ==========================================================

            DATABASE CPU COUNT: 11 (ISDEFAULT)
            """,
        )

        self.assert_regex_match(
            regexes.CPU_COUNT.format(parameter='DATABASE CPU COUNT'),
            content,
            {
                'parameter': 'DATABASE CPU COUNT',
                'value': '11',
            },
        )

    def test_section_regex(self):
        content = dedent(
            """\
            V$VERSION
            ==========================================================

            FOO
            --------------------------------------------------------------------------------
            Bar 123 Enterprise 1.2.3 - 64bit Production

            1 row selected.


            V$DATABASE
            ==========================================================
            """,
        )

        self.assert_regex_match(
            regexes.SECTION.format(section=re.escape('V$VERSION')),
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[3:10]),
            },
        )

    def test_section_rows_selected_regex(self):
        content = dedent(
            """\
            V$DATABASE
            ==========================================================

                DBID NAME      CREATED             RESETLOGS_CHANGE# RESETLOGS_TIME      PRIOR_RESETLOGS_CHANGE# PRIOR_RESETLOGS_TIM LOG_MODE     CHECKPOINT_CHANGE# ARCHIVE_CHANGE# CONTROL CONTROLFILE_CREATED CONTROLFILE_SEQUENCE# CONTROLFILE_CHANGE# CONTROLFILE_TIME    OPEN_RESETL VERSION_TIME        OPEN_MODE            PROTECTION_MODE      PROTECTION_LEVEL     REMOTE_A ACTIVATION# SWITCHOVER# DATABASE_ROLE    ARCHIVELOG_CHANGE# ARCHIVEL SWITCHOVER_STATUS    DATAGUAR GUARD_S SUPPLEME SUP SUP FORCE_LOGGING                           PLATFORM_ID PLATFORM_NAME                                                                                         RECOVERY_TARGET_INCARNATION# LAST_OPEN_INCARNATION# CURRENT_SCN FLASHBACK_ON       SUP SUP DB_UNIQUE_NAME                 STANDBY_BECAME_PRIMARY_SCN FS_FAILOVER_MODE    FS_FAILOVER_STATUS     FS_FAILOVER_CURRENT_TARGET     FS_FAILOVER_THRESHOLD FS_FAIL FS_FAILOVER_OBSERVER_HOST      CON PRIMARY_DB_UNIQUE_NAME         SUP MIN_REQUIRED_CAPTURE_CHANGE# CDB
            ---------- --------- ------------------- ----------------- ------------------- ----------------------- ------------------- ------------ ------------------ --------------- ------- ------------------- --------------------- ------------------- ------------------- ----------- ------------------- -------------------- -------------------- -------------------- -------- ----------- ----------- ---------------- ------------------ -------- -------------------- -------- ------- -------- --- --- --------------------------------------- ----------- ----------------------------------------------------------------------------------------------------- ---------------------------- ---------------------- ----------- ------------------ --- --- ------------------------------ -------------------------- ------------------- ---------------------- ------------------------------ --------------------- ------- ------------------------------ --- ------------------------------ --- ---------------------------- ---
                CON_ID PENDING_ROLE_CHANGE_TASKS                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          CON_DBID FOR SUP
            ---------- -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- ---------- --- ---
            3020232991 ALMACDB   2020-12-16_16:49:35           1920977 2020-12-16_16:49:38                       1 2019-04-17_00:55:59 ARCHIVELOG           6.5016E+10      6.5016E+10 CURRENT 2020-12-16_16:49:35               2688093          6.5016E+10 2022-05-10_13:03:41 NOT ALLOWED 2020-12-16_16:49:35 READ WRITE           MAXIMUM PERFORMANCE  MAXIMUM PERFORMANCE  ENABLED   3020258334  3020258334 PRIMARY                  6.5016E+10 DISABLED NOT ALLOWED          DISABLED NONE    NO       NO  NO  NO                                               13 Linux x86 64-bit                                                                                                                 2                      2  6.5016E+10 NO                 NO  NO  ALMACDB                                                 0 DISABLED            DISABLED                                                                  0                                        NO                                 NO                               YES
                    0 NOT APPLICABLE                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   2642061800 NO  NO


            1 row selected.


            GV$INSTANCE
            """,
        )

        self.assert_regex_match(
            regexes.SECTION_ROWS_SELECTED.format(section=re.escape('V$DATABASE'), next_header=re.escape('GV$INSTANCE')),
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[1:-3])[:-1],
            },
        )

    def test_error_regex(self):
        content = dedent(
            """\
            DBA_PDBS
            ==========================================================
            select * from DBA_PDBS
                        *
            ERROR at line 1:
            ORA-00942: table or view does not exist



            SYS_CONTEXT INFO ABOUT CDB AND PDB
            """,
        )

        self.assert_regex_match(
            regexes.ERROR,
            content,
            {},
        )

    def test_configuration_regex(self):
        content = dedent(
            """\
            STAND BY SERVER CONFIGURATION
            ==========================================================

            FOO_COMPONENT                                                                                    VALUE
            ------------------------------------------------------------------------------------------------ ------------------------------------
            Bla foobar baz


            DATABASE_ROLE    OPEN_MODE                  DBID
            ---------------- -------------------- ----------
            PRIMARY          READ WRITE           0123456789



            USERS CREATED AND CREATION DATE
            ==========================================================
            """,
        )

        self.assert_regex_match(
            regexes.CONFIGURATION.format(section='STAND BY SERVER CONFIGURATION'),
            content,
            {
                'content': ''.join(content.splitlines(keepends=True)[3:-2]),
            },
        )

    def test_table_regex(self):
        content = dedent(
            """\
            USERS CREATED AND CREATION DATE
            ==========================================================

            USERNAME                       CREATED
            ------------------------------ -------------------
            SYS                            2017-01-11_01:11:11

            1 row selected.
            """,
        )

        self.assert_regex_match(
            regexes.TABLE.format(header='USERNAME +CREATED'),
            content,
            {
                'header': content.splitlines()[3],
                'format': content.splitlines()[4],
                'body': content.splitlines()[5],
            },
        )

    def test_table_no_count_regex(self):
        content = dedent(
            """\
            STAND BY SERVER CONFIGURATION
            ==========================================================

            DATABASE_ROLE    OPEN_MODE                  DBID
            ---------------- -------------------- ----------
            PRIMARY          READ WRITE           0123456789

            DATABASE_ROLE    OPEN_MODE                  DBID DB_UNIQUE_NAME                 PRIMARY_DB_UNIQUE_NAME         DATAGUAR
            ---------------- -------------------- ---------- ------------------------------ ------------------------------ --------
            PRIMARY          READ WRITE           0123456789 BAR                                                           DISABLED

            """,
        )

        self.assert_regex_match(
            regexes.TABLE_NO_COUNT.format(header='DATABASE_ROLE +OPEN_MODE +DBID'),
            content,
            {
                'header': content.splitlines()[3],
                'format': content.splitlines()[4],
                'body': content.splitlines()[5],
            },
        )

    def test_table_rows_selected(self):
        content = dedent(
            """\
            GV$INSTANCE
            ==========================================================

               INST_ID INSTANCE_NUMBER INSTANCE_NAME                                    HOST_NAME                      VERSION                                             VERSION_LEGACY                                      VERSION_FULL                                        STARTUP_TIME        STATUS                               PARALLEL     THREAD# ARCHIVER              LOG_SWITCH_WAIT                               LOGINS                         SHUTDOWN_ DATABASE_STATUS                                     INSTANCE_ROLE                                          ACTIVE_STATE                BLOCKED       CON_ID INSTANCE_MODE                     EDITION               FAMILY                                                                                                                                                                                                                                           DATABASE_TYPE
            ---------- --------------- ------------------------------------------------ ------------------------------ --------------------------------------------------- --------------------------------------------------- --------------------------------------------------- ------------------- ------------------------------------ --------- ---------- --------------------- --------------------------------------------- ------------------------------ --------- --------------------------------------------------- ------------------------------------------------------ --------------------------- --------- ---------- --------------------------------- --------------------- ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ ---------------------------------------------
                     1               1 bones                                            julian.jules.bashir.nl         19.0.0.0.0                                          19.0.0.0.0                                          19.3.0.0.0                                          1968-08-20_12:00:00 OPEN                                 NO                 1 RUNNING                                                             ALLOWED                        NO        ACTIVE                                              PRIMARY_INSTANCE                                       NORMAL                      YES       ########## REGULAR                           EE                                                                                                                                                                                                                                                                     SINGLE

            1 row selected.
            """,
        ).rstrip()

        self.assert_regex_match(
            regexes.TABLE_ROWS_SELECTED.format(
                header=' +'.join(
                    [
                        'INST_ID',
                        'INSTANCE_NUMBER',
                        'INSTANCE_NAME',
                        'HOST_NAME',
                        'VERSION',
                        'VERSION_LEGACY',
                        'VERSION_FULL',
                        'STARTUP_TIME',
                        'STATUS',
                        'PAR(ALLEL)?',
                        'THREAD#',
                        'ARCHIVE(R)?',
                        'LOG_SWITCH_WAIT',
                        'LOGINS',
                        'SHU(TDOWN_(PEN)?)?',
                        'DATABASE_STATUS',
                        'INSTANCE_ROLE',
                        'ACTIVE_ST(ATE)?',
                        'BLO(CKED)?',
                        'CON_ID',
                        'INSTANCE_MO(DE)?',
                        'EDITION',
                        'FAMILY',
                        'DATABASE_TYPE',
                    ],
                ),
            ),
            content,
            {
                'header': content.splitlines()[3],
                'format': content.splitlines()[4],
                'body': content.splitlines()[5],
            },
        )

    def test_wrapped_table_regex(self):
        content = dedent(
            """\
                  DBID NAME      CREATED             RESETLOGS_CHANGE# RESETLOGS_TIME      PRIOR_RESETLOGS_CHANGE# PRIOR_RESETLOGS_TIM LOG_MODE     CHECKPOINT_CHANGE# ARCHIVE_CHANGE# CONTROL CONTROLFILE_CREATED CONTROLFILE_SEQUENCE# CONTROLFILE_CHANGE# CONTROLFILE_TIME    OPEN_RESETL VERSION_TIME        OPEN_MODE            PROTECTION_MODE      PROTECTION_LEVEL     REMOTE_A ACTIVATION# SWITCHOVER# DATABASE_ROLE    ARCHIVELOG_CHANGE# ARCHIVEL SWITCHOVER_STATUS    DATAGUAR GUARD_S SUPPLEME SUP SUP FORCE_LOGGING                           PLATFORM_ID PLATFORM_NAME                                                                                         RECOVERY_TARGET_INCARNATION# LAST_OPEN_INCARNATION# CURRENT_SCN FLASHBACK_ON       SUP SUP DB_UNIQUE_NAME                 STANDBY_BECAME_PRIMARY_SCN FS_FAILOVER_STATUS     FS_FAILOVER_CURRENT_TARGET     FS_FAILOVER_THRESHOLD FS_FAIL FS_FAILOVER_OBSERVER_HOST      CON PRIMARY_DB_UNIQUE_NAME         SUP MIN_REQUIRED_CAPTURE_CHANGE# CDB     CON_ID
            ---------- --------- ------------------- ----------------- ------------------- ----------------------- ------------------- ------------ ------------------ --------------- ------- ------------------- --------------------- ------------------- ------------------- ----------- ------------------- -------------------- -------------------- -------------------- -------- ----------- ----------- ---------------- ------------------ -------- -------------------- -------- ------- -------- --- --- --------------------------------------- ----------- ----------------------------------------------------------------------------------------------------- ---------------------------- ---------------------- ----------- ------------------ --- --- ------------------------------ -------------------------- ---------------------- ------------------------------ --------------------- ------- ------------------------------ --- ------------------------------ --- ---------------------------- --- ----------
            PENDING_ROLE_CHANGE_TASKS                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          CON_DBID FOR
            -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- ---------- ---
            0123456789 FOOBAR    2016-07-17_06:03:00           1234567 2016-07-17_06:03:02                       1 2016-01-26_13:52:29 NOARCHIVELOG           12345678        12345678 CURRENT 2016-07-17_06:03:00                123456            12345678 2017-06-04_14:49:31 NOT ALLOWED 2016-07-17_06:03:00 READ WRITE           MAXIMUM PERFORMANCE  UNPROTECTED          ENABLED   1234567890  1234567890 PRIMARY                           0 DISABLED NOT ALLOWED          DISABLED NONE    NO       NO  NO  NO                                               13 Linux x86 64-bit                                                                                                                 2                      2    45621203 NO                 NO  NO  TBLCO12                                                 0 DISABLED                                                                  0                                        NO                                 NO                               NO           0
            NOT APPLICABLE                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   0123456789 NO


            1 row selected.
            """,
        ).rstrip()

        self.assert_regex_match(
            regexes.WRAPPED_TABLE.format(
                header=r'[ \n-]+'.join(
                    [
                        'DBID',
                        'NAME',
                        'CREATED',
                        'RESETLOGS_CHANGE#',
                        'RESETLOGS_TIME',
                        'PRIOR_RESETLOGS_CHANGE#',
                        'PRIOR_RESETLOGS_TIM',
                        'LOG_MODE',
                        'CHECKPOINT_CHANGE#',
                        'ARCHIVE_CHANGE#',
                        'CONTROL',
                        'CONTROLFILE_CREATED',
                        'CONTROLFILE_SEQUENCE#',
                        'CONTROLFILE_CHANGE#',
                        'CONTROLFILE_TIME',
                        'OPEN_RESETL',
                        'VERSION_TIME',
                        'OPEN_MODE',
                        'PROTECTION_MODE',
                        'PROTECTION_LEVEL',
                        'REMOTE_A',
                        'ACTIVATION#',
                        'SWITCHOVER#',
                        'DATABASE_ROLE',
                        'ARCHIVELOG_CHANGE#',
                        'ARCHIVEL',
                        'SWITCHOVER_STATUS',
                        'DATAGUAR GUARD_S',
                        'SUPPLEME',
                        'SUP',
                        'SUP',
                        'FORCE_LOGGING',
                        'PLATFORM_ID',
                        'PLATFORM_NAME',
                        'RECOVERY_TARGET_INCARNATION#',
                        'LAST_OPEN_INCARNATION#',
                        'CURRENT_SCN',
                        'FLASHBACK_ON',
                        'SUP',
                        'SUP',
                        'DB_UNIQUE_NAME',
                        'STANDBY_BECAME_PRIMARY_SCN',
                        'FS_FAILOVER_STATUS',
                        'FS_FAILOVER_CURRENT_TARGET',
                        'FS_FAILOVER_THRESHOLD',
                        'FS_FAIL',
                        'FS_FAILOVER_OBSERVER_HOST',
                        'CON',
                        'PRIMARY_DB_UNIQUE_NAME',
                        'SUP',
                        'MIN_REQUIRED_CAPTURE_CHANGE#',
                        'CDB',
                        'CON_ID',
                        'PENDING_ROLE_CHANGE_TASKS',
                        'CON_DBID',
                        'FOR',
                        '',
                    ],
                ),
            ),
            content,
            {
                'header': '\n'.join(content.splitlines()[:4]),
                'body': '\n'.join(content.splitlines()[4:8]),
            },
        )

    def test_nonwrapped_regex(self):
        content = dedent(
            """\
            GV$INSTANCE
            ==========================================================

               INST_ID INSTANCE_NUMBER INSTANCE_NAME                                    HOST_NAME                      VERSION                                             VERSION_LEGACY                                      VERSION_FULL                                        STARTUP_TIME        STATUS                               PARALLEL     THREAD# ARCHIVER              LOG_SWITCH_WAIT                               LOGINS                         SHUTDOWN_ DATABASE_STATUS                                     INSTANCE_ROLE                                          ACTIVE_STATE                BLOCKED       CON_ID INSTANCE_MODE                     EDITION               FAMILY                                                                                                                                                                                                                                           DATABASE_TYPE
            ---------- --------------- ------------------------------------------------ ------------------------------ --------------------------------------------------- --------------------------------------------------- --------------------------------------------------- ------------------- ------------------------------------ --------- ---------- --------------------- --------------------------------------------- ------------------------------ --------- --------------------------------------------------- ------------------------------------------------------ --------------------------- --------- ---------- --------------------------------- --------------------- ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ ---------------------------------------------
                     1               1 bones                                            julian.jules.bashir.nl         19.0.0.0.0                                          19.0.0.0.0                                          19.3.0.0.0                                          1968-08-20_12:00:00 OPEN                                 NO                 1 RUNNING                                                             ALLOWED                        NO        ACTIVE                                              PRIMARY_INSTANCE                                       NORMAL                      YES       ########## REGULAR                           EE                                                                                                                                                                                                                                                                     SINGLE

            1 row selected.
            """,
        ).rstrip()

        self.assert_regex_match(
            regexes.NONWRAPPED,
            content,
            {
                'content': '\n'.join(content.splitlines()[3:-1]) + '\n',
            },
        )

    def test_nonwrapped_rows_selected_regex(self):
        content = dedent(
            """\
            GV$INSTANCE
            ==========================================================

               INST_ID INSTANCE_NUMBER INSTANCE_NAME                                    HOST_NAME                      VERSION                                             VERSION_LEGACY                                      VERSION_FULL                                        STARTUP_TIME        STATUS                               PARALLEL     THREAD# ARCHIVER              LOG_SWITCH_WAIT                               LOGINS                         SHUTDOWN_ DATABASE_STATUS                                     INSTANCE_ROLE                                          ACTIVE_STATE                BLOCKED       CON_ID INSTANCE_MODE                     EDITION               FAMILY                                                                                                                                                                                                                                           DATABASE_TYPE
            ---------- --------------- ------------------------------------------------ ------------------------------ --------------------------------------------------- --------------------------------------------------- --------------------------------------------------- ------------------- ------------------------------------ --------- ---------- --------------------- --------------------------------------------- ------------------------------ --------- --------------------------------------------------- ------------------------------------------------------ --------------------------- --------- ---------- --------------------------------- --------------------- ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ ---------------------------------------------
                     1               1 bones                                            julian.jules.bashir.nl         19.0.0.0.0                                          19.0.0.0.0                                          19.3.0.0.0                                          1968-08-20_12:00:00 OPEN                                 NO                 1 RUNNING                                                             ALLOWED                        NO        ACTIVE                                              PRIMARY_INSTANCE                                       NORMAL                      YES       ########## REGULAR                           EE                                                                                                                                                                                                                                                                     SINGLE

            1 row selected.
            """,
        ).rstrip()

        self.assert_regex_match(
            regexes.NONWRAPPED_ROWS_SELECTED,
            content,
            {
                'content': '\n'.join(content.splitlines()[3:])[:-1],
            },
        )

    def test_piped_table_regex(self):
        content = dedent(
            """\
            V$VERSION
            ==========================================================

            BANNER                                                      |    CON_ID
            ------------------------------------------------------------|----------
            Oracle 12c Enterprise Edition Release 12.2.0.1.0 - 64bit    |         0
            Oracle 11c Noob Edition 12.2.0.1.0 - 8bit                       |         0

            2 rows selected.
            """,
        )

        self.assert_regex_match(
            regexes.PIPED_TABLE.format(header=r'BANNER +\| +CON_ID'),
            content,
            {
                'header': content.splitlines()[3],
                'format': content.splitlines()[4],
                'body': '\n'.join(content.splitlines()[5:7]),
            },
        )
