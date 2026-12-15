# %%
from taskrunner.test.utils import ZaeTestCase

from inventory import licenses


class LicenseTest(ZaeTestCase):
    def test_init(self):
        self.assertEqual(('Database', 'Enterprise Edition'), licenses.License.DB_EE.value)
        self.assertEqual('DB_EE', licenses.License.DB_EE.name)
        self.assertEqual('Database', licenses.License.DB_EE.full_name)
        self.assertEqual('Enterprise Edition', licenses.License.DB_EE.edition)

    def test_sortable(self):
        self.assertNotEqual(licenses.License.DB_EE, licenses.License.COH_EE)
        self.assertLess(licenses.License.COH_EE, licenses.License.DB_EE)
        self.assertGreater(licenses.License.DB_EE, licenses.License.COH_EE)

    def test_license(self):
        combinations = [
            ('DB_SE', ('Database', 'Standard Edition')),
            ('OATS', ('Application Testing Suite', None)),
        ]
        for name, value in combinations:
            with self.subTest(name=name, value=value):
                self.assertEqual(licenses.License[name], licenses.License(value))

                self.assertEqual(name, licenses.License(value).name)
                self.assertEqual(value, licenses.License(value).value)
