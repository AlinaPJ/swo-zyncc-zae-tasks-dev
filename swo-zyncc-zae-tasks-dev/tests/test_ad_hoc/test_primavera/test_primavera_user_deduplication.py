# %%
import shutil

from itertools import count
from pathlib import Path
from unittest import mock

import pandas

from taskrunner.consts import settings
from taskrunner.test.utils import ZaeTestCase

from ad_hoc.primavera import primavera_user_deduplication


class PrimaVeraDeduplicationTest(ZaeTestCase):
    def test_normalization(self):
        input_filename = 'normalize_user_deduplication.xlsx'
        output_filename = 'normalize_user_deduplication_processed.xlsx'

        shutil.copy(Path(__file__).parent / 'testdata' / input_filename, settings.input_path)

        primavera_user_deduplication.main()

        self.assertTrue((Path(settings.output_path) / output_filename).exists())

        output_data = pandas.read_excel(Path(settings.output_path) / output_filename, dtype=str, engine='calamine')

        with self.subTest('Valid email'):
            self.assertEqual('bashir@example.com', output_data.iloc[0]['EMAIL_ADDR'])
            self.assertEqual('bashir@example.com', output_data.iloc[0]['NORMALIZED_EMAIL_ADDR'])

        with self.subTest('Invalid email'):
            self.assertEqual('doctor@example@com', output_data.iloc[1]['EMAIL_ADDR'])
            self.assertTrue(pandas.isna(output_data.iloc[1]['NORMALIZED_EMAIL_ADDR']))

        with self.subTest('Normalized name unsorted'):
            self.assertEqual('Doctor von Bones', output_data.iloc[2]['ACTUAL_NAME'])
            self.assertEqual('bones doctor von', output_data.iloc[2]['NORMALIZED_ACTUAL_NAME'])

        with self.subTest('Normalized name with two letter part'):
            self.assertEqual('Doctor de Bashir', output_data.iloc[3]['ACTUAL_NAME'])
            self.assertEqual('bashir doctor', output_data.iloc[3]['NORMALIZED_ACTUAL_NAME'])

        with self.subTest('Normalized name with special character'):
            self.assertEqual("Julian 'Jules' Bashir", output_data.iloc[4]['ACTUAL_NAME'])
            self.assertEqual('bashir jules julian', output_data.iloc[4]['NORMALIZED_ACTUAL_NAME'])

        with self.subTest('Normalized name with letter variations'):
            self.assertEqual('Bjørn Brugère', output_data.iloc[5]['ACTUAL_NAME'])
            self.assertEqual(
                'brug',
                output_data.iloc[5]['NORMALIZED_ACTUAL_NAME'],
                msg='Probably not desired, but expected',
            )

    # make sure iterator is reset for this test
    @mock.patch('ad_hoc.primavera.primavera_user_deduplication.group_id_iterator', count(start=1))
    def test_grouping(self):
        """Test that rows are grouped correctly according to the following rules.

        Rows with the same email addresses should be grouped (groups 1 and 5).
        Rows with the same actual name and no email be grouped (groups 9 and 13).
        Rows with the same actual name or email address are grouped even if either is missing in some rows (group 3).
        When there are conflicting actual names and email addresses, the email has precedence (groups 8 and 7)
        Rows with the user name should be grouped (groups 15 and 16).
        Rows with the same user name, actual name or email addresses are grouped even if one of them is missing (group 4).
        When there are conflicting user names and actual names, the actual name has precedence (groups 14 and 12).
        When there are conflicting user names and emails addresses, the email has precedence (groups 2 and 6).
        """
        input_filename = 'grouping_user_deduplication.xlsx'
        output_filename = 'grouping_user_deduplication_processed.xlsx'

        shutil.copy(Path(__file__).parent / 'testdata' / input_filename, settings.input_path)

        primavera_user_deduplication.main()

        self.assertTrue((Path(settings.output_path) / output_filename).exists())

        output_data = pandas.read_excel(Path(settings.output_path) / output_filename, dtype=str, engine='calamine')
        expected_output_data = pandas.read_excel(
            Path(__file__).parent / 'testdata' / output_filename,
            dtype=str,
            engine='calamine',
        )

        pandas.testing.assert_frame_equal(output_data, expected_output_data)

    def test_missing_columns(self):
        input_filename = 'missing_columns_user_deduplication.xlsx'

        shutil.copy(Path(__file__).parent / 'testdata' / input_filename, settings.input_path)

        with self.assertRaises(ValueError):
            primavera_user_deduplication.main()
