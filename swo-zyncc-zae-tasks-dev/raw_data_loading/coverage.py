# %%
"""Evidence file coverage.

This determines the number of lines (and fractions) that were matched
during raw data loading for each evidence file.

"""

import logging

from collections import defaultdict

from raw_data_loading.exceptions import VersionConflictError

logger = logging.getLogger('zae')


def find_ranges(sections, ranges=None):
    """Recursively go through sections to determine all line ranges which were matched.

    For sections with matchers do not consider the line numbers of the section itself.

    """
    if ranges is None:
        ranges = set()

    for section in sections:
        if 'matchers' in section:
            find_ranges(section['matchers'], ranges)
        elif 'line_numbers' in section:
            ranges.update(list(range(section['line_numbers'][0], section['line_numbers'][1] + 1)))

    return ranges


def tally_sections(sections, tally=None):
    """Recursively count occurrence of different section statuses.

    For sections with matchers the section status is also counted.

    """
    if tally is None:
        tally = defaultdict(int)

    for section in sections:
        if 'status' not in section:
            tally['unreached'] += 1
        else:
            tally[section['status']] += 1

        if 'matchers' in section:
            tally_sections(section['matchers'], tally)

    return dict(tally)


def gather_versions(sections, versions=None):
    """Determine set of possible script versions based on successful sections."""
    if versions is None:
        versions = set()

    for section in sections:
        section_versions = section.get('versions', [])
        if section.get('status') == 'success' and section_versions:
            if versions:
                versions.intersection_update(section_versions)
                if not versions:
                    raise VersionConflictError('Conflicting versions for successful sections')
            else:
                # First found section_versions determine the initial versions set
                versions.update(section_versions)

        if 'matchers' in section:
            gather_versions(section['matchers'], versions)

    return versions


def determine_coverage(results, line_count):
    """Determine percentage of file covered by raw data loading.

    Only applicable for files loaded as txt, using regexes.
    Also determine possible script versions based on successful sections.

    """
    lines = find_ranges(results)

    try:
        versions = list(gather_versions(results))
    except VersionConflictError as error:
        logger.error('Version conflict encountered')
        versions = error.code

    return {
        'hits': len(lines),
        '%': f'{100.0 * len(lines) / line_count:.1f}' if line_count else 'N/A',
        'status_counts': tally_sections(results),
        'versions': versions,
    }
