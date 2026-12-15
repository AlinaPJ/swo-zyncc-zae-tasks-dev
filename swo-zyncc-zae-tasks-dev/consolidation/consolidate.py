# %% [markdown]
# # Consolidate infrastructure
#
# This task consolidates infrastructure using filters and grouping rules,
# thereby combining objects which refer to the same thing.

# %%
import copy

from consolidation.catalogs import abstract_machine, base, cardinality, individuals, relatives
from consolidation.utils import process_consolidation, report_failure

# %%
INPUT = ['unbusted_ghosts']
OUTPUT = ['consolidation_metadata']


# %%
def consolidate():
    catalog = copy.deepcopy(
        [
            *cardinality.get_catalog('first'),
            *cardinality.get_catalog('second'),
            *relatives.CONSOLIDATIONS,
            *cardinality.get_catalog('third'),
            *cardinality.get_catalog('fourth'),
            *abstract_machine.CONSOLIDATIONS,
            *cardinality.get_catalog('fifth'),
            *cardinality.get_catalog('sixth'),
            *base.CONSOLIDATIONS,
            *individuals.CONSOLIDATIONS,
            *cardinality.get_catalog('seventh'),
            *cardinality.get_catalog('eighth'),
        ],
    )

    results = process_consolidation(catalog)

    return results


# %%
def run(*args):
    results = consolidate()
    report_failure(results)

    return {'consolidation_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
