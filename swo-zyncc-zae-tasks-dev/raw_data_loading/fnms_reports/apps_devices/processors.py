# %%
from zae_data_models import fnms, relations

from taskrunner.graphdb import db

from raw_data_loading import base_processors, exceptions


def process_apps_and_devices(match, evidence_file, mappings):
    content = match.get('content')
    if ';' in content.partition('\n')[0]:
        data = base_processors.read_csv_pandas(content, delimiter=';')
    else:
        data = base_processors.read_csv_pandas(content)

    # At least one of the items in each of column list below need to be in the data in order to be valid.
    application_name_columns = {
        'Application - Name',
        'Installation - Application name',
    }
    application_classification_columns = {
        'Application - Classification',
    }
    device_name_columns = {
        'Inventory device - Inventory device name',
        'Installation - Inventory device name',
    }

    if (
        application_name_columns.intersection(list(data.columns))
        and application_classification_columns.intersection(list(data.columns))
        and device_name_columns.intersection(list(data.columns))
    ):
        data.fillna('', inplace=True)
        # rename columns because "itertuples" cannot handle special
        # characters ("-" or " ") in the column names
        for model, mapping in mappings:
            unique_mapping = {key: f'{model.__table__}__{value}' for key, value in mapping.items()}
            data.rename(columns=unique_mapping, inplace=True)

        with db.create_batch() as batch_db:
            for row in data.itertuples(index=False, name=model.__name__):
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
                if saved_models and isinstance(saved_models[0], fnms.InventoryDevice):
                    # Do not save a relation when the inventory device model is empty (only blanks in data)
                    for other_model in saved_models[1:]:
                        batch_db.save_relation(saved_models[0], relations.JoinedWith(), other_model)

    else:
        raise exceptions.ProcessingError('Missing mandatory columns')
