# %%
import pandas

from taskrunner.graphdb import db

from raw_data_loading import base_processors


def process_xlsx_data(data, evidence_file, model_class):
    """Process data which was parsed from an xlsx file as a DataFrame.

    Keep only the columns we are interested in.
    Remove fully empty rows.
    Ignore empty cells.

    """
    data_to_keep = data.astype(object).where(pandas.notna(data), None).dropna(axis=0, how='all')

    with db.create_batch() as batch_db:
        for row in data_to_keep.itertuples(index=False):
            row_data = {k: base_processors._nan_to_none(v) for k, v in row._asdict().items()}
            provided_data = model_class(**row_data)
            base_processors.save_raw_model(provided_data, evidence_file, batch_db)
