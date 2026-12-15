# %%
import pandas

from taskrunner.graphdb import db

from raw_data_loading import base_processors, exceptions


def save_hyperion_hss_data_to_models(data, evidence_file, mappings):
    for model, mapping in mappings:
        unique_mapping = {key: f'{model.__table__}__{value}' for key, value in mapping.items()}
        data.rename(columns=unique_mapping, inplace=True)

    with db.create_batch() as batch_db:
        for row in data.itertuples():
            for model, mapping in mappings:
                try:
                    kwargs = {
                        value: getattr(row, f'{model.__table__}__{value}')
                        for value in mapping.values()
                        if (
                            f'{model.__table__}__{value}' in data.columns
                            and getattr(row, f'{model.__table__}__{value}')
                            and not pandas.isna(getattr(row, f'{model.__table__}__{value}'))
                        )
                    }
                except (AttributeError, IndexError, KeyError) as error:
                    raise exceptions.MappingKeyNotFoundError('Unmatched key in mapping') from error
                if kwargs:
                    raw_model = model(**kwargs)
                    base_processors.save_raw_model(raw_model, evidence_file, batch_db)


def process_lines(match, evidence_file, mappings):
    content = match.get('content')
    data = base_processors.read_csv_pandas(content)
    save_hyperion_hss_data_to_models(data, evidence_file, mappings)


def process_group_children(match, evidence_file, mappings):
    cleaned_content = match['content'].replace(match['header_block'], '')
    data = base_processors.read_csv_pandas(f'{match["header"]}{cleaned_content}')
    save_hyperion_hss_data_to_models(data, evidence_file, mappings)
