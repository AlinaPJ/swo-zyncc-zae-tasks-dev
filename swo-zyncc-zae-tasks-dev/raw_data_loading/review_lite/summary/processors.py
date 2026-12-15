# %%
from zae_data_models import generic, oracle_db

from raw_data_loading import base_processors, exceptions


def save_user(match, evidence_file):
    raw_model = generic.ProcessedMetadata(user=match.get('user'))
    base_processors.save_raw_model(raw_model, evidence_file)


def save_script_and_run_date(match, evidence_file):
    raw_model = generic.ProcessedMetadata(script=match.get('script'), date=match.get('date'))
    base_processors.save_raw_model(raw_model, evidence_file)


def save_host_and_instance_names(match, evidence_file):
    raw_model = oracle_db.VInstance(
        host_name=match.get('host_name'),
        instance_name=match.get('instance_name'),
    )
    base_processors.save_raw_model(raw_model, evidence_file)

    if match.get('contained_database_name'):
        if match.get('contained_database_name').lower() in ['cdb_root', 'pdb_seed']:
            raw_model = oracle_db.SysContext(
                con_name=match.get('contained_database_name').replace('_', '$'),
            )
        else:
            raw_model = oracle_db.SysContext(
                con_name=match.get('contained_database_name'),
            )
        base_processors.save_raw_model(raw_model, evidence_file)


def save_cpu_count(match, evidence_file):
    value = match.get('value')
    if value:
        raw_model = oracle_db.VParameter(name='cpu_count', value=value)
        base_processors.save_raw_model(raw_model, evidence_file)


def merge_wrapped_rows(data, required_column):
    """Merge wrapped rows in fixed width tables.

    Merge rows with missing values for the required column into the previous rows.

    """
    # find indices of rows with missing values in the required column
    nan_indices = data[data[required_column].isna()].index.to_series().reset_index(drop=True)

    # create groups of sequential indices to merge and map the indices in each group
    # to the same value, these values are set as the index of the pandas series
    index_groups = nan_indices.groupby(lambda idx: idx - nan_indices[idx])

    # add the index of the (preceding) rows to merge and flatten series
    index_groups = index_groups.agg(lambda group: [group.iloc[0] - 1, *list(group)])
    index_groups = index_groups.explode(0)

    merge_map = {idx: dict(zip(index_groups, index_groups.index, strict=True)).get(idx, idx) for idx in data.index}

    # merge wrapped rows into preceding rows
    data = (
        data.groupby(merge_map, sort=False)
        .agg(lambda values_to_merge: ''.join(values_to_merge.dropna()))
        .reset_index(drop=True)
    )

    return data


def process_table(match, evidence_file, model, mapping, column_names=None, required_column=None):
    data = base_processors.read_table(
        match.get('header'),
        match.get('format'),
        match.get('body'),
        column_names,
    )

    if required_column:
        data = merge_wrapped_rows(data, required_column)

    base_processors.save_data_to_model_with_mapping(data, evidence_file, model, mapping)


def process_banner_full(match, evidence_file, model, mapping):
    data = base_processors.process_table(match)
    if len(data) == 1:
        base_processors.save_data_to_model_with_mapping(data, evidence_file, model, mapping)
    elif len(data) == 2:
        new_data = data.iloc[::2].reset_index(drop=True)
        new_data['BANNER_FULL'] = new_data['BANNER_FULL'] + ' ' + data.iloc[1::2].reset_index(drop=True)['BANNER_FULL']
        base_processors.save_data_to_model_with_mapping(new_data, evidence_file, model, mapping)
    else:
        raise exceptions.UnknownOutputError('Unexpected variation. Please investigate.')


def process_wrapped_table(match, evidence_file, model, mapping, column_names=None):
    data = base_processors.process_wrapped_table(match, column_names)
    data.fillna('', inplace=True)
    base_processors.save_data_to_model_with_mapping(data, evidence_file, model, mapping)


def process_table_with_pipe_delimiter(match, evidence_file, model, mapping, column_names=None):
    data = base_processors.process_table(match, column_names, delimiter='|')
    base_processors.save_data_to_model_with_mapping(data, evidence_file, model, mapping)


def count_number_of_rows(match, evidence_file):
    raw_model = oracle_db.DbaTables(
        num_rows=match.get('value'),
        table_name='DBA_PDBS',
    )
    base_processors.save_raw_model(raw_model, evidence_file)


def table_does_not_exist(match, evidence_file, table_name):
    new_record = oracle_db.DbaTables(table_name=table_name, num_rows='-942')
    base_processors.save_raw_model(new_record, evidence_file)
