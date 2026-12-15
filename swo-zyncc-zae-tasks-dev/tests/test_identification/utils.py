# %%
import types

from functools import partial

from zae_data_models import infrastructure, relations
from zae_data_models.base_models import ConsolidatedMixin
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.test.factories import (
    files_factories,
    fnms_factories,
    infrastructure_factories,
    licensing_factories,
    products_factories,
    provided_factories,
    snow_factories,
    tag_factories,
    tangible_factories,
)
from taskrunner.test.utils import ArangoZaeTestCase

from inventory.features import DbFeatureName, OemFeatureName
from inventory.licenses import License
from inventory.products import ProductName
from licensing.metrics import METRICS
from shared import consolidated_paths as paths
from transformations.lookup_tables.vmware.versions import ALL_VCENTERS_LICENSING, VCENTER_LICENSING


class CatalogTestMixin:
    """This mixin adds a catalog testing method which checks the validity of a identification catalog."""

    maxDiff = None

    def assert_valid_scenarios(self, scenarios):
        valid_key_types = {
            'name': str,
            'model_class': ConsolidatedMixin,
            'filters': dict,
            'product': dict,
            'validator': types.FunctionType | partial,
        }

        for scenario in scenarios:
            self.assertIn('name', scenario, 'Scenarios should have a name')

            with self.subTest(name=scenario['name']):
                # Check if only valid keys are used and that their values are the correct type
                for key, value in scenario.items():
                    if key == 'model_class':
                        self.assertTrue(
                            issubclass(value, valid_key_types[key]),
                            msg='Model class is not a subclass of the expected type',
                        )
                    else:
                        self.assertIsInstance(value, valid_key_types[key])

                # Sanity checks
                self.assertIn('model_class', scenario, 'Scenarios should have a model_class')
                self.assertIn('product', scenario, 'Scenarios should have a product dict')


class TaggableMixin:
    """This mixin provides a utility method related to tagging."""

    def generate_business_unit_tag_from_provided_model(self, provided_model, target):
        """Create a business_unit tag using bu_location from a provided Raw Data Record and apply it to the target."""
        bu_tag = tag_factories.ConsolidatedTagFactory(
            key='business_unit',
            value=provided_model.bu_location,
            provided=True,
        )
        self.db.save_relation(bu_tag, relations.AppliesTo(), target)


class LicensableUnitMixin:
    """This mixin provides a method to add licensable unit to abstract machine.

    Note that in reality some of the metrics can have the same values (e.g.
    ovm_x86_standalone_host and physical_machine_host), however the simplification
    made for testing purposes (using index as metric value) is thought to be acceptable.

    """

    def add_licensable_unit(self, abstract_machine):
        # TODO: Only use metrics which are applicable to certain infrastructure and hosts
        metrics_keys = [metric['key'] for metric in METRICS]
        licensable_unit = licensing_factories.LicensableUnitFactory(
            **{metric_key: index for index, metric_key in enumerate(metrics_keys)},
        )
        self.db.save_relation(licensable_unit, relations.BelongsTo(), abstract_machine)


