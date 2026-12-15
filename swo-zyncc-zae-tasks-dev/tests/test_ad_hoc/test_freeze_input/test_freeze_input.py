# %%
import pathlib
import shutil

from taskrunner.consts import settings
from taskrunner.test.utils import ZaeTestCase

from ad_hoc.freeze_input import freeze_input


class FreezeInputTest(ZaeTestCase):
    def test_freeze_input(self):
        shutil.copytree(
            pathlib.Path(__file__).parent / 'testdata',
            settings.input_path,
            dirs_exist_ok=True,
        )
        ignore_existing = False
        client_name = ''

        with self.subTest('Error raised if no client name provided'):
            with self.assertRaises(ValueError):
                freeze_input.main(client_name, ignore_existing)

        client_name = 'TestClient'

        path_to_expected_file = freeze_input.main(client_name, ignore_existing)
        self.assertTrue(path_to_expected_file.exists())

        with self.subTest('Error raised if other files exist and ignore_existing is False'):
            with self.assertRaises(FileExistsError):
                freeze_input.main(client_name, ignore_existing)

        ignore_existing = True

        path_to_expected_file = freeze_input.main(client_name, ignore_existing)
        self.assertTrue(path_to_expected_file.exists())
