# %% [markdown]
# # Done
#
# This task runs after the last 'processing' task,
# some dead-end tasks (reporting) might still run after this.

# %%
import json

from datetime import UTC, datetime

import requests

from taskrunner.consts import settings
from taskrunner.util import report_result

# %%
INPUT = ['licensing_done']
OUTPUT = ['file~9_telemetry.json']


# %%
def run(*args):
    end = datetime.now(UTC).isoformat(' ', 'seconds')

    if settings.database_name != 'testing':
        path_prefix = f'/{settings.project_id}' if settings.project_id else ''
        telemetry = requests.get(
            f'http://localhost:8888{path_prefix}/tasks/telemetry/',
            timeout=300,
        ).json()
        # Manually insert end time, since report_result only informs the taskrunner after this task is done
        telemetry['time']['end'] = end
        telemetry['analyst'] = settings.current_user
    else:
        telemetry = {'time': {'end': end}}

    file_path = settings.output_path / '9_telemetry.json'
    file_path.write_text(json.dumps(telemetry, indent=4))

    report_result(message=end)

    return {'file~9_telemetry.json': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
