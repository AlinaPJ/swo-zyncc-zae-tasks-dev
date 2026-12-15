# %%
from operator import eq, ne
from unittest import mock

from zae_data_models import relations
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.test.factories import (
    infrastructure_factories,
    products_factories,
    tag_factories,
    tangible_factories,
)
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from identification import utils
from inventory.products import ProductName
from shared import consolidated_paths as paths


class CompatibilityGraph(ZaeTestCase):
    def setUp(self):
        #   ╭── worf ───╮
        # bashir  │  crusher
        #   ╰── miles ──╯
        self.compatibility_graph = utils.CompatibilityGraph(
            {
                'worf': ['bashir', 'miles', 'crusher'],
                'bashir': ['miles'],
                'crusher': ['miles'],
            },
        )
        super().setUp()

    def test_get_incompatible_type_pairs(self):
        with self.subTest('types are compatible'):
            self.assertEqual(set(), self.compatibility_graph.get_incompatible_type_pairs(['bashir', 'worf']))

        with self.subTest('some pairs are incompatible'):
            self.assertEqual(
                {('bashir', 'crusher')},
                self.compatibility_graph.get_incompatible_type_pairs(['bashir', 'crusher']),
            )
            self.assertEqual(
                {('bashir', 'crusher')},
                self.compatibility_graph.get_incompatible_type_pairs(['bashir', 'crusher', 'worf']),
            )

        with self.subTest('no types so nothing is incompatible'):
            self.assertEqual(set(), self.compatibility_graph.get_incompatible_type_pairs([]))

        with self.subTest('single type is compatible'):
            self.assertEqual(set(), self.compatibility_graph.get_incompatible_type_pairs(['bashir']))

    def test_machine_types_are_compatible(self):
        with self.subTest('types are compatible'):
            self.assertTrue(self.compatibility_graph.machine_types_are_compatible({'bashir', 'worf'}))
            self.assertTrue(self.compatibility_graph.machine_types_are_compatible({'bashir', 'worf', 'miles'}))

        with self.subTest('types are not compatible'):
            self.assertFalse(self.compatibility_graph.machine_types_are_compatible({'bashir', 'crusher'}))
            self.assertFalse(self.compatibility_graph.machine_types_are_compatible({'bashir', 'crusher', 'miles'}))

        with self.subTest('no types at all is ok'):
            self.assertTrue(self.compatibility_graph.machine_types_are_compatible(set()))

        with self.subTest('single type is compatible'):
            self.assertTrue(self.compatibility_graph.machine_types_are_compatible({'bashir'}))


