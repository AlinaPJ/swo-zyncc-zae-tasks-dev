# %%
from raw_data_loading import base_processors


def process_csv_with_header(match, evidence_file, mappings):
    lines = base_processors.process_csv_with_header(match)
    base_processors.save_lines_to_models_with_mappings(lines, evidence_file, mappings)