class HardwareInfrastructureMixin(ArangoZaeTestCase, TaggableMixin):
    """Each method in this class generates known hardware infrastructures.

    Those infrastructures can be combined with middleware and database infrastructures. All the infrastructure scenarios
    can be found in https://softwareone-services.atlassian.net/wiki/spaces/zcd/pages/359835473/Data+Model+Usage+Scenarios.

    """

    def generate_cloud_machine_infrastructure(self, ocpu=True):
        """Generate infrastructure for cloud machines.

        Args:
            ocpu (bool, optional): if True, create cloud ocpu infrastructure,
                otherwise vcpu cloud infrastructure is created. Defaults to True.

        Returns:
            class ConsolidatedAbstractMachine: abstract machine, which is cloud host.

        """
        cloud_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            domain_name=None,
            name='mercury',
            number_of_logical_processors=16,
        )
        operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            edition=None,
            name=None,
            publisher='reliant',
            type=SoftwareComponentType.OPERATING_SYSTEM,
            version=None,
        )
        cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
            family=None,
            hyperthreading=True,
            instance_type=None,
            provider='oracle' if ocpu else 'amazon',
            ocpu=2 if ocpu else None,
        )

        raw_data_model = fnms_factories.InventoryDeviceFactory()
        evidence_file = files_factories.EvidenceFileFactory(
            name='star_trek.xml',
            inferred=True,
        )
        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='badlands',
            env='turkana',
            machine_name=cloud_machine.name,
        )
        self.generate_business_unit_tag_from_provided_model(machine_completeness, cloud_machine)

        self.db.save_relation(raw_data_model, relations.FoundIn(), evidence_file)
        self.db.save_relation(raw_data_model, relations.Proves(), cloud_machine)
        self.db.save_relation(machine_completeness, relations.Proves(), cloud_machine)

        self.db.save_relation(operating_system, relations.IsOn(), cloud_machine)
        self.db.save_relation(cloud_configuration, relations.RefersTo(), cloud_machine)

        return cloud_machine

    def generate_ibm_lpar_machine_infrastructure(self, cpu_pool=False):
        """Generate infrastructure for ibm lpar machines.

        Args:
            cpu_pool (bool, optional): if True, create cpu pool / shared infrastructure (with two
                cpu pool configurations). Defaults to False.

        Returns:
            list: abstract machines, which are ibm lpar machines.

        """
        ibm_lpar_machines = []
        ibm_lpar_host = tangible_factories.ConsolidatedPhysicalMachineFactory(
            manufacturer='bashir',
            family=None,
            model=None,
            number_of_sockets=246,
            number_of_cpus=357,
            serial_number='11-22-33-444',
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='sun',
            family='ultrasparc',
            model='t1-',
            speed=101,
            number_of_cores=5,
            threads_per_core=6,
        )
        self.db.save_relation(ibm_lpar_host, relations.Contains(), cpu)

        operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='invincible',
            type=SoftwareComponentType.OPERATING_SYSTEM,
            name=None,
            edition=None,
            version=None,
        )
        if cpu_pool:
            cpu_pool_configurations = [
                infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory(
                    id=1234,
                    active_cpus=2,
                ),
                infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory(
                    id=5678,
                    active_cpus=3,
                ),
            ]
            for cpu_pool_configuration, name in zip(
                cpu_pool_configurations,
                ['pluto', 'proxima_centauri'],
                strict=True,
            ):
                modes = ['capped', 'uncapped']
                for mode, domain_name in zip(modes, ['one', 'two'], strict=True):
                    ibm_lpar_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                        name=name,
                        domain_name=domain_name,
                        number_of_logical_processors=222,
                    )
                    ibm_lpar_machines.append(ibm_lpar_machine)

                    lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
                        mode=mode,
                        type='shared',
                        entitled_capacity=3,
                        online_virtual_cpus=4,
                    )
                    machine_completeness = provided_factories.MachineCompletenessFactory(
                        bu_location='nekrit',
                        env='betazed',
                        machine_name=name,
                    )
                    self.generate_business_unit_tag_from_provided_model(machine_completeness, ibm_lpar_machine)

                    self.db.save_relation(ibm_lpar_machine, relations.IsOn(), ibm_lpar_host)
                    self.db.save_relation(operating_system, relations.IsOn(), ibm_lpar_machine)
                    self.db.save_relation(lpar_configuration, relations.RefersTo(), ibm_lpar_machine)
                    self.db.save_relation(lpar_configuration, relations.PointsTo(), cpu_pool_configuration)
                    self.db.save_relation(machine_completeness, relations.Proves(), ibm_lpar_machine)

                self.db.save_relation(cpu_pool_configuration, relations.RefersTo(), ibm_lpar_host)

        else:
            ibm_lpar_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                name='wolf',
                domain_name='zero',
                number_of_logical_processors=359,
            )
            ibm_lpar_machines.append(ibm_lpar_machine)

            lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
                mode='capped',
                type='dedicated',
                entitled_capacity=2,
                online_virtual_cpus=3,
            )
            machine_completeness = provided_factories.MachineCompletenessFactory(
                bu_location='delphic',
                env='cardassia',
                machine_name=ibm_lpar_machine.name,
            )
            self.generate_business_unit_tag_from_provided_model(machine_completeness, ibm_lpar_machine)

            self.db.save_relation(ibm_lpar_machine, relations.IsOn(), ibm_lpar_host)
            self.db.save_relation(operating_system, relations.IsOn(), ibm_lpar_machine)
            self.db.save_relation(lpar_configuration, relations.RefersTo(), ibm_lpar_machine)
            self.db.save_relation(machine_completeness, relations.Proves(), ibm_lpar_machine)

        return ibm_lpar_machines

    def generate_ovm_x86_machine_infrastructure(self, ovm_hosts=None, cpu_pool=False):
        """Generate infrastructure for ovm x86 machines.

        Args:
            ovm_hosts (list, optional): List of OVM host machines, if not provided one or more will be created.
                Defaults to None.
            cpu_pool (bool, optional): if True, create cpu pool infrastructure. Otherwise it
                covers sub capacity scenario. Defaults to False.

        Returns:
            class ConsolidatedAbstractMachine: abstract machine, which is ovm x86 machine.
            list: abstract machine(s), which are hosts of ovm x86 structure.

        """
        clusters_names = None
        if ovm_hosts is None:
            if cpu_pool:
                host_domain_names = ['alpha', 'beta']
                clusters_names = ['voyager']
            else:  # sub capacity scenario
                host_domain_names = ['gamma']
            ovm_hosts = []
            for host_domain_name in host_domain_names:
                ovm_host, _ = self.generate_standalone_physical_machine_infrastructure(
                    host_domain_name=host_domain_name,
                )
                ovm_hosts.append(ovm_host)

        [virtual_configuration] = self.generate_datacenter_cluster_configuration(clusters_names=clusters_names)
        ovm_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='venus',
            domain_name=None,
            number_of_logical_processors=222,
        )
        operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='discovery',
            type=SoftwareComponentType.OPERATING_SYSTEM,
            name=None,
            edition=None,
            version=None,
        )
        ovm_configuration = infrastructure_factories.ConsolidatedOvmConfigurationFactory(
            cpu_affinity='2',
        )
        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='spatial',
            env='qonos',
            machine_name=ovm_machine.name,
        )
        self.generate_business_unit_tag_from_provided_model(machine_completeness, ovm_machine)

        self.db.save_relation(virtual_configuration, relations.RefersTo(), ovm_machine)
        self.db.save_relation(operating_system, relations.IsOn(), ovm_machine)
        self.db.save_relation(ovm_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(machine_completeness, relations.Proves(), ovm_machine)

        for ovm_host in ovm_hosts:
            software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                name='oracle vm manager',
                type=SoftwareComponentType.OTHER,
            )

            self.db.save_relation(software_component, relations.IsOn(), ovm_host)
            self.db.save_relation(software_component, relations.Manages(), virtual_configuration)

        return ovm_machine, ovm_hosts

    def generate_oracle_linux_kvm_machine_infrastructure(self, kvm_hosts=None):
        """Generate infrastructure for oracle linux kvm machines.

        Returns:
            class ConsolidatedAbstractMachine: abstract machine, which is oracle linux kvm machine.
            list: abstract machine(s), which are hosts of oracle linux kvm structure.

        """
        clusters_names = None
        if kvm_hosts is None:
            kvm_hosts = []
            kvm_host, _ = self.generate_standalone_physical_machine_infrastructure(
                host_domain_name='gamma',
                operating_system=False,
            )
            kvm_hosts.append(kvm_host)

        [virtual_configuration] = self.generate_datacenter_cluster_configuration(clusters_names=clusters_names)
        kvm_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='venus',
            domain_name=None,
            number_of_logical_processors=222,
        )
        operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='discovery',
            type=SoftwareComponentType.OPERATING_SYSTEM,
            name=None,
            edition=None,
            version=None,
        )
        kvm_configuration = infrastructure_factories.ConsolidatedKvmConfigurationFactory(
            cpu_affinity='2',
        )
        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='spatial',
            env='qonos',
            machine_name=kvm_machine.name,
        )
        self.generate_business_unit_tag_from_provided_model(machine_completeness, kvm_machine)

        self.db.save_relation(virtual_configuration, relations.RefersTo(), kvm_machine)
        self.db.save_relation(operating_system, relations.IsOn(), kvm_machine)
        self.db.save_relation(kvm_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(machine_completeness, relations.Proves(), kvm_machine)

        for kvm_host in kvm_hosts:
            software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                name='linux',
                publisher='oracle',
                type=SoftwareComponentType.OPERATING_SYSTEM,
                edition=None,
                version=None,
            )

            self.db.save_relation(software_component, relations.IsOn(), kvm_host)
            self.db.save_relation(software_component, relations.Manages(), virtual_configuration)

        return kvm_machine, kvm_hosts

    def generate_ldom_machine_infrastructure(self, ldom_host=None):
        """Generate infrastructure for ovm sparc (ldom) machines.

        Args:
            ldom_host (class, optional): if specified create ldom infrastructure on the specified host.
                Otherwise use physical standalone machine as a host. Defaults to None.

        Returns:
            class ConsolidatedAbstractMachine: abstract machine, which is ovm sparc machine.
            class ConsolidatedAbstractMachine: abstract machine, which is ovm sparc host.

        """
        if ldom_host is None:
            ldom_host, _ = self.generate_standalone_physical_machine_infrastructure(host_domain_name='lambda')

        ldom_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='1.0',
            type=SoftwareComponentType.OTHER,
        )
        primary_ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            name='primary',
            max_cores=9,
        )

        self.db.save_relation(ldom_manager, relations.IsOn(), ldom_host)
        self.db.save_relation(ldom_manager, relations.Manages(), primary_ldom_configuration)
        self.db.save_relation(primary_ldom_configuration, relations.RefersTo(), ldom_host)

        ldom_machines = []
        for ldom_machine_name in ['earth', 'moon']:
            ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(max_cores=10)
            ldom_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                number_of_logical_processors=12,
                name=ldom_machine_name,
                domain_name=None,
            )
            operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                publisher='pasteur',
                type=SoftwareComponentType.OPERATING_SYSTEM,
                name=ldom_machine_name,
                edition=None,
                version=None,
            )
            machine_completeness = provided_factories.MachineCompletenessFactory(
                bu_location='barrier',
                env='pahvos',
                machine_name=ldom_machine_name,
            )
            self.generate_business_unit_tag_from_provided_model(machine_completeness, ldom_machine)
            ldom_machines.append(ldom_machine)
            self.db.save_relation(machine_completeness, relations.Proves(), ldom_machine)

            self.db.save_relation(ldom_configuration, relations.RefersTo(), ldom_machine)
            self.db.save_relation(operating_system, relations.IsOn(), ldom_machine)
            self.db.save_relation(ldom_manager, relations.Manages(), ldom_configuration)

        return ldom_machines, ldom_host

    def generate_solaris_zone_machine_infrastructure(self, pset=False, host_machine=None):
        """Generate infrastructure for solaris zone machines.

        Args:
            pset (bool, optional): if True, create pset solaris zone infrastructure. Otherwise it
                creates capped solaris zone infrastructure. Defaults to False.
            host_machine (class, optional): abstract machine object, which can be a host for solaris zone
                machine e.g. ovm sparc machine. Defaults to None.

        Raises:
            ValueError: when both capped_solaris_zone and pset_solaris_zone are True.

        Returns:
            list: list of abstract machine objects, which are solaris zone machine.
            class ConsolidatedAbstractMachine: abstract machine, which is solaris zone host.

        """
        if host_machine is None:
            solaris_zone_host, _ = self.generate_standalone_physical_machine_infrastructure(
                host_domain_name='mu',
                operating_system=False,
            )
            solaris_zone_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                name='sunos',
                type=SoftwareComponentType.OPERATING_SYSTEM,
                publisher=None,
                edition=None,
                version=None,
            )
            self.db.save_relation(solaris_zone_manager, relations.IsOn(), solaris_zone_host)
        else:
            solaris_zone_host = host_machine
            # update operating system from the host machine - we only need sunos operating system
            path_to_software_component = paths.ConsolidatedAbstractMachine.to_software_component
            solaris_zone_manager = self.db.get_one_related(
                solaris_zone_host,
                path_to_software_component,
                type=SoftwareComponentType.OPERATING_SYSTEM,
            )
            self.db.update(solaris_zone_manager._id, {'name': 'sunos'})

        global_zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=444,
            capped_cores=None,
            zone_name='global',
        )
        self.db.save_relation(solaris_zone_manager, relations.Manages(), global_zone_configuration)
        self.db.save_relation(global_zone_configuration, relations.RefersTo(), solaris_zone_host)

        solaris_zone_machines = []
        for solaris_zone_machine_name in ['mars', 'phobos']:
            if pset:
                zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
                    capped_cpus=22,
                    capped_cores=None,
                    zone_name=f'celestial {solaris_zone_machine_name}',
                )
                zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory(
                    pool_name=f'celestial pool {solaris_zone_machine_name}',
                )
                pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(
                    max=3,
                    size=0,
                )

                self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
                self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
            else:
                zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
                    zone_name=f'celestial {solaris_zone_machine_name}',
                    capped_cores=None,
                    capped_cpus=333,
                )

            solaris_zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                name=solaris_zone_machine_name,
                domain_name=None,
            )
            operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                publisher='friendship',
                type=SoftwareComponentType.OPERATING_SYSTEM,
                name=solaris_zone_machine_name,
                edition=None,
                version=None,
            )
            machine_completeness = provided_factories.MachineCompletenessFactory(
                bu_location='klingon',
                env='pentraus',
                machine_name=solaris_zone_machine_name,
            )
            self.generate_business_unit_tag_from_provided_model(machine_completeness, solaris_zone_machine)

            self.db.save_relation(machine_completeness, relations.Proves(), solaris_zone_machine)
            solaris_zone_machines.append(solaris_zone_machine)

            self.db.save_relation(operating_system, relations.IsOn(), solaris_zone_machine)
            self.db.save_relation(zone_configuration, relations.RefersTo(), solaris_zone_machine)
            self.db.save_relation(solaris_zone_manager, relations.Manages(), zone_configuration)

        return solaris_zone_machines, solaris_zone_host

    def generate_standalone_physical_machine_infrastructure(self, host_domain_name=None, operating_system=True):
        """Generate infrastructure for standalone physical machines.

        Args:
            host_domain_name (str, optional): domain name of the host. Defaults to None.
            operating_system (bool, optional): if True, adds operating system to host machine. Defaults to False.

        Returns:
            class ConsolidatedAbstractMachine: abstract machine, which is a machine on a physical host.
            class ConsolidatedPhysicalMachine: physical machine, which is a host.

        """
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='sun',
            domain_name=host_domain_name,
            number_of_logical_processors=11,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            manufacturer='julian',
            family=None,
            model=None,
            number_of_sockets=123,
            number_of_cpus=456,
            serial_number='98-76-54-321',
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='beverly',
            family=None,
            model=None,
            speed=789,
            number_of_cores=2,
            threads_per_core=3,
        )
        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='bajoran',
            env='nimbus',
            machine_name=abstract_machine.name,
        )
        self.generate_business_unit_tag_from_provided_model(machine_completeness, abstract_machine)

        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(machine_completeness, relations.Proves(), abstract_machine)

        if operating_system:
            operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                publisher='defiant',
                type=SoftwareComponentType.OPERATING_SYSTEM,
                name=None,
                edition=None,
                version=None,
            )
            self.db.save_relation(operating_system, relations.IsOn(), abstract_machine)

        return abstract_machine, physical_machine

    def generate_hyper_v_machine_infrastructure(self, hyper_v_hosts=None):
        """Generate infrastructure for Hyper-V machines.

        Returns:
            class ConsolidatedAbstractMachine: abstract machine, which is hyper-v machine.
            list: abstract machine(s), which are hosts of hyper-v structure.

        """
        if hyper_v_hosts is None:
            hyper_v_hosts = []
            hyper_v_host, _ = self.generate_standalone_physical_machine_infrastructure(
                host_domain_name='gamma',
                operating_system=False,
            )
            hyper_v_hosts.append(hyper_v_host)

        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        hyper_v_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='venus',
            domain_name=None,
            number_of_logical_processors=222,
        )
        operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='discovery',
            type=SoftwareComponentType.OPERATING_SYSTEM,
            name=None,
            edition=None,
            version=None,
        )
        hyper_v_configuration = infrastructure_factories.ConsolidatedHypervConfigurationFactory()
        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='spatial',
            env='qonos',
            machine_name=hyper_v_machine.name,
        )
        self.generate_business_unit_tag_from_provided_model(machine_completeness, hyper_v_machine)

        self.db.save_relation(virtual_configuration, relations.RefersTo(), hyper_v_machine)
        self.db.save_relation(hyper_v_configuration, relations.RefersTo(), hyper_v_machine)
        self.db.save_relation(operating_system, relations.IsOn(), hyper_v_machine)
        self.db.save_relation(hyper_v_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(machine_completeness, relations.Proves(), hyper_v_machine)

        for i, hyper_v_host in enumerate(hyper_v_hosts):
            software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                publisher='defiant',
                type=SoftwareComponentType.OPERATING_SYSTEM,
                name=None,
                edition=None,
                version=None,
            )

            self.db.save_relation(software_component, relations.IsOn(), hyper_v_host)
            self.db.save_relation(software_component, relations.Has(), virtual_configuration)
            if i == 0:
                self.db.save_relation(software_component, relations.Has(), hyper_v_configuration)

        return hyper_v_machine, hyper_v_hosts

    def generate_vmware_machine_infrastructure(
        self,
        is_host_vmware=False,
        all_vcenters=False,
        vcenter=False,
        datacenters_names=None,
        clusters_names=None,
        vm_host_index=0,
    ):
        """Generate infrastructure for vmware machines.

        Args:
            is_host_vmware (bool, optional): if True, creates infrastructure with a host, which is vmware machine. Defaults to False.
            all_vcenters (bool, optional): if True, add all vcenter servers to vmware infrastructure. Defaults to False.
            vcenter (bool, optional): if True, add vcenter server to vmware infrastructure. Defaults to False.
            datacenters_names (list, optional): if not empty, creates data center(s) with given names. Defaults to None.
            clusters_names (list, optional): if not empty, creates cluster(s) with given names. Defaults to None.
            vm_host_index (int, optional): index of the host (in the returned list) on which the vmware machine runs.
                Defaults to 0.

        Returns:
            class ConsolidatedAbstractMachine: abstract machine, which is vmware machine.
            list: abstract machine(s), which are hosts of vmware structure.

        """
        # there can be multiple vmware machines, for convenience only one is created
        vmware_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='jupiter',
            domain_name=None,
        )
        operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='galileo',
            type=SoftwareComponentType.OPERATING_SYSTEM,
            name=None,
            edition=None,
            version=None,
        )

        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='expanse',
            env='pyris',
            machine_name='jupiter',
        )
        self.db.save_relation(machine_completeness, relations.Proves(), vmware_machine)
        self.db.save_relation(operating_system, relations.IsOn(), vmware_machine)

        self.generate_business_unit_tag_from_provided_model(machine_completeness, vmware_machine)

        if vcenter or all_vcenters:
            vcenter_server = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                publisher='vmware',
                name='vcenter server',
                type=SoftwareComponentType.OTHER,
                version=ALL_VCENTERS_LICENSING['7.0.0']['version']
                if all_vcenters
                else VCENTER_LICENSING['5.1']['version'],
            )
            vcenter_host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                name='neptune',
                domain_name=None,
            )
            vcenter_machine_completeness = provided_factories.MachineCompletenessFactory(
                bu_location='quadrant',
                env='kalla',
                machine_name='jupiter',
            )
            self.generate_business_unit_tag_from_provided_model(vcenter_machine_completeness, vcenter_host_machine)

            self.db.save_relation(vcenter_server, relations.IsOn(), vcenter_host_machine)
            self.db.save_relation(vcenter_machine_completeness, relations.Proves(), vcenter_host_machine)

        virtual_configurations = self.generate_datacenter_cluster_configuration(datacenters_names, clusters_names)
        for virtual_configuration in virtual_configurations:
            self.db.save_relation(virtual_configuration, relations.RefersTo(), vmware_machine)

            if vcenter or all_vcenters:
                self.db.save_relation(vcenter_server, relations.Manages(), virtual_configuration)

            vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
            self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
            self.db.save_relation(vmware_virtual_configuration, relations.RefersTo(), vmware_machine)

            raw_data_model = snow_factories.PhysicalAndVirtualServersPerDatacenterFactory()
            evidence_file = files_factories.EvidenceFileFactory(
                name='star_trek.xml',
                inferred=True,
            )
            self.db.save_relation(raw_data_model, relations.FoundIn(), evidence_file)
            self.db.save_relation(raw_data_model, relations.Proves(), virtual_configuration)

            vmware_hosts = []
            host_domain_names = (
                ['delta', 'epsilon'] if clusters_names else ['zeta']
            )  # if cluster exist, create two host machines
            for host_index, host_domain_name in enumerate(host_domain_names):
                software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                    publisher='vmware',
                    name='esxi',
                    type=SoftwareComponentType.OPERATING_SYSTEM,
                    edition=None,
                    version=None,
                )

                vmware_host, _ = self.generate_standalone_physical_machine_infrastructure(
                    host_domain_name=host_domain_name,
                    operating_system=False,
                )

                if is_host_vmware:
                    host_virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
                    host_vmware_virtual_configuration = (
                        infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
                    )

                    self.db.save_relation(host_virtual_configuration, relations.RefersTo(), vmware_host)
                    self.db.save_relation(
                        host_vmware_virtual_configuration,
                        relations.IsA(),
                        host_virtual_configuration,
                    )

                vmware_hosts.append(vmware_host)

                self.db.save_relation(software_component, relations.Has(), virtual_configuration)
                self.db.save_relation(software_component, relations.IsOn(), vmware_host)
                if host_index == vm_host_index:
                    self.db.save_relation(software_component, relations.Has(), vmware_virtual_configuration)

        return vmware_machine, vmware_hosts

    def generate_datacenter_cluster_configuration(self, datacenters_names=None, clusters_names=None):
        """Generate virtual configuration which is datacenter, cluster, combination of both or standalone host.

        Args:
            datacenters_names (list, optional): if not None, creates virtual configurations with
                datacenter_name(s) set to given names. Defaults to None.
            clusters_names (list, optional): if not None, creates virtual configurations with cluster_name(s)
                set to given names. Defaults to None.

        Returns:
            list: list of virtual configuration objects.

        """
        datacenters_names = [None] if datacenters_names is None else datacenters_names
        clusters_names = [None] if clusters_names is None else clusters_names

        virtual_configurations = [
            infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
                datacenter_name=datacenter_name,
                cluster_name=cluster_name,
                standalone_host=True if cluster_name is None else None,
            )
            for datacenter_name in datacenters_names
            for cluster_name in clusters_names
        ]

        return virtual_configurations

    def generate_generic_virtualization_machine_infrastructure(
        self,
        oracle_classification=infrastructure.OracleClassification.SOFT,
        cluster_name=None,
        allocated_cores=None,
    ):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='virtual1',
            domain_name=None,
            number_of_logical_processors=None,
        )
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
            cluster_name=cluster_name,
        )
        generic_virtual_configuration = infrastructure_factories.ConsolidatedGenericVirtualConfigurationFactory(
            oracle_classification=oracle_classification,
            allocated_cores=allocated_cores,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.OTHER,
        )
        managing_host, _ = self.generate_standalone_physical_machine_infrastructure(operating_system=False)

        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(generic_virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(generic_virtual_configuration, relations.IsA(), virtual_config)
        self.db.save_relation(software_component, relations.Has(), generic_virtual_configuration)
        self.db.save_relation(software_component, relations.Has(), virtual_config)
        self.db.save_relation(software_component, relations.IsOn(), managing_host)
        return abstract_machine


class DatabaseSoftwareInfrastructureMixin(ArangoZaeTestCase, TaggableMixin):
    """Each method in this class generates known database software infrastructure.

    Those infrastructures can be combined with hardware and middleware infrastructures. All the infrastructure scenarios
    can be found in https://softwareone-services.atlassian.net/wiki/spaces/zcd/pages/359835473/Data+Model+Usage+Scenarios.

    """

    def generate_standalone_multitenant_database_with_db_features(
        self,
        abstract_machine,
        db_instance_name='spock',
        add_recovery_instance=False,
    ):
        """Generate database software scenario.

        Scenario where there is one container database and multiple contained / pluggable databases with db_features.

        Args:
            abstract_machine (class): host to which software infrastructure should be attached.
            db_instance_name (str, optional): value of name attribute of Db Feature model. Defaults to 'spock'.
            add_recovery_instance (bool, optional): add backup database to created infrastructure. Defaults to False.

        Returns:
            software_component (class)
            db_instance (class)

        """
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='database',
            type=SoftwareComponentType.DATABASE,
            edition='enterprise',
            version='9.9.9',
        )
        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(name=db_instance_name, status=None)
        database = infrastructure_factories.ConsolidatedDatabaseFactory()
        software_product = products_factories.SoftwareProductFactory(
            name=ProductName.DATABASE.value,
            edition='enterprise',
        )
        db_completeness = provided_factories.DatabaseCompletenessFactory(
            bu_location='xahea',
            application='lcars',
            machine_name=abstract_machine.name,
            license_metric_applied='nup',
            env='tellar',
        )
        self.generate_business_unit_tag_from_provided_model(db_completeness, db_instance)

        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(software_component, relations.Has(), db_instance)
        self.db.save_relation(database, relations.IsConnected(), db_instance)
        self.db.save_relation(software_product, relations.Covers(), software_component)

        self.db.save_relation(db_completeness, relations.Proves(), abstract_machine)
        self.db.save_relation(db_completeness, relations.Proves(), database)
        self.db.save_relation(db_completeness, relations.Proves(), db_instance)

        for pluggable_database_name in ['cdb$root', 'pdb$seed', 'vulcan$human']:
            pluggable_database = infrastructure_factories.ConsolidatedDatabaseFactory(name=pluggable_database_name)

            self.db.save_relation(database, relations.Contains(), pluggable_database)

            # List is based on random db feature products from identification.catalog
            for db_feature_product in [
                (DbFeatureName.ON_LINE_ANALYTICAL_PROCESSING_CUBES, ProductName.ORACLE_DB_OPTION_OLAP),
                (DbFeatureName.ZONE_MAPS, ProductName.ORACLE_DB_OPTION_PARTITIONING),
            ]:
                db_feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name=db_feature_product[0].value)
                software_product = products_factories.SoftwareProductFactory(name=db_feature_product[1].value)

                self.db.save_relation(software_product, relations.BelongsTo(), abstract_machine)
                self.db.save_relation(software_product, relations.Covers(), db_feature)
                self.db.save_relation(db_feature, relations.BelongsTo(), pluggable_database)

        if add_recovery_instance:
            self.add_recovery_db_with_db_features(database, db_instance_name, edition='enterprise', version='9.9.9')

        return software_component, db_instance

    def generate_standalone_non_multitenant_database_with_db_features(
        self,
        abstract_machine,
        db_instance_name='kirk',
        edition='enterprise',
        add_recovery_instance=False,
        add_products=True,
    ):
        """Generate database software scenario.

        Scenario where there is only one database (without multitenant option - no contained databases) with db_features.

        Args:
            abstract_machine (class): host to which software infrastructure should be attached.
            db_instance_name (str, optional): value of name field of DbFeature. Defaults to 'kirk'.
            edition (str, optional): value of edition field of database SoftwareComponent. Defaults to 'enterprise'.
            add_recovery_instance (bool, optional): add backup database to created infrastructure. Defaults to False.
            add_products (bool, optional): add products for database and features. Defaults to True.

        Returns:
            software_component (class)
            db_instance (class)

        """
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='database',
            type=SoftwareComponentType.DATABASE,
            edition=edition,
            version='1.0.0',
        )
        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(name=db_instance_name, status=None)
        database = infrastructure_factories.ConsolidatedDatabaseFactory()
        db_completeness = provided_factories.DatabaseCompletenessFactory(
            bu_location='xindus',
            application='lcars',
            machine_name=abstract_machine.name,
            license_metric_applied='nup',
            env='altair',
            disaster_recovery_machine=None,
        )
        self.generate_business_unit_tag_from_provided_model(db_completeness, db_instance)

        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(software_component, relations.Has(), db_instance)
        self.db.save_relation(database, relations.IsConnected(), db_instance)

        self.db.save_relation(db_completeness, relations.Proves(), abstract_machine)
        self.db.save_relation(db_completeness, relations.Proves(), database)
        self.db.save_relation(db_completeness, relations.Proves(), db_instance)

        if add_products:
            software_product = products_factories.SoftwareProductFactory(
                name=ProductName.DATABASE.value,
                edition=edition,
            )
            self.db.save_relation(software_product, relations.Covers(), software_component)

            # List is based on random db feature products taken from identification.catalog
            for db_feature_product in [
                (DbFeatureName.DATA_REDACTION, ProductName.ORACLE_DB_OPTION_ADVANCED_SECURITY),
                (DbFeatureName.SQL_TUNING_SETS, ProductName.ORACLE_EM_PACK_DIAGNOSTICS),
            ]:
                db_feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name=db_feature_product[0].value)
                software_product = products_factories.SoftwareProductFactory(name=db_feature_product[1].value)

                self.db.save_relation(software_product, relations.BelongsTo(), abstract_machine)
                self.db.save_relation(software_product, relations.Covers(), db_feature)
                self.db.save_relation(db_feature, relations.BelongsTo(), database)

        if add_recovery_instance:
            self.add_recovery_db_with_db_features(database, db_instance_name, edition, version='1.0.0')

        return software_component, db_instance

    def add_recovery_db_with_db_features(self, database, db_instance_name, edition, version):
        """Add a DR instance with db_features.

        Args:
            database (class): database to attach DR instance to.
            db_instance_name (str): value of name attribute of Db Feature model.
            edition (str): value of edition field of database SoftwareComponent.
            version (str): value of version field of database SoftwareComponent.

        Returns:
            db_instance_dr (class)

        """
        abstract_machine_dr = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='crusher',
            domain_name=None,
        )
        software_component_dr = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='database',
            type=SoftwareComponentType.DATABASE,
            edition=edition,
            version=version,
        )
        software_product_dr = products_factories.SoftwareProductFactory(
            name=ProductName.DATABASE.value,
            edition=edition,
        )
        db_instance_dr = infrastructure_factories.ConsolidatedDbInstanceFactory(
            name=db_instance_name + '_dr',
            status=None,
        )
        database_dr = infrastructure_factories.ConsolidatedDatabaseFactory()
        db_completeness = provided_factories.DatabaseCompletenessFactory(
            bu_location='eden',
            application='lcars',
            machine_name=abstract_machine_dr.name,
            license_metric_applied='proc',
            env='unefra',
        )
        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='edos',
            env='valakis',
            machine_name=abstract_machine_dr.name,
        )

        self.generate_business_unit_tag_from_provided_model(machine_completeness, abstract_machine_dr)
        self.generate_business_unit_tag_from_provided_model(db_completeness, db_instance_dr)

        self.db.save_relation(software_product_dr, relations.Covers(), software_component_dr)
        self.db.save_relation(software_component_dr, relations.IsOn(), abstract_machine_dr)
        self.db.save_relation(database_dr, relations.IsConnected(), db_instance_dr)
        self.db.save_relation(software_component_dr, relations.Has(), db_instance_dr)
        self.db.save_relation(database_dr, relations.BacksUp(), database)
        self.db.save_relation(machine_completeness, relations.Proves(), abstract_machine_dr)
        self.db.save_relation(db_completeness, relations.Proves(), database_dr)
        self.db.save_relation(db_completeness, relations.Proves(), db_instance_dr)

        # List is based on random db feature products from identification.catalog
        for db_feature_product in [
            (DbFeatureName.ACTIVE_DATA_GUARD, ProductName.ORACLE_DB_OPTION_ACTIVE_DATA_GUARD),
            (DbFeatureName.TUNING_PACK, ProductName.ORACLE_EM_PACK_TUNING),
        ]:
            db_feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name=db_feature_product[0].value)
            software_product = products_factories.SoftwareProductFactory(name=db_feature_product[1].value)
            self.db.save_relation(software_product, relations.Covers(), db_feature)
            self.db.save_relation(db_feature, relations.BelongsTo(), database_dr)

        return db_instance_dr

    def generate_standalone_database_managed_by_oem(
        self,
        repository_machine=None,
        target_machines=None,
        edition='enterprise',
        multitenant=False,
        no_database=False,
    ):
        """Generate database software scenario, where there is database managed by oem feature.

        Args:
            repository_machine (class, optional): abstract machine object, which is part of oem repository database.
            target_machines (list, optional): list of abstract machine objects, which are part of oem managed target database.
            edition (str, optional): value of edition attribute of database Software Component model. Defaults to 'enterprise'.
            multitenant (bool, optional): if True, multitenant database infrastructure is used for repository and target databases. Defaults to False.
            no_database (bool, optional): if True, db_instance is not connected to database. Defaults to False.

        """
        oem_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='enterprise manager',
            type=SoftwareComponentType.OTHER,
        )
        if repository_machine is None:
            repository_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                name='ring',
                domain_name=None,
            )
            repository_operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                publisher=f'yorktown {repository_machine.name}',
                type=SoftwareComponentType.OPERATING_SYSTEM,
                name=None,
                edition=None,
                version=None,
            )
            self.db.save_relation(repository_operating_system, relations.IsOn(), repository_machine)

        if multitenant:
            repository_software_component, repository_db_instance = (
                self.generate_standalone_multitenant_database_with_db_features(
                    abstract_machine=repository_machine,
                )
            )
        else:
            repository_software_component, repository_db_instance = (
                self.generate_standalone_non_multitenant_database_with_db_features(
                    abstract_machine=repository_machine,
                    edition=edition,
                )
            )

        # OEM manager usually is on the same machine as repository database, however it can also be on different abstract machine
        # For simplicity, first scenario is considered
        self.db.save_relation(oem_manager, relations.IsOn(), repository_machine)
        self.db.save_relation(oem_manager, relations.Uses(), repository_software_component)
        self.db.save_relation(oem_manager, relations.Manages(), repository_db_instance)

        # List is based on random oem feature products from identification.catalog
        oem_features_with_products = [
            (OemFeatureName.TUNING_PACK_FROM_OEM, ProductName.ORACLE_EM_PACK_TUNING),
            (OemFeatureName.DDL_LOGGING_ENABLED, ProductName.ORACLE_EM_PACK_CHANGE_MANAGEMENT),
        ]

        if target_machines is None:
            target_machines = [
                infrastructure_factories.ConsolidatedAbstractMachineFactory(
                    name='saturn',
                    domain_name=None,
                ),
                infrastructure_factories.ConsolidatedAbstractMachineFactory(
                    name='titan',
                    domain_name=None,
                ),
            ]
            for target_machine in target_machines:
                target_operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                    publisher=f'yorktown {target_machine.name}',
                    type=SoftwareComponentType.OPERATING_SYSTEM,
                    name=None,
                    edition=None,
                    version=None,
                )
                machine_completeness = provided_factories.MachineCompletenessFactory(
                    bu_location='neutral',
                    env='aia',
                    machine_name=target_machine.name,
                )
                self.generate_business_unit_tag_from_provided_model(machine_completeness, target_machine)

                self.db.save_relation(machine_completeness, relations.Proves(), target_machine)
                self.db.save_relation(target_operating_system, relations.IsOn(), target_machine)

        for index, target_machine in enumerate(target_machines):
            oem_feature = infrastructure_factories.ConsolidatedOemFeatureFactory(
                name=oem_features_with_products[index % len(oem_features_with_products)][0].value,
            )
            software_product = products_factories.SoftwareProductFactory(
                name=oem_features_with_products[index % len(oem_features_with_products)][1].value,
            )

            if no_database:
                target_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(
                    name=f'{target_machine.name}_destroyer',
                    status=None,
                )
                target_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                    publisher='oracle',
                    name='database',
                    type=SoftwareComponentType.DATABASE,
                    edition='enterprise',
                    version='8.8.8',
                )
                target_software_product = products_factories.SoftwareProductFactory(
                    name=ProductName.DATABASE.value,
                    edition='enterprise',
                )
                db_completeness = provided_factories.DatabaseCompletenessFactory(
                    bu_location='gaia',
                    application='lcars',
                    machine_name=target_machine.name,
                    license_metric_applied='proc',
                    env='risa',
                )
                self.generate_business_unit_tag_from_provided_model(db_completeness, target_db_instance)

                self.db.save_relation(target_software_component, relations.IsOn(), target_machine)
                self.db.save_relation(target_software_component, relations.Has(), target_db_instance)
                self.db.save_relation(target_software_product, relations.Covers(), target_software_component)
                self.db.save_relation(db_completeness, relations.Proves(), target_db_instance)
            else:
                if multitenant:
                    _, target_db_instance = self.generate_standalone_multitenant_database_with_db_features(
                        abstract_machine=target_machine,
                        db_instance_name=f'{target_machine.name}_saviour',
                    )
                else:
                    _, target_db_instance = self.generate_standalone_non_multitenant_database_with_db_features(
                        abstract_machine=target_machine,
                        db_instance_name=f'{target_machine.name}_saviour',
                        edition=edition,
                    )

            self.db.save_relation(oem_manager, relations.Manages(), target_db_instance)
            self.db.save_relation(oem_feature, relations.Manages(), target_db_instance)
            self.db.save_relation(software_product, relations.Covers(), oem_feature)
            self.db.save_relation(software_product, relations.BelongsTo(), target_machine)


