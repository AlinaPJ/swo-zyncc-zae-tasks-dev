# %% [markdown]
# # Deduplicate relations
#
# This task deduplicates relations which may now exist because of consolidations.

# %%
import math
import time

from zae_data_models import relations

from raw_data_loading.deduplication import transformers

# %%
INPUT = ['consolidation_metadata']
OUTPUT = ['deduplicate_relations']


# %%
def deduplicate_relations():
    results = {}
    for relation_model in relations.model_list:
        start = time.perf_counter()
        counts = transformers.perform_deduplication_relation(relation_model)
        results[relation_model.__table__] = {
            'counts': counts,
            'runtime': math.ceil(time.perf_counter() - start),
        }

    return results


# %%
def run(*args):
    results = deduplicate_relations()

    return {'deduplicate_relations': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
