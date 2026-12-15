# %%
from contextlib import suppress

import pandas

from zae_data_models import generic, relations

from taskrunner.graphdb import db

from raw_data_loading import base_processors


def process_csv_rows(csv_data, evidence_file):
    with db.create_batch() as batch_db:
        for row in csv_data:
            save_generic_raw(row, evidence_file, batch_db)


def process_xlsx_data(data, evidence_file):
    data_to_keep = data.astype(object).where(pandas.notna(data), None).dropna(axis=0, how='all')

    with db.create_batch() as batch_db:
        for row in data_to_keep.itertuples(index=False):
            row_data = {k: base_processors._nan_to_none(v) for k, v in row._asdict().items()}
            save_generic_raw(row_data, evidence_file, batch_db)


def save_generic_raw(row, evidence_file, db_handler=db):
    saved_models = {}
    for generic_model in generic.model_list:
        if generic_model.__name__.startswith('Raw'):
            kwargs = {
                key.removeprefix(f'{generic_model.__name__}__'): value
                for key, value in row.items()
                if key.startswith(f'{generic_model.__name__}__')
            }
            if kwargs:
                raw_model = generic_model(**kwargs)
                base_processors.save_raw_model(raw_model, evidence_file, db_handler)
                saved_models[generic_model] = raw_model

    with suppress(KeyError):
        db_handler.save_relation(
            saved_models[generic.RawAbstractMachine],
            relations.JoinedWith(),
            saved_models[generic.RawPhysicalMachine],
        )

    with suppress(KeyError):
        db_handler.save_relation(
            saved_models[generic.RawPhysicalMachine],
            relations.JoinedWith(),
            saved_models[generic.RawCpu],
        )

    with suppress(KeyError):
        db_handler.save_relation(
            saved_models[generic.RawSoftwareComponent],
            relations.JoinedWith(),
            saved_models[generic.RawAbstractMachine],
        )

    with suppress(KeyError):
        db_handler.save_relation(
            saved_models[generic.RawSoftwareComponentOperatingSystem],
            relations.JoinedWith(),
            saved_models[generic.RawAbstractMachine],
        )
