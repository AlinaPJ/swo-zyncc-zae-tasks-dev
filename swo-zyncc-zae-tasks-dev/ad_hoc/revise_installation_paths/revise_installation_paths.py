# %%
import ast
import inspect
import logging

from pathlib import Path

import transformations.lookup_tables.fmw.installation_paths as _installation_paths_module

from transformations.base_validators import make_lookup_key
from transformations.lookup_tables.fmw.installation_paths import INSTALLATION_PATHS
from transformations.lookup_tables.fmw.partial_installation_paths import PARTIAL_INSTALLATION_PATHS

INSTALLATION_PATHS_FILE = Path(inspect.getfile(_installation_paths_module))

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


# %%
def _strip_references(value):
    """Return a copy of a component value with any _references keys removed (bibliography metadata only)."""
    if isinstance(value, dict):
        return {k: _strip_references(v) for k, v in value.items() if k != '_references'}
    if isinstance(value, list):
        return [_strip_references(v) for v in value]
    return value


def components_are_equivalent(direct, partial) -> bool:
    """Return True if both component dicts are identical, including all _sub-components.

    Only _references is excluded from comparison because it is bibliography metadata
    and has no effect on pipeline behaviour.
    Non-dict values (e.g. VALID/IGNORED sentinels) are compared by identity.
    """
    if not isinstance(direct, dict) or not isinstance(partial, dict):
        return direct is partial
    return _strip_references(direct) == _strip_references(partial)


def find_partial_match(processed_key: str):
    """Run the two-tier hint/regex lookup against PARTIAL_INSTALLATION_PATHS.

    Returns (hint, regex, component) on the first match, or None if no regex matches.
    """
    for hint, regexes in PARTIAL_INSTALLATION_PATHS.items():
        if hint in processed_key:
            for regex, component in regexes.items():
                if regex.search(processed_key):
                    return hint, regex, component
    return None


def find_matches() -> list[dict]:
    """Return all INSTALLATION_PATHS entries that are fully covered by a regex in PARTIAL_INSTALLATION_PATHS.

    An entry is considered redundant when:
    - A regex in PARTIAL_INSTALLATION_PATHS matches its (normalised) key, AND
    - The component mapping produced by that regex is identical to the direct mapping
      (including _sub-components; only _references is excluded).
    """
    matches = []
    for key, direct_component in INSTALLATION_PATHS.items():
        processed_key = make_lookup_key(key)
        result = find_partial_match(processed_key)
        if result is None:
            continue
        hint, regex, partial_component = result
        if components_are_equivalent(direct_component, partial_component):
            matches.append(
                {
                    'key': key,
                    'hint': hint,
                    'regex': regex.pattern,
                    'direct_component': direct_component,
                    'partial_component': partial_component,
                },
            )
    return matches


# %%
def display_matches(matches: list[dict]) -> None:
    """Print a human-readable summary of all redundant entries to the console."""
    total_keys = len(INSTALLATION_PATHS)
    logger.info('=' * 80)
    logger.info(f'Checked {total_keys} entries in INSTALLATION_PATHS')
    logger.info(f'Found {len(matches)} redundant entries already covered by PARTIAL_INSTALLATION_PATHS')
    logger.info('=' * 80)

    for i, match in enumerate(matches, 1):
        key_display = match['key'][:80] + ('...' if len(match['key']) > 80 else '')
        logger.info(f'\n[{i}/{len(matches)}]')
        logger.info(f'  Path:      {key_display}')
        logger.info(f'  Hint:      "{match["hint"]}"')
        logger.info(f'  Regex:     {match["regex"]}')
        logger.info(f'  Component: {match["direct_component"]}')

    logger.info('')


# %%
def find_key_line_ranges(source: str, keys_to_remove: set[str]) -> list[tuple[int, int]]:
    """Parse installation_paths.py and return 1-based (start_lineno, end_lineno) for each key to remove."""
    tree = ast.parse(source)
    ranges = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not (len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)):
            continue
        if node.targets[0].id != 'INSTALLATION_PATHS':
            continue

        dict_node = node.value
        if not isinstance(dict_node, ast.Dict):
            break

        for key_node, value_node in zip(dict_node.keys, dict_node.values, strict=True):
            if not isinstance(key_node, ast.Constant):
                continue
            if key_node.value not in keys_to_remove:
                continue
            ranges.append((key_node.lineno, value_node.end_lineno))

        break

    return ranges


def remove_keys_from_file(keys_to_remove: set[str]) -> int:
    """Remove all matched keys from installation_paths.py in-place. Returns the number of entries removed."""
    source = INSTALLATION_PATHS_FILE.read_text(encoding='utf-8')
    ranges = find_key_line_ranges(source, keys_to_remove)

    if not ranges:
        logger.info('No line ranges found — nothing removed.')
        return 0

    lines = source.splitlines(keepends=True)

    # Process in reverse order so that earlier line numbers stay valid as we delete
    for start_lineno, end_lineno in sorted(ranges, reverse=True):
        del lines[start_lineno - 1 : end_lineno]

    INSTALLATION_PATHS_FILE.write_text(''.join(lines), encoding='utf-8')
    return len(ranges)


# %%
def main(dry_run: bool = True) -> None:
    matches = find_matches()
    display_matches(matches)

    if not matches:
        return

    if dry_run:
        logger.info('DRY RUN — no changes made to installation_paths.py.')
        logger.info('Set DRY_RUN = False in the last cell to enable deletion.')
        return

    logger.info(f'Deleting {len(matches)} redundant entries from installation_paths.py...')
    keys_to_remove = {m['key'] for m in matches}
    removed = remove_keys_from_file(keys_to_remove)
    logger.info(f'Done — removed {removed} entries from {INSTALLATION_PATHS_FILE}')


# %%
if __name__ == '__main__':
    # Set to False to enable auto-deletion of matched entries from installation_paths.py
    DRY_RUN = True

    main(dry_run=DRY_RUN)
