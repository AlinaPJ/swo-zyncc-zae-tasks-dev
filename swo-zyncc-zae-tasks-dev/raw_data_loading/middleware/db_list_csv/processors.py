# %%
from taskrunner.graphdb import db

from raw_data_loading import base_processors


def process_unix_csv(match, evidence_file, mappings):
    lines = base_processors.process_csv_with_header(match)
    with db.create_batch() as batch_db:
        for line in lines:
            if 'ORACLE_SID' in line:
                # Add prefix to ORACLE_SID
                line['ORACLE_SID'] = f'ora_pmon_{line["ORACLE_SID"]}'
            for model, mapping in mappings:
                base_processors.save_line_to_model_with_mapping(line, evidence_file, model, mapping, batch_db)


def process_windows_csv(match, evidence_file, mappings):
    lines = base_processors.process_csv_with_header(match)
    with db.create_batch() as batch_db:
        for line in lines:
            if 'ORACLE_SID' in line:
                line['ORACLE_SID__path'] = 'HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\services'
                line['ORACLE_SID__name'] = 'ImagePath'
                line['ORACLE_SID__reg_type'] = 'REG_EXPAND_SZ'
                # Add prefix to Windows' Oracle service
                line['ORACLE_SID'] = f'OracleService{line["ORACLE_SID"]}'
            if 'OS_USER' in line:
                # OS_USER - %USERNAME%
                line['OS_USER__path'] = 'HKEY_CURRENT_USER\\Volatile Environment'
                line['OS_USER__name'] = 'USERNAME'
                line['OS_USER__reg_type'] = 'REG_SZ'
            if 'MACHINE_NAME' in line:
                # MACHINE_NAME - %ComputerName%
                line['MACHINE_NAME__path'] = (
                    'HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Control\\ComputerName\\ComputerName'
                )
                line['MACHINE_NAME__name'] = 'ComputerName'
                line['MACHINE_NAME__reg_type'] = 'REG_SZ'
            for model, mapping in mappings:
                base_processors.save_line_to_model_with_mapping(line, evidence_file, model, mapping, batch_db)


def process_csv_with_header(match, evidence_file, mappings):
    lines = base_processors.process_csv_with_header(match)
    base_processors.save_lines_to_models_with_mappings(lines, evidence_file, mappings)
