# %%
import csv

from io import StringIO

from zae_data_models import generic, oracle_db
from zae_data_models.base_models import Relation

from taskrunner.graphdb import db

from raw_data_loading import base_processors


def process_table(match, evidence_file, model, mapping):
    data = base_processors.process_table(match)
    base_processors.save_data_to_model_with_mapping(data, evidence_file, model, mapping)


def process_wrapped_table(match, evidence_file, model, mapping):
    data = base_processors.process_wrapped_table(match)
    base_processors.save_data_to_model_with_mapping(data, evidence_file, model, mapping)


def process_visible_partitioning_parameter(match, evidence_file):
    # FIXME: Figure out where to store this
    # parameter, value = base_processors.process_boolean_parameter(match)
    pass


def process_visible_rac_parameter(match, evidence_file):
    # FIXME: Figure out where to store this
    # parameter, value = base_processors.process_boolean_parameter(match)
    # actual_value = 'MAYBE' if value else 'FALSE'
    pass


def process_user_exists_or_not(match, evidence_file):
    username, exists = base_processors.process_username_exists_or_not(match)
    if exists:
        user = oracle_db.DbaUsers(username=username)
        base_processors.save_raw_model(user, evidence_file)


def process_num_realms_created(match, evidence_file):
    # FIXME: Figure out where to store this
    # count = match.get('count')
    pass


def process_single_instance(match, evidence_file, model, mapping):
    kwargs = {value: match[key] for key, value in mapping.items()}
    raw_model = model(**kwargs)
    base_processors.save_raw_model(raw_model, evidence_file)


def process_schema_version(match, evidence_file):
    schema_name = match.get('schema_name')
    version = match.get('version')

    if version == '2.x':
        dba_tables = oracle_db.DbaTables(owner=schema_name, table_name='SMP_VDS_REPOS_VERSION')
    else:
        dba_tables = oracle_db.DbaTables(owner=schema_name, table_name='SMP_REP_VERSION')
        smp_rep_version = oracle_db.SmpRepVersion(c_current_version=version, c_component='CONSOLE')
        base_processors.save_raw_model(smp_rep_version, evidence_file)
    base_processors.save_raw_model(dba_tables, evidence_file)


def process_instance_host(match, evidence_file):
    raw_model = oracle_db.VInstance(instance_name=match.get('instance'), host_name=match.get('host'))
    base_processors.save_raw_model(raw_model, evidence_file)


def process_grepme_subsection_generic(match, evidence_file, model, mapping):
    lines = base_processors.process_csv(match)
    base_processors.save_lines_to_model_with_mapping(lines, evidence_file, model, mapping, exclude_empty_values=True)


def process_grepme_subsection_generic_mappings(match, evidence_file, mappings):
    lines = base_processors.process_csv(match)
    base_processors.save_lines_to_models_with_mappings(lines, evidence_file, mappings)


def process_grepme_oem_gridcontrol_11g(match, evidence_file, mappings):
    with db.create_batch() as batch_db:
        for line in base_processors.process_csv(match):
            saved_objects_by_model = {}

            for model, mapping, *relations in mappings:
                relations = relations[0] if relations else []

                raw_model = base_processors.save_line_to_model_with_mapping(
                    line,
                    evidence_file,
                    model,
                    mapping,
                    batch_db,
                )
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


def save_owb_repository(match, evidence_file):
    schema_name = match.get('schema')
    version = match.get('version')

    cmp_installation_v = oracle_db.CmpinstallationV(name=schema_name, installedversion=version)
    dba_tables = oracle_db.DbaTables(table_name='CMPSYSCLASSES')

    base_processors.save_raw_model(cmp_installation_v, evidence_file)
    base_processors.save_raw_model(dba_tables, evidence_file)


def save_number_of_rows(match, evidence_file, owner, table_name):
    num_rows = match.get('count')
    new_record = oracle_db.DbaTables(owner=owner, table_name=table_name, num_rows=num_rows)
    base_processors.save_raw_model(new_record, evidence_file)


def process_script_user(match, evidence_file):
    raw_model = generic.ProcessedMetadata(user=match.get('user'))
    base_processors.save_raw_model(raw_model, evidence_file)


def process_dba_fus(match, evidence_file, model, mapping):
    dba_fus_header = match.get('DBA_FEATURE_HEADER')
    dba_fus_body = match.get('DBA_FEATURE_BODY')
    feature_info_header = match.get('FEATURE_INFO_HEADER')
    feature_info_body = match.get('FEATURE_INFO_BODY')

    dba_fus_file = StringIO(dba_fus_header + dba_fus_body)
    feature_info_file = StringIO(feature_info_header + feature_info_body)

    dba_fus_reader = csv.DictReader(dba_fus_file)
    feature_info_reader = csv.DictReader(feature_info_file)

    feature_info_data = {(row['NAME'], row['VERSION']): row['FEATURE_INFO'].strip('"') for row in feature_info_reader}

    dba_fus_data = [
        {
            'name': row['NAME'],
            'version': row['VERSION'],
            'detected_usages': row['DETECTED_USAGES'],
            'total_samples': row['TOTAL_SAMPLES'],
            'currently_used': row['CURRENTLY_USED'],
            'first_usage_date': row['FIRST_USAGE_DATE'],
            'last_usage_date': row['LAST_USAGE_DATE'],
            'last_sample_date': row['LAST_SAMPLE_DATE'],
            'sample_interval': row['SAMPLE_INTERVAL'],
            'dbid': row['DBID'],
            'feature_info': feature_info_data.get((row['NAME'], row['VERSION'])),
        }
        for row in dba_fus_reader
    ]

    base_processors.save_lines_to_model_with_mapping(dba_fus_data, evidence_file, model, mapping)
