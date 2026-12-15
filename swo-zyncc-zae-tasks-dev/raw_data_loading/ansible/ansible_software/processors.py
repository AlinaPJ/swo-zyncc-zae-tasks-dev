# %%
import pandas

from zae_data_models.base_models import Relation

from taskrunner.graphdb import db

from raw_data_loading import base_processors


def process_xlsx_data(data, evidence_file, relations_definition):
    """Process data which was parsed from an xlsx file as a DataFrame."""
    data_to_keep = data.dropna(axis=0, how='all')

    with db.create_batch() as batch_db:
        for row in data_to_keep.itertuples(index=False):
            saved_objects_by_model = {}
            row_data = {
                column_name: value.lower() for column_name, value in row._asdict().items() if not pandas.isna(value)
            }

            for model, fields, *relations in relations_definition:
                model_data = {key: value for key, value in row_data.items() if key in fields}
                relations = relations[0] if relations else []
                raw_model = model(**model_data)
                base_processors.save_raw_model(raw_model, evidence_file, batch_db)

                saved_objects_by_model[model] = raw_model

                for relation, related_model in relations:
                    if isinstance(related_model, Relation):
                        flip = True
                        related_model, relation = relation, related_model
                    else:
                        flip = False

                    # Get the related object of the related_model type generated on this line
                    related_record = saved_objects_by_model[related_model]
                    from_record, to_record = (raw_model, related_record) if not flip else (related_record, raw_model)
                    batch_db.save_relation(from_record, relation(), to_record)
