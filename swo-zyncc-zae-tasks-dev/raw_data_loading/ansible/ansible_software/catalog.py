# %%
from functools import partial

from zae_data_models import generic, relations

from raw_data_loading.ansible.ansible_software import processors

MAPPINGS = {
    'Servicing BU': 'bu_location',
    'Server': 'name',
    'JavaPath': 'path',
    'JavaVersion': 'version',
    'CmdOUTPUT': 'version_info',
}

# sections without relations defined have to be always at the top
RELATION_DEFINITION = [
    (
        generic.RawAbstractMachine,
        ('name', 'bu_location'),
    ),
    (
        generic.RawSoftwareComponent,
        ('path', 'version', 'version_info'),
        [
            (relations.JoinedWith, generic.RawAbstractMachine),
        ],
    ),
]

SECTIONS = [
    *[
        {
            'name': f'Ansible Software - {sheet_name}',
            'sheet_name': sheet_name,
            'header_rows': [0],
            'header': ['name', 'version_info'],
            'report_upto_here': True,
            'mapping': MAPPINGS,
            'ignored_columns': [
                '',
                'AIA SG Comments',
                'AIAKH comments',
                'Action',
                'Apps',
                'Comments',
                'Data Centre',
                'Have Oracle Java',
                'IP',
                'Server have Oracle Java installed',
                'Status',
                'Use by which apps',
                'Verify and Remark (05-27-2022)',
            ],
            'processor': partial(
                processors.process_xlsx_data,
                relations_definition=RELATION_DEFINITION,
            ),
        }
        for sheet_name in ['LinR', 'WinR']
    ],
]
