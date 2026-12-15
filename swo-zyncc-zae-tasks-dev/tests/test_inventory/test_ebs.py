# %%
from operator import attrgetter

from taskrunner.test.utils import ZaeTestCase

from inventory import ebs


class ProductNameTest(ZaeTestCase):
    def test_sorted(self):
        self.assertEqual(sorted(ebs.EbsApplication, key=attrgetter('name')), list(ebs.EbsApplication))
