# %%
from collections.abc import Iterable, Iterator
from typing import Any

import numpy

from rapidfuzz.distance import DamerauLevenshtein
from rapidfuzz.process import cdist
from zae_data_models import infrastructure, relations, transformations_model_list
from zae_data_models.base_models import ConsolidatedMixin, ProvenRecord, RawDataRecord, Record, Relation

from taskrunner.consts import settings
from taskrunner.graphdb import IgnoredMode, aql, db, model_graph
from taskrunner.task_utils.utils import LazyRegex

from identification.utils import COMPATIBLE_TYPES, get_machine_types, get_machine_types_bulk
from raw_data_loading.deduplication.relations import update_relations
from shared import consolidated_paths as paths


def combine_groups_with_overlap(groups: list[set[Any]]) -> list[set[Any]]:
    """Combine groups which have overlap, i.e. identical elements.

    Provide the groups as a list of sets.
    Combine each group with all others with which they have any overlap.
    Each final group should be disjointed from all other groups.

    """
    mapping = list(range(len(groups)))
    elements = {}

    for _group_index, group in enumerate(groups):
        # Do not overwrite loop variable
        group_index = _group_index

        for element in group:
            if element not in elements:
                # First encounter of a value, tag it with a pointer to this group's index
                elements[element] = group_index
                continue
            else:
                # Find in which group the already encountered element with same value ended up
                destination = elements[element]

                # Follow the mapping until we find the group which was not moved
                while mapping[destination] != destination:
                    destination = mapping[destination]

                if destination == group_index:
                    # Already at the correct index
                    continue
                elif group_index < destination:
                    # Make the first group the destination
                    destination, group_index = group_index, destination

                # Combine group with destination and remove group
                groups[destination].update(groups[group_index])
                groups[group_index] = set()

                # Update mapping to reflect the move
                mapping[group_index] = destination
                group_index = destination

    groups = [group for group in groups if group]
    return groups


def consolidated_model(model_class: type[ProvenRecord]) -> None:
    query = aql.consolidated_model(model_class)
    db.run_aql(query)


def consolidated_relations(
    relation_models: list[type[Relation]],
    consolidated_models: list[type[ProvenRecord]],
) -> None:
    query = aql.consolidated_relations(relation_models, consolidated_models)
    db.run_aql(query)


def create_consolidated() -> None:
    """This performs the initial consolidation.

    This involves creating a consolidated duplicate of all objects for models which
    have a consolidated counterpart. The duplicates have a 'Consolidates' relation
    to the original object. And finally all relations to and from the original
    objects are duplicated to the newly created consolidated objects.

    """
    for model_class in transformations_model_list:
        consolidated_model(model_class)
    consolidated_relations(relations.model_list, transformations_model_list)


def consolidate_origin_destination(
    model_class: type[ConsolidatedMixin],
    origin_source: type[RawDataRecord] | list[type[RawDataRecord]],
    destination_source: type[RawDataRecord],
    origin_filters: dict[str, int] | None = None,
    destination_filters: dict[str, int] | None = None,
    only_pairs: bool = False,
    nonconflicting_fields: list[str] | None = None,
    nonconflicting_related_fields: dict[str, list[str]] | None = None,
    allow_conflicting_machine_types: bool = False,
    ignored_mode: IgnoredMode = IgnoredMode.EXCLUDE_IGNORED,
) -> tuple[int, int, list[str]]:
    """Perform consolidation on a ghost model from a specific source.

    Provide the origin_source and destination_source raw data models which prove
    the objects which should be consolidated, the sources will be required to be from the
    same EvidenceSet (_evidence_set_id) and have the same _reference_key.

    Return the number of consolidated groups and number of removed objects.

    """
    origin_filters = origin_filters or {}
    destination_filters = destination_filters or {}
    nonconflicting_fields = nonconflicting_fields or []
    nonconflicting_related_fields = nonconflicting_related_fields or {}

    for path in [
        *origin_filters,
        *destination_filters,
        *nonconflicting_fields,
        *[
            paths.compose_field(path, field)
            for path, fields in nonconflicting_related_fields.items()
            for field in fields
        ],
    ]:
        model_graph.verify_paths(model_class, path)

    query = aql.consolidate_origin_destination(
        model_class,
        origin_source,
        destination_source,
        origin_filters,
        destination_filters,
        only_pairs,
        ignored_mode=ignored_mode,
    )
    groups_to_consolidate = db.run_aql(query)

    return consolidate_groups(
        model_class,
        groups_to_consolidate,
        nonconflicting_fields,
        nonconflicting_related_fields,
        allow_conflicting_machine_types=allow_conflicting_machine_types,
    )


