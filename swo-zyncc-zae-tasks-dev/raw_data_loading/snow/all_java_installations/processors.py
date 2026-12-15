# %%
from taskrunner.graphdb import db

from raw_data_loading import base_processors


def process_all_java_installations(csv_data, evidence_file, model_class):
    with db.create_batch() as batch_db:
        for row in csv_data:
            if row.get('computer_name') and row['computer_name'].startswith('Total: '):
                continue
            else:
                raw_model = model_class(**row)
                base_processors.save_raw_model(raw_model, evidence_file, batch_db)
