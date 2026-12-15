# %%
from io import StringIO
from itertools import groupby

import regex as re

from pandas import read_csv
from zae_data_models import relations, unix

from taskrunner.graphdb import db

from raw_data_loading import base_processors, exceptions
from raw_data_loading.oracle_linux_kvm_output.oracle_linux_kvm_output import regexes


def process_virsh_list(match, evidence_file):
    virsh_list_table = re.search(regexes.VIRSH_LIST_TABLE, match['body'], flags=re.MULTILINE)
    if virsh_list_table:
        data = read_csv(
            StringIO(
                f'{virsh_list_table["header"]}\n{virsh_list_table["body"]}',
            ),
            skipinitialspace=True,
            delimiter=r'\s\s+',
            names=['vm_id', 'name', 'state'],
            header=0,
            dtype=str,
        )
        with db.create_batch() as batch_db:
            for row_kwargs in data.to_dict('records'):
                virsh_list_model = unix.VirshList(**row_kwargs)
                base_processors.save_raw_model(virsh_list_model, evidence_file, batch_db)


def process_virsh_virtual_machines(match, evidence_file, mapping):
    virsh_virtual_machines_section = match['body']
    virsh_host = re.search(regexes.VIRSH_VIRTUAL_HOST, virsh_virtual_machines_section)
    virsh_virtual_machines_groups = re.findall(
        regexes.VIRSH_VIRTUAL_SECTION_EACH,
        virsh_virtual_machines_section,
        flags=re.MULTILINE,
    )

    if virsh_host:
        uname_model = unix.Uname(n=virsh_host.group('host'))
        base_processors.save_raw_model(uname_model, evidence_file)

    if virsh_virtual_machines_groups:
        with db.create_batch() as batch_db:
            for _, virtual_machine_name, virtual_machine_section in virsh_virtual_machines_groups:
                virsh_virtual_model = unix.VirshVirtual(name=virtual_machine_name)
                base_processors.save_raw_model(virsh_virtual_model, evidence_file, batch_db)

                lines = virtual_machine_section.splitlines()
                cpu_groups = [list(cpu_lines) for has_content, cpu_lines in groupby(lines, key=bool) if has_content]
                for cpu_group in cpu_groups:
                    virsh_cpu_kwargs = {}
                    for line in cpu_group:
                        key, _, value = line.partition(': ')
                        virsh_cpu_kwargs[mapping[key]] = value.strip()
                    virsh_cpu_model = unix.VirshCpu(**virsh_cpu_kwargs)
                    base_processors.save_raw_model(virsh_cpu_model, evidence_file, batch_db)
                    batch_db.save_relation(virsh_virtual_model, relations.Contains(), virsh_cpu_model)
    else:
        raise exceptions.SectionNotFoundError('No match found for the subregexes')


def dummy(match, evidence_file):
    pass