class UtilsTest(ArangoZaeTestCase):
    def test_find_software_version_for_db_feature(self):
        db_feature = infrastructure_factories.ConsolidatedDbFeatureFactory()

        with self.subTest('Single software component, get its version'):
            with self.assertRaises(ObjectDoesNotExist):
                utils.find_software_version_for_db_feature(db_feature)

        database = infrastructure_factories.ConsolidatedDatabaseFactory()
        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory()

        self.db.save_relation(db_feature, relations.BelongsTo(), database)
        self.db.save_relation(database, relations.IsConnected(), db_instance)
        self.db.save_relation(software_component, relations.Has(), db_instance)

        with self.subTest('Single software component, get its version'):
            self.assertEqual(
                software_component.version,
                utils.find_software_version_for_db_feature(db_feature),
            )

        other_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory()
        other_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(version=None)
        self.db.save_relation(database, relations.IsConnected(), other_db_instance)
        self.db.save_relation(other_software_component, relations.Has(), other_db_instance)

        with self.subTest('Multiple software components, only one with actual version'):
            self.assertEqual(
                software_component.version,
                utils.find_software_version_for_db_feature(db_feature),
            )

        another_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory()
        another_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            version=f'{software_component.version}-beta',
        )
        self.db.save_relation(database, relations.IsConnected(), another_db_instance)
        self.db.save_relation(another_software_component, relations.Has(), another_db_instance)

        with self.subTest('Multiple conflicting software component versions'):
            with self.assertRaises(MultipleObjectsReturned):
                utils.find_software_version_for_db_feature(db_feature)

    def test_create_machine_type_map(self):
        machine_unknown = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        machine_global_zone_in_primary_ldom_solaris_zones_in_ldoms = (
            infrastructure_factories.ConsolidatedAbstractMachineFactory()
        )
        global_in_primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            name='primary',
        )
        global_in_primary_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            zone_name='global',
        )
        self.db.save_relation(
            global_in_primary_ldom_configuration,
            relations.RefersTo(),
            machine_global_zone_in_primary_ldom_solaris_zones_in_ldoms,
        )
        self.db.save_relation(
            global_in_primary_zone_configuration,
            relations.RefersTo(),
            machine_global_zone_in_primary_ldom_solaris_zones_in_ldoms,
        )

        machine_non_global_zone_in_primary_ldom_solaris_zones_in_ldoms = (
            infrastructure_factories.ConsolidatedAbstractMachineFactory()
        )
        non_global_in_primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            name='primary',
        )
        non_global_in_primary_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            zone_name='zone1',
        )
        self.db.save_relation(
            non_global_in_primary_ldom_configuration,
            relations.RefersTo(),
            machine_non_global_zone_in_primary_ldom_solaris_zones_in_ldoms,
        )
        self.db.save_relation(
            non_global_in_primary_zone_configuration,
            relations.RefersTo(),
            machine_non_global_zone_in_primary_ldom_solaris_zones_in_ldoms,
        )

        machine_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms = (
            infrastructure_factories.ConsolidatedAbstractMachineFactory()
        )
        global_in_non_primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            name='domain1',
        )
        global_in_non_primary_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            zone_name='global',
        )
        self.db.save_relation(
            global_in_non_primary_ldom_configuration,
            relations.RefersTo(),
            machine_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms,
        )
        self.db.save_relation(
            global_in_non_primary_zone_configuration,
            relations.RefersTo(),
            machine_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms,
        )

        machine_non_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms = (
            infrastructure_factories.ConsolidatedAbstractMachineFactory()
        )
        non_global_in_non_primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            name='domain1',
        )
        non_global_in_non_primary_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            zone_name='zone1',
        )
        self.db.save_relation(
            non_global_in_non_primary_ldom_configuration,
            relations.RefersTo(),
            machine_non_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms,
        )
        self.db.save_relation(
            non_global_in_non_primary_zone_configuration,
            relations.RefersTo(),
            machine_non_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms,
        )

        machine_primary_ldom_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(name='primary')
        self.db.save_relation(primary_ldom_configuration, relations.RefersTo(), machine_primary_ldom_machines)

        machine_non_primary_ldom_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        non_primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(name='domain1')
        self.db.save_relation(non_primary_ldom_configuration, relations.RefersTo(), machine_non_primary_ldom_machines)

        machine_global_solaris_zone_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        global_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(zone_name='global')
        self.db.save_relation(global_zone_configuration, relations.RefersTo(), machine_global_solaris_zone_machines)
        self.db.save_relation(machine_global_solaris_zone_machines, relations.IsOn(), physical_machine)

        machine_non_global_solaris_zone_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        non_global_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(zone_name='zone1')
        self.db.save_relation(
            non_global_zone_configuration,
            relations.RefersTo(),
            machine_non_global_solaris_zone_machines,
        )

        machine_physical_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(machine_physical_machines, relations.IsOn(), physical_machine)

        machine_esxi_physical_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        esxi_machine_physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        esxi_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='esxi')
        esxi_virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        esxi_vmware_config = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        self.db.save_relation(esxi_software_component, relations.Has(), esxi_virtual_config)
        self.db.save_relation(machine_esxi_physical_machines, relations.IsOn(), esxi_machine_physical_machine)
        self.db.save_relation(esxi_software_component, relations.IsOn(), machine_esxi_physical_machines)
        self.db.save_relation(esxi_vmware_config, relations.IsA(), esxi_virtual_config)

        machine_vmware_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_config = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), machine_vmware_virtual_machines)
        self.db.save_relation(vmware_config, relations.IsA(), virtual_config)

        machine_vcenter_server_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vmware_software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='vcenter server')
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_config = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        self.db.save_relation(vmware_software, relations.IsOn(), machine_vcenter_server_machines)
        self.db.save_relation(vmware_software, relations.Manages(), virtual_config)
        self.db.save_relation(vmware_config, relations.IsA(), virtual_config)

        machine_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(
            infrastructure_factories.ConsolidatedVirtualConfigurationFactory(),
            relations.RefersTo(),
            machine_virtual_machines,
        )

        machine_lpar_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(
            machine_lpar_machines,
            relations.IsOn(),
            tangible_factories.ConsolidatedPhysicalMachineFactory(),
        )
        self.db.save_relation(
            infrastructure_factories.ConsolidatedLparConfigurationFactory(),
            relations.RefersTo(),
            machine_lpar_machines,
        )

        machine_wpar_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(
            machine_wpar_machines,
            relations.IsOn(),
            tangible_factories.ConsolidatedPhysicalMachineFactory(),
        )
        self.db.save_relation(
            infrastructure_factories.ConsolidatedWparConfigurationFactory(),
            relations.RefersTo(),
            machine_wpar_machines,
        )

        machine_ovm_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        ovm_config = infrastructure_factories.ConsolidatedOvmConfigurationFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), machine_ovm_virtual_machines)
        self.db.save_relation(ovm_config, relations.IsA(), virtual_config)

        machine_ovm_host_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vm_manager_software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='oracle vm manager')
        self.db.save_relation(vm_manager_software, relations.IsOn(), machine_ovm_host_machines)

        machine_amazon_ec2_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        amazon_cloud = infrastructure_factories.ConsolidatedCloudConfigurationFactory(provider='amazon')
        self.db.save_relation(amazon_cloud, relations.RefersTo(), machine_amazon_ec2_machines)

        machine_amazon_rds_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        amazon_rds_cloud = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
            provider='amazon',
            family='db.t3',
        )
        self.db.save_relation(amazon_rds_cloud, relations.RefersTo(), machine_amazon_rds_machines)

        machine_microsoft_azure_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        microsoft_cloud = infrastructure_factories.ConsolidatedCloudConfigurationFactory(provider='microsoft')
        self.db.save_relation(microsoft_cloud, relations.RefersTo(), machine_microsoft_azure_machines)

        machine_generic_cloud_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        generic_cloud = infrastructure_factories.ConsolidatedCloudConfigurationFactory(provider='google')
        self.db.save_relation(generic_cloud, relations.RefersTo(), machine_generic_cloud_machines)

        machine_virtual_hyperv_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        hyperv_config = infrastructure_factories.ConsolidatedHypervConfigurationFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), machine_virtual_hyperv_machines)
        self.db.save_relation(hyperv_config, relations.RefersTo(), machine_virtual_hyperv_machines)
        self.db.save_relation(hyperv_config, relations.IsA(), virtual_config)

        machine_hyperv_host_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        hyper_v_software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='hyper-v')
        self.db.save_relation(hyper_v_software, relations.IsOn(), machine_hyperv_host_machines)

        machine_ivm_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ivm_config = infrastructure_factories.ConsolidatedIvmConfigurationFactory()
        self.db.save_relation(ivm_config, relations.RefersTo(), machine_ivm_virtual_machines)

        machine_ivm_host_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ivm_manager_software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='integrity virtual machine',
        )
        self.db.save_relation(ivm_manager_software, relations.IsOn(), machine_ivm_host_machines)

        machine_vpar_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vpar_config = infrastructure_factories.ConsolidatedVparConfigurationFactory()
        self.db.save_relation(vpar_config, relations.RefersTo(), machine_vpar_virtual_machines)

        machine_managing_vpar_in_npar_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vpar_manager_software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='vpar application software',
        )
        self.db.save_relation(vpar_manager_software, relations.IsOn(), machine_managing_vpar_in_npar_machines)
        npar_config = infrastructure_factories.ConsolidatedNparConfigurationFactory()
        self.db.save_relation(npar_config, relations.RefersTo(), machine_managing_vpar_in_npar_machines)

        machine_vpar_in_npar_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        npar_config = infrastructure_factories.ConsolidatedNparConfigurationFactory()
        self.db.save_relation(npar_config, relations.RefersTo(), machine_vpar_in_npar_machines)
        vpar_config = infrastructure_factories.ConsolidatedVparConfigurationFactory()
        self.db.save_relation(vpar_config, relations.RefersTo(), machine_vpar_in_npar_machines)

        machine_npar_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        npar_config = infrastructure_factories.ConsolidatedNparConfigurationFactory()
        self.db.save_relation(npar_config, relations.RefersTo(), machine_npar_virtual_machines)

        machine_kvm_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        kvm_config = infrastructure_factories.ConsolidatedKvmConfigurationFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), machine_kvm_virtual_machines)
        self.db.save_relation(kvm_config, relations.IsA(), virtual_config)

        machine_kvm_host_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        software = infrastructure_factories.ConsolidatedSoftwareComponentFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        kvm_config = infrastructure_factories.ConsolidatedKvmConfigurationFactory()
        self.db.save_relation(machine_kvm_host_machines, relations.IsOn(), physical_machine)
        self.db.save_relation(software, relations.IsOn(), machine_kvm_host_machines)
        self.db.save_relation(software, relations.Manages(), virtual_config)
        self.db.save_relation(kvm_config, relations.IsA(), virtual_config)

        machine_generic_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        generic_virtual_config = infrastructure_factories.ConsolidatedGenericVirtualConfigurationFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), machine_generic_virtual_machines)
        self.db.save_relation(generic_virtual_config, relations.IsA(), virtual_config)

        machine_generic_host_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='generic hypervisor',
            type=SoftwareComponentType.OTHER,
        )
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        generic_virtual_config = infrastructure_factories.ConsolidatedGenericVirtualConfigurationFactory()
        self.db.save_relation(machine_generic_host_machines, relations.IsOn(), physical_machine)
        self.db.save_relation(software, relations.IsOn(), machine_generic_host_machines)
        self.db.save_relation(software, relations.Has(), virtual_config)
        self.db.save_relation(software, relations.Has(), generic_virtual_config)
        self.db.save_relation(generic_virtual_config, relations.IsA(), virtual_config)

        machine_type = utils.create_machine_type_map()

        combinations = [
            (machine_unknown, utils.MachineTypes.UNKNOWN),
            (machine_global_zone_in_primary_ldom_solaris_zones_in_ldoms, utils.MachineTypes.GLOBAL_ZONE_PRIMARY_LDOM),
            (
                machine_non_global_zone_in_primary_ldom_solaris_zones_in_ldoms,
                utils.MachineTypes.NON_GLOBAL_ZONE_PRIMARY_LDOM,
            ),
            (
                machine_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms,
                utils.MachineTypes.GLOBAL_ZONE_NON_PRIMARY_LDOM,
            ),
            (
                machine_non_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms,
                utils.MachineTypes.NON_GLOBAL_ZONE_NON_PRIMARY_LDOM,
            ),
            (machine_primary_ldom_machines, utils.MachineTypes.PRIMARY_LDOM),
            (machine_non_primary_ldom_machines, utils.MachineTypes.NON_PRIMARY_LDOM),
            (machine_global_solaris_zone_machines, utils.MachineTypes.GLOBAL_ZONE),
            (machine_non_global_solaris_zone_machines, utils.MachineTypes.NON_GLOBAL_ZONE),
            (machine_physical_machines, utils.MachineTypes.PHYSICAL),
            (machine_esxi_physical_machines, utils.MachineTypes.VMWARE_ESXI_HOST),
            (machine_vmware_virtual_machines, utils.MachineTypes.VMWARE_VIRTUAL),
            (machine_vcenter_server_machines, utils.MachineTypes.VMWARE_VCENTER_SERVER),
            (machine_virtual_machines, utils.MachineTypes.VIRTUAL),
            (machine_lpar_machines, utils.MachineTypes.LPAR),
            (machine_wpar_machines, utils.MachineTypes.WPAR),
            (machine_ovm_virtual_machines, utils.MachineTypes.OVM_VIRTUAL),
            (machine_ovm_host_machines, utils.MachineTypes.OVM_HOST),
            (machine_amazon_ec2_machines, utils.MachineTypes.EC2_INSTANCE),
            (machine_amazon_rds_machines, utils.MachineTypes.RDS_INSTANCE),
            (machine_microsoft_azure_machines, utils.MachineTypes.AZURE_INSTANCE),
            (machine_generic_cloud_machines, utils.MachineTypes.GENERIC_CLOUD_INSTANCE),
            (machine_virtual_hyperv_machines, utils.MachineTypes.HYPER_V_VIRTUAL),
            (machine_hyperv_host_machines, utils.MachineTypes.HYPER_V_HOST),
            (machine_ivm_virtual_machines, utils.MachineTypes.IVM_VIRTUAL),
            (machine_ivm_host_machines, utils.MachineTypes.IVM_HOST),
            (machine_vpar_virtual_machines, utils.MachineTypes.VPAR),
            (machine_managing_vpar_in_npar_machines, utils.MachineTypes.MANAGING_VPAR_IN_NPAR),
            (machine_vpar_in_npar_machines, utils.MachineTypes.VPAR_IN_NPAR),
            (machine_npar_virtual_machines, utils.MachineTypes.NPAR),
            (machine_kvm_virtual_machines, utils.MachineTypes.OLKVM_VIRTUAL),
            (machine_kvm_host_machines, utils.MachineTypes.OLKVM_HOST),
            (machine_generic_virtual_machines, utils.MachineTypes.GENERIC_VIRTUAL),
            (machine_generic_host_machines, utils.MachineTypes.GENERIC_HOST),
        ]

        for machine, expected_type in combinations:
            with self.subTest(expected_type=expected_type):
                self.assertEqual(expected_type, machine_type[machine])

    def test_compatible_types(self):
        with self.subTest('all MachineType entries are present on the graph'):
            self.assertCountEqual(
                list(utils.MachineTypes.__members__.values()),
                utils.COMPATIBLE_TYPES.nodes,
            )

    def test_operator_functions(self):
        with self.subTest('not_in'):
            self.assertFalse(utils.not_in('bashir', ['bashir', 'picard']))
            self.assertTrue(utils.not_in('bones', ['bashir', 'picard']))

        with self.subTest('starts_with'):
            self.assertTrue(utils.starts_with('bashir', 'bas'))
            self.assertFalse(utils.starts_with('bashir', 'pic'))
            self.assertFalse(utils.starts_with(None, 'anything'))

        with self.subTest('not_starts_with'):
            self.assertFalse(utils.not_starts_with('bashir', 'bas'))
            self.assertTrue(utils.not_starts_with('bashir', 'pic'))
            self.assertTrue(utils.not_starts_with(None, 'anything'))

    def test_check_machine_type(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='picard')
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(cluster_name='enterprise')
        self.db.save_relation(virtual_config, relations.RefersTo(), machine)
        # a shortcut to prevent needing to retrieve from the db with select_related
        machine._related[paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual] = [virtual_config]

        with self.subTest('checks is not a dict raises a ValueError'):
            with self.assertRaises(ValueError):
                utils.check_machine_type(machine, '')

        with self.subTest('checks is formatted incorrectly raises a ValueError'):
            for bad_check_type in [1, 'bashir', ()]:
                with self.assertRaises(ValueError):
                    utils.check_machine_type(
                        machine,
                        {paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: bad_check_type},
                    )

        with self.subTest('boolean checks'):
            self.assertTrue(
                utils.check_machine_type(
                    machine,
                    {
                        paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: True,
                        paths.ConsolidatedAbstractMachine.to_cloud_config: False,
                    },
                ),
            )
            self.assertFalse(
                utils.check_machine_type(
                    machine,
                    {
                        paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: False,
                        paths.ConsolidatedAbstractMachine.to_cloud_config: True,
                    },
                ),
            )

        with self.subTest('attribute value checks'):
            self.assertTrue(
                utils.check_machine_type(
                    machine,
                    {
                        paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                            (
                                all,
                                'cluster_name',
                                eq,
                                'enterprise',
                            ),
                        ],
                    },
                ),
            )
            self.assertFalse(
                utils.check_machine_type(
                    machine,
                    {
                        paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                            (
                                any,
                                'cluster_name',
                                ne,
                                'enterprise',
                            ),
                        ],
                    },
                ),
            )

        with self.subTest('return False early when testing an attrubute on a relation that is not present'):
            # relation does not exist (implicit check failure)
            self.assertFalse(
                utils.check_machine_type(
                    machine,
                    {paths.ConsolidatedAbstractMachine.to_cloud_config: [(all, 'provider', eq, 'enterprise')]},
                ),
            )

        with self.subTest('return False early when any check fails'):
            # will raise a ValueError if we try to perform the second check
            utils.check_machine_type(
                machine,
                {
                    paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                        (
                            all,
                            'cluster_name',
                            ne,
                            'enterprise',
                        ),
                    ],
                    paths.ConsolidatedAbstractMachine.to_cloud_config: 1,
                },
            )

    @mock.patch('identification.utils.MACHINE_TYPE_CHECKS')
    @mock.patch('identification.utils.HIERARCHICAL_TYPES')
    def test_get_machine_types(self, mock_hierarchical_types, mock_machine_type_checks):
        with self.subTest('hierarchical types are removed if present'):
            machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

            mock_hierarchical_types.items.return_value = [('jean luc', ['picard'])]
            mock_machine_type_checks.items.return_value = [
                ('jean luc', {paths.ConsolidatedAbstractMachine.to_cloud_config: False}),
                ('picard', {paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: False}),
            ]

            self.assertEqual(
                ['jean luc'],
                utils.get_machine_types(machine),
            )

    def test_get_all_machine_types(self):
        machine_unknown = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        machine_global_zone_in_primary_ldom_solaris_zones_in_ldoms = (
            infrastructure_factories.ConsolidatedAbstractMachineFactory()
        )
        global_in_primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            name='primary',
        )
        global_in_primary_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            zone_name='global',
        )
        self.db.save_relation(
            global_in_primary_ldom_configuration,
            relations.RefersTo(),
            machine_global_zone_in_primary_ldom_solaris_zones_in_ldoms,
        )
        self.db.save_relation(
            global_in_primary_zone_configuration,
            relations.RefersTo(),
            machine_global_zone_in_primary_ldom_solaris_zones_in_ldoms,
        )

        machine_non_global_zone_in_primary_ldom_solaris_zones_in_ldoms = (
            infrastructure_factories.ConsolidatedAbstractMachineFactory()
        )
        non_global_in_primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            name='primary',
        )
        non_global_in_primary_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            zone_name='zone1',
        )
        self.db.save_relation(
            non_global_in_primary_ldom_configuration,
            relations.RefersTo(),
            machine_non_global_zone_in_primary_ldom_solaris_zones_in_ldoms,
        )
        self.db.save_relation(
            non_global_in_primary_zone_configuration,
            relations.RefersTo(),
            machine_non_global_zone_in_primary_ldom_solaris_zones_in_ldoms,
        )

        machine_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms = (
            infrastructure_factories.ConsolidatedAbstractMachineFactory()
        )
        global_in_non_primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            name='domain1',
        )
        global_in_non_primary_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            zone_name='global',
        )
        self.db.save_relation(
            global_in_non_primary_ldom_configuration,
            relations.RefersTo(),
            machine_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms,
        )
        self.db.save_relation(
            global_in_non_primary_zone_configuration,
            relations.RefersTo(),
            machine_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms,
        )

        machine_non_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms = (
            infrastructure_factories.ConsolidatedAbstractMachineFactory()
        )
        non_global_in_non_primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            name='domain1',
        )
        non_global_in_non_primary_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            zone_name='zone1',
        )
        self.db.save_relation(
            non_global_in_non_primary_ldom_configuration,
            relations.RefersTo(),
            machine_non_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms,
        )
        self.db.save_relation(
            non_global_in_non_primary_zone_configuration,
            relations.RefersTo(),
            machine_non_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms,
        )

        machine_primary_ldom_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(name='primary')
        self.db.save_relation(primary_ldom_configuration, relations.RefersTo(), machine_primary_ldom_machines)

        machine_non_primary_ldom_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        non_primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(name='domain1')
        self.db.save_relation(non_primary_ldom_configuration, relations.RefersTo(), machine_non_primary_ldom_machines)

        machine_global_solaris_zone_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        global_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(zone_name='global')
        self.db.save_relation(global_zone_configuration, relations.RefersTo(), machine_global_solaris_zone_machines)
        self.db.save_relation(machine_global_solaris_zone_machines, relations.IsOn(), physical_machine)

        machine_non_global_solaris_zone_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        non_global_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(zone_name='zone1')
        self.db.save_relation(
            non_global_zone_configuration,
            relations.RefersTo(),
            machine_non_global_solaris_zone_machines,
        )

        machine_physical_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(machine_physical_machines, relations.IsOn(), physical_machine)

        machine_esxi_physical_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        esxi_machine_physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        esxi_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='esxi')
        esxi_virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        esxi_vmware_config = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        self.db.save_relation(esxi_software_component, relations.Has(), esxi_virtual_config)
        self.db.save_relation(machine_esxi_physical_machines, relations.IsOn(), esxi_machine_physical_machine)
        self.db.save_relation(esxi_software_component, relations.IsOn(), machine_esxi_physical_machines)
        self.db.save_relation(esxi_vmware_config, relations.IsA(), esxi_virtual_config)

        machine_vmware_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_config = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), machine_vmware_virtual_machines)
        self.db.save_relation(vmware_config, relations.IsA(), virtual_config)

        machine_vcenter_server_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vmware_software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='vcenter server')
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_config = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        self.db.save_relation(vmware_software, relations.IsOn(), machine_vcenter_server_machines)
        self.db.save_relation(vmware_software, relations.Manages(), virtual_config)
        self.db.save_relation(vmware_config, relations.IsA(), virtual_config)

        machine_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(
            infrastructure_factories.ConsolidatedVirtualConfigurationFactory(),
            relations.RefersTo(),
            machine_virtual_machines,
        )

        machine_lpar_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(
            machine_lpar_machines,
            relations.IsOn(),
            tangible_factories.ConsolidatedPhysicalMachineFactory(),
        )
        self.db.save_relation(
            infrastructure_factories.ConsolidatedLparConfigurationFactory(),
            relations.RefersTo(),
            machine_lpar_machines,
        )

        machine_wpar_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(
            machine_wpar_machines,
            relations.IsOn(),
            tangible_factories.ConsolidatedPhysicalMachineFactory(),
        )
        self.db.save_relation(
            infrastructure_factories.ConsolidatedWparConfigurationFactory(),
            relations.RefersTo(),
            machine_wpar_machines,
        )

        machine_ovm_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        ovm_config = infrastructure_factories.ConsolidatedOvmConfigurationFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), machine_ovm_virtual_machines)
        self.db.save_relation(ovm_config, relations.IsA(), virtual_config)

        machine_ovm_host_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vm_manager_software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='oracle vm manager')
        self.db.save_relation(vm_manager_software, relations.IsOn(), machine_ovm_host_machines)

        machine_amazon_ec2_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        amazon_cloud = infrastructure_factories.ConsolidatedCloudConfigurationFactory(provider='amazon')
        self.db.save_relation(amazon_cloud, relations.RefersTo(), machine_amazon_ec2_machines)

        machine_amazon_rds_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        amazon_rds_cloud = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
            provider='amazon',
            family='db.t3',
        )
        self.db.save_relation(amazon_rds_cloud, relations.RefersTo(), machine_amazon_rds_machines)

        machine_microsoft_azure_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        microsoft_cloud = infrastructure_factories.ConsolidatedCloudConfigurationFactory(provider='microsoft')
        self.db.save_relation(microsoft_cloud, relations.RefersTo(), machine_microsoft_azure_machines)

        machine_generic_cloud_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        generic_cloud = infrastructure_factories.ConsolidatedCloudConfigurationFactory(provider='google')
        self.db.save_relation(generic_cloud, relations.RefersTo(), machine_generic_cloud_machines)

        machine_virtual_hyperv_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        hyperv_config = infrastructure_factories.ConsolidatedHypervConfigurationFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), machine_virtual_hyperv_machines)
        self.db.save_relation(hyperv_config, relations.RefersTo(), machine_virtual_hyperv_machines)
        self.db.save_relation(hyperv_config, relations.IsA(), virtual_config)

        machine_hyperv_host_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        hyper_v_software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='hyper-v')
        self.db.save_relation(hyper_v_software, relations.IsOn(), machine_hyperv_host_machines)

        machine_ivm_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ivm_config = infrastructure_factories.ConsolidatedIvmConfigurationFactory()
        self.db.save_relation(ivm_config, relations.RefersTo(), machine_ivm_virtual_machines)

        machine_ivm_host_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ivm_manager_software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='integrity virtual machine',
        )
        self.db.save_relation(ivm_manager_software, relations.IsOn(), machine_ivm_host_machines)

        machine_vpar_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vpar_config = infrastructure_factories.ConsolidatedVparConfigurationFactory()
        self.db.save_relation(vpar_config, relations.RefersTo(), machine_vpar_virtual_machines)

        machine_managing_vpar_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        managing_vpar_config = infrastructure_factories.ConsolidatedVparConfigurationFactory()
        self.db.save_relation(managing_vpar_config, relations.RefersTo(), machine_managing_vpar_machines)
        vpar_manager_software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='vpar application software',
        )
        self.db.save_relation(vpar_manager_software, relations.IsOn(), machine_managing_vpar_machines)

        machine_managing_vpar_in_npar_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        managing_vpar_config = infrastructure_factories.ConsolidatedVparConfigurationFactory()
        self.db.save_relation(managing_vpar_config, relations.RefersTo(), machine_managing_vpar_in_npar_machines)
        vpar_manager_software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='vpar application software',
        )
        self.db.save_relation(vpar_manager_software, relations.IsOn(), machine_managing_vpar_in_npar_machines)
        npar_config = infrastructure_factories.ConsolidatedNparConfigurationFactory()
        self.db.save_relation(npar_config, relations.RefersTo(), machine_managing_vpar_in_npar_machines)

        machine_vpar_in_npar_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        npar_config = infrastructure_factories.ConsolidatedNparConfigurationFactory()
        self.db.save_relation(npar_config, relations.RefersTo(), machine_vpar_in_npar_machines)
        vpar_config = infrastructure_factories.ConsolidatedVparConfigurationFactory()
        self.db.save_relation(vpar_config, relations.RefersTo(), machine_vpar_in_npar_machines)

        machine_npar_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        npar_config = infrastructure_factories.ConsolidatedNparConfigurationFactory()
        self.db.save_relation(npar_config, relations.RefersTo(), machine_npar_virtual_machines)

        machine_kvm_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        kvm_config = infrastructure_factories.ConsolidatedKvmConfigurationFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), machine_kvm_virtual_machines)
        self.db.save_relation(kvm_config, relations.IsA(), virtual_config)

        machine_kvm_host_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        software = infrastructure_factories.ConsolidatedSoftwareComponentFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        kvm_config = infrastructure_factories.ConsolidatedKvmConfigurationFactory()
        self.db.save_relation(machine_kvm_host_machines, relations.IsOn(), physical_machine)
        self.db.save_relation(software, relations.IsOn(), machine_kvm_host_machines)
        self.db.save_relation(software, relations.Manages(), virtual_config)
        self.db.save_relation(kvm_config, relations.IsA(), virtual_config)

        machine_generic_virtual_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        generic_virtual_config = infrastructure_factories.ConsolidatedGenericVirtualConfigurationFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), machine_generic_virtual_machines)
        self.db.save_relation(generic_virtual_config, relations.IsA(), virtual_config)

        machine_generic_host_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        software = infrastructure_factories.ConsolidatedSoftwareComponentFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        generic_virtual_config = infrastructure_factories.ConsolidatedGenericVirtualConfigurationFactory()
        self.db.save_relation(machine_generic_host_machines, relations.IsOn(), physical_machine)
        self.db.save_relation(software, relations.IsOn(), machine_generic_host_machines)
        self.db.save_relation(software, relations.Has(), virtual_config)
        self.db.save_relation(software, relations.Has(), generic_virtual_config)
        self.db.save_relation(generic_virtual_config, relations.IsA(), virtual_config)

        machine_type = utils.get_all_machine_types()

        combinations = [
            (machine_unknown, [utils.MachineTypes.UNKNOWN]),
            (
                machine_global_zone_in_primary_ldom_solaris_zones_in_ldoms,
                [utils.MachineTypes.GLOBAL_ZONE, utils.MachineTypes.PRIMARY_LDOM],
            ),
            (
                machine_non_global_zone_in_primary_ldom_solaris_zones_in_ldoms,
                [utils.MachineTypes.NON_GLOBAL_ZONE, utils.MachineTypes.PRIMARY_LDOM],
            ),
            (
                machine_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms,
                [utils.MachineTypes.GLOBAL_ZONE, utils.MachineTypes.NON_PRIMARY_LDOM],
            ),
            (
                machine_non_global_zone_in_non_primary_ldom_solaris_zones_in_ldoms,
                [utils.MachineTypes.NON_GLOBAL_ZONE, utils.MachineTypes.NON_PRIMARY_LDOM],
            ),
            (machine_primary_ldom_machines, [utils.MachineTypes.PRIMARY_LDOM]),
            (machine_non_primary_ldom_machines, [utils.MachineTypes.NON_PRIMARY_LDOM]),
            (machine_global_solaris_zone_machines, [utils.MachineTypes.GLOBAL_ZONE, utils.MachineTypes.PHYSICAL]),
            (machine_non_global_solaris_zone_machines, [utils.MachineTypes.NON_GLOBAL_ZONE]),
            (machine_physical_machines, [utils.MachineTypes.PHYSICAL]),
            (machine_esxi_physical_machines, [utils.MachineTypes.VMWARE_ESXI_HOST, utils.MachineTypes.PHYSICAL]),
            (machine_vmware_virtual_machines, [utils.MachineTypes.VMWARE_VIRTUAL]),
            (machine_vcenter_server_machines, [utils.MachineTypes.VMWARE_VCENTER_SERVER]),
            (machine_virtual_machines, [utils.MachineTypes.VIRTUAL]),
            (machine_lpar_machines, [utils.MachineTypes.LPAR]),
            (machine_wpar_machines, [utils.MachineTypes.WPAR]),
            (machine_ovm_virtual_machines, [utils.MachineTypes.OVM_VIRTUAL]),
            (machine_ovm_host_machines, [utils.MachineTypes.OVM_HOST]),
            (machine_amazon_ec2_machines, [utils.MachineTypes.EC2_INSTANCE]),
            (machine_amazon_rds_machines, [utils.MachineTypes.RDS_INSTANCE]),
            (machine_microsoft_azure_machines, [utils.MachineTypes.AZURE_INSTANCE]),
            (machine_generic_cloud_machines, [utils.MachineTypes.GENERIC_CLOUD_INSTANCE]),
            (machine_virtual_hyperv_machines, [utils.MachineTypes.HYPER_V_VIRTUAL]),
            (machine_hyperv_host_machines, [utils.MachineTypes.HYPER_V_HOST]),
            (machine_ivm_virtual_machines, [utils.MachineTypes.IVM_VIRTUAL]),
            (machine_ivm_host_machines, [utils.MachineTypes.IVM_HOST]),
            (machine_vpar_virtual_machines, [utils.MachineTypes.VPAR]),
            (machine_managing_vpar_machines, [utils.MachineTypes.MANAGING_VPAR]),
            (
                machine_managing_vpar_in_npar_machines,
                [
                    utils.MachineTypes.MANAGING_VPAR,
                    utils.MachineTypes.NPAR,
                ],
            ),
            (
                machine_vpar_in_npar_machines,
                [
                    utils.MachineTypes.VPAR,
                    utils.MachineTypes.NPAR,
                ],
            ),
            (machine_npar_virtual_machines, [utils.MachineTypes.NPAR]),
            (machine_kvm_virtual_machines, [utils.MachineTypes.OLKVM_VIRTUAL]),
            (machine_kvm_host_machines, [utils.MachineTypes.OLKVM_HOST, utils.MachineTypes.PHYSICAL]),
            (machine_generic_virtual_machines, [utils.MachineTypes.GENERIC_VIRTUAL]),
            (machine_generic_host_machines, [utils.MachineTypes.GENERIC_HOST, utils.MachineTypes.PHYSICAL]),
        ]

        for machine, expected_type in combinations:
            with self.subTest(expected_type=expected_type):
                self.assertCountEqual(expected_type, machine_type[machine])

    def test_get_machine_host(self):
        machine_unknown = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        machine_ovm_missing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        machine_ovm = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        software_ovm = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='oracle vm manager')
        machine_host_ovm = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine_ovm = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), machine_ovm)
        self.db.save_relation(software_ovm, relations.Manages(), virtual_config)
        self.db.save_relation(software_ovm, relations.IsOn(), machine_host_ovm)
        self.db.save_relation(machine_host_ovm, relations.IsOn(), physical_machine_ovm)

        machine_type = {
            machine_unknown: utils.MachineTypes.UNKNOWN,
            machine_ovm_missing_host: utils.MachineTypes.OVM_VIRTUAL,
            machine_ovm: utils.MachineTypes.OVM_VIRTUAL,
        }

        with self.subTest('Machine of unknown type with no related objects'):
            self.assertIsNone(utils.get_machine_host(machine_unknown, machine_type))

        with self.subTest('Machine of type OVM but with no related objects'):
            self.assertIsNone(utils.get_machine_host(machine_ovm_missing_host, machine_type))

        with self.subTest('Machine of type OVM with a host'):
            self.assertEqual(machine_host_ovm, utils.get_machine_host(machine_ovm, machine_type))

    def test_get_applied_tags_for_model(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        with self.subTest('no tags'):
            result = utils.get_applied_tags_for_model(machine)
            self.assertCountEqual([], result)

        other_tag_1 = tag_factories.ConsolidatedTagFactory(key='name', value='picard', provided=False)
        self.db.save_relation(other_tag_1, relations.AppliesTo(), machine)

        with self.subTest('a non-provided tag'):
            result = utils.get_applied_tags_for_model(machine)
            self.assertCountEqual(
                [other_tag_1],
                result,
            )

        provided_tag_1 = tag_factories.ConsolidatedTagFactory(key='name', value='bashir', provided=True)
        self.db.save_relation(provided_tag_1, relations.AppliesTo(), machine)

        with self.subTest('provided tag is prefered over non-provided tag with same key'):
            result = utils.get_applied_tags_for_model(machine)
            self.assertCountEqual(
                [provided_tag_1],
                result,
            )

        other_key_tag = tag_factories.ConsolidatedTagFactory(key='starfleet', value='enterprise', provided=False)
        self.db.save_relation(other_key_tag, relations.AppliesTo(), machine)

        with self.subTest('non-provided tag with other key is not overruled'):
            result = utils.get_applied_tags_for_model(machine)
            self.assertCountEqual(
                [provided_tag_1, other_key_tag],
                result,
            )

        other_tag_2 = tag_factories.ConsolidatedTagFactory(key='name', value='kirk', provided=False)
        other_tag_3 = tag_factories.ConsolidatedTagFactory(key='name', value='crusher', provided=False)

        self.db.save_relation(other_tag_2, relations.AppliesTo(), machine)
        self.db.save_relation(other_tag_3, relations.AppliesTo(), machine)

        with self.subTest('provided tag is prefered over multiple non-provided tags with same key'):
            result = utils.get_applied_tags_for_model(machine)
            self.assertCountEqual(
                [provided_tag_1, other_key_tag],
                result,
            )

        provided_tag_2 = tag_factories.ConsolidatedTagFactory(key='name', value='riker', provided=True)

        self.db.save_relation(provided_tag_2, relations.AppliesTo(), machine)

        with self.subTest('multiple provided tags prefered over multiple non-provided tags with same key'):
            result = utils.get_applied_tags_for_model(machine)
            self.assertCountEqual(
                [provided_tag_1, provided_tag_2, other_key_tag],
                result,
            )

    def test_get_java_products(self):
        java_product = products_factories.SoftwareProductFactory(
            name=ProductName.JAVA.value,
            publisher='sun',
        )
        other_product = products_factories.SoftwareProductFactory(
            name='bashir',
            publisher='sun',
        )

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory()
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(java_product, relations.Covers(), software_component)

        with self.subTest(
            'list of products is returned for software component with java product and no related software components',
        ):
            software_products = utils.get_java_products(abstract_machine)
            self.assertIn(java_product, software_products)
            self.assertDictEqual(software_products[0]._related, {})

        with self.subTest(
            'list of products is returned for software component with java product and with related software components',
        ):
            software_products = utils.get_java_products(abstract_machine, get_related_software=True)
            self.assertIn(java_product, software_products)
            self.assertDictEqual(
                software_products[0]._related,
                {'relation_covers__TO__consolidated_infrastructure_software_component': [software_component]},
            )

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory()
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(other_product, relations.Covers(), software_component)

        with self.subTest('empty list is returned for not java products covering software component'):
            self.assertFalse(utils.get_java_products(abstract_machine))
