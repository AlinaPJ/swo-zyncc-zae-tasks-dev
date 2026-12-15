# %%
from taskrunner.graphdb import db

from raw_data_loading import base_processors


def process_csv_data(csv_data, evidence_file, model_class):
    with db.create_batch() as batch_db:
        for row in csv_data:
            row_data = {column_name: value for column_name, value in row.items() if value not in ['NULL', 'Unknown']}
            raw_model = model_class(**row_data)
            base_processors.save_raw_model(raw_model, evidence_file, batch_db)
