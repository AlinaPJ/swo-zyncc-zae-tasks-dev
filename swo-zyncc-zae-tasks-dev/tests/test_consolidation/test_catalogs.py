# %%
from zae_data_models import infrastructure, relations

from taskrunner.test.utils import ZaeTestCase

from consolidation import ghostbusters
from consolidation.catalogs import abstract_machine, base, cardinality, relatives

from tests.test_consolidation.utils import CatalogTestMixin


class CatalogsTest(CatalogTestMixin, ZaeTestCase):
    def test_abstract_machine(self):
        self.assert_valid_consolidations(abstract_machine.CONSOLIDATIONS)
        self.assert_consolidates_abstract_machines(abstract_machine.CONSOLIDATIONS)
        self.assert_doesnt_consolidate_related_objects(abstract_machine.CONSOLIDATIONS)

    def test_base(self):
        self.assert_valid_consolidations(base.CONSOLIDATIONS)
        # This rule is desired but not compatible with current consolidation rules
        # self.assert_doesnt_consolidate_abstract_machines(base.CONSOLIDATIONS)
        self.assert_doesnt_consolidate_related_objects(base.CONSOLIDATIONS)

    def test_cardinality(self):
        self.assert_valid_consolidations(cardinality.get_catalog('zeroth'))

    def test_ghostbusters(self):
        self.assert_valid_consolidations(ghostbusters.CONSOLIDATIONS)
        self.assert_filters_ghosts(ghostbusters.CONSOLIDATIONS)

    def test_relatives(self):
        self.assert_valid_consolidations(relatives.CONSOLIDATIONS)
        self.assert_consolidates_related_objects(relatives.CONSOLIDATIONS)

    def assert_consolidates_abstract_machines(self, sections):
        """Check that sections only consolidate AbstractMachines."""
        for section in sections:
            if 'subsections' in section:
                self.assert_consolidates_abstract_machines(section['subsections'])
            else:
                with self.subTest('Section should consolidate AbstractMachines', name=section['name']):
                    self.assertEqual(infrastructure.ConsolidatedAbstractMachine, section['model_class'])

    def assert_doesnt_consolidate_abstract_machines(self, sections):
        """Check that sections do not consolidate AbstractMachines."""
        for section in sections:
            if 'subsections' in section:
                self.assert_doesnt_consolidate_abstract_machines(section['subsections'])
            else:
                with self.subTest('Section should not consolidate AbstractMachines', name=section['name']):
                    self.assertNotEqual(infrastructure.ConsolidatedAbstractMachine, section['model_class'])

    def assert_filters_ghosts(self, sections):
        """Check that sections only consolidate ghosts objects to non-ghosts."""
        for section in sections:
            if 'subsections' in section:
                self.assert_filters_ghosts(section['subsections'])
            else:
                with self.subTest('Section should filter origins to be ghosts', name=section['name']):
                    self.assertEqual(0, section.get('origin_filters', {}).get('_reliability', None))

                with self.subTest('Section should filter destinations to be non-ghosts', name=section['name']):
                    self.assertEqual(0, section.get('destination_filters', {}).get('_reliability__ne', None))

    def assert_consolidates_related_objects(self, sections):
        """Check that sections only consolidate objects proven by the same evidence set."""
        for section in sections:
            if 'subsections' in section:
                self.assert_consolidates_related_objects(section['subsections'])
            elif 'origin_source' in section:
                continue
            elif 'path_to_destination' in section:
                # Path should be via raw data models, not infrastructure, except for this one special case
                # FIXME: Try to make this consolidation match the usual requirements, or at least support it in
                # future consolidation methods
                if section['name'] == 'VirtualConfigurations proven by MachineCompleteness for ESXis acting as vCenter':
                    continue
                with self.subTest(
                    'A path to destination section should have a path via raw data',
                    name=section['name'],
                ):
                    self.assertTrue(section['path_to_destination'].startswith(relations.Proves.__table__))
            else:
                with self.subTest('A group-by section should group by evidence set', name=section['name']):
                    self.assertTrue(section.get('group_by_evidence_set', False))

    def assert_doesnt_consolidate_related_objects(self, sections):
        """Check that sections do not only consolidate objects proven by the same evidence set."""
        for section in sections:
            if 'subsections' in section:
                self.assert_doesnt_consolidate_related_objects(section['subsections'])
            elif 'origin_source' in section:
                raise ValueError('This section should be in the relatives catalog', section['name'])
            elif 'path_to_destination' in section:
                # Path should not be via raw data models, but via infrastructure
                self.assertFalse(section['path_to_destination'].startswith(relations.Proves.__table__))
            else:
                self.assertNotIn('group_by_evidence_set', section)
