import itertools

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading import validators


class ValidTest(ZaeTestCase):
    def test_valid(self):
        for combination in itertools.combinations_with_replacement([True, False], 2):
            with self.subTest(combination=combination):
                self.assertTrue(validators.valid(combination))

        with self.subTest('No subsections'):
            self.assertTrue(validators.valid([]))


class OnlyOneTest(ZaeTestCase):
    def test_only_one_valid(self):
        with self.subTest('One subsection valid'):
            self.assertTrue(validators.only_one([True, False, False]))

    def test_only_one_invalid(self):
        with self.subTest('All subsections invalid'):
            self.assertFalse(validators.only_one([False, False, False]))

        with self.subTest('Multiple subsections valid'):
            self.assertFalse(validators.only_one([True, True, False]))

        with self.subTest('All valid'):
            self.assertFalse(validators.only_one([True, True, True]))

        with self.subTest('All invalid'):
            self.assertFalse(validators.only_one([False, False, False]))

        with self.subTest('No subsections'):
            self.assertFalse(validators.only_one([]))
