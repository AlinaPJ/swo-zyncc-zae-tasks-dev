# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.hp_ud import validators


class ValidatorsTest(ZaeTestCase):
    def test_physical_device_model_and_manufacturer(self):
        with self.subTest('Valid machine model and single word manufacturer with slashes in value'):
            validators.physical_device_model_and_manufacturer(
                '/hardware computers/servers/dell poweredge r640 g10/',
                raw_data_model=None,
            )

        with self.subTest('Valid machine model and single word manufacturer without slashes in value'):
            validators.physical_device_model_and_manufacturer('dell poweredge r840 server', raw_data_model=None)

        with self.subTest('Valid machine model and multiple word manufacturer with slashes in value'):
            validators.physical_device_model_and_manufacturer(
                '/hardware computers/servers/hewlett packard enterprise proliant dl380 g9 server/',
                raw_data_model=None,
            )

        with self.subTest('Valid machine model and multiple word manufacturer without slashes in value'):
            validators.physical_device_model_and_manufacturer(
                'hewlett packard enterprise proliant dl380 g9 server',
                raw_data_model=None,
            )
