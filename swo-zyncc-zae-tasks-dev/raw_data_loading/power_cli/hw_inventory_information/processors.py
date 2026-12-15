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


def process_lines(match, evidence_file, variant=None):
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
        if variant == 'SWO_V3':
            save_in_db_swo_v3(lines, evidence_file, batch_db)
        else:
            save_in_db_glas(lines, evidence_file, batch_db)


def save_in_db_swo_v3(lines, evidence_file, db_handler=db):
    for line in lines:
        line = {key.replace('"', '').lower(): value if value is None else value.strip() for key, value in line.items()}

        host = vmw_pcli.Vmhost(
            id=line.get('host_id'),
            extension_data_client_serviceurl=line.get('vcenter_connection_name'),
            extension_data_name=line.get('host_name'),
            is_standalone=line.get('is_stand_alone'),
            extension_data_summary_hardware_vendor=line.get('vendor'),
            extension_data_summary_hardware_model=line.get('model'),
            extension_data_config_product_name=line.get('full_name') if line.get('full_name') != '' else None,
            extension_data_config_product_version=line.get('version') if line.get('version') != '' else None,
            extension_data_summary_hardware_cpu_model=line.get('cpu_model'),
            extension_data_summary_hardware_cpu_mhz=line.get('cpu_mhz'),
            extension_data_summary_hardware_num_cpu_pkgs=line.get('cpu'),
            extension_data_summary_hardware_num_cpu_cores=line.get('cpu_cores'),
            hyper_threading_active=line.get('hyper_threading'),
            extension_data_summary_hardware_num_cpu_threads=line.get('cpu_threads'),
            extension_data_summary_runtime_powerstate=line.get('power_state'),
            connection_state=line.get('connection_state'),
            extension_data_hardware_systeminfo_uuid=line.get('uuid'),
            system_vcenter_name=line.get('vcenter_server_name'),
        )
        base_processors.save_raw_model(host, evidence_file, db_handler)

        if line.get('vcenter_version'):
            viserver = vmw_pcli.Defaultviserver(version=line.get('vcenter_version'))
            base_processors.save_raw_model(viserver, evidence_file, db_handler)
            db_handler.save_relation(viserver, relations.Contains(), host)

        if line.get('datacenter'):
            datacenter = vmw_pcli.Datacenter(name=line.get('datacenter'))
            base_processors.save_raw_model(datacenter, evidence_file, db_handler)
            db_handler.save_relation(datacenter, relations.Contains(), host)

        if line.get('cluster'):
            cluster = vmw_pcli.Cluster(name=line.get('cluster'))
            base_processors.save_raw_model(cluster, evidence_file, db_handler)
            db_handler.save_relation(cluster, relations.Contains(), host)

        if line.get('datastores'):
            datastores = vmw_pcli.Datastore(name=line.get('datastores'))
            base_processors.save_raw_model(datastores, evidence_file, db_handler)

        for vm_name in line.get('vms', '').split(';'):
            if vm_name:
                vm = vmw_pcli.Virtualmachine(name=vm_name)
                base_processors.save_raw_model(vm, evidence_file, db_handler)
                db_handler.save_relation(host, relations.Contains(), vm)


def save_in_db_glas(lines, evidence_file, db_handler=db):
    for line in lines:
        line = {key.replace('"', '').lower(): value if value is None else value.strip() for key, value in line.items()}

        host = vmw_pcli.Vmhost(
            extension_data_client_serviceurl=line.get('vcenterservername'),
            extension_data_name=line.get('hostname'),
            is_standalone=line.get('isstandalone'),
            extension_data_summary_hardware_vendor=line.get('vendor'),
            extension_data_summary_hardware_model=line.get('model'),
            extension_data_config_product_name=line.get('fullname') if line.get('fullname') != '' else None,
            extension_data_config_product_version=line.get('version') if line.get('version') != '' else None,
            extension_data_summary_hardware_cpu_model=line.get('cpumodel'),
            extension_data_summary_hardware_cpu_mhz=line.get('cpumhz'),
            extension_data_summary_hardware_num_cpu_pkgs=line.get('cpu'),
            extension_data_summary_hardware_num_cpu_cores=line.get('cpucores'),
            hyper_threading_active=line.get('hyperthreading'),
            extension_data_summary_hardware_num_cpu_threads=line.get('cputhreads'),
            extension_data_summary_runtime_powerstate=line.get('powerstate'),
            connection_state=line.get('connectionstate'),
        )
        base_processors.save_raw_model(host, evidence_file, db_handler)

        if line.get('vcenterversion'):
            viserver = vmw_pcli.Defaultviserver(version=line.get('vcenterversion'))
            base_processors.save_raw_model(viserver, evidence_file, db_handler)
            db_handler.save_relation(viserver, relations.Contains(), host)

        if line.get('datacenter'):
            datacenter = vmw_pcli.Datacenter(name=line.get('datacenter'))
            base_processors.save_raw_model(datacenter, evidence_file, db_handler)
            db_handler.save_relation(datacenter, relations.Contains(), host)

        if line.get('cluster'):
            cluster = vmw_pcli.Cluster(name=line.get('cluster'))
            base_processors.save_raw_model(cluster, evidence_file, db_handler)
            db_handler.save_relation(cluster, relations.Contains(), host)

        if line.get('datastores'):
            datastores = vmw_pcli.Datastore(name=line.get('datastores'))
            base_processors.save_raw_model(datastores, evidence_file, db_handler)

        if line.get('managedbyserver'):
            server = vmw_pcli.ManagedByServer(name=line.get('managedbyserver'))
            base_processors.save_raw_model(server, evidence_file, db_handler)

        if line.get('vms'):
            for vm_name in line.get('vms').split(';'):
                if vm_name:
                    vm = vmw_pcli.Virtualmachine(name=vm_name)
                    base_processors.save_raw_model(vm, evidence_file, db_handler)
                    db_handler.save_relation(host, relations.Contains(), vm)
