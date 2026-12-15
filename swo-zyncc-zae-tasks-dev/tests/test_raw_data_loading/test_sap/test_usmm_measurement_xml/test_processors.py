# %%
from zae_data_models import files, generic, relations

from taskrunner.test.utils import SimpleArangoZaeTestCase

from raw_data_loading import exceptions, xml_utils
from raw_data_loading.sap.usmm_measurement_xml import processors
from shared import raw_paths as paths

from tests.test_raw_data_loading.utils import TestDataMixin


class ProcessorsTest(TestDataMixin, SimpleArangoZaeTestCase):
    def setUp(self):
        super().setUp()

        test_file = self.get_data_path(filename='process_xpath_elements.xml', test_path=__file__)
        self.root = xml_utils.get_root(test_file)

        self.evidence_set = files.EvidenceSet(path='')
        self.evidence_file = files.EvidenceFile(name='process_xpath_elements.xml')
        self.db.save_relation(self.evidence_set, relations.Contains(), self.evidence_file)

    def test_process_xpath_elements(self):
        model = generic.ProcessedMetadata

        with self.subTest('Process XPath node with more than 1 child'):
            mapping = {
                'Name': 'name',
            }
            xpath = '/Document/Destination/Officers/Officer'
            elements = xml_utils.perform_xpath(self.root, xpath)
            processors.process_xpath_elements(elements, self.evidence_file, model, mapping)
            path_to_evidence_file = paths.compose_field(paths.RawDataModel.to_evidence_file, '_id')
            self.db.get(
                generic.ProcessedMetadata,
                name='bashir',
                **{path_to_evidence_file: self.evidence_file._id},
            )
            self.db.get(
                generic.ProcessedMetadata,
                name='phlox',
                **{path_to_evidence_file: self.evidence_file._id},
            )

        with self.subTest('Process XPath with single match'):
            mapping = {
                '.': 'station',
            }
            xpath = '/Document/Destination/Station'
            elements = xml_utils.perform_xpath(self.root, xpath)
            processors.process_xpath_elements(elements, self.evidence_file, model, mapping)
            path_to_evidence_file = paths.compose_field(paths.RawDataModel.to_evidence_file, '_id')
            self.db.get(
                generic.ProcessedMetadata,
                station='deep space station k-7',
                **{path_to_evidence_file: self.evidence_file._id},
            )

        with self.subTest('Process XPath with wrong mapping'):
            mapping = {
                'Shipp': 'ship',
            }
            xpath = '/Document/Transport'
            elements = xml_utils.perform_xpath(self.root, xpath)
            with self.assertRaises(exceptions.MappingKeyNotFoundError):
                processors.process_xpath_elements(elements, self.evidence_file, model, mapping)

        with self.subTest('Process XPath with optional mapping that is not present'):
            mapping = {
                'Name': 'officer',
            }
            optional_mapping = {
                'Rank': 'rank',
            }
            xpath = '/Document/Destination/Officers/Officer'
            elements = xml_utils.perform_xpath(self.root, xpath)
            processors.process_xpath_elements(
                elements,
                self.evidence_file,
                model,
                mapping,
                optional_mapping=optional_mapping,
            )
            self.db.get(
                generic.ProcessedMetadata,
                officer='bashir',
                **{paths.compose_field(paths.RawDataModel.to_evidence_file, '_id'): self.evidence_file._id},
            )

        with self.subTest('Skip elements without any value'):
            optional_mapping = {
                'Rank': 'rank',
            }
            xpath = '/Document/Transport'
            elements = xml_utils.perform_xpath(self.root, xpath)
            processors.process_xpath_elements(
                elements,
                self.evidence_file,
                model,
                {},
                optional_mapping=optional_mapping,
            )
            self.assertFalse(self.db.filter(generic.ProcessedMetadata, rank__ne=None))
