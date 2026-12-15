# %%
from functools import partial

from raw_data_loading import validators
from raw_data_loading.rv_tools.rv_tools import processors


def get_processor_kwargs(evidence_file_type):
    """Allow this catalog to reuse mappings defined for CSV versions of the evidence files."""
    module_path = f'raw_data_loading.rv_tools.{evidence_file_type}.catalog'
    kwargs = __import__(module_path, fromlist=['MODEL_CLASS'])
    return {
        'model_class': kwargs.MODEL_CLASS,
    }


def get_section_value(evidence_file_type, key):
    """Retrieve the value for the given section key from a specific rv_tools catalog.

    This requires the catalog from which to get the value to have only one section.

    """
    module_path = f'raw_data_loading.rv_tools.{evidence_file_type}.catalog'
    imported = __import__(module_path, fromlist=['SECTIONS'])
    sections = imported.SECTIONS
    if len(sections) == 1:
        return sections[0].get(key, [])
    raise NotImplementedError('Support for multiple sections in rv_tools worksheets has not yet been implemented.')


SECTIONS = [
    *[
        {
            'name': sheet_name,
            'sheet_name': sheet_name,
            'header': get_section_value(evidence_file_type, key='header'),
            'header_rows': [0],
            'mapping': get_section_value(evidence_file_type, key='mapping'),
            'ignored_columns': get_section_value(evidence_file_type, key='ignored_columns'),
            'processor': partial(
                processors.process_xlsx_data,
                **get_processor_kwargs(evidence_file_type),
            ),
        }
        for sheet_name, evidence_file_type in (
            ('vHost', 'v_host'),
            ('vInfo', 'v_info'),
        )
    ],
    {
        'name': 'Optional sheets',
        'valid_if': validators.valid,
        'matchers': [
            {
                'name': sheet_name,
                'sheet_name': sheet_name,
                'header': get_section_value(evidence_file_type, key='header'),
                'header_rows': [0],
                'mapping': get_section_value(evidence_file_type, key='mapping'),
                'ignored_columns': get_section_value(evidence_file_type, key='ignored_columns'),
                'processor': partial(
                    processors.process_xlsx_data,
                    **get_processor_kwargs(evidence_file_type),
                ),
            }
            for sheet_name, evidence_file_type in (
                ('dvPort', 'dv_port'),
                ('dvSwitch', 'dv_switch'),
                ('vCD', 'v_cd'),
                ('vCluster', 'v_cluster'),
                ('vCPU', 'v_cpu'),
                ('vDatastore', 'v_datastore'),
                ('vDisk', 'v_disk'),
                ('vFloppy', 'v_floppy'),
                ('vFileInfo', 'v_file_info'),
                ('vHBA', 'v_hba'),
                ('vHealth', 'v_health'),
                ('vLicense', 'v_license'),
                ('vMemory', 'v_memory'),
                ('vMultiPath', 'v_multi_path'),
                ('vNetwork', 'v_network'),
                ('vNIC', 'v_nic'),
                ('vPartition', 'v_partition'),
                ('vPort', 'v_port'),
                ('vRP', 'v_rp'),
                ('vSC_VMK', 'v_sc_vmk'),
                ('vSnapshot', 'v_snapshot'),
                ('vSource', 'v_source'),
                ('vSwitch', 'v_switch'),
                ('vTools', 'v_tools'),
                ('vUSB', 'v_usb'),
            )
        ],
    },
]
