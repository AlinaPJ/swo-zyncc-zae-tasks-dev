from typing import Any
from unittest import mock

from zae_data_models import infrastructure, oracle_db, relations, tangible, vmw_pcli
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.test.factories import (
    files_factories,
    infrastructure_factories,
    oracle_db_factories,
    tangible_factories,
    vmw_pcli_factories,
)
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from consolidation import consolidation
from identification.utils import MachineTypes
from shared import consolidated_paths as paths


class CreateConsolidatedTest(ArangoZaeTestCase):
    def test_consolidated_model(self) -> None:
        """Create matching consolidated objects for unconsolidated objects.

        Before:
        AbstractMachine

        After:
        ConsolidatedAbstractMachine - Consolidates - AbstractMachine

        """
        machine = infrastructure_factories.AbstractMachineFactory(name='bashir')

        consolidation.consolidated_model(infrastructure.AbstractMachine)

        consolidated_machine = self.db.get(infrastructure.ConsolidatedAbstractMachine, _key=machine._key)
        with self.subTest('Consolidated object has same field values as unconsolidated object'):
            self.assertEqual('bashir', consolidated_machine.name)
        with self.subTest('Consolidated object has no conflicts yet'):
            self.assertEqual([], consolidated_machine._conflicts)

        consolidates = self.db.get(relations.Consolidates)
        with self.subTest('Consolidates relation links consolidated and unconsolidated objects'):
            self.assertEqual(consolidated_machine._id, consolidates._from)
            self.assertEqual(machine._id, consolidates._to)

    def test_consolidated_relations(self) -> None:
        """Create matching relations for consolidated object to unconsolidated object.

        Before:
        VInstance - Proves - AbstractMachine
        ConsolidatedAbstractMachine - Consolidates - AbstractMachine

        After:
        VInstance - Proves - AbstractMachine
        ConsolidatedAbstractMachine - Consolidates - AbstractMachine
        VInstance - Proves - ConsolidatedAbstractMachine

        """
        # Create unconsolidated object with a relation to another object
        machine = infrastructure_factories.AbstractMachineFactory()
        self.db.save_relation(
            oracle_db_factories.VInstanceFactory(),
            relations.Proves(),
            machine,
        )

        # Create consolidated object, normally created by consolidation.consolidated_model
        consolidated_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            _id=f'consolidated_{machine._id}',
        )
        self.db.save_relation(consolidated_machine, relations.Consolidates(), machine)

        relation_models = [relations.Proves]
        consolidated_models = [infrastructure.AbstractMachine]

        consolidation.consolidated_relations(relation_models, consolidated_models)

        proves = self.db.all(relations.Proves)
        with self.subTest('Matching relation is created between consolidated object and raw data object'):
            self.assertEqual(2, len(proves))
        with self.subTest('New relation still points to raw object which wont be consolidated'):
            self.assertEqual(proves[0]._from, proves[1]._from)
            self.assertNotEqual(proves[0]._to, proves[1]._to)

    def test_create_consolidated(self) -> None:
        """Two related objects one of which will be consolidated.

        Before:
        VInstance - Proves - AbstractMachine

        After:
        VInstance - Proves - AbstractMachine
        ConsolidatedAbstractMachine - Consolidates - AbstractMachine
        VInstance - Proves - ConsolidatedAbstractMachine

        """
        machine = infrastructure_factories.AbstractMachineFactory(name='bashir')
        self.db.save_relation(
            oracle_db_factories.VInstanceFactory(),
            relations.Proves(),
            machine,
        )
        consolidation.create_consolidated()

        consolidated_abstract_machine = self.db.get(infrastructure.ConsolidatedAbstractMachine)
        with self.subTest('Consolidated object is created with has same field values as raw data object'):
            self.assertEqual('bashir', consolidated_abstract_machine.name)

        with self.subTest('Consolidates relation links consolidated and raw data objects'):
            consolidates = self.db.get(relations.Consolidates)
            self.assertEqual(consolidated_abstract_machine._id, consolidates._from)

        proves = self.db.all(relations.Proves)
        with self.subTest('Matching relation is created between consolidated object and raw data object'):
            self.assertEqual(2, len(proves))
        with self.subTest('New relation still points to raw object which wont be consolidated'):
            self.assertEqual(proves[0]._from, proves[1]._from)
            self.assertNotEqual(proves[0]._to, proves[1]._to)

    def test_create_consolidated_related_consolidatable_objects(self) -> None:
        """Two related objects which will both be consolidated.

        Before:
        AbstractMachine - IsOn - PhysicalMachine

        After:
        AbstractMachine - IsOn - PhysicalMachine
        ConsolidatedAbstractMachine - Consolidates - AbstractMachine
        ConsolidatedPhysicalMachine - Consolidates - PhysicalMachine
        ConsolidatedAbstractMachine - IsOn - ConsolidatedPhysicalMachine

        """
        self.db.save_relation(
            infrastructure_factories.AbstractMachineFactory(),
            relations.IsOn(),
            tangible_factories.PhysicalMachineFactory(),
        )

        consolidation.create_consolidated()

        consolidates = self.db.all(relations.Consolidates)
        with self.subTest('Both infrastructure objects are consolidated'):
            self.assertEqual(2, len(consolidates))

        is_ons = self.db.all(relations.IsOn)
        with self.subTest('Relation between infrastructure objects is consolidated'):
            self.assertEqual(2, len(is_ons))
        with self.subTest('Matching relations are made between the consolidated objects'):
            self.assertNotEqual(is_ons[0]._to, is_ons[1]._to)
            self.assertNotEqual(is_ons[0]._from, is_ons[1]._from)


