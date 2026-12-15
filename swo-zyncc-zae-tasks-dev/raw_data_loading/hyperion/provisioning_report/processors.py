# %%
from zae_data_models import generic

from taskrunner.graphdb import db

from raw_data_loading import base_processors, exceptions


def environment_information(evidence_file):
    environment = (
        evidence_file.name.removeprefix('EPM_Group_')
        .removeprefix('EPM_User_')
        .removeprefix('provisionreport_')
        .removeprefix('Provisionreport_')
        .removesuffix('.csv')
    )
    if environment:
        return environment
    else:
        raise exceptions.ProcessingError('No environment variable found in evidence file')


def process_collection_date(match):
    collection_date = match['datetime']
    if not collection_date:
        raise exceptions.ProcessingError('No collection date is given')
    return collection_date


def process_report_name(match):
    type_report = match['report_type']
    if type_report != 'PROVISION REPORT':
        raise exceptions.ProcessingError('Report type is not Provision Report')
    return type_report


def provisioning_metadata(match, evidence_file):
    environment_name = environment_information(evidence_file)
    report_type = process_report_name(match)
    report_collection_date = process_collection_date(match)
    raw_model_processed_metadata = generic.ProcessedMetadata(
        type_report=report_type,
        collection_date=report_collection_date,
        environment=environment_name,
    )
    base_processors.save_raw_model(raw_model_processed_metadata, evidence_file)


def process_user_provisioning(match, evidence_file, model, mapping):
    lines = base_processors.process_csv_with_header(match)
    with db.create_batch() as batch_db:
        provisioning_variables = {key: None for key, value in mapping.items() if value != 'role'}
        for line in lines:
            for key in mapping:
                if line[key]:
                    provisioning_variables[key] = line[key]
                else:
                    line[key] = provisioning_variables[key]
            base_processors.save_line_to_model_with_mapping(line, evidence_file, model, mapping, batch_db)


def process_user_provisioning_inheritance(match, evidence_file, model, mapping):
    lines = base_processors.process_csv_with_header(match)
    with db.create_batch() as batch_db:
        provisioning_variables = {key: None for key, value in mapping.items() if value != 'inheritance_information'}
        for line in lines:
            for key in mapping:
                if line[key]:
                    provisioning_variables[key] = line[key]
                else:
                    line[key] = provisioning_variables[key]
            base_processors.save_line_to_model_with_mapping(line, evidence_file, model, mapping, batch_db)


def process_group_provisioning_inheritance(match, evidence_file, model, mapping):
    lines = base_processors.process_csv_with_header(match)
    with db.create_batch() as batch_db:
        provisioning_variables = {key: None for key, value in mapping.items() if value != 'inheritance_information'}
        for line in lines:
            for key in mapping:
                if line[key]:
                    provisioning_variables[key] = line[key]
                else:
                    line[key] = provisioning_variables[key]
            base_processors.save_line_to_model_with_mapping(line, evidence_file, model, mapping, batch_db)
