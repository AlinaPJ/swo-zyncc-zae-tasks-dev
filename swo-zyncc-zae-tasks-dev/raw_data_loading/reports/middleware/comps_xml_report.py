# %% [markdown]
# # Process comps XML
#
# This task processes Oracle Universal Installer comps xml files from each
# evidence set using a temporary function that creates add-hoc reports.

# %%
import os.path

from datetime import date, datetime

from lxml import etree

from raw_data_loading.utils import get_evidence_files_of_type

# %%
INPUT = ['discovery_done']
OUTPUT = ['all_comps_components']


# %%
def get_node_text_content(node):
    if node is not None:
        return node.text

    return 'not found'


# %%
def find_node_get_text_content(node, match):
    return get_node_text_content(node.find(match))


# %%
def analyse_comps(path, file):
    parser = etree.XMLParser(ns_clean=True)

    machine_name = path.partition('Collection-')[2].partition('_')[0]
    os_file_last_update_date = date.fromtimestamp(os.path.getmtime(path)).isoformat()
    os_file_last_update_time = str(datetime.fromtimestamp(os.path.getmtime(path)).time())

    comps_components_report = []

    try:
        root = etree.parse(path, parser).getroot()
    except Exception:
        return comps_components_report

    if root.tag.endswith('PRD_LIST'):
        product_list = root
    else:
        return comps_components_report

    tl_list = product_list.findall('.//TL_LIST')
    comp_list = product_list.findall('.//COMP_LIST')

    comps_components = tl_list + comp_list
    if not tl_list:
        comps_components_report.append(
            {
                'File Path': path,
                'File Last Update Date': os_file_last_update_date,
                'File Last Update Time': os_file_last_update_time,
                'File Name': file,
                'Comment': 'No TL_LIST',
                'Machine Name': machine_name,
            },
        )
    if not comp_list:
        comps_components_report.append(
            {
                'File Path': path,
                'File Last Update Date': os_file_last_update_date,
                'File Last Update Time': os_file_last_update_time,
                'File Name': file,
                'Comment': 'No COMP_LIST',
                'Machine Name': machine_name,
            },
        )
    for component in comps_components:
        comps = component.findall('.//COMP')

        if not comps:
            comps_components_report.append(
                {
                    'File Path': path,
                    'File Last Update Date': os_file_last_update_date,
                    'File Last Update Time': os_file_last_update_time,
                    'File Name': file,
                    'Machine Name': machine_name,
                    'Comment': 'No component',
                },
            )

        for comp in comps:
            comps_components_report.append(
                {
                    'File Path': path,
                    'File Name': file,
                    'File Last Update Date': os_file_last_update_date,
                    'File Last Update Time': os_file_last_update_time,
                    'Machine Name': machine_name,
                    '6_Component Name': comp.get('NAME', 'not found'),
                    '6_Component Version': comp.get('VER', 'not found'),
                    '6_Component Release': comp.get('RELEASE', 'not found'),
                    '6_Install Time': comp.get('INSTALL_TIME', 'not found'),
                    '6_Install Location': comp.get('INST_LOC', 'not found'),
                    '6_Actual Installed Version': comp.get('ACT_INST_VER', 'not found'),
                    '6_Deinstalled Version': comp.get('DEINST_VER', 'not found'),
                    '6_EXT Name': find_node_get_text_content(comp, './/EXT_NAME'),
                    '6_Description': find_node_get_text_content(comp, './/DESC'),
                    '6_Node Type': component.tag,
                },
            )

    return comps_components_report


# %%
def run(*args):
    comps_files = get_evidence_files_of_type('middleware', 'comps')

    all_comps_components = []

    for comps_file in comps_files:
        comps_components_report = analyse_comps(comps_file.path, comps_file.name)
        all_comps_components.extend(comps_components_report)

    return {
        'all_comps_components': all_comps_components,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
