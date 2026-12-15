# %%
from taskrunner.test.utils import ZaeTestCase

from inventory import entitlements


class DbTest(ZaeTestCase):
    def test_sorted(self):
        self.assertEqual(sorted(entitlements.Db), list(entitlements.Db))


class FmwTest(ZaeTestCase):
    def test_sorted(self):
        self.assertEqual(sorted(entitlements.Fmw), list(entitlements.Fmw))


class BiTest(ZaeTestCase):
    def test_sorted(self):
        self.assertEqual(sorted(entitlements.Bi), list(entitlements.Bi))
