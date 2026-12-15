# %%
from taskrunner.test.factories import infrastructure_factories
from taskrunner.test.utils import ArangoZaeTestCase

from consolidation import unbusted_ghosts


class UnbustedGhostsTest(ArangoZaeTestCase):
    def test_check_unbusted_ghosts(self):
        """Test for remaining unbusted ghosts."""
        with self.subTest('Empty database is ok'):
            self.assertFalse(unbusted_ghosts.check_unbusted_ghosts())

        infrastructure_factories.ConsolidatedAbstractMachineFactory(_reliability=1)

        with self.subTest('Single non-ghost object is ok'):
            self.assertFalse(unbusted_ghosts.check_unbusted_ghosts())

        infrastructure_factories.ConsolidatedAbstractMachineFactory(_reliability=0)

        with self.subTest('Any remaining ghost is bad'):
            self.assertTrue(unbusted_ghosts.check_unbusted_ghosts())
