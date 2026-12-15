# %%
from zae_data_models import generic, vmw_pcli

from taskrunner.graphdb import db

from raw_data_loading import base_processors, exceptions


def process_date(match, evidence_file):
    timestamp = vmw_pcli.GetDate(date=match.get('body'))
    base_processors.save_raw_model(timestamp, evidence_file)

    # Also store in ProcessedMetadata for reporting
    raw_model_processed_metadata = generic.ProcessedMetadata(date=match.get('body'))
    base_processors.save_raw_model(raw_model_processed_metadata, evidence_file)


def process_version(match, evidence_file):
    powercli_software = vmw_pcli.Powercliversion(
        name=match.get('name'),
        version=match.get('version'),
    )
    base_processors.save_raw_model(powercli_software, evidence_file)


def process_lines(match, evidence_file):
    header_line = match['content'].splitlines()[0]
    body = match['content'].replace(header_line, '')
    matched_content = {
        'header': header_line,
        'body': body,
    }
    if ';' in header_line:
        lines = base_processors.process_csv_with_header(matched_content, delimiter=';')
    elif ',' in header_line:
        lines = base_processors.process_csv_with_header(matched_content)
    else:
        raise exceptions.SectionNotFoundError('No match could be found for the expected delimiters.')

    with db.create_batch() as batch_db:
        save_in_db(lines, evidence_file, batch_db)


def save_in_db(lines, evidence_file, db_handler=db):
    for line in lines:
        line = {key.replace('"', '').lower(): value for key, value in list(line.items())}

        datastore = vmw_pcli.Datastore(
            name=line.get('ds_name'),
            extension_data_configstatus=line.get('ds_config_status'),
            accessible=line.get('ds_accessible'),
            type=line.get('ds_type'),
            extension_data_vm_count=line.get('ds_vm_number_total'),
            extension_data_host_count=line.get('ds_number_of_hosts'),
            extension_data_host_key_value_join=line.get('ds_hosts'),
            extension_data_info_url=line.get('ds_url'),
            id=line.get('ds_object_id'),
        )
        base_processors.save_raw_model(datastore, evidence_file, db_handler)
