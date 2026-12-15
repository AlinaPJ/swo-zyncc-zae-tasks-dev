# %%
import pandas as pd

from zae_data_models import relations

from taskrunner.graphdb import db

from raw_data_loading import base_processors, exceptions


def process_application_transparency_report(match, evidence_file, mappings):
    """Process CSV data without mandatory header validation."""
    data = pd.DataFrame(list(match))  # Assuming match is an iterable of rows
    # Skip header validation - process any CSV data
    data.fillna('', inplace=True)

    # rename columns because "itertuples" cannot handle special
    # characters ("-" or " ") in the column names
    for model, mapping in mappings:
        unique_mapping = {key: f'{model.__table__}__{value}' for key, value in mapping.items()}
        data.rename(columns=unique_mapping, inplace=True)

    with db.create_batch() as batch_db:
        for row in data.itertuples(index=False, name='Row'):
            saved_models = []
            for model, mapping in mappings:
                try:
                    kwargs = {
                        value: getattr(row, f'{model.__table__}__{value}')
                        for value in mapping.values()
                        if (
                            f'{model.__table__}__{value}' in data.columns
                            and getattr(row, f'{model.__table__}__{value}')
                        )
                    }
                except (AttributeError, IndexError, KeyError) as error:
                    raise exceptions.MappingKeyNotFoundError('Unmatched key in mapping') from error
                if kwargs:
                    raw_model = model(**kwargs)
                    base_processors.save_raw_model(raw_model, evidence_file, batch_db)
                    # Keep a list of models saved for this row to create relations between them
                    saved_models.append(raw_model)

            # Create relationships between saved models if there are multiple
            if len(saved_models) > 1:
                # Use first model as the primary one to relate others to
                primary_model = saved_models[0]
                for other_model in saved_models[1:]:
                    batch_db.save_relation(primary_model, relations.JoinedWith(), other_model)
