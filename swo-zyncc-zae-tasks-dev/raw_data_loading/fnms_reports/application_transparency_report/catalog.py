# %%
from functools import partial

from zae_data_models import fnms

from raw_data_loading.fnms_reports.application_transparency_report import processors, regexes

MAPPINGS = [
    (
        fnms.EvidenceProperties,
        {
            'Evidence - Evidence type': 'evidence_type',
            'Evidence - Raw evidence name': 'file_name',
            'Evidence - Raw evidence version': 'version',
            'Evidence - Raw evidence publisher': 'publisher',
            'Evidence - Raw description': 'description',
            'Evidence - Raw file size': 'file_size',
            'Evidence - Raw installer evidence type': 'installer_evidence_type',
            'Evidence - Raw file path': 'installation_path',
            'Evidence - Path exemption reason': 'path_exemption_reason',
            'Evidence - Connection name': 'connection_name',
            'Evidence - Matched evidence': 'matched_evidence',
            'Evidence - Inventory date': 'inventory_date',
        },
    ),
    (
        fnms.Application,
        {
            'Installation - Installed application': 'name',
            'Installation - Product': 'product',
            'Installation - Version': 'version',
            'Installation - Edition': 'edition',
            'Installation - Classification': 'classification',
            'Installation - Exempt': 'exempt',
        },
    ),
    (
        fnms.InventoryDevice,
        {
            'Computer - Name': 'inventory_device_name',
            'Computer - Operating system': 'operating_system',
            'Computer - Serial number': 'serial_number',
            'Computer - MAC address': 'mac_address',
            'Computer - Inventory device status': 'status',
            'Computer - Inventory device type': 'inventory_device_type',
            'Computer - Inventory source': 'last_inventory_source',
            'Computer - User name': 'assigned_user',
            'Computer - Calculated user': 'calculated_user',
            'Computer - Corporate unit': 'corporate_unit',
            'Computer - Cost center': 'cost_center',
            'Computer - Location': 'location',
        },
    ),
]

SECTIONS = [
    {
        'name': 'FNMS Application Transparency Report',
        'regex': regexes.PASSTHROUGH,
        'header': [
            'Evidence - Raw evidence name',
            'Evidence - Raw evidence version',
            'Evidence - Raw evidence publisher',
            'Evidence - Raw file path',
            'Installation - Product',
            'Installation - Version',
            'Installation - Edition',
            'Computer - Name',
        ],
        'ignored_columns': [
            'Installation - Suite member application',
            'License - Name',
        ],
        'processor': partial(
            processors.process_application_transparency_report,
            mappings=MAPPINGS,
        ),
    },
]
