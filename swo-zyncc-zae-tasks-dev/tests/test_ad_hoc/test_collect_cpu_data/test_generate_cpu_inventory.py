# %%
import pandas

from numpy import nan

from taskrunner.test.utils import ZaeTestCase

from ad_hoc.collect_cpu_data import generate_cpu_inventory


class GenerateCpuInventoryTest(ZaeTestCase):
    maxDiff = None

    def test_make_name(self):
        """Verify if given string can be mutated to a usable Enum member variable name."""
        row = {'family': 'xeon', 'model': 'Desktop-Processor™ 5543_', 'manufacturer': 'intel'}
        self.assertEqual(
            'INTEL_XEON_DESKTOP_PROCESSOR_5543',
            generate_cpu_inventory.make_name(row),
        )

    def test_int_or_nan(self):
        """Convert given string to an int, return nan if that fails."""
        with self.subTest('String can be converted to int'):
            self.assertEqual(1, generate_cpu_inventory.int_or_nan('1'))

        with self.subTest('String can not be converted to int, default default is returned instead'):
            self.assertTrue(pandas.isna(generate_cpu_inventory.int_or_nan('1.1')))
            self.assertTrue(pandas.isna(generate_cpu_inventory.int_or_nan('notInt')))

    def test_clean_family(self):
        """Verify if a given family string is mutated correctly."""
        row = {'family': ' intel desktop  5341d', 'manufacturer': 'intel'}
        self.assertEqual('5341d', generate_cpu_inventory.clean_family(row))

    def test_clean_model(self):
        """Verify if a given model string is mutated correctly."""
        row = {'model': ' Intel, \u200bprocessor 5341d', 'manufacturer': 'intel'}
        self.assertEqual('5341d', generate_cpu_inventory.clean_model(row))

    def test_strip_family_from_model(self):
        """Verify if given a data row the 'model' is cleaned based on the value of 'family'."""
        with self.subTest('Remove family from model'):
            row = {'model': 'epyc 5432', 'family': 'epyc'}
            self.assertEqual('5432', generate_cpu_inventory.strip_family_from_model(row))

        with self.subTest('Remove each component of the family from model'):
            row = {'model': 'ryzen 5678 pro', 'family': 'ryzen pro'}
            self.assertEqual('5678', generate_cpu_inventory.strip_family_from_model(row))

        with self.subTest('Remove each component of the family from model, unless part of another word'):
            row = {'model': 'ryzen 5678pro', 'family': 'ryzen pro'}
            self.assertEqual('5678pro', generate_cpu_inventory.strip_family_from_model(row))

        with self.subTest('Strip spaces after removing family'):
            row = {'model': 'ryzen  5656d', 'family': 'ryzen'}
            self.assertEqual('5656d', generate_cpu_inventory.strip_family_from_model(row))

        with self.subTest('Strip trailing hyphens'):
            row = {'model': 'a10 pro-7850b', 'family': 'pro a'}
            self.assertEqual('a10 7850b', generate_cpu_inventory.strip_family_from_model(row))

    def test_append_speed(self):
        """Verify if given a dict containing the keys 'name' and 'base_speed' the correct value is returned."""
        row = {'name': 'IBM_POWER10', 'base_speed': 2000}
        self.assertEqual('IBM_POWER10_2000MHZ', generate_cpu_inventory.append_speed(row))

    def test_convert_to_mhz(self):
        """Verify if a given string is mutated correctly."""
        with self.subTest('MHz value is converted to integer'):
            self.assertEqual(1701, generate_cpu_inventory.convert_to_mhz('1701 MHz'))

        with self.subTest('GHz value is converted to integer MHz'):
            self.assertEqual(1000, generate_cpu_inventory.convert_to_mhz('1 GHz'))
            self.assertEqual(7900, generate_cpu_inventory.convert_to_mhz('7.9 GHz'))

        with self.subTest('No speed is still nan'):
            self.assertTrue(pandas.isna(generate_cpu_inventory.convert_to_mhz(nan)))

        with self.subTest('Missing or incorrect units'):
            with self.assertRaises(ValueError):
                generate_cpu_inventory.convert_to_mhz('1 Km')

            with self.assertRaises(ValueError):
                generate_cpu_inventory.convert_to_mhz('1701')

    def test_process_collected_cpu_data_and_convert_to_code(self):
        """Verify if the produced lines of code are correctly transformed and formatted."""
        with self.subTest('AMD raw data'):
            amd_raw_data = [
                {
                    'base_speed': '2.2 GHz',
                    'family': 'Ryzen',
                    'manufacturer': 'amd',
                    'model': 'AMD Ryzen™ 5 4680U Microsoft Surface® Edition',
                    'number_of_cores': '6',
                    'number_of_threads': '12',
                },
            ]
            result = generate_cpu_inventory.process_collected_cpu_data(amd_raw_data)

            pandas.testing.assert_frame_equal(
                pandas.DataFrame(
                    [
                        {
                            'base_speed': 2200,
                            'family': 'ryzen',
                            'manufacturer': 'amd',
                            'model': '5 4680u',
                            'name': 'AMD_RYZEN_5_4680U',
                            'number_of_cores': 6,
                            'number_of_threads': 12,
                            'threads_per_core': 2,
                        },
                    ],
                ),
                result,
                check_dtype=False,
            )

            self.assertIn(
                (
                    "AMD_RYZEN_5_4680U = {'base_speed': 2200, 'family': 'ryzen', 'manufacturer': 'amd',"
                    " 'model': '5 4680u', 'number_of_cores': 6, 'number_of_threads': 12, 'threads_per_core': 2}"
                ),
                generate_cpu_inventory.convert_to_code(result),
            )

        with self.subTest('Intel raw data'):
            intel_raw_data = [
                {
                    'base_speed': '2.00 GHz',
                    'family': '5th Gen Intel® Xeon® Scalable Processors',
                    'manufacturer': 'intel',
                    'model': 'Intel® Xeon® Silver 4510T Processor',
                    'number_of_cores': '12',
                    'number_of_threads': '24',
                },
            ]
            result = generate_cpu_inventory.process_collected_cpu_data(intel_raw_data)

            pandas.testing.assert_frame_equal(
                pandas.DataFrame(
                    [
                        {
                            'base_speed': 2000,
                            'family': 'xeon',
                            'manufacturer': 'intel',
                            'model': 'silver 4510t',
                            'name': 'INTEL_XEON_SILVER_4510T',
                            'number_of_cores': 12,
                            'number_of_threads': 24,
                            'threads_per_core': 2,
                        },
                    ],
                ),
                result,
                check_dtype=False,
            )

            self.assertIn(
                (
                    "INTEL_XEON_SILVER_4510T = {'base_speed': 2000, 'family': 'xeon', 'manufacturer': 'intel',"
                    " 'model': 'silver 4510t', 'number_of_cores': 12, 'number_of_threads': 24, 'threads_per_core': 2}"
                ),
                generate_cpu_inventory.convert_to_code(result),
            )

        with self.subTest('Normalizes to same CPU'):
            ibm_raw_data = [
                {
                    'base_speed': '3.5 GHz',
                    'family': 'Power10',
                    'manufacturer': 'ibm',
                    'model': 'IBM™ Power10',
                    'number_of_cores': '15',
                    'number_of_threads': '120',
                },
                {
                    'base_speed': '3.5 GHz',
                    'family': 'Power10',
                    'manufacturer': 'ibm',
                    'model': 'IBM Power10®',
                    'number_of_cores': '15',
                    'number_of_threads': '120',
                },
            ]
            result = generate_cpu_inventory.process_collected_cpu_data(ibm_raw_data)

            pandas.testing.assert_frame_equal(
                pandas.DataFrame(
                    [
                        {
                            'base_speed': 3500,
                            'family': 'power10',
                            'manufacturer': 'ibm',
                            'model': '',
                            'name': 'IBM_POWER10',
                            'number_of_cores': 15,
                            'number_of_threads': 120,
                            'threads_per_core': 8,
                        },
                    ],
                ),
                result,
                check_dtype=False,
            )

            self.assertIn(
                (
                    "IBM_POWER10 = {'base_speed': 3500, 'family': 'power10', 'manufacturer': 'ibm',"
                    " 'model': '', 'number_of_cores': 15, 'number_of_threads': 120, 'threads_per_core': 8}"
                ),
                generate_cpu_inventory.convert_to_code(result),
            )

        with self.subTest('Keep the more complete version of the same CPU in case of duplicate names'):
            ibm_raw_data = [
                {
                    'base_speed': '3.5 GHz',
                    'family': 'Power10',
                    'manufacturer': 'ibm',
                    'model': 'IBM™ Power10',
                },
                {
                    'base_speed': '3.5 GHz',
                    'family': 'Power10',
                    'manufacturer': 'ibm',
                    'model': 'IBM Power10®',
                    'number_of_threads': '120',
                },
            ]
            result = generate_cpu_inventory.process_collected_cpu_data(ibm_raw_data)

            pandas.testing.assert_frame_equal(
                pandas.DataFrame(
                    [
                        {
                            'base_speed': 3500,
                            'family': 'power10',
                            'manufacturer': 'ibm',
                            'model': '',
                            'name': 'IBM_POWER10',
                            'number_of_cores': nan,
                            'number_of_threads': 120,
                            'threads_per_core': nan,
                        },
                    ],
                ),
                result,
                check_dtype=False,
            )

            self.assertIn(
                (
                    "IBM_POWER10 = {'base_speed': 3500, 'family': 'power10', 'manufacturer': 'ibm',"
                    " 'model': '', 'number_of_threads': 120}"
                ),
                generate_cpu_inventory.convert_to_code(result),
            )

        with self.subTest('Same name but different speed'):
            ibm_raw_data = [
                {
                    'base_speed': '3.5 GHz',
                    'family': 'Power10',
                    'manufacturer': 'ibm',
                    'model': 'IBM™ Power10',
                },
                {
                    'base_speed': '4000 MHz',
                    'family': 'Power10',
                    'manufacturer': 'ibm',
                    'model': 'IBM Power10®',
                },
            ]
            result = generate_cpu_inventory.process_collected_cpu_data(ibm_raw_data)

            pandas.testing.assert_frame_equal(
                pandas.DataFrame(
                    [
                        {
                            'base_speed': 3500,
                            'family': 'power10',
                            'manufacturer': 'ibm',
                            'model': '',
                            'name': 'IBM_POWER10_3500MHZ',
                            'number_of_cores': nan,
                            'number_of_threads': nan,
                            'threads_per_core': nan,
                        },
                        {
                            'base_speed': 4000,
                            'family': 'power10',
                            'manufacturer': 'ibm',
                            'model': '',
                            'name': 'IBM_POWER10_4000MHZ',
                            'number_of_cores': nan,
                            'number_of_threads': nan,
                            'threads_per_core': nan,
                        },
                    ],
                ),
                result,
                check_dtype=False,
            )

            self.assertIn(
                "IBM_POWER10_3500MHZ = {'base_speed': 3500, 'family': 'power10', 'manufacturer': 'ibm', 'model': ''}",
                generate_cpu_inventory.convert_to_code(result),
            )
            self.assertIn(
                "IBM_POWER10_4000MHZ = {'base_speed': 4000, 'family': 'power10', 'manufacturer': 'ibm', 'model': ''}",
                generate_cpu_inventory.convert_to_code(result),
            )

        with self.subTest('Minimum required information'):
            ibm_raw_data = [
                {
                    'family': 'Power10',
                    'manufacturer': 'ibm',
                    'model': 'IBM Power10',
                },
            ]
            result = generate_cpu_inventory.process_collected_cpu_data(ibm_raw_data)

            pandas.testing.assert_frame_equal(
                pandas.DataFrame(
                    [
                        {
                            'base_speed': nan,
                            'family': 'power10',
                            'manufacturer': 'ibm',
                            'model': '',
                            'name': 'IBM_POWER10',
                            'number_of_cores': nan,
                            'number_of_threads': nan,
                            'threads_per_core': nan,
                        },
                    ],
                ),
                result,
                check_dtype=False,
            )

            self.assertIn(
                "IBM_POWER10 = {'family': 'power10', 'manufacturer': 'ibm', 'model': ''}",
                generate_cpu_inventory.convert_to_code(result),
            )
