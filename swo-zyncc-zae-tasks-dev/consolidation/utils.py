# %%
import logging
import math
import time

from taskrunner.graphdb import IgnoredMode
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from consolidation import consolidation, exceptions

logger = logging.getLogger('zae')


def process_consolidation(
    consolidations,
    allow_conflicting_machine_types=False,
    ignored_mode=IgnoredMode.EXCLUDE_IGNORED,
):
    """Process infrastructure data according to a consolidation catalog."""
    for section in consolidations:
        start = time.perf_counter()
        logger.debug(f'[{section["name"]}] Consolidation starting')

        section['counts'] = {
            'groups_consolidated': 0,
            'removed_objects': 0,
        }
        section['impact'] = Impact.SUCCESS

        allow_conflicting_machine_types_decision = section.get(
            'allow_conflicting_machine_types',
            allow_conflicting_machine_types,
        )

        if 'model_class' in section:
            try:
                try:
                    if 'origin_source' in section:
                        groups_consolidated, removed_objects, groups_for_consolidation_log = (
                            consolidation.consolidate_origin_destination(
                                model_class=section['model_class'],
                                origin_source=section['origin_source'],
                                destination_source=section['destination_source'],
                                origin_filters=section.get('origin_filters'),
                                destination_filters=section.get('destination_filters'),
                                only_pairs=section.get('only_pairs', False),
                                nonconflicting_fields=section.get('nonconflicting_fields', None),
                                nonconflicting_related_fields=section.get('nonconflicting_related_fields', None),
                                allow_conflicting_machine_types=allow_conflicting_machine_types_decision,
                                ignored_mode=ignored_mode,
                            )
                        )
                    elif 'path_to_destination' in section:
                        groups_consolidated, removed_objects, groups_for_consolidation_log = (
                            consolidation.consolidate_path_to_destination(
                                model_class=section['model_class'],
                                path_to_destination=section['path_to_destination'],
                                origin_filters=section.get('origin_filters'),
                                destination_filters=section.get('destination_filters'),
                                only_pairs=section.get('only_pairs', False),
                                nonconflicting_fields=section.get('nonconflicting_fields', None),
                                nonconflicting_related_fields=section.get('nonconflicting_related_fields', None),
                                allow_conflicting_machine_types=allow_conflicting_machine_types_decision,
                                ignored_mode=ignored_mode,
                            )
                        )
                    elif 'group_by_similar_fields' in section or 'group_by_similar_related' in section:
                        groups_consolidated, removed_objects, groups_for_consolidation_log = (
                            consolidation.consolidate_similar(
                                model_class=section['model_class'],
                                filters=section.get('filters', {}),
                                min_similar_fields=section.get('min_similar_fields', 2),
                                group_by_similar_fields=section.get('group_by_similar_fields', {}),
                                group_by_similar_related=section.get('group_by_similar_related', {}),
                                nonconflicting_fields=section.get('nonconflicting_fields', None),
                                nonconflicting_related_fields=section.get('nonconflicting_related_fields', None),
                                allow_conflicting_machine_types=allow_conflicting_machine_types_decision,
                            )
                        )
                    else:
                        # Use group-by consolidation method
                        groups_consolidated, removed_objects, groups_for_consolidation_log = (
                            consolidation.consolidate_group_by(
                                model_class=section['model_class'],
                                filters=section.get('filters', {}),
                                group_by_fields=section.get('group_by_fields', []),
                                group_by_related=section.get('group_by_related', {}),
                                group_by_evidence_set=section.get('group_by_evidence_set', False),
                                group_by_collection_id=section.get('group_by_collection_id', False),
                                only_pairs=section.get('only_pairs', False),
                                nonconflicting_fields=section.get('nonconflicting_fields', None),
                                nonconflicting_related_fields=section.get('nonconflicting_related_fields', None),
                                group_by_compatible_version=section.get('group_by_compatible_version', False),
                                allow_conflicting_machine_types=allow_conflicting_machine_types_decision,
                                ignored_mode=ignored_mode,
                            )
                        )
                except RuntimeError:
                    raise exceptions.ConsolidationError(f'Error during section {section["name"]}.')
                section['counts']['groups_consolidated'] = groups_consolidated
                section['counts']['removed_objects'] = removed_objects
                section['consolidated_groups'] = groups_for_consolidation_log
            except exceptions.ConsolidationError as consolidation_error:
                section['status'] = consolidation_error.code
                section['impact'] = consolidation_error.impact
                section['runtime'] = math.ceil(time.perf_counter() - start)
                continue

        subsections = section.get('subsections', [])
        if subsections:
            process_consolidation(subsections, allow_conflicting_machine_types_decision)
            if any(subsection['status'] != 'success' for subsection in subsections):
                section['status'] = exceptions.SubsectionsError.code
                section['impact'] = exceptions.SubsectionsError.impact
                section['runtime'] = math.ceil(time.perf_counter() - start)
                continue

        section['status'] = 'success'
        section['runtime'] = math.ceil(time.perf_counter() - start)

    return consolidations


def determine_failure_count(results):
    """Count number of unsuccessful sections at deepest levels."""
    for result in results:
        if 'subsections' in result:
            yield sum(determine_failure_count(result['subsections']))
        elif result['status'] != 'success':
            yield 1


def report_failure(results):
    failure_count = sum(determine_failure_count(results))

    if failure_count:
        try:
            failure_impact = max(section['impact'] for section in results)
        except ValueError as error:
            raise RuntimeError('Impact was not found, even though the errors exist.') from error

        if failure_impact is Impact.SUCCESS:
            raise ValueError('Impact of the error is "success", even though the errors exist.')
        report_result(
            count=failure_count,
            status=failure_impact,
            message=f'{failure_count} section(s) with errors/messages',
        )