def consolidate_path_to_destination(
    model_class: type[ConsolidatedMixin],
    path_to_destination: str,
    origin_filters: dict[str, str | int] | None = None,
    destination_filters: dict[str, str | int | bool] | None = None,
    only_pairs: bool = False,
    nonconflicting_fields: list[str] | None = None,
    nonconflicting_related_fields: dict[str, list[str]] | None = None,
    allow_conflicting_machine_types: bool = False,
    ignored_mode: IgnoredMode = IgnoredMode.EXCLUDE_IGNORED,
) -> tuple[int, int, list[str]]:
    """Perform consolidation on a ghost model from a specific source.

    Provide a path_to_destination from the origin object to the destination model, for example:

        relations.Proves from vmw_pcli.Virtualmachine
        relations.Contains from vmw_pcli.Vmhost
        relations.Proves to infrastructure.ConsolidatedVirtualConfiguration

    Return the number of consolidated groups and number of removed objects.

    """
    origin_filters = origin_filters or {}
    destination_filters = destination_filters or {}
    nonconflicting_fields = nonconflicting_fields or []
    nonconflicting_related_fields = nonconflicting_related_fields or {}

    model_graph.verify_paths(model_class, path_to_destination, allow_field=False)
    for path in [
        *origin_filters,
        *destination_filters,
        *nonconflicting_fields,
        *[
            paths.compose_field(path, field)
            for path, fields in nonconflicting_related_fields.items()
            for field in fields
        ],
    ]:
        model_graph.verify_paths(model_class, path)

    query = aql.consolidate_path_to_destination(
        model_class,
        path_to_destination,
        origin_filters,
        destination_filters,
        only_pairs,
        ignored_mode=ignored_mode,
    )
    groups_to_consolidate = db.run_aql(query)

    return consolidate_groups(
        model_class,
        groups_to_consolidate,
        nonconflicting_fields,
        nonconflicting_related_fields,
        allow_conflicting_machine_types=allow_conflicting_machine_types,
    )


def field_is_similar(
    models: list[dict[str, Any]],
    other_models: list[dict[str, Any]],
    field: str,
    similarity_threshold: float,
) -> numpy.ndarray:
    """Determine if models are similar given a similarity threshold.

    This function assumes other_models is a longer list than models. This is usually true since
    models is either a single model or models related to a single model and other_models are many
    other models which which it will be compared. This assumption is relevant for cdist since it
    can parallelize based on its first argument.

    Returns:
        Array with shape(len(other_models), len(models)) and elements are integers where
        the value of each indicates if the field on the models is similar (1) or not (0).

    """
    use_workers = settings.zae_cpus if len(other_models) > 10 else 1
    # Order of arguments to cdist is important, the first argument (outer loop) is parallelized
    return (
        cdist(
            [other_model[field] if other_model.get(field) else None for other_model in other_models],
            [model[field] if model.get(field) else None for model in models],
            scorer=DamerauLevenshtein.normalized_similarity,
            score_cutoff=similarity_threshold,
            workers=use_workers,
        )
        .astype(bool)
        .astype(int)
    )