class ConsolidateGroupBySimilarityTest(ArangoZaeTestCase):
    def test_field_is_similar(self) -> None:
        """Check which values are considered similar with a given threshold.

        None and empty strings are never similar to another value.

        Relevant similarity scores:
            wesley crusher ~ beverly crusher = 0.73
            bashir ~ phlox = 0.0

        """
        with self.subTest('None values are never similar'):
            self.assertFalse(consolidation.field_is_similar([{'name': None}], [{'name': None}], 'name', 0.0))
            self.assertFalse(consolidation.field_is_similar([{'name': None}], [{'name': None}], 'name', 1.0))

        with self.subTest('Empty strings are never similar'):
            self.assertFalse(consolidation.field_is_similar([{'name': ''}], [{'name': ''}], 'name', 0.0))

        with self.subTest('A None or empty value is never similar to another string'):
            self.assertFalse(consolidation.field_is_similar([{'name': 'bashir'}], [{'name': None}], 'name', 0.0))
            self.assertFalse(consolidation.field_is_similar([{'name': None}], [{'name': 'bashir'}], 'name', 0.0))
            self.assertFalse(consolidation.field_is_similar([{'name': ''}], [{'name': 'bashir'}], 'name', 0.0))
            self.assertFalse(consolidation.field_is_similar([{'name': None}], [{'name': ''}], 'name', 0.0))
            self.assertFalse(consolidation.field_is_similar([{'name': ''}], [{'name': None}], 'name', 0.0))

        with self.subTest('Equal values are similar'):
            self.assertTrue(consolidation.field_is_similar([{'name': 'bashir'}], [{'name': 'bashir'}], 'name', 1.0))

        with self.subTest('Only similar if threshold is reached'):
            self.assertTrue(
                consolidation.field_is_similar(
                    [{'name': 'wesley crusher'}],
                    [{'name': 'beverly crusher'}],
                    'name',
                    0.7,
                ),
            )
            self.assertFalse(
                consolidation.field_is_similar(
                    [{'name': 'wesley crusher'}],
                    [{'name': 'beverly crusher'}],
                    'name',
                    0.8,
                ),
            )
            self.assertFalse(consolidation.field_is_similar([{'name': 'bashir'}], [{'name': 'phlox'}], 'name', 0.1))

    def test_consolidate_similar_fields(self) -> None:
        """Consolidate SapUsers based on similarity of their fields.

        All SapUsers have identical values and should be consolidated.

        Before:
        SapUser(bashir@bashir.com, bashir, julian, bashir) x3

        After:
        SapUser(bashir@bashir.com, bashir, julian, bashir) x3
        ConsolidatedSapUser(bashir@bashir.com, bashir, julian, bashir)

        """
        infrastructure_factories.SapUserFactory.create_batch(
            size=3,
            email='bashir@bashir.com',
            first_name='bashir',
            last_name='julian',
            name='bashir',
            _reliability=50,
        )

        consolidation.create_consolidated()

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_similar(
            infrastructure.ConsolidatedSapUser,
            filters={},
            min_similar_fields=4,
            group_by_similar_fields={
                'email': 0.7,
                'first_name': 0.7,
                'last_name': 0.7,
                'name': 0.7,
            },
            group_by_similar_related={},
        )

        with self.subTest('Identical SapUsers are consolidated'):
            consolidated_sap_users = self.db.all(infrastructure.ConsolidatedSapUser)
            self.assertEqual(1, len(consolidated_sap_users))

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(2, number_of_removed_objects)

    def test_consolidate_similar_missing_fields(self) -> None:
        """Consolidate SapUsers based on similarity of a field which can be missing or empty.

        Some SapUsers have missing/empty values and should not be consolidated.
        Only check the email field and require only it to be similar.

        Before/After:
        ConsolidatedSapUser('bashir@bashir.com')
        ConsolidatedSapUser('')
        ConsolidatedSapUser(None)

        """
        infrastructure_factories.SapUserFactory(email='bashir@bashir.com')
        infrastructure_factories.SapUserFactory(email='')
        infrastructure_factories.SapUserFactory(email=None)

        consolidation.create_consolidated()

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_similar(
            infrastructure.ConsolidatedSapUser,
            filters={},
            min_similar_fields=1,
            group_by_similar_fields={
                'email': 0.7,
            },
            group_by_similar_related={},
        )

        with self.subTest('SapUsers are not consolidated'):
            consolidated_sap_users = self.db.all(infrastructure.ConsolidatedSapUser)
            self.assertEqual(3, len(consolidated_sap_users))

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(0, number_of_groups)
            self.assertEqual(0, number_of_removed_objects)

    def test_consolidate_similar_related(self) -> None:
        """Consolidate Individuals based on their identical SapUsers.

        It should only consolidate individuals together if they have identical/similar SapUsers.
        In this case, all SapUsers will be identical.

        Before:
        Individual x3 - Uses x3 - SapUser(bashir@bashir.com, bashir, julian, bashir) x3

        After:
        Individual x3 - Uses x3 - SapUser(bashir@bashir.com, bashir, julian, bashir) x3
        ConsolidatedIndividual - Uses x3 - ConsolidatedSapUser(bashir@bashir.com, bashir, julian, bashir) x3

        """
        for _ in range(3):
            self.db.save_relation(
                tangible_factories.IndividualFactory(_reliability=50),
                relations.Uses(),
                infrastructure_factories.SapUserFactory(
                    email='bashir@bashir.com',
                    first_name='bashir',
                    last_name='julian',
                    name='bashir',
                    _reliability=50,
                ),
            )

        consolidation.create_consolidated()

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_similar(
            tangible.ConsolidatedIndividual,
            filters={},
            min_similar_fields=2,
            group_by_similar_fields={},
            group_by_similar_related={
                paths.ConsolidatedIndividual.to_sap_user: {
                    '_fields': {
                        'email': 0.7,
                        'first_name': 0.7,
                        'last_name': 0.7,
                        'name': 0.7,
                    },
                },
            },
        )

        with self.subTest('Individuals belonging to identical SapUsers are consolidated'):
            consolidated_individuals = self.db.all(tangible.ConsolidatedIndividual)
            self.assertEqual(1, len(consolidated_individuals))

        with self.subTest('Identical SapUsers are not consolidated'):
            consolidated_sap_users = self.db.all(infrastructure.ConsolidatedSapUser)
            self.assertEqual(3, len(consolidated_sap_users))

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(2, number_of_removed_objects)

        with self.subTest('Relations are not deduplicated after consolidation'):
            uses = self.db.all(relations.Uses)
            self.assertEqual(6, len(uses))

    def test_consolidate_group_by_related_similar_values(self) -> None:
        """Consolidate Individuals based on their similar SapUsers.

        It should only consolidate individuals together if they have identical/similar SapUsers.
        In this case, all SapUsers will be similar, with 1 or 2 characters differing between each field.

        Before:
        Individual x3 - Uses x3 - SapUser(bashir#@bashir#.com, bashir#, julian#, bashir#) x3

        After:
        Individual x3 - Uses x3 - SapUser(bashir#@bashir#.com, bashir#, julian#, bashir#) x3
        ConsolidatedIndividual x1 - Uses x3 - ConsolidatedSapUser(bashir#@bashir#.com, bashir#, julian#, bashir#) x3

        Relevant similarity scores:
            bashir0 ~ bashir1 = 0.86
            julian0 ~ julian1 = 0.86
            bashir0@bashir0.com ~ bashir1@bashir1.com = 0.89

        """
        for i in range(3):
            self.db.save_relation(
                tangible_factories.IndividualFactory(_reliability=50),
                relations.Uses(),
                infrastructure_factories.SapUserFactory(
                    email=f'bashir{i}@bashir{i}.com',
                    first_name=f'bashir{i}',
                    last_name=f'julian{i}',
                    name=f'bashir{i}',
                    _reliability=50,
                ),
            )

        consolidation.create_consolidated()

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_similar(
            tangible.ConsolidatedIndividual,
            filters={},
            min_similar_fields=2,
            group_by_similar_fields={},
            group_by_similar_related={
                paths.ConsolidatedIndividual.to_sap_user: {
                    '_fields': {
                        'email': 0.7,
                        'first_name': 0.7,
                        'last_name': 0.7,
                        'name': 0.7,
                    },
                },
            },
        )

        with self.subTest('Individuals belonging to similar SapUsers are consolidated'):
            consolidated_individuals = self.db.all(tangible.ConsolidatedIndividual)
            self.assertEqual(1, len(consolidated_individuals))

        with self.subTest('Similar SapUsers are not consolidated'):
            consolidated_sap_users = self.db.all(infrastructure.ConsolidatedSapUser)
            self.assertEqual(3, len(consolidated_sap_users))

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(2, number_of_removed_objects)

        with self.subTest('Relations are not deduplicated after consolidation'):
            uses = self.db.all(relations.Uses)
            self.assertEqual(6, len(uses))

    def test_consolidate_group_by_related_dissimilar_values(self) -> None:
        """Do not consolidate Individuals based on their dissimilar SapUsers.

        It should only consolidate individuals together if they have identical/similar SapUsers.
        In this case, all SapUsers will be dissimilar/different so the Individuals should not be consolidated together.

        Before:
        Individual x3 - Uses x3 - SapUser x3
        (bashir@bashir.com, bashir, julian, bashir)
        (amanda@amanda.com, amanda, grayson, amanda)
        (spock@spock.com, spock, '', spock)

        After:
        Individual x3 - Uses x3 - SapUser x3
        ConsolidatedIndividual x3 - Uses x3 - ConsolidatedSapUser x3

        Relevant similarity scores:
            bashir ~ amanda ~ spock = 0.0
            bashir@bashir.com ~ amanda@amanda.com ~ spock@spock.com = 0.29
            julian ~ grayson = 0.14

        """
        self.db.save_relation(
            tangible_factories.IndividualFactory(_reliability=50),
            relations.Uses(),
            infrastructure_factories.SapUserFactory(
                email='bashir@bashir.com',
                first_name='bashir',
                last_name='julian',
                name='bashir',
                _reliability=50,
            ),
        )
        self.db.save_relation(
            tangible_factories.IndividualFactory(_reliability=50),
            relations.Uses(),
            infrastructure_factories.SapUserFactory(
                email='amanda@amanda.com',
                first_name='amanda',
                last_name='grayson',
                name='amanda',
                _reliability=50,
            ),
        )
        self.db.save_relation(
            tangible_factories.IndividualFactory(_reliability=50),
            relations.Uses(),
            infrastructure_factories.SapUserFactory(
                email='spock@spock.com',
                first_name='spock',
                last_name='',
                name='spock',
                _reliability=50,
            ),
        )

        consolidation.create_consolidated()

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_similar(
            tangible.ConsolidatedIndividual,
            filters={},
            min_similar_fields=2,
            group_by_similar_fields={},
            group_by_similar_related={
                paths.ConsolidatedIndividual.to_sap_user: {
                    '_fields': {
                        'email': 0.7,
                        'first_name': 0.7,
                        'last_name': 0.7,
                        'name': 0.7,
                    },
                },
            },
        )

        with self.subTest('Individuals belonging to similar SapUsers are consolidated'):
            consolidated_individuals = self.db.all(tangible.ConsolidatedIndividual)
            self.assertEqual(3, len(consolidated_individuals))

        with self.subTest('Similar SapUsers are not consolidated'):
            consolidated_sap_users = self.db.all(infrastructure.ConsolidatedSapUser)
            self.assertEqual(3, len(consolidated_sap_users))

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(0, number_of_groups)
            self.assertEqual(0, number_of_removed_objects)

        with self.subTest('Relations are not deduplicated after consolidation'):
            uses = self.db.all(relations.Uses)
            self.assertEqual(6, len(uses))

    def test_consolidate_group_by_related_one_similar_related(self) -> None:
        """Consolidate Individuals based on their similar SapUsers.

        It should consolidate individuals together if they have at least one pair of identical/similar SapUsers.
        In this case, two SapUsers will be similar while two will be dissimilar.

        Before:
        Individual - Uses - SapUser(crusher@crusher.com, crusher, beverly, crusher)
                   - Uses - SapUser(bashir0@bashir0.com, bashir0, julian0, bashir0)
        Individual - Uses - SapUser(leonard@leonard.com, leonard, mccoy, leonard)
                   - Uses - SapUser(bashir1@bashir1.com, bashir1, julian1, bashir1)

        After:
        Individual - Uses - SapUser(crusher@crusher.com, crusher, beverly, crusher)
                   - Uses - SapUser(bashir0@bashir0.com, bashir0, julian0, bashir0)
        Individual - Uses - SapUser(leonard@leonard.com, leonard, mccoy, leonard)
                   - Uses - SapUser(bashir1@bashir1.com, bashir1, julian1, bashir1)
        ConsolidatedIndividual - Uses - ConsolidatedSapUser(bashir0@bashir0.com, bashir0, julian0, bashir0)
                               - Uses - ConsolidatedSapUser(bashir1@bashir1.com, bashir1, julian1, bashir1)
                               - Uses - ConsolidatedSapUser(crusher@crusher.com, crusher, beverly, crusher)
                               - Uses - ConsolidatedSapUser(leonard@leonard.com, leonard, mccoy, leonard)

        Relevant similarity scores:
            bashir# ~ crusher = 0.29
            bashir# ~ leonard = 0.14
            crusher ~ leonard = 0.0
            julian ~ beverly = 0.0
            julian ~ mccoy = 0.0
            beverly ~ mccoy = 0.14

        """
        individuals = [
            tangible_factories.IndividualFactory(_reliability=50),
            tangible_factories.IndividualFactory(_reliability=50),
        ]
        for i, individual in enumerate(individuals):
            self.db.save_relation(
                individual,
                relations.Uses(),
                infrastructure_factories.SapUserFactory(
                    email=f'bashir{i}@bashir{i}.com',
                    first_name=f'bashir{i}',
                    last_name=f'julian{i}',
                    name=f'bashir{i}',
                    _reliability=50,
                ),
            )

        self.db.save_relation(
            individuals[0],
            relations.Uses(),
            infrastructure_factories.SapUserFactory(
                email='crusher@crusher.com',
                first_name='beverly',
                last_name='crusher',
                name='crusher',
                _reliability=50,
            ),
        )

        self.db.save_relation(
            individuals[1],
            relations.Uses(),
            infrastructure_factories.SapUserFactory(
                email='leonard@leonard.com',
                first_name='mccoy',
                last_name='leonard',
                name='leonard',
                _reliability=50,
            ),
        )

        consolidation.create_consolidated()

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_similar(
            tangible.ConsolidatedIndividual,
            filters={},
            min_similar_fields=2,
            group_by_similar_fields={},
            group_by_similar_related={
                paths.ConsolidatedIndividual.to_sap_user: {
                    '_fields': {
                        'email': 0.7,
                        'first_name': 0.7,
                        'last_name': 0.7,
                        'name': 0.7,
                    },
                },
            },
        )

        with self.subTest('Individuals belonging to similar SapUsers are consolidated'):
            consolidated_individuals = self.db.all(tangible.ConsolidatedIndividual)
            self.assertEqual(1, len(consolidated_individuals))

        with self.subTest('Similar SapUsers are not consolidated'):
            consolidated_sap_users = self.db.all(infrastructure.ConsolidatedSapUser)
            self.assertEqual(4, len(consolidated_sap_users))

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        with self.subTest('Relations are not deduplicated after consolidation'):
            uses = self.db.all(relations.Uses)
            self.assertEqual(8, len(uses))

    def test_consolidate_group_by_related_similar_and_dissimilar_values(self) -> None:
        """Consolidate Individuals based on their similar and dissimilar SapUsers.

        It should only consolidate individuals together if they have identical/similar SapUsers.
        In this case, there will be 2 similar users and 1 dissimilar user.

        Before:
        Individual x3 - Uses x3 - SapUser x3
        (bashir@bashir.com, bashir, julian, bashir)
        (boshir@boshir.com, boshir, julien, boshir)
        (spock@spock.com, spock, '', spock)

        After:
        Individual x3 - Uses x3 - SapUser x3
        ConsolidatedIndividual x2 - Uses x3 - ConsolidatedSapUser x3

        Relevant similarity scores:
            julian ~ julien = 0.83
            bashir ~ boshir = 0.83
            bashir ~ spock = 0.0
            boshir ~ spock = 0.0

        """
        self.db.save_relation(
            tangible_factories.IndividualFactory(_reliability=50),
            relations.Uses(),
            infrastructure_factories.SapUserFactory(
                email='bashir@bashir.com',
                first_name='bashir',
                last_name='julian',
                name='bashir',
                _reliability=50,
            ),
        )
        self.db.save_relation(
            tangible_factories.IndividualFactory(_reliability=50),
            relations.Uses(),
            infrastructure_factories.SapUserFactory(
                email='boshir@boshir.com',
                first_name='boshir',
                last_name='julien',
                name='boshir',
                _reliability=50,
            ),
        )
        self.db.save_relation(
            tangible_factories.IndividualFactory(_reliability=50),
            relations.Uses(),
            infrastructure_factories.SapUserFactory(
                email='spock@spock.com',
                first_name='spock',
                last_name='',
                name='spock',
                _reliability=50,
            ),
        )

        consolidation.create_consolidated()

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_similar(
            tangible.ConsolidatedIndividual,
            filters={},
            min_similar_fields=2,
            group_by_similar_fields={},
            group_by_similar_related={
                paths.ConsolidatedIndividual.to_sap_user: {
                    '_fields': {
                        'email': 0.7,
                        'first_name': 0.7,
                        'last_name': 0.7,
                        'name': 0.7,
                    },
                },
            },
        )

        with self.subTest('Individuals belonging to similar SapUsers are consolidated'):
            consolidated_individuals = self.db.all(tangible.ConsolidatedIndividual)
            self.assertEqual(2, len(consolidated_individuals))

        with self.subTest('Similar SapUsers are not consolidated'):
            consolidated_sap_users = self.db.all(infrastructure.ConsolidatedSapUser)
            self.assertEqual(3, len(consolidated_sap_users))

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        with self.subTest('Relations are not deduplicated after consolidation'):
            uses = self.db.all(relations.Uses)
            self.assertEqual(6, len(uses))

    def test_consolidate_group_by_filters(self) -> None:
        """Consolidate AbstractMachines based on their identical PhysicalMachine using filters.

        Only AbstractMachines that match the provided filters and have similar related PhysicalMachine should be consolidated.
        In this case, there will be 2 pairs of similar PhysicalMachine each of which is related to a AbstractMachine. One of
        the pairs of AbstractMachines (that match the filters) should be merged, the other should not.

        Before:
        AbstractMachine x4 - IsOn x4 - PhysicalMachine x4
        (bashir) - (bashir, bashir, bashir)
        (bashir) - (bashir, bashir, bashir)
        (julian) - (julian, julian, julian)
        (julian) - (julian, julian, julian)

        After:
        AbstractMachine x4 - IsOn x4 - PhysicalMachine x4
        ConsolidatedAbstractMachine x3 -IsOn x4 - ConsolidatedPhysicalMachine x4
        (bashir) - (bashir, bashir, bashir)
        (julian) - (julian, julian, julian)
        (julian) - (julian, julian, julian)

        """
        for i in range(2):
            self.db.save_relation(
                infrastructure_factories.AbstractMachineFactory(_reliability=50),
                relations.IsOn(),
                tangible_factories.PhysicalMachineFactory(
                    manufacturer='bashir',
                    family=f'bashir{i}',
                    model=f'bashir{i}',
                    _reliability=50,
                ),
            )
            self.db.save_relation(
                infrastructure_factories.AbstractMachineFactory(_reliability=50),
                relations.IsOn(),
                tangible_factories.PhysicalMachineFactory(
                    manufacturer='julian',
                    family='julian',
                    model='julian',
                    _reliability=50,
                ),
            )

        consolidation.create_consolidated()

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_similar(
            tangible.ConsolidatedPhysicalMachine,
            filters={'manufacturer': 'bashir'},
            min_similar_fields=2,
            group_by_similar_fields={
                'family': 0.7,
                'model': 0.7,
            },
            group_by_similar_related={},
        )

        with self.subTest('Abstract Machines should not be consolidated further'):
            consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
            self.assertEqual(4, len(consolidated_abstract_machines))

        with self.subTest('Identical Physical Machines matching the filter are consolidated'):
            consolidated_physical_machines = self.db.all(tangible.ConsolidatedPhysicalMachine)
            self.assertEqual(3, len(consolidated_physical_machines))

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        with self.subTest('Relations are not deduplicated after consolidation'):
            is_ons = self.db.all(relations.IsOn)
            self.assertEqual(8, len(is_ons))

    def test_consolidate_group_by_related_filters_via_related_objects(self) -> None:
        """Consolidate Individuals based on their identical SapUsers using filters.

        It should only consolidate individuals together if they have identical SapUsers which have the same name.
        In this case, there will be 2 identical users and 2 similar users. The 2 similar users should not have their individuals merged.

        Before:
        Individual x4 - Uses x4 - SapUser x4
        (bashir@bashir.com, bashir, julian, bashir)
        (bashir@bashir.com, bashir, julian, bashir)
        (boshir@boshir.com, boshir, julien, boshir)
        (boshir@boshir.com, boshir, julien, boshir)

        After:
        Individual x4 - Uses x4 - SapUser x4
        ConsolidatedIndividual x3 - Uses x4 - ConsolidatedSapUser x4

        Relevant similarity scores:
            julian ~ julien = 0.83
            bashir ~ boshir = 0.83

        """
        self.db.save_relation(
            tangible_factories.IndividualFactory(_reliability=50),
            relations.Uses(),
            infrastructure_factories.SapUserFactory(
                email='bashir@bashir.com',
                first_name='bashir',
                last_name='julian',
                name='bashir',
                _reliability=50,
            ),
        )
        self.db.save_relation(
            tangible_factories.IndividualFactory(_reliability=50),
            relations.Uses(),
            infrastructure_factories.SapUserFactory(
                email='bashir@bashir.com',
                first_name='bashir',
                last_name='julian',
                name='bashir',
                _reliability=50,
            ),
        )
        self.db.save_relation(
            tangible_factories.IndividualFactory(_reliability=50),
            relations.Uses(),
            infrastructure_factories.SapUserFactory(
                email='boshir@boshir.com',
                first_name='boshir',
                last_name='julien',
                name='boshir',
                _reliability=50,
            ),
        )
        self.db.save_relation(
            tangible_factories.IndividualFactory(_reliability=50),
            relations.Uses(),
            infrastructure_factories.SapUserFactory(
                email='boshir@boshir.com',
                first_name='boshir',
                last_name='julien',
                name='boshir',
                _reliability=50,
            ),
        )

        consolidation.create_consolidated()

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_similar(
            tangible.ConsolidatedIndividual,
            filters={
                paths.compose_field(paths.ConsolidatedIndividual.to_sap_user, 'name'): 'bashir',
            },
            min_similar_fields=2,
            group_by_similar_fields={},
            group_by_similar_related={
                paths.ConsolidatedIndividual.to_sap_user: {
                    '_fields': {
                        'email': 0.7,
                        'first_name': 0.7,
                        'last_name': 0.7,
                        'name': 0.7,
                    },
                },
            },
        )

        with self.subTest('Individuals belonging to similar SapUsers are consolidated'):
            consolidated_individuals = self.db.all(tangible.ConsolidatedIndividual)
            self.assertEqual(3, len(consolidated_individuals))

        with self.subTest('Similar SapUsers are not consolidated'):
            consolidated_sap_users = self.db.all(infrastructure.ConsolidatedSapUser)
            self.assertEqual(4, len(consolidated_sap_users))

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        with self.subTest('Relations are not deduplicated after consolidation'):
            uses = self.db.all(relations.Uses)
            self.assertEqual(8, len(uses))


