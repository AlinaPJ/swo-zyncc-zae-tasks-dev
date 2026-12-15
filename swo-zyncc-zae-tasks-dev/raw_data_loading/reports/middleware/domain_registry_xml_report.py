# %% [markdown]
# Process domain-registry xml
#
# This task processes WebLogic Server domain-registry xml files from each evidence set using a temporary function that creates add-hoc reports.

# %%
import os.path

from datetime import date, datetime

from lxml import etree

from raw_data_loading.utils import get_evidence_files_of_type

# %%
INPUT = ['discovery_done']
OUTPUT = ['all_domain_registry']


# %%
def analyse_domain_registry(path, file):
    parser = etree.XMLParser(ns_clean=True)

    machine_name = path.partition('Collection-')[2].partition('_')[0]
    os_file_last_update_date = date.fromtimestamp(os.path.getmtime(path)).isoformat()
    os_file_last_update_time = str(datetime.fromtimestamp(os.path.getmtime(path)).time())

    domain_registry_report = []

    try:
        root = etree.parse(path, parser).getroot()
    except Exception:
        domain_registry_report.append(
            {
                'File Path': path,
                'File Last Update Date': os_file_last_update_date,
                'File Last Update Time': os_file_last_update_time,
                'File Name': file,
                'Comment': 'Error parsing XML file',
                'Machine Name': machine_name,
            },
        )
        return domain_registry_report

    if not root.tag.endswith('}domain-registry'):
        domain_registry_report.append(
            {
                'File Path': path,
                'File Last Update Date': os_file_last_update_date,
                'File Last Update Time': os_file_last_update_time,
                'File Name': file,
                'Comment': 'Not WBL domain-registry',
                'Machine Name': machine_name,
            },
        )
        return domain_registry_report
    else:
        dom_reg = root

    domains = dom_reg.findall('./{*}domain')

    if not domains:
        domain_registry_report.append(
            {
                'File Path': path,
                'File Last Update Date': os_file_last_update_date,
                'File Last Update Time': os_file_last_update_time,
                'File Name': file,
                'Comment': 'No domain nodes found',
                'Machine Name': machine_name,
                '2_Domain Location': 'no domain location',
            },
        )
    else:
        for domain in domains:
            domain_location = domain.get('location', 'not found')

            separator = '/' if '/' in domain_location else '\\'

            domain_registry_report.append(
                {
                    'File Path': path,
                    'File Last Update Date': os_file_last_update_date,
                    'File Last Update Time': os_file_last_update_time,
                    'File Name': file,
                    'Machine Name': machine_name,
                    '2_Domain Location': domain_location,
                    '2_Domain Name': domain_location.rpartition(separator)[2],
                },
            )

    return domain_registry_report


# %%
def run(*args):
    dom_reg_files = get_evidence_files_of_type('middleware', 'domain_registry')

    all_domain_registry = []

    for dom_reg_file in dom_reg_files:
        domain_registry_report = analyse_domain_registry(dom_reg_file.path, dom_reg_file.name)

        all_domain_registry.extend(domain_registry_report)

    return {'all_domain_registry': all_domain_registry}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
