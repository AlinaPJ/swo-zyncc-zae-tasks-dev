# %%
from enum import Enum

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading import utils


def noop(*args, **kwargs):
    """Do nothing."""


class Script(Enum):
    VERSION_1 = 'version1'
    VERSION_2 = 'version2'


class ScrubSectionsTest(ZaeTestCase):
    def test_scrub_sections_inplace(self):
        sections = [
            {
                'name': 'Julian Bashir',
                'processor': {},
                'valid_if': noop,
                'some_other': 'test',
            },
        ]
        utils.scrub_sections(sections)
        expected = [
            {
                'name': 'Julian Bashir',
                'some_other': 'test',
            },
        ]
        self.assertEqual(expected, sections)

    def test_scrub_sections_nothing_to_scrub(self):
        sections = [
            {
                'name': 'Julian Bashir',
            },
        ]
        utils.scrub_sections(sections)
        expected = [
            {
                'name': 'Julian Bashir',
            },
        ]
        self.assertEqual(expected, sections)

    def test_scrub_versions(self):
        sections = [
            {
                'name': 'Julian Bashir',
                'versions': [Script.VERSION_1, Script.VERSION_2],
            },
        ]
        utils.scrub_sections(sections)
        expected = [
            {
                'name': 'Julian Bashir',
                'versions': ['version1', 'version2'],
            },
        ]
        self.assertEqual(expected, sections)
        for section in sections:
            for version in section['versions']:
                with self.subTest(version=version):
                    self.assertIsInstance(version, str)