def update_groups(
    model: dict[str, Any],
    other_model: dict[str, Any],
    similar: bool,
    groups: dict[int, list[dict[str, Any]]],
    model_to_group_mapping: dict[str, int],
    group_index: int,
) -> None:
    """Update groups and model to group mapping.

    If the given models are similar; combine their groups and update the necessary references.

    """
    if not similar:
        return None

    other_group_index = model_to_group_mapping[other_model['_id']]
    if group_index == other_group_index:
        # Some models may have been grouped in previous loop
        return None

    group = groups.setdefault(group_index, [model])
    other_group = groups.pop(other_group_index, [other_model])
    group.extend(other_group)
    for moved_models in other_group:
        model_to_group_mapping[moved_models['_id']] = group_index


def determine_similar_groups(
    model_class: type[ConsolidatedMixin],
    filters: dict[str, Any],
    min_similar_fields: int,
    group_by_similar_fields: dict[str, float],
    group_by_similar_related: dict[str, Any],
    nonconflicting_fields: list[str] | None = None,
    nonconflicting_related_fields: dict[str, list[str]] | None = None,
) -> list[list[dict[str, Any]]]:
    """Determine grouping of models based on similarity of their fields or fields on related models.

    Returns:
        Groups of similar models.

    """
    nonconflicting_fields = nonconflicting_fields or []
    nonconflicting_related_fields = nonconflicting_related_fields or {}

    group_by_similar_related_fields = [
        (path, field) for path, filters in group_by_similar_related.items() for field in filters['_fields']
    ]
    for path in [
        *filters,
        *group_by_similar_fields,
        *[paths.compose_field(path, field) for path, field in group_by_similar_related_fields],
        *nonconflicting_fields,
        *[
            paths.compose_field(path, field)
            for path, fields in nonconflicting_related_fields.items()
            for field in fields
        ],
    ]:
        model_graph.verify_paths(model_class, path)

    # get models along with relevant related models as dicts
    models = db._filter(
        model_class=model_class,
        select_related=sorted({path for path in group_by_similar_related}),
        **filters,
    )

    model_to_group_mapping = {model['_id']: i for i, model in enumerate(models)}
    groups = {}

    if group_by_similar_fields:
        for i, model in enumerate(models, 1):
            group_index = model_to_group_mapping[model['_id']]

            # All models after the current model which are not yet in the same group
            other_models = [
                other_model for other_model in models[i:] if group_index != model_to_group_mapping[other_model['_id']]
            ]

            similar_models = (
                sum(
                    field_is_similar([model], other_models, field, similarity_threshold)
                    for field, similarity_threshold in group_by_similar_fields.items()
                )
                >= min_similar_fields
            )

            for other_model, similar in zip(other_models, similar_models, strict=True):
                update_groups(model, other_model, similar, groups, model_to_group_mapping, group_index)

    if group_by_similar_related:
        for path, filters in group_by_similar_related.items():
            for i, model in enumerate(models, 1):
                group_index = model_to_group_mapping[model['_id']]

                # All models after the current model which are not yet in the same group
                other_models = [
                    other_model
                    for other_model in models[i:]
                    if group_index != model_to_group_mapping[other_model['_id']]
                ]

                # All related models to compare to
                related_other_models = [
                    related_other_model
                    for other_model in other_models
                    for related_other_model in other_model['_related'][path]
                ]

                similar_models = (
                    sum(
                        field_is_similar(model['_related'][path], related_other_models, field, similarity_threshold)
                        for field, similarity_threshold in filters['_fields'].items()
                    )
                    >= min_similar_fields
                )

                # All other models with matching indexes to related_other_models
                other_models_per_related = (
                    other_model for other_model in other_models for _ in other_model['_related'][path]
                )

                for other_model, similar in zip(other_models_per_related, similar_models.any(axis=1), strict=True):
                    update_groups(model, other_model, similar, groups, model_to_group_mapping, group_index)

    return list(groups.values())


