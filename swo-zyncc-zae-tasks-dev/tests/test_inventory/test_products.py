# %%
from taskrunner.test.utils import ZaeTestCase

from inventory import products


class ProductNameTest(ZaeTestCase):
    def test_init(self):
        self.assertEqual('database', products.ProductName.DATABASE.value)
        self.assertEqual('DATABASE', products.ProductName.DATABASE.name)

    def test_sorted(self):
        self.assertEqual(sorted(products.ProductName), list(products.ProductName))

    def test_product_name(self):
        combinations = [
            ('ACCESS_MANAGER', 'access manager'),
            ('ZIGZAG_ECOMMERCE_PLATFORM', 'zigzag ecommerce platform'),
        ]
        for name, value in combinations:
            with self.subTest(name=name, value=value):
                self.assertEqual(products.ProductName[name], products.ProductName(value))

                self.assertEqual(name, products.ProductName(value).name)
                self.assertEqual(value, products.ProductName(value).value)

    def test_values_lowercase(self):
        for member in products.ProductName:
            with self.subTest(name=member.name):
                self.assertEqual(member.value.lower(), member.value)
