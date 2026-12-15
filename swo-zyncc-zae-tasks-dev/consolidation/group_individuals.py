# %% [markdown]
# # Prepare groups for manual consolidation
#
# This task consolidates individuals using the manual consolidation catalog.
# The individuals are only grouped, not actually consolidated, selecting
# which groups to consolidate can be done via the individuals consolidation interface.

# %%
from consolidation import consolidation
from consolidation.catalogs import individuals

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['grouped_individuals']


# %%
def process_consolidation_section(section):
    """Process a section of a consolidation catalog.

    Currently only supports the group by similarity method since other methods of
    consolidation are handled by the consolidation task.

    """
    groups_to_consolidate = []

    if 'model_class' in section and ('group_by_similar_fields' in section or 'group_by_similar_related' in section):
        identified_groups = consolidation.determine_similar_groups(
            model_class=section['model_class'],
            filters=section.get('filters', {}),
            min_similar_fields=section.get('min_similar_fields', 2),
            group_by_similar_fields=section.get('group_by_similar_fields', {}),
            group_by_similar_related=section.get('group_by_similar_related', {}),
        )
        groups_to_consolidate.extend(identified_groups)

    for subsection in section.get('subsections', []):
        groups_to_consolidate.extend(process_consolidation_section(subsection))

    return groups_to_consolidate


# %%
def reduce_groups(groups_to_consolidate):
    groups_to_consolidate = [
        {consolidation.HashableDict(**document) for document in group}
        for group in groups_to_consolidate
        if len(group) > 1
    ]
    return consolidation.combine_groups_with_overlap(groups_to_consolidate)


# %%
def run(*args):
    groups_to_consolidate = []
    for section in individuals.MANUAL_CONSOLIDATIONS:
        groups_to_consolidate.extend(process_consolidation_section(section))

    return {'grouped_individuals': groups_to_consolidate}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
