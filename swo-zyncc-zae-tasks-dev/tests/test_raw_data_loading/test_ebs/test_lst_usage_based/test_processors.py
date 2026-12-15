from textwrap import dedent
from unittest import mock

from zae_data_models import ebs, oracle_db, relations

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.test.factories import files_factories
from taskrunner.test.utils import ArangoZaeTestCase

from raw_data_loading import exceptions
from raw_data_loading.ebs.lst_usage_based import processors, regexes


class ProcessorsTest(ArangoZaeTestCase):
    def test_handle_oracle_query_error(self):
        evidence_file = files_factories.EvidenceFileFactory()

        mock_processor = mock.Mock()

        with self.subTest('Insufficient privilege error'):
            insufficient_privilege_error_match = {
                'body': dedent(
                    """\
                    AND    hr_person_type_usage_info.getsystempersontype (person_type_id) LIKE '%APL%'
                        *
                    ERROR at line 4:
                    ORA-06598: insufficient INHERIT PRIVILEGES privilege
                    ORA-06512: at "APPS.HR_PERSON_TYPE_USAGE_INFO", line 1
                    """,
                ),
            }
            with self.assertRaisesRegex(
                exceptions.SubsectionsValidationError,
                r'.+insufficient privilege error.+',
            ):
                processors.handle_oracle_query_error(
                    mock_processor,
                    insufficient_privilege_error_match,
                    evidence_file,
                )
                self.assertFalse(mock_processor.called)

        with self.subTest('Unencountered error'):
            unencountered_error_match = {
                'body': dedent(
                    """\
                    ERROR at line -1:
                    ABC-123: an error not likely to be encountered
                    """,
                ),
            }
            with self.assertRaisesRegex(
                exceptions.SubsectionsValidationError,
                r'.+new error.+handle_oracle_query_error.+',
            ):
                processors.handle_oracle_query_error(
                    mock_processor,
                    unencountered_error_match,
                    evidence_file,
                )
                self.assertFalse(mock_processor.called)

        with self.subTest('No error detected'):
            no_error_match = {'body': 'bashir,crusher'}
            processors.handle_oracle_query_error(
                mock_processor,
                no_error_match,
                evidence_file,
            )
            self.assertTrue(mock_processor.called)
            mock_processor.assert_called_once_with(
                no_error_match,
                evidence_file,
            )

    def test_raise_error_if_unknown_output(self):
        evidence_file = files_factories.EvidenceFileFactory()

        with self.subTest('Body is empty'):
            match = {'body': ''}
            processors.raise_error_if_unknown_output(match, evidence_file)

        with self.subTest('Body is None'):
            match = {'body': None}
            with self.assertRaises(TypeError):
                processors.raise_error_if_unknown_output(match, evidence_file)

        with self.subTest('Body is not empty'):
            match = {'body': 'bashir'}
            with self.assertRaisesRegex(
                exceptions.UnknownOutputError,
                r'Please implement a processor for this data',
            ):
                processors.raise_error_if_unknown_output(match, evidence_file)

    def test_process_single_value(self):
        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        match_with_value = {'body': '\n bashir \n'}
        match_with_only_whitespace = {'body': '\n \n \n'}

        with self.subTest('Value without strip'):
            processors.process_single_value(
                match_with_value,
                evidence_file,
                ebs.EbsCollectionScriptInfo,
                'version',
            )
            self.db.get(ebs.EbsCollectionScriptInfo, version='\n bashir \n')

        with self.subTest('Value with strip'):
            processors.process_single_value(
                match_with_value,
                evidence_file,
                ebs.EbsCollectionScriptInfo,
                'version',
                strip_value=True,
            )
            self.db.get(ebs.EbsCollectionScriptInfo, version='bashir')

        with self.subTest('Value with only whitespace will not be created'):
            processors.process_single_value(
                match_with_only_whitespace,
                evidence_file,
                ebs.EbsCollectionScriptInfo,
                'version',
                strip_value=True,
            )
            with self.assertRaises(ObjectDoesNotExist):
                self.db.get(ebs.EbsCollectionScriptInfo, version='')

    def test_process_instance_name_and_hostname(self):
        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        typical_match = {
            'body': dedent(
                """\
                BASHIR

                crusher1234

                BASHIR                                          crusher1234
                """,
            ),
        }

        with self.subTest('Typical body'):
            processors.process_instance_name_and_hostname(typical_match, evidence_file)
            self.db.get(oracle_db.VDatabase, name='BASHIR')
            self.db.get(oracle_db.VSession, machine='crusher1234')
            self.db.get(oracle_db.VInstance, instance_name='BASHIR', host_name='crusher1234')

        match_with_only_oracle7 = {
            'body': dedent(
                """\
                PICARD

                riker1234

                ERROR at line 123:
                ABC-123: table or view does not exist
                """,
            ),
        }

        with self.subTest('Oracle7 only'):
            processors.process_instance_name_and_hostname(match_with_only_oracle7, evidence_file)
            self.db.get(oracle_db.VDatabase, name='BASHIR')
            self.db.get(oracle_db.VSession, machine='crusher1234')
            with self.assertRaises(ObjectDoesNotExist):
                self.db.get(oracle_db.VInstance, instance_name='PICARD', host_name='riker1234')

    def test_process_ebs_application_servers(self):
        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        match = {
            'body': dedent(
                """\
                NODE_NAME:BASHIR|HOST:bashir|DOMAIN:starfleet.net|WEBHOST:
                NODE_NAME:CRUSHER|HOST:crusher|DOMAIN:starfleet.net|WEBHOST:CRUSHER.starfleet.net
                NODE_NAME:|HOST:|DOMAIN:|WEBHOST:
                """,
            ),
        }

        processors.process_ebs_application_servers(match, evidence_file)

        with self.subTest('Row with some values is created'):
            self.db.get(
                ebs.FndNodes,
                node_name='BASHIR',
                host='bashir',
                domain='starfleet.net',
            )

        with self.subTest('Row with all values is created'):
            self.db.get(
                ebs.FndNodes,
                node_name='CRUSHER',
                host='crusher',
                domain='starfleet.net',
                webhost='CRUSHER.starfleet.net',
            )

        with self.subTest('Row with no values is not created'):
            with self.assertRaises(ObjectDoesNotExist):
                self.db.get(
                    ebs.FndNodes,
                    node_name=None,
                    host=None,
                    domain=None,
                    webhost=None,
                )

    def test_store_parsed_values_with_known_values(self):
        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        typical_line = 'bashir,crusher,picard,riker'
        mapping = {
            'application_id': 0,
            'application_name': 1,
            'creation_date': 2,
            'description': 3,
        }

        processors.store_parsed_values_with_known_values(
            typical_line,
            evidence_file,
            ebs.FndApplicationTl,
            mapping,
            known_values={
                'language': 'klingon',
            },
        )

        with self.subTest('Line full of values with a known value'):
            self.db.get(
                ebs.FndApplicationTl,
                application_id='bashir',
                application_name='crusher',
                creation_date='picard',
                description='riker',
                language='klingon',
            )

        line_missing_values = 'bashir,,,'

        processors.store_parsed_values_with_known_values(
            line_missing_values,
            evidence_file,
            ebs.FndApplicationTl,
            mapping,
        )

        with self.subTest('Line with missing values'):
            self.db.get(
                ebs.FndApplicationTl,
                application_id='bashir',
                application_name=None,
                creation_date=None,
                description=None,
            )

        line_no_values = ',,,'

        processors.store_parsed_values_with_known_values(
            line_no_values,
            evidence_file,
            ebs.FndApplicationTl,
            mapping,
        )

        with self.subTest('Line with no values'):
            with self.assertRaises(ObjectDoesNotExist):
                self.db.get(
                    ebs.FndApplicationTl,
                    application_id=None,
                    application_name=None,
                    creation_date=None,
                    description=None,
                )

    def test_process_comma_separated_line(self):
        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        typical_match = {'body': 'bashir,crusher,picard,riker'}
        empty_match = {'body': ''}
        mapping = {
            'application_id': 0,
            'application_name': 1,
            'creation_date': 2,
            'description': 3,
        }

        with mock.patch.object(processors, 'store_parsed_values_with_known_values') as mock_function:
            with self.subTest('Empty line'):
                processors.process_comma_separated_line(
                    empty_match,
                    evidence_file,
                    ebs.FndApplicationTl,
                    mapping,
                )
                mock_function.assert_not_called()

            with self.subTest('Line full of values with a known value'):
                processors.process_comma_separated_line(
                    typical_match,
                    evidence_file,
                    ebs.FndApplicationTl,
                    mapping,
                    known_values={
                        'language': 'klingon',
                    },
                )
                mock_function.assert_called_with(
                    typical_match['body'],
                    evidence_file,
                    ebs.FndApplicationTl,
                    mapping,
                    known_values={
                        'language': 'klingon',
                    },
                )

    def test_process_comma_separated_lines(self):
        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        full_line = 'bashir,crusher,picard,riker'
        empty_line = ',,,'
        typical_match = {'body': '\n'.join([full_line, empty_line, '', full_line])}
        empty_match = {'body': ''}
        mapping = {
            'application_id': 0,
            'application_name': 1,
            'creation_date': 2,
            'description': 3,
        }

        with mock.patch.object(processors, 'store_parsed_values_with_known_values') as mock_function:
            with self.subTest('Empty lines'):
                processors.process_comma_separated_lines(
                    empty_match,
                    evidence_file,
                    ebs.FndApplicationTl,
                    mapping,
                )
                mock_function.assert_not_called()

            with self.subTest('Lines full of values with a known value'):
                processors.process_comma_separated_lines(
                    typical_match,
                    evidence_file,
                    ebs.FndApplicationTl,
                    mapping,
                )
                self.assertEqual(mock_function.call_count, 3)

    def test_process_whitespace_separated_lines(self):
        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        typical_match = {
            'body': dedent(
                """\
                PER_ENABLE_DTW4                                                     Y
                DATETRACK:ENABLED                                                                Y
                DATETRACK:ENABLED
                N
                PER_ENABLE_DTW4
                """,
            ),
        }
        with mock.patch.object(processors.base_processors, 'save_raw_model') as mock_save_raw_model:
            processors.process_whitespace_separated_lines(
                typical_match,
                evidence_file,
                values_regex=regexes.DATETRACK_PROFILE_OPTION_CHECK,
                model=ebs.FndProfileOptionValues,
            )
            self.assertEqual(mock_save_raw_model.call_count, 3)
