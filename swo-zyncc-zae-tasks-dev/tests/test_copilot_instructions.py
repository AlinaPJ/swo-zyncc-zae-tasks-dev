# %%
from pathlib import Path

import taskrunner

from taskrunner.consts import settings
from taskrunner.test import copilot_instructions as ci
from taskrunner.test.utils import ZaeTestCase

TASKRUNNER_ROOT = Path(taskrunner.__file__).resolve().parents[1]


class CopilotInstructionsTest(ZaeTestCase):
    """Validate the Copilot instruction and prompt files.

    The conventions are described in .github/instructions/instruction-maintenance.instructions.md.
    """

    override_tasks_path = False

    def setUp(self):
        super().setUp()
        self.repo_root = settings.tasks_path
        self.files = ci.instruction_files(self.repo_root)
        taskrunner_checkout = TASKRUNNER_ROOT if (TASKRUNNER_ROOT / '.github').is_dir() else None
        self.other_repos = {'zae-taskrunner': taskrunner_checkout}
        # Newer APIs land in zae-taskrunner first; CI may still check out its default branch until that PR merges.
        self.review_criteria = getattr(ci, 'REVIEW_CRITERIA', 'REVIEW.md')
        self.shared_assets = getattr(ci, 'SHARED_ASSETS', ())

    def test_files_found(self):
        relative_paths = [file.relative for file in self.files]
        self.assertIn(ci.REPO_WIDE, relative_paths)
        if hasattr(ci, 'REVIEW_CRITERIA'):
            self.assertIn(ci.REVIEW_CRITERIA, relative_paths)
        for shared_file in ci.SHARED_FILES:
            with self.subTest(shared_file):
                self.assertIn(shared_file, relative_paths)
                self.assertTrue((self.repo_root / shared_file).is_file())
        for shared_asset in self.shared_assets:
            with self.subTest(shared_asset):
                self.assertNotIn(shared_asset, relative_paths)
                self.assertTrue((self.repo_root / shared_asset).is_file())

    def test_frontmatter(self):
        plain_files = {ci.REPO_WIDE, self.review_criteria}
        for file in self.files:
            with self.subTest(file=file.relative):
                is_plain = file.relative in plain_files or getattr(file, 'is_review_criteria', False)
                if is_plain:
                    self.assertEqual({}, file.frontmatter, 'plain Markdown file without frontmatter')
                    continue

                self.assertTrue(file.frontmatter.get('description'), 'description is required')
                if file.is_prompt:
                    continue
                if file.is_skill:
                    self.assertEqual(
                        file.path.parent.name,
                        file.frontmatter.get('name'),
                        'skill name matches its directory',
                    )
                    continue

                self.assertTrue(file.frontmatter['description'].startswith('Use when'))
                if file.is_authoring:
                    self.assertNotIn('applyTo', file.frontmatter, 'authoring guides load on demand only')
                    self.assertEqual('code-review', file.frontmatter.get('excludeAgent'))
                else:
                    self.assertTrue(file.apply_to, 'rules files need applyTo')

    def test_apply_to_matches_files(self):
        tracked = ci.tracked_files(self.repo_root)
        for file in self.files:
            for glob, pattern in zip(file.apply_to, file.apply_to_patterns, strict=True):
                with self.subTest(file=file.relative, glob=glob):
                    self.assertTrue(any(pattern.match(path) for path in tracked), 'glob matches no tracked file')

    def test_references_exist(self):
        problems = [problem for file in self.files for problem in ci.unresolved_references(file, self.other_repos)]
        # Older zae-taskrunner checkouts do not ignore generated graphify paths yet.
        if not hasattr(ci, 'GENERATED_PREFIXES'):
            problems = [problem for problem in problems if '`graphify-out/' not in problem]
        self.assertEqual([], problems)

    def test_no_markdown_links(self):
        links = [link for file in self.files for link in ci.markdown_links(file)]
        self.assertEqual([], links, 'Reference files with backticked paths, not Markdown links')

    def test_size_budgets(self):
        for file in self.files:
            lines = file.text.count('\n')
            with self.subTest(file=file.relative):
                if file.relative == ci.REPO_WIDE:
                    self.assertLessEqual(lines, ci.MAX_REPO_WIDE_LINES)
                    core = ci.core_block(file.text)
                    self.assertIsNotNone(core, 'ZAE core block markers are missing')
                    self.assertIn(ci.REVIEW_HEADING, str(core), 'review checklist used by all review surfaces')
                    self.assertLessEqual(core.count('\n') + 1, ci.MAX_CORE_LINES)
                elif getattr(file, 'is_review_criteria', False):
                    self.assertLessEqual(lines, ci.MAX_REVIEW_CRITERIA_LINES)
                elif file.is_skill:
                    self.assertLessEqual(lines, getattr(ci, 'MAX_SKILL_LINES', ci.MAX_RULES_LINES))
                elif file.is_authoring:
                    self.assertLessEqual(lines, ci.MAX_AUTHORING_LINES)
                elif file.is_rules:
                    self.assertLessEqual(lines, ci.MAX_RULES_LINES)
                    self.assertLessEqual(len(file.text), ci.MAX_RULES_CHARS)

    def test_stacked_size(self):
        sizes = ci.stacked_sizes(self.repo_root, self.files)
        too_large = {path: size for path, size in sizes.items() if size > ci.MAX_STACKED_CHARS}
        self.assertEqual({}, too_large)

    def test_shared_files_match_taskrunner(self):
        """The core block and shared files are edited in zae-taskrunner and copied here verbatim."""
        self.assertTrue(
            (TASKRUNNER_ROOT / '.github').is_dir(),
            f'zae-taskrunner checkout with .github/ not found at {TASKRUNNER_ROOT}',
        )
        if not hasattr(ci, 'SHARED_ASSETS'):
            self.skipTest(
                'zae-taskrunner on this CI checkout is older than the shared AI-review assets; '
                'merge the zae-taskrunner PR to the default branch first, then re-run',
            )

        with self.subTest('ZAE core block'):
            ours = ci.core_block((self.repo_root / ci.REPO_WIDE).read_text())
            theirs = ci.core_block((TASKRUNNER_ROOT / ci.REPO_WIDE).read_text())
            self.assertIsNotNone(theirs, 'zae-taskrunner copilot-instructions.md has no ZAE core block')
            self.assertEqual(theirs, ours, 'Copy the ZAE core block from zae-taskrunner')

        for shared_path in (*ci.SHARED_FILES, *ci.SHARED_ASSETS):
            with self.subTest(shared_path):
                self.assertEqual(
                    (TASKRUNNER_ROOT / shared_path).read_text(),
                    (self.repo_root / shared_path).read_text(),
                    f'Copy {shared_path} from zae-taskrunner',
                )
