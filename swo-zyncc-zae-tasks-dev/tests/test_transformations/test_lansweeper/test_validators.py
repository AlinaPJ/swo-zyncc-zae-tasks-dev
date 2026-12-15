# %%
from types import SimpleNamespace

from taskrunner.test.utils import ZaeTestCase

from transformations.exceptions import ValidationError
from transformations.lansweeper import validators


class CheckForPotentialVirtualsTest(ZaeTestCase):
    def test_accepts_missing_or_different_counts(self):
        for processors, threads, hyperthreading in (
            (None, None, 'No'),
            (None, '4', 'No'),
            ('4', None, 'No'),
            ('4', '8', 'No'),
            ('4', '4', 'Yes'),
        ):
            with self.subTest(processors=processors, threads=threads, hyperthreading=hyperthreading):
                raw_data = SimpleNamespace(
                    number_of_processors=processors,
                    number_of_threads=threads,
                    hyperthreading=hyperthreading,
                )
                self.assertIsNone(validators.check_for_potential_virtuals(None, raw_data))

    def test_rejects_equal_counts_without_hyperthreading(self):
        raw_data = SimpleNamespace(number_of_processors='4', number_of_threads='4', hyperthreading='No')

        with self.assertRaises(ValidationError):
            validators.check_for_potential_virtuals(None, raw_data)
