import heapq

from operator import itemgetter

from zae_data_models import model_lookup
from zae_data_models.base_models import RawDataRecord, Record, Relation

from taskrunner.graphdb import IgnoredMode, ModelGraph, aql, db, model_graph

from raw_data_loading.deduplication.relations import update_relations


def perform_deduplication(
    model: type[RawDataRecord],
    model_graph: ModelGraph,
    ignored_mode: IgnoredMode = IgnoredMode.INCLUDE_ALL,
) -> dict[str, int]:
    """Deduplicate models which have the same data and are from the same evidence set.

    Also update relations to point to the object being preserved.

    """
    query = aql.deduplicate(model, ignored_mode)
    mappings = db.run_aql(query)

    relevant_relations = model_graph.get_model_info(model).get_unique_relations()
    update_relations(mappings, **relevant_relations)

    groups_deduplicated = len(mappings)
    removed_objects = sum(len(ids_to_remove) for _, ids_to_remove in mappings)

    return {
        'groups_deduplicated': groups_deduplicated,
        'removed_objects': removed_objects,
    }


def get_subset_field_combinations(field_combinations_list: list[list[str]]) -> list[set[str]]:
    field_combinations = [set(fields) for fields in field_combinations_list if fields]

    subset_field_combinations = [
        field_combination
        for field_combination in field_combinations
        if any(
            field_combination.issubset(combination) and field_combination != combination
            for combination in field_combinations
        )
    ]

    return sorted(subset_field_combinations, key=len, reverse=True)


def perform_deduplication_subset(
    model: type[RawDataRecord],
    model_graph: ModelGraph,
    ignored_mode: IgnoredMode = IgnoredMode.INCLUDE_ALL,
) -> dict[str, int]:
    """Deduplicate models which have a subset of equal data and are from the same evidence set.

    Also update relations to point to the object being preserved.

    """
    removed_objects = 0
    query = aql.get_field_combinations(model)
    field_combinations_list = db.run_aql(query)
    subset_field_combinations = get_subset_field_combinations(field_combinations_list)

    for required_fields in subset_field_combinations:
        query = aql.deduplicate_subset(model, required_fields, ignored_mode)
        mappings = db.run_aql(query)

        relevant_relations = model_graph.get_model_info(model).get_unique_relations()
        update_relations(mappings, **relevant_relations)

        removed_objects += len(mappings)

    return {
        'field_combinations': len(subset_field_combinations),
        'removed_objects': removed_objects,
    }


def perform_deduplication_relation(relation_model: type[Relation]) -> dict[str, int]:
    query = aql.deduplicate_relation(relation_model)
    counts_removed_ids = db.run_aql(query)

    return {
        'groups_deduplicated': len(counts_removed_ids),
        'removed_relations': sum(counts_removed_ids),
    }


def get_deduplicatable_model_counts(model_list: list[type[RawDataRecord]]) -> dict[type[RawDataRecord], int]:
    model_list = [model for model in model_list if model.__deduplicate__]
    return {model_lookup[model_table]: count for model_table, count in db.table_counts(model_list).items() if count}


def distribute_weights(elements_with_weight: list[tuple[str, int]], parts: int = 4) -> list[list[tuple[str, int]]]:
    """Attempt to distribute weight of elements evenly in parts.

    elements_with_weight is a list of two-item tuples where each tuple contains
    an element and its corresponding weight (a number).

    """
    grouped_elements = [[] for _ in range(parts)]
    weights_with_index = [(0, index) for index in range(parts)]

    heapq.heapify(weights_with_index)

    for element, weight in sorted(elements_with_weight, key=itemgetter(1), reverse=True):
        least_weight, index = heapq.heappop(weights_with_index)
        heapq.heappush(weights_with_index, (least_weight + weight, index))
        grouped_elements[index].append((element, weight))

    return grouped_elements


def get_related_models(model_list: list[type[RawDataRecord]]) -> dict[type[RawDataRecord], list[type[Record]]]:
    """Retrieve related models of each model in model_list.

    Returns:
        dict: where the key is a model and the value is a list of its related models.

    """
    model_with_related_models = {
        model: [
            related_model for _, related_model in model_graph.get_model_info(model).froms if related_model in model_list
        ]
        for model in model_list
    }

    return model_with_related_models
