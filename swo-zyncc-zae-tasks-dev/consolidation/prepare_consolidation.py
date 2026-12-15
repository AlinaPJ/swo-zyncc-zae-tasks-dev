# %% [markdown]
# # Prepare models for consolidation by creating consolidates versions
#
# This task prepares consolidation of infrastructure by creating a
# consolidated object for each object (with a relation between the two).
# Existing relations to other objects are also copied.

# %%
from consolidation.consolidation import create_consolidated

# %%
INPUT = ['consolidation_cleared']
OUTPUT = ['consolidation_prepared']


# %%
def run(*args):
    create_consolidated()
    return {'consolidation_prepared': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
