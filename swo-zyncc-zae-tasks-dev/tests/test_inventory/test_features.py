# %%
from taskrunner.test.utils import ZaeTestCase

from inventory import features


class DbFeatureNameTest(ZaeTestCase):
    def test_init(self):
        self.assertEqual('Multitenant', features.DbFeatureName.MULTITENANT.value)
        self.assertEqual('MULTITENANT', features.DbFeatureName.MULTITENANT.name)

    def test_sorted(self):
        self.assertEqual(sorted(features.DbFeatureName), list(features.DbFeatureName))

    def test_db_feature(self):
        combinations = [
            ('MULTITENANT', 'Multitenant'),
            ('TUNING_PACK', 'Tuning Pack'),
        ]
        for name, value in combinations:
            with self.subTest(name=name, value=value):
                self.assertEqual(features.DbFeatureName[name], features.DbFeatureName(value))

                self.assertEqual(name, features.DbFeatureName(value).name)
                self.assertEqual(value, features.DbFeatureName(value).value)


class OemFeatureNameTest(ZaeTestCase):
    def test_init(self):
        self.assertEqual('Diagnostics Pack', features.OemFeatureName.DIAGNOSTICS_PACK.value)
        self.assertEqual('DIAGNOSTICS_PACK', features.OemFeatureName.DIAGNOSTICS_PACK.name)

    def test_sorted(self):
        self.assertEqual(sorted(features.OemFeatureName), list(features.OemFeatureName))

    def test_oem_feature(self):
        combinations = [
            ('DIAGNOSTICS_PACK', 'Diagnostics Pack'),
            ('TUNING_PACK', 'Tuning Pack'),
        ]
        for name, value in combinations:
            with self.subTest(name=name, value=value):
                self.assertEqual(features.OemFeatureName[name], features.OemFeatureName(value))

                self.assertEqual(name, features.OemFeatureName(value).name)
                self.assertEqual(value, features.OemFeatureName(value).value)
