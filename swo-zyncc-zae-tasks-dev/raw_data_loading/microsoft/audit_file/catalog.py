# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'AssociatedAdminUnits': 'associated_admin_units',
    'AssociatedAdminUnitsNames': 'associated_admin_units_names',
    'AuditData': 'audit_data',
    'CreationDate': 'creation_date',
    'Operation': 'operation',
    'RecordId': 'record_id',
    'RecordType': 'record_type',
    'UserId': 'user_id',
}


SECTIONS = [
    {
        'name': 'M365 Audit File',
        'header': [
            'associated_admin_units',
            'associated_admin_units_names',
            'audit_data',
            'creation_date',
            'operation',
            'record_id',
            'record_type',
            'user_id',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.MicrosoftAudit,
        ),
    },
]
