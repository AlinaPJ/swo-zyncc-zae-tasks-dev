# %%
from taskrunner.consts import settings
from taskrunner.test.utils import ZaeTestCase

from prepare_runset import received_data


class ReceivedDataTest(ZaeTestCase):
    def test_find_received_data(self):
        self.assertEqual([], received_data.find_received_data())

        (settings.received_path / '.bashir').touch()
        (settings.received_path / 'bashir.zip').touch()

        (settings.received_path / 'enterprise').mkdir()
        (settings.received_path / 'enterprise/.q').touch()
        (settings.received_path / 'enterprise/crusher.csv').touch()
        (settings.received_path / 'enterprise/natasha.tar').touch()

        self.assertCountEqual(
            [
                (settings.received_path / 'bashir.zip'),
                (settings.received_path / 'enterprise/crusher.csv'),
                (settings.received_path / 'enterprise/natasha.tar'),
            ],
            received_data.find_received_data(),
        )
