# %%

from zae_data_models import files, infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.test.factories import (
    files_factories,
    infrastructure_factories,
    oracle_db_factories,
    provided_factories,
    tangible_factories,
    unix_factories,
    vmw_pcli_factories,
)
from taskrunner.test.utils import ArangoZaeTestCase

from consolidation import consolidate, ghostbusting
from consolidation.consolidation import create_consolidated
from shared import consolidated_paths as paths


def get_counts_for_sections(sections):
    for section in sections:
        if section['counts']['groups_consolidated'] > 0:
            yield {section['name']: section['counts']}
        yield from get_counts_for_sections(section.get('subsections', []))


class ConsolidationScenariosRegressionTests(ArangoZaeTestCase):
    def perform_consolidation(self):
        create_consolidated()
        ghostbusting_results = ghostbusting.bust_ghosts()
        consolidation_results = consolidate.consolidate()
        return [*ghostbusting_results, *consolidation_results]

    def test_consolidate_machines_with_pcli_and_review_lite_sources(self):
        """Test to ensure consolidation of AbstractMachines across several scenarios.

        Scenario 1: ensure consolidation occurs when AbstractMachines with the same name and domain_name are found from
        two different evidence sets, in particular PCLI and Oracle DB instances.

        Scenario 2: ensure consolidation occurs when AbstractMachines have the same name, but one has a missing domain
        name.

        Scenario 3: ensure consolidation occurs when AbstractMachines have the same hostname, but different VM names.

        """
        oracle_db_gv_instance = oracle_db_factories.GvInstanceFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/oracle_db',
        )
        vmw_pcli_vm = vmw_pcli_factories.VirtualmachineFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/pcli',
        )

        # Set up abstract machines to be consolidated
        # Scenario 1
        bashir_oracle_db = infrastructure_factories.AbstractMachineFactory(
            name='bashir',
            domain_name='ds9',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        bashir_pcli = infrastructure_factories.AbstractMachineFactory(
            name='bashir',
            domain_name='ds9',
            ip_address=None,
            vm_name='bashir.ds9',
            uuid=None,
        )

        # Scenario 2
        crusher_oracle_db = infrastructure_factories.AbstractMachineFactory(
            name='crusher',
            domain_name='enterprise',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        crusher_pcli = infrastructure_factories.AbstractMachineFactory(
            name='crusher',
            domain_name=None,
            ip_address=None,
            vm_name='crusher',
            uuid=None,
        )

        # Scenario 3
        mccoy_oracle_db = infrastructure_factories.AbstractMachineFactory(
            name='mccoy',
            domain_name='enterprise',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        mccoy_pcli = infrastructure_factories.AbstractMachineFactory(
            name='mccoy',
            domain_name='enterprise',
            ip_address=None,
            vm_name='medbay',
            uuid=None,
        )

        self.db.save_relation(oracle_db_gv_instance, relations.Proves(), bashir_oracle_db)
        self.db.save_relation(oracle_db_gv_instance, relations.Proves(), crusher_oracle_db)
        self.db.save_relation(oracle_db_gv_instance, relations.Proves(), mccoy_oracle_db)

        self.db.save_relation(vmw_pcli_vm, relations.Proves(), bashir_pcli)
        self.db.save_relation(vmw_pcli_vm, relations.Proves(), crusher_pcli)
        self.db.save_relation(vmw_pcli_vm, relations.Proves(), mccoy_pcli)

        self.db.save_relation(
            infrastructure_factories.VirtualConfigurationFactory(cluster_name='cluster1', datacenter_name='datacenter'),
            relations.RefersTo(),
            bashir_pcli,
        )
        self.db.save_relation(
            infrastructure_factories.VirtualConfigurationFactory(cluster_name='cluster1', datacenter_name='datacenter'),
            relations.RefersTo(),
            crusher_pcli,
        )
        self.db.save_relation(
            infrastructure_factories.VirtualConfigurationFactory(cluster_name='cluster1', datacenter_name='datacenter'),
            relations.RefersTo(),
            mccoy_pcli,
        )

        self.perform_consolidation()
        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)

        with self.subTest('Expected number of remaining abstract machines'):
            self.assertEqual(3, len(consolidated_abstract_machines))

        with self.subTest('Scenario 1: AbstractMachines with same hostname bashir.ds9 from different sources'):
            consolidated_bashir = self.db.get(infrastructure.ConsolidatedAbstractMachine, name='bashir')
            self.assertEqual('ds9', consolidated_bashir.domain_name)

        with self.subTest('Scenario 2: AbstractMachines with same name, but one has a missing domain name'):
            consolidated_crusher = self.db.get(infrastructure.ConsolidatedAbstractMachine, name='crusher')
            self.assertEqual('enterprise', consolidated_crusher.domain_name)

        with self.subTest('Scenario 3: AbstractMachines with same hostname, but different VM names'):
            consolidated_mccoy = self.db.get(infrastructure.ConsolidatedAbstractMachine, name='mccoy')
            self.assertEqual('enterprise', consolidated_mccoy.domain_name)
            self.assertEqual('medbay', consolidated_mccoy.vm_name)

    def test_consolidate_machines_with_different_review_lite_sources(self):
        """Test to ensure consolidation of AbstractMachines across several scenarios.

        Scenario 5: ensure consolidation occurs when AbstractMachines with the same name and domain_name are found from
        two different Review Lite sources, one an Oracle DB VInstance, the other a MgmtTarget, found in the same
        evidence set.

        Scenario 6: ensure consolidation occurs when AbstractMachines with the same name and domain_name are found from
        two different Review Lite sources, one an Oracle DB VInstance, the other a MgmtTarget, found in different
        evidence sets.

        Scenario 7: ensure consolidation occurs when AbstractMachines with the same name but a missing domain_name are
        found from two different Review Lite sources, one an Oracle DB VInstance, the other a MgmtTarget, found in the
        same evidence set.

        Scenario 8: ensure consolidation occurs when AbstractMachines with the same name but a missing domain_name are
        found from two different Review Lite sources, one an Oracle DB VInstance, the other a MgmtTarget, found in
        different evidence sets.

        """
        oracle_db_v_instance = oracle_db_factories.VInstanceFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/oracle_db',
        )
        mgmt_target_same_source = oracle_db_factories.MgmtTargetFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/oracle_db',
        )
        mgmt_target_different_source = oracle_db_factories.MgmtTargetFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/other_oracle_db',
        )

        # Scenario 5
        phlox_oracle_db = infrastructure_factories.AbstractMachineFactory(
            name='phlox',
            domain_name='enterprise',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        phlox_mgmt_target = infrastructure_factories.AbstractMachineFactory(
            name='phlox',
            domain_name='enterprise',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )

        # Scenario 6
        pulaski_oracle_db = infrastructure_factories.AbstractMachineFactory(
            name='pulaski',
            domain_name='enterprise',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        pulaski_mgmt_target = infrastructure_factories.AbstractMachineFactory(
            name='pulaski',
            domain_name='enterprise',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )

        # Scenario 7
        emh_oracle_db = infrastructure_factories.AbstractMachineFactory(
            name='emh',
            domain_name='voyager',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        emh_mgmt_target = infrastructure_factories.AbstractMachineFactory(
            name='emh',
            domain_name=None,
            ip_address=None,
            vm_name=None,
            uuid=None,
        )

        # Scenario 8
        bones_oracle_db = infrastructure_factories.AbstractMachineFactory(
            name='bones',
            domain_name='enterprise',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        bones_mgmt_target = infrastructure_factories.AbstractMachineFactory(
            name='bones',
            domain_name=None,
            ip_address=None,
            vm_name=None,
            uuid=None,
        )

        self.db.save_relation(oracle_db_v_instance, relations.Proves(), phlox_oracle_db)
        self.db.save_relation(mgmt_target_same_source, relations.Proves(), phlox_mgmt_target)
        self.db.save_relation(oracle_db_v_instance, relations.Proves(), pulaski_oracle_db)
        self.db.save_relation(mgmt_target_different_source, relations.Proves(), pulaski_mgmt_target)
        self.db.save_relation(oracle_db_v_instance, relations.Proves(), emh_oracle_db)
        self.db.save_relation(mgmt_target_same_source, relations.Proves(), emh_mgmt_target)
        self.db.save_relation(oracle_db_v_instance, relations.Proves(), bones_oracle_db)
        self.db.save_relation(mgmt_target_different_source, relations.Proves(), bones_mgmt_target)

        self.perform_consolidation()

        with self.subTest('Expect 4 consolidated abstract machines if all scenarios work'):
            consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
            self.assertEqual(4, len(consolidated_abstract_machines))

        with self.subTest(
            'Scenario 5: Same name and domain name from different review_lite sources in same evidence set',
        ):
            self.db.get(infrastructure.ConsolidatedAbstractMachine, name='phlox', domain_name='enterprise')

        with self.subTest(
            'Scenario 6: Same name and domain name from different review_lite sources in different evidence sets',
        ):
            self.db.get(infrastructure.ConsolidatedAbstractMachine, name='pulaski', domain_name='enterprise')

        with self.subTest(
            'Scenario 7: Same name, one with domain name, one without, from different review_lite sources in same evidence set',
        ):
            self.db.get(infrastructure.ConsolidatedAbstractMachine, name='emh', domain_name='voyager')

        with self.subTest(
            'Scenario 8: Same name, one with domain name, one without, from different review_lite sources in different evidence sets',
        ):
            self.db.get(infrastructure.ConsolidatedAbstractMachine, name='bones', domain_name='enterprise')

    def test_consolidate_machines_with_different_review_lite_and_pcli_sources(self):
        oracle_db_v_instance = oracle_db_factories.VInstanceFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/oracle_db',
        )
        mgmt_target = oracle_db_factories.MgmtTargetFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/other_oracle_db',
        )
        vmw_pcli_vm = vmw_pcli_factories.VirtualmachineFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/pcli',
        )

        # Scenario 9
        bashir_vinstance = infrastructure_factories.AbstractMachineFactory(
            name='bashir',
            domain_name='ds9',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        self.db.save_relation(oracle_db_v_instance, relations.Proves(), bashir_vinstance)

        bashir_mgmt_target = infrastructure_factories.AbstractMachineFactory(
            name='bashir',
            domain_name=None,
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        self.db.save_relation(mgmt_target, relations.Proves(), bashir_mgmt_target)

        bashir_pcli = infrastructure_factories.AbstractMachineFactory(
            name='bashir',
            domain_name=None,
            ip_address=None,
            vm_name='bashir',
            uuid=None,
        )
        self.db.save_relation(vmw_pcli_vm, relations.Proves(), bashir_pcli)

        self.perform_consolidation()
        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        self.assertEqual(1, len(consolidated_abstract_machines))

        with self.subTest(
            'Scenario 9: AbstractMachines with same name and one with domain name, mixing Review Lite and VMWare PCLI sources',
        ):
            consolidated_bashir = self.db.get(infrastructure.ConsolidatedAbstractMachine, name='bashir')
            self.assertEqual('ds9', consolidated_bashir.domain_name)

    def test_consolidate_machines_with_review_lite_and_pcli_sources_in_different_collections(self):
        oracle_db_v_instance1 = oracle_db_factories.VInstanceFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/oracle_db',
        )
        vmw_pcli_vm1 = vmw_pcli_factories.VirtualmachineFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/pcli',
        )
        oracle_db_v_instance2 = oracle_db_factories.VInstanceFactory(
            _collection_id='dominion',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/other_oracle_db',
        )
        vmw_pcli_vm2 = vmw_pcli_factories.VirtualmachineFactory(
            _collection_id='dominion',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/other_pcli',
        )

        # Scenario 10
        bashir_vinstance_starfleet = infrastructure_factories.AbstractMachineFactory(
            name='bashir',
            domain_name=None,
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        self.db.save_relation(oracle_db_v_instance1, relations.Proves(), bashir_vinstance_starfleet)

        bashir_vinstance_dominion = infrastructure_factories.AbstractMachineFactory(
            name='bashir',
            domain_name=None,
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        self.db.save_relation(oracle_db_v_instance2, relations.Proves(), bashir_vinstance_dominion)

        bashir_pcli_starfleet = infrastructure_factories.AbstractMachineFactory(
            name='bashir',
            domain_name=None,
            ip_address=None,
            vm_name='bashir',
            uuid=None,
        )
        self.db.save_relation(vmw_pcli_vm1, relations.Proves(), bashir_pcli_starfleet)

        bashir_pcli_dominion = infrastructure_factories.AbstractMachineFactory(
            name='bashir',
            domain_name=None,
            ip_address=None,
            vm_name='bashir',
            uuid=None,
        )
        self.db.save_relation(vmw_pcli_vm2, relations.Proves(), bashir_pcli_dominion)

        self.perform_consolidation()

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        self.assertEqual(2, len(consolidated_abstract_machines))

        with self.subTest(
            'Scenario 10: AbstractMachines with same name and one with domain name, mixing Review Lite and VMWare PCLI sources',
        ):
            consolidated_bashir_machines = self.db.filter(infrastructure.ConsolidatedAbstractMachine, name='bashir')
            self.assertEqual(2, len(consolidated_bashir_machines))

    def test_consolidate_machines_with_same_hostname_different_clusters(self):
        """Test to ensure consolidation does not occur.

        AbstractMachines with have the same hostname, but are on different clusters (Scenario 4).

        """
        pcli_source1 = vmw_pcli_factories.VirtualmachineFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/pcli',
        )
        pcli_source2 = vmw_pcli_factories.VirtualmachineFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/pcli',
        )

        abstract_machine1 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name=None,
            ip_address=None,
            vm_name='holodeck',
            uuid=None,
        )
        abstract_machine2 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name=None,
            ip_address=None,
            vm_name='holodeck',
            uuid=None,
        )

        self.db.save_relation(pcli_source1, relations.Proves(), abstract_machine1)
        self.db.save_relation(pcli_source2, relations.Proves(), abstract_machine2)

        virtual_configuration1 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='cluster1',
            datacenter_name='datacenter',
        )
        virtual_configuration2 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='cluster2',
            datacenter_name='datacenter',
        )

        self.db.save_relation(virtual_configuration1, relations.RefersTo(), abstract_machine1)
        self.db.save_relation(virtual_configuration2, relations.RefersTo(), abstract_machine2)

        software_component1 = infrastructure_factories.SoftwareComponentFactory()

        self.db.save_relation(software_component1, relations.Manages(), virtual_configuration1)
        self.db.save_relation(software_component1, relations.Manages(), virtual_configuration2)

        results = self.perform_consolidation()
        counts_for_sections = [*get_counts_for_sections(results)]
        self.assertEqual(0, len(counts_for_sections), msg=f'Sections which consolidated objects: {counts_for_sections}')

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        self.assertEqual(2, len(consolidated_abstract_machines))

    def test_consolidate_machines_with_only_pairs_rule(self):
        """Test to ensure consolidation does not occur (due to only_pair rule) when there are three AbstractMachines with the same hostname (Scenario 11)."""
        pcli_source1 = vmw_pcli_factories.VirtualmachineFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/pcli',
        )
        pcli_source2 = vmw_pcli_factories.VirtualmachineFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/pcli',
        )
        oracle_db_v_instance = oracle_db_factories.VInstanceFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/oracle_db',
        )

        abstract_machine1 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name=None,
            ip_address=None,
            vm_name='holodeck',
            uuid=None,
        )
        abstract_machine2 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name=None,
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        abstract_machine3 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name=None,
            ip_address=None,
            vm_name='holodeck',
            uuid=None,
        )

        self.db.save_relation(pcli_source1, relations.Proves(), abstract_machine1)
        self.db.save_relation(pcli_source2, relations.Proves(), abstract_machine2)
        self.db.save_relation(oracle_db_v_instance, relations.Proves(), abstract_machine3)

        virtual_configuration1 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='cluster1',
            datacenter_name='datacenter',
        )
        virtual_configuration2 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='cluster2',
            datacenter_name='datacenter',
        )

        self.db.save_relation(virtual_configuration1, relations.RefersTo(), abstract_machine1)
        self.db.save_relation(virtual_configuration2, relations.RefersTo(), abstract_machine2)

        software_component1 = infrastructure_factories.SoftwareComponentFactory()

        self.db.save_relation(software_component1, relations.Manages(), virtual_configuration1)
        self.db.save_relation(software_component1, relations.Manages(), virtual_configuration2)

        results = self.perform_consolidation()

        counts_for_sections = [*get_counts_for_sections(results)]
        self.assertEqual(0, len(counts_for_sections))

        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)
        self.assertEqual(3, len(consolidated_abstract_machines))

    def test_consolidate_machines_with_same_name_but_are_different_vms(self):
        """Test to ensure correct consolidation of VM AbstractMachines.

        Scenario ZAE-151:
            Ensure consolidation does not occur when AbstractMachines have the same name (and domain_name)
            but different vm_name.
            Ensure consolidation does not occur when AbstractMachines have the same ip_address but different name.

        """
        vmw_pcli_vm = vmw_pcli_factories.VirtualmachineFactory()

        configuration = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='argolis',
            datacenter_name='sensor array',
        )

        # Conflicting vm_name, these should not be consolidated
        bashir = infrastructure_factories.AbstractMachineFactory(
            name='bashir',
            domain_name='ds9',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        julian_bashir = infrastructure_factories.AbstractMachineFactory(
            name='bashir',
            domain_name='ds9',
            ip_address=None,
            vm_name='julian',
            uuid=None,
        )
        jules_bashir = infrastructure_factories.AbstractMachineFactory(
            name='bashir',
            domain_name='ds9',
            ip_address=None,
            vm_name='jules',
            uuid=None,
        )

        self.db.save_relation(vmw_pcli_vm, relations.Proves(), bashir)
        self.db.save_relation(vmw_pcli_vm, relations.Proves(), julian_bashir)
        self.db.save_relation(vmw_pcli_vm, relations.Proves(), jules_bashir)

        self.db.save_relation(configuration, relations.RefersTo(), bashir)
        self.db.save_relation(configuration, relations.RefersTo(), julian_bashir)
        self.db.save_relation(configuration, relations.RefersTo(), jules_bashir)

        # No conflict here, these should be consolidated
        crusher = infrastructure_factories.AbstractMachineFactory(
            name='crusher',
            domain_name='enterprise',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        beverly_crusher = infrastructure_factories.AbstractMachineFactory(
            name='crusher',
            domain_name='enterprise',
            ip_address=None,
            vm_name='beverly',
            uuid=None,
        )

        self.db.save_relation(vmw_pcli_vm, relations.Proves(), crusher)
        self.db.save_relation(vmw_pcli_vm, relations.Proves(), beverly_crusher)

        self.db.save_relation(configuration, relations.RefersTo(), crusher)
        self.db.save_relation(configuration, relations.RefersTo(), beverly_crusher)

        # Same IP, but conflicting name, these should not be consolidated
        bones_1701 = infrastructure_factories.AbstractMachineFactory(
            name='bones',
            domain_name=None,
            ip_address='1.7.0.1',
            vm_name=None,
            uuid=None,
        )
        mccoy_1701 = infrastructure_factories.AbstractMachineFactory(
            name='mccoy',
            domain_name=None,
            ip_address='1.7.0.1',
            vm_name=None,
            uuid=None,
        )

        self.db.save_relation(vmw_pcli_vm, relations.Proves(), bones_1701)
        self.db.save_relation(vmw_pcli_vm, relations.Proves(), mccoy_1701)

        self.db.save_relation(configuration, relations.RefersTo(), bones_1701)
        self.db.save_relation(configuration, relations.RefersTo(), mccoy_1701)

        # Same IP, no conflicting name, these should be consolidated
        voyager = infrastructure_factories.AbstractMachineFactory(
            name=None,
            domain_name=None,
            ip_address='7.46.5.6',
            vm_name=None,
            uuid=None,
        )
        voyager_emh = infrastructure_factories.AbstractMachineFactory(
            name='emh',
            domain_name=None,
            ip_address='7.46.5.6',
            vm_name=None,
            uuid=None,
        )

        self.db.save_relation(vmw_pcli_vm, relations.Proves(), voyager)
        self.db.save_relation(vmw_pcli_vm, relations.Proves(), voyager_emh)

        self.db.save_relation(configuration, relations.RefersTo(), voyager)
        self.db.save_relation(configuration, relations.RefersTo(), voyager_emh)

        self.perform_consolidation()
        consolidated_abstract_machines = self.db.all(infrastructure.ConsolidatedAbstractMachine)

        with self.subTest('Expected number of remaining abstract machines'):
            self.assertEqual(7, len(consolidated_abstract_machines))

        with self.subTest('Crusher machines are consolidated'):
            self.db.get(
                infrastructure.ConsolidatedAbstractMachine,
                _id__in=(f'consolidated_{crusher._id}', f'consolidated_{beverly_crusher._id}'),
            )

        with self.subTest('Voyager machines are consolidated'):
            self.db.get(
                infrastructure.ConsolidatedAbstractMachine,
                _id__in=(f'consolidated_{voyager._id}', f'consolidated_{voyager_emh._id}'),
            )

    def test_consolidate_machines_with_unmanaged_virtualconfigurations(self):
        """In this scenario the following machines should be consolidated.

        1 & 2 by `AbstractMachines with same name and domain name with VirtualConfiguration not managed by SoftwareComponent`
        3 & 4 by `AbstractMachines with same ip address with VirtualConfiguration not managed by SoftwareComponent`
        5 & 6 will be cosolidated because they have the same value

        In this scenario the following machines should not be consolidated:
        7 & 8 because they have a different domain_name.

        """
        abstract_machine1 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name='enterprise',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        abstract_machine2 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name='enterprise',
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        abstract_machine3 = infrastructure_factories.AbstractMachineFactory(
            name=None,
            domain_name='enterprise',
            ip_address='192.168.1.5',
            vm_name=None,
            uuid=None,
        )
        abstract_machine4 = infrastructure_factories.AbstractMachineFactory(
            name=None,
            domain_name='enterprise',
            ip_address='192.168.1.5',
            vm_name=None,
            uuid=None,
        )
        abstract_machine5 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name='enterprise',
            ip_address=None,
            vm_name='holodeck1',
            uuid=None,
        )
        abstract_machine6 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name='enterprise',
            ip_address=None,
            vm_name='holodeck1',
            uuid=None,
        )
        abstract_machine7 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name='enterprise',
            ip_address='192.168.1.6',
            vm_name=None,
            uuid=None,
        )
        abstract_machine8 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name='discovery',
            ip_address='192.168.1.6',
            vm_name=None,
            uuid=None,
        )

        virtual_configuration1 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='starfleet',
            datacenter_name='federation',
        )
        virtual_configuration2 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='starfleet',
            datacenter_name='federation',
        )
        virtual_configuration3 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='starfleet',
            datacenter_name='federation',
        )
        virtual_configuration4 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='starfleet',
            datacenter_name='federation',
        )
        virtual_configuration5 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='starfleet',
            datacenter_name='federation',
        )
        virtual_configuration6 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='starfleet',
            datacenter_name='federation',
        )
        virtual_configuration7 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='starfleet',
            datacenter_name='federation',
        )
        virtual_configuration8 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='starfleet',
            datacenter_name='federation',
        )

        self.db.save_relation(virtual_configuration1, relations.RefersTo(), abstract_machine1)
        self.db.save_relation(virtual_configuration2, relations.RefersTo(), abstract_machine2)
        self.db.save_relation(virtual_configuration3, relations.RefersTo(), abstract_machine3)
        self.db.save_relation(virtual_configuration4, relations.RefersTo(), abstract_machine4)
        self.db.save_relation(virtual_configuration5, relations.RefersTo(), abstract_machine5)
        self.db.save_relation(virtual_configuration6, relations.RefersTo(), abstract_machine6)
        self.db.save_relation(virtual_configuration7, relations.RefersTo(), abstract_machine7)
        self.db.save_relation(virtual_configuration8, relations.RefersTo(), abstract_machine8)

        self.perform_consolidation()

        self.assertEqual(5, len(self.db.all(infrastructure.ConsolidatedAbstractMachine)))
        self.assertEqual(5, len(self.db.all(infrastructure.ConsolidatedVirtualConfiguration)))

    def test_consolidate_machines_with_managed_virtualconfigurations(self):
        """Test consolidated of machines with managed virtual configurations.

        In this scenario the following machines should be consolidated.
        1 & 2 by `AbstractMachines with same name and domain name with VirtualConfiguration managed by SoftwareComponent`
        3 & 4 by `AbstractMachines with same ip address with VirtualConfiguration managed by SoftwareComponent`
        5 & 6 will be cosolidated because they have the same value

        In this scenario the following machines should not be consolidated:
        7 & 8 because they have a different domain_name.

        """
        abstract_machines = [
            infrastructure_factories.AbstractMachineFactory(
                name='holodeck',
                domain_name='enterprise',
                ip_address=None,
                vm_name=None,
                uuid=None,
            ),
            infrastructure_factories.AbstractMachineFactory(
                name='holodeck',
                domain_name='enterprise',
                ip_address=None,
                vm_name=None,
                uuid=None,
            ),
            infrastructure_factories.AbstractMachineFactory(
                name=None,
                domain_name='enterprise',
                ip_address='192.168.1.5',
                vm_name=None,
                uuid=None,
            ),
            infrastructure_factories.AbstractMachineFactory(
                name=None,
                domain_name='enterprise',
                ip_address='192.168.1.5',
                vm_name=None,
                uuid=None,
            ),
            infrastructure_factories.AbstractMachineFactory(
                name='holodeck',
                domain_name='enterprise',
                ip_address=None,
                vm_name='holodeck1',
                uuid=None,
            ),
            infrastructure_factories.AbstractMachineFactory(
                name='holodeck',
                domain_name='enterprise',
                ip_address=None,
                vm_name='holodeck1',
                uuid=None,
            ),
            infrastructure_factories.AbstractMachineFactory(
                name='holodeck',
                domain_name='enterprise',
                ip_address='192.168.1.6',
                vm_name=None,
                uuid=None,
            ),
            infrastructure_factories.AbstractMachineFactory(
                name='holodeck',
                domain_name='discovery',
                ip_address='192.168.1.6',
                vm_name=None,
                uuid=None,
            ),
        ]

        software_component = infrastructure_factories.SoftwareComponentFactory()

        for abstract_machine in abstract_machines:
            virtual_configuration = infrastructure_factories.VirtualConfigurationFactory(
                cluster_name='starfleet',
                datacenter_name='federation',
            )
            self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
            self.db.save_relation(software_component, relations.Manages(), virtual_configuration)

        self.perform_consolidation()

        self.assertEqual(5, len(self.db.all(infrastructure.ConsolidatedAbstractMachine)))
        self.assertEqual(5, len(self.db.all(infrastructure.ConsolidatedVirtualConfiguration)))

    def test_consolidate_machines_with_virtualconfigurations_from_same_provided_file(self):
        """Ensure AbstractMachines with VirtualConfigurations from same provided file are not over-consolidated.

        If VirtualConfigurations have a different cluster_name or datacenter_name then the related
        AbstractMachines should not be consolidated and the underlying PhysicalMachines should also
        not be consolidated.

        """
        physical_machine1 = tangible_factories.PhysicalMachineFactory(model='julian', family='bashir')
        physical_machine2 = tangible_factories.PhysicalMachineFactory(model='julian', family='bashir')
        physical_machine3 = tangible_factories.PhysicalMachineFactory(model='julian', family='bashir')
        physical_machine4 = tangible_factories.PhysicalMachineFactory(model='julian', family='bashir')
        abstract_machine1 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name=None,
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        abstract_machine2 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name=None,
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        abstract_machine3 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name=None,
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        abstract_machine4 = infrastructure_factories.AbstractMachineFactory(
            name='holodeck',
            domain_name=None,
            ip_address=None,
            vm_name=None,
            uuid=None,
        )
        virtual_configuration1 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='starfleet',
            datacenter_name='federation',
        )
        virtual_configuration2 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='borg_cube',
            datacenter_name='borg',
        )
        virtual_configuration3 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='starfleet',
            datacenter_name='federation',
        )
        virtual_configuration4 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='borg_cube',
            datacenter_name='borg',
        )
        software_component1 = infrastructure_factories.SoftwareComponentFactory(
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        software_component2 = infrastructure_factories.SoftwareComponentFactory(
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )

        evidence_set = files_factories.EvidenceSetFactory(collection_id='bashir')
        evidence_file = files_factories.EvidenceFileFactory(identified_evidence_set_type='provided')
        raw_data_record = provided_factories.MachineCompletenessFactory(
            _collection_id='bashir',
            _evidence_set_id=evidence_set._id,
        )

        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine1)
        self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine2)
        self.db.save_relation(abstract_machine3, relations.IsOn(), physical_machine3)
        self.db.save_relation(abstract_machine4, relations.IsOn(), physical_machine4)
        self.db.save_relation(virtual_configuration1, relations.RefersTo(), abstract_machine1)
        self.db.save_relation(virtual_configuration2, relations.RefersTo(), abstract_machine2)
        self.db.save_relation(software_component1, relations.IsOn(), abstract_machine3)
        self.db.save_relation(software_component2, relations.IsOn(), abstract_machine4)
        self.db.save_relation(software_component1, relations.Has(), virtual_configuration3)
        self.db.save_relation(software_component2, relations.Has(), virtual_configuration4)
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)
        self.db.save_relation(raw_data_record, relations.FoundIn(), evidence_file)
        self.db.save_relation(raw_data_record, relations.Proves(), abstract_machine1)
        self.db.save_relation(raw_data_record, relations.Proves(), abstract_machine2)
        self.db.save_relation(raw_data_record, relations.Proves(), abstract_machine3)
        self.db.save_relation(raw_data_record, relations.Proves(), abstract_machine4)

        self.perform_consolidation()
        self.assertEqual(4, len(self.db.all(tangible.ConsolidatedPhysicalMachine)))
        self.assertEqual(4, len(self.db.all(infrastructure.ConsolidatedAbstractMachine)))
        self.assertEqual(4, len(self.db.all(infrastructure.ConsolidatedVirtualConfiguration)))

    def test_consolidate_software_components_with_same_name_on_same_machine_where_one_has_no_version(self):
        """Ensure correct consolidation of SoftwareComponents on the same machine with and without versions.

        Still consolidate when one SoftwareComponent has no version and the other does.
        This only applies to SoftwareComponents with name 'coherence' or 'weblogic server'.

        In this scenario the following should be consolidated:
            software_component1 and software_component2
            software_component3 and software_component4

        """
        software_component1 = infrastructure_factories.SoftwareComponentFactory(
            name='coherence',
            version=None,
            type=SoftwareComponentType.APPLICATION,
        )
        software_component2 = infrastructure_factories.SoftwareComponentFactory(
            name='coherence',
            type=SoftwareComponentType.APPLICATION,
        )
        software_component3 = infrastructure_factories.SoftwareComponentFactory(
            name='weblogic server',
            version=None,
            type=SoftwareComponentType.APPLICATION,
        )
        software_component4 = infrastructure_factories.SoftwareComponentFactory(
            name='weblogic server',
            type=SoftwareComponentType.APPLICATION,
        )
        software_component5 = infrastructure_factories.SoftwareComponentFactory(
            name='some random software that we will never consolidate',
            version=None,
            type=SoftwareComponentType.APPLICATION,
        )
        software_component6 = infrastructure_factories.SoftwareComponentFactory(
            name='some random software that we will never consolidate',
            type=SoftwareComponentType.APPLICATION,
        )
        software_component7 = infrastructure_factories.SoftwareComponentFactory(
            name='weblogic server',
            version=None,
            type=SoftwareComponentType.APPLICATION,
        )
        software_component8 = infrastructure_factories.SoftwareComponentFactory(
            name='weblogic server',
            type=SoftwareComponentType.APPLICATION,
        )
        software_component9 = infrastructure_factories.SoftwareComponentFactory(
            name='weblogic server',
            type=SoftwareComponentType.APPLICATION,
        )

        abstract_machine1 = infrastructure_factories.AbstractMachineFactory(name='bashir')
        abstract_machine2 = infrastructure_factories.AbstractMachineFactory(name='crusher')

        self.db.save_relation(software_component1, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component2, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component3, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component4, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component5, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component6, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component7, relations.IsOn(), abstract_machine2)
        self.db.save_relation(software_component8, relations.IsOn(), abstract_machine2)
        self.db.save_relation(software_component9, relations.IsOn(), abstract_machine2)

        self.perform_consolidation()

        with self.subTest('coherence components are consolidated because only pairs is met'):
            coherence_software_components = self.db.filter(
                infrastructure.ConsolidatedSoftwareComponent,
                name='coherence',
            )
            self.assertEqual(1, len(coherence_software_components))

        with self.subTest('weblogic server components on bashir are consolidated because only pairs is met'):
            bashir_weblogic_server_software_components = self.db.filter(
                infrastructure.ConsolidatedSoftwareComponent,
                name='weblogic server',
                **{paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'name': 'bashir'}},
            )
            self.assertEqual(1, len(bashir_weblogic_server_software_components))

        with self.subTest(
            'other software components are not consolidated because they are neither coherence or weblogic server',
        ):
            other_software_components = self.db.filter(
                infrastructure.ConsolidatedSoftwareComponent,
                name='some random software that we will never consolidate',
            )
            self.assertEqual(2, len(other_software_components))

        with self.subTest('weblogic server components on crusher are consolidated because only pairs is met'):
            crusher = self.db.filter(
                infrastructure.ConsolidatedSoftwareComponent,
                name='weblogic server',
                **{paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'name': 'crusher'}},
            )
            self.assertEqual(3, len(crusher))

    def test_consolidate_virtual_configurations(self):
        """Consolidate VirtualConfigurations with "Has" relation to ESXi operating system SoftwareComponents machines.

        Scenario 1: Relationships point to same AbstractMachine whose name is actually an IP address (ZAE-308).
            Should be consolidated.

        Scenario 2: Relationships point to different AbstractMachine. Should not be consolidated.

        """
        pcli_source1 = vmw_pcli_factories.VirtualmachineFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/pcli',
        )
        pcli_source2 = vmw_pcli_factories.VirtualmachineFactory(
            _collection_id='starfleet',
            _evidence_set_id=f'{files.EvidenceSet.__table__}/pcli',
        )

        # Set up abstract machines, software components, virtual configurations
        # Scenario 1
        abstract_machine_1 = infrastructure_factories.AbstractMachineFactory(
            name=None,
            domain_name=None,
            ip_address=None,
            vm_name='7.46.5.6',
            uuid=None,
        )
        self.db.save_relation(pcli_source1, relations.Proves(), abstract_machine_1)

        software_component_1 = infrastructure_factories.SoftwareComponentFactory(name='esxi')
        self.db.save_relation(software_component_1, relations.IsOn(), abstract_machine_1)

        virtual_configuration_1 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='cluster1',
            datacenter_name='datacenter',
        )
        virtual_configuration_2 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='cluster1',
            datacenter_name='datacenter',
        )

        self.db.save_relation(software_component_1, relations.Has(), virtual_configuration_1)
        self.db.save_relation(software_component_1, relations.Has(), virtual_configuration_2)

        # Scenario 2 - add machine with different relations
        abstract_machine_2 = infrastructure_factories.AbstractMachineFactory(
            name=None,
            domain_name=None,
            ip_address=None,
            vm_name='6.5.46.7',
            uuid=None,
        )
        self.db.save_relation(pcli_source2, relations.Proves(), abstract_machine_2)

        software_component_2 = infrastructure_factories.SoftwareComponentFactory(name='esxi')
        self.db.save_relation(software_component_2, relations.IsOn(), abstract_machine_2)

        virtual_configuration_3 = infrastructure_factories.VirtualConfigurationFactory(
            cluster_name='cluster1',
            datacenter_name='datacenter',
        )
        self.db.save_relation(software_component_2, relations.Has(), virtual_configuration_3)

        # Test
        self.perform_consolidation()
        consolidated_virtual_configurations = self.db.all(infrastructure.ConsolidatedVirtualConfiguration)

        self.assertEqual(2, len(consolidated_virtual_configurations))

    def test_consolidate_machines_from_db_queries_and_cpu_queries(self):
        mgmt_targets = oracle_db_factories.MgmtTargetsFactory(_evidence_set_id='federation', _collection_id='starfleet')
        ldmlist = unix_factories.LdmListFactory(_evidence_set_id='borg', _collection_id='starfleet')

        machine1 = infrastructure_factories.AbstractMachineFactory(
            domain_name='bashir',
            name='crusher',
            ip_address=None,
            number_of_logical_processors=None,
            uuid=None,
            vm_name=None,
        )
        machine2 = infrastructure_factories.AbstractMachineFactory(
            domain_name=None,
            name='crusher',
            ip_address=None,
            number_of_logical_processors=None,
            uuid=None,
            vm_name=None,
        )

        ldom_config = infrastructure_factories.LdomConfigurationFactory()

        self.db.save_relation(mgmt_targets, relations.Proves(), machine1)
        self.db.save_relation(ldmlist, relations.Proves(), machine2)
        self.db.save_relation(ldom_config, relations.RefersTo(), machine1)

        # Test
        self.perform_consolidation()
        self.db.get(infrastructure.ConsolidatedAbstractMachine, name='crusher')
