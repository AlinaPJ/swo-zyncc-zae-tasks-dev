# %%
import logging
import re

from transformations.base_validators import make_lookup_key
from transformations.lookup_tables.fmw.partial_installation_paths import PARTIAL_INSTALLATION_PATHS

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


# %%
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


# %%
def extract_path(entry: str) -> str:
    """Extract the path from a validation error message, or return the entry as-is.

    Handles all variants produced by base_validators.py, e.g.:
      "Value '/opt/.../weblogic.jar' is not found in the 'INSTALLATION_PATHS' lookup table"
      "Value '/opt/.../weblogic.jar' is not found in the 'INSTALLATION_PATHS' lookup table
       and 'PARTIAL_INSTALLATION_PATHS' regex lookup table"
    Falls back to the raw string when the pattern does not match (plain path input).
    """
    match = re.search(r"Value '(.+?)' is not found", entry)
    if match:
        return match.group(1)
    return entry.strip()


# %%
def check_paths(paths: list[str]) -> list[dict]:
    """Run each entry through the PARTIAL_INSTALLATION_PATHS two-tier lookup.

    Accepts raw path strings or full validation error messages interchangeably.
    Returns a list of result dicts with match details or a no-match marker.
    """
    results = []
    for raw_input in paths:
        path = extract_path(raw_input)
        processed_key = make_lookup_key(path)
        result = find_partial_match(processed_key)
        if result is not None:
            hint, regex, component = result
            results.append(
                {
                    'raw_input': raw_input,
                    'path': path,
                    'processed_key': processed_key,
                    'matched': True,
                    'hint': hint,
                    'regex_pattern': regex.pattern,
                    'component': component,
                },
            )
        else:
            results.append(
                {
                    'raw_input': raw_input,
                    'path': path,
                    'processed_key': processed_key,
                    'matched': False,
                },
            )
    return results


# %%
def display_results(results: list[dict]) -> None:
    """Print a human-readable summary of all results to the console."""
    total = len(results)
    matched = sum(1 for r in results if r['matched'])
    unmatched = total - matched

    logger.info('=' * 80)
    logger.info(f'Checked {total} path(s) against PARTIAL_INSTALLATION_PATHS')
    logger.info(f'  Matched:   {matched}')
    logger.info(f'  Unmatched: {unmatched}')
    logger.info('=' * 80)

    for i, result in enumerate(results, 1):
        path_display = result['path'][:80] + ('...' if len(result['path']) > 80 else '')
        logger.info(f'\n[{i}/{total}]')
        logger.info(f'  Path:      {path_display}')
        if result['matched']:
            logger.info(f'  Hint:      "{result["hint"]}"')
            logger.info(f'  Regex:     {result["regex_pattern"]}')
            logger.info(f'  Component: {result["component"]}')
        else:
            logger.info('  Result:    NO MATCH in PARTIAL_INSTALLATION_PATHS')

    logger.info('')


# %%
def main(paths: list[str]) -> None:
    results = check_paths(paths)
    display_results(results)


# %%
# Fill in paths or paste validation error messages here.
# Both formats are accepted:
#   - Raw path:       "/opt/domains/myapp/weblogic.jar"
#   - Error message:  "Value '/opt/domains/myapp/weblogic.jar' is not found in the 'INSTALLATION_PATHS' lookup table"
PATHS = [
    # "/your/path/here",
]

if __name__ == '__main__':
    main(PATHS)
