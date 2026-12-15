# %%
import ipaddress
import uuid

from pathlib import Path
from unittest import mock

import pandas

from zae_data_models import files, relations, unix

from taskrunner.consts import settings
from taskrunner.test.factories import files_factories, unix_factories
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from ad_hoc.anonymization import utils


class AnonymizerTest(ZaeTestCase):
    def setUp(self):
        super().setUp()
        self.anonymizer = utils.Anonymizer(seed=42, salt='Bashir 1 Alpha')

    def test_init(self):
        with self.subTest('Using default seed'):
            anonymizer = utils.Anonymizer()
            self.assertEqual('HbolMJUevblAbkHClEQa', anonymizer.faker_instance.pystr())

        with self.subTest('Custom seed'):
            anonymizer = utils.Anonymizer(seed=1701)
            self.assertEqual('zyEmdViSZVtdiKkTjlOO', anonymizer.faker_instance.pystr())

        with self.subTest('Using default salt'):
            anonymizer = utils.Anonymizer()
            self.assertEqual('98d7v5', anonymizer.anonymize_with_hash('Bashir'))

        with self.subTest('Custom salt'):
            anonymizer = utils.Anonymizer(salt='bashir')
            self.assertEqual('2hdayp', anonymizer.anonymize_with_hash('Bashir'))

    def test_generate_output_folder(self):
        self.assertFalse(self.anonymizer.target_dir.is_dir())
        self.anonymizer.generate_output_folder()
        self.assertTrue(self.anonymizer.target_dir.is_dir())

    def test_anonymize_uuid(self):
        with self.subTest('Anonymize valid UUID to valid UUID'):
            value = str(uuid.uuid4())
            anonymized_value = self.anonymizer.anonymize_uuid(value)
            self.assertNotEqual(value, self.anonymizer.value_mapping[value])
            self.assertEqual(anonymized_value, self.anonymizer.value_mapping[value])
            uuid.UUID(anonymized_value)

        with self.subTest('Anonymize invalid UUID raises error'):
            with self.assertRaises(ValueError):
                self.anonymizer.anonymize_uuid('non-uuid')

    def test_anonymize_addresses(self):
        with self.subTest('Anonymize valid IPv4 to valid IPv4'):
            value = '127.0.0.1'
            anonymized_value = self.anonymizer.anonymize_addresses(value)
            self.assertNotEqual(value, self.anonymizer.value_mapping[value])
            self.assertEqual(anonymized_value, self.anonymizer.value_mapping[value])
            ipaddress.ip_address(anonymized_value)

        with self.subTest('Anonymize valid IPv6 to valid IPv6'):
            value = '2001:db8::'
            anonymized_value = self.anonymizer.anonymize_addresses(value)
            self.assertNotEqual(value, self.anonymizer.value_mapping[value])
            self.assertEqual(anonymized_value, self.anonymizer.value_mapping[value])
            ipaddress.ip_address(anonymized_value)

        with self.subTest('Anonymize invalid IP raises error'):
            with self.assertRaises(ValueError):
                self.anonymizer.anonymize_uuid('non-ip')

    def test_anonymize_multiple_values(self):
        with self.subTest('Anonymize value by hashing its parts'):
            value = 'Julian Bashir'

            anonymized_value = self.anonymizer.anonymize_multiple_values(value)
            self.assertNotEqual(value, self.anonymizer.value_mapping[value])
            self.assertEqual(anonymized_value, self.anonymizer.value_mapping[value])
            self.assertEqual(len(value), len(anonymized_value))
            self.assertEqual('g1o88x vy0pk7', anonymized_value)

            with self.subTest('Mapping for the parts are also stored'):
                self.assertEqual('g1o88x', self.anonymizer.value_mapping['Julian'])
                self.assertEqual('vy0pk7', self.anonymizer.value_mapping['Bashir'])

    def test_anonymize_structure_aware(self):
        with self.subTest('Symbols are kept at the same place'):
            value = 'bashir@defiant.test'

            anonymized_value = self.anonymizer.anonymize_structure_aware(value)
            self.assertNotEqual(value, self.anonymizer.value_mapping[value])
            self.assertEqual(anonymized_value, self.anonymizer.value_mapping[value])
            self.assertEqual('vy0pk7@zn6k8xq.r01s', anonymized_value)

        with self.subTest('Symbols are not anonymized'):
            value = '!"#$%&\'()*+-./=?@\\^_'

            anonymized_value = self.anonymizer.anonymize_structure_aware(value)
            self.assertEqual(value.replace('\\', '\\\\'), self.anonymizer.value_mapping[value])
            self.assertEqual(anonymized_value, self.anonymizer.value_mapping[value])

    def test_anonymize_with_hash(self):
        with self.subTest('Anonymize value by hashing it and truncating it to the same length'):
            value = 'Julian'
            anonymized_value = self.anonymizer.anonymize_with_hash(value)
            self.assertNotEqual(value, self.anonymizer.value_mapping[value])
            self.assertEqual(anonymized_value, self.anonymizer.value_mapping[value])
            self.assertEqual(len(value), len(anonymized_value))
            self.assertEqual('g1o88x', anonymized_value)

        with self.subTest('Anonymize value case insensitively'):
            self.assertEqual(
                self.anonymizer.anonymize_with_hash('BaShIr'),
                self.anonymizer.anonymize_with_hash('bashir'),
            )

        with self.subTest('Keep digit-only values digit only'):
            self.assertTrue(self.anonymizer.anonymize_with_hash('1701').isdigit())
            self.assertEqual('1328', self.anonymizer.anonymize_with_hash('1701'))

        with self.subTest('Keep fully-uppercase values upper case'):
            self.assertTrue(self.anonymizer.anonymize_with_hash('BASHIR').isupper())
            self.assertEqual('VY0PK7', self.anonymizer.anonymize_with_hash('BASHIR'))

        with self.subTest('Test approximate maximum length of hashed value'):
            value = 'Julian' * 300
            anonymized_value = self.anonymizer.anonymize_with_hash(value)
            self.assertEqual(100, len(anonymized_value))

    def test_anonymize_value(self):
        with self.subTest('Order of anonymization is not important'):
            value_hostname = 'julian.bashir.defiant'
            value_simple = 'bashir'

            mappings = []
            for first_value, second_value in [
                (value_hostname, value_simple),
                (value_simple, value_hostname),
            ]:
                anonymizer = utils.Anonymizer()
                anonymizer.anonymize_value(first_value)
                anonymizer.anonymize_value(second_value)
                mappings.append(anonymizer.value_mapping)

            self.assertEqual(*mappings)

        with self.subTest('Ignored value is mapped to itself'):
            ignored_value = 'cdb_root'
            self.assertEqual(ignored_value, self.anonymizer.anonymize_value(ignored_value))

    def test_anonymize_path(self):
        with self.subTest('Path from input changed to output anonymization directory'):
            self.anonymizer.value_mapping = {
                'file': 'docs',
                'evidence': 'document',  # also replaced — _ is treated as a separator
            }
            target_path = self.anonymizer.anonymize_path(Path('evidence_set/file.csv'))
            self.assertEqual('document_set/docs.csv', target_path)

    def test_get_target_path(self):
        with self.subTest('Path from input changed to output anonymization directory'):
            evidence_file = files.EvidenceFile(path=str(settings.input_path / 'evidence_set/file.csv'))
            target_path = self.anonymizer.get_target_path(evidence_file)
            self.assertTrue(target_path.is_relative_to(self.anonymizer.target_dir))

        with self.subTest('Invalid path outside input'):
            evidence_file = files.EvidenceFile(path=str(settings.decision_path / 'evidence_set/file.csv'))
            with self.assertRaises(ValueError):
                self.anonymizer.get_target_path(evidence_file)

    def test_output_to_anonymized_file(self):
        original_path = Path(__file__).parent / 'testdata/picard.txt'
        target_path = self.anonymizer.target_dir / 'picard.txt'

        with self.subTest(filename=original_path.name):
            with self.subTest('No mappings so file is unchanged'):
                self.anonymizer.output_to_anonymized_file(original_path, target_path)
                self.assertEqual(original_path.read_text(), target_path.read_text())

            with self.subTest('No mappings which apply to this content so file is unchanged'):
                self.anonymizer.value_mapping = {'bashir': 'crusher'}
                self.anonymizer.output_to_anonymized_file(original_path, target_path)
                self.assertEqual(original_path.read_text(), target_path.read_text())

            with self.subTest('With mappings which apply to this content so file is changed'):
                self.anonymizer.value_mapping = {
                    'He': 'She',
                    'talking': 'talking',  # Maps to same value, is skipped over
                    'TOPIC': 'SUBJECT',  # Case-sensitive, so does not apply
                    'incredib': 'amazing',  # Partial words are not replaced
                    'one': 'two',  # Replaced multiple times
                    'sentence': 'sentences',  # Length does not have to match
                    'hypnotic': 'funny',  # This is applied but remapped by the next
                    'funny': 'scary',  # Matches because of previous entry
                }
                self.anonymizer.output_to_anonymized_file(original_path, target_path)
                self.assertNotEqual(original_path.read_text(), target_path.read_text())
                expected_text = (
                    'She just kept talking in two long incredibly unbroken sentences moving from topic\n'
                    'to topic so that no two had a chance to interrupt, it was really quite scary.\n'
                )
                self.assertEqual(expected_text, target_path.read_text())

        original_path = Path(__file__).parent / 'testdata/beverly_crusher.xlsx'
        target_path = self.anonymizer.target_dir / 'beverly_crusher.xlsx'
        self.anonymizer.value_mapping = {}

        with self.subTest(filename=original_path.name):
            with self.subTest('No mappings so file is unchanged'):
                self.anonymizer.output_to_anonymized_file(original_path, target_path)
                pandas.testing.assert_frame_equal(
                    pandas.read_excel(original_path, dtype=str, engine='calamine'),
                    pandas.read_excel(target_path, dtype=str, engine='calamine'),
                )

            with self.subTest('No mappings which apply to this content so file is unchanged'):
                self.anonymizer.value_mapping = {'bashir': 'crusher'}
                self.anonymizer.output_to_anonymized_file(original_path, target_path)
                pandas.testing.assert_frame_equal(
                    pandas.read_excel(original_path, dtype=str, engine='calamine'),
                    pandas.read_excel(target_path, dtype=str, engine='calamine'),
                )

            with self.subTest('With mappings which apply to this content so file is changed'):
                self.anonymizer.value_mapping = {
                    'Beverley': 'Beverly',
                    'Deep': 'Deep',  # Maps to same value, is skipped over
                    'CRUSHER': 'BASHIR',  # Case-sensitive, so does not apply
                    'Wesle': 'Beverl',  # Partial words are not replaced
                    'COL': 'SER',  # Headers are not replaced
                    'Enterprise': 'Voyager',  # Length does not have to match
                    '7': '9',  # Able to replace numbers
                    '9': '5',  # Could match anonymized value of previous mapping, but is not replace again
                }
                self.anonymizer.output_to_anonymized_file(original_path, target_path)

                with self.assertRaises(AssertionError):
                    pandas.testing.assert_frame_equal(
                        pandas.read_excel(original_path, dtype=str, engine='calamine'),
                        pandas.read_excel(target_path, dtype=str, engine='calamine'),
                    )
                expected = pandas.DataFrame(
                    columns=[f'COL_{i}' for i in range(1, 8)],
                    data=[['Crusher', 'Beverly', 'Deep Space Station K', '9', 'USS Voyager', 'NCC-1701', 'Wesley']],
                    dtype=str,
                )
                pandas.testing.assert_frame_equal(
                    expected,
                    pandas.read_excel(target_path, dtype=str, engine='calamine'),
                )

        original_path = Path(__file__).parent / 'testdata/zimmerman_options.csv'
        target_path = self.anonymizer.target_dir / 'zimmerman_options.csv'
        self.anonymizer.value_mapping = {}

        with self.subTest(filename=original_path.name):
            original_data = pandas.read_csv(original_path, dtype=str)

            with self.subTest('No mappings so file is unchanged'):
                self.anonymizer.output_to_anonymized_file(original_path, target_path)
                pandas.testing.assert_frame_equal(
                    original_data,
                    pandas.read_csv(target_path, dtype=str),
                )

            with self.subTest('No mappings which apply to this content so file is unchanged'):
                self.anonymizer.value_mapping = {'Bones': 'McCoy'}
                self.anonymizer.output_to_anonymized_file(original_path, target_path)
                pandas.testing.assert_frame_equal(
                    original_data,
                    pandas.read_csv(target_path, dtype=str),
                )

            with self.subTest('With mappings which apply to this content so file is changed'):
                self.anonymizer.value_mapping = {
                    'bashir': 'joseph',
                    'emh': 'emh',  # Maps to same value, is skipped over
                    'CRUSHER': 'BASHIR',  # Case-sensitive, so does not apply
                    'zimmer': 'beverl',  # Partial words are not replaced
                    'COL100': 'DEEPS9',  # Headers are not replaced
                    'phlox': 'pulaski',  # Length does not have to match
                    '2020': '2023',  # Able to replace numbers
                    '2023': '1999',  # Could match anonymized value of previous mapping, but is not replace again
                }
                self.anonymizer.output_to_anonymized_file(original_path, target_path)

                with self.assertRaises(AssertionError):
                    pandas.testing.assert_frame_equal(
                        original_data,
                        pandas.read_csv(target_path, dtype=str),
                    )

                anonymized_data = pandas.read_csv(target_path, dtype=str)
                self.assertEqual(list(original_data.columns), list(anonymized_data.columns))

                unique_values = {
                    'MACHINE_ID': ['joseph', 'pulaski'],
                    'INSTANCE_NAME': ['ZIMMERMAN', 'BASHIR', 'EMH'],
                }

                for column_name, column in anonymized_data.items():
                    if column_name not in unique_values:
                        continue
                    self.assertCountEqual(
                        unique_values[column_name],
                        list(column.dropna().unique()),
                    )

    def test_remove_files(self):
        (self.anonymizer.target_dir / 'julian_bashir').mkdir(parents=True, exist_ok=True)
        (self.anonymizer.target_dir / 'julian_bashir/jules.csv').touch()
        (self.anonymizer.target_dir / 'picard.txt').touch()

        self.anonymizer.remove_files()

        self.assertFalse(self.anonymizer.target_dir.exists())


