from zae_data_models import augmentable_model_list, infrastructure, relations

from taskrunner.test.factories import infrastructure_factories
from taskrunner.test.utils import ArangoZaeTestCase

from augmentation import transformers
from shared import consolidated_paths as paths


def get_augmentable_items(db_object: infrastructure.ConsolidatedAbstractMachine) -> dict[str, str | int]:
    excluded_fields = [
        '_id',
        '_key',
        '_rev',
        '_related',
        '_conflicts',
        '_reliability',
        '_reliability_per_field',
        '_ignored',
        '_original',
    ]
    return {key: value for key, value in db_object.dict().items() if key not in excluded_fields}


class AugmentationTest(ArangoZaeTestCase):
    def test_make_augmentable(self) -> None:
        original_object = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        with self.subTest('Original object does not have `_original` data'):
            self.assertIsNone(original_object._original)

        transformers.make_augmentable(infrastructure.ConsolidatedAbstractMachine)
        augmentable_object = self.db.get(infrastructure.ConsolidatedAbstractMachine)

        with self.subTest('Object has relevant original data saved in `_original` field'):
            self.assertEqual(get_augmentable_items(original_object), augmentable_object._original)

    def test_get_augmented_reliability_is_not_considered(self) -> None:
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(_reliability=10)

        transformers.prepare_augmentation()

        with self.subTest('No augmented objects'):
            self.assertEqual(0, len(transformers.get_augmented(infrastructure.ConsolidatedAbstractMachine, [])))

        self.db.update(machine._id, {'_reliability': 20})

        with self.subTest('Still no augmented objects'):
            self.assertEqual(0, len(transformers.get_augmented(infrastructure.ConsolidatedAbstractMachine, [])))

    def test_get_augmented(self) -> None:
        infrastructure_factories.ConsolidatedAbstractMachineFactory.create_batch(size=3)
        machine_4 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir')
        machine_5 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher')

        transformers.prepare_augmentation()

        with self.subTest('No augmented objects'):
            self.assertEqual(0, len(transformers.get_augmented(infrastructure.ConsolidatedAbstractMachine, [])))

        self.db.update(machine_4._id, {'name': 'julian'})
        self.db.update(machine_5._id, {'name': 'beverly'})

        with self.subTest('2 Augmented objects'):
            self.assertEqual(2, len(transformers.get_augmented(infrastructure.ConsolidatedAbstractMachine, [])))

    def test_get_augmented_multiple_related(self) -> None:
        machine_1 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir')
        machine_2 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher')

        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()

        self.db.save_relation(software_component, relations.IsOn(), machine_1)
        self.db.save_relation(software_component, relations.IsOn(), machine_2)
        self.db.save_relation(software_component, relations.Manages(), virtual_configuration)

        transformers.prepare_augmentation()

        self.db.update(software_component._id, {'name': 'emh'})

        with self.subTest('Multiple related objects found raises error'):
            with self.assertRaises(RuntimeError):
                transformers.get_augmented(
                    infrastructure.ConsolidatedSoftwareComponent,
                    [paths.ConsolidatedSoftwareComponent.to_abstract_machine],
                )

        self.db.update(virtual_configuration._id, {'cluster_name': 'holodeck'})

        with self.subTest('Multiple allowed for VirtualConfiguration'):
            path = paths.ConsolidatedVirtualConfiguration.to_abstract_machine_via_managing_software_component
            augmented = transformers.get_augmented(infrastructure.ConsolidatedVirtualConfiguration, [path])

            # Still, only one is chosen
            self.assertIn(augmented[0]['_related'][f'{path}___original']['name'], ['bashir', 'crusher'])

    def test_get_augmented_with_related_paths(self) -> None:
        infrastructure_factories.ConsolidatedAbstractMachineFactory.create_batch(size=3)
        machine_4 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir')
        machine_5 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher')

        software_a = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='emh mark i')
        software_b = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='emh mark i')

        self.db.save_relation(software_a, relations.IsOn(), machine_4)
        self.db.save_relation(software_b, relations.IsOn(), machine_5)

        transformers.prepare_augmentation()

        related_paths = [paths.ConsolidatedSoftwareComponent.to_abstract_machine]

        with self.subTest('No augmented objects'):
            self.assertEqual(
                0,
                len(transformers.get_augmented(infrastructure.ConsolidatedSoftwareComponent, related_paths)),
            )

        self.db.update(software_a._id, {'name': 'emh mark ii', 'publisher': 'zimmerman'})

        # Updating the machine the software is on
        self.db.update(machine_4._id, {'name': 'julian'})

        augmented_data = transformers.get_all_augmented({infrastructure.ConsolidatedSoftwareComponent: related_paths})

        with self.subTest('1 Augmented object'):
            self.assertEqual(1, len(augmented_data['consolidated_infrastructure_software_component']))
            self.assertEqual(1, len(augmented_data['consolidated_infrastructure_abstract_machine']))

        software_augmentation = augmented_data['consolidated_infrastructure_software_component'][0]
        path_to_related_original = 'relation_is_on__TO__consolidated_infrastructure_abstract_machine___original'
        self.assertEqual(
            'bashir',
            software_augmentation['_related'][path_to_related_original]['name'],
        )

        transformers.apply_augmentations(augmented_data)
        original_object = self.db.get(infrastructure.ConsolidatedSoftwareComponent, _id=software_a._id)

        with self.subTest('Object is re-augmented'):
            self.assertLessEqual(software_augmentation.items(), original_object.dict().items())
            self.assertEqual('emh mark ii', original_object.name)
            self.assertEqual('emh mark i', original_object._original['name'])

    def test_apply_augmentations(self) -> None:
        infrastructure_factories.ConsolidatedAbstractMachineFactory.create_batch(size=2)
        machine_3 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher')

        transformers.prepare_augmentation()
        augmented_data = transformers.get_all_augmented({})

        with self.subTest('No augmented data'):
            self.assertEqual({model_class.__table__: [] for model_class in augmentable_model_list}, augmented_data)

        self.db.update(machine_3._id, {'name': 'bashir'})

        augmented_data = transformers.get_all_augmented({})
        machine_augmentation = augmented_data['consolidated_infrastructure_abstract_machine'][0]

        with self.subTest('Machine is augmented'):
            self.assertNotEqual(machine_augmentation['name'], machine_augmentation['_original']['name'])

        self.db.update(machine_3._id, {'name': 'crusher'})
        transformers.apply_augmentations(augmented_data)
        machine_object = self.db.get(infrastructure.ConsolidatedAbstractMachine, _id=machine_3._id)

        with self.subTest('Object is re-augmented'):
            self.assertLessEqual(machine_augmentation.items(), machine_object.dict().items())
            self.assertEqual('bashir', machine_object.name)
            self.assertEqual('crusher', machine_object._original['name'])
