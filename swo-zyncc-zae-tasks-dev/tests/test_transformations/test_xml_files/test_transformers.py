# %%
from taskrunner.test.utils import ZaeTestCase

from transformations import exceptions
from transformations.xml_files import transformers


class TransformersTest(ZaeTestCase):
    def test_extract_domain(self):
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
                self.assertEqual(
                    {'name': 'bashir'},
                    transformers.extract_domain(value, None),
                )

    def test_extract_domain_invalid(self):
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
                with self.assertRaises(exceptions.TransformerError):
                    transformers.extract_domain(value, None)
