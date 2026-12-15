# %%
from textwrap import dedent

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading import exceptions
from raw_data_loading.sap.usmm_measurement_txt import processors


class ProcessorsTest(ZaeTestCase):
    def test_extract_line_type_lines(self):
        content = dedent("""
            Phlox Beverly Crusher      Human
            Phlox Julian  Bashir Jules Human augment
            Phlox EMH     Mark I DoctorHologram
            Phlox Leonard McCoy  Bones Human
            Tana  Joseph  MBenga
        """)
        line_type_key = 'Phlox'

        self.assertEqual(
            [
                ' Beverly Crusher      Human',
                ' Julian  Bashir Jules Human augment',
                ' EMH     Mark I DoctorHologram',
                ' Leonard McCoy  Bones Human',
            ],
            processors.extract_line_type_lines(content, line_type_key),
        )

    def test_extract_fixed_width_value_lines(self):
        single_lines_content = dedent("""
            Phlox Beverly Crusher      Human
            Phlox Julian  Bashir Jules Human augment
            Phlox EMH     Mark I DoctorHologram
            Phlox Leonard McCoy  Bones Human
            Tana  Joseph  MBenga
        """)
        line_type_key = 'Phlox'

        with self.subTest('No overflowing lines, no expected length'):
            self.assertEqual(
                [
                    'Beverly Crusher      Human',
                    'Julian  Bashir Jules Human augment',
                    'EMH     Mark I DoctorHologram',
                    'Leonard McCoy  Bones Human',
                ],
                processors.extract_fixed_width_value_lines(single_lines_content, line_type_key),
            )

        with self.subTest('No overflowing lines, expected line length'):
            self.assertEqual(
                [
                    'Beverly Crusher      Human        ',
                    'Julian  Bashir Jules Human augment',
                    'EMH     Mark I DoctorHologram     ',
                    'Leonard McCoy  Bones Human        ',
                ],
                processors.extract_fixed_width_value_lines(
                    single_lines_content,
                    line_type_key,
                    starting_line_expected_length=34,
                ),
            )

        overflowed_lines_content = dedent("""
            Phlox Beverly Crusher      Human
            Phlox Julian  Bashir Jules Human augment
            Phlox EMH     Mark I DoctorHologram
            Phlox1Leonard McCoy  Bones Human
            Tana  Joseph  MBenga
            Phlox2Julian  Bashir Lieutenant
            Phlox2Beverly CrusherAdmiral
            Phlox2Leonard McCoy  Admiral
            Phlox2EMH     Mark I Unkown
        """)
        with self.subTest('Overflowing lines'):
            self.assertEqual(
                [
                    'Beverly Crusher      Human        Admiral   ',
                    'Julian  Bashir Jules Human augmentLieutenant',
                    'EMH     Mark I DoctorHologram     Unkown    ',
                    'Leonard McCoy  Bones Human        Admiral   ',
                ],
                processors.extract_fixed_width_value_lines(
                    overflowed_lines_content,
                    line_type_key,
                    starting_line_expected_length=34,
                    overflow_line_expected_length=10,
                ),
            )

    def test_extract_fixed_width_values(self):
        lines = [
            'Beverly Crusher      Human        Admiral   ',
            'Julian  Bashir Jules Human augmentLieutenant',
            'EMH     Mark I DoctorHologram     Unkown    ',
            'Leonard McCoy  Bones Human        Admiral   ',
        ]
        field_mapping = {
            (0, 8): 'first_name',
            (8, 7): 'last_name',
            (15, 6): 'nickname',
            (21, 13): 'species',
            (34, 10): 'rank',
        }

        self.assertEqual(
            processors.extract_fixed_width_values(lines, field_mapping),
            [
                {
                    'first_name': 'Beverly',
                    'last_name': 'Crusher',
                    'species': 'Human',
                    'rank': 'Admiral',
                },
                {
                    'first_name': 'Julian',
                    'last_name': 'Bashir',
                    'nickname': 'Jules',
                    'species': 'Human augment',
                    'rank': 'Lieutenant',
                },
                {
                    'first_name': 'EMH',
                    'last_name': 'Mark I',
                    'nickname': 'Doctor',
                    'species': 'Hologram',
                    'rank': 'Unkown',
                },
                {
                    'first_name': 'Leonard',
                    'last_name': 'McCoy',
                    'nickname': 'Bones',
                    'species': 'Human',
                    'rank': 'Admiral',
                },
            ],
        )

    def test_extract_hash_separated_value_lines(self):
        single_lines_content = dedent("""
            Phlox Beverly#Crusher##Human
            Phlox Julian#Bashir#Jules#Human augment
            Phlox EMH#Mark I#Doctor#Hologram
            Phlox Leonard#McCoy#Bones#Human
            Tana  Joseph#MBenga
        """)
        line_type_key = 'Phlox'

        with self.subTest('No overflowing lines'):
            self.assertEqual(
                [
                    'Beverly#Crusher##Human',
                    'Julian#Bashir#Jules#Human augment',
                    'EMH#Mark I#Doctor#Hologram',
                    'Leonard#McCoy#Bones#Human',
                ],
                processors.extract_hash_separated_value_lines(single_lines_content, line_type_key),
            )

        # Note the overflowing cutoff is slightly different in this example
        # compared to the fixed with functions above
        overflowed_lines_content = dedent("""
            Phlox Beverly#Crusher##Human
            Phlox Julian#Bashir#Jules#Human a
            Phlox EMH#Mark I#Doctor#Hologra
            Phlox1Leonard#McCoy#Bones#Human
            Tana  Joseph#MBenga
            Phlox2Julian#Bashir#ugment#Lieutenant
            Phlox2Beverly#Crusher##Admiral
            Phlox2Leonard#McCoy##Admiral
            Phlox2EMH#Mark I#m#Unkown
        """)
        with self.subTest('Overflowing lines'):
            self.assertEqual(
                [
                    'Beverly#Crusher##Human#Admiral',
                    'Julian#Bashir#Jules#Human augment#Lieutenant',
                    'EMH#Mark I#Doctor#Hologram#Unkown',
                    'Leonard#McCoy#Bones#Human#Admiral',
                ],
                processors.extract_hash_separated_value_lines(
                    overflowed_lines_content,
                    line_type_key,
                ),
            )

    def test_extract_hash_separated_values(self):
        lines = [
            'Beverly#Crusher##Human#Admiral',
            'Julian#Bashir#Jules#Human augment#Lieutenant',
            'EMH#Mark I#Doctor#Hologram#Unkown',
            'Leonard#McCoy#Bones#Human#Admiral',
        ]

        field_mapping = {
            0: 'first_name',
            1: 'last_name',
            2: 'nickname',
            3: 'species',
            4: 'rank',
        }

        self.assertEqual(
            processors.extract_hash_separated_values(lines, field_mapping),
            [
                {
                    'first_name': 'Beverly',
                    'last_name': 'Crusher',
                    'species': 'Human',
                    'rank': 'Admiral',
                },
                {
                    'first_name': 'Julian',
                    'last_name': 'Bashir',
                    'nickname': 'Jules',
                    'species': 'Human augment',
                    'rank': 'Lieutenant',
                },
                {
                    'first_name': 'EMH',
                    'last_name': 'Mark I',
                    'nickname': 'Doctor',
                    'species': 'Hologram',
                    'rank': 'Unkown',
                },
                {
                    'first_name': 'Leonard',
                    'last_name': 'McCoy',
                    'nickname': 'Bones',
                    'species': 'Human',
                    'rank': 'Admiral',
                },
            ],
        )

    def test_extract_single_value_lines(self):
        content = dedent("""
            Phlox Beverly Crusher      Human
            Tana  Joseph  MBenga
        """)

        mapping = {
            'Phlox': 'phlox_value',
            'Tana': 'tana_value',
        }

        with self.subTest('Simple mapping'):
            self.assertEqual(
                {
                    'phlox_value': 'Beverly Crusher      Human',
                    'tana_value': 'Joseph  MBenga',
                },
                processors.extract_single_value_lines(content, mapping),
            )

        multiple_lines_for_key_content = dedent("""
            Phlox Beverly Crusher      Human
            Phlox Julian  Bashir Jules Human augment
            Tana  Joseph  MBenga
        """)

        with self.subTest('Multiple lines for a given line type key'):
            with self.assertRaises(exceptions.DuplicateColumnsInDataError):
                processors.extract_single_value_lines(multiple_lines_for_key_content, mapping)