def consolidate_similar(
    model_class: type[ConsolidatedMixin],
    filters: dict[str, Any],
    min_similar_fields: int,
    group_by_similar_fields: dict[str, float],
    group_by_similar_related: dict[str, Any],
    nonconflicting_fields: list[str] | None = None,
    nonconflicting_related_fields: dict[str, list[str]] | None = None,
    allow_conflicting_machine_types: bool = False,
) -> tuple[int, int, list[str]]:
    """Perform consolidation on models based on similarity of their fields or fields on related models.

    Return the number of consolidated groups and number of removed objects.

    """
    groups_to_consolidate = determine_similar_groups(
        model_class,
        filters,
        min_similar_fields,
        group_by_similar_fields,
        group_by_similar_related,
        nonconflicting_fields,
        nonconflicting_related_fields,
    )

    return consolidate_groups(
        model_class,
        groups_to_consolidate,
        nonconflicting_fields,
        nonconflicting_related_fields,
        allow_conflicting_machine_types=allow_conflicting_machine_types,
    )


def consolidate_group_by(
    model_class: type[ConsolidatedMixin],
    filters: dict[str, Any],
    group_by_fields: list[str],
    group_by_related: dict[str, Any],
    group_by_evidence_set: bool,
    group_by_collection_id: bool = False,
    only_pairs: bool = False,
    nonconflicting_fields: list[str] | None = None,
    nonconflicting_related_fields: dict[str, list[str]] | None = None,
    group_by_compatible_version: bool = False,
    allow_conflicting_machine_types: bool = False,
    ignored_mode: IgnoredMode = IgnoredMode.EXCLUDE_IGNORED,
) -> tuple[int, int, list[str]]:
    """Perform consolidation on a specific model.

    The set of objects to consider can be limited by using filters.
    For all matching objects the group_by_* rules dictate how they
    are grouped and consolidated.
    The only_pairs argument controls if groups must consist of exactly two objects.

    Return the number of consolidated groups and number of removed objects.

    """
    nonconflicting_fields = nonconflicting_fields or []
    nonconflicting_related_fields = nonconflicting_related_fields or {}

    group_by_related_filters = group_by_related
    group_by_related_fields = get_group_by_related_fields(group_by_related)

    for path in [
        *filters,
        *group_by_fields,
        *[paths.compose_field(path, field) for path, field in group_by_related_fields],
        *nonconflicting_fields,
        *[
            paths.compose_field(path, field)
            for path, fields in nonconflicting_related_fields.items()
            for field in fields
        ],
    ]:
        model_graph.verify_paths(model_class, path)

    query = aql.consolidate_group_by(
        model_class,
        filters,
        group_by_fields,
        group_by_related_filters,
        group_by_related_fields,
        group_by_evidence_set,
        group_by_collection_id,
        only_pairs,
        ignored_mode=ignored_mode,
    )
    groups_to_consolidate = db.run_aql(query)

    number_of_groups, removed_objects, consolidation_groups = consolidate_groups(
        model_class,
        groups_to_consolidate,
        nonconflicting_fields,
        nonconflicting_related_fields,
        group_by_compatible_version=False,
        allow_conflicting_machine_types=allow_conflicting_machine_types,
    )

    if group_by_compatible_version:
        version_compatible_query = aql.consolidate_group_by(
            model_class,
            filters,
            [field for field in group_by_fields if field != 'version'],
            group_by_related_filters,
            group_by_related_fields,
            group_by_evidence_set,
            group_by_collection_id,
            only_pairs,
            ignored_mode=ignored_mode,
        )
        version_compatible_groups_to_consolidate = db.run_aql(version_compatible_query)

        vc_number_of_groups, vc_removed_objects, vc_consolidation_groups = consolidate_groups(
            model_class,
            version_compatible_groups_to_consolidate,
            nonconflicting_fields,
            nonconflicting_related_fields,
            group_by_compatible_version,
            allow_conflicting_machine_types=allow_conflicting_machine_types,
        )

        return (
            number_of_groups + vc_number_of_groups,
            removed_objects + vc_removed_objects,
            consolidation_groups + vc_consolidation_groups,
        )

    return (
        number_of_groups,
        removed_objects,
        consolidation_groups,
    )


