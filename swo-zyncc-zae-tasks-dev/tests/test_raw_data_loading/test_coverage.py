from collections import defaultdict

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading import coverage, exceptions


class FindRangesTestCase(ZaeTestCase):
    def test_ranges(self):
        sections = [
            {
                'line_numbers': (0, 100),
                'matchers': [
                    {
                        'line_numbers': (0, 10),
                    },
                    {
                        'line_numbers': (50, 55),
                    },
                ],
            },
            {
                'line_numbers': (110, 111),
            },
            {
                'status': 'section_not_found',
            },
        ]

        self.assertEqual(
            {
                *range(11),
                *range(50, 56),
                *range(110, 112),
            },
            coverage.find_ranges(sections),
        )


class TallySectionsTestCase(ZaeTestCase):
    def test_tally_sections(self):
        sections = [
            {
                'status': 'section_not_found',
                'matchers': [
                    {
                        'name': 'no status, never get here',
                    },
                ],
            },
            {
                'status': 'success',
            },
            {
                'status': 'section_not_found',
            },
            {
                'status': 'success',
                'matchers': [
                    {
                        'status': 'validation',
                    },
                ],
            },
        ]

        self.assertEqual(
            {
                'success': 2,
                'section_not_found': 2,
                'unreached': 1,
                'validation': 1,
            },
            coverage.tally_sections(sections),
        )

    def test_add_tally_to_existing(self):
        sections = [
            {
                'status': 'section_not_found',
                'matchers': [
                    {
                        'name': 'no status, never get here',
                    },
                ],
            },
            {
                'status': 'section_not_found',
            },
            {
                'status': 'success',
                'matchers': [
                    {
                        'status': 'validation',
                    },
                ],
            },
        ]

        self.assertEqual(
            {
                'success': 3,
                'section_not_found': 2,
                'unreached': 1,
                'validation': 1,
            },
            coverage.tally_sections(sections, defaultdict(int, success=2)),
        )


class GatherVersionsTestCase(ZaeTestCase):
    def test_simple(self):
        sections = [
            {
                'versions': ['A', 'B'],
                'status': 'success',
            },
        ]

        self.assertSetEqual({'A', 'B'}, coverage.gather_versions(sections))

    def test_submatchers(self):
        sections = [
            {
                'status': 'success',
                'matchers': [
                    {
                        'status': 'success',
                        'versions': ['C'],
                    },
                ],
            },
        ]

        self.assertSetEqual({'C'}, coverage.gather_versions(sections))

    def test_subset(self):
        sections = [
            {
                'status': 'success',
                'versions': ['A', 'B', 'C'],
                'matchers': [
                    {
                        'status': 'success',
                        'matchers': [
                            {
                                'status': 'success',
                                'versions': ['B', 'C'],
                            },
                        ],
                    },
                    {
                        'status': 'success',
                        'versions': ['A', 'B'],
                    },
                ],
            },
        ]

        self.assertSetEqual({'B'}, coverage.gather_versions(sections))

    def test_ignored_failure(self):
        sections = [
            {
                'status': 'success',
                'versions': ['A', 'B', 'C'],
                'matchers': [
                    {
                        'matchers': [
                            {
                                'status': 'not found',
                                'versions': ['B', 'C'],
                            },
                        ],
                    },
                    {
                        'status': 'success',
                        'versions': ['A', 'B'],
                    },
                ],
            },
        ]

        self.assertSetEqual({'A', 'B'}, coverage.gather_versions(sections))

    def test_ignored_failure_single_section(self):
        sections = [
            {
                'status': 'error',
                'versions': ['A'],
            },
        ]

        self.assertSetEqual(set(), coverage.gather_versions(sections))

    def test_non_matching_successful_sections(self):
        sections = [
            {
                'status': 'success',
                'versions': ['A'],
            },
            {
                'status': 'success',
                'versions': ['B'],
            },
        ]

        with self.assertRaises(exceptions.VersionConflictError):
            coverage.gather_versions(sections)
