# %%
from taskrunner.test.utils import ZaeTestCase

from ad_hoc.anonymization import catalog
from discovery.catalog import EVIDENCE_SETS_CATALOG


class CatalogTest(ZaeTestCase):
    def test_evidence_files(self):
        """Check if each set and file type in discovery catalog has matching entry for anonymization.

        Ignore this requirement for evidence files part of the generic evidence set type.

        """
        discovery_types = {
            (evidence_set_type, evidence_file_type)
            for evidence_set_type, evidence_set_config in EVIDENCE_SETS_CATALOG.items()
            for evidence_file_type in evidence_set_config['evidence_files']
        }
        anonymization_types = {
            (evidence_set_type, evidence_file_type)
            for evidence_set_type, processing_method in catalog.ANONYMIZATION_CATALOG.items()
            for evidence_file_type in processing_method
        }
        self.assertEqual(
            set(),
            anonymization_types - discovery_types,
            msg='Entries in anonymization catalog without matching entry in discovery catalog',
        )

    def test_discovery_coverage(self):
        """Check that all non-generic discovery file types are covered by the anonymization catalog.

        When new file types are added to the discovery catalog they must also be added here,
        at minimum with an empty dict {} as a placeholder so the anonymization run copies and
        applies the global value mapping to those files.

        The 'generic' evidence set type is intentionally excluded: those files are handled
        differently and are not individually listed in the anonymization catalog.

        """
        discovery_types = {
            (evidence_set_type, evidence_file_type)
            for evidence_set_type, evidence_set_config in EVIDENCE_SETS_CATALOG.items()
            for evidence_file_type in evidence_set_config['evidence_files']
            if evidence_set_type != 'generic'
        }
        anonymization_types = {
            (evidence_set_type, evidence_file_type)
            for evidence_set_type, processing_method in catalog.ANONYMIZATION_CATALOG.items()
            for evidence_file_type in processing_method
        }
        self.assertEqual(
            set(),
            discovery_types - anonymization_types,
            msg='File types in discovery catalog not covered by anonymization catalog. '
            'Add them with {} as a placeholder if no specific anonymization is needed.',
        )