def get_group_by_related_fields(
    group_by_related: dict[str, Any] | None,
    prefix: str = '',
) -> Iterator[tuple[str, str]]:
    """Extract list of tuples of full paths and fields which are grouped on."""
    if group_by_related is None:
        return []

    result = []
    for path, filters in group_by_related.items():
        if isinstance(filters, dict):
            result.extend(
                (f'{prefix}__{path}', field) if prefix else (path, field) for field in filters.pop('_fields', [])
            )

            result.extend(get_group_by_related_fields(filters, prefix=path))

    return result


def is_nonconflicting_fields_group(
    group: list[ConsolidatedMixin],
    nonconflicting_fields: list[str],
) -> bool:
    """Checks to see if the provided group has any conflicts in the chosen fields that should prevent consolidation.

    Each group is checked to see:
    - if for any of the non-conflicting fields any of the objects in the group has an existing unresolved conflict
    - if there are multiple unique values (ignoring None) for any non-conflicting field among the objects in the group
    If either is found, that group should not be consolidated, in which case this function returns False.

    Args:
        group: the group of records to check, for potential consolidation
        nonconflicting_fields: a list of field names to check for conflicts that should prevent consolidation

    Returns:
        bool: True if group is non-conflicting, and can be consolidated; False otherwise.

    """
    return not any(
        any(field in obj._conflicts and getattr(obj, field) is None for obj in group)
        or len({getattr(obj, field) for obj in group}.difference({None})) > 1
        for field in nonconflicting_fields
    )


def is_nonconflicting_related_fields_group(
    group: list[ConsolidatedMixin],
    nonconflicting_related_fields: dict[str, list[str]],
    related_per_path: dict[str, dict[str, list[Record]]] | None = None,
) -> bool:
    """Checks if provided group has any conflicts in chosen fields on related objects that should prevent consolidation.

    The records in the group are checked to see:
    - if any of the chosen non-conflicting fields for related objects have an existing unresolved conflict on
    any of the objects
    - if the value of any of the non-conflicting fields of related objects are different for that field across
    the related objects
    In these cases, we don't want to consolidate.

    Args:
        group: the group of records to check, for potential consolidation
        nonconflicting_related_fields: a dictionary of related object path (key) and their field names (values)
            to check for conflicts that should prevent consolidation
        related_per_path: optionally the related objects per path and model `_id`, as fetched by
            `get_related_per_path`, so they do not have to be queried per model

    Returns:
        bool: True if group is non-conflicting, and can be consolidated; False otherwise.

    """
    for related_model_path, nonconflicting_related_model_fields in nonconflicting_related_fields.items():
        field_values = {field: set() for field in nonconflicting_related_model_fields}
        for model in group:
            if related_per_path is None:
                related_models = db.get_related(model, related_model_path)
            else:
                related_models = related_per_path[related_model_path].get(model._id, [])
            for field in nonconflicting_related_model_fields:
                for related_model in related_models:
                    if (
                        hasattr(related_model, '_conflicts')
                        and field in related_model._conflicts
                        and getattr(related_model, field) is None
                    ):
                        return False
                    field_values[field].add(getattr(related_model, field))

                if len(field_values[field].difference({None})) > 1:
                    return False

    return True


RELATED_BATCH_SIZE = 5000


def get_related_per_path(models: list[Record], related_paths: Iterable[str]) -> dict[str, dict[str, list[Record]]]:
    """Fetch the objects related to all models for each path, in batches instead of one query per model."""
    related_per_path = {}
    for path in related_paths:
        related_per_path[path] = {}
        for start in range(0, len(models), RELATED_BATCH_SIZE):
            related_per_path[path].update(db.get_related_bulk(models[start : start + RELATED_BATCH_SIZE], path))
    return related_per_path