class MiddlewareSoftwareInfrastructureMixin(ArangoZaeTestCase, TaggableMixin):
    """Each method in this class generates known middleware software infrastructure.

    Those infrastructures can be combined with hardware and database infrastructures. All the infrastructure scenarios
    can be found in https://softwareone-services.atlassian.net/wiki/spaces/zcd/pages/359835473/Data+Model+Usage+Scenarios.
    """

    def generate_weblogic_server(self, abstract_machine):
        """Generate middleware software scenario, where there is only simple weblogic server with wbl domain.

        Args:
            abstract_machine (class): host to which middleware infrastructure should be attached.

        Returns:
            class ConsolidatedWblDomain: weblogic server domain

        """
        weblogic_server = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='weblogic server',
            type=SoftwareComponentType.MIDDLEWARE,
            edition=None,
            version='1.2.3',
        )
        fmw_completeness = provided_factories.FmwCompletenessFactory(
            application='weblogic',
            license_metric_applied='stasis',
            env='zimja',
            machine_name=abstract_machine.name,
        )
        weblogic_server_domain = infrastructure_factories.ConsolidatedWblDomainFactory()

        self.db.save_relation(fmw_completeness, relations.Proves(), abstract_machine)
        self.db.save_relation(weblogic_server, relations.IsOn(), abstract_machine)
        self.db.save_relation(weblogic_server, relations.Has(), weblogic_server_domain)

        # example of product licensable_product pair is taken from identification.mappings
        software_product = products_factories.SoftwareProductFactory(name=ProductName.WEBLOGIC_SERVER.value)
        licensable_product = products_factories.SoftwareProductFactory(
            name=License.WBL_ST.full_name,
            edition=License.WBL_ST.edition,
        )

        self.db.save_relation(software_product, relations.BelongsTo(), abstract_machine)
        self.db.save_relation(software_product, relations.Covers(), weblogic_server)
        self.db.save_relation(licensable_product, relations.Covers(), software_product)

        return weblogic_server_domain

    def generate_app_on_weblogic_server(self, abstract_machine):
        """Generate middleware software scenario with app on simple weblogic server with wbl domain.

        Args:
            abstract_machine (class): host to which middleware infrastructure should be attached.

        """
        weblogic_server_domain = self.generate_weblogic_server(abstract_machine)
        bip_cluster = infrastructure_factories.ConsolidatedWblClusterFactory(name='bip_cluster')
        bip_server1 = infrastructure_factories.ConsolidatedWblInstanceFactory(name='bip_server1')
        bip_server2 = infrastructure_factories.ConsolidatedWblInstanceFactory(name='bip_server2')
        oms_server1 = infrastructure_factories.ConsolidatedWblInstanceFactory(name='oms_server1')
        application = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            type=SoftwareComponentType.APPLICATION,
            name='enterprise manager',
            edition=None,
            version=None,
        )

        self.db.save_relation(weblogic_server_domain, relations.Includes(), bip_cluster)
        self.db.save_relation(weblogic_server_domain, relations.Includes(), bip_server1)
        self.db.save_relation(weblogic_server_domain, relations.Includes(), bip_server2)
        self.db.save_relation(weblogic_server_domain, relations.Includes(), oms_server1)
        self.db.save_relation(bip_server1, relations.IsPartOf(), bip_cluster)
        self.db.save_relation(bip_server2, relations.IsPartOf(), bip_cluster)
        self.db.save_relation(application, relations.IsAllocatedTo(), weblogic_server_domain)
        self.db.save_relation(application, relations.IsAllocatedTo(), bip_cluster)
        self.db.save_relation(application, relations.IsAllocatedTo(), bip_server1)
        self.db.save_relation(application, relations.IsAllocatedTo(), bip_server2)
        self.db.save_relation(application, relations.IsAllocatedTo(), oms_server1)

        # example of product licensable_product pair is taken from identification.mappings
        software_product = products_factories.SoftwareProductFactory(name=ProductName.WEBLOGIC_SERVER_CLUSTERING.value)
        licensable_product = products_factories.SoftwareProductFactory(
            name=License.SOA_RU.full_name,
            edition=License.SOA_RU.edition,
        )

        self.db.save_relation(software_product, relations.BelongsTo(), abstract_machine)
        self.db.save_relation(software_product, relations.Covers(), application)
        self.db.save_relation(licensable_product, relations.Covers(), software_product)
