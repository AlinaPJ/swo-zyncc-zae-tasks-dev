# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow import processors

SECTIONS = [
    {
        'name': 'Virtual machine host history',
        'sheet_name': 'Report0',
        'header_rows': [0],
        'header': [
            'virtual_machine_name',
            'host_computer_name',
        ],
        'mapping': {
            'Datacenter name': 'datacenter_name',
            'Host computer name': 'host_computer_name',
            'Virtual machine name': 'virtual_machine_name',
            'Change date': 'change_date',
            'Days between change': 'days_between_change',
        },
        'processor': partial(
            processors.process_xlsx_data,
            model_class=snow.VirtualMachineHostHistory,
        ),
    },
]
