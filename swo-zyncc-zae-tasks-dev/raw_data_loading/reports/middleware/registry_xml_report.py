# %% [markdown]
# # Registry XML
#
# This task processes WebLogic Server's registry.xml files from each evidence set, using temporary functions.
# Depending on the WebLogic Server version, th registry.xml file structure and content can be different. Therefore, separate functions are created to process the registry.xml files.

# %%
import os.path

from datetime import date, datetime

from lxml import etree

from raw_data_loading.utils import get_evidence_files_of_type

# %%
INPUT = ['discovery_done']
OUTPUT = [
    'all_registry_components_lessv12120',
    'all_registry_components_12120up',
]


# %%
def get_node_text_content(node):
    if node is not None:
        return node.text

    return 'not found'


# %%
def find_node_get_text_content(node, match):
    return get_node_text_content(node.find(match))


# %%
def analyse_registry_lessv12120(path, file):
    parser = etree.XMLParser(ns_clean=True)

    machine_name = path.partition('Collection-')[2].partition('_')[0]
    os_file_last_update_date = date.fromtimestamp(os.path.getmtime(path)).isoformat()
    os_file_last_update_time = str(datetime.fromtimestamp(os.path.getmtime(path)).time())

    registry_components_lessv12120 = []

    try:
        root = etree.parse(path, parser).getroot()
    except Exception:
        return registry_components_lessv12120

    if not root.tag.endswith('bea-product-information'):
        return registry_components_lessv12120

    registry = root

    host = registry.find('.//host')

    if host:
        products = host.findall('./{*}product')

        for product in products:
            release = product.find('.//release')

            main_components = release.findall('./component')

            if not main_components:
                registry_components_lessv12120.append(
                    {
                        'File Path': path,
                        'File Last Update Date': os_file_last_update_date,
                        'File Last Update Time': os_file_last_update_time,
                        'File Name': file,
                        'Comment': 'No components',
                        'Machine Name': machine_name,
                        '3_Host Name': host.get('name', 'not found'),
                        '3_Product Name': product.get('name', 'not found'),
                        '3_Release Level': release.get('level', 'not found'),
                        '3_Service Pack Level': release.get('ServicePackLevel', 'not found'),
                        '3_Patch Level': release.get('PatchLevel', 'not found'),
                    },
                )

            for component in main_components:
                subcomponents = component.findall('./component')
                if not subcomponents:
                    registry_components_lessv12120.append(
                        {
                            'File Path': path,
                            'File Last Update Date': os_file_last_update_date,
                            'File Last Update Time': os_file_last_update_time,
                            'File Name': file,
                            'Machine Name': machine_name,
                            '3_Host Name': host.get('name', 'not found'),
                            '3_Product Name': product.get('name', 'not found'),
                            '3_Release Level': release.get('level', 'not found'),
                            '3_Service Pack Level': release.get('ServicePackLevel', 'not found'),
                            '3_Patch Level': release.get('PatchLevel', 'not found'),
                            '3_Main Component Name': component.get('name', 'not found'),
                            '3_Main Component Version': component.get('version', 'not found'),
                            '3_Main Component Install Directory': component.get('InstallDir', 'not found'),
                        },
                    )

                for subcomponent in subcomponents:
                    registry_components_lessv12120.append(
                        {
                            'File Path': path,
                            'File Last Update Date': os_file_last_update_date,
                            'File Last Update Time': os_file_last_update_time,
                            'File Name': file,
                            'Machine Name': machine_name,
                            '3_Host Name': host.get('name', 'not found'),
                            '3_Product Name': product.get('name', 'not found'),
                            '3_Release Level': release.get('level', 'not found'),
                            '3_Service Pack Level': release.get('ServicePackLevel', 'not found'),
                            '3_Patch Level': release.get('PatchLevel', 'not found'),
                            '3_Main Component Name': component.get('name', 'not found'),
                            '3_Main Component Version': component.get('version', 'not found'),
                            '3_Main Component Install Directory': component.get('InstallDir', 'not found'),
                            '3_SubComponent Name': subcomponent.get('name', 'not found'),
                        },
                    )

    return registry_components_lessv12120