def version_specificity(model: Record) -> int:
    if model.version:
        return model.version.count('.')

    return 0


def version_is_compatible(model1: Record, model2: Record) -> bool:
    version1 = model1.version
    version2 = model2.version

    if version1 == version2:
        return True
    elif not version1 or not version2:
        # No version is only compatible with no version
        return False

    return version1.startswith(f'{version2}.') or version2.startswith(f'{version1}.')


dotted_version_regex = LazyRegex(r'(\d+\.)+\d+\Z')


def create_version_compatible_subgroups(group: list[ConsolidatedMixin]) -> list[list[ConsolidatedMixin]]:
    """Splits group into subgroups in which all models have compatible versions.

    Returns list of subgroups in which all models are version compatible with each other.
    Groups which contain conflicting versions are not returned.

    For ex. group with versions
        [1.3, 1.3.0, 1.4, 1.4.1]
    returns the following groups:
        [[1.3, 1.3.0], [1.4, 1.4.0]]

    But group with versions
        [1.3, 1.3.0, 1.4, 1.4.1, 1.4.2]

    Returns:
        [[1.3, 1.3.0]]
    as there are conflicting versions in the 1.4... subgroup.

    Models with versions that don't use dotted notation are ignored.

    """
    sorted_group = sorted(group, key=version_specificity, reverse=True)

    subgroups = []
    overlapping_subgroups = set()
    for subgroup_index in range(len(sorted_group)):
        # Each iteration at least one model is removed from sorted_group.
        # If more models are removed in a single round, the loop can end earlier.
        if not sorted_group:
            break

        subgroups.append([])
        subgroup = subgroups[subgroup_index]

        for i, current_model in reversed(list(enumerate(sorted_group))):
            # ignore versions that don't use dotted notation
            if not dotted_version_regex.match(current_model.version):
                del sorted_group[i]
                continue

            # add first model to the group
            if not len(subgroup):
                subgroup.append(current_model)
                del sorted_group[i]
                continue

            # check if model belongs to group by checking if its compatible with the first model in the group
            first_compatible = version_is_compatible(subgroup[0], current_model)
            if first_compatible:
                # add model to subgroup
                subgroup.append(current_model)
                del sorted_group[i]
            else:
                # do nothing with model and move on to next model
                continue

            # check if theres overlap by comparing to last model in subgroup (after current model has been added)
            last_compatible = version_is_compatible(subgroup[-2], current_model)
            if not last_compatible:
                # there is overlap, mark group for deletion
                overlapping_subgroups.add(subgroup_index)

    # remove subgroups with overlaps
    subgroups = [
        subgroup for index, subgroup in enumerate(subgroups) if index not in overlapping_subgroups and len(subgroup) > 1
    ]

    return subgroups


class HashableDict(dict):
    def __hash__(self) -> int:
        return hash(self['_id'])


def all_compatible_machine_types(
    models: list[ConsolidatedMixin],
    machine_types_per_model: dict[str, list[str]] | None = None,
) -> bool:
    """Check if all models of type AbstractMachine have compatible MachineTypes.

    In the case of models that are not of type infrastructure.AbstractMachine, return False.
    This function assumes that the models parameter is a list of models of the same type.
    Optionally provide the machine types per model `_id`, as fetched by `get_machine_types_bulk`,
    so they do not have to be queried per model.

    Returns False if all models have compatible MachineTypes, True otherwise.

    """
    if not isinstance(models[0], infrastructure.ConsolidatedAbstractMachine):
        return True

    machine_types = {
        machine_type
        for model in models
        for machine_type in (
            get_machine_types(model) if machine_types_per_model is None else machine_types_per_model[model._id]
        )
    }
    return COMPATIBLE_TYPES.machine_types_are_compatible(machine_types)