class ProcessTest(ArangoZaeTestCase):
    def setUp(self):
        super().setUp()
        self.anonymizer = utils.Anonymizer(seed=42, salt='Bashir 1 Alpha')

    def test_process_excel_file(self):
        test_path = str(Path(__file__).parent / 'testdata/beverly_crusher.xlsx')
        evidence_file = files_factories.EvidenceFileFactory(path=test_path)

        section = {
            'xlsx_column_names': [
                'COL_1',
                'COL_2',
                'COL_7',
                'DOES_NOT_EXIST',
            ],
        }

        self.anonymizer.process_excel_file(evidence_file, section)
        self.assertEqual(
            {'Beverley': 'v7ge2wzj', 'Crusher': 'tvpbho5', 'Wesley': 'fjtvtb'},
            self.anonymizer.value_mapping,
        )

    def test_process_models(self):
        evidence_file = files_factories.EvidenceFileFactory()
        for name in ['bashir', 'crusher', None]:
            raw_data = unix_factories.UnameFactory(n=name)
            self.db.save_relation(raw_data, relations.FoundIn(), evidence_file)

        section = {
            'models': {
                unix.Uname: ['n'],
            },
        }

        self.anonymizer.process_models(evidence_file, section)

        self.assertEqual({'bashir': 'vy0pk7', 'crusher': 'tvpbho5'}, self.anonymizer.value_mapping)

    def test_process_manual_input(self):
        self.anonymizer.process_manual_input()
        self.assertEqual({}, self.anonymizer.value_mapping)

        with mock.patch('ad_hoc.anonymization.manual_value_inputs.MANUAL_VALUES', ['bones', "M'Benga"]):
            self.anonymizer.process_manual_input()
            self.assertEqual(
                # 'M' is a single character (< 3) so it is intentionally excluded from
                # value_mapping to keep mappings.json clean
                {'Benga': 'sipw9', "M'Benga": "M'sipw9", 'bones': 'mtfv3'},
                self.anonymizer.value_mapping,
            )
