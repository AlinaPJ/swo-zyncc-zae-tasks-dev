# %%
import json

from collections import defaultdict
from functools import partial
from itertools import groupby

from zae_data_models import oracle_db
from zae_data_models.base_models import Relation

from taskrunner.graphdb import db

from raw_data_loading import base_processors, exceptions


def process_options(
    csv_data,
    evidence_file,
    reference_key,
    non_empty_columns,
    common_mappings,
    single_mappings,
    multiple_mappings,
    related_mappings,
    sub_mappings,
    feature_usage_statistics_mappings,
):
    unmapped = set()
    with db.create_batch() as batch_db:
        # The current_key/row_key are used to prevent creating duplicate common objects
        current_key = None

        collected_dba_tables_data = []
        collected_fus_data = []
        encountered_sub_mappings = set()
        key_count_store = {}

        for row in csv_data:
            row_key = {column: row[column] for column in reference_key}
            if row_key != current_key:
                # Save collected data from previous sets of rows
                save_collected_data(
                    collected_fus_data,
                    evidence_file,
                    feature_usage_statistics_mappings['grouping_key'],
                    feature_usage_statistics_mappings['model_class'],
                    reference_key=current_key,
                    db_handler=batch_db,
                )
                save_collected_data(
                    collected_dba_tables_data,
                    evidence_file,
                    'table_name',
                    oracle_db.DbaTables,
                    reference_key=current_key,
                    db_handler=batch_db,
                )
                collected_dba_tables_data = []
                collected_fus_data = []

                # Save common mappings for this new row key
                current_key = row_key
                # Augment the line with split versions of some elements
                if row['DB_NAME']:
                    row['DB_NAME~'], _, row['~DB_NAME'] = row['DB_NAME'].partition('~')

                    for model_class, mapping in common_mappings:
                        if row['INSTANCE_NAME'] is None:
                            continue
                        if row['~DB_NAME'] == '' and '~DB_NAME' in mapping:
                            continue
                        save_row_to_model_with_mapping(row, evidence_file, model_class, mapping, current_key, batch_db)

            if row['SQL_ERROR_CODE'] and row['SQL_ERROR_CODE'].strip("'") in [
                '-942',
                '-1219',
                '-4063',
                '942',
                '1219',
                '4063',
            ]:
                continue

            if all(row[column] is None for column in non_empty_columns):
                # Exclude rows without any information
                continue

            key = (row['OPTION_NAME'], row['OPTION_QUERY'])

            # Store count of rows for each section/key for each reference/row key
            row_key_string = json.dumps(row_key)
            if row_key_string not in key_count_store:
                key_count_store[row_key_string] = defaultdict(int)
            key_count_store[row_key_string][key]

            if row['SQL_ERROR_CODE'] == '0':
                continue
            else:
                key_count_store[row_key_string][key] += 1

            if key in single_mappings:
                model_class, mapping = single_mappings[key]
                save_row_to_model_with_mapping(row, evidence_file, model_class, mapping, current_key, batch_db)
            elif key in multiple_mappings:
                for model_class, mapping in multiple_mappings[key]:
                    save_row_to_model_with_mapping(row, evidence_file, model_class, mapping, current_key, batch_db)
            elif key in related_mappings:
                saved_models = {}
                for model_class, mapping, *relations in related_mappings[key]:
                    raw_model = save_row_to_model_with_mapping(
                        row,
                        evidence_file,
                        model_class,
                        mapping,
                        current_key,
                        batch_db,
                    )
                    saved_models[model_class] = raw_model
                    if relations:
                        save_relations_to_related(raw_model, saved_models, relations[0], batch_db)
            elif key in sub_mappings:
                sub_key = row['COL010']
                if sub_key in sub_mappings[key]:
                    model_class, mapping = sub_mappings[key][sub_key]
                    if sub_key == 'DBA_TABLES':
                        # Track this section key together with the current reference (row_key_string)
                        encountered_sub_mappings.add((row_key_string, key))
                        mapped_row_to_kwargs = map_row_to_kwargs(row, mapping)
                        mapped_row_to_kwargs.update(
                            {'num_rows': str(key_count_store[row_key_string][key])},
                        )
                        collected_dba_tables_data.append(mapped_row_to_kwargs)
                    else:
                        save_row_to_model_with_mapping(row, evidence_file, model_class, mapping, current_key, batch_db)
                else:
                    unmapped.add((key, sub_key))

            elif key in feature_usage_statistics_mappings['mappings']:
                # Store feature usage statistics to be grouped once all for the same row_key have been collected
                mapping = feature_usage_statistics_mappings['mappings'][key]
                collected_fus_data.append(map_row_to_kwargs(row, mapping))

            else:
                unmapped.add(key)

        # Save collected data for the last set of rows
        save_collected_data(
            collected_fus_data,
            evidence_file,
            feature_usage_statistics_mappings['grouping_key'],
            feature_usage_statistics_mappings['model_class'],
            reference_key=current_key,
            db_handler=batch_db,
        )
        save_collected_data(
            collected_dba_tables_data,
            evidence_file,
            'table_name',
            oracle_db.DbaTables,
            reference_key=current_key,
            db_handler=batch_db,
        )

        # Save number of rows for all sections
        save_number_of_rows(key_count_store, encountered_sub_mappings, evidence_file, batch_db)

    if unmapped:
        raise exceptions.MappingKeyNotFoundError(f'No match for these keys in the catalog: {unmapped}')


