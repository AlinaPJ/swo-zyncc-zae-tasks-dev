# %% [markdown]
# # Init
#
# Report the start date and time
# Clear all database tables for a fresh start

# %%
from datetime import UTC, datetime

from taskrunner.graphdb import db
from taskrunner.util import report_result

# %%
INPUT = []
OUTPUT = ['ready']


# %%
def run():
    report_result(message=datetime.now(UTC).isoformat(' ', 'seconds'))

    # Reset all database collection schemas to ensure they are up to date with the current models
    db.update_collection_schemas()
    # Empty all database collections (including relations)
    db.clear_all()

    return {'ready': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
