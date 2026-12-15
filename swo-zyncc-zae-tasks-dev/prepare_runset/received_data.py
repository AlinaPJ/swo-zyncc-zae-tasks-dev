# %% [markdown]
# # Received data
#
# Find received data in the input directory.

# %%
from pathlib import Path

from taskrunner.consts import settings
from taskrunner.util import report_result

# %%
INPUT = ['ready']
OUTPUT = ['received_data']


# %%
def find_received_data():
    """Find received data archives.

    Returns:
        list: list of received file Paths

    """
    received_data = [
        path for path in Path(settings.received_path).rglob('*') if path.is_file() and not path.name.startswith('.')
    ]

    return received_data


# %%
def run(*args):
    received_data = find_received_data()

    report_result(count=len(received_data), message=f'{len(received_data)} received data files found')

    return {
        'received_data': received_data,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
