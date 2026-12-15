# %% [markdown]
# # Process opmn XML
#
# This task processes Internet Application Server opmn xml files from each
# evidence set using a temporary function that creates add-hoc reports.

# %%
import os.path

from datetime import date, datetime

from lxml import etree

from raw_data_loading.utils import get_evidence_files_of_type

# %%
INPUT = ['discovery_done']
OUTPUT = [
    'all_opmn_ias_components',
]


# %%
def analyse_opmn(path, file):
    parser = etree.XMLParser(ns_clean=True)

    machine_name = path.partition('Collection-')[2].partition('_')[0]
    os_file_last_update_date = date.fromtimestamp(os.path.getmtime(path)).isoformat()
    os_file_last_update_time = str(datetime.fromtimestamp(os.path.getmtime(path)).time())

    opmn_ias_components = []

    try:
        root = etree.parse(path, parser).getroot()
    except Exception:
        return opmn_ias_components

    if root.tag.endswith('}opmn'):
        opmn = root
    else:
        return opmn_ias_components

    process_manager = opmn.findall('./{*}process-manager')

    # for process in process_manager:
    # process_modules = process_manager[0].findall('./{*}process-modules/{*}module')
    try:
        ias_instance = process_manager[0].findall('./{*}ias-instance')[0]
    except IndexError:
        return opmn_ias_components

    ias_instance_id = ias_instance.get('id', 'not found')
    ias_instance_name = ias_instance.get('name', 'not found')
    components = ias_instance.findall('./{*}ias-component')

    if not components:
        opmn_ias_components.append(
            {
                'File Path': path,
                'File Last Update Date': os_file_last_update_date,
                'File Last Update Time': os_file_last_update_time,
                'File Name': file,
                'Machine Name': machine_name,
                '5_IAS Instance ID': ias_instance_id,
                '5_IAS Instance Name': ias_instance_name,
                '5_Component ID': 'not found',
                '5_Component Type': 'not found',
                '5_Component Status': 'not found',
            },
        )
    else:
        for component in components:
            component_id = component.get('id', 'not found')
            component_type = component.get('type', 'not found')
            component_status = component.get('status', 'not found')
            process_types = component.findall('./{*}process-type')
            if not process_types:
                opmn_ias_components.append(
                    {
                        'File Path': path,
                        'File Last Update Date': os_file_last_update_date,
                        'File Last Update Time': os_file_last_update_time,
                        'File Name': file,
                        'Machine Name': machine_name,
                        '5_IAS Instance ID': ias_instance_id,
                        '5_IAS Instance Name': ias_instance_name,
                        '5_Component ID': component_id,
                        '5_Component Type': component_type,
                        '5_Component Status': component_status,
                        '5_Process Type ID': 'not found',
                        '5_Process Type Module ID': 'not found',
                        '5_Process Set ID': 'not found',
                    },
                )
            else:
                for process_type in process_types:
                    process_type_id = process_type.get('id', 'not found')
                    process_type_module_id = process_type.get('module-id', 'not found')
                    process_sets = process_type.findall('./{*}process-set')
                    if not process_sets:
                        opmn_ias_components.append(
                            {
                                'File Path': path,
                                'File Last Update Date': os_file_last_update_date,
                                'File Last Update Time': os_file_last_update_time,
                                'File Name': file,
                                'Machine Name': machine_name,
                                '5_IAS Instance ID': ias_instance_id,
                                '5_IAS Instance Name': ias_instance_name,
                                '5_Component ID': component_id,
                                '5_Component Type': component_type,
                                '5_Component Status': component_status,
                                '5_Process Type ID': process_type_id,
                                '5_Process Type Module ID': process_type_module_id,
                                '5_Process Set ID': 'not found',
                            },
                        )
                    else:
                        for process_set in process_sets:
                            process_set_id = process_set.get('id', 'not found')

                            opmn_ias_components.append(
                                {
                                    'File Path': path,
                                    'File Last Update Date': os_file_last_update_date,
                                    'File Last Update Time': os_file_last_update_time,
                                    'File Name': file,
                                    'Machine Name': machine_name,
                                    '5_IAS Instance ID': ias_instance_id,
                                    '5_IAS Instance Name': ias_instance_name,
                                    '5_Component ID': component_id,
                                    '5_Component Type': component_type,
                                    '5_Component Status': component_status,
                                    '5_Process Type ID': process_type_id,
                                    '5_Process Type Module ID': process_type_module_id,
                                    '5_Process Set ID': process_set_id,
                                },
                            )

    return opmn_ias_components


# %%
def run(*args):
    opmn_files = get_evidence_files_of_type('middleware', 'opmn')

    all_opmn_ias_components = []

    for opmn_file in opmn_files:
        opmn_ias_components = analyse_opmn(opmn_file.path, opmn_file.name)
        all_opmn_ias_components.extend(opmn_ias_components)

    return {
        'all_opmn_ias_components': all_opmn_ias_components,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
