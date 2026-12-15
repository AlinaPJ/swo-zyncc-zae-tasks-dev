# %%
from zae_data_models import relations, tangible

from taskrunner.test.factories import infrastructure_factories, tangible_factories
from taskrunner.test.utils import ArangoZaeTestCase

from consolidation import group_individuals
from shared import consolidated_paths as paths

MANUAL_CONSOLIDATION_SECTION = {
    'name': 'Individuals with similar users',
    'subsections': [
        {
            'name': 'Individuals connected to SAP users for which similar SAP users exist',
            'model_class': tangible.ConsolidatedIndividual,
            'min_similar_fields': 2,
            'group_by_similar_related': {
                paths.ConsolidatedIndividual.to_sap_user: {
                    '_fields': {
                        'email': 0.7,
                        'first_name': 0.7,
                        'last_name': 0.7,
                        'name': 0.7,
                    },
                },
            },
        },
    ],
}


class GroupIndividualsTest(ArangoZaeTestCase):
    def test_process_consolidation_section(self):
        # Create individuals with similar users
        individuals = tangible_factories.ConsolidatedIndividualFactory.create_batch(size=3)
        for i, individual in enumerate(individuals):
            user = infrastructure_factories.ConsolidatedSapUserFactory(
                email=f'bashir{i}@bashir{i}.com',
                first_name=f'bashir{i}',
                last_name=f'julian{i}',
                name=f'bashir{i}',
            )

            self.db.save_relation(individual, relations.Uses(), user)

        # Create individual with dissimilar user, which should not be part of a group
        individual = tangible_factories.ConsolidatedIndividualFactory()
        user = infrastructure_factories.ConsolidatedSapUserFactory(
            email='bones@bones.com',
            first_name='bones',
            last_name='bones',
            name='bones',
        )
        self.db.save_relation(individual, relations.Uses(), user)

        # Create expected output
        path_to_sap_user = paths.ConsolidatedIndividual.to_sap_user

        expected_group = self.db._filter(
            tangible.ConsolidatedIndividual,
            _id__in=[individual._id for individual in individuals],
            select_related=[path_to_sap_user],
        )
        self.assertEqual(3, len(expected_group))

        groups = group_individuals.process_consolidation_section(MANUAL_CONSOLIDATION_SECTION)

        with self.subTest('Single group with only the individuals expected'):
            self.assertEqual(1, len(groups))
            self.assertCountEqual(expected_group, groups[0])

    def test_reduce_groups(self):
        initial_groups = [
            [
                {'_id': 'consolidated_tangible_individual/0bashir'},
                {'_id': 'consolidated_tangible_individual/0jules'},
            ],
            [
                {'_id': 'consolidated_tangible_individual/0bashir'},
                {'_id': 'consolidated_tangible_individual/0julian'},
            ],
            [
                {'_id': 'consolidated_tangible_individual/0bones'},
                {'_id': 'consolidated_tangible_individual/0mccoy'},
            ],
            [
                {'_id': 'consolidated_tangible_individual/0crusher'},
            ],
        ]

        combined_groups = group_individuals.reduce_groups(initial_groups)

        self.assertCountEqual([2, 3], [len(group) for group in combined_groups])
