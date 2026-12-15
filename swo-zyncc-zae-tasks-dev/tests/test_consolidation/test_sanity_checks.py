# %%
from unittest import mock

from zae_data_models import relations
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.test.factories import (
    infrastructure_factories,
    tag_factories,
    tangible_factories,
)
from taskrunner.test.utils import ArangoZaeTestCase

from consolidation import sanity_checks
from identification import utils


class SanityCheckTest(ArangoZaeTestCase):
    def test_check_abstract_machine_single_operating_system(self):
        """Test machine with different number of OS software components."""
        with self.subTest('Empty database is ok'):
            self.assertFalse(sanity_checks.check_abstract_machine_single_operating_system())

        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        software_db = infrastructure_factories.ConsolidatedSoftwareComponentFactory(type=SoftwareComponentType.DATABASE)
        self.db.save_relation(software_db, relations.IsOn(), machine)

        with self.subTest('Machine without any OS software components is ok'):
            self.assertFalse(sanity_checks.check_abstract_machine_single_operating_system())

        software_os = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(software_os, relations.IsOn(), machine)

        with self.subTest('Machine with one OS software component is ok'):
            self.assertFalse(sanity_checks.check_abstract_machine_single_operating_system())

        software_os2 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(software_os2, relations.IsOn(), machine)

        with self.subTest('Machine with multiple OS software components is bad'):
            self.assertTrue(sanity_checks.check_abstract_machine_single_operating_system())

    @mock.patch('consolidation.sanity_checks.get_all_machine_types')
    def test_check_abstract_machine_only_compatible_types(self, mock_get_all_machine_types):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        with self.subTest('incompatible types are not allowed'):
            incompatible_machine_types = [utils.MachineTypes.PHYSICAL, utils.MachineTypes.VIRTUAL]
            mock_get_all_machine_types.return_value = {machine: incompatible_machine_types}
            self.assertEqual(
                {
                    machine._id: {
                        'all_machine_types': incompatible_machine_types,
                        'incompatible_machine_type_pairs': {tuple(sorted(incompatible_machine_types))},
                    },
                },
                sanity_checks.check_abstract_machine_only_compatible_types(),
            )

        with self.subTest('hierarchical types are allowed'):
            mock_get_all_machine_types.return_value = {
                machine: [utils.MachineTypes.VMWARE_VIRTUAL, utils.MachineTypes.VIRTUAL],
            }
            self.assertEqual({}, sanity_checks.check_abstract_machine_only_compatible_types())

        with self.subTest('regular compatible types are allowed'):
            mock_get_all_machine_types.return_value = {
                machine: [utils.MachineTypes.GLOBAL_ZONE, utils.MachineTypes.PHYSICAL],
            }
            self.assertEqual({}, sanity_checks.check_abstract_machine_only_compatible_types())

    def test_check_pluggable_database_single_container_database(self):
        with self.subTest('Empty database is ok'):
            self.assertFalse(sanity_checks.check_pluggable_database_contained_by_multiple_databases())

        database = infrastructure_factories.ConsolidatedDatabaseFactory()

        with self.subTest('Database not contained by any database is ok'):
            self.assertFalse(sanity_checks.check_pluggable_database_contained_by_multiple_databases())

        container_database = infrastructure_factories.ConsolidatedDatabaseFactory()
        self.db.save_relation(container_database, relations.Contains(), database)

        with self.subTest('Database contained by one database is ok'):
            self.assertFalse(sanity_checks.check_pluggable_database_contained_by_multiple_databases())

        another_container_database = infrastructure_factories.ConsolidatedDatabaseFactory()
        self.db.save_relation(another_container_database, relations.Contains(), database)

        with self.subTest('Database contained by two databases is bad'):
            self.assertTrue(sanity_checks.check_pluggable_database_contained_by_multiple_databases())

        yet_more_container_databases = infrastructure_factories.ConsolidatedDatabaseFactory.create_batch(10)
        for yet_another_container_database in yet_more_container_databases:
            self.db.save_relation(yet_another_container_database, relations.Contains(), database)

        with self.subTest('Database contained by N databases is bad'):
            self.assertTrue(sanity_checks.check_pluggable_database_contained_by_multiple_databases())

    def test_check_db_instance_single_database(self):
        """Test db instance with different number of databases connected."""
        with self.subTest('Empty database is ok'):
            self.assertFalse(sanity_checks.check_db_instance_single_database())

        database_instance = infrastructure_factories.ConsolidatedDbInstanceFactory()

        with self.subTest('Database instance without any connected database is ok'):
            self.assertFalse(sanity_checks.check_db_instance_single_database())

        database = infrastructure_factories.ConsolidatedDatabaseFactory()
        self.db.save_relation(database, relations.IsConnected(), database_instance)

        with self.subTest('Database instance with one connected database is ok'):
            self.assertFalse(sanity_checks.check_db_instance_single_database())

        database2 = infrastructure_factories.ConsolidatedDatabaseFactory()
        self.db.save_relation(database2, relations.IsConnected(), database_instance)

        with self.subTest('Database instance with multiple connected databases is bad'):
            self.assertTrue(sanity_checks.check_db_instance_single_database())

    def test_check_db_instance_single_software_component(self):
        """Test db instance with different number of software_components."""
        with self.subTest('Empty database is ok'):
            self.assertFalse(sanity_checks.check_db_instance_single_software_component())

        database_instance = infrastructure_factories.ConsolidatedDbInstanceFactory()

        with self.subTest('Database instance without any software component is bad'):
            self.assertTrue(sanity_checks.check_db_instance_single_software_component())

        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.DATABASE,
            name='database',
        )
        self.db.save_relation(software_component, relations.Has(), database_instance)

        with self.subTest('Database instance with exactly one database software component is ok'):
            self.assertFalse(sanity_checks.check_db_instance_single_software_component())

        self.db.update(software_component._id, {'type': SoftwareComponentType.OPERATING_SYSTEM})

        with self.subTest('Database instance with one software component of wrong type is bad'):
            self.assertTrue(sanity_checks.check_db_instance_single_software_component())

        self.db.update(software_component._id, {'type': SoftwareComponentType.DATABASE, 'name': 'Fred'})

        with self.subTest('Database instance with one software component with wrong name is bad'):
            self.assertTrue(sanity_checks.check_db_instance_single_software_component())

        for name in ['sql server', *sanity_checks.SQL_SERVER_FEATURES]:
            self.db.update(software_component._id, {'type': SoftwareComponentType.DATABASE, 'name': name})

            with self.subTest(f'Database instance with one {name!r} software component is ok'):
                self.assertFalse(sanity_checks.check_db_instance_single_software_component())

        self.db.update(software_component._id, {'type': SoftwareComponentType.DATABASE, 'name': 'database'})
        software_component2 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.DATABASE,
            name='database',
        )
        self.db.save_relation(software_component2, relations.Has(), database_instance)

        with self.subTest(
            'Database instance with multiple software components of type database and name Database is bad',
        ):
            self.assertTrue(sanity_checks.check_db_instance_single_software_component())

        self.db.update(software_component._id, {'name': 'sql server'})
        self.db.update(software_component2._id, {'name': 'sql server reporting services'})

        with self.subTest('Database instance with sql server and one add-on component is ok'):
            self.assertFalse(sanity_checks.check_db_instance_single_software_component())

        software_component3 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.DATABASE,
            name='sql server integration services',
        )
        self.db.save_relation(software_component3, relations.Has(), database_instance)

        with self.subTest('Database instance with sql server and multiple add-on components is ok'):
            self.assertFalse(sanity_checks.check_db_instance_single_software_component())

        self.db.update(software_component2._id, {'name': 'sql server'})

        with self.subTest('Database instance with multiple primary components and an add-on is bad'):
            self.assertTrue(sanity_checks.check_db_instance_single_software_component())

        self.db.update(software_component._id, {'name': 'sql server master data services'})
        self.db.update(software_component2._id, {'name': 'sql server reporting services'})

        with self.subTest('Database instance with multiple add-on components and no primary component is ok'):
            self.assertFalse(sanity_checks.check_db_instance_single_software_component())

        self.db.update(software_component._id, {'type': SoftwareComponentType.OPERATING_SYSTEM})
        self.db.update(software_component2._id, {'type': SoftwareComponentType.OPERATING_SYSTEM})

        with self.subTest('Database instance with exactly one add-on component and no primary component is ok'):
            self.assertFalse(sanity_checks.check_db_instance_single_software_component())

        self.db.update(software_component3._id, {'type': SoftwareComponentType.OPERATING_SYSTEM})

        with self.subTest('Database instance without any database component is bad'):
            self.assertTrue(sanity_checks.check_db_instance_single_software_component())

    def test_check_vmware_host_clusters(self):
        """Test abstract machine on physical machine is not in multiple clusters."""
        with self.subTest('Empty database is ok'):
            self.assertFalse(sanity_checks.check_vmware_host_clusters())

        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(machine, relations.IsOn(), physical_machine)

        with self.subTest('Machine without any software components on it is ok'):
            self.assertFalse(sanity_checks.check_vmware_host_clusters())

        software_vmware = infrastructure_factories.ConsolidatedSoftwareComponentFactory(publisher='vmware')
        self.db.save_relation(software_vmware, relations.IsOn(), machine)

        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        self.db.save_relation(software_vmware, relations.Has(), virtual_configuration)

        with self.subTest('Machine with single virtual configuration for vmware cluster name is ok'):
            self.assertFalse(sanity_checks.check_vmware_host_clusters())

        virtual_configuration_no_cluster_name = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
            cluster_name=None,
        )
        self.db.save_relation(software_vmware, relations.Has(), virtual_configuration_no_cluster_name)

        with self.subTest('Machine with multiple virtual configurations for vmware but single cluster name is ok'):
            self.assertFalse(sanity_checks.check_vmware_host_clusters())

        software_vmware2 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(publisher='vmware')
        self.db.save_relation(software_vmware2, relations.IsOn(), machine)

        virtual_configuration2 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        self.db.save_relation(software_vmware2, relations.Has(), virtual_configuration2)

        with self.subTest('Machine with multiple virtual configurations for vmware cluster name is bad'):
            self.assertTrue(sanity_checks.check_vmware_host_clusters())

    def test_check_vmware_host_datacenters(self):
        """Test abstract machine on physical machine is not in multiple datacenters."""
        with self.subTest('Empty database is ok'):
            self.assertFalse(sanity_checks.check_vmware_host_datacenters())

        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(machine, relations.IsOn(), physical_machine)

        with self.subTest('Machine without any software components on it is ok'):
            self.assertFalse(sanity_checks.check_vmware_host_datacenters())

        software_vmware = infrastructure_factories.ConsolidatedSoftwareComponentFactory(publisher='vmware')
        self.db.save_relation(software_vmware, relations.IsOn(), machine)

        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        self.db.save_relation(software_vmware, relations.Has(), virtual_configuration)

        with self.subTest('Machine with single virtual configuration for vmware datacenter name is ok'):
            self.assertFalse(sanity_checks.check_vmware_host_datacenters())

        virtual_configuration_no_cluster_name = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
            datacenter_name=None,
        )
        self.db.save_relation(software_vmware, relations.Has(), virtual_configuration_no_cluster_name)

        with self.subTest('Machine with multiple virtual configurations for vmware but single datacenter name is ok'):
            self.assertFalse(sanity_checks.check_vmware_host_datacenters())

        software_vmware2 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(publisher='vmware')
        self.db.save_relation(software_vmware2, relations.IsOn(), machine)

        virtual_configuration2 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        self.db.save_relation(software_vmware2, relations.Has(), virtual_configuration2)

        with self.subTest('Machine with multiple virtual configurations for vmware datacenter name is bad'):
            self.assertTrue(sanity_checks.check_vmware_host_datacenters())

    def test_check_vmware_abstract_machine_clusters(self):
        """Test abstract machine is not in multiple clusters."""
        with self.subTest('Empty database is ok'):
            self.assertFalse(sanity_checks.check_vmware_abstract_machine_clusters())

        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        software_vmware = infrastructure_factories.ConsolidatedSoftwareComponentFactory(publisher='vmware')
        self.db.save_relation(software_vmware, relations.IsOn(), machine)

        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        self.db.save_relation(software_vmware, relations.Has(), virtual_configuration)

        virtual_configuration2 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(cluster_name=None)
        self.db.save_relation(software_vmware, relations.Has(), virtual_configuration2)

        with self.subTest('Machine with single virtual configuration for vmware cluster name is ok'):
            self.assertFalse(sanity_checks.check_vmware_abstract_machine_clusters())

        virtual_configuration3 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        self.db.save_relation(software_vmware, relations.Has(), virtual_configuration3)

        with self.subTest('Machine with multiple virtual configurations for vmware cluster name is bad'):
            self.assertTrue(sanity_checks.check_vmware_abstract_machine_clusters())

    def test_check_vmware_abstract_machine_datacenters(self):
        """Test abstract machine is not in multiple datacenters."""
        with self.subTest('Empty database is ok'):
            self.assertFalse(sanity_checks.check_vmware_abstract_machine_datacenters())

        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        software_vmware = infrastructure_factories.ConsolidatedSoftwareComponentFactory(publisher='vmware')
        self.db.save_relation(software_vmware, relations.IsOn(), machine)

        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        self.db.save_relation(software_vmware, relations.Has(), virtual_configuration)

        virtual_configuration2 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(datacenter_name=None)
        self.db.save_relation(software_vmware, relations.Has(), virtual_configuration2)

        with self.subTest('Machine with single virtual configuration for vmware cluster name is ok'):
            self.assertFalse(sanity_checks.check_vmware_abstract_machine_datacenters())

        virtual_configuration3 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        self.db.save_relation(software_vmware, relations.Has(), virtual_configuration3)

        with self.subTest('Machine with multiple virtual configurations for vmware cluster name is bad'):
            self.assertTrue(sanity_checks.check_vmware_abstract_machine_datacenters())

    def test_check_virtual_configuration_standalones(self):
        """Test virtual configuration with datacenter or cluster name is not standalone."""
        with self.subTest('Empty database is ok'):
            self.assertFalse(sanity_checks.check_virtual_configuration_standalones())

        infrastructure_factories.ConsolidatedVirtualConfigurationFactory(standalone_host=False)

        with self.subTest('Virtual configuration with datacenter and/or cluster name but not standalone is ok'):
            self.assertFalse(sanity_checks.check_virtual_configuration_standalones())

        infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
            cluster_name=None,
            datacenter_name=None,
            standalone_host=True,
        )

        with self.subTest('Virtual configuration without datacenter and cluster name but standalone is ok'):
            self.assertFalse(sanity_checks.check_virtual_configuration_standalones())

        infrastructure_factories.ConsolidatedVirtualConfigurationFactory(standalone_host=True)

        with self.subTest('Virtual configuration with datacenter or cluster name and standalone is bad'):
            self.assertTrue(sanity_checks.check_virtual_configuration_standalones())

    def test_check_abandoned_relations(self):
        """Test for missing objects referred to in relations."""
        with self.subTest('Empty database is ok'):
            self.assertFalse(sanity_checks.check_abandoned_relations())

        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(machine, relations.IsOn(), physical_machine)

        with self.subTest('Relations where the related objects exist is ok'):
            self.assertFalse(sanity_checks.check_abandoned_relations())

        self.db.save(relations.IsOn(_from='foo/bar', _to='baz/foo'))
        self.db.save(relations.IsOn(_from=machine._id, _to='baz/foo'))

        with self.subTest(
            'Relations where either related object does not exist but is not a consolidated object is ok',
        ):
            self.assertFalse(sanity_checks.check_abandoned_relations())

        self.db.save(relations.IsOn(_from='consolidated_foo/bar', _to='baz/foo'))
        self.db.save(relations.IsOn(_from='consolidated_foo/bar', _to='consolidated_baz/foo'))
        self.db.save(relations.IsOn(_from=machine._id, _to='consolidated_baz/foo'))
        self.db.save(relations.IsOn(_from='consolidated_foo/bar', _to=physical_machine._id))

        with self.subTest('Relations where either related object does not exist is bad'):
            self.assertEqual(4, len(sanity_checks.check_abandoned_relations()))

    def test_check_orphaned_tags(self):
        """Test ConsolidatedTags with no AppliesTo relations."""
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        tag_1 = tag_factories.ConsolidatedTagFactory()
        tag_2 = tag_factories.ConsolidatedTagFactory()
        orphaned_tag = tag_factories.ConsolidatedTagFactory()

        self.db.save_relation(tag_1, relations.AppliesTo(), machine)
        self.db.save_relation(tag_2, relations.AppliesTo(), machine)

        self.assertCountEqual([orphaned_tag], sanity_checks.check_orphaned_tags())

    def test_check_conflicting_provided_business_unit_tags(self):
        """Test 'business_unit' tags from provided sources with conflicting values with AppliesTo the same record."""
        provided_tag_1 = tag_factories.ConsolidatedTagFactory(key='business_unit', value='bashir', provided=True)
        non_business_unit_tag = tag_factories.ConsolidatedTagFactory(
            key='starfleet',
            value='enterprise',
            provided=False,
        )

        machine_1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        machine_2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        self.db.save_relation(provided_tag_1, relations.AppliesTo(), machine_1)
        self.db.save_relation(provided_tag_1, relations.AppliesTo(), machine_2)
        self.db.save_relation(non_business_unit_tag, relations.AppliesTo(), machine_2)

        with self.subTest('1 provided tag and 1 non-provided tag'):
            self.assertCountEqual(
                {},
                sanity_checks.check_conflicting_provided_business_unit_tags(),
            )

        with self.subTest('1 provided tag and multiple non-provided tags'):
            self.assertCountEqual(
                {},
                sanity_checks.check_conflicting_provided_business_unit_tags(),
            )

        provided_tag_2 = tag_factories.ConsolidatedTagFactory(key='business_unit', value='riker', provided=True)
        other_tag_1 = tag_factories.ConsolidatedTagFactory(key='business_unit', value='picard', provided=False)

        self.db.save_relation(provided_tag_2, relations.AppliesTo(), machine_2)
        self.db.save_relation(other_tag_1, relations.AppliesTo(), machine_2)

        with self.subTest('multiple provided tags with conflicting values and one other tag'):
            self.assertCountEqual(
                {machine_2: [[provided_tag_1, provided_tag_2]]},
                sanity_checks.check_conflicting_provided_business_unit_tags(),
            )

        other_tag_2 = tag_factories.ConsolidatedTagFactory(key='business_unit', value='kirk', provided=False)
        other_tag_3 = tag_factories.ConsolidatedTagFactory(key='business_unit', value='crusher', provided=False)

        self.db.save_relation(other_tag_2, relations.AppliesTo(), machine_2)
        self.db.save_relation(other_tag_3, relations.AppliesTo(), machine_2)

        with self.subTest('multiple provided tags with conflicting values and multiple other tags'):
            self.assertCountEqual(
                {machine_2: [[provided_tag_1, provided_tag_2]]},
                sanity_checks.check_conflicting_provided_business_unit_tags(),
            )
