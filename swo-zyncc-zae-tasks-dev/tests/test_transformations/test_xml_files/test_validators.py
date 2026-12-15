# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.exceptions import ValidationError
from transformations.xml_files import validators


class ValidatorsTest(ZaeTestCase):
    def test_contains_domain(self):
        values = [
            '/appl/prd/domain/fmw/bashir',
            '/etc/domains/bashir',
            '/etc/bashir/',
            '/usr/bashir',
            '/bashir/',
            '/bashir',
            r'C:\oracle\domains\bashir\\',
            r'C:\oracle\domains\bashir',
        ]
        for value in values:
            with self.subTest(value=value):
                validators.contains_domain(value, raw_data_model=None)

    def test_not_contains_domain(self):
        values = [
            '',
            '/',
            '\\',
            '\\/\\/',
            'C:\\',
            'no parts',
            'bashir',
            'bashir/',
            'bashir\\',
        ]
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    validators.contains_domain(value, raw_data_model=None)
