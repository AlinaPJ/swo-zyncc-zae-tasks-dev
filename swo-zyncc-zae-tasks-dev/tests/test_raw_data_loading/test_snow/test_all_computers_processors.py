# %%
from copy import deepcopy

import pandas

from zae_data_models import relations, snow

from taskrunner.test.factories import files_factories
from taskrunner.test.utils import ArangoZaeTestCase

from raw_data_loading.snow import processors as snow_processors
from raw_data_loading.snow.all_computers import processors
from raw_data_loading.snow.all_computers_xlsx.catalog import SECTIONS as XLSX_SECTIONS


class AllComputersProcessorsTest(ArangoZaeTestCase):
    def setUp(self):
        super().setUp()
        evidence_set = files_factories.EvidenceSetFactory()
        self.evidence_file = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), self.evidence_file)
        self.rows = [
            {
                'computer_name': 'voyager',
                'operating_system': 'VMware ESXi 7.0',
                'operating_system_normalized': None,
            },
            {
                'computer_name': 'defiant',
                'operating_system': 'Oracle Solaris 11.4',
                'operating_system_normalized': '',
            },
            {
                'computer_name': 'enterprise',
                'operating_system': 'Windows 10 Pro',
                'operating_system_normalized': 'Microsoft Windows 10',
            },
            {'computer_name': 'cerritos', 'operating_system': None, 'operating_system_normalized': None},
            {'computer_name': 'reliant', 'operating_system': 'VMware ESXi 7.0'},
        ]

    def assert_raw_operating_systems_preserved(self):
        for row in self.rows:
            with self.subTest(computer_name=row['computer_name']):
                raw_model = self.db.get(snow.AllComputers, computer_name=row['computer_name'])
                self.assertEqual(row['operating_system'], raw_model.operating_system)
                self.assertEqual(row.get('operating_system_normalized'), raw_model.operating_system_normalized)
                self.db.get(relations.FoundIn, _from=raw_model._id, _to=self.evidence_file._id)

    def test_csv_preserves_source_operating_systems(self):
        processors.process_all_computers(iter(deepcopy(self.rows)), self.evidence_file, snow.AllComputers)
        self.assert_raw_operating_systems_preserved()

    def test_xlsx_preserves_source_operating_systems(self):
        XLSX_SECTIONS[0]['processor'](pandas.DataFrame(self.rows), self.evidence_file)
        self.assert_raw_operating_systems_preserved()

    def test_xlsx_without_normalized_column_preserves_its_absence(self):
        self.rows = [{'computer_name': 'voyager', 'operating_system': 'VMware ESXi 7.0'}]
        snow_processors.process_xlsx_data(pandas.DataFrame(self.rows), self.evidence_file, snow.AllComputers)
        self.assert_raw_operating_systems_preserved()
