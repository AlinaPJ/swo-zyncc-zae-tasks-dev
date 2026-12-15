from zae_data_models import relations, tag

from taskrunner.test.factories import files_factories, infrastructure_factories, oracle_db_factories
from taskrunner.test.utils import ArangoZaeTestCase

from shared import raw_paths as paths
from transformations.add_business_unit_tags import add_business_unit_tags, get_evidence_set_tag_map


class AddBusinessUnitTagsTests(ArangoZaeTestCase):
    def test_get_evidence_set_tag_map(self):
        with self.subTest('No evidence sets with business unit tags'):
            evidence_set = files_factories.EvidenceSetFactory(business_unit=None)
            self.assertEqual({}, get_evidence_set_tag_map())

        with self.subTest('Evidence sets with business unit tags'):
            evidence_set = files_factories.EvidenceSetFactory(business_unit='abc')
            other_evidence_set = files_factories.EvidenceSetFactory(business_unit='def')

            evidence_set_tag_map = get_evidence_set_tag_map()

            self.assertEqual(
                evidence_set.business_unit,
                evidence_set_tag_map[evidence_set._id].value,
            )
            self.assertEqual(
                other_evidence_set.business_unit,
                evidence_set_tag_map[other_evidence_set._id].value,
            )

    def test_add_business_unit_tags(self):
        path_to_tag = paths.TO_TAG

        with self.subTest('No evidence sets with business unit tags'):
            evidence_set = files_factories.EvidenceSetFactory(business_unit=None)
            version = oracle_db_factories.VVersionFactory(_evidence_set_id=evidence_set._id)
            machine = infrastructure_factories.AbstractMachineFactory()
            self.db.save_relation(version, relations.Proves(), machine)

            add_business_unit_tags()

            tags = self.db.all_iter(tag.Tag)
            self.assertEqual(0, len(tags))

        with self.subTest('Evidence set with business unit tag'):
            evidence_set = files_factories.EvidenceSetFactory(business_unit='abc')
            version = oracle_db_factories.VVersionFactory(_evidence_set_id=evidence_set._id)
            machine = infrastructure_factories.AbstractMachineFactory()
            self.db.save_relation(version, relations.Proves(), machine)

            add_business_unit_tags()

            tags = self.db.get_related(machine, path_to_tag)
            self.assertEqual(1, len(tags))
            self.assertEqual(evidence_set.business_unit, tags[0].value)
