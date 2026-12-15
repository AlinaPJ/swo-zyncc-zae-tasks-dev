# %%
from unittest import mock

from zae_data_models import infrastructure, provided, relations
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import IgnoredMode, db
from taskrunner.test.factories import files_factories, infrastructure_factories, provided_factories
from taskrunner.test.utils import ArangoZaeTestCase

from identification.reports import duplicate_machines
from shared import consolidated_paths as paths


def generate_machine(
    name: str,
    software_type: SoftwareComponentType = SoftwareComponentType.DATABASE,
    software_publisher: str | None = 'oracle',
) -> infrastructure.ConsolidatedAbstractMachine:
    machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(name=name)
    if software_publisher:
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=software_type,
            publisher=software_publisher,
        )
        db.save_relation(software_component, relations.IsOn(), machine)

    return machine


class TestDuplicateMachines(ArangoZaeTestCase):
    def test_valid_evidence_set_evidence_file_pair(self):
        with mock.patch(
            'identification.reports.duplicate_machines.EVIDENCE_SETS_CATALOG',
            {
                'set_type_1': {
                    'evidence_files': {
                        'file_type_1': {},
                        'file_type_2': {},
                    },
                },
                'set_type_2': {
                    'evidence_files': {
                        'file_type_3': {},
                    },
                },
            },
        ):
            self.assertTrue(duplicate_machines.valid_evidence_set_evidence_file_pair('set_type_1', 'file_type_1'))
            self.assertTrue(duplicate_machines.valid_evidence_set_evidence_file_pair('set_type_1', 'file_type_2'))
            self.assertTrue(duplicate_machines.valid_evidence_set_evidence_file_pair('set_type_2', 'file_type_3'))
            self.assertFalse(duplicate_machines.valid_evidence_set_evidence_file_pair('set_type_1', 'file_type_3'))
            self.assertFalse(duplicate_machines.valid_evidence_set_evidence_file_pair('set_type_2', 'file_type_1'))
            self.assertFalse(duplicate_machines.valid_evidence_set_evidence_file_pair('set_type_3', 'file_type_1'))
            self.assertFalse(duplicate_machines.valid_evidence_set_evidence_file_pair('set_type_3', 'file_type_3'))

            self.assertTrue(duplicate_machines.valid_evidence_set_evidence_file_pair('set_type_1', '*'))
            self.assertTrue(duplicate_machines.valid_evidence_set_evidence_file_pair('set_type_2', '*'))
            self.assertFalse(duplicate_machines.valid_evidence_set_evidence_file_pair('set_type_3', '*'))

    def test_trusted_evidence_set_types(self):
        # This is more of a sanity check than an actual unit test, and we do it both here and while generating the duplicate machines report.
        for evidence_type in duplicate_machines.TRUSTED_EVIDENCE_TYPES:
            self.assertTrue(
                duplicate_machines.valid_evidence_set_evidence_file_pair(*evidence_type),
                msg=f'Invalid evidence type combination "{evidence_type}" in TRUSTED_EVIDENCE_TYPES. '
                'Ensure all pairs are correct in `identification/reports/duplicate_machines.py`. '
                'All entries must match what exists in the discovery catalog.',
            )

    def test_is_raw_data_record_from_trusted_evidence_type(self):
        raw_data_record = provided_factories.DatabaseCompletenessFactory()
        evidence_file = files_factories.EvidenceFileFactory(
            identified_type='file_type_1',
            identified_evidence_set_type='set_type_1',
        )
        self.db.save_relation(raw_data_record, relations.FoundIn(), evidence_file)

        raw_data_record_1 = self.db.get(
            provided.DatabaseCompleteness,
            _id=raw_data_record._id,
            select_related=[paths.RawDataRecord.to_evidence_files],
        )

        # add another evidence file, but this one is not trusted
        evidence_file = files_factories.EvidenceFileFactory(
            identified_type='file_type_2',
            identified_evidence_set_type='set_type_1',
        )
        self.db.save_relation(raw_data_record, relations.FoundIn(), evidence_file)

        # this is the same raw data record as before, just re-fetched to include the new evidence file
        raw_data_record_2 = self.db.get(
            provided.DatabaseCompleteness,
            _id=raw_data_record._id,
            select_related=[paths.RawDataRecord.to_evidence_files],
        )

        with self.subTest('at least one evidence file is from a trusted evidence type'):
            with mock.patch(
                'identification.reports.duplicate_machines.TRUSTED_EVIDENCE_TYPES',
                {('set_type_1', 'file_type_1')},
            ):
                self.assertTrue(duplicate_machines.is_raw_data_record_from_trusted_evidence_type(raw_data_record_1))
                self.assertTrue(duplicate_machines.is_raw_data_record_from_trusted_evidence_type(raw_data_record_2))

        with self.subTest('at least one evidence file is from a trusted evidence type with wildcard'):
            with mock.patch('identification.reports.duplicate_machines.TRUSTED_EVIDENCE_TYPES', {('set_type_1', '*')}):
                self.assertTrue(duplicate_machines.is_raw_data_record_from_trusted_evidence_type(raw_data_record_1))
                self.assertTrue(duplicate_machines.is_raw_data_record_from_trusted_evidence_type(raw_data_record_2))

        with self.subTest('no evidence files are from a trusted evidence type'):
            with mock.patch(
                'identification.reports.duplicate_machines.TRUSTED_EVIDENCE_TYPES',
                {('something', 'else')},
            ):
                self.assertFalse(duplicate_machines.is_raw_data_record_from_trusted_evidence_type(raw_data_record_1))
                self.assertFalse(duplicate_machines.is_raw_data_record_from_trusted_evidence_type(raw_data_record_2))

    def test_get_duplicate_machine_groups(self):
        # Single machine without a name
        generate_machine(name=None)

        # Single machine with name
        generate_machine(name='machine_1_publisher')

        # Separate machines with different names and separate SoftwareComponent but same publisher
        generate_machine(name='machine_1_publisher_foo')
        generate_machine(name='machine_1_publisher_bar')

        # Machines with same name, but one is ignored
        machine_ignored = {
            generate_machine(name='machine_ignored'),
            infrastructure_factories.ConsolidatedAbstractMachineFactory(name='machine_ignored', _ignored=True),
        }

        with self.subTest('No duplicate machines'):
            self.assertEqual({}, duplicate_machines.get_duplicate_machine_groups())

        # Machines with relevant SoftwareComponents
        machine_relevant_software = {
            generate_machine(name='machine_relevant_software', software_publisher=publisher)
            for publisher in ['oracle', 'microsoft', 'sap']
        }

        # Machines with relevant and irrelevant SoftwareComponents
        machine_various_software = {
            generate_machine(name='machine_various_software', software_publisher=publisher)
            for publisher in ['ibm', 'oracle', 'microsoft', 'sap']
        }

        # Machines with relevant and no SoftwareComponents
        machine_some_software = {
            generate_machine(name='machine_some_software', software_publisher=publisher)
            for publisher in ['oracle', None]
        }

        grouped_duplicate_machines = duplicate_machines.get_duplicate_machine_groups()

        with self.subTest('Multiple duplicate machines'):
            self.assertEqual(
                {
                    'machine_relevant_software': machine_relevant_software,
                    'machine_various_software': machine_various_software,
                    'machine_some_software': machine_some_software,
                },
                grouped_duplicate_machines,
            )

        grouped_duplicate_machines = duplicate_machines.get_duplicate_machine_groups(IgnoredMode.INCLUDE_ALL)

        with self.subTest('Duplicate machines, including ignored'):
            self.assertEqual(
                {
                    'machine_relevant_software': machine_relevant_software,
                    'machine_various_software': machine_various_software,
                    'machine_some_software': machine_some_software,
                    'machine_ignored': machine_ignored,
                },
                grouped_duplicate_machines,
            )
