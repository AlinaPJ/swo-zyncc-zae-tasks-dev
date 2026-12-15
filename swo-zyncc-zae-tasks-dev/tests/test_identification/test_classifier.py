# %%
from taskrunner.test.factories import products_factories
from taskrunner.test.utils import ZaeTestCase

from identification import classifier
from inventory import products


class GetLicensesTest(ZaeTestCase):
    def test_known_combination(self):
        """No products, so no license."""
        data = [0] * len(products.ProductName)
        self.assertEqual((True, [], None), classifier.get_licenses(data))

    def test_unknown_combination(self):
        """All products, unknown combination, proposed licenses depend on training data."""
        data = [1] * len(products.ProductName)
        known_combination, _, probabilities = classifier.get_licenses(data)
        self.assertFalse(known_combination)
        self.assertIsNotNone(probabilities)


class CreateDataTest(ZaeTestCase):
    def test_no_products(self):
        self.assertEqual([0] * len(products.ProductName), classifier.create_data([]))

    def test_one_product(self):
        product_list = [
            products_factories.SoftwareProductFactory.build(name=products.ProductName.ACCESS_CONTROLS_GOVERNOR.value),
        ]
        data = [0] * len(products.ProductName)
        data[0] = 1  # set ProductName.ACCESS_CONTROLS_GOVERNOR to 1
        self.assertEqual(data, classifier.create_data(product_list))

    def test_all_products(self):
        product_list = [
            products_factories.SoftwareProductFactory.build(name=product.value) for product in products.ProductName
        ]
        self.assertEqual([1] * len(products.ProductName), classifier.create_data(product_list))

    def test_other_products(self):
        product_list = products_factories.SoftwareProductFactory.build_batch(size=5)
        self.assertEqual([0] * len(products.ProductName), classifier.create_data(product_list))
