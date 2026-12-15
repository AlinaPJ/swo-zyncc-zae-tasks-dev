# %%
import pandas

from taskrunner.graphdb import db

from raw_data_loading import base_processors, utils


def process_xlsx_data(data, evidence_file, model_class):
    """Process data which was parsed from an xlsx file as a DataFrame.

    Keep only the columns we are interested in.
    Remove fully empty rows.
    Ignore empty cells.

    """
    data_to_keep = data.dropna(axis=0, how='all')

    with db.create_batch() as batch_db:
        for row in data_to_keep.itertuples(index=False):
            row_data = {
                column_name: value.lower() for column_name, value in row._asdict().items() if not pandas.isna(value)
            }
            provided_data = model_class(**row_data)
            base_processors.save_raw_model(provided_data, evidence_file, batch_db)


def process_tsv_data(csv_data, evidence_file, model_class):
    with db.create_batch() as batch_db:
        for row in csv_data:
            row_data = {
                column_name: value.lower()
                for column_name, value in row.items()
                if value not in ['NULL', 'Unknown', None]
            }
            raw_model = model_class(**row_data)
            base_processors.save_raw_model(raw_model, evidence_file, batch_db)


def process_tsv_data_from_txt(tsv_data, evidence_file, mapping, model, ignored_columns=None, decoder=None):
    tsv_data = tsv_data.get('content', '')
    if decoder:
        tsv_data = tsv_data.encode().decode(encoding=decoder)
    tsv_data = [line for line in tsv_data.splitlines() if '\t' in line]
    data = base_processors.read_csv_pandas('\n'.join(tsv_data), delimiter='\t')
    data.dropna(how='all', axis=1, inplace=True)
    data = utils.apply_column_mapping_to_data(data, mapping, ignored_columns=ignored_columns)
    with db.create_batch() as batch_db:
        for instance in data.itertuples(index=False, name=model.__name__):
            kwargs = {key: getattr(instance, key) for key in mapping.values()}
            raw_model = model(**kwargs)
            base_processors.save_raw_model(raw_model, evidence_file, batch_db)
