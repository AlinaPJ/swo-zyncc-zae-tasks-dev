from zae_data_models.base_models import Relation

from taskrunner.graphdb import aql, db


def update_relations(
    mappings: list[list[str | list[str]]],
    froms: set[type[Relation]],
    tos: set[type[Relation]],
) -> None:
    """Update relations related to objects which have been consolidated.

    The consolidation queries return a mapping of the object id to keep and the object ids that
    are to be removed, which are replaced by the one to keep.

    """
    if not mappings:
        return

    if hasattr(aql, 'update_relations_froms_bulk'):
        # Repoint the relations of all mappings at once, instead of two queries per mapping
        db.run_aql(aql.update_relations_froms_bulk(mappings, froms))
        db.run_aql(aql.update_relations_tos_bulk(mappings, tos))
        return

    for id_to_keep, ids_to_remove in mappings:
        query = aql.update_relations_froms(id_to_keep, ids_to_remove, froms)
        db.run_aql(query)

        query = aql.update_relations_tos(id_to_keep, ids_to_remove, tos)
        db.run_aql(query)
