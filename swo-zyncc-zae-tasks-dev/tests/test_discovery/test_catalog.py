# %%
import types

from taskrunner.task_utils.utils import IgnorecaseLazyRegex
from taskrunner.test.utils import ZaeTestCase

from discovery.catalog import EVIDENCE_SETS_CATALOG
from discovery.quality import Quality


class DiscoveryTestCase(ZaeTestCase):
    """Validate the discovery catalog.

    The catalogs for each evidence file type are validated in the raw_data_loading tests

    """

    maxDiff = None

    def assert_valid_catalog(self, catalog):
        evidence_set_config_key_types = {
            'allowed_subsets': list,
            'evidence_files': dict,
            'grouper': types.FunctionType | types.BuiltinFunctionType,
            'quality': Quality,
        }

        evidence_file_config_key_types = {
            'format': str,
            'regex': IgnorecaseLazyRegex,
            'required': bool,
            'startswith': list,
        }

        for evidence_set, evidence_set_config in catalog.items():
            self.assertIsInstance(evidence_set, str)

            for set_key, set_value in evidence_set_config.items():
                self.assertIsInstance(set_value, evidence_set_config_key_types[set_key])

                if set_key == 'evidence_files':
                    for evidence_file, evidence_file_config in set_value.items():
                        self.assertIsInstance(evidence_file, str)

                        for file_key, file_value in evidence_file_config.items():
                            self.assertIsInstance(file_value, evidence_file_config_key_types[file_key])

                        with self.subTest(evidence_set=evidence_set, evidence_file=evidence_file):
                            self.assertIn(
                                'format',
                                evidence_file_config,
                                msg='Evidence file configuration must have a format',
                            )
                            self.assertIn(
                                'regex',
                                evidence_file_config,
                                msg='Evidence file configuration must have a regex',
                            )

                            with self.subTest('Import catalog based on evidence set and file type name'):
                                catalog = __import__(
                                    f'raw_data_loading.{evidence_set}.{evidence_file}.catalog',
                                    fromlist=['SECTIONS'],
                                )
                                self.assertTrue(
                                    hasattr(catalog, 'SECTIONS'),
                                    msg='No variable SECTIONS in the imported catalog module',
                                )

            with self.subTest(evidence_set=evidence_set):
                self.assertIn(
                    'evidence_files',
                    evidence_set_config,
                    msg='Evidence set configuration must list evidence files',
                )
                self.assertIn(
                    'grouper',
                    evidence_set_config,
                    msg='Evidence set configuration must have a grouper function',
                )

    def test_catalog(self):
        self.assert_valid_catalog(EVIDENCE_SETS_CATALOG)

    def test_lastlogoncomputer_is_optional(self):
        config = EVIDENCE_SETS_CATALOG['generic']['evidence_files']['dl_lastlogoncomputer']

        self.assertFalse(config['required'])
