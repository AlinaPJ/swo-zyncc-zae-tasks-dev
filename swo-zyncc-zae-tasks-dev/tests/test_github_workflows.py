# %%
import json

from taskrunner.consts import settings
from taskrunner.test.utils import ZaeTestCase


def raise_on_duplicate_keys(pairs):
    result_dict = {}

    duplicate_keys = []

    for key, value in pairs:
        if key in result_dict:
            duplicate_keys.append(key)

        result_dict[key] = value

    if duplicate_keys:
        raise ValueError(f'Duplicate keys in JSON object {duplicate_keys}')

    return result_dict


class GithubWorkflowTest(ZaeTestCase):
    override_tasks_path = False

    def test_assignment_mapping_exists(self):
        contentowners_path = settings.tasks_path / '.github/CONTENTOWNERS.json'

        with self.subTest('Review assignment mapping exists and is valid JSON'):
            self.assertTrue(contentowners_path.exists())

            contentowners = json.loads(
                contentowners_path.read_text(),
                object_pairs_hook=raise_on_duplicate_keys,
            )

        for path in contentowners:
            with self.subTest('Each listed directory or file exists', path=path):
                self.assertTrue((settings.tasks_path / path).exists())

            with self.subTest('Each path ends with either a python extension or a slash', path=path):
                self.assertTrue(path.endswith(('/', '.py')))

        with self.subTest('Paths are sorted alphabetically'):
            self.assertEqual(sorted(contentowners.keys()), list(contentowners.keys()))
