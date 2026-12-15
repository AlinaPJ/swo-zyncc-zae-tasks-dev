# %%
from stat import S_IMODE

from taskrunner.consts import settings
from taskrunner.test.utils import ZaeTestCase

from ad_hoc.update_permissions import update_permissions


class UpdatePermissionsTest(ZaeTestCase):
    def test_update_permissions(self):
        (settings.input_path / 'directory').mkdir(mode=0o641)
        (settings.input_path / 'file').touch(mode=0o704)

        update_permissions.main()

        with self.subTest('Correct permissions for directories'):
            self.assertEqual(0o777, S_IMODE((settings.input_path / 'directory').stat().st_mode))

        with self.subTest('Correct permissions for files'):
            self.assertEqual(0o666, S_IMODE((settings.input_path / 'file').stat().st_mode))