class ConsolidateGroupByTest(ArangoZaeTestCase):
    def test_consolidate_filters(self) -> None:
        """Consolidate objects only if they match the criteria of the filters.

        Only consolidate objects where number of cpus is less than 2.

        Before:
        ConsolidatedAbstractMachine(bashir, 0) - Consolidates - AbstractMachine(bashir)
        ConsolidatedAbstractMachine(bashir, 1) - Consolidates - AbstractMachine(bashir)
        ConsolidatedAbstractMachine(bashir, 2) - Consolidates - AbstractMachine(bashir)

        After:
        ConsolidatedAbstractMachine(bashir, 0 or 1) - Consolidates x2 - AbstractMachine(bashir, 0-1) x2
        ConsolidatedAbstractMachine(bashir, 2) - Consolidates - AbstractMachine(bashir, 2)

        """
        infrastructure_factories.AbstractMachineFactory(name='bashir', number_of_logical_processors=0)
        infrastructure_factories.AbstractMachineFactory(name='bashir', number_of_logical_processors=1)
        infrastructure_factories.AbstractMachineFactory(name='bashir', number_of_logical_processors=2)
        consolidation.create_consolidated()

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        self.assertEqual(3, len(consolidated_abstract_machines))

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={'number_of_logical_processors__lt': 2},
            group_by_fields=['name'],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        with self.subTest(
            'Consolidated abstract machines with same name values and a low number of CPUs are consolidated',
        ):
            self.assertEqual(2, len(consolidated_abstract_machines))

        consolidated_abstract_machine = self.db.get(
            infrastructure.ConsolidatedAbstractMachine,
            name='bashir',
            number_of_logical_processors__lt=2,
        )
        consolidates = self.db.filter(relations.Consolidates, _from=consolidated_abstract_machine._id)
        with self.subTest('Consolidates relations are updated to go from consolidated object to each original'):
            self.assertEqual(2, len(consolidates))
            self.assertEqual(2, len({c._to for c in consolidates}))

        consolidated_abstract_machine = self.db.get(
            infrastructure.ConsolidatedAbstractMachine,
            name='bashir',
            number_of_logical_processors=2,
        )
        with self.subTest('Single Consolidates relation for unconsolidated object'):
            self.db.get(relations.Consolidates, _from=consolidated_abstract_machine._id)

    def test_consolidate_filter_missing(self) -> None:
        """Consolidate objects with specific field missing.

        Only consolidate objects which do not have a value in a particular field.

        Before:
        ConsolidatedAbstractMachine(bashir, None)
        ConsolidatedAbstractMachine(bashir, None)
        ConsolidatedAbstractMachine(bashir, julian)
        ConsolidatedAbstractMachine(None, None)

        After:
        ConsolidatedAbstractMachine(bashir, None)
        ConsolidatedAbstractMachine(bashir, julian)
        ConsolidatedAbstractMachine(None, None)

        """
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir', domain_name=None, _conflicts=[])
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir', domain_name=None, _conflicts=[])
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir', domain_name='julian', _conflicts=[])
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name=None, domain_name=None, _conflicts=[])

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={
                'name__ne': None,
                'domain_name': None,
            },
            group_by_fields=['name'],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        with self.subTest('Consolidated abstract machines with same name and no domain name are consolidated'):
            self.assertEqual(3, len(consolidated_abstract_machines))
            for machine in consolidated_abstract_machines:
                self.assertNotIn('domain_name', machine._conflicts)

    def test_consolidate_group_by_fields(self) -> None:
        """Consolidate objects based on values of specific fields.

        Only consolidate objects where the name field is equal.

        Before:
        ConsolidatedAbstractMachine(bashir, 0) - Consolidates - AbstractMachine(bashir, 0)
        ConsolidatedAbstractMachine(bashir, 1) - Consolidates - AbstractMachine(bashir, 1)
        ConsolidatedAbstractMachine(bashir, 2) - Consolidates - AbstractMachine(bashir, 2)
        ConsolidatedAbstractMachine(crusher, 0) - Consolidates - AbstractMachine(crusher, 0)

        After:
        ConsolidatedAbstractMachine(bashir, None) - Consolidates x3 - AbstractMachine(bashir, None) x3
        ConsolidatedAbstractMachine(crusher, 0) - Consolidates - AbstractMachine(crusher, 0)

        """
        for i in range(3):
            self.db.save(infrastructure.AbstractMachine(_reliability=50, name='bashir', number_of_logical_processors=i))
        self.db.save(infrastructure.AbstractMachine(_reliability=50, name='crusher', number_of_logical_processors=0))
        consolidation.create_consolidated()

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        self.assertEqual(4, len(consolidated_abstract_machines))

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=['name'],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(2, number_of_removed_objects)

        all_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        with self.subTest('Consolidated abstract machines with same name values are consolidated'):
            self.assertEqual(2, len(all_abstract_machines))

        path_to_abstract_machine = paths.ConsolidatedAbstractMachine.to_unconsolidated_machines
        consolidated_abstract_machine = self.db.get(
            infrastructure.ConsolidatedAbstractMachine,
            name='bashir',
            select_related=[
                path_to_abstract_machine,
            ],
        )

        related_abstract_machines = consolidated_abstract_machine._related[path_to_abstract_machine]
        with self.subTest('Expected conflicting fields'):
            self.assertEqual(['number_of_logical_processors'], consolidated_abstract_machine._conflicts)

        with self.subTest('Consolidates relations are updated to go from consolidated object to each original'):
            self.assertEqual(3, len(related_abstract_machines))

    def test_consolidate_group_by_multiple_fields(self) -> None:
        """Consolidate objects based on values of multiple specific fields.

        Only consolidate objects where the name and vm_name fields are equal.

        Before:
        ConsolidatedAbstractMachine(bashir, spock, 0) - Consolidates - AbstractMachine(bashir, spock, 0)
        ConsolidatedAbstractMachine(bashir, spock, 1) - Consolidates - AbstractMachine(bashir, spock, 1)
        ConsolidatedAbstractMachine(bashir, spock, 2) - Consolidates - AbstractMachine(bashir, spock, 2)
        ConsolidatedAbstractMachine(bashir, spock, 2) - Consolidates - AbstractMachine(bashir, None, 0)
        ConsolidatedAbstractMachine(bashir, kirk, 0) - Consolidates - AbstractMachine(bashir, kirk, 0)
        ConsolidatedAbstractMachine(uhura, spock, 0) - Consolidates - AbstractMachine(uhura, spock, 0)
        ConsolidatedAbstractMachine(crusher, None,  0) - Consolidates - AbstractMachine(crusher, None,  0)

        After:
        ConsolidatedAbstractMachine(bashir, spock, None) - Consolidates x3 - AbstractMachine(bashir, spock, None) x3
        ConsolidatedAbstractMachine(bashir, kirk, 0) - Consolidates - AbstractMachine(bashir, None, 0)
        ConsolidatedAbstractMachine(bashir, kirk, 0) - Consolidates - AbstractMachine(bashir, kirk, 0)
        ConsolidatedAbstractMachine(uhura, spock, 0) - Consolidates - AbstractMachine(uhura, spock, 0)
        ConsolidatedAbstractMachine(crusher, None,  0) - Consolidates - AbstractMachine(crusher, None,  0)

        """
        for i in range(3):
            self.db.save(
                infrastructure.AbstractMachine(
                    _reliability=50,
                    name='bashir',
                    vm_name='spock',
                    number_of_logical_processors=i,
                ),
            )

        self.db.save(
            infrastructure.AbstractMachine(
                _reliability=50,
                name='bashir',
                vm_name=None,
                number_of_logical_processors=0,
            ),
        )
        self.db.save(
            infrastructure.AbstractMachine(
                _reliability=50,
                name='bashir',
                vm_name='kirk',
                number_of_logical_processors=0,
            ),
        )
        self.db.save(
            infrastructure.AbstractMachine(
                _reliability=50,
                name='uhura',
                vm_name='spock',
                number_of_logical_processors=0,
            ),
        )
        self.db.save(
            infrastructure.AbstractMachine(
                _reliability=50,
                name='crusher',
                vm_name=None,
                number_of_logical_processors=0,
            ),
        )

        consolidation.create_consolidated()

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        self.assertEqual(7, len(consolidated_abstract_machines))

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=['name', 'vm_name'],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
        )
        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(2, number_of_removed_objects)

        all_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        with self.subTest('Consolidated abstract machines with same name and vm_name values are consolidated'):
            self.assertEqual(5, len(all_abstract_machines))

        path_to_abstract_machine = paths.ConsolidatedAbstractMachine.to_unconsolidated_machines
        consolidated_abstract_machine = self.db.get(
            infrastructure.ConsolidatedAbstractMachine,
            name='bashir',
            vm_name='spock',
            select_related=[
                path_to_abstract_machine,
            ],
        )
        with self.subTest('Expected conflicting fields'):
            self.assertEqual(['number_of_logical_processors'], consolidated_abstract_machine._conflicts)

        related_abstract_machines = consolidated_abstract_machine._related[path_to_abstract_machine]
        with self.subTest('Consolidates relations are updated to go from consolidated object to each original'):
            self.assertEqual(3, len(related_abstract_machines))

    def test_group_by_compatible_version(self) -> None:
        """Test group_by using the group_by_compatible_version flag.

        SoftwareComponents with the following versions are created:
            [1.3, 1.3.0, 1.4, 1.4.1, 1.5, 1.5.1, 1.5.2, 1.5.2, 6u23, 6u23, 8, 8u15]

        These should be consolidated into ConsolidatedSoftwareComponents like so
            [1.5.2, 1.5.2] --> [1.5.2]
            [6u23, 6u23] --> [6u23]

            [1.3, 1.3.0] --> [1.3.0]
            [1.4, 1.4.1] --> [1.4.1]
            [1.5, 1.5.1, 1.5.2] --> Not consolidated
            [8, 8u15] --> Not consolidated

        """
        infrastructure_factories.SoftwareComponentFactory(version='1.3', _reliability=50)
        infrastructure_factories.SoftwareComponentFactory(version='1.3.0', _reliability=100)
        infrastructure_factories.SoftwareComponentFactory(version='1.4', _reliability=50)
        infrastructure_factories.SoftwareComponentFactory(version='1.4.1', _reliability=100)
        infrastructure_factories.SoftwareComponentFactory(version='1.5', _reliability=50)
        infrastructure_factories.SoftwareComponentFactory(version='1.5.1', _reliability=100)
        infrastructure_factories.SoftwareComponentFactory(version='1.5.2', _reliability=100)
        infrastructure_factories.SoftwareComponentFactory(version='1.5.2', _reliability=100)
        infrastructure_factories.SoftwareComponentFactory(version='6u23', _reliability=100)
        infrastructure_factories.SoftwareComponentFactory(version='6u23', _reliability=100)
        infrastructure_factories.SoftwareComponentFactory(version='8', _reliability=100)
        infrastructure_factories.SoftwareComponentFactory(version='8u15', _reliability=100)
        consolidation.create_consolidated()

        consolidated_software_components = self.db.all(infrastructure.ConsolidatedSoftwareComponent)
        self.assertEqual(12, len(consolidated_software_components))

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedSoftwareComponent,
            filters={},
            group_by_fields=['version'],
            group_by_related={},
            group_by_evidence_set=False,
            group_by_compatible_version=True,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(4, number_of_groups)
            self.assertEqual(4, number_of_removed_objects)

        consolidated_software_components = self.db.all(infrastructure.ConsolidatedSoftwareComponent)
        with self.subTest('Expected number of resulting objects'):
            self.assertEqual(8, len(consolidated_software_components))

        path_to_software_component = paths.ConsolidatedSoftwareComponent.to_unconsolidated

        with self.subTest('Compatible versions are consolidated'):
            consolidated_software_components = self.db.filter(
                infrastructure.ConsolidatedSoftwareComponent,
                version__in=['1.3', '1.3.0'],
                select_related=[path_to_software_component],
            )
            self.assertEqual(1, len(consolidated_software_components))
            self.assertEqual('1.3.0', consolidated_software_components[0].version)
            self.assertIn('version', consolidated_software_components[0]._conflicts)

            software_components = consolidated_software_components[0]._related[path_to_software_component]
            self.assertCountEqual(
                ['1.3', '1.3.0'],
                [document.version for document in software_components],
            )

            consolidated_software_components = self.db.filter(
                infrastructure.ConsolidatedSoftwareComponent,
                version__in=['1.4', '1.4.1'],
                select_related=[path_to_software_component],
            )
            self.assertEqual(1, len(consolidated_software_components))
            self.assertEqual('1.4.1', consolidated_software_components[0].version)
            self.assertIn('version', consolidated_software_components[0]._conflicts)

            software_components = consolidated_software_components[0]._related[path_to_software_component]
            self.assertCountEqual(
                ['1.4', '1.4.1'],
                [document.version for document in software_components],
            )

        with self.subTest('Overlapping versions are not consolidated'):
            consolidated_overlapping_versions = self.db.filter(
                infrastructure.ConsolidatedSoftwareComponent,
                version__in=['1.5', '1.5.1', '1.5.2'],
            )
            self.assertCountEqual(
                ['1.5', '1.5.1', '1.5.2'],
                [document.version for document in consolidated_overlapping_versions],
            )

        with self.subTest('Exact version matches are consolidated'):
            consolidated_software_components = self.db.filter(
                infrastructure.ConsolidatedSoftwareComponent,
                version__in=['1.5.2'],
                select_related=[path_to_software_component],
            )
            self.assertEqual(1, len(consolidated_software_components))
            self.assertEqual('1.5.2', consolidated_software_components[0].version)

            software_components = consolidated_software_components[0]._related[path_to_software_component]
            self.assertCountEqual(
                ['1.5.2', '1.5.2'],
                [document.version for document in software_components],
            )

            consolidated_software_components = self.db.filter(
                infrastructure.ConsolidatedSoftwareComponent,
                version__in=['6u23'],
                select_related=[path_to_software_component],
            )
            self.assertEqual(1, len(consolidated_software_components))
            self.assertEqual('6u23', consolidated_software_components[0].version)

            software_components = consolidated_software_components[0]._related[path_to_software_component]
            self.assertCountEqual(
                ['6u23', '6u23'],
                [document.version for document in software_components],
            )

        with self.subTest('Versions not using dotted notation are not consolidated unless exact matches'):
            non_dotted_notation = self.db.filter(
                infrastructure.ConsolidatedSoftwareComponent,
                version__in=['8', '8u15'],
            )
            self.assertCountEqual(
                ['8', '8u15'],
                [document.version for document in non_dotted_notation],
            )

    def test_consolidate_group_by_related(self) -> None:
        """Consolidate objects based on related object.

        Only consolidate objects if they have a relation to a physical machine.

        Before:
        AbstractMachine x2 - IsOn x2 - PhysicalMachine
        AbstractMachine' - IsOn - PhysicalMachine'
        ConsolidatedAbstractMachine x2 - Consolidates x2 - AbstractMachine x2
        ConsolidatedAbstractMachine' - Consolidates - AbstractMachine'
        ConsolidatedPhysicalMachine - Consolidates - PhysicalMachine
        ConsolidatedPhysicalMachine' - Consolidates - PhysicalMachine'
        ConsolidatedAbstractMachine x2 - IsOn x2 - ConsolidatedPhysicalMachine
        ConsolidatedAbstractMachine' - IsOn - ConsolidatedPhysicalMachine'

        After:
        AbstractMachine x2 - IsOn x2 - PhysicalMachine
        AbstractMachine' - IsOn - PhysicalMachine'
        ConsolidatedAbstractMachine - Consolidates x2 - AbstractMachine x2
        ConsolidatedAbstractMachine' - Consolidates - AbstractMachine'
        ConsolidatedPhysicalMachine - Consolidates - PhysicalMachine
        ConsolidatedPhysicalMachine' - Consolidates - PhysicalMachine'
        ConsolidatedAbstractMachine - IsOn x2 - ConsolidatedPhysicalMachine
        ConsolidatedAbstractMachine' - IsOn - ConsolidatedPhysicalMachine'

        """
        physical_machine = tangible_factories.PhysicalMachineFactory()
        for _ in range(2):
            self.db.save_relation(infrastructure_factories.AbstractMachineFactory(), relations.IsOn(), physical_machine)
        # On different physical machine
        self.db.save_relation(
            infrastructure_factories.AbstractMachineFactory(),
            relations.IsOn(),
            tangible_factories.PhysicalMachineFactory(),
        )
        # Not on physical machine
        infrastructure_factories.AbstractMachineFactory()
        infrastructure_factories.AbstractMachineFactory()

        consolidation.create_consolidated()

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        self.assertEqual(5, len(consolidated_abstract_machines))

        is_ons = self.db.all(relations.IsOn)
        self.assertEqual(6, len(is_ons))

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=[],
            group_by_related={
                paths.ConsolidatedAbstractMachine.to_physical_machine: {'_fields': ['_id']},
            },
            group_by_evidence_set=False,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        with self.subTest('Consolidated abstract machines related to the same physical machine are consolidated'):
            self.assertEqual(4, len(consolidated_abstract_machines))

        is_ons = self.db.all(relations.IsOn)
        with self.subTest('Relations are not deduplicated after consolidation'):
            self.assertEqual(6, len(is_ons))

    def test_consolidate_with_group_by_related_fields_and_filter_on_same_relation(self) -> None:
        """Consolidate objects based on fields of related objects and filters on same related objects."""
        # Will be consolidated, same name, and similar related SoftwareComponent
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir')
        another_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir')

        # Wont be consolidated because the software component in common is not the operating system but database
        machine_with_database = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir')

        # Wont be consolidated because a VirtualConfiguration RefersTo it
        machine_with_virtualconfig = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir')

        # Wont be consolidated because of different name
        machine_crusher = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher')

        os_a1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.OPERATING_SYSTEM,
            publisher='starfleet',
            name='emh',
        )
        os_a2 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.OPERATING_SYSTEM,
            publisher='starfleet',
            name='emh',
        )
        os_a3 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.OPERATING_SYSTEM,
            publisher='starfleet',
            name='emh',
        )
        os_b1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.OPERATING_SYSTEM,
            publisher='starfleet',
            name='emh-ii',
        )
        self.db.save_relation(os_a1, relations.IsOn(), machine)
        self.db.save_relation(os_a2, relations.IsOn(), another_machine)
        self.db.save_relation(os_a3, relations.IsOn(), machine_with_virtualconfig)
        self.db.save_relation(os_b1, relations.IsOn(), machine_with_database)
        self.db.save_relation(os_a1, relations.IsOn(), machine_crusher)

        db1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.DATABASE,
            publisher='borg',
            name='queen',
        )
        db2 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.DATABASE,
            publisher='borg',
            name='queen',
        )
        self.db.save_relation(db1, relations.IsOn(), machine)
        self.db.save_relation(db2, relations.IsOn(), machine_with_database)

        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        self.db.save_relation(virtual_configuration, relations.RefersTo(), machine_with_virtualconfig)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={
                paths.compose_field(
                    paths.ConsolidatedAbstractMachine.to_software_component,
                    'type',
                ): SoftwareComponentType.OPERATING_SYSTEM,
                paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: False,
            },
            group_by_fields=['name'],
            group_by_related={
                paths.ConsolidatedAbstractMachine.to_software_component: {
                    '_fields': ['publisher', 'name'],
                    'type': SoftwareComponentType.OPERATING_SYSTEM,
                },
            },
            group_by_evidence_set=False,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        with self.subTest(
            'Consolidated abstract machines with no virtual_configuration but with the same operating system with same publisher and name',
        ):
            self.db.get(infrastructure.ConsolidatedAbstractMachine, _id__in=[machine._id, another_machine._id])

        with self.subTest('Did not consolidate the other abstract machines'):
            self.assertEqual(
                3,
                len(
                    self.db.filter(
                        infrastructure.ConsolidatedAbstractMachine,
                        _id__in=[machine_with_database._id, machine_with_virtualconfig._id, machine_crusher._id],
                    ),
                ),
            )

        machine_is_ons = self.db.filter(relations.IsOn, _to__in=[machine._id, another_machine._id])
        machine_with_virutalconfig_is_ons = self.db.filter(relations.IsOn, _to=machine_with_virtualconfig._id)
        machine_crusher_is_ons = self.db.filter(relations.IsOn, _to=machine_crusher._id)

        with self.subTest('Relations to consolidated objects are updated correctly'):
            self.assertEqual(3, len(machine_is_ons))
            self.assertEqual(1, len({is_on._to for is_on in machine_is_ons}))
            self.assertEqual(1, len(machine_with_virutalconfig_is_ons))
            self.assertEqual(1, len(machine_crusher_is_ons))

    def test_consolidate_with_group_by_nested_related_fields_and_filter_on_parent_relation(self) -> None:
        """Consolidation based on fields on object, nested related objects, and with filters on related objects.

        Consolidate objects based on values of specific fields and based on values of fields on nested related objects
        while having a filter on the parent relation.

        Before:
        ConsolidatedVirtualConfiguration x2 - Has x2 - ConsolidatedSoftwareComponent - IsOn - ConsolidatedAbstractMachine
        ConsolidatedVirtualConfiguration - Has - ConsolidatedSoftwareComponent'
        ConsolidatedVirtualConfiguration' - Has - ConsolidatedSoftwareComponent - IsOn - ConsolidatedAbstractMachine

        After:
        ConsolidatedVirtualConfiguration - Has - ConsolidatedSoftwareComponent - IsOn - ConsolidatedAbstractMachine
        ConsolidatedVirtualConfiguration - Has - ConsolidatedSoftwareComponent'
        ConsolidatedVirtualConfiguration' - Has - ConsolidatedSoftwareComponent - IsOn - ConsolidatedAbstractMachine

        """
        software_component1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='starfleet',
            name='vcenter server',
        )
        software_component2 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='starfleet',
            name='vcenter server',
        )

        self.db.save_relation(
            software_component1,
            relations.IsOn(),
            infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir'),
        )

        virtual_configuration1 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
            _reliability=80,
            cluster_name='galaxy',
            datacenter_name='spiner',
            standalone_host=True,
        )
        virtual_configuration2 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
            _reliability=50,
            cluster_name='galaxy',
            datacenter_name='spiner',
            standalone_host=True,
        )
        virtual_configuration3 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
            cluster_name='galaxy',
            datacenter_name='spiner',
            standalone_host=True,
        )
        virtual_configuration4 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
            cluster_name='galaxy',
            datacenter_name='spiner',
            standalone_host=False,
        )

        self.db.save_relation(software_component1, relations.Has(), virtual_configuration1)
        self.db.save_relation(software_component1, relations.Has(), virtual_configuration2)
        self.db.save_relation(software_component2, relations.Has(), virtual_configuration3)
        self.db.save_relation(software_component1, relations.Has(), virtual_configuration4)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedVirtualConfiguration,
            filters={
                paths.compose_field(
                    paths.ConsolidatedVirtualConfiguration.to_software_component,
                    'name',
                ): 'vcenter server',
            },
            group_by_fields=['cluster_name', 'datacenter_name', 'standalone_host'],
            group_by_related={
                paths.ConsolidatedVirtualConfiguration.to_software_component: {
                    '_fields': ['_id'],
                    paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'_fields': ['name']},
                },
            },
            group_by_evidence_set=False,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        consolidated_virtual_configurations = self.db.all(infrastructure.ConsolidatedVirtualConfiguration)
        with self.subTest(
            'Consolidated virtual_configuration with same fields and related to the same software_component and name of related abstract machine are consolidated',
        ):
            self.assertEqual(3, len(consolidated_virtual_configurations))

    def test_consolidate_group_by_evidence_set(self) -> None:
        """Consolidate objects based on rules.

        Only consolidate objects if they are from the same evidence set.

        Before:
        EvidenceSet(bashir) - Contains - EvidenceFile
        EvidenceSet(bashir) - Contains - EvidenceFile'
        EvidenceSet(crusher) - Contains - EvidenceFile''

        GvInstance - FoundIn - EvidenceFile
        VInstance - FoundIn - EvidenceFile
        VInstance - FoundIn - EvidenceFile'
        VInstance - FoundIn - EvidenceFile''
        VInstance - FoundIn - EvidenceFile''

        GvInstance - Proves - AbstractMachine
        VInstance - Proves - AbstractMachine
        VInstance - Proves - AbstractMachine
        VInstance - Proves - AbstractMachine
        VInstance - Proves - AbstractMachine

        ConsolidatedAbstractMachine - Consolidates - AbstractMachine
        ConsolidatedAbstractMachine - Consolidates - AbstractMachine
        ConsolidatedAbstractMachine - Consolidates - AbstractMachine
        ConsolidatedAbstractMachine - Consolidates - AbstractMachine
        ConsolidatedAbstractMachine - Consolidates - AbstractMachine

        GvInstance - Proves - ConsolidatedAbstractMachine
        VInstance - Proves - ConsolidatedAbstractMachine
        VInstance - Proves - ConsolidatedAbstractMachine
        VInstance - Proves - ConsolidatedAbstractMachine
        VInstance - Proves - ConsolidatedAbstractMachine

        After:
        EvidenceSet(bashir) - Contains - EvidenceFile
        EvidenceSet(bashir) - Contains - EvidenceFile'
        EvidenceSet(crusher) - Contains - EvidenceFile''

        GvInstance - FoundIn - EvidenceFile
        VInstance - FoundIn - EvidenceFile
        VInstance - FoundIn - EvidenceFile'
        VInstance - FoundIn - EvidenceFile''
        VInstance - FoundIn - EvidenceFile''

        GvInstance - Proves - AbstractMachine
        VInstance - Proves - AbstractMachine
        VInstance - Proves - AbstractMachine
        VInstance - Proves - AbstractMachine
        VInstance - Proves - AbstractMachine

        [GvInstance, VInstance x2]  - Proves x3 - ConsolidatedAbstractMachine
        VInstance x2 - Proves x2 - ConsolidatedAbstractMachine

        ConsolidatedAbstractMachine - Consolidates x3 - AbstractMachine x3
        ConsolidatedAbstractMachine - Consolidates x2 - AbstractMachine x2

        """
        evidence_set1 = files_factories.EvidenceSetFactory(path='bashir')
        evidence_set2 = files_factories.EvidenceSetFactory(path='crusher')

        evidence_file1 = files_factories.EvidenceFileFactory(name='one')
        evidence_file2 = files_factories.EvidenceFileFactory(name='two')
        evidence_file3 = files_factories.EvidenceFileFactory(name='three')

        self.db.save_relation(evidence_set1, relations.Contains(), evidence_file1)
        self.db.save_relation(evidence_set1, relations.Contains(), evidence_file2)
        self.db.save_relation(evidence_set2, relations.Contains(), evidence_file3)

        oracle_db_gv_instance1 = oracle_db_factories.GvInstanceFactory(_evidence_set_id=evidence_set1._id)
        oracle_db_v_instance1 = oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set1._id)
        oracle_db_v_instance2 = oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set1._id)
        oracle_db_v_instance3 = oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set2._id)
        oracle_db_v_instance4 = oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set2._id)

        self.db.save_relation(oracle_db_gv_instance1, relations.FoundIn(), evidence_file1)
        self.db.save_relation(oracle_db_v_instance1, relations.FoundIn(), evidence_file1)
        self.db.save_relation(oracle_db_v_instance2, relations.FoundIn(), evidence_file2)
        self.db.save_relation(oracle_db_v_instance3, relations.FoundIn(), evidence_file3)
        self.db.save_relation(oracle_db_v_instance4, relations.FoundIn(), evidence_file3)

        self.db.save_relation(
            oracle_db_gv_instance1,
            relations.Proves(),
            infrastructure_factories.AbstractMachineFactory(),
        )
        self.db.save_relation(
            oracle_db_v_instance1,
            relations.Proves(),
            infrastructure_factories.AbstractMachineFactory(),
        )
        self.db.save_relation(
            oracle_db_v_instance2,
            relations.Proves(),
            infrastructure_factories.AbstractMachineFactory(),
        )
        self.db.save_relation(
            oracle_db_v_instance3,
            relations.Proves(),
            infrastructure_factories.AbstractMachineFactory(),
        )
        self.db.save_relation(
            oracle_db_v_instance4,
            relations.Proves(),
            infrastructure_factories.AbstractMachineFactory(),
        )

        consolidation.create_consolidated()

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)

        self.assertEqual(5, len(consolidated_abstract_machines))

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=[],
            group_by_related={},
            group_by_evidence_set=True,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(2, number_of_groups)
            self.assertEqual(3, number_of_removed_objects)

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        with self.subTest('Expect all consolidated abstract machines from same evidence set to be consolidated'):
            self.assertEqual(2, len(consolidated_abstract_machines))

        proves_groups = [
            self.db.filter(relations.Proves, _to=consolidated_abstract_machines[0]._id),
            self.db.filter(relations.Proves, _to=consolidated_abstract_machines[1]._id),
        ]
        with self.subTest('Consolidated abstract machines are now proven by multiple raw data objects'):
            for proves in proves_groups:
                if len(proves) == 2:
                    self.assertCountEqual(
                        [oracle_db_v_instance3._id, oracle_db_v_instance4._id],
                        [proof._from for proof in proves],
                    )
                elif len(proves) == 3:
                    self.assertCountEqual(
                        [oracle_db_v_instance1._id, oracle_db_gv_instance1._id, oracle_db_v_instance2._id],
                        [proof._from for proof in proves],
                    )
                else:  # pragma: no cover
                    self.fail(msg='Unexpected amount of proves')

    def test_consolidate_group_by_collection_id(self) -> None:
        """Consolidate objects based on rules.

        Only consolidate objects if the evidence sets have the same collection id.

        """
        evidence_set1 = files_factories.EvidenceSetFactory(collection_id='federation')
        evidence_set2 = files_factories.EvidenceSetFactory(collection_id='federation')
        evidence_set3 = files_factories.EvidenceSetFactory(collection_id='dominion')

        evidence_file1 = files_factories.EvidenceFileFactory()
        evidence_file2 = files_factories.EvidenceFileFactory()
        evidence_file3 = files_factories.EvidenceFileFactory()

        self.db.save_relation(evidence_set1, relations.Contains(), evidence_file1)
        self.db.save_relation(evidence_set2, relations.Contains(), evidence_file2)
        self.db.save_relation(evidence_set3, relations.Contains(), evidence_file3)

        oracle_db_v_instance1 = oracle_db_factories.VInstanceFactory(_collection_id='federation')
        oracle_db_v_instance2 = oracle_db_factories.VInstanceFactory(_collection_id='federation')
        oracle_db_v_instance3 = oracle_db_factories.VInstanceFactory(_collection_id='dominion')

        self.db.save_relation(oracle_db_v_instance1, relations.FoundIn(), evidence_file1)
        self.db.save_relation(oracle_db_v_instance2, relations.FoundIn(), evidence_file2)
        self.db.save_relation(oracle_db_v_instance3, relations.FoundIn(), evidence_file3)

        self.db.save_relation(
            oracle_db_v_instance1,
            relations.Proves(),
            infrastructure_factories.AbstractMachineFactory(),
        )
        self.db.save_relation(
            oracle_db_v_instance2,
            relations.Proves(),
            infrastructure_factories.AbstractMachineFactory(),
        )
        self.db.save_relation(
            oracle_db_v_instance3,
            relations.Proves(),
            infrastructure_factories.AbstractMachineFactory(),
        )

        consolidation.create_consolidated()

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)

        self.assertEqual(3, len(consolidated_abstract_machines))

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=[],
            group_by_related={},
            group_by_evidence_set=False,
            group_by_collection_id=True,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        with self.subTest('Expect all consolidated abstract machines with matching collection id to be consolidated'):
            self.assertEqual(2, len(consolidated_abstract_machines))

    def test_consolidate_with_nonconflicting_fields(self) -> None:
        """Consolidate objects only if the chosen fields are not conflicting in any of the objects."""
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir', domain_name=None)
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir', domain_name='defiant')
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir', domain_name='ds9')

        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher', domain_name=None)
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher', domain_name='enterprise')
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher', domain_name='enterprise')

        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='mccoy', domain_name=None)
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='mccoy', domain_name='enterprise')
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='mccoy', domain_name=None)

        infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='emh',
            domain_name=None,
            _conflicts=['domain_name'],
        )
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='emh', domain_name=None)
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='emh', domain_name='voyager')

        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bones', domain_name='enterprise')
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bones', domain_name='enterprise')
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bones', domain_name='franklin')

        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='phlox', domain_name=None)
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='phlox', domain_name=None)
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='phlox', domain_name=None)

        infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='pulaski',
            domain_name=None,
            _conflicts=['domain_name'],
        )
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='pulaski', domain_name='enterprise')
        infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='pulaski',
            domain_name='enterprise',
            _conflicts=['domain_name'],
        )

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=['name'],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
            nonconflicting_fields=['domain_name'],
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(3, number_of_groups)
            self.assertEqual(6, number_of_removed_objects)

        with self.subTest('Do not consolidate bashir due to conflicting domain_name'):
            consolidated_bashir = self.db.filter(infrastructure.ConsolidatedAbstractMachine, name='bashir')
            self.assertEqual(3, len(consolidated_bashir))

        with self.subTest('Single consolidated abstract machine with name crusher (two matching, one None)'):
            consolidated_crusher = self.db.get(infrastructure.ConsolidatedAbstractMachine, name='crusher')
            self.assertEqual('enterprise', consolidated_crusher.domain_name)

        with self.subTest('Single consolidated abstract machine with name mccoy (one domain_name, two None)'):
            consolidated_mccoy = self.db.get(infrastructure.ConsolidatedAbstractMachine, name='mccoy')
            self.assertEqual('enterprise', consolidated_mccoy.domain_name)

        with self.subTest('Do not consolidate emh due to existing conflict on one object'):
            consolidated_emh = self.db.filter(infrastructure.ConsolidatedAbstractMachine, name='emh')
            self.assertEqual(3, len(consolidated_emh))

        with self.subTest('Do not consolidate bones due to conflicting domain_name on one object'):
            consolidated_bones = self.db.filter(infrastructure.ConsolidatedAbstractMachine, name='bones')
            self.assertEqual(3, len(consolidated_bones))

        with self.subTest('Single consolidated abstract machine with name phlox (no domain name populated)'):
            consolidated_phlox = self.db.get(infrastructure.ConsolidatedAbstractMachine, name='phlox')
            self.assertIsNone(consolidated_phlox.domain_name)

        with self.subTest('Do not consolidate pulaski due to existing unresolved conflict on domain_name'):
            consolidated_pulaski = self.db.filter(infrastructure.ConsolidatedAbstractMachine, name='pulaski')
            self.assertEqual(3, len(consolidated_pulaski))

    def test_consolidate_with_nonconflicting_related_fields(self) -> None:
        """Consolidate objects only if the chosen fields of related objects are not conflicting."""
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir')
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir')
        abstract_machine3 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir')

        virtual_configuration1 = infrastructure.ConsolidatedVirtualConfiguration(cluster_name='universe')
        virtual_configuration2 = infrastructure.ConsolidatedVirtualConfiguration(cluster_name='galaxy')
        virtual_configuration3 = infrastructure.ConsolidatedVirtualConfiguration(cluster_name=None)

        self.db.save_relation(virtual_configuration1, relations.RefersTo(), abstract_machine1)
        self.db.save_relation(virtual_configuration2, relations.RefersTo(), abstract_machine2)
        self.db.save_relation(virtual_configuration3, relations.RefersTo(), abstract_machine3)

        abstract_machine4 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher')
        abstract_machine5 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher')
        abstract_machine6 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher')

        virtual_configuration4 = infrastructure.ConsolidatedVirtualConfiguration(cluster_name='universe')
        virtual_configuration5 = infrastructure.ConsolidatedVirtualConfiguration(cluster_name='universe')
        virtual_configuration6 = infrastructure.ConsolidatedVirtualConfiguration(cluster_name=None)

        self.db.save_relation(virtual_configuration4, relations.RefersTo(), abstract_machine4)
        self.db.save_relation(virtual_configuration5, relations.RefersTo(), abstract_machine5)
        self.db.save_relation(virtual_configuration6, relations.RefersTo(), abstract_machine6)

        abstract_machine7 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='mccoy')
        abstract_machine8 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='mccoy')
        abstract_machine9 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='mccoy')

        virtual_configuration7 = infrastructure.ConsolidatedVirtualConfiguration(cluster_name='universe')
        virtual_configuration8 = infrastructure.ConsolidatedVirtualConfiguration(cluster_name='universe')
        virtual_configuration9 = infrastructure.ConsolidatedVirtualConfiguration(
            cluster_name='galaxy',
            _conflicts=['cluster_name'],
        )

        self.db.save_relation(virtual_configuration7, relations.RefersTo(), abstract_machine7)
        self.db.save_relation(virtual_configuration8, relations.RefersTo(), abstract_machine8)
        self.db.save_relation(virtual_configuration9, relations.RefersTo(), abstract_machine9)

        abstract_machine10 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='spock')
        abstract_machine11 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='spock')
        abstract_machine12 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='spock')

        virtual_configuration10 = infrastructure.ConsolidatedVirtualConfiguration(cluster_name='universe')
        virtual_configuration11 = infrastructure.ConsolidatedVirtualConfiguration(cluster_name='universe')
        virtual_configuration12 = infrastructure.ConsolidatedVirtualConfiguration(
            cluster_name='universe',
            _conflicts=['standalone_host'],
        )

        self.db.save_relation(virtual_configuration10, relations.RefersTo(), abstract_machine10)
        self.db.save_relation(virtual_configuration11, relations.RefersTo(), abstract_machine11)
        self.db.save_relation(virtual_configuration12, relations.RefersTo(), abstract_machine12)

        abstract_machine16 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='chekov')
        abstract_machine17 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='chekov')
        abstract_machine18 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='chekov')

        virtual_configuration16 = infrastructure.ConsolidatedVirtualConfiguration(cluster_name='universe')
        virtual_configuration17 = infrastructure.ConsolidatedVirtualConfiguration(cluster_name='universe')
        virtual_configuration18 = infrastructure.ConsolidatedVirtualConfiguration(
            cluster_name=None,
            _conflicts=['cluster_name'],
        )

        self.db.save_relation(virtual_configuration16, relations.RefersTo(), abstract_machine16)
        self.db.save_relation(virtual_configuration17, relations.RefersTo(), abstract_machine17)
        self.db.save_relation(virtual_configuration18, relations.RefersTo(), abstract_machine18)

        source19 = oracle_db_factories.VInstanceFactory(host_name='emh')
        source20 = oracle_db_factories.VInstanceFactory(host_name='emh')
        source21 = oracle_db_factories.VInstanceFactory(host_name=None)

        abstract_machine19 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='emh')
        abstract_machine20 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='emh')
        abstract_machine21 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='emh')

        self.db.save_relation(source19, relations.Proves(), abstract_machine19)
        self.db.save_relation(source20, relations.Proves(), abstract_machine20)
        self.db.save_relation(source21, relations.Proves(), abstract_machine21)

        source22 = oracle_db_factories.VInstanceFactory(host_name='bones')
        source23 = oracle_db_factories.VInstanceFactory(host_name='mccoy')
        source24 = oracle_db_factories.VInstanceFactory(host_name=None)

        abstract_machine22 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bones')
        abstract_machine23 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bones')
        abstract_machine24 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bones')

        self.db.save_relation(source22, relations.Proves(), abstract_machine22)
        self.db.save_relation(source23, relations.Proves(), abstract_machine23)
        self.db.save_relation(source24, relations.Proves(), abstract_machine24)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=['name'],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
            nonconflicting_fields=None,
            nonconflicting_related_fields={
                paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                    'cluster_name',
                    'datacenter_name',
                ],
                paths.raw_proves_from(oracle_db.VInstance): ['host_name'],
            },
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(3, number_of_groups)
            self.assertEqual(6, number_of_removed_objects)

        with self.subTest('Do not consolidate bashir due to conflicting cluster_name in related objects'):
            consolidated_bashir = self.db.filter(infrastructure.ConsolidatedAbstractMachine, name='bashir')
            self.assertEqual(3, len(consolidated_bashir))

        with self.subTest(
            'Single consolidated abstract machine with name crusher (no conflicts in cluster_name field in related objects)',
        ):
            self.db.get(infrastructure.ConsolidatedAbstractMachine, name='crusher')

        with self.subTest('Do not consolidate mccoy due to related object cluster_name conflict in related objects'):
            consolidated_mccoy = self.db.filter(infrastructure.ConsolidatedAbstractMachine, name='mccoy')
            self.assertEqual(3, len(consolidated_mccoy))

        with self.subTest(
            'Single consolidated abstract machine with name spock (standalone_host conflict of related object is not in nonconflicting_related_fields)',
        ):
            self.db.get(infrastructure.ConsolidatedAbstractMachine, name='spock')

        with self.subTest(
            'Do not consolidate chekov due to related object cluster_name unresolved conflict in related objects',
        ):
            consolidated_chekov = self.db.filter(infrastructure.ConsolidatedAbstractMachine, name='chekov')
            self.assertEqual(3, len(consolidated_chekov))

        with self.subTest('Single consolidated abstract machine with name emh'):
            self.db.get(infrastructure.ConsolidatedAbstractMachine, name='emh')

        with self.subTest('Do not consolidate bones due to related VInstance has conflicting host_name'):
            consolidated_bones = self.db.filter(infrastructure.ConsolidatedAbstractMachine, name='bones')
            self.assertEqual(3, len(consolidated_bones))

    def test_consolidate_only_pairs(self) -> None:
        """Consolidate objects only if the groups to consolidate consist of two objects."""
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir', domain_name=None)
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir', domain_name='defiant')
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir', domain_name='ds9')

        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher', domain_name=None)
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher', domain_name='enterprise')

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=['name'],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=True,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        with self.subTest('Single consolidated abstract machine with name crusher'):
            consolidated_crusher = self.db.get(infrastructure.ConsolidatedAbstractMachine, name='crusher')
            self.assertEqual('enterprise', consolidated_crusher.domain_name)

        with self.subTest('Did not consolidate bashir'):
            consolidated_bashir = self.db.filter(infrastructure.ConsolidatedAbstractMachine, name='bashir')
            self.assertEqual(3, len(consolidated_bashir))

    def test_consolidate_only_pairs_without_conflicts(self) -> None:
        """Consolidate objects only if the groups to consolidate consist of two objects."""
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir', domain_name='defiant')
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir', domain_name='ds9')

        infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='emh',
            domain_name=None,
            _conflicts=['domain_name'],
            _reliability_per_field={'domain_name': 10},
        )
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='emh', domain_name='voyager')

        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher', domain_name=None)
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='crusher', domain_name='enterprise')

        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='mccoy', domain_name='enterprise')
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='mccoy', domain_name='enterprise')

        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='phlox', domain_name=None)
        infrastructure_factories.ConsolidatedAbstractMachineFactory(name='phlox', domain_name=None)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=['name'],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=True,
            nonconflicting_fields=['domain_name'],
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(3, number_of_groups)
            self.assertEqual(3, number_of_removed_objects)

        with self.subTest('Did not consolidate bashir because of conflict'):
            consolidated_bashir = self.db.filter(infrastructure.ConsolidatedAbstractMachine, name='bashir')
            self.assertEqual(2, len(consolidated_bashir))

        with self.subTest('Did not consolidate emh because of existing conflict'):
            consolidated_emh = self.db.filter(infrastructure.ConsolidatedAbstractMachine, name='emh')
            self.assertEqual(2, len(consolidated_emh))

        with self.subTest('Single consolidated abstract machine with name crusher'):
            consolidated_crusher = self.db.get(infrastructure.ConsolidatedAbstractMachine, name='crusher')
            self.assertEqual('enterprise', consolidated_crusher.domain_name)

        with self.subTest('Single consolidated abstract machine with name mccoy (two domain names equal)'):
            consolidated_mccoy = self.db.get(infrastructure.ConsolidatedAbstractMachine, name='mccoy')
            self.assertEqual('enterprise', consolidated_mccoy.domain_name)

        with self.subTest('Single consolidated abstract machine with name phlox (two domain names None)'):
            consolidated_phlox = self.db.get(infrastructure.ConsolidatedAbstractMachine, name='phlox')
            self.assertIsNone(consolidated_phlox.domain_name)

    def test_object_with_highest_reliability_is_kept(self) -> None:
        """Consolidated object has highest reliability from objects is consolidates.

        Before:
        ConsolidatedAbstractMachine(57) - Consolidates - AbstractMachine(57)
        ConsolidatedAbstractMachine(15) - Consolidates - AbstractMachine(15)
        ConsolidatedAbstractMachine(39) - Consolidates - AbstractMachine(39)

        After:
        ConsolidatedAbstractMachine(57) - Consolidates x3 - AbstractMachine(57, 15, 39) x3

        """
        self.db.save(infrastructure.AbstractMachine(name='bashir', domain_name='crusher', _reliability=57))
        self.db.save(infrastructure.AbstractMachine(name='bashir', number_of_logical_processors=1, _reliability=15))
        self.db.save(infrastructure.AbstractMachine(name='bashir', ip_address='127.0.0.1', _reliability=39))
        consolidation.create_consolidated()

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=['name'],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(2, number_of_removed_objects)

        consolidated_abstract_machine = self.db.get(infrastructure.ConsolidatedAbstractMachine)

        with self.subTest('Consolidated abstract machine retains values of highest reliability'):
            self.assertEqual(57, consolidated_abstract_machine._reliability)
            self.assertEqual('bashir', consolidated_abstract_machine.name)
            self.assertEqual('crusher', consolidated_abstract_machine.domain_name)
        with self.subTest('Consolidated abstract machine does get augmented with fields from other objects'):
            self.assertEqual(1, consolidated_abstract_machine.number_of_logical_processors)
            self.assertEqual('127.0.0.1', consolidated_abstract_machine.ip_address)

        consolidates = self.db.filter(relations.Consolidates, _from=consolidated_abstract_machine._id)
        with self.subTest('All Consolidates relations point to the kept abstract machine'):
            self.assertEqual(3, len(consolidates))

    def test_conflicts_is_set_if_conflicts_are_detected(self) -> None:
        """List of fields with conflicts are tracked.

        Before:
        ConsolidatedAbstractMachine(bashir, 50) - Consolidates - AbstractMachine(bashir, 50)
        ConsolidatedAbstractMachine(crusher, 30) - Consolidates - AbstractMachine(crusher, 30)

        After:
        ConsolidatedAbstractMachine(bashir, 50) - Consolidates x2 - AbstractMachine([bashir, crusher], [50, 30]) x2

        """
        self.db.save(infrastructure.AbstractMachine(name='bashir', number_of_logical_processors=1, _reliability=50))
        self.db.save(infrastructure.AbstractMachine(name='crusher', number_of_logical_processors=1, _reliability=30))
        consolidation.create_consolidated()

        # No conflicts before consolidation
        self.assertFalse(
            any(
                consolidated_abstract_machine._conflicts
                for consolidated_abstract_machine in self.db.all(infrastructure.ConsolidatedAbstractMachine)
            ),
        )

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=['number_of_logical_processors'],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        consolidated_abstract_machine = self.db.get(infrastructure.ConsolidatedAbstractMachine)

        with self.subTest('Consolidated abstract machine retains values of highest reliability'):
            self.assertEqual(50, consolidated_abstract_machine._reliability)
            self.assertEqual('bashir', consolidated_abstract_machine.name)
            self.assertEqual(['name'], consolidated_abstract_machine._conflicts)

        consolidates = self.db.filter(relations.Consolidates, _from=consolidated_abstract_machine._id)
        with self.subTest('All Consolidates relations point to the kept abstract machine'):
            self.assertEqual(2, len(consolidates))

    def test_conflicts_from_keeper_persist_even_if_no_new_conflicts(self) -> None:
        """Conflicts from highest reliability object from previous consolidations persist.

        Before:
        ConsolidatedAbstractMachine(bashir, 50, _conflicts=['name']) - Consolidates - AbstractMachine(bashir, 50)
        ConsolidatedAbstractMachine(bashir, 30, _conflicts=[]) - Consolidates - AbstractMachine(bashir, 30)

        After:
        ConsolidatedAbstractMachine(bashir, 50, _conflicts=['name']) - Consolidates x2 - AbstractMachine(bashir, [50, 30]) x2

        """
        machine_with_conflicts = infrastructure.AbstractMachine(name='bashir', _reliability=50)
        self.db.save(machine_with_conflicts)
        self.db.save(infrastructure.AbstractMachine(name='bashir', _reliability=30))
        consolidation.create_consolidated()

        consolidated_id_to_keep = f'consolidated_{machine_with_conflicts._id}'

        # Set _conflicts before consolidation
        self.db.update(consolidated_id_to_keep, {'_conflicts': ['name']})

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=['name'],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        consolidated_abstract_machine = self.db.get(infrastructure.ConsolidatedAbstractMachine)

        with self.subTest('Consolidated abstract machine retains values of highest reliability'):
            self.assertEqual(50, consolidated_abstract_machine._reliability)
            self.assertEqual('bashir', consolidated_abstract_machine.name)
            self.assertEqual(['name'], consolidated_abstract_machine._conflicts)

        consolidates = self.db.filter(relations.Consolidates, _from=consolidated_abstract_machine._id)
        with self.subTest('All Consolidates relations point to the kept abstract machine'):
            self.assertEqual(2, len(consolidates))

    def test_conflicts_from_discarded_persist_even_if_no_new_conflicts(self) -> None:
        """Conflicts from lower reliability object from previous consolidations persist.

        Before:
        ConsolidatedAbstractMachine(bashir, 50, _conflicts=[]) - Consolidates - AbstractMachine(bashir, 50)
        ConsolidatedAbstractMachine(bashir, 30, _conflicts=['name']) - Consolidates - AbstractMachine(bashir, 30)

        After:
        ConsolidatedAbstractMachine(bashir, 50, _conflicts=['name']) - Consolidates x2 - AbstractMachine(bashir, [50, 30]) x2

        """
        self.db.save(infrastructure.AbstractMachine(name='bashir', _reliability=50))
        machine_with_conflict = infrastructure.AbstractMachine(name='bashir', _reliability=30)
        self.db.save(machine_with_conflict)
        consolidation.create_consolidated()

        consolidated_id_with_conflict = f'consolidated_{machine_with_conflict._id}'

        # Set has conflicts before consolidation
        self.db.update(consolidated_id_with_conflict, {'_conflicts': ['name']})

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=['name'],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        consolidated_abstract_machine = self.db.get(infrastructure.ConsolidatedAbstractMachine)

        with self.subTest('Consolidated abstract machine retains values of highest reliability'):
            self.assertEqual(50, consolidated_abstract_machine._reliability)
            self.assertEqual('bashir', consolidated_abstract_machine.name)
            self.assertEqual(['name'], consolidated_abstract_machine._conflicts)

        consolidates = self.db.filter(relations.Consolidates, _from=consolidated_abstract_machine._id)
        with self.subTest('All Consolidates relations point to the kept abstract machine'):
            self.assertEqual(2, len(consolidates))

    def test_multiple_consolidations_wrong_value_is_kept(self) -> None:
        """Ensure most reliable value is kept if more reliable has no value for a field.

        Before:
        ConsolidatedAbstractMachine(None, 90)
        ConsolidatedAbstractMachine(bashir, 50)
        ConsolidatedAbstractMachine(crusher, 30)

        After:
        ConsolidatedAbstractMachine(bashir, 90)

        """
        self.db.save(infrastructure.ConsolidatedAbstractMachine(domain_name='medbay', _reliability=90))
        self.db.save(infrastructure.ConsolidatedAbstractMachine(name='bashir', _reliability=50))
        self.db.save(infrastructure.ConsolidatedAbstractMachine(name='crusher', _reliability=30))

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={'_reliability__in': [30, 90]},
            group_by_fields=[],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
        )

        self.assertEqual(1, number_of_groups)
        self.assertEqual(1, number_of_removed_objects)

        consolidated_abstract_machine = self.db.get(infrastructure.ConsolidatedAbstractMachine, _reliability=90)
        self.assertEqual('crusher', consolidated_abstract_machine.name)
        self.assertEqual([], consolidated_abstract_machine._conflicts)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=[],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        consolidated_abstract_machine = self.db.get(infrastructure.ConsolidatedAbstractMachine)

        with self.subTest('Has a conflict'):
            self.assertEqual(['name'], consolidated_abstract_machine._conflicts)

        with self.subTest('Most reliable name is kept'):
            self.assertEqual('bashir', consolidated_abstract_machine.name)

    def _consolidate_machines(
        self,
        records: list[dict[str, int | str]],
    ) -> list[infrastructure.ConsolidatedAbstractMachine]:
        for record in records:
            self.db.save(infrastructure.ConsolidatedAbstractMachine(**record))

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_group_by(
            infrastructure.ConsolidatedAbstractMachine,
            filters={},
            group_by_fields=[],
            group_by_related={},
            group_by_evidence_set=False,
            only_pairs=False,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(len(records) - 1, number_of_removed_objects)

        return self.db.all(infrastructure.ConsolidatedAbstractMachine)

    def assert_dict_contains_subset(self, superset_dict: dict[str, Any], subset_dict: dict[str, Any]) -> None:
        self.assertEqual({**superset_dict, **subset_dict}, superset_dict)

    def test_merged_object_after_consolidation(self) -> None:
        with self.subTest('Equal non-highest reliability is marked as conflict'):
            consolidated = self._consolidate_machines(
                [
                    {'_reliability': 90, 'name': 'bashir'},
                    {'_reliability': 50, 'name': 'bashir', 'number_of_logical_processors': 4},
                    {'_reliability': 50, 'name': 'bashir', 'number_of_logical_processors': 8},
                ],
            )
            self.assertEqual(1, len(consolidated))
            self.assert_dict_contains_subset(
                consolidated[0].dict(),
                {
                    '_reliability': 90,
                    '_conflicts': ['number_of_logical_processors'],
                    'name': 'bashir',
                },
            )
            self.assertIsNone(consolidated[0].number_of_logical_processors)
        self.db.clear_collection(infrastructure.ConsolidatedAbstractMachine.__table__)

        with self.subTest('Non-conflicting augmenting attributes are added'):
            consolidated = self._consolidate_machines(
                [
                    {'_reliability': 90, 'name': 'bashir'},
                    {'_reliability': 50, 'name': 'bashir', 'number_of_logical_processors': 8},
                    {'_reliability': 50, 'name': 'bashir', 'number_of_logical_processors': 8},
                ],
            )
            self.assertEqual(1, len(consolidated))
            self.assert_dict_contains_subset(
                consolidated[0].dict(),
                {
                    '_reliability': 90,
                    'name': 'bashir',
                    'number_of_logical_processors': 8,
                },
            )
        self.db.clear_collection(infrastructure.ConsolidatedAbstractMachine.__table__)

        with self.subTest('Most-reliable augmenting attributes are not added'):
            consolidated = self._consolidate_machines(
                [
                    {'_reliability': 90, 'name': 'bashir'},
                    {'_reliability': 50, 'name': 'bashir', 'number_of_logical_processors': 4},
                    {'_reliability': 20, 'name': 'bashir', 'number_of_logical_processors': 8},
                ],
            )
            self.assertEqual(1, len(consolidated))
            self.assert_dict_contains_subset(
                consolidated[0].dict(),
                {
                    '_reliability': 90,
                    'name': 'bashir',
                    'number_of_logical_processors': 4,
                },
            )
        self.db.clear_collection(infrastructure.ConsolidatedAbstractMachine.__table__)

        with self.subTest('Most-reliable conflicting attribute is added but marked as conflicting'):
            consolidated = self._consolidate_machines(
                [
                    {'_reliability': 90, 'name': 'bashir', 'number_of_logical_processors': 16},
                    {'_reliability': 40, 'name': 'bashir', 'number_of_logical_processors': 4},
                    {'_reliability': 20, 'name': 'bashir', 'number_of_logical_processors': 8},
                ],
            )
            self.assertEqual(1, len(consolidated))
            self.assert_dict_contains_subset(
                consolidated[0].dict(),
                {
                    '_reliability': 90,
                    '_conflicts': ['number_of_logical_processors'],
                    'name': 'bashir',
                    'number_of_logical_processors': 16,
                },
            )
        self.db.clear_collection(infrastructure.ConsolidatedAbstractMachine.__table__)


class ConsolidateOriginDestinationTest(ArangoZaeTestCase):
    def test_consolidate_ghosts(self) -> None:
        """Consolidate ghost object via the evidence set.

        Consolidate a ghost from a specific source with the actual object from
        a different source, but from the same evidence set.

        Before:
        VInstance - Proves - ConsolidatedAbstractMachine(ghost)
        GvInstance - Proves - ConsolidatedAbstractMachine

        After:
        GvInstance - Proves - ConsolidatedAbstractMachine
        VInstance - Proves - ConsolidatedAbstractMachine

        """
        evidence_set = files_factories.EvidenceSetFactory()
        reference_key = {'name': 'bashir'}

        ghost_source = oracle_db.VInstance(_evidence_set_id=evidence_set._id, _reference_key=reference_key)
        actual_source = oracle_db.GvInstance(_evidence_set_id=evidence_set._id, _reference_key=reference_key)

        # Do not use factory for the ghost to keep fields empty
        ghost_abstract_machine = infrastructure.ConsolidatedAbstractMachine(_reliability=0)
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(_reliability=50)

        self.db.save_relation(ghost_source, relations.Proves(), ghost_abstract_machine)
        self.db.save_relation(actual_source, relations.Proves(), abstract_machine)

        # Other ghosts which should not be part of the consolidation
        # Different origin source
        other_ghost_source = oracle_db.VDataguardConfig(_evidence_set_id=evidence_set._id, _reference_key=reference_key)
        other_ghost_abstract_machine = infrastructure.ConsolidatedAbstractMachine(_reliability=0)
        self.db.save_relation(other_ghost_source, relations.Proves(), other_ghost_abstract_machine)

        # Different reference key
        other_ghost_source = oracle_db.VInstance(_evidence_set_id=evidence_set._id, _reference_key={'name': 'crusher'})
        other_ghost_abstract_machine = infrastructure.ConsolidatedAbstractMachine(_reliability=0)
        self.db.save_relation(other_ghost_source, relations.Proves(), other_ghost_abstract_machine)

        # Different evidence set
        other_evidence_set = files_factories.EvidenceSetFactory()
        other_ghost_source = oracle_db.VInstance(_evidence_set_id=other_evidence_set._id, _reference_key=reference_key)
        other_ghost_abstract_machine = infrastructure.ConsolidatedAbstractMachine(_reliability=0)
        self.db.save_relation(other_ghost_source, relations.Proves(), other_ghost_abstract_machine)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_origin_destination(
            model_class=infrastructure.ConsolidatedAbstractMachine,
            origin_source=oracle_db.VInstance,
            origin_filters={
                '_reliability': 0,
            },
            destination_source=oracle_db.GvInstance,
            destination_filters={
                '_reliability__ne': 0,
            },
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        consolidated_abstract_machine = self.db.get(
            infrastructure.ConsolidatedAbstractMachine,
            _id__in=[ghost_abstract_machine._id, abstract_machine._id],
        )

        with self.subTest('Consolidated ghost abstract machine with the actual abstract machine'):
            self.assertEqual(50, consolidated_abstract_machine._reliability)
            self.assertIsNotNone(consolidated_abstract_machine.name)
            self.assertIsNotNone(consolidated_abstract_machine.domain_name)
            self.assertIsNotNone(consolidated_abstract_machine.number_of_logical_processors)
            self.assertIsNotNone(consolidated_abstract_machine.ip_address)

        proves = self.db.filter(relations.Proves, _to=consolidated_abstract_machine._id)
        with self.subTest('Proves relations are updated to go from consolidated object to both sources'):
            self.assertEqual(2, len(proves))
            self.assertCountEqual(
                [ghost_source._id, actual_source._id],
                [proof._from for proof in proves],
            )

    def test_origin_destination_multiple_sources(self) -> None:
        """Consolidate objects when the destination has multiple reference keys and evidence set ids.

        Consider all evidence set ids and reference key combinations for each destination object

        """
        evidence_set = files_factories.EvidenceSetFactory()
        number_of_sources = 4

        for n in range(number_of_sources):
            origin_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
            origin_source = oracle_db.VInstance(_evidence_set_id=evidence_set._id, _reference_key={'n': str(n)})
            self.db.save_relation(origin_source, relations.Proves(), origin_abstract_machine)

        destination_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        for n in range(number_of_sources):
            destination_source = oracle_db.GvInstance(_evidence_set_id=evidence_set._id, _reference_key={'n': str(n)})
            self.db.save_relation(destination_source, relations.Proves(), destination_abstract_machine)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_origin_destination(
            model_class=infrastructure.ConsolidatedAbstractMachine,
            origin_source=oracle_db.VInstance,
            destination_source=oracle_db.GvInstance,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(number_of_sources, number_of_removed_objects)

        with self.subTest('Expect one remaining abstract machine'):
            self.db.get(infrastructure.ConsolidatedAbstractMachine)

    def test_origin_multiple_destination(self) -> None:
        """Consolidate objects when there are multiple destinations possible.

        Consolidate origins to the first (random) destination, leave other destinations unchanged.

        """
        evidence_set = files_factories.EvidenceSetFactory()
        reference_key = {'name': 'bashir'}
        grouper = {'_evidence_set_id': evidence_set._id, '_reference_key': reference_key}

        origin_source = oracle_db.VInstance(**grouper)
        origin_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(origin_source, relations.Proves(), origin_abstract_machine)

        number_of_destinations = 5
        destination_sources = oracle_db_factories.GvInstanceFactory.create_batch(size=number_of_destinations, **grouper)
        destination_abstract_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory.create_batch(
            size=number_of_destinations,
        )
        for source, abstract_machine in zip(destination_sources, destination_abstract_machines, strict=True):
            self.db.save_relation(source, relations.Proves(), abstract_machine)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_origin_destination(
            model_class=infrastructure.ConsolidatedAbstractMachine,
            origin_source=oracle_db.VInstance,
            destination_source=oracle_db.GvInstance,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        self.assertEqual(number_of_destinations, len(abstract_machines))

    def test_origin_destination_only_pairs(self) -> None:
        """Consolidate objects when there is a single eligible destination with only pairs.

        With only_pairs enabled there must be unique destinations per evidence set id
        and reference key combination, if there are multiple it will be excluded.

        First we try to consolidate to a destination for which there are multiple, so nothing
        should happen.

        Then to a destination for which there is only a single one, consolidating the origin with it.

        """
        evidence_set = files_factories.EvidenceSetFactory()
        reference_key = {'name': 'bashir'}
        grouper = {'_evidence_set_id': evidence_set._id, '_reference_key': reference_key}

        origin_source = oracle_db.VInstance(**grouper)
        origin_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(origin_source, relations.Proves(), origin_abstract_machine)

        # Multiple destinations for GvParameter source
        number_of_destinations = 5
        destination_sources = oracle_db_factories.GvParameterFactory.create_batch(
            size=number_of_destinations,
            **grouper,
        )
        destination_abstract_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory.create_batch(
            size=number_of_destinations,
        )
        for source, abstract_machine in zip(destination_sources, destination_abstract_machines, strict=True):
            self.db.save_relation(source, relations.Proves(), abstract_machine)

        # Single destination for GvInstance source
        destination_source = oracle_db_factories.GvInstanceFactory(**grouper)
        destination_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(destination_source, relations.Proves(), destination_abstract_machine)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_origin_destination(
            model_class=infrastructure.ConsolidatedAbstractMachine,
            origin_source=oracle_db.VInstance,
            destination_source=oracle_db.GvParameter,
            only_pairs=True,
        )

        self.assertEqual(0, number_of_groups)
        self.assertEqual(0, number_of_removed_objects)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_origin_destination(
            model_class=infrastructure.ConsolidatedAbstractMachine,
            origin_source=oracle_db.VInstance,
            destination_source=oracle_db.GvInstance,
            only_pairs=True,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        self.assertEqual(number_of_destinations + 1, len(abstract_machines))

    def test_origin_destination_with_multiple_destination_sources_only_pairs(self) -> None:
        """Consolidate objects when there is a single eligible destination with only pairs.

        With only_pairs enabled there must be unique destinations per evidence set id
        and reference key combination, if there are multiple it will be excluded.

        Try to consolidate to a single destination for which there are multiple sources.
        This should work, the destination is unique.

        """
        evidence_set = files_factories.EvidenceSetFactory()
        reference_key = {'name': 'bashir'}
        grouper = {'_evidence_set_id': evidence_set._id, '_reference_key': reference_key}

        origin_source = oracle_db.VInstance(**grouper)
        origin_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(origin_source, relations.Proves(), origin_abstract_machine)

        # Single destination with multiple GvParameter sources
        number_of_destinations = 5
        destination_sources = oracle_db_factories.GvParameterFactory.create_batch(
            size=number_of_destinations,
            **grouper,
        )
        destination_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        for source in destination_sources:
            self.db.save_relation(source, relations.Proves(), destination_abstract_machine)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_origin_destination(
            model_class=infrastructure.ConsolidatedAbstractMachine,
            origin_source=oracle_db.VInstance,
            destination_source=oracle_db.GvParameter,
            only_pairs=True,
        )

        self.assertEqual(1, number_of_groups)
        self.assertEqual(1, number_of_removed_objects)

        self.db.get(infrastructure.ConsolidatedAbstractMachine)

    def test_multiple_origin_destination(self) -> None:
        """Consolidate objects with one of the possible origins to one with the destination.

        Both ConsolidatedDatabase objects have one of the origins.

        """
        evidence_set = files_factories.EvidenceSetFactory()

        database_source = oracle_db_factories.VDatabaseFactory(_evidence_set_id=evidence_set._id)
        containers_source = oracle_db_factories.VContainersFactory(_evidence_set_id=evidence_set._id)
        destination_source = oracle_db_factories.GvInstanceFactory(_evidence_set_id=evidence_set._id)

        database1 = infrastructure_factories.ConsolidatedDatabaseFactory()
        database2 = infrastructure_factories.ConsolidatedDatabaseFactory()
        database3 = infrastructure_factories.ConsolidatedDatabaseFactory()

        self.db.save_relation(database_source, relations.Proves(), database1)
        self.db.save_relation(containers_source, relations.Proves(), database2)
        self.db.save_relation(destination_source, relations.Proves(), database3)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_origin_destination(
            model_class=infrastructure.ConsolidatedDatabase,
            origin_source=[oracle_db.VDatabase, oracle_db.VContainers, oracle_db.VInstance],
            destination_source=oracle_db.GvInstance,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(2, number_of_removed_objects)

        database = self.db.get(infrastructure.ConsolidatedDatabase)
        self.assertIn(database, [database1, database2, database3])

    def test_ambiguous_origin_destination(self) -> None:
        """Consolidate objects which can reach each other via the same source.

        Both ConsolidatedDatabase objects can be the origin and destination.
        These should be consolidated only once, one being kept at random.

        """
        evidence_set = files_factories.EvidenceSetFactory()
        reference_key = {'name': 'bashir'}

        source = oracle_db_factories.VDatabaseFactory(_evidence_set_id=evidence_set._id, _reference_key=reference_key)
        database1 = infrastructure_factories.ConsolidatedDatabaseFactory(_reliability=9)
        database2 = infrastructure_factories.ConsolidatedDatabaseFactory(_reliability=1701)

        self.db.save_relation(source, relations.Proves(), database1)
        self.db.save_relation(source, relations.Proves(), database2)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_origin_destination(
            model_class=infrastructure.ConsolidatedDatabase,
            origin_source=oracle_db.VDatabase,
            destination_source=oracle_db.VDatabase,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        database = self.db.get(infrastructure.ConsolidatedDatabase)
        self.assertIn(database, [database1, database2])


class ConsolidatePathToDestinationTest(ArangoZaeTestCase):
    def test_consolidate_origin_destination(self) -> None:
        virtual_configuration1 = infrastructure.ConsolidatedVirtualConfiguration(_reliability=50, standalone_host=True)
        virtual_configuration2 = infrastructure.ConsolidatedVirtualConfiguration(_reliability=50, cluster_name='galaxy')
        virtual_configuration3 = infrastructure.ConsolidatedVirtualConfiguration(
            _reliability=50,
            datacenter_name='lore',
        )

        host = vmw_pcli.Vmhost()
        self.db.save_relation(host, relations.Proves(), virtual_configuration1)

        cluster = vmw_pcli.Cluster()
        self.db.save_relation(cluster, relations.Proves(), virtual_configuration2)
        self.db.save_relation(cluster, relations.Contains(), host)

        datacenter = vmw_pcli.Datacenter()
        self.db.save_relation(datacenter, relations.Proves(), virtual_configuration3)
        self.db.save_relation(datacenter, relations.Contains(), host)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_path_to_destination(
            model_class=infrastructure.ConsolidatedVirtualConfiguration,
            origin_filters={},
            path_to_destination=paths.virtualconfig_via_vmhost_from(vmw_pcli.Cluster),
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        virtual_configurations = self.db.all(infrastructure.ConsolidatedVirtualConfiguration)
        with self.subTest('2 virtual configurations are left after first consolidation'):
            self.assertEqual(2, len(virtual_configurations))

        with self.subTest('All properties of consolidated virtual configurations are merged in the destination'):
            self.db.get(infrastructure.ConsolidatedVirtualConfiguration, standalone_host=True, cluster_name='galaxy')

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_path_to_destination(
            model_class=infrastructure.ConsolidatedVirtualConfiguration,
            origin_filters={},
            path_to_destination=paths.virtualconfig_via_vmhost_from(vmw_pcli.Datacenter),
        )

        with self.subTest('Expected number of consolidations after second run'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        with self.subTest('Only 1 virtual configuration is left after second consolidation'):
            virtual_configuration = self.db.get(infrastructure.ConsolidatedVirtualConfiguration)

            with self.subTest('All properties of consolidated virtual configurations are merged in the destination'):
                self.assertTrue(virtual_configuration.standalone_host)
                self.assertEqual('galaxy', virtual_configuration.cluster_name)
                self.assertEqual('lore', virtual_configuration.datacenter_name)

    def test_multiple_same_destination(self) -> None:
        """Multiple origin objects have the same destination object.

        Expect all attributes to be merged into one.

        """
        virtual_configuration1 = infrastructure.ConsolidatedVirtualConfiguration(_reliability=50, standalone_host=True)
        virtual_configuration2 = infrastructure.ConsolidatedVirtualConfiguration(_reliability=10, cluster_name='galaxy')
        virtual_configuration3 = infrastructure.ConsolidatedVirtualConfiguration(
            _reliability=10,
            datacenter_name='lore',
        )

        host = vmw_pcli_factories.VmhostFactory()
        cluster = vmw_pcli_factories.ClusterFactory()
        self.db.save_relation(cluster, relations.Contains(), host)

        self.db.save_relation(host, relations.Proves(), virtual_configuration1)
        self.db.save_relation(cluster, relations.Proves(), virtual_configuration2)
        self.db.save_relation(cluster, relations.Proves(), virtual_configuration3)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_path_to_destination(
            model_class=infrastructure.ConsolidatedVirtualConfiguration,
            origin_filters={},
            path_to_destination=paths.virtualconfig_via_vmhost_from(vmw_pcli.Cluster),
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(2, number_of_removed_objects)

        virtual_configuration = self.db.get(infrastructure.ConsolidatedVirtualConfiguration)

        self.assertTrue(virtual_configuration.standalone_host)
        self.assertEqual('galaxy', virtual_configuration.cluster_name)
        self.assertEqual('lore', virtual_configuration.datacenter_name)

    def test_multiple_path_to_same_destination(self) -> None:
        """Single origin object matches origin filters in multiple ways.

        Expect it to be merged once.

        """
        virtual_configuration_destination = infrastructure.ConsolidatedVirtualConfiguration(
            _reliability=50,
            standalone_host=True,
        )
        virtual_configuration_origin = infrastructure.ConsolidatedVirtualConfiguration(
            _reliability=10,
            datacenter_name='lore',
        )

        abstract_machine_1 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir')
        abstract_machine_2 = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir')

        self.db.save_relation(virtual_configuration_origin, relations.RefersTo(), abstract_machine_1)
        self.db.save_relation(virtual_configuration_origin, relations.RefersTo(), abstract_machine_2)

        host = vmw_pcli_factories.VmhostFactory()
        cluster = vmw_pcli_factories.ClusterFactory()
        self.db.save_relation(cluster, relations.Contains(), host)

        self.db.save_relation(host, relations.Proves(), virtual_configuration_destination)
        self.db.save_relation(cluster, relations.Proves(), virtual_configuration_origin)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_path_to_destination(
            model_class=infrastructure.ConsolidatedVirtualConfiguration,
            origin_filters={
                paths.compose_field(paths.ConsolidatedVirtualConfiguration.to_abstract_machine, 'name'): 'bashir',
            },
            path_to_destination=paths.virtualconfig_via_vmhost_from(vmw_pcli.Cluster),
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        self.db.get(infrastructure.ConsolidatedVirtualConfiguration)

    def test_only_pairs(self) -> None:
        """Multiple destination objects have the same destination object.

        Check that no consolidations occur if multiple destinations are possible if only_pairs is given.

        """
        destination_virtual_configuration1 = infrastructure.ConsolidatedVirtualConfiguration(
            _reliability=50,
            standalone_host=True,
        )
        destination_virtual_configuration2 = infrastructure.ConsolidatedVirtualConfiguration(
            _reliability=50,
            cluster_name='galaxy',
        )
        origin_virtual_configuration = infrastructure.ConsolidatedVirtualConfiguration(
            _reliability=10,
            datacenter_name='lore',
        )

        host = vmw_pcli_factories.VmhostFactory()
        cluster = vmw_pcli_factories.ClusterFactory()
        self.db.save_relation(cluster, relations.Contains(), host)

        self.db.save_relation(host, relations.Proves(), destination_virtual_configuration1)
        self.db.save_relation(host, relations.Proves(), destination_virtual_configuration2)
        self.db.save_relation(cluster, relations.Proves(), origin_virtual_configuration)

        with self.subTest('Multiple destinations possible, do nothing'):
            number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_path_to_destination(
                model_class=infrastructure.ConsolidatedVirtualConfiguration,
                origin_filters={},
                path_to_destination=paths.virtualconfig_via_vmhost_from(vmw_pcli.Cluster),
                only_pairs=True,
            )

            with self.subTest('Expected number of consolidations'):
                self.assertEqual(0, number_of_groups)
                self.assertEqual(0, number_of_removed_objects)

        with self.subTest('Single destinations possible, consolidate it'):
            number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_path_to_destination(
                model_class=infrastructure.ConsolidatedVirtualConfiguration,
                origin_filters={},
                path_to_destination=paths.virtualconfig_via_vmhost_from(vmw_pcli.Cluster),
                destination_filters={
                    'standalone_host': True,
                },
                only_pairs=True,
            )

            with self.subTest('Expected number of consolidations'):
                self.assertEqual(1, number_of_groups)
                self.assertEqual(1, number_of_removed_objects)

            virtual_configuration = self.db.get(
                infrastructure.ConsolidatedVirtualConfiguration,
                _id__in=[destination_virtual_configuration1._id, origin_virtual_configuration._id],
            )
            self.assertTrue(virtual_configuration.standalone_host)
            self.assertIsNone(virtual_configuration.cluster_name)
            self.assertEqual('lore', virtual_configuration.datacenter_name)

    def test_ambiguous_direction(self) -> None:
        """Consolidate objects which can reach each other via a similar path.

        Both ConsolidatedDatabase objects can be the origin and destination.
        These should be consolidated only once, one being kept at random.

        Before:
        ConsolidatedDatabase <-> Contains <-> ConsolidatedDatabase'

        After:
        ConsolidatedDatabase <-> Contains <-> ConsolidatedDatabase

        """
        database1 = infrastructure_factories.ConsolidatedDatabaseFactory()
        database2 = infrastructure_factories.ConsolidatedDatabaseFactory()
        self.db.save_relation(database1, relations.Contains(), database2)
        self.db.save_relation(database2, relations.Contains(), database1)

        number_of_groups, number_of_removed_objects, _ = consolidation.consolidate_path_to_destination(
            model_class=infrastructure.ConsolidatedDatabase,
            path_to_destination=paths.ConsolidatedDatabase.to_pluggable_database,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(1, number_of_removed_objects)

        database = self.db.get(infrastructure.ConsolidatedDatabase)
        self.assertIn(database, [database1, database2])


class ConsolidateGroupsTest(ArangoZaeTestCase):
    def test_consolidate_no_groups(self) -> None:
        groups_to_consolidate = []

        number_of_groups, number_of_removed_objects, groups = consolidation.consolidate_groups(
            infrastructure.ConsolidatedAbstractMachine,
            groups_to_consolidate,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(0, number_of_groups)
            self.assertEqual(0, number_of_removed_objects)
            self.assertEqual([], groups)

    def test_consolidate_no_eligible_groups(self) -> None:
        bashir = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir').dict()
        crusher = infrastructure_factories.ConsolidatedAbstractMachineFactory(_reliability=1701, name='crusher').dict()
        emh = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='emh').dict()

        groups_to_consolidate = [
            [bashir],
            [crusher],
            [emh],
        ]

        number_of_groups, number_of_removed_objects, groups = consolidation.consolidate_groups(
            infrastructure.ConsolidatedAbstractMachine,
            groups_to_consolidate,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(0, number_of_groups)
            self.assertEqual(0, number_of_removed_objects)
            self.assertEqual([], groups)

    def test_consolidate_one_group_to_consolidate(self) -> None:
        bashir = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir').dict()
        crusher = infrastructure_factories.ConsolidatedAbstractMachineFactory(_reliability=1701, name='crusher').dict()
        emh = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='emh').dict()
        bones = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bones').dict()
        phlox = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='phlox').dict()

        groups_to_consolidate = [
            [bashir, crusher, emh],
            [bones],
            [phlox],
        ]

        number_of_groups, number_of_removed_objects, groups = consolidation.consolidate_groups(
            infrastructure.ConsolidatedAbstractMachine,
            groups_to_consolidate,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(2, number_of_removed_objects)
            self.assertCountEqual(
                [record['_id'].removeprefix('consolidated_') for record in [bashir, crusher, emh]],
                groups[0],
            )

        with self.subTest('Object with highest reliability is kept'):
            machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
            self.assertEqual(3, len(machines))
            self.assertCountEqual(
                ['crusher', 'bones', 'phlox'],
                [machine.name for machine in machines],
            )

    def test_consolidate_groups_with_overlap(self) -> None:
        bashir = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir').dict()
        crusher = infrastructure_factories.ConsolidatedAbstractMachineFactory(_reliability=1701, name='crusher').dict()
        emh = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='emh').dict()
        bones = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bones').dict()
        phlox = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='phlox').dict()

        groups_to_consolidate = [
            [bashir, crusher, emh],
            [bashir, bones],
            [crusher, phlox],
        ]

        number_of_groups, number_of_removed_objects, groups = consolidation.consolidate_groups(
            infrastructure.ConsolidatedAbstractMachine,
            groups_to_consolidate,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(4, number_of_removed_objects)
            self.assertCountEqual(
                [record['_id'].removeprefix('consolidated_') for record in [bashir, crusher, emh, bones, phlox]],
                groups[0],
            )

        with self.subTest('Object with highest reliability is kept'):
            machine = self.db.get(infrastructure.ConsolidatedAbstractMachine)
            self.assertEqual('crusher', machine.name)

    def test_consolidate_multiple_groups_with_overlap(self) -> None:
        bashir = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bashir').dict()
        crusher = infrastructure_factories.ConsolidatedAbstractMachineFactory(_reliability=1701, name='crusher').dict()
        emh = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='emh').dict()
        bones = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='bones').dict()
        phlox = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='phlox').dict()

        groups_to_consolidate = [
            [bashir, crusher],
            [bashir, emh],
            [emh, phlox],
            [bones, phlox],
        ]

        number_of_groups, number_of_removed_objects, groups = consolidation.consolidate_groups(
            infrastructure.ConsolidatedAbstractMachine,
            groups_to_consolidate,
        )

        with self.subTest('Expected number of consolidations'):
            self.assertEqual(1, number_of_groups)
            self.assertEqual(4, number_of_removed_objects)
            self.assertCountEqual(
                [record['_id'].removeprefix('consolidated_') for record in [bashir, crusher, emh, phlox, bones]],
                groups[0],
            )

        with self.subTest('Object with highest reliability is kept'):
            machine = self.db.get(infrastructure.ConsolidatedAbstractMachine)
            self.assertEqual('crusher', machine.name)


class ConsolidationTest(ZaeTestCase):
    def test_get_group_by_related_fields(self) -> None:
        with self.subTest('Incorrect or blank group_by_related'):
            self.assertEqual([], consolidation.get_group_by_related_fields(None))
            self.assertEqual([], consolidation.get_group_by_related_fields({}))
            self.assertEqual([], consolidation.get_group_by_related_fields({'bashir': True}))

        with self.subTest('Group by _id of single relation'):
            group_by_related = {
                paths.ConsolidatedAbstractMachine.to_physical_machine: {'_fields': ['_id']},
            }
            self.assertEqual(
                [(paths.ConsolidatedAbstractMachine.to_physical_machine, '_id')],
                consolidation.get_group_by_related_fields(group_by_related),
            )

        with self.subTest('Group by multiple nested related fields'):
            group_by_related = {
                paths.ConsolidatedAbstractMachine.to_physical_machine: {
                    '_fields': ['serial_number', 'manufacturer'],
                    paths.ConsolidatedPhysicalMachine.to_cpu: {
                        '_fields': ['manufacturer'],
                    },
                },
                paths.raw_proves_from(vmw_pcli.Cluster): {'_fields': ['_id']},
            }
            self.assertEqual(
                [
                    (paths.ConsolidatedAbstractMachine.to_physical_machine, 'serial_number'),
                    (paths.ConsolidatedAbstractMachine.to_physical_machine, 'manufacturer'),
                    (
                        paths.ConsolidatedAbstractMachine.to_cpu,
                        'manufacturer',
                    ),
                    (paths.raw_proves_from(vmw_pcli.Cluster), '_id'),
                ],
                consolidation.get_group_by_related_fields(group_by_related),
            )

    def test_is_nonconflicting_fields_group(self) -> None:
        with self.subTest('Group without conflicts'):
            group = [
                infrastructure.ConsolidatedAbstractMachine(_conflicts=['name'], name='bashir'),
                infrastructure.ConsolidatedAbstractMachine(_conflicts=[], name='bashir'),
                infrastructure.ConsolidatedAbstractMachine(_conflicts=[], name=None),
            ]
            self.assertTrue(consolidation.is_nonconflicting_fields_group(group, nonconflicting_fields=['name']))

        with self.subTest('Group with unresolved conflict'):
            group = [
                infrastructure.ConsolidatedAbstractMachine(_conflicts=['name'], name='bashir'),
                infrastructure.ConsolidatedAbstractMachine(_conflicts=[], name='bashir'),
                infrastructure.ConsolidatedAbstractMachine(_conflicts=['name'], name=None),
            ]
            self.assertFalse(consolidation.is_nonconflicting_fields_group(group, nonconflicting_fields=['name']))

        with self.subTest('Group with conflicting values'):
            group = [
                infrastructure.ConsolidatedAbstractMachine(_conflicts=['name'], name='bashir'),
                infrastructure.ConsolidatedAbstractMachine(_conflicts=[], name='crusher'),
                infrastructure.ConsolidatedAbstractMachine(_conflicts=[], name=None),
            ]
            self.assertFalse(consolidation.is_nonconflicting_fields_group(group, nonconflicting_fields=['name']))

        with self.subTest('Conflict for one of the nonconflicting fields'):
            group = [
                infrastructure.ConsolidatedAbstractMachine(_conflicts=['name', 'domain_name'], name='bashir'),
                infrastructure.ConsolidatedAbstractMachine(_conflicts=[], name='crusher'),
                infrastructure.ConsolidatedAbstractMachine(_conflicts=[], name=None),
            ]
            self.assertFalse(
                consolidation.is_nonconflicting_fields_group(group, nonconflicting_fields=['name', 'domain_name']),
            )

    def test_create_version_compatible_subgroups(self) -> None:
        with self.subTest('Split into groups of compatible versions'):
            group = [
                infrastructure.ConsolidatedSoftwareComponent(version='1.3'),
                infrastructure.ConsolidatedSoftwareComponent(version='1.3.0'),
                infrastructure.ConsolidatedSoftwareComponent(version='1.4'),
                infrastructure.ConsolidatedSoftwareComponent(version='1.4.1'),
            ]

            subgroups = consolidation.create_version_compatible_subgroups(group)
            versions = sorted(
                [sorted([document.version for document in subgroup]) for subgroup in subgroups],
            )

            self.assertEqual(2, len(subgroups))
            self.assertEqual([['1.3', '1.3.0'], ['1.4', '1.4.1']], versions)

        with self.subTest('Groups with overlap are not returned'):
            group = [
                infrastructure.ConsolidatedSoftwareComponent(version='1.3'),
                infrastructure.ConsolidatedSoftwareComponent(version='1.3.0'),
                infrastructure.ConsolidatedSoftwareComponent(version='1.4'),
                infrastructure.ConsolidatedSoftwareComponent(version='1.4.1'),
                infrastructure.ConsolidatedSoftwareComponent(version='1.4.2'),
            ]

            subgroups = consolidation.create_version_compatible_subgroups(group)
            versions = sorted(
                [sorted([document.version for document in subgroup]) for subgroup in subgroups],
            )

            self.assertEqual(1, len(subgroups))
            self.assertEqual([['1.3', '1.3.0']], versions)

        with self.subTest('Groups with a single element are not returned'):
            group = [
                infrastructure.ConsolidatedSoftwareComponent(version='1.3'),
                infrastructure.ConsolidatedSoftwareComponent(version='1.3.0'),
                infrastructure.ConsolidatedSoftwareComponent(version='1.4'),
            ]

            subgroups = consolidation.create_version_compatible_subgroups(group)
            versions = sorted(
                [sorted([document.version for document in subgroup]) for subgroup in subgroups],
            )

            self.assertEqual(1, len(subgroups))
            self.assertEqual([['1.3', '1.3.0']], versions)

        with self.subTest('Versions not in dotted notation are ignored'):
            group = [
                infrastructure.ConsolidatedSoftwareComponent(version='1.3'),
                infrastructure.ConsolidatedSoftwareComponent(version='1.3.0'),
                infrastructure.ConsolidatedSoftwareComponent(version='2008'),
                infrastructure.ConsolidatedSoftwareComponent(version='2008 r2'),
            ]

            subgroups = consolidation.create_version_compatible_subgroups(group)
            versions = sorted(
                [sorted([document.version for document in subgroup]) for subgroup in subgroups],
            )

            self.assertEqual(1, len(subgroups))
            self.assertEqual([['1.3', '1.3.0']], versions)

    def test_version_is_compatible(self) -> None:
        with self.subTest('Same versions are compatible'):
            bashir = infrastructure.ConsolidatedSoftwareComponent(version='1.3')
            spock = infrastructure.ConsolidatedSoftwareComponent(version='1.3')

            self.assertTrue(consolidation.version_is_compatible(bashir, spock))

        with self.subTest('None versions are only compatible with None versions'):
            bashir = infrastructure.ConsolidatedSoftwareComponent(version=None)
            spock = infrastructure.ConsolidatedSoftwareComponent(version=None)
            bones = infrastructure.ConsolidatedSoftwareComponent(version='1.3')

            self.assertTrue(consolidation.version_is_compatible(bashir, spock))
            self.assertFalse(consolidation.version_is_compatible(bashir, bones))

        with self.subTest('Less specific version is compatible with more specific version'):
            bashir = infrastructure.ConsolidatedSoftwareComponent(version='1.3')
            bones = infrastructure.ConsolidatedSoftwareComponent(version='1.3.0.4')

            self.assertTrue(consolidation.version_is_compatible(bashir, bones))

        with self.subTest('Substrings of versions are not compatible'):
            bashir = infrastructure.ConsolidatedSoftwareComponent(version='1.30')
            bones = infrastructure.ConsolidatedSoftwareComponent(version='1.3')

            self.assertFalse(consolidation.version_is_compatible(bashir, bones))

    def test_version_specificity(self) -> None:
        with self.subTest('Dotted version notation'):
            bashir = infrastructure.ConsolidatedSoftwareComponent(version='1')
            bones = infrastructure.ConsolidatedSoftwareComponent(version='1.3.4.5')

            self.assertEqual(0, consolidation.version_specificity(bashir))
            self.assertEqual(3, consolidation.version_specificity(bones))

    @mock.patch('consolidation.consolidation.get_machine_types')
    def test_all_compatible_machine_types(self, mock_get_machine_types) -> None:
        bashir = infrastructure.ConsolidatedAbstractMachine(name='bashir')
        crusher = infrastructure.ConsolidatedAbstractMachine(name='crusher')
        emh = infrastructure.ConsolidatedAbstractMachine(name='emh')
        bones = infrastructure.ConsolidatedAbstractMachine(name='bones')

        mock_get_machine_types.side_effect = [
            [MachineTypes.PHYSICAL],
            [MachineTypes.VMWARE_ESXI_HOST],
            [MachineTypes.PHYSICAL, MachineTypes.VMWARE_ESXI_HOST],
        ]
        with self.subTest('Compatible machine types'):
            self.assertTrue(consolidation.all_compatible_machine_types([bashir, crusher, emh]))

        mock_get_machine_types.side_effect = [
            [MachineTypes.PHYSICAL],
            [MachineTypes.VIRTUAL],
            [MachineTypes.PHYSICAL, MachineTypes.VIRTUAL],
            [MachineTypes.VMWARE_ESXI_HOST],
        ]
        with self.subTest('Incompatible machine types'):
            self.assertFalse(consolidation.all_compatible_machine_types([bashir, crusher, emh, bones]))
