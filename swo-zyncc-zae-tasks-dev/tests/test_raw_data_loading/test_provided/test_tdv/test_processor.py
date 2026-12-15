# %%
from zae_data_models import files, provided

from taskrunner.test.utils import ArangoZaeTestCase

from raw_data_loading.provided.tdv import catalog
from shared import raw_paths as paths

from tests.test_raw_data_loading.utils import ProcessFileTestMixin


class ProcessorTest(ProcessFileTestMixin, ArangoZaeTestCase):
    def test_processor(self):
        self.process_test_file('test_tdv.xlsx', 'xlsx', catalog.SECTIONS, test_path=__file__)

        with self.subTest('Correct number of inferred EvidenceFiles'):
            inferred_evidence_files = self.db.filter(files.EvidenceFile, inferred=True)
            self.assertEqual(4, len(inferred_evidence_files))

        with self.subTest('Correct number of FoundIn relations to EvidenceFiles'):
            path_to_evidence_file = paths.RawDataModel.to_evidence_file
            machine_completeness = self.db.get(
                provided.MachineCompleteness,
                machine_name='machinedef',
                select_related=[path_to_evidence_file],
            )
            self.assertEqual(3, len(machine_completeness._related[path_to_evidence_file]))