def key_keys(kwargs, keys, default=''):
    """Keyfunction for sorting and grouping based on values for specific keys in dictionaries."""
    return [kwargs.get(key, default) if kwargs.get(key, default) is not None else default for key in keys]


def save_collected_data(collected_kwargs, evidence_file, grouping_key, model_class, reference_key, db_handler=db):
    """Combine data from multiple rows into kwargs for a single model."""
    group_by_keys = partial(key_keys, keys=grouping_key)

    for _, grouped_kwargs in groupby(sorted(collected_kwargs, key=group_by_keys), key=group_by_keys):
        # Merge all kwargs in the same group
        kwargs = {key: value for row_kwargs in grouped_kwargs for key, value in row_kwargs.items()}

        raw_model = model_class(
            _reference_key=reference_key,
            **kwargs,
        )
        base_processors.save_raw_model(raw_model, evidence_file, db_handler)


def map_row_to_kwargs(row, mapping):
    try:
        kwargs = {model_field: row[column] for column, model_field in mapping.items()}
    except KeyError as error:
        raise exceptions.MappingKeyNotFoundError('Unmatched column in mapping') from error

    return kwargs


def save_row_to_model_with_mapping(row, evidence_file, model_class, mapping, reference_key, db_handler=db):
    kwargs = map_row_to_kwargs(row, mapping)
    raw_model = model_class(
        _reference_key=reference_key,
        **kwargs,
    )
    base_processors.save_raw_model(raw_model, evidence_file, db_handler)
    return raw_model


def save_relations_to_related(raw_model, saved_models, relations, db_handler=db):
    for relation, related_model in relations:
        if isinstance(related_model, Relation):
            flip = True
            related_model, relation = relation, related_model
        else:
            flip = False

        related_record = saved_models[related_model]
        from_record, to_record = (raw_model, related_record) if not flip else (related_record, raw_model)
        db_handler.save_relation(from_record, relation(), to_record)


def save_number_of_rows(key_count_store, encountered_sub_mappings, evidence_file, db_handler=db):
    """Save number of rows for each section key for each reference key with an instance name."""
    for row_key, section_with_num_rows in key_count_store.items():
        reference_key = json.loads(row_key)
        if reference_key.get('INSTANCE_NAME', False) is None:
            continue
        for section_key, num_rows in section_with_num_rows.items():
            # Check per-reference tracking: encountered_sub_mappings contains
            # pairs of (row_key_string, section_key)
            if (row_key, section_key) in encountered_sub_mappings:
                table_name = section_key[1] or section_key[0]
                new_record = oracle_db.DbaTables(
                    _reference_key=reference_key,
                    table_name=table_name,
                    num_rows=str(num_rows),
                )
                base_processors.save_raw_model(new_record, evidence_file, db_handler)
