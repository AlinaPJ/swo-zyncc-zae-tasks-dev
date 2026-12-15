# %%
from functools import partial

from zae_data_models import oracle_db, peoplesoft

from raw_data_loading.peoplesoft import processors, regexes

fieldnames = [
    'OPRID',
    'OPRDESC',
    'EMPLID',
    'EMAILID',
    'ACCTLOCK',
    'LASTSIGNONDTTM',
    'SYSDATE',
]

CUSTOM_FIELDS_TO_IGNORE = [
    'Available',
]

MAPPINGS = [
    (
        peoplesoft.OprDefn,
        {field: field.lower() for field in fieldnames if field != 'SYSDATE'},
    ),
    (
        oracle_db.Dual,
        {
            'SYSDATE': 'sysdate',
        },
    ),
]

SECTIONS = [
    {
        'name': 'PsOprDefn',
        'regex': regexes.CONTENT_LINES,
        'processor': partial(
            processors.process_csv,
            fieldnames=fieldnames,
            mappings=MAPPINGS,
        ),
    },
]
