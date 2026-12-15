# %%
import regex as re

from zae_data_models import unix, windows

from taskrunner.graphdb import db

from raw_data_loading import base_processors


def process_db_list(match, evidence_file, row_regex, mappings):
    with db.create_batch() as batch_db:
        for line in match['body'].splitlines():
            elements = dict(enumerate(re.search(row_regex, line).groups()))
            if elements:
                for model, mapping in mappings:
                    kwargs = {}
                    for key, value in mapping.items():
                        if key in elements:
                            kwargs[value] = elements[key]
                        else:
                            if key == 'ComputerName__RegistryValues':
                                kwargs['path'] = (
                                    'HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Control\\ComputerName\\ComputerName'
                                )
                                kwargs['name'] = 'ComputerName'
                                kwargs['registry_type'] = 'REG_SZ'
                            elif key == 'REG_SID__RegistryValues':
                                kwargs['path'] = 'HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\services'  # Incomplete
                                kwargs['name'] = 'ImagePath'
                                kwargs['registry_type'] = 'REG_EXPAND_SZ'

                    if model == unix.Ps and 'command' in kwargs:
                        # Add prefix to Unix PID
                        kwargs['command'] = 'ora_pmon_' + kwargs['command']
                    elif (
                        model == windows.RegistryValues
                        and 'data' in kwargs
                        and kwargs['path'] == 'HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\services'
                    ):
                        # Add prefix to Windows' Oracle service
                        kwargs['data'] = 'OracleService' + kwargs['data']  # This field is trimmed

                    general_raw_model = model(**kwargs)
                    base_processors.save_raw_model(general_raw_model, evidence_file, batch_db)
