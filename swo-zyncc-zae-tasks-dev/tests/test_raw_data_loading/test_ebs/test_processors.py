# %%
from textwrap import dedent

from zae_data_models import ebs, oracle_db, relations

from taskrunner.test.factories import files_factories
from taskrunner.test.utils import ArangoZaeTestCase

from raw_data_loading import exceptions
from raw_data_loading.ebs import processors


class ProcessorsTest(ArangoZaeTestCase):
    def test_process_csv(self):
        fieldnames = [
            'APPLICATION_ID',
            'APPLICATION_SHORT_NAME',
            'CREATION_DATE',
            'LAST_UPDATE_DATE',
            'SYSDATE',
        ]
        mappings = [
            (
                ebs.FndApplication,
                {field: field.lower() for field in fieldnames if field != 'SYSDATE'},
            ),
            (
                oracle_db.Dual,
                {
                    'SYSDATE': 'sysdate',
                },
            ),
        ]
        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        match = {
            'header': dedent(
                """\

                CHR(35)||'^~*~^'||APPLICATION_ID||'^~*~^'||','||'^~*~^'||APPLICATION_SHORT_NAME||'^~*~^'||','||'^~*~^'||TO_CHAR(CREATION_DATE,'MM/DD/YYYYHH:MI:SSAM')||'^~*~^'||','||'^~*~^'||TO_CHAR(LAST_UPDATE_DATE,
                ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                """,
            ),
            'body': dedent(
                """\
                #^~*~^1701^~*~^,^~*~^BASHIR^~*~^,^~*~^11/11/2011 11:11:11 PM^~*~^,^~*~^10/10/2010 10:10:10 AM^~*~^,^~*~^09/09/2009 09:09^~*~^
                """,
            ),
            'count': '1',
        }

        processors.process_csv(match, evidence_file, fieldnames, mappings)

        self.db.get(
            ebs.FndApplication,
            application_id='1701',
            application_short_name='BASHIR',
            creation_date='11/11/2011 11:11:11 PM',
            last_update_date='10/10/2010 10:10:10 AM',
        )
        self.db.get(
            oracle_db.Dual,
            sysdate='09/09/2009 09:09',
        )

    def test_process_csv_with_repeated_header(self):
        fieldnames = [
            'APPLICATION_ID',
            'APPLICATION_SHORT_NAME',
            'CREATION_DATE',
            'LAST_UPDATE_DATE',
            'SYSDATE',
        ]
        mappings = [
            (
                ebs.FndApplication,
                {field: field.lower() for field in fieldnames if field != 'SYSDATE'},
            ),
            (
                oracle_db.Dual,
                {
                    'SYSDATE': 'sysdate',
                },
            ),
        ]
        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        match = {
            'header': dedent(
                """\

                CHR(35)||'^~*~^'||APPLICATION_ID||'^~*~^'||','||'^~*~^'||APPLICATION_SHORT_NAME||'^~*~^'||','||'^~*~^'||TO_CHAR(CREATION_DATE,'MM/DD/YYYYHH:MI:SSAM')||'^~*~^'||','||'^~*~^'||TO_CHAR(LAST_UPDATE_DATE,
                ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                """,
            ),
            'body': dedent(
                """\
                #^~*~^1701^~*~^,^~*~^BASHIR^~*~^,^~*~^11/11/2011 11:11:11 PM^~*~^,^~*~^10/10/2010 10:10:10 AM^~*~^,^~*~^09/09/2009 09:09^~*~^

                CHR(35)||'^~*~^'||APPLICATION_ID||'^~*~^'||','||'^~*~^'||APPLICATION_SHORT_NAME||'^~*~^'||','||'^~*~^'||TO_CHAR(CREATION_DATE,'MM/DD/YYYYHH:MI:SSAM')||'^~*~^'||','||'^~*~^'||TO_CHAR(LAST_UPDATE_DATE,
                ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                #^~*~^9^~*~^,^~*~^CRUSHER^~*~^,^~*~^11/11/2011 11:11:11 PM^~*~^,^~*~^10/10/2010 10:10:10 AM^~*~^,^~*~^01/01/2001 01:01^~*~^
                """,
            ),
            'count': '1',
        }

        processors.process_csv(match, evidence_file, fieldnames, mappings)

        self.db.get(
            ebs.FndApplication,
            application_id='1701',
            application_short_name='BASHIR',
            creation_date='11/11/2011 11:11:11 PM',
            last_update_date='10/10/2010 10:10:10 AM',
        )
        self.db.get(
            oracle_db.Dual,
            sysdate='09/09/2009 09:09',
        )

        self.db.get(
            ebs.FndApplication,
            application_id='9',
            application_short_name='CRUSHER',
            creation_date='11/11/2011 11:11:11 PM',
            last_update_date='10/10/2010 10:10:10 AM',
        )
        self.db.get(
            oracle_db.Dual,
            sysdate='01/01/2001 01:01',
        )

        self.assertEqual(2, len(self.db.all(ebs.FndApplication)))

    def test_process_csv_file_with_missing_column(self):
        fieldnames = [
            'APPLICATION_ID',
            'APPLICATION_SHORT_NAME',
            'CREATION_DATE',
            'LAST_UPDATE_DATE',
            'SYSDATE',
        ]
        mappings = [
            (
                ebs.FndApplication,
                {field: field.lower() for field in fieldnames if field != 'SYSDATE'},
            ),
            (
                oracle_db.Dual,
                {
                    'SYSDATE': 'sysdate',
                },
            ),
        ]
        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        match = {
            'header': dedent(
                """\

                CHR(35)||'^~*~^'||APPLICATION_ID||'^~*~^'||','||'^~*~^'||APPLICATION_SHORT_NAME||'^~*~^'||','||'^~*~^'||TO_CHAR(CREATION_DATE,'MM/DD/YYYYHH:MI:SSAM')||'^~*~^'||','||'^~*~^'||TO_CHAR(LAST_UPDATE_DATE,
                ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                """,
            ),
            'body': dedent(
                """\
                #^~*~^1701^~*~^,^~*~^BASHIR^~*~^,^~*~^11/11/2011 11:11:11 PM^~*~^,^~*~^10/10/2010 10:10:10 AM^~*~^

                CHR(35)||'^~*~^'||APPLICATION_ID||'^~*~^'||','||'^~*~^'||APPLICATION_SHORT_NAME||'^~*~^'||','||'^~*~^'||TO_CHAR(CREATION_DATE,'MM/DD/YYYYHH:MI:SSAM')||'^~*~^'||','||'^~*~^'||TO_CHAR(LAST_UPDATE_DATE,
                ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                #^~*~^9^~*~^,^~*~^CRUSHER^~*~^,^~*~^11/11/2011 11:11:11 PM^~*~^,^~*~^10/10/2010 10:10:10 AM^~*~^
                """,
            ),
            'count': '1',
        }

        with self.assertRaisesRegex(
            exceptions.ColumnNumberMismatchError,
            'Evidence file contains 4 columns, expected 5',
        ):
            processors.process_csv(match, evidence_file, fieldnames, mappings)

    def test_process_csv_file_with_extra_column(self):
        fieldnames = [
            'APPLICATION_ID',
            'APPLICATION_SHORT_NAME',
            'CREATION_DATE',
            'LAST_UPDATE_DATE',
            'SYSDATE',
        ]
        mappings = [
            (
                ebs.FndApplication,
                {field: field.lower() for field in fieldnames if field != 'SYSDATE'},
            ),
            (
                oracle_db.Dual,
                {
                    'SYSDATE': 'sysdate',
                },
            ),
        ]
        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        match = {
            'header': dedent(
                """\

                CHR(35)||'^~*~^'||APPLICATION_ID||'^~*~^'||','||'^~*~^'||APPLICATION_SHORT_NAME||'^~*~^'||','||'^~*~^'||TO_CHAR(CREATION_DATE,'MM/DD/YYYYHH:MI:SSAM')||'^~*~^'||','||'^~*~^'||TO_CHAR(LAST_UPDATE_DATE,
                ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                """,
            ),
            'body': dedent(
                """\
                #^~*~^1701^~*~^,^~*~^BASHIR^~*~^,^~*~^11/11/2011 11:11:11 PM^~*~^,^~*~^10/10/2010 10:10:10 AM^~*~^,^~*~^09/09/2009 09:09^~*~^,^~*~^01/01/2001 01:01^~*~^

                CHR(35)||'^~*~^'||APPLICATION_ID||'^~*~^'||','||'^~*~^'||APPLICATION_SHORT_NAME||'^~*~^'||','||'^~*~^'||TO_CHAR(CREATION_DATE,'MM/DD/YYYYHH:MI:SSAM')||'^~*~^'||','||'^~*~^'||TO_CHAR(LAST_UPDATE_DATE,
                ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
                #^~*~^9^~*~^,^~*~^CRUSHER^~*~^,^~*~^11/11/2011 11:11:11 PM^~*~^,^~*~^10/10/2010 10:10:10 AM^~*~^,^~*~^01/01/2001 01:01^~*~^,^~*~^01/01/2001 01:01^~*~^
                """,
            ),
            'count': '1',
        }

        with self.assertRaisesRegex(
            exceptions.ColumnNumberMismatchError,
            'Evidence file contains 6 columns, expected 5',
        ):
            processors.process_csv(match, evidence_file, fieldnames, mappings)
