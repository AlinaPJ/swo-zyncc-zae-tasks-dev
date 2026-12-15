# %% [markdown]
# # Process config XML
#
# This task processes WebLogic config xml files from each
# evidence set using a temporary function that creates add-hoc reports.

# %%
import os.path

from datetime import date, datetime

from lxml import etree

from raw_data_loading.utils import get_evidence_files_of_type

# %%
INPUT = ['discovery_done']
OUTPUT = [
    'all_config_components_report',
    'all_config_servers_report',
    'all_config_jolt_report',
    'all_config_wtc_report',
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
def analyse_config(path, file):
    parser = etree.XMLParser(ns_clean=True)

    machine_name = path.partition('Collection-')[2].partition('_')[0]
    os_file_last_update_date = date.fromtimestamp(os.path.getmtime(path)).isoformat()
    os_file_last_update_time = str(datetime.fromtimestamp(os.path.getmtime(path)).time())

    config_servers_report = []
    config_components_report = []
    config_jolt_report = []
    config_wtc_report = []

    try:
        root = etree.parse(path, parser).getroot()
    except Exception:
        return config_servers_report, config_components_report, config_jolt_report, config_wtc_report

    if root.tag.endswith('}domain'):
        # do stuff if WLS 10g+
        domain = root
        domain_name = find_node_get_text_content(domain, './{*}name')
        domain_version = find_node_get_text_content(domain, './{*}domain-version')
        servers = domain.findall('./{*}server')
        apps = domain.findall('./{*}app-deployment')
        libraries = domain.findall('./{*}library')
        jolt_connection_pools = domain.findall('./{*}jolt-connection-pool')
        wtc_servers = domain.findall('./{*}wtc-server')

        if not servers:
            config_servers_report.append(
                {
                    'File Path': path,
                    'File Last Update Date': os_file_last_update_date,
                    'File Last Update Time': os_file_last_update_time,
                    'File Name': file,
                    'Machine Name': machine_name,
                    '0_Domain Name': domain_name,
                    '0_Domain Version': domain_version,
                    'Comment': 'No servers',
                },
            )
        else:
            for server in servers:
                config_servers_report.append(
                    {
                        'File Path': path,
                        'File Last Update Date': os_file_last_update_date,
                        'File Last Update Time': os_file_last_update_time,
                        'File Name': file,
                        'Machine Name': machine_name,
                        '0_Domain Name': domain_name,
                        '0_Domain Version': domain_version,
                        '1.0_Server Name': find_node_get_text_content(server, './{*}name'),
                        '1.0_Server Target Machine': find_node_get_text_content(server, './{*}machine'),
                        '1.0_Server Target Virtual Machine': find_node_get_text_content(
                            server,
                            './{*}virtual-machine-name',
                        ),
                        '1.0_Cluster': find_node_get_text_content(server, './{*}cluster'),
                        '1.1_Server Start Name': find_node_get_text_content(server, './{*}server-start/{*}name'),
                        '1.1_Java Vendor': find_node_get_text_content(server, './{*}server-start/{*}java-vendor'),
                        '1.1_Java Home': find_node_get_text_content(server, './{*}server-start/{*}java-home'),
                        '1.1_Startup Arguments': find_node_get_text_content(server, './{*}server-start/{*}arguments'),
                    },
                )

        components = apps + libraries
        if not apps:
            config_components_report.append(
                {
                    'File Path': path,
                    'File Last Update Date': os_file_last_update_date,
                    'File Last Update Time': os_file_last_update_time,
                    'File Name': file,
                    'Machine Name': machine_name,
                    '0_Domain Name': domain_name,
                    '0_Domain Version': domain_version,
                    'Comment': 'No app-deployment',
                },
            )
        if not libraries:
            config_components_report.append(
                {
                    'File Path': path,
                    'File Last Update Date': os_file_last_update_date,
                    'File Last Update Time': os_file_last_update_time,
                    'File Name': file,
                    'Machine Name': machine_name,
                    '0_Domain Name': domain_name,
                    '0_Domain Version': domain_version,
                    'Comment': 'No libraries',
                },
            )
        for component in components:
            config_components_report.append(
                {
                    'File Path': path,
                    'File Last Update Date': os_file_last_update_date,
                    'File Last Update Time': os_file_last_update_time,
                    'File Name': file,
                    'Machine Name': machine_name,
                    '0_Domain Name': domain_name,
                    '0_Domain Version': domain_version,
                    '0_Component Name': find_node_get_text_content(component, './{*}name'),
                    '0_Component Target': find_node_get_text_content(component, './{*}target'),
                    '0_Component Type': find_node_get_text_content(component, './{*}module-type'),
                    '0_Component Source Path': find_node_get_text_content(component, './{*}source-path'),
                    '0_Tag': component.tag.rpartition('}')[2],
                    # rpartition splits the text into 3 parts. Here, we eliminate the namespace and return the tag name.
                },
            )

            sub_apps = component.findall('./{*}sub-deployment')
            for sub_app in sub_apps:
                config_components_report.append(
                    {
                        'File Path': path,
                        'File Last Update Date': os_file_last_update_date,
                        'File Last Update Time': os_file_last_update_time,
                        'File Name': file,
                        'Machine Name': machine_name,
                        '0_Domain Name': domain_name,
                        '0_Domain Version': domain_version,
                        '0_Component Name': find_node_get_text_content(component, './{*}name'),
                        '0_Component Target': find_node_get_text_content(component, './{*}target'),
                        '0_Component Type': find_node_get_text_content(component, './{*}module-type'),
                        '0_Component Source Path': find_node_get_text_content(component, './{*}source-path'),
                        '0_SubComponent Name': find_node_get_text_content(sub_app, './{*}name'),
                        '0_Tag': sub_app.tag.rpartition('}')[2],
                        # rpartition splits the text into 3 parts. Here, we eliminate the namespace and return the tag name.
                    },
                )

            if not jolt_connection_pools:
                pass

            for jolt_connection_pool in jolt_connection_pools:
                config_jolt_report.append(
                    {
                        'File Path': path,
                        'File Name': file,
                        'Machine Name': machine_name,
                        '0_Domain Name': domain_name,
                        '0_Domain Version': domain_version,
                        '1.1_Jolt Connection Pool Name': find_node_get_text_content(jolt_connection_pool, './{*}name'),
                        '0_Component Target': find_node_get_text_content(jolt_connection_pool, './{*}target'),
                    },
                )

            if not wtc_servers:
                pass

            for wtc_server in wtc_servers:
                config_wtc_report.append(
                    {
                        'File Path': path,
                        'File Name': file,
                        'Machine Name': machine_name,
                        '0_Domain Name': domain_name,
                        '0_Domain Version': domain_version,
                        '1.2_Tux Connector Name': find_node_get_text_content(wtc_server, './{*}name'),
                        '0_Component Target': find_node_get_text_content(wtc_server, './{*}target'),
                    },
                )

                wtc_local_tux_domains = wtc_server.findall('./{*}wtc-local-tux-dom')
                wtc_remote_tux_domains = wtc_server.findall('./{*}wtc-remote-tux-dom')

                tuxedo_domains = wtc_local_tux_domains + wtc_remote_tux_domains

                if not wtc_local_tux_domains:
                    pass

                if not wtc_remote_tux_domains:
                    pass

                for tuxedo_domain in tuxedo_domains:
                    config_wtc_report.append(
                        {
                            'File Path': path,
                            'File Name': file,
                            'Machine Name': machine_name,
                            '0_Domain Name': domain_name,
                            '0_Domain Version': domain_version,
                            '1.2_Tux Connector Name': find_node_get_text_content(wtc_server, './{*}name'),
                            '0_Component Target': find_node_get_text_content(wtc_server, './{*}target'),
                            '1.2_Tuxedo Domain': find_node_get_text_content(tuxedo_domain, './{*}name'),
                            '0_Tag': tuxedo_domain.tag.rpartition('}')[2],
                        },
                    )

    elif root.tag.endswith('Domain'):
        # do stuff if WLS 8
        domain = root
        servers = domain.findall('.//Server')
        apps = domain.findall('.//Application')
        jolt_connection_pools = domain.findall('.//JoltConnectionPool')
        clusters = domain.findall('.//Cluster')

        if not servers:
            config_servers_report.append(
                {
                    'File Path': path,
                    'File Name': file,
                    'Machine Name': machine_name,
                    '0_Domain Name': domain.get('Name', 'not found'),
                    '0_Domain Version': domain.get('ConfigurationVersion', 'not found'),
                    'Comment': 'No servers',
                },
            )
        else:
            for server in servers:
                config_servers_report.append(
                    {
                        'File Path': path,
                        'File Name': file,
                        'Machine Name': machine_name,
                        '0_Domain Name': domain.get('Name', 'not found'),
                        '0_Domain Version': domain.get('ConfigurationVersion', 'not found'),
                        '1.0_Server Version': server.get('ServerVersion', 'not found'),
                        '1.0_Server Name': server.get('Name', 'not found'),
                        '1.0_Cluster': server.get('Cluster', 'not found'),
                        '1.0_Server Target Machine': server.get('Machine', 'not found'),
                    },
                )

        if not clusters:
            pass

        else:
            for cluster in clusters:
                config_servers_report.append(
                    {
                        'File Path': path,
                        'File Name': file,
                        'Machine Name': machine_name,
                        '0_Domain Name': domain.get('Name', 'not found'),
                        '0_Domain Version': domain.get('ConfigurationVersion', 'not found'),
                        '1.0_Server Version': server.get('ServerVersion', 'not found'),
                        '1.0_Server Name': server.get('Name', 'not found'),
                        '1.0_Cluster': server.get('Cluster', 'not found'),
                        '1.0_Cluster Name': cluster.get('Name', 'not found'),
                        '1.0_ClusterAddress': cluster.get('ClusterAddress', 'not found'),
                        '1.0_Server Target Machine': server.get('Machine', 'not found'),
                    },
                )

        if not apps:
            config_components_report.append(
                {
                    'File Path': path,
                    'File Name': file,
                    'Machine Name': machine_name,
                    '0_Domain Name': domain.get('Name', 'not found'),
                    '0_Domain Version': domain.get('ConfigurationVersion', 'not found'),
                    '1.0_Server Version': server.get('ServerVersion', 'not found'),
                    'Comment': 'No apps configured',
                },
            )

        for app in apps:
            config_components_report.append(
                {
                    'File Path': path,
                    'File Name': file,
                    'Machine Name': machine_name,
                    '0_Domain Name': domain.get('Name', 'not found'),
                    '0_Domain Version': domain.get('ConfigurationVersion', 'not found'),
                    '1.0_Server Version': server.get('ServerVersion', 'not found'),
                    '0_Component Name': app.get('Name', 'not found'),
                    '0_Component Source Path': app.get('Path', 'not found'),
                    '0_Tag': app.tag.rpartition('}')[2],
                },
            )

            ejbcomponents = app.findall('./{*}EJBComponent')
            for ejbcomponent in ejbcomponents:
                config_components_report.append(
                    {
                        'File Path': path,
                        'File Name': file,
                        'Machine Name': machine_name,
                        '0_Domain Name': domain.get('Name', 'not found'),
                        '0_Domain Version': domain.get('ConfigurationVersion', 'not found'),
                        '1.0_Server Version': server.get('ServerVersion', 'not found'),
                        '0_Component Name': app.get('Name', 'not found'),
                        '0_Component Source Path': app.get('Path', 'not found'),
                        '0_SubComponent Name': ejbcomponent.get('Name', 'not found'),
                        '0_Component Target': ejbcomponent.get('Targets', 'not found'),
                        '0_Tag': ejbcomponent.tag.rpartition('}')[2],
                        # rpartition splits the text into 3 parts. Here, we eliminate the namespace and return the tag name.
                    },
                )

        for jolt_connection_pool in jolt_connection_pools:
            config_jolt_report.append(
                {
                    'File Path': path,
                    'File Name': file,
                    'Machine Name': machine_name,
                    '0_Domain Name': domain.get('Name', 'not found'),
                    '0_Domain Version': domain.get('ConfigurationVersion', 'not found'),
                    '1.1_Jolt Connection Pool Name': jolt_connection_pool.get('Name', 'not found'),
                    '0_Component Target': jolt_connection_pool.get('Targets', 'not found'),
                },
            )

    return config_servers_report, config_components_report, config_jolt_report, config_wtc_report


# %%
def run(*args):
    config_files = get_evidence_files_of_type('middleware', 'config')

    all_config_components_report = []
    all_config_servers_report = []
    all_config_jolt_report = []
    all_config_wtc_report = []

    for config_file in config_files:
        config_servers_report, config_components_report, config_jolt_report, config_wtc_report = analyse_config(
            config_file.path,
            config_file.name,
        )

        all_config_servers_report.extend(config_servers_report)
        all_config_components_report.extend(config_components_report)
        all_config_jolt_report.extend(config_jolt_report)
        all_config_wtc_report.extend(config_wtc_report)

    return {
        'all_config_components_report': all_config_components_report,
        'all_config_servers_report': all_config_servers_report,
        'all_config_jolt_report': all_config_jolt_report,
        'all_config_wtc_report': all_config_wtc_report,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
