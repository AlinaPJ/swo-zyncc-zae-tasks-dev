# %%
from zae_data_models import generic, relations, vmw_pcli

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
        line = {key.replace('"', '').lower(): value if value is None else value.strip() for key, value in line.items()}

        virtual_machine = vmw_pcli.Virtualmachine(
            id=line.get('vm_id'),
            name=line.get('vm_name'),
            extension_data_config_uuid=line.get('vm_uuid'),
            extension_data_guest_hostname=line.get('vm_dns_name'),
            extension_data_guest_ipaddress=line.get('vm_ip_address'),
            guest_os_full_name=line.get('vm_os_name'),
            powerstate=line.get('vm_power_state'),
        )
        base_processors.save_raw_model(virtual_machine, evidence_file, db_handler)

        host = vmw_pcli.Vmhost(
            id=line.get('vm_host_id'),
            extension_data_name=line.get('vm_host_name'),
        )
        base_processors.save_raw_model(host, evidence_file, db_handler)

        db_handler.save_relation(host, relations.Contains(), virtual_machine)
