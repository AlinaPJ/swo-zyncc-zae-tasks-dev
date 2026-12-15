# %%
from zae_data_models import infrastructure, unix, windows, xml_files

from shared import consolidated_paths as paths

CONSOLIDATIONS = [
    {
        'name': 'AbstractMachine from xml_files.XpathMatched to unix.Uname',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_source': xml_files.XpathMatched,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': unix.Uname,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'AbstractMachine from xml_files.XpathMatched to windows.Win32OperatingSystem',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_source': xml_files.XpathMatched,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': windows.Win32OperatingSystem,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    *[
        {
            'name': f'WblDomain from {xml_code} from config.xml',
            'model_class': infrastructure.ConsolidatedWblDomain,
            'origin_filters': {
                '_reliability': 0,
                paths.XmlFilesXpathMatched.to_code: xml_code,
            },
            'path_to_destination': paths.GhostToWblDomain.from_xml_files_xpath_matched_via_evidence_file,
            'destination_filters': {
                '_reliability__ne': 0,
                paths.XmlFilesXpathMatched.to_code: 'weblogic_domain',
            },
        }
        for xml_code in [
            'weblogic_cluster',
            'weblogic_server',
            'weblogic_app_deployment',
        ]
    ],
    *[
        {
            'name': f'WblDomain from {xml_code} from config.xml v.8',
            'model_class': infrastructure.ConsolidatedWblDomain,
            'origin_filters': {
                '_reliability': 0,
                paths.XmlFilesXpathMatched.to_code: xml_code,
            },
            'path_to_destination': paths.GhostToWblDomain.from_xml_files_xpath_matched_via_evidence_file,
            'destination_filters': {
                '_reliability__ne': 0,
                paths.XmlFilesXpathMatched.to_code: 'weblogic_domain_v8',
            },
        }
        for xml_code in [
            'weblogic_cluster_v8',
            'weblogic_server_v8',
            'weblogic_app_deployment_v8',
        ]
    ],
    *[
        {
            'name': f'WblDomain with no version from {xml_code} from config.xml',
            'model_class': infrastructure.ConsolidatedWblDomain,
            'origin_filters': {
                '_reliability': 0,
                paths.XmlFilesXpathMatched.to_code: xml_code,
            },
            'path_to_destination': paths.GhostToWblDomain.from_xml_files_xpath_matched_via_evidence_file,
            'destination_filters': {
                '_reliability__ne': 0,
                paths.XmlFilesXpathMatched.to_code: 'weblogic_domain_no_version',
            },
        }
        for xml_code in [
            'weblogic_cluster',
            'weblogic_server',
            'weblogic_app_deployment',
        ]
    ],
    {
        'name': 'IasInstance from opmn.xml',
        'model_class': infrastructure.ConsolidatedIasInstance,
        'origin_filters': {
            '_reliability': 0,
            paths.XmlFilesXpathMatched.to_code: 'ias_component',
        },
        'path_to_destination': paths.GhostToIasInstance.from_xml_files_xpath_matched_via_evidence_file,
        'destination_filters': {
            '_reliability__ne': 0,
            paths.XmlFilesXpathMatched.to_code: 'ias_instance',
        },
    },
]
