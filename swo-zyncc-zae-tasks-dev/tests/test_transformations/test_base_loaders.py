# %%
from unittest import mock

from zae_data_models import generic, infrastructure, oracle_db, relations, tag, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.test.factories import (
    files_factories,
    fnms_factories,
    oracle_db_factories,
    tangible_factories,
)
from taskrunner.test.utils import ArangoZaeTestCase

from shared import raw_paths as paths
from transformations import base_loaders, exceptions, utils


class BaseLoadersTest(ArangoZaeTestCase):
    def test_store_transformed_model(self):
        raw_data = oracle_db_factories.VInstanceFactory()

        with self.subTest('Store transformed model with reliability of and relation to raw data'):
            base_loaders.store_transformed_model(
                infrastructure.AbstractMachine(name='bashir'),
                raw_data,
            )
            self.db.get(
                infrastructure.AbstractMachine,
                _reliability=oracle_db.VInstance.__reliability__,
                name='bashir',
                **{paths.compose_field(paths.proves_from(oracle_db.VInstance), '_id'): raw_data._id},
            )

        with self.subTest('Store transformed model with its own reliaiblity and relation to raw data'):
            base_loaders.store_transformed_model(
                infrastructure.AbstractMachine(_reliability=1701, name='crusher'),
                raw_data,
            )
            self.db.get(
                infrastructure.AbstractMachine,
                _reliability=1701,
                name='crusher',
                **{paths.compose_field(paths.proves_from(oracle_db.VInstance), '_id'): raw_data._id},
            )

        self.clear_caches()
        with self.subTest(
            'Do not Store transformed model when hardware_infrastructure file is provided and model needs skipping',
        ):
            files_factories.EvidenceFileFactory(
                identified_evidence_set_type='provided',
                identified_type='hardware_infrastructure',
                _loaded=True,
            )

            base_loaders.store_transformed_model(
                tangible.PhysicalMachine(),
                raw_data,
            )

            with self.assertRaises(ObjectDoesNotExist):
                self.db.get(tangible.PhysicalMachine)

    def test_store_transformed_data(self):
        raw_data = oracle_db_factories.VInstanceFactory()

        base_loaders.store_transformed_data(
            {'name': 'foo'},
            {},
            raw_data,
            infrastructure.AbstractMachine,
            froms=[(infrastructure.VirtualConfiguration, relations.RefersTo)],
            tos=[(relations.IsOn, tangible.PhysicalMachine)],
        )

        base_loaders.store_transformed_data(
            {'name': 'bar'},
            {},
            raw_data,
            infrastructure.AbstractMachine,
        )

        with self.subTest('Store transformed data with ghosts'):
            self.db.get(
                infrastructure.AbstractMachine,
                name='foo',
                **{paths.compose_field(paths.proves_from(oracle_db.VInstance), '_id'): raw_data._id},
                **{paths.compose_field(paths.AbstractMachine.to_virtual_configuration, '_reliability'): 0},
                **{paths.compose_field(paths.AbstractMachine.to_physical_machine, '_reliability'): 0},
            )

        with self.subTest('Store transformed data without ghosts'):
            self.db.get(
                infrastructure.AbstractMachine,
                name='bar',
                **{paths.compose_field(paths.proves_from(oracle_db.VInstance), '_id'): raw_data._id},
                **{paths.AbstractMachine.to_virtual_configuration: False},
                **{paths.AbstractMachine.to_physical_machine: False},
            )

    def test_get_script_execution_date(self):
        evidence_set = files_factories.EvidenceSetFactory()
        raw_data = oracle_db_factories.VInstanceFactory(
            _evidence_set_id=evidence_set._id,
            _reference_key={'captain': 'sisko'},
        )

        with self.subTest('No ProcessedMetadata available'):
            with self.assertRaises(exceptions.LoaderError):
                base_loaders.get_script_execution_date(raw_data)

        metadata = generic.ProcessedMetadata(
            script_name='Sisko 197',
            _evidence_set_id=evidence_set._id,
        )
        self.db.save(metadata)

        with self.subTest('No ProcessedMetadata with a date available'):
            with self.assertRaises(exceptions.LoaderError):
                base_loaders.get_script_execution_date(raw_data)

        metadata = generic.ProcessedMetadata(
            date='22/02/2022 00:00',
            _evidence_set_id='terok/nor',
        )
        self.db.save(metadata)

        with self.subTest('No ProcessedMetadata for the same evidence set'):
            with self.assertRaises(exceptions.LoaderError):
                base_loaders.get_script_execution_date(raw_data)

        metadata = generic.ProcessedMetadata(
            date='22/02/2022 11:11',
            _evidence_set_id=evidence_set._id,
            _reference_key={'captain': 'picard'},
        )
        self.db.save(metadata)

        with self.subTest('No ProcessedMetadata with the same reference key'):
            with self.assertRaises(exceptions.LoaderError):
                base_loaders.get_script_execution_date(raw_data)

        metadata = generic.ProcessedMetadata(
            date='22/02/2022 22:22',
            _evidence_set_id=evidence_set._id,
            _reference_key={'captain': 'sisko'},
        )
        self.db.save(metadata)

        with self.subTest('Found matching ProcessedMetadata'):
            self.assertEqual(
                '22/02/2022 22:22+00:00',
                base_loaders.get_script_execution_date(raw_data),
            )

    def test_store_software_and_related(self):
        raw_data = oracle_db_factories.VInstanceFactory()

        for merged_data in [{}, utils.VALID, utils.IGNORED]:
            with self.subTest('Store nothing', merged_data=merged_data):
                mocked_db = mock.MagicMock()
                base_loaders.store_software_and_related(merged_data, {}, raw_data, db_handler=mocked_db)
                self.assertFalse(mocked_db.save.called)
                self.assertFalse(mocked_db.save_relation.called)

        with self.subTest('Store software and merged_data is not modified'):
            merged_data = {
                'name': 'bashir',
                'version': '9',
            }
            base_loaders.store_software_and_related(merged_data, {}, raw_data)
            self.assertEqual(
                {
                    'name': 'bashir',
                    'version': '9',
                },
                merged_data,
            )
            self.db.get(
                infrastructure.SoftwareComponent,
                name='bashir',
                version='9',
                **{paths.SoftwareComponent.to_used_software_component: False},
                **{paths.SoftwareComponent.to_abstract_machine: True},
            )

        with self.subTest('Store software and related used software, and merged_data is not modified'):
            merged_data = {
                'name': 'bashir',
                'version': '9',
                '_': [
                    {
                        'name': 'miles',
                    },
                ],
            }
            base_loaders.store_software_and_related(merged_data, {}, raw_data)
            self.assertEqual(
                {
                    'name': 'bashir',
                    'version': '9',
                    '_': [
                        {
                            'name': 'miles',
                        },
                    ],
                },
                merged_data,
            )
            self.db.get(
                infrastructure.SoftwareComponent,
                name='bashir',
                version='9',
                **{paths.compose_field(paths.SoftwareComponent.to_used_software_component, 'name'): 'miles'},
                **{paths.SoftwareComponent.to_abstract_machine: True},
            )

        with self.subTest('Store nested software structure, and merged_data is not modified'):
            merged_data = {
                'name': 'bashir',
                'version': '9',
                '_': [
                    {
                        'name': 'miles',
                        '_': [
                            {
                                'name': 'worf',
                            },
                        ],
                    },
                ],
            }
            base_loaders.store_software_and_related(merged_data, {}, raw_data)
            self.assertEqual(
                {
                    'name': 'bashir',
                    'version': '9',
                    '_': [
                        {
                            'name': 'miles',
                            '_': [
                                {
                                    'name': 'worf',
                                },
                            ],
                        },
                    ],
                },
                merged_data,
            )
            self.db.get(
                infrastructure.SoftwareComponent,
                name='bashir',
                version='9',
                **{
                    paths.SoftwareComponent.to_used_software_component: {
                        'name': 'miles',
                        paths.compose_field(paths.SoftwareComponent.to_used_software_component, 'name'): 'worf',
                    },
                },
                **{paths.SoftwareComponent.to_abstract_machine: True},
            )

    def test_tagging_mechanism(self):
        raw_data = fnms_factories.InventoryDeviceFactory()

        machine = infrastructure.AbstractMachine(name='bashir')
        base_loaders.store_transformed_model(machine, raw_data)
        software_component = infrastructure.SoftwareComponent(name='bashir', version='9')
        base_loaders.store_transformed_model(software_component, raw_data)

        tag_field = 'corporate_structure'
        data_by_field = {
            tag_field: {
                'key': tag_field,
                'value': raw_data.corporate_structure,
                'provided': False,
            },
        }

        with self.subTest('Tag a single record'):
            base_loaders.tag_transformed_record(machine, data_by_field[tag_field], raw_data)
            retrieved_tag = self.db.get(
                tag.Tag,
                **{paths.compose_field(paths.Tag.to_abstract_machine, '_id'): machine._id},
            )

            self.assertEqual(data_by_field[tag_field]['key'], retrieved_tag.key)
            self.assertEqual(data_by_field[tag_field]['value'], retrieved_tag.value)

        with self.subTest('Tag multiple records'):
            base_loaders.tag_transformed_records(
                [machine, software_component],
                data_by_field[tag_field],
                raw_data,
            )
            path_to_tag = paths.TO_TAG
            retrieved_tags = self.db.get_related(machine, path_to_tag)

            self.assertEqual(2, len(retrieved_tags))

    def test_should_skip_hardware(self):
        with self.subTest('Returns False if a hardware_infrastucture file is not provided'):
            self.assertFalse(base_loaders.should_skip_hardware())

        self.clear_caches()
        with self.subTest('Returns True if a hardware_infrastucture file is provided'):
            files_factories.EvidenceFileFactory(
                identified_evidence_set_type='provided',
                identified_type='hardware_infrastructure',
                _loaded=True,
            )

            self.assertTrue(base_loaders.should_skip_hardware())

    def test_check_should_skip(self):
        files_factories.EvidenceFileFactory(
            identified_evidence_set_type='provided',
            identified_type='hardware_infrastructure',
            _loaded=True,
        )

        physical_machine_raw_data = tangible_factories.PhysicalMachineFactory()
        physical_machine_model = tangible.PhysicalMachine()

        fnms_raw_data = fnms_factories.InventoryDeviceFactory()
        fnms_machine = infrastructure.AbstractMachine(name='fnms bashir')

        with self.subTest('Check returns True for model type that needs skipping'):
            self.assertTrue(base_loaders.check_should_skip_model(physical_machine_model, physical_machine_raw_data))

        with self.subTest('Check returns False for model type that does not need skipping'):
            self.assertFalse(base_loaders.check_should_skip_model(fnms_machine, fnms_raw_data))

    def test_save_relation_if_models_exist(self):
        fnms_raw_data = fnms_factories.InventoryDeviceFactory()

        fnms_machine = infrastructure.AbstractMachine(name='fnms bashir')
        base_loaders.store_transformed_model(fnms_machine, fnms_raw_data)

        fnms_software_component1 = infrastructure.SoftwareComponent(
            name='fnms OS 1',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        fnms_software_component2 = infrastructure.SoftwareComponent(
            name='fnms OS 2',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        base_loaders.store_transformed_model(fnms_software_component1, fnms_raw_data)

        with self.subTest('Relation is saved as both models exist'):
            base_loaders.save_relation_if_models_exist(
                fnms_software_component1,
                relations.IsOn(),
                fnms_machine,
                self.db,
            )
            relation_path = paths.AbstractMachine.to_software_component
            self.db.get_one_related(
                fnms_machine,
                relation_path,
                type=SoftwareComponentType.OPERATING_SYSTEM,
                name='fnms OS 1',
            )

        with self.subTest('Relation is not saved as one model does not exist'):
            base_loaders.save_relation_if_models_exist(
                fnms_software_component2,
                relations.IsOn(),
                fnms_machine,
                self.db,
            )
            relation_path = paths.AbstractMachine.to_software_component
            with self.assertRaises(ObjectDoesNotExist):
                self.db.get_one_related(
                    fnms_machine,
                    relation_path,
                    type=SoftwareComponentType.OPERATING_SYSTEM,
                    name='fnms OS 2',
                )
