# %%
from textwrap import dedent

import pandas

from zae_data_models import files, oracle_db, relations

from taskrunner.test.utils import ArangoZaeTestCase

from raw_data_loading import exceptions
from raw_data_loading.review_lite.summary import processors


class ProcessorsTest(ArangoZaeTestCase):
    def test_process_banner_full(self):
        model = oracle_db.VVersion
        mapping = {
            'BANNER_FULL': 'banner_full',
            'CON_ID': 'con_id',
        }
        evidence_set = files.EvidenceSet(path='')
        evidence_file = files.EvidenceFile(name='test_evidence.csv')
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        with self.subTest('Multi-line Banner full'):
            match = {
                'header': 'BANNER_FULL                                                                    CON_ID',
                'format': '------------------------------------------------------------------------------ ----------',
                'body': dedent(
                    """
                           Oracle Database 19c Enterprise Edition Release 19.0.0.0.0 - Production         0
                           Version 19.14.0.0.0
                    """,
                ).strip(),
            }
            processors.process_banner_full(match, evidence_file, model, mapping)

            self.db.get(
                model,
                banner_full='Oracle Database 19c Enterprise Edition Release 19.0.0.0.0 - Production Version 19.14.0.0.0',
                con_id='0',
            )

        with self.subTest('Single-line Banner full'):
            match = {
                'header': 'BANNER_FULL                                                                    CON_ID',
                'format': '------------------------------------------------------------------------------ ----------',
                'body': dedent(
                    """
                           Oracle Database 19c Enterprise Edition Release 19.0.0.0.0                      0
                    """,
                ).strip(),
            }
            processors.process_banner_full(match, evidence_file, model, mapping)

            self.db.get(
                model,
                banner_full='Oracle Database 19c Enterprise Edition Release 19.0.0.0.0',
                con_id='0',
            )

        with self.subTest('Unexpected variation'):
            match = {
                'header': 'BANNER_FULL                                                                    CON_ID',
                'format': '------------------------------------------------------------------------------ ----------',
                'body': dedent(
                    """
                           Oracle Database 19c Enterprise Edition Release 19.0.0.0.0 - Production         0
                           Version 19.14.0.0.0
                           Deep Space 9
                    """,
                ).strip(),
            }
            with self.assertRaises(exceptions.UnknownOutputError):
                processors.process_banner_full(match, evidence_file, model, mapping)

    def test_merge_wrapped_table(self):
        data = pandas.DataFrame(
            [
                ['0', 'A', 'Julian'],
                ['1', 'B', 'Beverly'],
                ['2', 'C', 'Mark'],
                ['3', 'D', 'Julian Subatoi Bashir, MD is a fictional character from the telev'],
                [None, None, 'ision series Star Trek: Deep Space Nine, portrayed by Alexander S'],
                [None, None, 'iddig'],
                ['6', 'E', 'Jean-Luc Picard is a fictional character in the Star Trek franchi'],
                [None, None, 'se, most often seen as the captain of the Federation starship USS'],
                ['8', 'F', 'Leonard'],
                ['9', 'G', 'Katherine'],
                ['10', 'H', 'The USS Enterprise arrives at planet M-113 to provide supplies an'],
                [None, None, 'd medical exams for the only known inhabitants of the planet, Pr'],
                [None, None, 'ofessor Robert Crater (Alfred Ryder) and his wife Nancy (Jeanne '],
                [None, None, 'Bal), who operate an archaeological research station there. Capt'],
                [None, None, 'ain Kirk, Chief Medical Officer Dr. Leonard McCoy, and Crewman D'],
                [None, None, 'arnell (Michael Zaslow) transport to the surface'],
            ],
            columns=['Col1', 'Col2', 'Col3'],
            dtype=str,
        )

        merged_data = pandas.DataFrame(
            [
                ['0', 'A', 'Julian'],
                ['1', 'B', 'Beverly'],
                ['2', 'C', 'Mark'],
                [
                    '3',
                    'D',
                    (
                        'Julian Subatoi Bashir, MD is a fictional character from the television series Star Trek: '
                        'Deep Space Nine, portrayed by Alexander Siddig'
                    ),
                ],
                [
                    '6',
                    'E',
                    (
                        'Jean-Luc Picard is a fictional character in the Star Trek franchise, most often seen as '
                        'the captain of the Federation starship USS'
                    ),
                ],
                ['8', 'F', 'Leonard'],
                ['9', 'G', 'Katherine'],
                [
                    '10',
                    'H',
                    (
                        'The USS Enterprise arrives at planet M-113 to provide supplies and medical exams for the '
                        'only known inhabitants of the planet, Professor Robert Crater (Alfred Ryder) and his wife '
                        'Nancy (Jeanne Bal), who operate an archaeological research station there. Captain Kirk, '
                        'Chief Medical Officer Dr. Leonard McCoy, and Crewman Darnell (Michael Zaslow) transport to '
                        'the surface'
                    ),
                ],
            ],
            columns=['Col1', 'Col2', 'Col3'],
            dtype=str,
        )

        result = processors.merge_wrapped_rows(data, 'Col2')

        self.assertEqual(
            merged_data.to_string(),
            result.to_string(),
        )

    def test_process_table(self):
        model = oracle_db.GvParameter
        mapping = {
            'INST_ID': 'inst_id',
            'NAME_': 'name',
            'VALUE_': 'value',
            'ISDEFAULT': 'isdefault',
            'DESCRIPTION': 'description',
        }
        column_names = [
            'INST_ID',
            'NAME_',
            'VALUE_',
            'ISDEFAULT',
            'DESCRIPTION',
        ]
        evidence_set = files.EvidenceSet(path='')
        evidence_file = files.EvidenceFile(name='test_evidence.csv')
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        with self.subTest('Process table without wrapping'):
            content = dedent(
                """\
                   INST_ID NAME_                                    VALUE_                                                       ISDEFAU DESCRIPTION
                ---------- ---------------------------------------- ------------------------------------------------------------ ------- -----------------------------------------------------------------
                         1 bones                                    FALSE                                                        FALSE   if TRUE be rattled
                         2 bashir                                   TRUE                                                         FALSE   if TRUE go to the med bay
                """,
            ).splitlines()

            match = {
                'header': content[0],
                'format': content[1],
                'body': '\n'.join(content[2:]),
            }
            processors.process_table(match, evidence_file, model, mapping, column_names)

            self.db.get(
                model,
                inst_id='1',
                name='bones',
                value='FALSE',
                isdefault='FALSE',
                description='if TRUE be rattled',
            )

            self.db.get(
                model,
                inst_id='2',
                name='bashir',
                value='TRUE',
                isdefault='FALSE',
                description='if TRUE go to the med bay',
            )

        with self.subTest('Process table with wrapping'):
            content = dedent(
                """\
                   INST_ID NAME_                                    VALUE_                                                       ISDEFAU DESCRIPTION
                ---------- ---------------------------------------- ------------------------------------------------------------ ------- -----------------------------------------------------------------
                         1 Deep Space 9                             FALSE                                                        FALSE   if TRUE SPAAACE
                         2 bashir                                   TRUE                                                         FALSE   Julian Subatoi Bashir, MD is a fictional character from the telev
                                                                                                                                         ision series Star Trek: Deep Space Nine, portrayed by Alexander S
                                                                                                                                         iddig

                         3 picard                                   TRUE                                                         FALSE   Jean-Luc Picard is a fictional character in the Star Trek franchi
                                                                                                                                         se, most often seen as the captain of the Federation starship USS
                                                                                                                                         Enterprise (NCC-1701-D). Played

                """,
            ).splitlines()

            match = {
                'header': content[0],
                'format': content[1],
                'body': '\n'.join(content[2:]),
            }
            processors.process_table(match, evidence_file, model, mapping, column_names, required_column='INST_ID')

            self.db.get(
                model,
                inst_id='1',
                name='Deep Space 9',
                value='FALSE',
                isdefault='FALSE',
                description='if TRUE SPAAACE',
            )

            self.db.get(
                model,
                inst_id='2',
                name='bashir',
                value='TRUE',
                isdefault='FALSE',
                description='Julian Subatoi Bashir, MD is a fictional character from the television series Star Trek: Deep Space Nine, portrayed by Alexander Siddig',
            )

            self.db.get(
                model,
                inst_id='3',
                name='picard',
                value='TRUE',
                isdefault='FALSE',
                description='Jean-Luc Picard is a fictional character in the Star Trek franchise, most often seen as the captain of the Federation starship USSEnterprise (NCC-1701-D). Played',
            )
