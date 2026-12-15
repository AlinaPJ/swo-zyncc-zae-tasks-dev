# %%
from zae_data_models import oracle_db

from raw_data_loading import base_processors


def process_csv_with_header(match, evidence_file, mappings):
    lines = base_processors.process_csv_with_header(match)
    base_processors.save_lines_to_models_with_mappings(lines, evidence_file, mappings)


def process_nested_csv_with_header(match, evidence_file, mappings):
    lines = base_processors.process_nested_csv_with_header(match)
    base_processors.save_lines_to_models_with_mappings(lines, evidence_file, mappings)


def save_number_of_rows(match, evidence_file, owner, table_name):
    try:
        num_rows = sum(1 for line in match.get('body').splitlines() if line)
    except AttributeError:
        num_rows = 0
    dba_tables = oracle_db.DbaTables(owner=owner, table_name=table_name, num_rows=str(num_rows))
    base_processors.save_raw_model(dba_tables, evidence_file)