def consolidate_groups(
    model_class: type[ConsolidatedMixin],
    groups_to_consolidate: list[list[dict[str, Any]]],
    nonconflicting_fields: list[str] | None = None,
    nonconflicting_related_fields: dict[str, list[str]] | None = None,
    group_by_compatible_version: bool = False,
    allow_conflicting_machine_types: bool = False,
) -> tuple[int, int, list[str]]:
    """Given a list of grouped objects consolidate the objects in each group.

    First combine any of the groups which overlap.
    Determine if there are conflicts in a group which are not allowed, if so ignore the group.
    Combine the objects in the group into one consolidated object and update it in the database.
    Remove the objects which have been consolidated into another object.

    """
    groups_to_consolidate = [
        {HashableDict(**document) for document in group} for group in groups_to_consolidate if len(group) > 1
    ]

    if not groups_to_consolidate:
        return 0, 0, []

    groups_to_consolidate = combine_groups_with_overlap(groups_to_consolidate)
    mappings = []
    models_to_update = []
    groups_for_consolidation_log = []

    model_groups = [[model_class(**document) for document in group] for group in groups_to_consolidate]
    del groups_to_consolidate
    if nonconflicting_fields is not None:
        # Only consolidate groups that have no conflicts on the chosen fields, checked first since it is cheap
        model_groups = [
            model_group
            for model_group in model_groups
            if is_nonconflicting_fields_group(model_group, nonconflicting_fields)
        ]
    all_models = [model for model_group in model_groups for model in model_group]

    # Fetch what the checks need for all groups at once, instead of querying for each model in each group
    machine_types_per_model = None
    if not allow_conflicting_machine_types and issubclass(model_class, infrastructure.ConsolidatedAbstractMachine):
        machine_types_per_model = get_machine_types_bulk(all_models)

    related_per_path = None
    if nonconflicting_related_fields:
        related_per_path = get_related_per_path(all_models, nonconflicting_related_fields)

    for model_group in model_groups:
        if not allow_conflicting_machine_types and not all_compatible_machine_types(
            model_group,
            machine_types_per_model,
        ):
            # Only consolidate groups that contain compatible MachineTypes
            continue

        if nonconflicting_related_fields is not None and not is_nonconflicting_related_fields_group(
            model_group,
            nonconflicting_related_fields,
            related_per_path,
        ):
            # Only consolidate groups that have no conflicts in the related objects fields.
            continue

        if group_by_compatible_version:
            for model_subgroup in create_version_compatible_subgroups(model_group):
                consolidation_result = model_subgroup[0]._consolidate(*model_subgroup[1:])
                models_to_update.append(consolidation_result.dict())
                mappings.append([model_subgroup[0]._id, [obj._id for obj in model_subgroup[1:]]])
        else:
            consolidation_result = model_group[0]._consolidate(*model_group[1:])
            models_to_update.append(consolidation_result.dict())
            mappings.append([model_group[0]._id, [obj._id for obj in model_group[1:]]])

        # Just store the `_id`s, and reference the unconsolidated model since that's the only one that will exist anymore
        groups_for_consolidation_log.append([model._id.removeprefix('consolidated_') for model in model_group])

    db.bulk_update(models_to_update)
    relevant_relations = model_graph.get_model_info(model_class).get_unique_relations()
    update_relations(mappings, **relevant_relations)

    removed_objects = remove_old(mappings)

    return len(mappings), removed_objects, groups_for_consolidation_log


def remove_old(mappings: list[list[str | list[str]]]) -> int:
    """Remove the old objects that are no longer relevant.

    Mappings is a list of lists, each list contains the id_to_keep and a list of ids_to_remove.
    Objects referenced by ids_to_remove are removed.

    Return the number of removed objects.

    """
    ids_to_remove = [id_to_remove for _, ids_to_remove in mappings for id_to_remove in ids_to_remove]

    db.bulk_delete(ids_to_remove)

    return len(ids_to_remove)
