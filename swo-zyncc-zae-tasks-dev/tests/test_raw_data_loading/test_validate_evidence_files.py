# %%
from taskrunner.test.utils import ZaeTestCase

from raw_data_loading import validate_evidence_files


class ProcessSectionsTest(ZaeTestCase):
    def test_process_sections_and_sub_sections(self):
        sections = [
            {
                'name': 'Parent',
                'status': 'success',
                'matchers': [
                    {
                        'name': 'Subsection 1',
                        'status': 'success',
                    },
                    {
                        'name': 'Subsection 2',
                        'status': 'success',
                        'matchers': [
                            {
                                'name': 'Subsubsection 1',
                                'status': 'section_not_found',
                            },
                            {
                                'name': 'Subsubsection 2',
                                'status': 'success',
                            },
                        ],
                    },
                ],
            },
        ]
        flattened_sections = []
        reasons = []
        validate_evidence_files.process_sections(sections, flattened_sections, reasons)

        self.assertEqual(
            [
                ('Subsection 1', 'success'),
                ('Subsubsection 1', 'section_not_found'),
                ('Subsubsection 2', 'success'),
            ],
            flattened_sections,
        )
        self.assertEqual(
            ['Section_not_found in section Subsubsection 1'],
            reasons,
        )

    def test_process_sections_and_sub_sections_report_upto_parent(self):
        sections = [
            {
                'name': 'Parent',
                'status': 'success',
                'report_upto_here': True,
                'matchers': [
                    {
                        'name': 'Subsection 1',
                        'status': 'success',
                    },
                    {
                        'name': 'Subsection 2',
                        'status': 'success',
                        'matchers': [
                            {
                                'name': 'Subsubsection 1',
                                'status': 'section_not_found',
                            },
                            {
                                'name': 'Subsubsection 2',
                                'status': 'success',
                            },
                        ],
                    },
                ],
            },
        ]
        flattened_sections = []
        reasons = []
        validate_evidence_files.process_sections(sections, flattened_sections, reasons)

        self.assertEqual(
            [
                ('Parent', 'success'),
            ],
            flattened_sections,
        )
        self.assertEqual(
            [],
            reasons,
        )

    def test_process_sections_and_sub_sections_report_upto_sub_section(self):
        sections = [
            {
                'name': 'Parent',
                'status': 'success',
                'matchers': [
                    {
                        'name': 'Subsection 1',
                        'status': 'success',
                    },
                    {
                        'name': 'Subsection 2',
                        'status': 'success',
                        'report_upto_here': True,
                        'matchers': [
                            {
                                'name': 'Subsubsection 1',
                                'status': 'section_not_found',
                            },
                            {
                                'name': 'Subsubsection 2',
                                'status': 'success',
                            },
                        ],
                    },
                ],
            },
        ]
        flattened_sections = []
        reasons = []
        validate_evidence_files.process_sections(sections, flattened_sections, reasons)

        self.assertEqual(
            [
                ('Subsection 1', 'success'),
                ('Subsection 2', 'success'),
            ],
            flattened_sections,
        )
        self.assertEqual(
            [],
            reasons,
        )

    def test_process_sections_and_sub_sections_report_upto_sub_section_and_failure_in_parent(self):
        sections = [
            {
                'name': 'Parent',
                'status': 'subsections_invalid',
                'matchers': [
                    {
                        'name': 'Subsection 1',
                        'status': 'success',
                    },
                    {
                        'name': 'Subsection 2',
                        'status': 'success',
                        'report_upto_here': True,
                        'matchers': [
                            {
                                'name': 'Subsubsection 1',
                                'status': 'section_not_found',
                            },
                            {
                                'name': 'Subsubsection 2',
                                'status': 'success',
                            },
                        ],
                    },
                ],
            },
        ]
        flattened_sections = []
        reasons = []
        validate_evidence_files.process_sections(sections, flattened_sections, reasons)

        self.assertEqual(
            [
                ('Subsection 1', 'success'),
                ('Subsection 2', 'success'),
            ],
            flattened_sections,
        )
        self.assertEqual(
            ['Subsections_invalid in section Parent'],
            reasons,
        )
