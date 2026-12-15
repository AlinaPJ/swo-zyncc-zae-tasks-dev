import ast
import os
import unittest

from pathlib import Path

# This test enforces the path-centralization architecture (ZYNCC-760):
# reusable graph-traversal paths (path_creator(...)) may only be defined in the two
# central registries. Everywhere else the number of path_creator(...) calls is frozen
# by the BASELINE below and may only SHRINK over time (a "ratchet").
#
# - Adding path_creator(...) to a new file, or increasing the count in an existing
#   file, fails this test: move the path into shared/consolidated_paths.py or
#   shared/raw_paths.py instead.
# - When you centralize a file (remove inline path_creator calls), lower or remove its
#   BASELINE entry in the same change. The test tells you exactly what to update.

# Root of the tasks repository; this file lives at tests/test_shared/<name>.py.
REPO_ROOT = Path(__file__).resolve().parents[2]

# The only two modules allowed to define reusable paths.
REGISTRY_FILES = frozenset(
    {
        'shared/consolidated_paths.py',
        'shared/raw_paths.py',
    },
)

# Non-source directories to skip while walking the tree.
SKIP_DIR_NAMES = frozenset(
    {
        '.git',
        '.venv',
        '.ipynb_checkpoints',
        '__pycache__',
        'zae_data-models',
        'Files for processing',
    },
)

# Ratchet baseline: files that still contain inline path_creator(...) calls, with exact
# counts. This mapping may only shrink. See the module docstring above for the workflow.
BASELINE = {}


def _is_path_creator_call(node):
    """Return True if an AST node is a call to path_creator(...) (by name or attribute)."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return func.id == 'path_creator'
    if isinstance(func, ast.Attribute):
        return func.attr == 'path_creator'
    return False


class PathCentralizationTest(unittest.TestCase):
    """Guardrail enforcing that path_creator(...) is only used in the two registries."""

    def _iter_source_files(self):
        for dirpath, dirnames, filenames in os.walk(REPO_ROOT):
            # Prune skipped directories in place so os.walk does not descend into them.
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIR_NAMES]
            for filename in filenames:
                if not filename.endswith('.py'):
                    continue
                path = Path(dirpath) / filename
                rel = path.relative_to(REPO_ROOT).as_posix()
                if rel in REGISTRY_FILES:
                    continue
                yield rel, path

    def _current_counts(self):
        counts = {}
        for rel, path in self._iter_source_files():
            source = path.read_text(encoding='utf-8')
            # Cheap pre-filter: only parse files that mention path_creator at all.
            if 'path_creator' not in source:
                continue
            tree = ast.parse(source)
            count = sum(1 for node in ast.walk(tree) if _is_path_creator_call(node))
            if count:
                counts[rel] = count
        return counts

    def test_path_creator_ratchet(self):
        current = self._current_counts()

        new_files = sorted(set(current) - set(BASELINE))
        increased = sorted(f for f in current if f in BASELINE and current[f] > BASELINE[f])
        stale = sorted(f for f in BASELINE if current.get(f, 0) < BASELINE[f])

        messages = []
        if new_files or increased:
            details = [f'  {f}: {current[f]} (baseline {BASELINE.get(f, 0)})' for f in [*new_files, *increased]]
            messages.append(
                'New inline path_creator(...) definitions detected. Define reusable paths in '
                'shared/consolidated_paths.py (post-consolidation) or shared/raw_paths.py '
                '(pre-consolidation) instead of inline:\n' + '\n'.join(details),
            )
        if stale:
            details = [f'  {f}: {current.get(f, 0)} (baseline {BASELINE[f]})' for f in stale]
            messages.append(
                'The BASELINE in this test is stale (paths were centralized - good!). Lower or '
                'remove these entries to keep the ratchet tight:\n' + '\n'.join(details),
            )

        self.assertFalse(messages, '\n\n'.join(messages))


if __name__ == '__main__':
    unittest.main()