# %%
def analyse_registry_12120up(path, file):
    parser = etree.XMLParser(ns_clean=True)

    machine_name = path.partition('Collection-')[2].partition('_')[0]
    os_file_last_update_date = date.fromtimestamp(os.path.getmtime(path)).isoformat()
    os_file_last_update_time = str(datetime.fromtimestamp(os.path.getmtime(path)).time())

    registry_components_12120up = []

    try:
        root = etree.parse(path, parser).getroot()
    except Exception:
        return registry_components_12120up

    if not root.tag.endswith('}registry'):
        return registry_components_12120up
    else:
        registry = root

    distributions = registry.findall('./{*}distributions/{*}distribution')
    for distribution in distributions:
        distribution_features = distribution.findall('./{*}features/{*}feature')
        if not distribution_features:
            registry_components_12120up.append(
                {
                    'File Path': path,
                    'File Last Update Date': os_file_last_update_date,
                    'File Last Update Time': os_file_last_update_time,
                    'File Name': file,
                    'Comment': 'No features',
                    'Machine Name': machine_name,
                    '4_Distribution Name': distribution.get('name', 'not found'),
                    '4_Release Level': distribution.get('version', 'not found'),
                },
            )

        for feature in distribution_features:
            feature_sessions = feature.findall('./{*}sessions/{*}session')
            feature_components = feature.findall('./{*}components/{*}component')

            if not feature_sessions:
                registry_components_12120up.append(
                    {
                        'File Path': path,
                        'File Last Update Date': os_file_last_update_date,
                        'File Last Update Time': os_file_last_update_time,
                        'File Name': file,
                        'Comment': 'No sessions',
                        'Machine Name': machine_name,
                        '4_Distribution Name': distribution.get('name', 'not found'),
                        '4_Release Level': distribution.get('version', 'not found'),
                        '4_Feature Name': feature.get('name', 'not found'),
                        '4_Feature Version': feature.get('version', 'not found'),
                        '4_Feature Status': feature.get('status', 'not found'),
                    },
                )

            if not feature_components:
                registry_components_12120up.append(
                    {
                        'File Path': path,
                        'File Last Update Date': os_file_last_update_date,
                        'File Last Update Time': os_file_last_update_time,
                        'File Name': file,
                        'Comment': 'No components',
                        'Machine Name': machine_name,
                        '4_Distribution Name': distribution.get('name', 'not found'),
                        '4_Release Level': distribution.get('version', 'not found'),
                        '4_Feature Name': feature.get('name', 'not found'),
                        '4_Feature Version': feature.get('version', 'not found'),
                        '4_Feature Status': feature.get('status', 'not found'),
                    },
                )

            for feature_session in feature_sessions:
                for feature_component in feature_components:
                    component_targets = feature_component.findall('./{*}targets/{*}target')

                    if not component_targets:
                        registry_components_12120up.append(
                            {
                                'File Path': path,
                                'File Last Update Date': os_file_last_update_date,
                                'File Last Update Time': os_file_last_update_time,
                                'File Name': file,
                                'Machine Name': machine_name,
                                '4_Distribution Name': distribution.get('name', 'not found'),
                                '4_Release Level': distribution.get('version', 'not found'),
                                '4_Feature Name': feature.get('name', 'not found'),
                                '4_Feature Version': feature.get('version', 'not found'),
                                '4_Feature Status': feature.get('status', 'not found'),
                                '4_Feature Session ID': feature_session.get('id', 'not found'),
                                '4_Feature Session Installation Time': feature_session.get('date', 'not found'),
                                '4_Feature Session Action': feature_session.get('action', 'not found'),
                                '4_Component Name': feature_component.get('name', 'not found'),
                                '4_Component Version': feature_component.get('version', 'not found'),
                                '4_Component Status': feature_component.get('status', 'not found'),
                                '4_Component Target Location': 'no component location',
                            },
                        )

                    for component_target in component_targets:
                        registry_components_12120up.append(
                            {
                                'File Path': path,
                                'File Last Update Date': os_file_last_update_date,
                                'File Last Update Time': os_file_last_update_time,
                                'File Name': file,
                                'Machine Name': machine_name,
                                '4_Distribution Name': distribution.get('name', 'not found'),
                                '4_Release Level': distribution.get('version', 'not found'),
                                '4_Feature Name': feature.get('name', 'not found'),
                                '4_Feature Version': feature.get('version', 'not found'),
                                '4_Feature Status': feature.get('status', 'not found'),
                                '4_Feature Session ID': feature_session.get('id', 'not found'),
                                '4_Feature Session Installation Time': feature_session.get('date', 'not found'),
                                '4_Feature Session Action': feature_session.get('action', 'not found'),
                                '4_Component Name': feature_component.get('name', 'not found'),
                                '4_Component Version': feature_component.get('version', 'not found'),
                                '4_Component Status': feature_component.get('status', 'not found'),
                                '4_Component Target Location': component_target.get('location', 'not found'),
                            },
                        )

    return registry_components_12120up


# %%
def run(*args):
    registry_files = get_evidence_files_of_type('middleware', 'registry')

    all_registry_components_lessv12120 = []
    all_registry_components_12120up = []

    for registry_file in registry_files:
        registry_components_lessv12120 = analyse_registry_lessv12120(registry_file.path, registry_file.name)
        registry_components_12120up = analyse_registry_12120up(registry_file.path, registry_file.name)

        all_registry_components_lessv12120.extend(registry_components_lessv12120)
        all_registry_components_12120up.extend(registry_components_12120up)

    return {
        'all_registry_components_lessv12120': all_registry_components_lessv12120,
        'all_registry_components_12120up': all_registry_components_12120up,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
