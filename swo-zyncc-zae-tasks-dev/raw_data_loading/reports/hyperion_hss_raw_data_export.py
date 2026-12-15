# %% [markdown]
# # Hyperion raw data export
#
# Export all Hyperion raw data models as CSV reports with an added File_name column.

# %%
import csv

from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import regex as re

from zae_data_models import files, hyperion

from taskrunner.consts import settings
from taskrunner.graphdb import db

# %%
INPUT = ['deduplication_subset_metadata']
OUTPUT = ['file~2_hyperion_hss_data_export.zip']


# %%
def get_csv_lines_for_model(raw_data_model, file_name_lookup):
    header = [field for field in raw_data_model.model_public_fields()]
    header.append('File_name')

    records = db.all_iter(raw_data_model)
    lines = [
        header,
        *[
            [
                *(getattr(record, field) for field in header if field != 'File_name'),
                file_name_lookup[record._evidence_set_id],
            ]
            for record in records
        ],
    ]

    return lines


# %%
def generate_raw_data_archive():
    excluded_models = [hyperion.Provisioning]

    file_name = {
        evidence_set._id: re.split(r'.+_\d{8}/', evidence_set.path, 1)[-1]
        for evidence_set in db.filter_iter(files.EvidenceSet, type='hyperion_hss')
    }

    with TemporaryDirectory() as temp_dir:
        temp_dir_path = Path(temp_dir)

        with ZipFile(settings.output_path / '2_hyperion_hss_data_export.zip', 'w') as zipfile:
            for raw_data_model in hyperion.model_list:
                if raw_data_model not in excluded_models:
                    current_csv = f'{raw_data_model.__name__}.csv'
                    with (temp_dir_path / current_csv).open('w', newline='') as file:
                        csv_writer = csv.writer(file, quoting=csv.QUOTE_MINIMAL)
                        csv_writer.writerows(
                            get_csv_lines_for_model(raw_data_model, file_name),
                        )
                    zipfile.write(temp_dir_path / current_csv, current_csv)


# %%
def run(*args):
    generate_raw_data_archive()
    return {'file~2_hyperion_hss_data_export.zip': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
